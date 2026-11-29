"""Session-scoped synchronizer token for proxied forms, independent of referrers."""
import json
from html import escape
from pathlib import Path
from bs4 import BeautifulSoup
from yarl import URL
from authcaptureproxy.interceptor import BaseInterceptor

FIELD = '_ha_alexa_form_csrf'
HEADER = 'X-Alexa-Form-CSRF'


def same_proxy_action(action, base):
    try:
        url = base.join(URL(action or ''))
        return url.origin() == base.origin() and url.path.startswith(base.path)
    except (ValueError, TypeError):
        return False


def protect_html(html, token, base):
    soup = BeautifulSoup(html, 'html.parser')
    for form in soup.find_all('form'):
        # GET forms do not submit the nonce into URLs or browser history.
        if form.get('method', 'get').lower() != 'post' or not same_proxy_action(form.get('action'), base):
            continue
        for previous in form.find_all('input', attrs={'name': FIELD}):
            previous.decompose()
        field = soup.new_tag('input', attrs={'type': 'hidden', 'name': FIELD, 'value': token})
        form.append(field)
    script = soup.new_tag('script')
    # Only constants and a random server-generated token are embedded here.
    script.string = r'''(()=>{const token=TOKEN,field=FIELD,header=HEADER,prefix=PREFIX;
const eligible=u=>{try{const x=new URL(u||location.href,location.href);return x.origin===location.origin&&x.pathname.startsWith(prefix)}catch{return false}};
function prepare(form){if(!(form instanceof HTMLFormElement)||form.method.toLowerCase()!=='post'||!eligible(form.action))return;let input=form.querySelector('input[name="'+field+'"]');if(!input){input=document.createElement('input');input.type='hidden';input.name=field;form.append(input)}input.value=token}
document.addEventListener('submit',e=>prepare(e.target),true);
document.addEventListener('formdata',e=>{if(e.target instanceof HTMLFormElement&&e.target.method.toLowerCase()==='post'&&eligible(e.target.action))e.formData.set(field,token)},true);
const submit=HTMLFormElement.prototype.submit;HTMLFormElement.prototype.submit=function(){prepare(this);return submit.apply(this,arguments)};
const originalFetch=window.fetch;if(originalFetch)window.fetch=function(input,options){if(eligible(typeof input==='string'||input instanceof URL?input:input.url)){options={...(options||{})};const headers=new Headers(options.headers||(input instanceof Request?input.headers:undefined));headers.set(header,token);options.headers=headers}return originalFetch.call(this,input,options)};
const open=XMLHttpRequest.prototype.open,send=XMLHttpRequest.prototype.send;
XMLHttpRequest.prototype.open=function(method,url){this.__haAlexaSameProxy=eligible(url);return open.apply(this,arguments)};
XMLHttpRequest.prototype.send=function(){if(this.__haAlexaSameProxy)this.setRequestHeader(header,token);return send.apply(this,arguments)};
})();'''.replace('TOKEN', json.dumps(token)).replace('FIELD', json.dumps(FIELD)).replace('HEADER', json.dumps(HEADER)).replace('PREFIX', json.dumps(base.path))
    (soup.head or soup).insert(0, script)
    return str(soup)


class StripFormToken(BaseInterceptor):
    """Never send the add-on's nonce to Amazon with the password/MFA form."""
    async def on_request_data(self, context):
        if isinstance(context.data, dict):
            context.data.pop(FIELD, None)


def completion_html(valid, base):
    """Local completion page; never interpolate callback query or account data."""
    panel = str(base.with_path(base.path.rstrip('/').rsplit('/', 1)[0] + '/').with_query(None).with_fragment(None))
    title = 'Accesso Amazon verificato' if valid else 'Accesso non convalidato'
    message = ('Puoi continuare con le associazioni nel pannello. La sessione è stata salvata.'
               if valid else 'Nessuna rinomina eseguita. Torna al pannello per riprovare.')
    html = Path(__file__).with_name('completion.html').read_text()
    return (html.replace('__TITLE__', escape(title)).replace('__MESSAGE__', escape(message))
            .replace('__PANEL_URL__', escape(panel, quote=True))
            .replace('__VALID_JSON__', json.dumps(bool(valid)))
            .replace('__PANEL_JSON__', json.dumps(panel).replace('<', r'\u003c')))
