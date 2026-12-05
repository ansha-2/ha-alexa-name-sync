"""Ingress-only control panel. No network ports exposed to the host."""
import asyncio
from contextlib import suppress
import json
import logging
import os
from pathlib import Path
import secrets
import signal
from datetime import datetime, timezone
import aiohttp
from aiohttp import web
from yarl import URL
from store import Store
from ha import HA
from amazon import Amazon, MARKETS
from engine import Engine
from errors import safe_error

# Libraries can log credentials, form bodies, cookies and OAuth URLs. Suppress all
# third-party output, including aiohttp access logs and unexpected traceback text.
logging.disable(logging.CRITICAL)


class Runtime:
    def __init__(self, store, ha, amazon):
        self.store, self.ha, self.amazon = store, ha, amazon
        self.engine = Engine(store, ha, amazon)
        self.csrf = secrets.token_urlsafe(32)
        self.error = None

    async def worker(self):
        while True:
            try:
                try:
                    await asyncio.wait_for(self.ha.dirty.wait(), 300)
                except asyncio.TimeoutError:
                    pass
                await asyncio.sleep(3)
                self.ha.dirty.clear()
                if self.amazon.proxy and not self.amazon.authenticating:
                    await self.amazon.cancel()
                    self.csrf = secrets.token_urlsafe(32)
                if self.store.get('auto', False):
                    verified = await self.engine.apply(automatic=True)
                    self.store.set('last_sync_utc', datetime.now(timezone.utc).isoformat())
                    self.store.set('last_sync_verified', verified)
                    self.amazon.persist_oauth()
                    self.error = None
            except Exception:
                self.store.set('auto', False)
                self.error = 'sync_stopped_review_connections_and_history'


def checked_origin(value):
    """Accept only a bare HTTP(S) browser origin; never credentials or a URL path."""
    try:
        url = URL(value)
        if (url.scheme not in ('http', 'https') or not url.host or
                url.user is not None or url.password is not None or
                url.path not in ('', '/') or url.query_string or url.fragment):
            raise ValueError('invalid_origin')
        _ = url.port
        return url.origin()
    except (TypeError, ValueError):
        raise web.HTTPForbidden(text='Valid browser origin required; reload the panel') from None


def referer_origin(value):
    try:
        url = URL(value)
        if url.user is not None or url.password is not None:
            raise ValueError('invalid_referer')
        return checked_origin(str(url.origin()))
    except (TypeError, ValueError):
        raise web.HTTPForbidden(text='Same-origin form context required') from None


