"""Synthetic integration and failure tests; no real account or device."""
import asyncio
from dataclasses import replace
from pathlib import Path
import os
import sys
import tempfile
import unittest
from unittest.mock import AsyncMock, patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'alexa_name_sync/app'))
from planner import Entity, Endpoint
from store import Store
from engine import Engine, group_signature
from ha import HA
from amazon import Amazon, transfer_cookies
from alexapy import AlexaAPI
from server import Runtime, make_app
import aiohttp
from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer, make_mocked_request
from yarl import URL
import httpx
from types import SimpleNamespace
RID='registry-example'; EID='amzn1.alexa.endpoint.example'
class FakeHA:
    def __init__(self):
        self.entities=[Entity(RID,'light.example',('Example Light',))]
        self.dirty=asyncio.Event();self.connected=True
    async def snapshot(self): return self.entities[:]
    async def labels(self): return [{'label_id':'voice_bridge','name':'Voice bridge'}]
    async def is_admin(self,user_id): return user_id=="user-example"
class FakeAmazon:
    auth_url="./amazon/?_ha_flow=synthetic-cache-key"
    def __init__(self):
        self.endpoints=[Endpoint(EID,'appliance-example','Technical Example')]
        self.writes=[];self.valid=True;self.authenticating=False;self.proxy=None;self.base=None
        self.group_rows=[{'groupId':'group-example','name':'Example room','applianceIds':['appliance-example']}]
        self.fail=False;self.wrong_identity=False
    async def inventory(self): return self.endpoints[:]
    async def groups(self): return self.group_rows[:]
    async def rename(self,eid,name):
        self.writes.append((eid,name))
        if self.fail: return False
        self.endpoints=[replace(e,name=name,appliance_id='wrong' if self.wrong_identity else e.appliance_id) if e.endpoint_id==eid else e for e in self.endpoints]
        return True
    async def handler(self,request): return web.Response(text="synthetic")
    async def cancel(self): self.authenticating=False
    def persist_oauth(self): pass
class RuntimeTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.store=Store(self.tmp.name)
        self.ha=FakeHA();self.amazon=FakeAmazon();self.engine=Engine(self.store,self.ha,self.amazon,interval=0)
        self.sleep=patch('engine.asyncio.sleep',new=AsyncMock());self.sleep.start()
    async def asyncTearDown(self):
        self.sleep.stop();self.store.close();self.tmp.cleanup()
    async def enroll(self):
        v=await self.engine.view();await self.engine.enroll(RID,EID,v['revision'])
    def automatic_setup(self):
        self.ha.entities=[replace(self.ha.entities[0],default_name='Technical Example',labels=('voice_bridge',))]
        self.store.set('scope_label','voice_bridge');self.store.set('auto',True);self.store.set('auto_enroll',True)

    async def test_automatic_enrollment_and_subsequent_alias_edit(self):
        self.automatic_setup()
        self.assertEqual(await self.engine.apply(automatic=True),1)
        binding=self.store.get('bindings')[0]
        self.assertEqual(binding['source'],'automatic');self.assertEqual(binding['matched_ha_name'],'Technical Example')
        self.assertEqual(self.store.history()[0]['status'],'verified')
        self.ha.entities=[replace(self.ha.entities[0],aliases=('Second alias',),default_name='Changed HA name')]
        self.assertEqual(await self.engine.apply(automatic=True),1)
        self.assertEqual(self.amazon.endpoints[0].name,'Second alias')
        self.assertEqual(await self.engine.apply(automatic=True),0)

    async def test_auto_enrollment_requires_opt_in_and_scope(self):
        self.automatic_setup();self.store.set('auto_enroll',False)
        self.assertEqual(await self.engine.apply(automatic=True),0);self.assertFalse(self.store.get('bindings',[]))
        self.store.set('auto_enroll',True);self.store.set('scope_label','')
        with self.assertRaisesRegex(ValueError,'automatic_scope_required'):await self.engine.apply(automatic=True)
        self.assertFalse(self.amazon.writes)

    async def test_auto_paused_does_not_enroll_or_write(self):
        self.automatic_setup();self.store.set('auto',False)
        self.assertEqual(await self.engine.apply(automatic=True),0);self.assertFalse(self.store.get('bindings',[]))

    async def test_automatic_ambiguous_and_collision_do_not_enroll(self):
        self.automatic_setup()
        self.amazon.endpoints.append(Endpoint('amzn1.alexa.endpoint.other','other','Different',legacy_name='Technical Example'))
        self.assertEqual(await self.engine.apply(automatic=True),0);self.assertFalse(self.store.get('bindings',[]))
        self.amazon.endpoints[-1]=replace(self.amazon.endpoints[-1],name='Example Light',legacy_name=None)
        self.assertEqual(await self.engine.apply(automatic=True),0);self.assertFalse(self.store.get('bindings',[]))
        self.assertFalse(self.amazon.writes)

    async def test_automatic_rechecks_candidate_before_enrollment(self):
        self.automatic_setup();original=self.engine.view;count=0
        async def changed():
            nonlocal count
            count+=1
            if count==2:self.amazon.endpoints.append(Endpoint('amzn1.alexa.endpoint.new','new','Technical Example'))
            return await original()
        self.engine.view=changed
        self.assertEqual(await self.engine.apply(automatic=True),0);self.assertFalse(self.store.get('bindings',[]));self.assertFalse(self.amazon.writes)

    async def test_manual_exclusion_persists_and_manual_enroll_clears(self):
        self.automatic_setup();self.store.set('binding_exclusions',[RID])
        self.assertEqual(await self.engine.apply(automatic=True),0)
        reopened=Store(self.tmp.name)
        try:self.assertEqual(reopened.get('binding_exclusions'),[RID])
        finally:reopened.close()
        await self.enroll();self.assertEqual(self.store.get('binding_exclusions'),[])
        self.assertEqual(await self.engine.apply(automatic=True),1)

    async def test_pause_during_rate_wait_prevents_write(self):
        self.automatic_setup();await self.enroll()
        async def pause(delay):self.store.set('auto',False)
        with patch('engine.asyncio.sleep',new=pause):
            with self.assertRaisesRegex(ValueError,'automatic_paused'):await self.engine.apply(automatic=True)
        self.assertFalse(self.amazon.writes);self.assertFalse(self.store.history())

    async def test_automatic_failure_preserves_binding_and_requires_recovery(self):
        self.automatic_setup();self.amazon.fail=True
        with self.assertRaises(ValueError):await self.engine.apply(automatic=True)
        self.assertEqual(len(self.store.get('bindings')),1);self.assertTrue(self.store.get('recovery_required'));self.assertFalse(self.store.get('auto'))
        with self.assertRaisesRegex(ValueError,'recovery_review_required'):await self.engine.apply(automatic=True)

    async def test_label_scope_filters_entities_and_keeps_bound_outsiders(self):
        await self.enroll()
        self.ha.entities.append(Entity('other','light.other',('Other',),labels=('voice_bridge',)))
        self.ha.entities.append(Entity('hidden','light.hidden',('Hidden',)))
        await self.engine.set_scope('voice_bridge')
        view=await self.engine.view()
        self.assertEqual({e['registry_id'] for e in view['entities']},{RID,'other'})
        row=next(p for p in view['plans'] if p['registry_id']==RID)
        self.assertEqual(row['reason'],'outside_label_scope')
        self.assertEqual(len(view['bindings']),1)
        await self.engine.apply();self.assertFalse(self.amazon.writes)
    async def test_excluded_catalog_does_not_change_revision_or_allow_enrollment(self):
        await self.engine.set_scope('voice_bridge')
        first=await self.engine.view()
        self.ha.entities.append(Entity('hidden','light.hidden',('Hidden',)))
        second=await self.engine.view()
        self.assertEqual(first['revision'],second['revision'])
        self.assertEqual(len(second['excluded_entities']),2)
        self.assertNotIn('hidden',{p['registry_id'] for p in second['plans']})
        with self.assertRaisesRegex(ValueError,'ambiguous_enrollment'):
            await self.engine.enroll('hidden',EID,second['revision'])
        self.assertEqual(await self.engine.apply(second['revision']),0)
        self.assertFalse(self.amazon.writes)
    async def test_nonlight_enrollment_type_check_and_verified_write(self):
        for domain,cls,typ in [('switch',None,'SMARTPLUG'),('automation',None,'SWITCH'),('cover',None,'INTERIOR_BLIND'),('sensor','temperature','TEMPERATURE_SENSOR'),('binary_sensor','window','CONTACT_SENSOR')]:
            self.store.set('bindings',[])
            self.ha.entities=[Entity(RID,domain+'.example',('Human name',),device_class=cls)]
            self.amazon.endpoints=[Endpoint(EID,'appliance-example','Technical name',types=(typ,))]
            await self.enroll()
            self.assertEqual(await self.engine.apply(),1)
            self.assertEqual(await self.engine.apply(),0)
        self.store.set('bindings',[])
        self.amazon.endpoints=[Endpoint(EID,'appliance-example','Technical name',types=('LIGHT',))]
        with self.assertRaisesRegex(ValueError,'endpoint_identity_or_type_mismatch'):
            await self.enroll()

    async def test_class_change_during_wait_blocks_write(self):
        self.ha.entities=[Entity(RID,'sensor.example',('Temperature',),device_class='temperature')]
        self.amazon.endpoints=[Endpoint(EID,'appliance-example','Technical name',types=('TEMPERATURE_SENSOR',))]
        await self.enroll()
        row=(await self.engine.view())['plans'][0]
        self.ha.entities=[replace(self.ha.entities[0],device_class='power')]
        with self.assertRaisesRegex(ValueError,'unsupported_entity_type'):
            await self.engine._write(row)
        self.assertFalse(self.amazon.writes)

    async def test_suggestions_are_read_only_and_do_not_create_binding(self):
        self.ha.entities=[replace(self.ha.entities[0],default_name='Technical Example')]
        v=await self.engine.view()
        self.assertEqual(v['suggestions'][RID]['endpoint_id'],EID)
        self.assertEqual(v['suggestions'][RID]['status'],'unique')
        self.assertEqual(v['plans'][0]['reason'],'missing_or_ambiguous_binding')
        self.assertEqual(self.store.get('bindings',[]),[])
        self.assertEqual(self.store.history(),[])
        self.assertEqual(await self.engine.apply(v['revision']),0)
        self.assertFalse(self.amazon.writes)

    async def test_scope_change_pauses_auto_and_invalidates_preview(self):
        old=await self.engine.view();self.store.set('auto',True)
        await self.engine.set_scope('voice_bridge')
        self.assertFalse(self.store.get('auto'))
        with self.assertRaisesRegex(ValueError,'stale_preview'):
            await self.engine.enroll(RID,EID,old['revision'])
    async def test_unknown_label_does_not_change_scope(self):
        for invalid in ('missing',None,42):
            with self.assertRaises(ValueError):await self.engine.set_scope(invalid)
        self.assertIsNone(self.store.get('scope_label'));self.assertFalse(self.amazon.writes)
    async def test_removed_label_blocks_enrollment_and_write(self):
        self.ha.entities=[replace(self.ha.entities[0],labels=('voice_bridge',))]
        await self.engine.set_scope('voice_bridge');await self.enroll()
        row=next(p for p in (await self.engine.view())['plans'] if p['action']=='rename')
        self.ha.entities=[replace(self.ha.entities[0],labels=())]
        with self.assertRaisesRegex(ValueError,'entity_outside_label_scope'):
            await self.engine._write(row)
        view=await self.engine.view()
        with self.assertRaisesRegex(ValueError,'ambiguous_enrollment'):
            await self.engine.enroll(RID,EID,view['revision'])
        self.assertFalse(self.amazon.writes)
    async def test_label_filter_persists_in_store(self):
        await self.engine.set_scope('voice_bridge')
        reopened=Store(self.tmp.name)
        try:self.assertEqual(reopened.get('scope_label'),'voice_bridge')
        finally:reopened.close()
    async def test_unfiltered_mode_preserves_existing_lights(self):
        await self.engine.set_scope('')
        view=await self.engine.view()
        self.assertEqual(len(view['entities']),1);self.assertTrue(view['entities'][0]['in_scope'])
    async def test_apply_reports_verified_count_and_noop(self):
        await self.enroll();self.assertEqual(await self.engine.apply(),1)
        self.assertEqual(await self.engine.apply(),0)
    async def test_recovery_old_name_is_verified_not_applied(self):
        await self.enroll();self.amazon.fail=True
        with self.assertRaises(ValueError):await self.engine.apply()
        self.assertEqual(self.store.history()[0]['error'],'write_not_confirmed')
        await self.engine.review_recovery(await self.engine.view())
        self.assertEqual(self.store.history()[0]['status'],'verified_not_applied')
        self.assertFalse(self.store.get('recovery_required'))
    async def test_recovery_changed_groups_cannot_be_cleared(self):
        await self.enroll();self.amazon.fail=True
        with self.assertRaises(ValueError):await self.engine.apply()
        self.amazon.group_rows=[]
        with self.assertRaisesRegex(ValueError,'recovery_unresolved'):
            await self.engine.review_recovery(await self.engine.view())
        self.assertTrue(self.store.get('recovery_required'))
    async def test_recovery_external_name_cannot_be_cleared(self):
        await self.enroll();self.amazon.fail=True
        with self.assertRaises(ValueError):await self.engine.apply()
        self.amazon.endpoints=[replace(self.amazon.endpoints[0],name='External')]
        with self.assertRaisesRegex(ValueError,'recovery_unresolved'):
            await self.engine.review_recovery(await self.engine.view())
        self.assertTrue(self.store.get('recovery_required'))
    async def test_recovery_applied_name_pauses_binding(self):
        await self.enroll();self.amazon.fail=True
        with self.assertRaises(ValueError):await self.engine.apply()
        self.amazon.endpoints=[replace(self.amazon.endpoints[0],name='Example Light')]
        await self.engine.review_recovery(await self.engine.view())
        self.assertEqual(self.store.history()[0]['status'],'verified_after_review')
        self.assertTrue(self.store.get('bindings')[0]['paused'])
        self.assertEqual(self.store.get('bindings')[0]['observed_name'],'Example Light')
    async def test_enrollment_never_writes(self):
        await self.enroll();self.assertEqual(self.amazon.writes,[])
    async def test_stale_enrollment(self):
        v=await self.engine.view();self.ha.entities=[replace(self.ha.entities[0],aliases=('Other',))]
        with self.assertRaisesRegex(ValueError,'stale'): await self.engine.enroll(RID,EID,v['revision'])
    async def test_write_and_idempotence(self):
        await self.enroll();await self.engine.apply();await self.engine.apply()
        self.assertEqual(len(self.amazon.writes),1);self.assertEqual(self.store.history()[0]['status'],'verified')
    async def test_journal_before_network(self):
        await self.enroll();original=self.amazon.rename
        async def checked(eid,name):
            self.assertEqual(self.store.history()[0]['status'],'pending');return await original(eid,name)
        self.amazon.rename=checked;await self.engine.apply()
    async def test_external_change_blocks(self):
        await self.enroll();self.amazon.endpoints=[replace(self.amazon.endpoints[0],name='External')]
        self.assertEqual((await self.engine.view())['plans'][0]['reason'],'external_change_or_paused')
        await self.engine.apply();self.assertEqual(self.amazon.writes,[])
    async def test_alias_edit_after_enrollment(self):
        await self.enroll();await self.engine.apply();self.ha.entities=[replace(self.ha.entities[0],aliases=('New Alias',))]
        await self.engine.apply();self.assertEqual(self.amazon.endpoints[0].name,'New Alias')
    async def test_stale_apply(self):
        await self.enroll();v=await self.engine.view();self.ha.entities=[replace(self.ha.entities[0],aliases=('Changed',))]
        with self.assertRaisesRegex(ValueError,'stale'): await self.engine.apply(v['revision'])
        self.assertFalse(self.amazon.writes)
    async def test_alias_changed_during_rate_wait(self):
        await self.enroll()
        async def changed(delay): self.ha.entities=[replace(self.ha.entities[0],aliases=('Late Edit',))]
        with patch('engine.asyncio.sleep',new=changed):
            with self.assertRaisesRegex(ValueError,'concurrent_alias'):
                await self.engine.apply()
        self.assertFalse(self.amazon.writes)
    async def test_failed_write_pauses(self):
        await self.enroll();self.store.set('auto',True);self.amazon.fail=True
        with self.assertRaises(ValueError): await self.engine.apply()
        self.assertFalse(self.store.get('auto'));self.assertTrue(self.store.get('recovery_required'))
        self.assertEqual(self.store.history()[0]['status'],'uncertain')
    async def test_wrong_identity_readback(self):
        await self.enroll();self.amazon.wrong_identity=True
        with self.assertRaises(ValueError): await self.engine.apply()
        self.assertTrue(self.store.get('recovery_required'))
    async def test_rollback_pauses_binding(self):
        await self.enroll();await self.engine.apply();await self.engine.rollback(self.store.history()[0]['id']);await self.engine.apply()
        self.assertEqual(self.amazon.endpoints[0].name,'Technical Example');self.assertEqual(len(self.amazon.writes),2)
        self.assertTrue(self.store.get('bindings')[0]['paused'])
    async def test_rollback_external_change(self):
        await self.enroll();await self.engine.apply();entry=self.store.history()[0]
        self.amazon.endpoints=[replace(self.amazon.endpoints[0],name='External')]
        with self.assertRaises(ValueError): await self.engine.rollback(entry['id'])
        self.assertEqual(len(self.amazon.writes),1)
    async def test_group_change_requires_recovery(self):
        await self.enroll();original=self.amazon.rename
        async def changed(eid,name):
            result=await original(eid,name);self.amazon.group_rows=[];return result
        self.amazon.rename=changed
        with self.assertRaises(ValueError): await self.engine.apply()
        self.assertTrue(self.store.get('recovery_required'))
    async def test_pending_restart(self):
        self.store.prepare({'example':True});self.store.set('auto',True);self.store.close();self.store=Store(self.tmp.name)
        self.assertFalse(self.store.get('auto'));self.assertTrue(self.store.get('recovery_required'))
        self.assertEqual(self.store.history()[0]['status'],'uncertain_restart')
    async def test_cold_backup_restore(self):
        import shutil
        await self.enroll();await self.engine.apply();self.store.close()
        with tempfile.TemporaryDirectory() as target:
            shutil.copyfile(Path(self.tmp.name)/'state.sqlite3',Path(target)/'state.sqlite3')
            restored=Store(target)
            try:
                self.assertEqual(restored.get('bindings')[0]['endpoint_id'],EID)
                self.assertEqual(restored.history()[0]['status'],'verified')
            finally: restored.close()
        self.store=Store(self.tmp.name)
    async def test_state_survives_clean_restart(self):
        await self.enroll();await self.engine.apply();self.store.close();self.store=Store(self.tmp.name)
        self.assertEqual(self.store.get('bindings')[0]['observed_name'],'Example Light')
        self.assertEqual(self.store.history()[0]['status'],'verified')
        self.assertFalse(self.store.get('recovery_required',False))
    async def test_packaged_planner_matches(self):
        root=Path(__file__).resolve().parents[1]
        self.assertEqual((root/'src/ha_alexa_name_sync/planner.py').read_bytes(),(root/'alexa_name_sync/app/planner.py').read_bytes())
    async def test_permissions(self):
        self.assertEqual(os.stat(self.tmp.name).st_mode&0o777,0o700)
        self.assertEqual(os.stat(Path(self.tmp.name)/'state.sqlite3').st_mode&0o777,0o600)
    async def test_group_order(self):
        self.assertEqual(group_signature([{'groupId':'x','applianceIds':['b','a']}]),group_signature([{'groupId':'x','applianceIds':['a','b']}]))
    async def test_alias_removal(self):
        await self.enroll();self.ha.entities=[replace(self.ha.entities[0],aliases=())];await self.engine.apply();self.assertFalse(self.amazon.writes)
    async def test_serialized_apply(self):
        await self.enroll();await asyncio.gather(self.engine.apply(),self.engine.apply());self.assertEqual(len(self.amazon.writes),1)
class WebTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.store=Store(self.tmp.name);self.runtime=Runtime(self.store,FakeHA(),FakeAmazon())
        self.client=TestClient(TestServer(make_app(self.runtime,trusted=('127.0.0.1',))),headers={'X-Remote-User-Id':'user-example'});await self.client.start_server()
    async def asyncTearDown(self):
        await self.client.close();self.store.close();self.tmp.cleanup()
    def headers(self): return {'X-CSRF-Token':self.runtime.csrf,'Origin':'http://example.invalid','X-Browser-Origin':'http://example.invalid'}
    async def test_full_auto_api_requires_scope_and_explicit_opt_in(self):
        v=await self.runtime.engine.view()
        response=await self.client.post('/api/auto',json={'enabled':True,'auto_enroll':True,'revision':v['revision']},headers=self.headers())
        self.assertEqual(response.status,409);self.assertEqual((await response.json())['error'],'automatic_scope_required')
        self.assertFalse(self.store.get('auto',False));self.assertFalse(self.store.get('auto_enroll',False))
        self.store.set('scope_label','voice_bridge');v=await self.runtime.engine.view()
        response=await self.client.post('/api/auto',json={'enabled':True,'auto_enroll':True,'revision':v['revision']},headers=self.headers())
        self.assertEqual(response.status,200);self.assertTrue(self.store.get('auto'));self.assertTrue(self.store.get('auto_enroll'))
        self.assertTrue(self.runtime.ha.dirty.is_set());self.assertFalse(self.runtime.amazon.writes)
        status=await (await self.client.get('/api/status')).json()
        self.assertEqual(status['sync_interval_seconds'],300);self.assertTrue(status['auto_enroll'])

    async def test_remove_binding_excludes_reenrollment(self):
        v=await self.runtime.engine.view();await self.runtime.engine.enroll(RID,EID,v['revision']);v=await self.runtime.engine.view()
        response=await self.client.post('/api/remove',json={'registry_id':RID,'revision':v['revision']},headers=self.headers())
        self.assertEqual(response.status,200);self.assertEqual(self.store.get('bindings'),[]);self.assertEqual(self.store.get('binding_exclusions'),[RID])

    async def test_non_admin_denied(self):
        r=await self.client.get('/',headers={'X-Remote-User-Id':'non-admin'})
        self.assertEqual(r.status,403)
    async def test_missing_origin_with_csrf_and_browser_origin(self):
        headers=self.headers();headers.pop('Origin')
        r=await self.client.post('/api/auto',json={'enabled':False},headers=headers)
        self.assertEqual(r.status,200)
    async def test_opaque_origin_with_csrf_and_browser_origin(self):
        headers=dict(self.headers(),Origin='null')
        r=await self.client.post('/api/auto',json={'enabled':False},headers=headers)
        self.assertEqual(r.status,200)
    async def test_missing_origin_still_requires_csrf(self):
        r=await self.client.post('/api/auto',json={'enabled':False},headers={'X-Browser-Origin':'http://example.invalid'})
        self.assertEqual(r.status,403)
    async def test_conflicting_origin_rejected(self):
        headers=dict(self.headers(),Origin='https://foreign.invalid')
        r=await self.client.post('/api/auto',json={'enabled':False},headers=headers)
        self.assertEqual(r.status,403)
    async def test_cross_site_rejected(self):
        headers=dict(self.headers(),**{'Sec-Fetch-Site':'cross-site'})
        r=await self.client.post('/api/auto',json={'enabled':False},headers=headers)
        self.assertEqual(r.status,403)
    async def test_login_without_origin_uses_checked_browser_context(self):
        self.runtime.amazon.begin=AsyncMock()
        headers=self.headers();headers.pop('Origin');headers['X-Ingress-Path']='/api/hassio_ingress/synthetic'
        r=await self.client.post('/api/login',json={'email':'example@example.invalid','market':'amazon.it'},headers=headers)
        self.assertEqual(r.status,200)
        self.runtime.amazon.begin.assert_awaited_once_with('example@example.invalid','amazon.it','http://example.invalid/api/hassio_ingress/synthetic/amazon/')
    async def test_invalid_browser_origin_rejected(self):
        for origin in ('null','file:///tmp/example','https://user:password@example.invalid','https://example.invalid/path','https://example.invalid?x=1'):
            headers=self.headers();headers.pop('Origin');headers['X-Browser-Origin']=origin
            r=await self.client.post('/api/auto',json={'enabled':False},headers=headers)
            self.assertEqual(r.status,403,origin)
    async def test_native_form_rejects_foreign_referer(self):
        self.runtime.amazon.authenticating=True;self.runtime.amazon.base=URL('http://example.invalid/auth/')
        r=await self.client.post('/amazon/ap/signin',data={'synthetic':'only'},headers={'Referer':'http://example.invalid/auth/'})
        self.assertEqual(r.status,200)
        r=await self.client.post('/amazon/ap/signin',data={'synthetic':'only'},headers={'Referer':'http://foreign.invalid/auth/'})
        self.assertEqual(r.status,403)
    async def test_label_selection_api_is_read_only_and_csrf_protected(self):
        r=await self.client.get('/api/labels');self.assertEqual(r.status,200)
        self.assertEqual((await r.json())[0]['label_id'],'voice_bridge')
        r=await self.client.post('/api/scope',json={'label':'voice_bridge'})
        self.assertEqual(r.status,403);self.assertIsNone(self.store.get('scope_label'))
        r=await self.client.post('/api/scope',json={'label':'voice_bridge'},headers=self.headers())
        self.assertEqual(r.status,200);self.assertEqual(self.store.get('scope_label'),'voice_bridge')
        self.assertFalse(self.runtime.amazon.writes)
    async def test_invalid_scope_does_not_fall_back_to_all(self):
        self.store.set('scope_label','voice_bridge')
        r=await self.client.post('/api/scope',json={'label':'nonexistent'},headers=self.headers())
        self.assertEqual(r.status,409);self.assertEqual(self.store.get('scope_label'),'voice_bridge')
    async def test_ui_modules_require_ingress_and_have_javascript_mime(self):
        for name in ('ui.mjs','i18n.mjs','confirmation.mjs','navigation.mjs'):
            r=await self.client.get('/'+name);self.assertEqual(r.status,200)
            self.assertIn('text/javascript',r.headers['Content-Type'])
            self.assertEqual(r.headers['Cache-Control'],'no-store')
        r=await self.client.get('/server.py');self.assertEqual(r.status,404)
    async def test_apply_json_has_verified_count(self):
        view=await self.runtime.engine.view()
        await self.runtime.engine.enroll(RID,EID,view['revision']);view=await self.runtime.engine.view()
        r=await self.client.post('/api/apply',json={'revision':view['revision']},headers=self.headers())
        self.assertEqual(r.status,200);self.assertEqual((await r.json())['verified'],1)
    async def test_safe_error_code_visible_without_exception_details(self):
        self.runtime.engine.view=AsyncMock(side_effect=ValueError('groups_unavailable'))
        r=await self.client.get('/api/preview');self.assertEqual((await r.json())['error'],'groups_unavailable')
    async def test_no_csrf(self):
        r=await self.client.post('/api/auto',json={'enabled':True});self.assertEqual(r.status,403)
    async def test_get_cannot_write(self):
        self.assertEqual((await self.client.get('/api/apply')).status,405)
    async def test_pause_offline(self):
        self.store.set('auto',True);self.runtime.amazon.inventory=AsyncMock(side_effect=ValueError('offline'))
        r=await self.client.post('/api/auto',json={'enabled':False},headers=self.headers());self.assertEqual(r.status,200);self.assertFalse(self.store.get('auto'))
    async def test_status_hides_secrets(self):
        self.store.set('account',{'email':'private@example.invalid'});self.store.set('oauth',{'access_token':'synthetic-secret'})
        body=await (await self.client.get('/api/status')).text();self.assertNotIn('private@',body);self.assertNotIn('synthetic-secret',body)
    async def test_ui_escaping(self):
        r=await self.client.get('/');self.assertNotIn('innerHTML',await r.text());self.assertEqual(r.headers['Cache-Control'],'no-store')
    async def test_auth_blocks_writer(self):
        self.runtime.amazon.authenticating=True;self.runtime.amazon.base=URL('http://example.invalid/auth/')
        r=await self.client.post('/api/apply',json={},headers=self.headers());self.assertEqual(r.status,409)
    async def test_peer_cannot_spoof(self):
        client=TestClient(TestServer(make_app(self.runtime)));await client.start_server()
        try: self.assertEqual((await client.get('/',headers={'X-Forwarded-For':'172.30.32.2'})).status,403)
        finally: await client.close()
    async def test_sanitized_exception(self):
        self.runtime.engine.view=AsyncMock(side_effect=RuntimeError('SECRET-AUTH-URL'))
        r=await self.client.get('/api/preview');self.assertEqual(r.status,409);self.assertNotIn('SECRET',await r.text())
    async def test_enrollment_http(self):
        v=await (await self.client.get('/api/preview')).json()
        r=await self.client.post('/api/enroll',json={'registry_id':RID,'endpoint_id':EID,'revision':v['revision']},headers=self.headers());self.assertEqual(r.status,200)
