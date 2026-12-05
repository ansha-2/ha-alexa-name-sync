"""Serialized, optimistic writer. No mutation without durable rollback record."""
import asyncio
from dataclasses import asdict, replace
from datetime import datetime, timezone
import hashlib
import json
from errors import safe_error
from planner import Entity, Endpoint, Binding, Action, plan_all, normalized, primary_alias, compatible, compatible_types, suggest_bindings, automatic_candidates


def group_signature(groups):
    if not isinstance(groups, list):
        raise ValueError('groups_unavailable')
    canonical = []
    for group in groups:
        if not isinstance(group, dict) or not group.get('groupId'):
            raise ValueError('groups_schema_unsupported')
        canonical.append((group['groupId'], group.get('name', ''), tuple(sorted(group.get('applianceIds', [])))))
    return sorted(canonical)


class Engine:
    def __init__(self, store, ha, amazon, interval=15):
        self.store, self.ha, self.amazon = store, ha, amazon
        self.lock = asyncio.Lock()
        self.interval = interval
        self.last_write = 0.0

    async def view(self):
        entities, endpoints = await self.ha.snapshot(), await self.amazon.inventory()
        bindings = self.store.get('bindings', [])
        scope_label = self.store.get('scope_label', '')
        bound = {b['registry_id'] for b in bindings}
        excluded = [asdict(replace(e, in_scope=False)) for e in entities
                    if scope_label and scope_label not in e.labels and e.registry_id not in bound]
        entities = [replace(e, in_scope=not scope_label or scope_label in e.labels)
                    for e in entities if not scope_label or scope_label in e.labels or e.registry_id in bound]
        plans = plan_all(entities, endpoints, [Binding(b['registry_id'], b['endpoint_id'], b['appliance_id']) for b in bindings])
        baseline = {b['registry_id']: b for b in bindings}
        rows = []
        for p in plans:
            row = asdict(p)
            b = baseline.get(p.registry_id)
            if b and p.reason != 'outside_label_scope' and (b.get('paused') or (p.expected_name is not None and p.expected_name != b['observed_name'])):
                row.update(action='blocked', reason='external_change_or_paused')
            rows.append(row)
        snapshot = {'binding_exclusions': self.store.get('binding_exclusions', []), 'scope_label': scope_label, 'entities': [dict(asdict(e), compatible_types=compatible_types(e)) for e in entities], 'endpoints': [asdict(e) for e in endpoints], 'bindings': bindings, 'plans': rows}
        replacements = {}
        if scope_label:
            for b in bindings:
                if b.get('paused') or any(ep.endpoint_id == b['endpoint_id'] for ep in endpoints):
                    continue
                remaining = [Binding(other['registry_id'], other['endpoint_id'], other['appliance_id']) for other in bindings if other['registry_id'] != b['registry_id']]
                candidate = automatic_candidates(entities, endpoints, remaining, snapshot['binding_exclusions']).get(b['registry_id'])
                if candidate:
                    replacements[b['registry_id']] = dict(candidate, previous_endpoint_id=b['endpoint_id'], previous_appliance_id=b['appliance_id'])
        snapshot['replacement_candidates'] = replacements
        snapshot['revision'] = hashlib.sha256(json.dumps(snapshot, sort_keys=True).encode()).hexdigest()
        # Display-only catalog: excluded entities never enter plans or the revision.
        snapshot['excluded_entities'] = excluded
        snapshot['suggestions'] = suggest_bindings(entities, endpoints, [Binding(b['registry_id'], b['endpoint_id'], b['appliance_id']) for b in bindings])
        snapshot['automatic_candidates'] = automatic_candidates(entities, endpoints, [Binding(b['registry_id'], b['endpoint_id'], b['appliance_id']) for b in bindings], snapshot['binding_exclusions']) if scope_label else {}
        return snapshot

    async def set_scope(self, label):
        async with self.lock:
            if not isinstance(label, str):
                raise ValueError('invalid_label')
            labels = await self.ha.labels()
            if label and label not in {r['label_id'] for r in labels}:
                raise ValueError('unknown_label')
            self.store.set('auto', False)
            self.store.set('scope_label', label)

    async def enroll(self, rid, eid, revision):
        async with self.lock:
            v = await self.view()
            if v['revision'] != revision:
                raise ValueError('stale_preview')
            entities = [e for e in v['entities'] if e['registry_id'] == rid and e['enabled'] and e['in_scope']]
            endpoints = [e for e in v['endpoints'] if e['endpoint_id'] == eid]
            if len(entities) == 1 and len(endpoints) == 1:
                if not set(entities[0]['compatible_types']).intersection(endpoints[0]['types']):
                    raise ValueError('endpoint_identity_or_type_mismatch')
            if len(entities) != 1 or len(endpoints) != 1:
                raise ValueError('ambiguous_enrollment')
            bindings = v['bindings']
            if any(b['registry_id'] == rid or b['endpoint_id'] == eid for b in bindings):
                raise ValueError('already_bound_remove_first')
            ep = endpoints[0]
            bindings.append(dict(registry_id=rid, endpoint_id=eid, appliance_id=ep['appliance_id'], observed_name=ep['name'], paused=False))
            self.store.set('bindings', bindings)
            self.store.set('binding_exclusions', [value for value in self.store.get('binding_exclusions', []) if value != rid])

    async def rebind(self, rid, eid, revision):
        """Explicitly confirmed replacement; never called by the automatic worker."""
        async with self.lock:
            if self.store.get('recovery_required', False):
                raise ValueError('recovery_review_required')
            v = await self.view()
            if v['revision'] != revision:
                raise ValueError('stale_preview')
            old = [b for b in v['bindings'] if b['registry_id'] == rid]
            entities = [e for e in v['entities'] if e['registry_id'] == rid and e['enabled'] and e['in_scope']]
            candidates = [e for e in v['endpoints'] if e['endpoint_id'] == eid]
            if len(old) != 1 or len(entities) != 1 or len(candidates) != 1:
                raise ValueError('ambiguous_enrollment')
            # Missing means absent, not a duplicated or reused old endpoint ID.
            if any(e['endpoint_id'] == old[0]['endpoint_id'] for e in v['endpoints']):
                raise ValueError('binding_not_missing')
            ep = candidates[0]
            if not set(entities[0]['compatible_types']).intersection(ep['types']):
                raise ValueError('endpoint_identity_or_type_mismatch')
            if sum(e['appliance_id'] == ep['appliance_id'] for e in v['endpoints']) != 1:
                raise ValueError('ambiguous_enrollment')
            if any(b['registry_id'] != rid and (b['endpoint_id'] == eid or b['appliance_id'] == ep['appliance_id']) for b in v['bindings']):
                raise ValueError('replacement_already_bound')
            fresh = await self.view()
            if fresh['revision'] != v['revision']:
                raise ValueError('stale_preview')
            previous = {k: old[0][k] for k in ('endpoint_id', 'appliance_id', 'observed_name')}
            replacement = dict(old[0], endpoint_id=eid, appliance_id=ep['appliance_id'], observed_name=ep['name'],
                source='manual_replacement', previous_identity=previous, rebound_utc=datetime.now(timezone.utc).isoformat())
            # A single durable replacement, no intermediate unbound/excluded state.
            self.store.set('bindings', [replacement if b['registry_id'] == rid else b for b in v['bindings']])

    async def _automatic_rebind(self, initial):
        # Full automatic mode uses the exact HA name to resolve fresh IDs.
        for rid, candidate in initial['replacement_candidates'].items():
            if candidate['status'] != 'unique' or not self.store.get('auto', False):
                continue
            fresh = await self.view()
            if fresh['replacement_candidates'].get(rid) != candidate or not self.store.get('auto', False):
                continue
            bindings = fresh['bindings']
            old = next(b for b in bindings if b['registry_id'] == rid)
            previous = {k: old[k] for k in ('endpoint_id', 'appliance_id', 'observed_name')}
            stamp = datetime.now(timezone.utc).isoformat()
            replacement = dict(old, endpoint_id=candidate['endpoint_id'], appliance_id=candidate['appliance_id'],
                observed_name=candidate['name'], source='automatic_replacement', matched_ha_name=candidate['ha_name'],
                previous_identity=previous, rebound_utc=stamp)
            self.store.set('bindings', [replacement if b['registry_id'] == rid else b for b in bindings])
            self.store.set('last_rebind_utc', stamp)

    async def _automatic_enroll(self, initial):
        # Caller owns lock. Two snapshots must agree before persisting identity.
        if not self.store.get('scope_label', ''):
            raise ValueError('automatic_scope_required')
        for rid, candidate in initial['automatic_candidates'].items():
            if candidate['status'] != 'unique' or not self.store.get('auto', False):
                continue
            fresh = await self.view()
            if fresh['automatic_candidates'].get(rid) != candidate:
                continue
            bindings = fresh['bindings']
            proposed = Binding(rid, candidate['endpoint_id'], candidate['appliance_id'])
            plans = plan_all(
                [Entity(**{k: (tuple(value) if k in ('aliases', 'labels') else value) for k, value in e.items() if k != 'compatible_types'}) for e in fresh['entities']],
                [Endpoint(**{k: tuple(value) if k == 'types' else value for k, value in ep.items()}) for ep in fresh['endpoints']],
                [Binding(b['registry_id'], b['endpoint_id'], b['appliance_id']) for b in bindings] + [proposed])
            row = next(p for p in plans if p.registry_id == rid)
            if row.action not in (Action.RENAME, Action.UNCHANGED) or not self.store.get('auto', False):
                continue
            bindings.append(dict(registry_id=rid, endpoint_id=candidate['endpoint_id'], appliance_id=candidate['appliance_id'],
                observed_name=candidate['name'], paused=False, source='automatic', matched_ha_name=candidate['ha_name'],
                enrolled_utc=datetime.now(timezone.utc).isoformat()))
            self.store.set('bindings', bindings)

    async def apply(self, revision=None, automatic=False):
        async with self.lock:
            if self.store.get('recovery_required', False):
                raise ValueError('recovery_review_required')
            if automatic and not self.store.get('auto', False):
                return 0
            v = await self.view()
            if automatic and self.store.get('auto_enroll', False):
                await self._automatic_rebind(v)
                v = await self.view()
                await self._automatic_enroll(v)
                v = await self.view()
            if revision is not None and revision != v['revision']:
                raise ValueError('stale_preview')
            verified = 0
            # Each write rechecks the full HA+Amazon snapshot, identity and collisions.
            for initial in v['plans']:
                if initial['action'] != Action.RENAME:
                    continue
                fresh = await self.view()
                row = next((p for p in fresh['plans'] if p['registry_id'] == initial['registry_id']), None)
                if row != initial:
                    raise ValueError('concurrent_change')
                if automatic and not self.store.get('auto', False):
                    break
                await self._write(row, automatic=automatic)
                verified += 1
            return verified

    async def _write(self, row, rollback_of=None, automatic=False):
        now = asyncio.get_running_loop().time()
        await asyncio.sleep(max(0, self.last_write + self.interval - now))
        if automatic and not self.store.get('auto', False):
            raise ValueError('automatic_paused')
        # Rate-limit wait may have allowed another writer to change the endpoint.
        if not rollback_of:
            entities = [e for e in await self.ha.snapshot() if e.registry_id == row['registry_id'] and e.enabled]
            scope_label = self.store.get('scope_label', '')
            if len(entities) != 1 or (scope_label and scope_label not in entities[0].labels):
                raise ValueError('entity_outside_label_scope')
            if not compatible_types(entities[0]):
                raise ValueError('unsupported_entity_type')
            if primary_alias(entities[0].aliases) != row['desired_name']:
                raise ValueError('concurrent_alias_change')
        before = group_signature(await self.amazon.groups())
        eps = await self.amazon.inventory()
        matches = [e for e in eps if e.endpoint_id == row['endpoint_id']]
        binding = next(b for b in self.store.get('bindings', []) if b['registry_id'] == row['registry_id'])
        if binding['endpoint_id'] != row['endpoint_id'] or len(matches) != 1 or matches[0].appliance_id != binding['appliance_id'] or matches[0].name != row['expected_name']:
            raise ValueError('concurrent_endpoint_change')
        if not rollback_of and not compatible(entities[0], matches[0]):
            raise ValueError('endpoint_identity_or_type_mismatch')
        if any(e.endpoint_id != row['endpoint_id'] and normalized(e.name) == normalized(row['desired_name']) for e in eps):
            raise ValueError('name_collision')
        if automatic and not self.store.get('auto', False):
            raise ValueError('automatic_paused')
        entry = self.store.prepare(dict(row, appliance_id=binding['appliance_id'], groups=before, name_source=matches[0].name_source,
            rollback_of=rollback_of, utc=datetime.now(timezone.utc).isoformat()))
        try:
            self.last_write = asyncio.get_running_loop().time()
            if not await self.amazon.rename(row['endpoint_id'], row['desired_name']):
                raise ValueError('write_not_confirmed')
            confirmed = False
            for delay in (1, 3, 5):
                await asyncio.sleep(delay)
                eps = await self.amazon.inventory()
                same = [e for e in eps if e.endpoint_id == row['endpoint_id'] and e.appliance_id == binding['appliance_id']]
                if len(same) == 1 and same[0].name == row['desired_name']:
                    confirmed = True
                    break
            if not confirmed or before != group_signature(await self.amazon.groups()):
                raise ValueError('readback_or_groups_changed')
            entry['status'] = 'verified'
            bindings = self.store.get('bindings', [])
            for b in bindings:
                if b['registry_id'] == row['registry_id']:
                    b['observed_name'] = row['desired_name']
                    b['paused'] = bool(rollback_of)  # rollback must not immediately reapply alias
            self.store.set('bindings', bindings)
        except BaseException as error:
            entry['status'] = 'uncertain'
            entry['error'] = safe_error(error)
            self.store.set('auto', False)
            self.store.set('recovery_required', True)
            raise
        finally:
            receipt = getattr(self.amazon, 'last_write_receipt', None)
            if isinstance(receipt, dict):
                entry['mutation_receipt'] = receipt
            self.store.record(entry)

    async def review_recovery(self, view):
        """Caller holds the engine lock. Verify identity/name/groups before clearing."""
        pending = [r for r in self.store.history() if r['status'] in ('uncertain', 'uncertain_restart', 'pending')]
        current_groups = group_signature(await self.amazon.groups()) if pending else []
        updates = []
        bindings = view['bindings']
        for row in pending:
            matches = [e for e in view['endpoints'] if e['endpoint_id'] == row.get('endpoint_id') and e['appliance_id'] == row.get('appliance_id')]
            if len(matches) != 1 or json.dumps(current_groups) != json.dumps(row.get('groups')):
                raise ValueError('recovery_unresolved')
            name = matches[0]['name']
            if name == row['expected_name']:
                status = 'verified_not_applied'
            elif name == row['desired_name']:
                status = 'verified_after_review'
                for binding in bindings:
                    if binding['registry_id'] == row['registry_id']:
                        binding.update(observed_name=name, paused=True)
            else:
                raise ValueError('recovery_unresolved')
            updates.append(dict(row, status=status, reviewed_name_source=matches[0].get('name_source', 'legacy'), reviewed_utc=datetime.now(timezone.utc).isoformat()))
        for row in updates:
            self.store.record(row)
        self.store.set('bindings', bindings)
        self.store.set('auto', False)
        self.store.set('recovery_required', False)

    async def rollback(self, journal_id):
        async with self.lock:
            entries = [e for e in self.store.history() if e['id'] == journal_id]
            if len(entries) != 1:
                raise ValueError('history_missing')
            old = entries[0]
            if old['expected_name'] == old['desired_name']:
                raise ValueError('invalid_rollback')
            # _write independently verifies current endpoint/name/groups/collision.
            row = {k: old[k] for k in ('registry_id', 'endpoint_id', 'expected_name', 'desired_name')}
            row['expected_name'], row['desired_name'] = old['desired_name'], old['expected_name']
            await self._write(row, rollback_of=journal_id)
