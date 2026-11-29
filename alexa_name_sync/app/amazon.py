"""Dedicated AlexaPy session. Browser passwords exist only in proxy memory."""
import asyncio
import secrets
import re
from http.cookies import SimpleCookie
import time
import uuid
from pathlib import Path
from aiohttp import web
from yarl import URL
from alexapy import AlexaAPI, AlexaLogin, AlexaProxy
from alexapy.const import GQL_SET_ENDPOINT_FRIENDLY_NAME, GQL_SMARTHOME_QUERY
from planner import Endpoint
from auth_forms import FIELD, HEADER, protect_html, StripFormToken, completion_html

MARKETS = ('amazon.it', 'amazon.de', 'amazon.fr', 'amazon.es', 'amazon.co.uk', 'amazon.com')


def transfer_cookies(login, proxy, market):
    for cookie in proxy.session.cookies.jar:
        domain = (cookie.domain or '').lstrip('.')
        if not any(domain == base or domain.endswith('.' + base) for base in (market, 'amazon.com')):
            continue
        value = SimpleCookie()
        value[cookie.name] = cookie.value
        value[cookie.name]['domain'] = cookie.domain
        value[cookie.name]['path'] = cookie.path or '/'
        value[cookie.name]['secure'] = cookie.secure
        login.session.cookie_jar.update_cookies(value, URL.build(scheme='https', host=domain, path=cookie.path or '/'))