class HATests(unittest.IsolatedAsyncioTestCase):
    async def test_extended_registry(self):
        commands=[]
        async def handler(request):
            ws=web.WebSocketResponse();await ws.prepare(request);await ws.send_json({'type':'auth_required'})
            auth=await ws.receive_json();self.assertEqual(auth['access_token'],'synthetic-token');await ws.send_json({'type':'auth_ok'})
            async for message in ws:
                row=message.json();commands.append(row['type'])
                result=[{'entity_id':'light.example','attributes':{'friendly_name':'Default lamp','private_attribute':'not exported'}}] if row['type']=='get_states' else [{'entity_id':'light.example'}] if row['type'].endswith('/list') else {'light.example':{'id':RID,'entity_id':'light.example','aliases':[None,'Example'],'disabled_by':None}}
                await ws.send_json({'id':row['id'],'type':'result','success':True,'result':result})
            return ws
        app=web.Application();app.router.add_get('/ws',handler);server=TestServer(app);await server.start_server()
        try:
            async with aiohttp.ClientSession() as session:
                ha=HA(session,'synthetic-token',str(server.make_url('/ws')));entities=await ha.snapshot()
                self.assertEqual(entities[0].aliases,(None,'Example'));self.assertEqual(entities[0].default_name,'Default lamp');self.assertNotIn('private_attribute',repr(entities[0]));self.assertEqual(commands,['config/entity_registry/list','get_states','config/entity_registry/get_entries'])
        finally: await server.close()
