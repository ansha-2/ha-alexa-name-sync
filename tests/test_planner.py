"""Synthetic inputs only: no HOME device IDs or network credentials."""
from dataclasses import replace
import unittest
from ha_alexa_name_sync.planner import (
    Action, Binding, Entity, Endpoint, plan_all, primary_alias, suggest_bindings, automatic_candidates,
)

ENTITY = Entity("registry-synthetic", "light.living_room", ("Living room light",))
ENDPOINT = Endpoint("amzn1.alexa.endpoint.synthetic", "appliance-synthetic", "Technical light")
BINDING = Binding(ENTITY.registry_id, ENDPOINT.endpoint_id, ENDPOINT.appliance_id)


class AliasTests(unittest.TestCase):
    def test_first_alias_only(self):
        self.assertEqual(primary_alias(("Living room light", "Other name")), "Living room light")

    def test_default_does_not_silently_select_second(self):
        self.assertIsNone(primary_alias((None, "Living room light")))

    def test_empty(self):
        for aliases in [(), ("",), ("  ",), (None,)]:
            self.assertIsNone(primary_alias(aliases))

    def test_whitespace_normalization(self):
        self.assertEqual(primary_alias((" Living  room light ",)), "Living room light")

    def test_markers_rejected(self):
        for value in ["Light#", "alexa_name", "Light\nroom", "Light\x00", "a" * 129]:
            with self.assertRaises(ValueError): primary_alias((value,))

    def test_unordered_input_rejected(self):
        for value in [{"Lamp", "Light"}, ["Lamp"], "Lamp"]:
            with self.assertRaises(ValueError): primary_alias(value)

    def test_invalid_type_rejected(self):
        with self.assertRaises(ValueError): primary_alias((42,))


class PlannerTests(unittest.TestCase):
    def one(self, entity=ENTITY, endpoints=None, bindings=None):
        return plan_all([entity], [ENDPOINT] if endpoints is None else endpoints,
                        [BINDING] if bindings is None else bindings)[0]

    def test_rename_plan(self):
        p = self.one()
        self.assertEqual(p.action, Action.RENAME)
        self.assertEqual(p.expected_name, ENDPOINT.name)
        self.assertEqual(p.desired_name, "Living room light")

    def test_idempotence(self):
        self.assertEqual(self.one(endpoints=[replace(ENDPOINT, name="Living room light")]).action,
                         Action.UNCHANGED)

    def test_alias_removal_keeps_name(self):
        self.assertEqual(self.one(replace(ENTITY, aliases=())).action, Action.NO_ALIAS)

    def test_no_fuzzy_enrollment(self):
        self.assertEqual(self.one(bindings=[]).reason, "missing_or_ambiguous_binding")

    def test_stale_appliance(self):
        self.assertEqual(self.one(endpoints=[replace(ENDPOINT, appliance_id="changed")]).reason,
                         "endpoint_identity_or_type_mismatch")

    def test_missing_endpoint(self):
        self.assertEqual(self.one(endpoints=[]).reason, "missing_or_ambiguous_endpoint")

    def test_echo_not_a_light(self):
        self.assertEqual(self.one(endpoints=[replace(ENDPOINT, types=("ECHO",))]).action, Action.BLOCKED)

    def test_collision_casefold(self):
        other = Endpoint("amzn1.alexa.endpoint.other", "other", "LIVING ROOM LIGHT")
        self.assertEqual(self.one(endpoints=[ENDPOINT, other]).reason, "existing_name_collision")

    def test_shared_endpoint(self):
        other = replace(BINDING, registry_id="other-registry")
        self.assertEqual(self.one(bindings=[BINDING, other]).reason, "endpoint_bound_more_than_once")

    def test_duplicate_binding(self):
        self.assertEqual(self.one(bindings=[BINDING, BINDING]).action, Action.BLOCKED)

    def test_duplicate_requested_name(self):
        other = replace(ENTITY, registry_id="other", aliases=("LIVING ROOM LIGHT",))
        result = plan_all([ENTITY, other], [ENDPOINT], [BINDING])
        self.assertEqual(result[0].reason, "duplicate_requested_name")

    def test_duplicate_registry(self):
        self.assertTrue(all(p.action == Action.BLOCKED for p in
                            plan_all([ENTITY, ENTITY], [ENDPOINT], [BINDING])))

    def test_legacy_id_blocked(self):
        self.assertEqual(self.one(bindings=[replace(BINDING, endpoint_id="legacy")]).reason,
                         "invalid_endpoint_identity")

    def test_duplicate_appliance_blocked(self):
        other = replace(ENDPOINT, endpoint_id="amzn1.alexa.endpoint.duplicate")
        self.assertEqual(self.one(endpoints=[ENDPOINT, other]).reason, "appliance_identity_ambiguous")

    def test_disabled_entity(self):
        self.assertEqual(self.one(replace(ENTITY, enabled=False)).reason, 'entity_disabled')

    def test_all_bridge_type_families(self):
        cases=[('light',None,'LIGHT'),('switch',None,'SMARTPLUG'),
               ('automation',None,'SMARTPLUG'),('cover',None,'INTERIOR_BLIND'),
               ('sensor','temperature','TEMPERATURE_SENSOR'),
               ('binary_sensor','door','CONTACT_SENSOR')]
        for domain,cls,typ in cases:
            entity=replace(ENTITY,entity_id=domain+'.example',device_class=cls)
            self.assertEqual(self.one(entity,endpoints=[replace(ENDPOINT,types=(typ,))]).action,Action.RENAME)
            self.assertEqual(self.one(entity,endpoints=[replace(ENDPOINT,types=('ECHO',))]).reason,'endpoint_identity_or_type_mismatch')

    def test_unknown_sensor_classes_fail_closed(self):
        for cls in [None,'power','energy','unknown']:
            self.assertEqual(self.one(replace(ENTITY,entity_id='sensor.example',device_class=cls)).reason,'unsupported_entity_type')

    def test_inputs_unchanged(self):
        entities, endpoints, bindings = [ENTITY], [ENDPOINT], [BINDING]
        before = repr((entities, endpoints, bindings))
        plan_all(entities, endpoints, bindings)
        self.assertEqual(repr((entities, endpoints, bindings)), before)


