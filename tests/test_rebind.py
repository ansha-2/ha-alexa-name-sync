"""Synthetic replacement identity checks. No external accounts."""
import unittest
from dataclasses import replace
import test_runtime as fixture
class ReplacementTests(unittest.IsolatedAsyncioTestCase):
    asyncSetUp=fixture.RuntimeTests.asyncSetUp
    asyncTearDown=fixture.RuntimeTests.asyncTearDown
    async def lost(self,paused=False):
        v=await self.engine.view();await self.engine.enroll(fixture.RID,fixture.EID,v['revision'])
        if paused:
            b=self.store.get('bindings');b[0]['paused']=True;self.store.set('bindings',b)
        self.amazon.endpoints=[replace(self.amazon.endpoints[0],endpoint_id='amzn1.alexa.endpoint.replacement',appliance_id='new-appliance')]
        return await self.engine.view()
    async def test_confirmed_atomic_replacement_keeps_pause_history_and_others(self):
        v=await self.lost(paused=True);old=v['bindings'][0].copy();other=dict(registry_id='other',endpoint_id='other-id',appliance_id='other-appliance',observed_name='Other',paused=False)
        self.store.set('bindings',v['bindings']+[other]);v=await self.engine.view();history=self.store.history()
        await self.engine.rebind(fixture.RID,'amzn1.alexa.endpoint.replacement',v['revision'])
        b=self.store.get('bindings');self.assertEqual(len(b),2);self.assertEqual(b[1],other);self.assertTrue(b[0]['paused']);self.assertEqual(b[0]['previous_identity']['endpoint_id'],old['endpoint_id']);self.assertEqual(b[0]['endpoint_id'],'amzn1.alexa.endpoint.replacement');self.assertEqual(self.store.history(),history);self.assertFalse(self.amazon.writes)
    async def test_old_endpoint_still_present_is_not_missing(self):
        v=await self.lost();self.amazon.endpoints.append(fixture.Endpoint(fixture.EID,'old','Old'));v=await self.engine.view()
        with self.assertRaisesRegex(ValueError,'binding_not_missing'):await self.engine.rebind(fixture.RID,'amzn1.alexa.endpoint.replacement',v['revision'])
    async def test_duplicate_old_endpoint_cannot_be_replaced(self):
        v=await self.lost();self.amazon.endpoints.extend([fixture.Endpoint(fixture.EID,'old','Old')]*2);v=await self.engine.view()
        with self.assertRaisesRegex(ValueError,'binding_not_missing'):await self.engine.rebind(fixture.RID,'amzn1.alexa.endpoint.replacement',v['revision'])
    async def test_wrong_type(self):
        v=await self.lost();self.amazon.endpoints=[replace(self.amazon.endpoints[0],types=('HUB',))];v=await self.engine.view()
        with self.assertRaisesRegex(ValueError,'type_mismatch'):await self.engine.rebind(fixture.RID,'amzn1.alexa.endpoint.replacement',v['revision'])
    async def test_occupied_appliance(self):
        v=await self.lost();self.store.set('bindings',v['bindings']+[dict(registry_id='other',endpoint_id='another',appliance_id='new-appliance',observed_name='Other')]);v=await self.engine.view()
        with self.assertRaisesRegex(ValueError,'replacement_already_bound'):await self.engine.rebind(fixture.RID,'amzn1.alexa.endpoint.replacement',v['revision'])
    async def test_duplicate_new_appliance(self):
        v=await self.lost();self.amazon.endpoints.append(replace(self.amazon.endpoints[0],endpoint_id='duplicate'));v=await self.engine.view()
        with self.assertRaisesRegex(ValueError,'ambiguous_enrollment'):await self.engine.rebind(fixture.RID,'amzn1.alexa.endpoint.replacement',v['revision'])
    async def test_scope_and_disabled_guards(self):
        await self.lost();self.ha.entities=[replace(self.ha.entities[0],enabled=False)];v=await self.engine.view()
        with self.assertRaisesRegex(ValueError,'ambiguous_enrollment'):await self.engine.rebind(fixture.RID,'amzn1.alexa.endpoint.replacement',v['revision'])
        self.ha.entities=[replace(self.ha.entities[0],enabled=True)];self.store.set('scope_label','voice_bridge');v=await self.engine.view()
        with self.assertRaisesRegex(ValueError,'ambiguous_enrollment'):await self.engine.rebind(fixture.RID,'amzn1.alexa.endpoint.replacement',v['revision'])
    async def test_recovery_and_stale_guard(self):
        v=await self.lost()
        with self.assertRaisesRegex(ValueError,'stale_preview'):await self.engine.rebind(fixture.RID,'amzn1.alexa.endpoint.replacement','old')
        self.store.set('recovery_required',True)
        with self.assertRaisesRegex(ValueError,'recovery_review_required'):await self.engine.rebind(fixture.RID,'amzn1.alexa.endpoint.replacement',v['revision'])
    async def test_second_snapshot_changed(self):
        v=await self.lost();original=self.engine.view;calls=0
        async def change():
            nonlocal calls
            calls+=1
            if calls==2:self.amazon.endpoints=[replace(self.amazon.endpoints[0],name='Changed')]
            return await original()
        self.engine.view=change
        with self.assertRaisesRegex(ValueError,'stale_preview'):await self.engine.rebind(fixture.RID,'amzn1.alexa.endpoint.replacement',v['revision'])
        self.assertEqual(self.store.get('bindings')[0]['endpoint_id'],fixture.EID)
    async def test_automatic_name_replacement_and_verified_rename(self):
        v=await self.lost();self.ha.entities=[replace(self.ha.entities[0],labels=('voice_bridge',),default_name='Technical Example')];self.store.set('scope_label','voice_bridge');self.store.set('auto',True);self.store.set('auto_enroll',True)
        self.assertEqual(await self.engine.apply(automatic=True),1);self.assertEqual(self.store.get('bindings')[0]['endpoint_id'],'amzn1.alexa.endpoint.replacement');self.assertEqual(self.store.get('bindings')[0]['source'],'automatic_replacement');self.assertEqual(self.store.get('bindings')[0]['previous_identity']['endpoint_id'],fixture.EID);self.assertEqual(self.amazon.writes,[('amzn1.alexa.endpoint.replacement','Example Light')])
    async def test_auto_replacement_respects_pause_and_opt_in(self):
        await self.lost();self.ha.entities=[replace(self.ha.entities[0],labels=('voice_bridge',),default_name='Technical Example')];self.store.set('scope_label','voice_bridge');self.store.set('auto',True)
        self.assertEqual(await self.engine.apply(automatic=True),0)
        self.store.set('auto_enroll',True);b=self.store.get('bindings');b[0]['paused']=True;self.store.set('bindings',b)
        self.assertEqual(await self.engine.apply(automatic=True),0);self.assertEqual(self.store.get('bindings')[0]['endpoint_id'],fixture.EID)
    async def test_auto_duplicate_name_is_blocked(self):
        await self.lost();self.ha.entities=[replace(self.ha.entities[0],labels=('voice_bridge',),default_name='Technical Example')];self.store.set('scope_label','voice_bridge');self.store.set('auto',True);self.store.set('auto_enroll',True)
        self.amazon.endpoints.append(replace(self.amazon.endpoints[0],endpoint_id='copy',appliance_id='copy-app'))
        v=await self.engine.view();self.assertEqual(v['replacement_candidates'][fixture.RID]['reason'],'duplicate_alexa_names');self.assertEqual(await self.engine.apply(automatic=True),0);self.assertFalse(self.amazon.writes)
    async def test_auto_changed_second_snapshot_does_not_replace(self):
        await self.lost();self.ha.entities=[replace(self.ha.entities[0],labels=('voice_bridge',),default_name='Technical Example')];self.store.set('scope_label','voice_bridge');self.store.set('auto',True);self.store.set('auto_enroll',True)
        initial=await self.engine.view();self.amazon.endpoints=[replace(self.amazon.endpoints[0],name='Different')]
        async with self.engine.lock:await self.engine._automatic_rebind(initial)
        self.assertEqual(self.store.get('bindings')[0]['endpoint_id'],fixture.EID);self.assertFalse(self.amazon.writes)
class ReplacementWebTests(unittest.IsolatedAsyncioTestCase):
    asyncSetUp=fixture.WebTests.asyncSetUp
    asyncTearDown=fixture.WebTests.asyncTearDown
    headers=fixture.WebTests.headers
    async def test_confirmed_api_requires_csrf_and_sets_reconcile_event(self):
        e=self.runtime.engine;v=await e.view();await e.enroll(fixture.RID,fixture.EID,v['revision']);self.runtime.amazon.endpoints=[replace(self.runtime.amazon.endpoints[0],endpoint_id='amzn1.alexa.endpoint.replacement',appliance_id='new')];v=await e.view();data=dict(registry_id=fixture.RID,endpoint_id='amzn1.alexa.endpoint.replacement',revision=v['revision'])
        response=await self.client.post('/api/rebind',json=data);self.assertEqual(response.status,403)
        response=await self.client.post('/api/rebind',json=data,headers=self.headers());self.assertEqual(response.status,200);self.assertTrue(self.runtime.ha.dirty.is_set());self.assertFalse(self.runtime.amazon.writes)