class AuthTests(unittest.IsolatedAsyncioTestCase):
    async def test_pinned_alexapy_contract(self):
        from alexapy import AlexaAPI,AlexaLogin,AlexaProxy
        for method in ('get_devices_gql','get_appliance_groups','set_endpoint_friendly_name'):
            self.assertTrue(callable(getattr(AlexaAPI,method,None)),method)
        self.assertTrue(callable(getattr(AlexaProxy,'all_handler',None)))
        self.assertTrue(callable(getattr(AlexaLogin,'test_loggedin',None)))
    async def test_rename_preserves_safe_rejection_reason(self):
        with tempfile.TemporaryDirectory() as d:
            store=Store(d);amazon=Amazon(store);amazon.valid=True;amazon.login=SimpleNamespace()
            response=SimpleNamespace(status=200,json=AsyncMock(return_value={'errors':[{'message':'private synthetic text'}]}))
            with patch.object(AlexaAPI,'_static_request',AsyncMock(return_value=response)):
                with self.assertRaisesRegex(ValueError,'amazon_write_rejected'):
                    await amazon.rename('amzn1.alexa.endpoint.synthetic','Human Light')
            store.close()
    async def test_rename_requires_mutation_result(self):
        with tempfile.TemporaryDirectory() as d:
            store=Store(d);amazon=Amazon(store);amazon.valid=True;amazon.login=SimpleNamespace()
            response=SimpleNamespace(status=200,json=AsyncMock(return_value={'data':{'setEndpointFriendlyName':{'endpoint':{'id':'amzn1.alexa.endpoint.synthetic','friendlyName':'Human Light'}}}}))
            with patch.object(AlexaAPI,'_static_request',AsyncMock(return_value=response)):
                self.assertTrue(await amazon.rename('amzn1.alexa.endpoint.synthetic','Human Light'))
            store.close()
    async def test_inventory_uses_primary_name_over_legacy(self):
        with tempfile.TemporaryDirectory() as d:
            store=Store(d);amazon=Amazon(store);amazon.valid=True;amazon.login=SimpleNamespace()
            row={'id':'amzn1.alexa.endpoint.synthetic','friendlyName':'Human name','legacyAppliance':{'applianceId':'legacy-synthetic','friendlyName':'Technical name','applianceTypes':['LIGHT']}}
            response=SimpleNamespace(json=AsyncMock(return_value={'data':{'endpoints':{'items':[row]}}}))
            with patch.object(AlexaAPI,'_static_request',AsyncMock(return_value=response)):
                result=await amazon.inventory()
            self.assertEqual(result[0].name,'Human name');self.assertEqual(result[0].name_source,'endpoint');self.assertEqual(result[0].legacy_name,'Technical name');store.close()
    async def test_inventory_falls_back_when_primary_query_unsupported(self):
        with tempfile.TemporaryDirectory() as d:
            store=Store(d);amazon=Amazon(store);amazon.valid=True;amazon.login=SimpleNamespace()
            row={'id':'amzn1.alexa.endpoint.synthetic','legacyAppliance':{'applianceId':'legacy-synthetic','friendlyName':'Legacy name','applianceTypes':['LIGHT']}}
            response=SimpleNamespace(json=AsyncMock(return_value={'errors':[{'message':'unsupported synthetic field'}]}))
            with patch.object(AlexaAPI,'_static_request',AsyncMock(return_value=response)),patch.object(AlexaAPI,'get_devices_gql',AsyncMock(return_value=[row])):
                result=await amazon.inventory()
            self.assertEqual(result[0].name,'Legacy name');self.assertEqual(result[0].name_source,'legacy');store.close()
    async def test_scoped_cookies(self):
        async with aiohttp.ClientSession() as session:
            proxy=SimpleNamespace(session=SimpleNamespace(cookies=httpx.Cookies()))
            for domain,value in [('.amazon.it','regional'),('.amazon.com','global'),('.example.invalid','foreign')]: proxy.session.cookies.set('session-id',value,domain=domain,path='/')
            transfer_cookies(SimpleNamespace(session=session),proxy,'amazon.it')
            self.assertEqual(session.cookie_jar.filter_cookies(URL('https://www.amazon.it'))['session-id'].value,'regional')
            self.assertEqual(session.cookie_jar.filter_cookies(URL('https://www.amazon.com'))['session-id'].value,'global')
            self.assertFalse(session.cookie_jar.filter_cookies(URL('https://example.invalid')))
    async def test_cvf_not_success(self):
        with tempfile.TemporaryDirectory() as d:
            s=Store(d);a=Amazon(s);self.assertIsNone(await a.completed(SimpleNamespace(url='https://www.amazon.it/ap/cvf/verify'),{},{}));self.assertFalse(a.valid);s.close()
    async def test_validation_required(self):
        with tempfile.TemporaryDirectory() as d:
            s=Store(d);s.set('account',{'market':'amazon.it'});a=Amazon(s);a.base=URL('https://example.invalid/api/hassio_ingress/synthetic/amazon/')
            a.login=SimpleNamespace(session=SimpleNamespace(cookie_jar=None),test_loggedin=AsyncMock(return_value=False),finalize_login=AsyncMock())
            a.proxy=SimpleNamespace(session=SimpleNamespace(cookies=httpx.Cookies()))
            text=await a.completed(SimpleNamespace(url='https://www.amazon.it/ap/maplanding?openid.oa2.authorization_code=synthetic'),{}, {})
            self.assertIn('non convalidato',text);self.assertFalse(a.valid);a.login.finalize_login.assert_not_awaited();s.close()
    async def test_proxy_ingress_path(self):
        import time
        with tempfile.TemporaryDirectory() as d:
            s=Store(d);a=Amazon(s);a.base=URL('https://example.invalid/api/hassio_ingress/synthetic/amazon/');a.deadline=time.monotonic()+60
            async def handler(request):
                self.assertEqual(str(request.url),'https://example.invalid/api/hassio_ingress/synthetic/amazon/ap/signin?q=1');return web.Response(text='synthetic')
            a.proxy=SimpleNamespace(all_handler=handler,data={'password':'synthetic'},query={},last_resp=None)
            await a.handler(make_mocked_request('GET','/amazon/ap/signin?q=1',match_info={'tail':'ap/signin'}));self.assertFalse(a.proxy.data);s.close()
if __name__=='__main__': unittest.main()