class Amazon:
    def __init__(self, store):
        self.store = store
        self.login = None
        self.proxy = None
        self.deadline = 0
        self.valid = False
        self.auth_lock = asyncio.Lock()
        self.base = None
        self.expiry_task = None
        self.form_token = None
        self.owner_id = None
        self.flow_id = None
        self.last_write_receipt = None

    @property
    def authenticating(self):
        return self.proxy is not None and time.monotonic() < self.deadline

    @property
    def auth_url(self):
        # Public cache key, not an authentication/CSRF credential.
        return './amazon/?_ha_flow=' + self.flow_id if self.authenticating and self.flow_id else None

    async def restore(self):
        account = self.store.get('account')
        if account:
            await self.configure(account['email'], account['market'])
            try:
                self.valid = bool(await self.login.test_loggedin(await self.login.load_cookie()))
                if self.valid:
                    self.persist_oauth()
            except Exception:
                self.valid = False

    async def configure(self, email, market):
        if market not in MARKETS or not isinstance(email, str) or '@' not in email or len(email) > 254 or any(c in email for c in '/\\\r\n\x00'):
            raise ValueError('invalid_account')
        existing = self.store.get('account')
        if existing and (existing['email'].casefold() != email.casefold() or existing['market'] != market):
            if self.store.get('bindings', []):
                raise ValueError('remove_bindings_before_account_change')
            self.store.set('oauth', None)
            self.store.set('uuid', uuid.uuid4().hex)
        if self.login:
            await self.login.close()
        directory = self.store.root / 'amazon'
        directory.mkdir(mode=0o700, exist_ok=True)
        (directory / '.storage').mkdir(mode=0o700, exist_ok=True)
        self.store.set('account', {'email': email, 'market': market})
        identity = self.store.get('uuid', uuid.uuid4().hex)
        self.store.set('uuid', identity)
        # Do not use email supplied by the user as a filesystem path.
        def output_path(value):
            suffix = '.cookies' if str(value).endswith('.cookies') else '.private'
            return str(directory / ('session' + suffix))
        self.login = AlexaLogin(market, email, '', output_path, debug=False, uuid=identity,
                                oauth=self.store.get('oauth'))
        self.valid = False

    async def begin(self, email, market, base):
        async with self.auth_lock:
            await self.cancel()
            await self.configure(email.strip(), market)
            self.base = URL(base)
            self.proxy = AlexaProxy(self.login, base)
            self.form_token = secrets.token_urlsafe(32)
            self.flow_id = secrets.token_urlsafe(12)
            self.proxy.interceptors = [*self.proxy.interceptors, StripFormToken()]
            # No start_proxy: embed its supported aiohttp handler behind Ingress.
            self.login.proxy_url = str(self.proxy.access_url())
            self.proxy.tests = {'test_amazon_url': self.completed}
            self.deadline = time.monotonic() + 600
            async def expire():
                await asyncio.sleep(600)
                async with self.auth_lock:
                    await self.cancel()
            self.expiry_task = asyncio.create_task(expire())

    async def completed(self, response, data, query):
        url = URL(str(response.url))
        if url.path not in ('/ap/maplanding', '/spa/index.html'):
            return None
        try:
            account = self.store.get('account')
            transfer_cookies(self.login, self.proxy, account['market'])
            self.login.authorization_code = url.query.get('openid.oa2.authorization_code')
            self.login.access_token = url.query.get('openid.oa2.access_token')
            self.valid = bool(await self.login.test_loggedin())
            if self.valid:
                await self.login.finalize_login()
                self.persist_oauth()
        except Exception:
            self.valid = False
        self.deadline = 0
        return completion_html(self.valid, self.base)

    async def handler(self, request):
        async with self.auth_lock:
            if (not self.authenticating or
                    (request.match_info.get('tail', '') == '' and request.query.get('_ha_flow') is not None
                     and request.query['_ha_flow'] != self.flow_id)):
                # Completed, expired or restarted tabs return to the local panel.
                # Derive the path from trusted Ingress, not volatile login state.
                prefix = request.headers.get('X-Ingress-Path', '').rstrip('/')
                panel = prefix + '/' if re.fullmatch(r'/api/hassio_ingress/[A-Za-z0-9_-]+', prefix) else '/'
                return web.Response(status=303, headers={'Location': panel, 'Cache-Control': 'no-store', 'Referrer-Policy': 'no-referrer'})
            if self.owner_id and request.headers.get('X-Remote-User-Id') != self.owner_id:
                raise web.HTTPForbidden(text='Authentication belongs to another administrator')
            # Clone before reading a form: aiohttp cannot clone a consumed body.
            path = self.base.path.rstrip('/') + '/' + request.match_info.get('tail', '')
            headers = request.headers.copy()
            header_token = headers.pop(HEADER, '')
            cloned = request.clone(rel_url=self.base.with_path(path).with_query([(k, v) for k, v in request.query.items() if k != '_ha_flow']), scheme=self.base.scheme, headers=headers)
            if request.method not in ('GET', 'HEAD'):
                form = None
                supplied = header_token
                if request.content_type == 'multipart/form-data':
                    raise web.HTTPUnsupportedMediaType(text='Questo modulo richiede un formato non supportato; torna al pannello')
                if request.content_type == 'application/x-www-form-urlencoded':
                    form = await cloned.post()
                    supplied = supplied or form.get(FIELD, '')
                if not isinstance(supplied, str) or not self.form_token or not secrets.compare_digest(supplied, self.form_token):
                    raise web.HTTPForbidden(text='Modulo di accesso scaduto: riapri la scheda Amazon dal pannello')
            try:
                result = await self.proxy.all_handler(cloned)
                if result.status >= 400:
                    return web.Response(status=502, text='Accesso Amazon non disponibile; riprova.')
                if not self.authenticating:
                    result.headers['Referrer-Policy'] = 'no-referrer'
                    result.headers['Content-Security-Policy'] = "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'; frame-ancestors 'self'"
                    return result
                if result.content_type == 'text/html' and result.text:
                    result.text = protect_html(result.text, self.form_token, self.base)
                return result
            finally:
                # AuthCaptureProxy normally retains submitted forms: never retain passwords/OTP.
                self.proxy.data.clear()
                self.proxy.query.clear()
                self.proxy.last_resp = None

    async def cancel(self):
        if self.expiry_task and self.expiry_task is not asyncio.current_task():
            self.expiry_task.cancel()
        self.expiry_task = None
        if self.proxy:
            await self.proxy.session.aclose()
            self.proxy.data.clear()
            self.proxy.query.clear()
            self.proxy.last_resp = None
            self.proxy = None
        self.deadline = 0
        self.form_token = None
        self.owner_id = None
        self.flow_id = None

    def persist_oauth(self):
        self.store.set('oauth', {k: getattr(self.login, k, None) for k in
            ('access_token', 'refresh_token', 'mac_dms', 'expires_in', 'code_verifier', 'code_challenge')})

    async def require(self):
        if not self.login or not self.valid or self.authenticating:
            raise ValueError('amazon_reauthentication_required')

    async def inventory(self):
        await self.require()
        # The endpoint's own name can differ from the legacy compatibility record.
        query = GQL_SMARTHOME_QUERY.replace('            id\n', '            id\n            friendlyName\n', 1)
        rows = None
        response = await AlexaAPI._static_request('post', self.login, '/nexus/v1/graphql', data={'query': query})
        if response is not None:
            try:
                body = await response.json(content_type=None)
                if isinstance(body, dict) and not body.get('errors'):
                    rows = body.get('data', {}).get('endpoints', {}).get('items')
            except Exception:
                pass
        if not isinstance(rows, list):
            rows = await AlexaAPI.get_devices_gql(self.login)
        if not isinstance(rows, list) or not rows:
            raise ValueError('amazon_inventory_unavailable')
        result = []
        for row in rows:
            old = row.get('legacyAppliance') or {}
            if not str(row.get('id', '')).startswith('amzn1.alexa.endpoint') or not old.get('applianceId'):
                raise ValueError('amazon_endpoint_schema_unsupported')
            canonical = row.get('friendlyName')
            source = 'endpoint' if isinstance(canonical, str) and canonical.strip() else 'legacy'
            name = canonical if source == 'endpoint' else old['friendlyName']
            result.append(Endpoint(row['id'], old['applianceId'], name, tuple(old.get('applianceTypes', [])), source, old.get('friendlyName')))
        return result

    async def groups(self):
        await self.require()
        return await AlexaAPI.get_appliance_groups(self.login)

    async def rename(self, eid, name):
        self.last_write_receipt = None
        await self.require()
        reply = await AlexaAPI._static_request('post', self.login, '/nexus/v1/graphql',
            data={'query': GQL_SET_ENDPOINT_FRIENDLY_NAME, 'variables': {'input': {'endpointId': eid, 'friendlyName': name}}}, with_status=True)
        response = reply[1] if isinstance(reply, tuple) else reply
        if response is None:
            raise ValueError('amazon_write_unavailable')
        if response.status >= 400:
            status = response.status if response.status in (400, 401, 403, 429, 500, 502, 503) else 500
            raise ValueError('amazon_write_http_' + str(status))
        try:
            body = await response.json(content_type=None)
        except Exception:
            raise ValueError('amazon_write_unavailable') from None
        if not isinstance(body, dict):
            raise ValueError('amazon_write_unavailable')
        if body.get('errors'):
            errors = body['errors']
            if isinstance(errors, list) and any('Cannot query field' in str(e.get('message', '')) for e in errors if isinstance(e, dict)):
                raise ValueError('amazon_schema_unsupported')
            raise ValueError('amazon_write_rejected')
        data = body.get('data')
        result = data.get('setEndpointFriendlyName') if isinstance(data, dict) else None
        endpoint = result.get('endpoint') if isinstance(result, dict) else None
        self.last_write_receipt = {
            'http_status': response.status,
            'result_present': isinstance(result, dict),
            'endpoint_matches': isinstance(endpoint, dict) and endpoint.get('id') == eid,
            'name_matches': isinstance(endpoint, dict) and endpoint.get('friendlyName') == name,
            'error_present': bool(result.get('error')) if isinstance(result, dict) else False,
        }
        if self.last_write_receipt['error_present']:
            raise ValueError('amazon_write_rejected')
        return self.last_write_receipt['endpoint_matches'] and self.last_write_receipt['name_matches']

    async def close(self):
        if self.login and self.valid:
            self.persist_oauth()
        await self.cancel()
        if self.login:
            await self.login.close()
