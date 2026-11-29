"""Exercise the real AlexaProxy HTML/form rewriting with a fake Amazon server."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'alexa_name_sync/app'))
import tempfile
import unittest
import httpx
from aiohttp.test_utils import TestClient, TestServer
from aiohttp import web
from amazon import Amazon
from store import Store

class ProxyTransportTests(unittest.IsolatedAsyncioTestCase):
    async def test_rewrite_and_form_post(self):
        with tempfile.TemporaryDirectory() as directory:
            store=Store(directory);amazon=Amazon(store)
            app=web.Application();app.router.add_route('*','/amazon/{tail:.*}',amazon.handler)
            client=TestClient(TestServer(app));await client.start_server()
            base=str(client.make_url('/api/hassio_ingress/synthetic/amazon/'))
            await amazon.begin('example@example.invalid','amazon.it',base)
            await amazon.proxy.session.aclose()
            requests=[]
            async def upstream(request):
                requests.append(request)
                return httpx.Response(200,headers={'Content-Type':'text/html'},text='<html><form method="post" action="https://www.amazon.com/ap/signin"><input name="password"></form></html>')
            amazon.proxy.session=httpx.AsyncClient(transport=httpx.MockTransport(upstream))
            # Ingress-stripped route is reconstructed before reaching AlexaProxy.
            try:
                response=await client.get('/amazon/',headers={'Sec-Fetch-Mode':'navigate'})
                html=await response.text()
                self.assertEqual(response.status,200)
                self.assertIn(requests[0].url.host, ('www.amazon.it','www.amazon.com'))
                self.assertIn('/api/hassio_ingress/synthetic/amazon/ap/signin',html)
                response=await client.post('/amazon/ap/signin',data={'password':'synthetic-not-real'},headers={'Sec-Fetch-Mode':'navigate'})
                self.assertEqual(response.status,200)
                self.assertEqual(requests[-1].url.path,'/ap/signin')
                self.assertIn(b'synthetic-not-real',requests[-1].content)
                self.assertEqual(amazon.proxy.data,{})
            finally:
                await client.close();await amazon.close();store.close()