def make_app(runtime, trusted=('172.30.32.2',)):
    @web.middleware
    async def no_cache(request, handler):
        try:
            response = await handler(request)
        except web.HTTPException as exc:
            response = web.Response(status=exc.status, body=exc.body, headers=exc.headers)
        response.headers['Cache-Control'] = 'no-store'
        response.headers['Pragma'] = 'no-cache'
        response.headers['Expires'] = '0'
        return response

    @web.middleware
    async def guard(request, handler):
        peer = request.remote
        if request.path == '/health' and peer in ('127.0.0.1', '::1'):
            return web.json_response({'status': 'alive'})
        if peer not in trusted:
            raise web.HTTPForbidden(text='Ingress required')
        try:
            allowed = await runtime.ha.is_admin(request.headers.get('X-Remote-User-Id'))
        except Exception:
            raise web.HTTPServiceUnavailable(text='Administrator verification unavailable') from None
        if not allowed:
            raise web.HTTPForbidden(text='Known Home Assistant administrator required; reopen the panel')
        if request.method not in ('GET', 'HEAD'):
            if request.headers.get('Sec-Fetch-Site') == 'cross-site':
                raise web.HTTPForbidden(text='Cross-site request denied')
            raw_origin = request.headers.get('Origin', '')
            if not request.path.startswith('/amazon/'):
                # CSRF is mandatory even when a WebView/proxy omits Origin.
                if not secrets.compare_digest(request.headers.get('X-CSRF-Token', ''), runtime.csrf):
                    raise web.HTTPForbidden(text='Reload page')
                browser_origin = checked_origin(request.headers.get('X-Browser-Origin') or raw_origin)
                if raw_origin and raw_origin != 'null' and checked_origin(raw_origin) != browser_origin:
                    raise web.HTTPForbidden(text='Origin mismatch')
            else:
                # Native forms carry a session synchronizer token. Origin and
                # Referer, when present, are additional consistency checks.
                # Missing headers are supported only through the synchronizer
                # token verified by Amazon.handler before any upstream request.
                browser_origin = checked_origin(raw_origin) if raw_origin and raw_origin != 'null' else (referer_origin(request.headers['Referer']) if request.headers.get('Referer') else None)
            expected = runtime.amazon.base.origin() if runtime.amazon.authenticating else None
            if expected and browser_origin is not None and browser_origin != expected:
                raise web.HTTPForbidden(text='Origin mismatch')
            request['browser_origin'] = browser_origin
        try:
            if request.path.startswith('/api/') and runtime.amazon.authenticating and request.path not in ('/api/status', '/api/cancel', '/api/login', '/api/labels'):
                raise web.HTTPConflict(text='Complete or cancel authentication first')
            response = await handler(request)
        except web.HTTPException:
            raise
        except Exception as error:
            runtime.error = safe_error(error)
            response = web.json_response({'error': runtime.error}, status=409)
        response.headers['Cache-Control'] = 'no-store'
        response.headers.setdefault('Referrer-Policy', 'strict-origin' if request.path.startswith('/amazon/') else 'no-referrer')
        response.headers['X-Content-Type-Options'] = 'nosniff'
        if not request.path.startswith('/amazon/'):
            response.headers['Content-Security-Policy'] = "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; connect-src 'self'; frame-ancestors 'self'; base-uri 'none'; form-action 'self'"
        return response

    app = web.Application(middlewares=[no_cache, guard], client_max_size=32768)
    async def home(request):
        html = Path(__file__).with_name('index.html').read_text()
        return web.Response(text=html.replace('__CSRF__', runtime.csrf), content_type='text/html')

    async def status(request):
        return web.json_response({'amazon': runtime.amazon.valid, 'authenticating': runtime.amazon.authenticating, 'auth_url': getattr(runtime.amazon, 'auth_url', None),
            'ha_connected': runtime.ha.connected, 'auto': runtime.store.get('auto', False),
            'auto_enroll': runtime.store.get('auto_enroll', False), 'sync_interval_seconds': 300,
            'last_rebind_utc': runtime.store.get('last_rebind_utc'),
            'last_sync_utc': runtime.store.get('last_sync_utc'), 'last_sync_verified': runtime.store.get('last_sync_verified', 0),
            'recovery_required': runtime.store.get('recovery_required', False), 'error': runtime.error,
            'scope_label': runtime.store.get('scope_label', ''), 'history': runtime.store.history()[:50]})

    async def preview(request):
        return web.json_response(await runtime.engine.view())

    async def action(request):
        data = await request.json()
        op = request.match_info['op']
        if op == 'auto' and data.get('enabled') is not True:
            runtime.store.set('auto', False)
            return web.json_response({'ok': True})
        if op == 'login':
            origin = request['browser_origin']
            prefix = request.headers.get('X-Ingress-Path', '')
            if not prefix.startswith('/api/hassio_ingress/') or '..' in prefix or '?' in prefix or '#' in prefix:
                raise ValueError('invalid_ingress_path')
            base = str(origin.origin()) + prefix.rstrip('/') + '/amazon/'
            runtime.store.set('auto', False)
            await runtime.amazon.begin(data['email'], data.get('market', 'amazon.it'), base)
            runtime.amazon.owner_id = request.headers.get('X-Remote-User-Id')
            return web.json_response({'url': runtime.amazon.auth_url})
        if op == 'cancel':
            await runtime.amazon.cancel()
            runtime.csrf = secrets.token_urlsafe(32)
            return web.json_response({'reload': True})
        if op == 'scope':
            await runtime.engine.set_scope(data.get('label'))
        elif op == 'enroll':
            await runtime.engine.enroll(data['registry_id'], data['endpoint_id'], data['revision'])
        elif op == 'rebind':
            await runtime.engine.rebind(data['registry_id'], data['endpoint_id'], data['revision'])
            runtime.ha.dirty.set()
        elif op == 'apply':
            verified = await runtime.engine.apply(data['revision'])
            runtime.error = None
            return web.json_response({'ok': True, 'verified': verified})
        elif op == 'rollback':
            await runtime.engine.rollback(data['id'])
        elif op in ('remove', 'resume', 'recovery', 'auto'):
            async with runtime.engine.lock:
                view = await runtime.engine.view()
                if view['revision'] != data['revision']:
                    raise ValueError('stale_preview')
                if op == 'remove':
                    runtime.store.set('binding_exclusions', sorted(set(runtime.store.get('binding_exclusions', [])) | {data['registry_id']}))
                    runtime.store.set('bindings', [b for b in view['bindings'] if b['registry_id'] != data['registry_id']])
                elif op == 'resume':
                    for b in view['bindings']:
                        if b['registry_id'] == data['registry_id']:
                            matches = [e for e in view['endpoints'] if e['endpoint_id'] == b['endpoint_id'] and e['appliance_id'] == b['appliance_id']]
                            if len(matches) != 1:
                                raise ValueError('identity_changed')
                            b.update(observed_name=matches[0]['name'], paused=False)
                    runtime.store.set('bindings', view['bindings'])
                elif op == 'recovery':
                    await runtime.engine.review_recovery(view)
                else:
                    if runtime.store.get('recovery_required', False):
                        raise ValueError('review_recovery_first')
                    if data.get('auto_enroll') is True:
                        if not view['scope_label']:
                            raise ValueError('automatic_scope_required')
                        runtime.store.set('auto_enroll', True)
                    runtime.store.set('auto', data.get('enabled') is True)
                    runtime.ha.dirty.set()
        else:
            raise web.HTTPNotFound()
        runtime.error = None
        return web.json_response({'ok': True})

    app.router.add_get('/', home)
    app.router.add_get('/health', status)
    async def script(request):
        name = request.match_info['name']
        if name not in ('ui.mjs', 'i18n.mjs', 'confirmation.mjs', 'navigation.mjs'):
            raise web.HTTPNotFound()
        return web.Response(text=Path(__file__).with_name(name).read_text(), content_type='text/javascript')
    app.router.add_get(r'/{name:ui\.mjs|i18n\.mjs|confirmation\.mjs|navigation\.mjs}', script)
    app.router.add_get('/api/status', status)
    async def labels(request):
        return web.json_response(await runtime.ha.labels())
    app.router.add_get('/api/labels', labels)
    app.router.add_get('/api/preview', preview)
    app.router.add_post('/api/{op}', action)
    app.router.add_route('*', '/amazon/{tail:.*}', runtime.amazon.handler)
    return app


async def main():
    os.umask(0o077)
    store = Store(os.environ.get('DATA_DIR', '/data'))
    stop = asyncio.Event()
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGTERM, signal.SIGINT):
        loop.add_signal_handler(sig, stop.set)
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=45)) as session:
        ha = HA(session, os.environ.get('SUPERVISOR_TOKEN', ''))
        amazon = Amazon(store)
        runtime = Runtime(store, ha, amazon)
        runner = web.AppRunner(make_app(runtime), access_log=None)
        await runner.setup()
        await web.TCPSite(runner, '0.0.0.0', 8099).start()
        try:
            await asyncio.wait_for(amazon.restore(), 90)
        except Exception:
            runtime.error = 'amazon_reauthentication_required'
        tasks = [asyncio.create_task(ha.watch()), asyncio.create_task(runtime.worker())]
        print('service_started', flush=True)
        try:
            await stop.wait()
        finally:
            for task in tasks:
                task.cancel()
            for task in tasks:
                with suppress(asyncio.CancelledError):
                    await task
            await runner.cleanup()
            await amazon.close()
            store.close()


if __name__ == '__main__':
    asyncio.run(main())