class SuggestionTests(unittest.TestCase):
    def one(self, entity=None, endpoints=None, bindings=None):
        e=entity or replace(ENTITY,default_name='Technical light')
        return suggest_bindings([e],[ENDPOINT] if endpoints is None else endpoints,bindings or []).get(e.registry_id)

    def test_exact_default_case_and_whitespace_normalization(self):
        self.assertEqual(self.one(replace(ENTITY,default_name=' technical  LIGHT '))['endpoint_id'],ENDPOINT.endpoint_id)
        self.assertEqual(self.one()['basis'],'ha_default')

    def test_alias_and_legacy_fallback(self):
        self.assertEqual(self.one(endpoints=[replace(ENDPOINT,name='Living room light')])['basis'],'ha_alias')
        self.assertEqual(self.one(endpoints=[replace(ENDPOINT,name='Renamed light',legacy_name='Technical light')])['basis'],'alexa_legacy')

    def test_current_name_precedes_legacy(self):
        other=replace(ENDPOINT,endpoint_id=ENDPOINT.endpoint_id+'other',appliance_id='other',name='New name',legacy_name='Technical light')
        self.assertEqual(self.one(endpoints=[ENDPOINT,other])['endpoint_id'],ENDPOINT.endpoint_id)

    def test_duplicate_names_and_identity_are_ambiguous(self):
        for other in [replace(ENDPOINT,endpoint_id=ENDPOINT.endpoint_id+'other',appliance_id='other'),ENDPOINT,replace(ENDPOINT,endpoint_id=ENDPOINT.endpoint_id+'other',name='Other name')]:
            self.assertEqual(self.one(endpoints=[ENDPOINT,other])['status'],'ambiguous')

    def test_shared_candidate_is_never_selected(self):
        e=replace(ENTITY,default_name='Technical light');other=replace(e,registry_id='other',entity_id='light.other')
        result=suggest_bindings([e,other],[ENDPOINT],[])
        self.assertTrue(all(r['status']=='ambiguous' for r in result.values()))

    def test_no_partial_matching_or_type_guess(self):
        for name in [None,'Technical','Technical_light','Unrelated name']:
            self.assertEqual(self.one(replace(ENTITY,default_name=name))['status'],'no_match')
        self.assertEqual(self.one(endpoints=[replace(ENDPOINT,types=('ECHO',))])['status'],'no_match')

    def test_bound_disabled_outside_and_duplicate_registry_are_not_suggested(self):
        self.assertIsNone(self.one(bindings=[BINDING]))
        self.assertIsNone(self.one(replace(ENTITY,enabled=False)))
        self.assertIsNone(self.one(replace(ENTITY,in_scope=False)))
        self.assertEqual(suggest_bindings([ENTITY,ENTITY],[ENDPOINT],[]),{})
        self.assertEqual(self.one(bindings=[replace(BINDING,registry_id='other')])['status'],'no_match')

    def test_no_binding_or_plan_is_created(self):
        e=replace(ENTITY,default_name='Technical light');eps=[ENDPOINT];bindings=[]
        self.assertEqual(suggest_bindings([e],eps,bindings)[e.registry_id]['status'],'unique')
        self.assertEqual(bindings,[])
        self.assertEqual(plan_all([e],eps,bindings)[0].reason,'missing_or_ambiguous_binding')


