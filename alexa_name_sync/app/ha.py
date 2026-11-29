"""Read-only registry client. Full extended entries preserve ordered aliases."""
import asyncio
import time
import aiohttp
from planner import Entity, SUPPORTED_DOMAINS


class HA:
    def __init__(self, session, token, url='http://supervisor/core/websocket'):
        self.session, self.token, self.url = session, token, url
        self.dirty = asyncio.Event()
        self.connected = False
        self._admin_cache = {}
        self._admin_expiry = 0
        self._admin_lock = asyncio.Lock()

    async def connect(self):
        ws = await self.session.ws_connect(self.url, heartbeat=30, max_msg_size=16*1024*1024)
        if (await ws.receive_json(timeout=20)).get('type') != 'auth_required':
            await ws.close()
            raise ValueError('ha_protocol')
        await ws.send_json({'type': 'auth', 'access_token': self.token})
        if (await ws.receive_json(timeout=20)).get('type') != 'auth_ok':
            await ws.close()
            raise ValueError('ha_auth_failed')
        return ws

    async def is_admin(self, user_id):
        if not user_id:
            return False
        async with self._admin_lock:
            if time.monotonic() >= self._admin_expiry:
                async with await self.connect() as ws:
                    await ws.send_json({'id': 1, 'type': 'config/auth/list'})
                    response = await ws.receive_json(timeout=20)
                    if not response.get('success') or not isinstance(response.get('result'), list):
                        raise ValueError('ha_admin_verification_unavailable')
                    self._admin_cache = {u['id']: bool(u.get('is_active')) and
                        not u.get('system_generated', False) and
                        (bool(u.get('is_owner')) or 'system-admin' in u.get('group_ids', []))
                        for u in response['result']}
                    self._admin_expiry = time.monotonic() + 60
            return self._admin_cache.get(user_id, False)

    async def labels(self):
        async with await self.connect() as ws:
            await ws.send_json({'id': 1, 'type': 'config/label_registry/list'})
            response = await ws.receive_json(timeout=30)
            if not response.get('success') or not isinstance(response.get('result'), list):
                raise ValueError('ha_labels_unavailable')
            rows = response['result']
            if any(not isinstance(r, dict) or not isinstance(r.get('label_id'), str) or not isinstance(r.get('name'), str) for r in rows):
                raise ValueError('ha_labels_schema_unsupported')
            return [{'label_id': r['label_id'], 'name': r['name']} for r in rows]

    async def snapshot(self):
        async with await self.connect() as ws:
            counter = 0
            async def command(kind, **kwargs):
                nonlocal counter
                counter += 1
                await ws.send_json(dict(id=counter, type=kind, **kwargs))
                result = await ws.receive_json(timeout=30)
                if not result.get('success'):
                    raise ValueError('ha_registry_unavailable')
                return result['result']
            rows = await command('config/entity_registry/list')
            states = await command('get_states')
            if not isinstance(states, list):
                raise ValueError('ha_states_schema_unsupported')
            names = {s['entity_id']: s.get('attributes', {}).get('friendly_name')
                     for s in states if isinstance(s, dict) and isinstance(s.get('entity_id'), str)}
            ids = [r['entity_id'] for r in rows if r['entity_id'].split('.')[0] in SUPPORTED_DOMAINS]
            result = []
            for start in range(0, len(ids), 100):
                extended = await command('config/entity_registry/get_entries', entity_ids=ids[start:start+100])
                for row in extended.values():
                    if not row:
                        continue
                    aliases = row.get('aliases')
                    if not isinstance(aliases, list) or any(a is not None and not isinstance(a, str) for a in aliases):
                        raise ValueError('ha_ordered_alias_schema_unsupported')
                    labels = row.get('labels', [])
                    if not isinstance(labels, list) or any(not isinstance(label, str) for label in labels):
                        raise ValueError('ha_labels_schema_unsupported')
                    result.append(Entity(row['id'], row['entity_id'], tuple(aliases), row.get('disabled_by') is None, tuple(labels), device_class=row.get('device_class') or row.get('original_device_class'), default_name=names.get(row['entity_id']) if isinstance(names.get(row['entity_id']), str) else None))
            return result

    async def watch(self):
        while True:
            try:
                async with await self.connect() as ws:
                    await ws.send_json({'id': 1, 'type': 'subscribe_events', 'event_type': 'entity_registry_updated'})
                    response = await ws.receive_json(timeout=30)
                    if not response.get('success'):
                        raise ValueError('subscription_failed')
                    self.connected = True
                    self.dirty.set()  # reconcile after every reconnect
                    async for msg in ws:
                        if msg.type == aiohttp.WSMsgType.TEXT and msg.json().get('type') == 'event':
                            self.dirty.set()
            except (aiohttp.ClientError, ValueError, asyncio.TimeoutError):
                pass
            finally:
                self.connected = False
            await asyncio.sleep(30)
