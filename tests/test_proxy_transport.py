"""Exercise the real AlexaProxy through the Ingress guard; synthetic upstream only."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'alexa_name_sync/app'))
import tempfile
import unittest
import httpx
from bs4 import BeautifulSoup
from aiohttp.test_utils import TestClient, TestServer
from amazon import Amazon
from store import Store
from server import Runtime, make_app
from auth_forms import FIELD, HEADER, protect_html, completion_html
from unittest.mock import AsyncMock, patch
from yarl import URL

class FakeHA:
    connected=True
    async def is_admin(self, user):
        return user in ('owner','other-admin')

class ProxyTransportTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.directory=tempfile.TemporaryDirectory()
        self.store=Store(self.directory.name);self.amazon=Amazon(self.store)
        self.runtime=Runtime(self.store,FakeHA(),self.amazon)
        self.client=TestClient(TestServer(make_app(self.runtime,trusted=('127.0.0.1',))),headers={'X-Remote-User-Id':'owner','X-Ingress-Path':'/api/hassio_ingress/synthetic'})
        await self.client.start_server()
        self.base=str(self.client.make_url('/api/hassio_ingress/synthetic/amazon/'))
        await self.amazon.begin('example@example.invalid','amazon.it',self.base)
        self.amazon.owner_id='owner'
        await self.amazon.proxy.session.aclose()
        self.requests=[]
        async def upstream(request):
            self.requests.append(request)
            return httpx.Response(200,headers={'Content-Type':'text/html'},text='<html><form method="post" action="https://www.amazon.com/ap/signin"><input name="password"></form></html>')
        self.amazon.proxy.session=httpx.AsyncClient(transport=httpx.MockTransport(upstream))
    async def asyncTearDown(self):
        await self.client.close();await self.amazon.close();self.store.close();self.directory.cleanup()
    async def form(self):
        r=await self.client.get('/amazon/',headers={'Sec-Fetch-Mode':'navigate'})
        self.assertEqual(r.status,200)
        html=await r.text()
        self.assertIn('/api/hassio_ingress/synthetic/amazon/ap/signin',html)
        return BeautifulSoup(html,'html.parser').find('input',attrs={'name':FIELD})['value']
    async def test_native_post_without_origin_or_referer(self):
        token=await self.form()
        r=await self.client.post('/amazon/ap/signin',data={'password':'synthetic-not-real',FIELD:token},headers={'Sec-Fetch-Mode':'navigate'})
        self.assertEqual(r.status,200,await r.text())
        self.assertEqual(self.requests[-1].url.path,'/ap/signin')
        self.assertIn(b'synthetic-not-real',self.requests[-1].content)
        self.assertNotIn(FIELD.encode(),self.requests[-1].content)
        self.assertNotIn(HEADER,self.requests[-1].headers)
        self.assertEqual(self.amazon.proxy.data,{})
    async def test_missing_or_wrong_nonce_never_reaches_amazon(self):
        await self.form();count=len(self.requests)
        for fields in ({'password':'synthetic'},{FIELD:'invalid','password':'synthetic'}):
            r=await self.client.post('/amazon/ap/signin',data=fields)
            self.assertEqual(r.status,403)
        self.assertEqual(len(self.requests),count)
    async def test_same_origin_does_not_replace_nonce(self):
        await self.form();count=len(self.requests)
        r=await self.client.post('/amazon/ap/signin',data={'password':'synthetic'},headers={'Origin':str(URL(self.base).origin())})
        self.assertEqual(r.status,403);self.assertEqual(len(self.requests),count)
    async def test_ajax_header_removed_upstream(self):
        token=await self.form()
        r=await self.client.post('/amazon/ap/signin',data={'password':'synthetic'},headers={HEADER:token})
        self.assertEqual(r.status,200)
        self.assertNotIn(HEADER,self.requests[-1].headers)
    async def test_other_administrator_rejected(self):
        token=await self.form();count=len(self.requests)
        r=await self.client.post('/amazon/ap/signin',data={FIELD:token},headers={'X-Remote-User-Id':'other-admin'})
        self.assertEqual(r.status,403);self.assertEqual(len(self.requests),count)
    async def test_cross_site_rejected_even_with_token(self):
        token=await self.form();count=len(self.requests)
        for headers in ({'Origin':'https://foreign.invalid'},{'Referer':'https://foreign.invalid/form'},{'Sec-Fetch-Site':'cross-site'}):
            r=await self.client.post('/amazon/ap/signin',data={FIELD:token},headers=headers)
            self.assertEqual(r.status,403)
        self.assertEqual(len(self.requests),count)
    async def test_rotated_nonce_rejects_old_form(self):
        token=await self.form();self.amazon.form_token='new-synthetic-session';count=len(self.requests)
        r=await self.client.post('/amazon/ap/signin',data={FIELD:token})
        self.assertEqual(r.status,403);self.assertEqual(len(self.requests),count)
    async def test_completed_login_has_direct_panel_return(self):
        with patch.object(self.amazon.login,'test_loggedin',AsyncMock(return_value=True)), patch.object(self.amazon.login,'finalize_login',AsyncMock()):
            r=await self.client.get('/amazon/ap/maplanding?openid.oa2.authorization_code=synthetic-completion-code',headers={'Sec-Fetch-Mode':'navigate'})
        self.assertEqual(r.status,200)
        html=await r.text();soup=BeautifulSoup(html,'html.parser')
        self.assertTrue(self.amazon.valid);self.assertFalse(self.amazon.authenticating)
        panel=self.base.removesuffix('amazon/')
        self.assertEqual(soup.find('a',id='return')['href'],panel)
        self.assertIsNotNone(soup.find('button',id='close'))
        self.assertNotIn('synthetic-completion-code',html)
        self.assertNotIn(FIELD,html)
        self.assertEqual(r.headers['Referrer-Policy'],'no-referrer')
        self.assertIn("default-src 'none'",r.headers['Content-Security-Policy'])
        # Opening the panel does not restart login or discard the verified session.
        r=await self.client.get('/');self.assertEqual(r.status,200)
        state=await (await self.client.get('/api/status')).json()
        self.assertTrue(state['amazon']);self.assertFalse(state['authenticating'])
    async def test_failed_login_has_safe_return_without_success_claim(self):
        with patch.object(self.amazon.login,'test_loggedin',AsyncMock(return_value=False)):
            r=await self.client.get('/amazon/ap/maplanding?openid.oa2.authorization_code=synthetic-failed-code',headers={'Sec-Fetch-Mode':'navigate'})
        self.assertEqual(r.status,200)
        html=await r.text()
        self.assertIn('Accesso non convalidato',html)
        self.assertNotIn('synthetic-failed-code',html)
        self.assertFalse(self.amazon.valid)
    async def test_finished_page_reload_returns_panel(self):
        self.amazon.valid=True;self.amazon.deadline=0
        count=len(self.requests)
        for path in ('/amazon/','/amazon/done','/amazon/ap/maplanding?code=synthetic-old'):
            r=await self.client.get(path,allow_redirects=False)
            self.assertEqual(r.status,303)
            self.assertEqual(r.headers['Location'],'/api/hassio_ingress/synthetic/')
            self.assertEqual(r.headers['Referrer-Policy'],'no-referrer')
        self.assertEqual(len(self.requests),count);self.assertTrue(self.amazon.valid)
    async def test_expired_post_returns_panel_without_replaying_credentials(self):
        await self.amazon.cancel();count=len(self.requests)
        r=await self.client.post('/amazon/ap/signin',data={'password':'synthetic-expired'},allow_redirects=False)
        self.assertEqual(r.status,303)
        self.assertEqual(r.headers['Location'],'/api/hassio_ingress/synthetic/')
        self.assertEqual(len(self.requests),count);self.assertFalse(self.amazon.authenticating)
    async def test_return_after_restart_without_in_memory_base(self):
        await self.amazon.cancel();self.amazon.base=None
        r=await self.client.get('/amazon/done',allow_redirects=False)
        self.assertEqual(r.status,303)
        self.assertEqual(r.headers['Location'],'/api/hassio_ingress/synthetic/')
    async def test_invalid_ingress_path_cannot_redirect_offsite(self):
        await self.amazon.cancel()
        for value in ('https://foreign.invalid','//foreign.invalid','/api/hassio_ingress/../foreign','/api/hassio_ingress/a?secret=synthetic'):
            r=await self.client.get('/amazon/done',headers={'X-Ingress-Path':value},allow_redirects=False)
            self.assertEqual(r.status,303);self.assertEqual(r.headers['Location'],'/')
    async def test_live_auth_link_bypasses_cache_and_key_not_forwarded(self):
        state=await (await self.client.get('/api/status')).json()
        self.assertEqual(state['auth_url'],self.amazon.auth_url)
        self.assertIn('_ha_flow=',state['auth_url'])
        r=await self.client.get('/'+state['auth_url'].removeprefix('./'),headers={'Sec-Fetch-Mode':'navigate'})
        self.assertEqual(r.status,200)
        self.assertNotIn('_ha_flow',str(self.requests[-1].url))
        self.assertEqual(r.headers['Cache-Control'],'no-store')
    async def test_old_attempt_link_rejected_without_upstream(self):
        count=len(self.requests)
        r=await self.client.get('/amazon/?_ha_flow=older-attempt',allow_redirects=False)
        self.assertEqual(r.status,303);self.assertEqual(len(self.requests),count)
        self.assertTrue(self.amazon.authenticating)
    async def test_errors_cannot_be_cached(self):
        for response in (await self.client.post('/amazon/ap/signin',data={'password':'synthetic'}),
                         await self.client.post('/api/login',json={}),
                         await self.client.get('/',headers={'X-Remote-User-Id':'unknown'})):
            self.assertEqual(response.status,403)
            self.assertEqual(response.headers['Cache-Control'],'no-store')
            self.assertEqual(response.headers['Pragma'],'no-cache')
            self.assertEqual(response.headers['Expires'],'0')
    async def test_login_cache_key_changes_on_new_attempt(self):
        previous=self.amazon.auth_url
        await self.amazon.begin('example@example.invalid','amazon.it',self.base)
        self.assertNotEqual(previous,self.amazon.auth_url)
        await self.amazon.cancel();self.assertIsNone(self.amazon.auth_url)
    async def test_multipart_fails_closed(self):
        from aiohttp import FormData
        token=await self.form();count=len(self.requests)
        form=FormData();form.add_field('file',b'synthetic',filename='example.txt');form.add_field(FIELD,token)
        r=await self.client.post('/amazon/ap/signin',data=form)
        self.assertEqual(r.status,415);self.assertEqual(len(self.requests),count)

class FormProtectionTests(unittest.TestCase):
    def test_only_same_proxy_post_forms_receive_nonce(self):
        html='<form method="get" action="/auth/"></form><form method="post" action="https://foreign.invalid/"></form><form method="post" action="/auth/signin"></form><form method="post" action="/api/login"></form>'
        soup=BeautifulSoup(protect_html(html,'synthetic',URL('https://example.invalid/auth/')),'html.parser')
        forms=soup.find_all('form')
        self.assertEqual([len(f.find_all('input')) for f in forms],[0,0,1,0])
    def test_nonce_replaced_without_duplicates(self):
        html='<form method="post"><input name="'+FIELD+'" value="old"></form>'
        soup=BeautifulSoup(protect_html(html,'new',URL('https://example.invalid/auth/')),'html.parser')
        fields=soup.find_all('input',attrs={'name':FIELD})
        self.assertEqual(len(fields),1);self.assertEqual(fields[0]['value'],'new')

    def test_completion_uses_ingress_parent_without_query(self):
        html=completion_html(True,URL('https://example.invalid/api/hassio_ingress/synthetic/amazon/?private=synthetic#fragment'))
        soup=BeautifulSoup(html,'html.parser')
        self.assertEqual(soup.find('a',id='return')['href'],'https://example.invalid/api/hassio_ingress/synthetic/')
        self.assertNotIn('private=',html);self.assertNotIn('fragment',html)