if __name__ == "__main__":
    unittest.main()


class AutomaticCandidateTests(unittest.TestCase):
    def setUp(self):
        self.entity = replace(ENTITY, default_name='Technical light')

    def candidates(self, entities=None, endpoints=None, bindings=(), exclusions=()):
        return automatic_candidates(entities or [self.entity], endpoints or [ENDPOINT], list(bindings), exclusions)

    def test_exact_default_and_legacy(self):
        for endpoint in (ENDPOINT, replace(ENDPOINT, name='Renamed', legacy_name='Technical light')):
            self.assertEqual(self.candidates(endpoints=[endpoint])[ENTITY.registry_id]['status'], 'unique')

    def test_alias_is_never_identity_evidence(self):
        self.assertEqual(self.candidates(endpoints=[replace(ENDPOINT, name='Living room light')])[ENTITY.registry_id]['status'], 'no_match')

    def test_union_detects_duplicate_hidden_behind_legacy_or_bound(self):
        duplicate = Endpoint('amzn1.alexa.endpoint.other', 'other', 'Different', legacy_name='Technical light')
        for bindings in ([], [Binding('another', duplicate.endpoint_id, duplicate.appliance_id)]):
            self.assertEqual(self.candidates(endpoints=[ENDPOINT, duplicate], bindings=bindings)[ENTITY.registry_id]['reason'], 'duplicate_alexa_names')

    def test_shared_name_is_ambiguous_even_without_other_alias(self):
        other = replace(self.entity, registry_id='other', aliases=())
        self.assertEqual(self.candidates(entities=[self.entity,other])[ENTITY.registry_id]['status'], 'ambiguous')

    def test_manual_exclusion_and_no_alias(self):
        self.assertEqual(self.candidates(exclusions=[ENTITY.registry_id])[ENTITY.registry_id]['status'], 'manual_exclusion')
        for aliases in ((None, 'Second'), (), ('Bad#',)):
            self.assertEqual(self.candidates(entities=[replace(self.entity, aliases=aliases)])[ENTITY.registry_id]['status'], 'no_alias')

    def test_incompatible_disabled_outside_and_missing_name(self):
        self.assertEqual(self.candidates(endpoints=[replace(ENDPOINT, types=('CONTACT_SENSOR',))])[ENTITY.registry_id]['status'], 'no_match')
        for change in ({'enabled':False}, {'in_scope':False}):
            self.assertEqual(self.candidates(entities=[replace(self.entity, **change)]), {})
        self.assertEqual(self.candidates(entities=[replace(self.entity,default_name=None)])[ENTITY.registry_id]['status'], 'no_match')

    def test_normalized_full_name_only_and_duplicate_identity(self):
        self.assertEqual(self.candidates(endpoints=[replace(ENDPOINT,name=' TECHNICAL  LIGHT ')])[ENTITY.registry_id]['status'], 'unique')
        self.assertEqual(self.candidates(endpoints=[replace(ENDPOINT,name='Technical')])[ENTITY.registry_id]['status'], 'no_match')
        self.assertEqual(self.candidates(endpoints=[ENDPOINT,replace(ENDPOINT,name='Other')])[ENTITY.registry_id]['status'], 'ambiguous')

    def test_alias_collision_is_visible_before_enrollment(self):
        duplicate = Endpoint('amzn1.alexa.endpoint.collision', 'collision', 'Living room light')
        result = self.candidates(endpoints=[ENDPOINT,duplicate])[ENTITY.registry_id]
        self.assertEqual(result, {'status':'blocked','reason':'existing_name_collision'})
