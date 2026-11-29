# Sicurezza / Security

## Italiano

Pilota sperimentale, non un'integrazione sottoposta ad audit indipendente. Segnala
problemi privatamente al proprietario del repository, senza credenziali nelle issue.
Confine fidato: amministratore HA, Supervisor Ingress e container dedicato. Il
controllo usa il peer TCP reale e verifica amministratori HA (cache fino a 60 s),
non la sola visibilità della sidebar. Il token Supervisor ha privilegi amministratore
ma l'app usa solo letture di registro/utenti: non viene inviato al browser.

POST protetti da CSRF e origine; i moduli Amazon usano un nonce per sessione e
amministratore, rimosso prima dell'inoltro. La chiave pubblica del link evita cache
obsolete e non è una credenziale. Errori e risposte non sono memorizzabili in cache.
Password e OTP non sono salvati. Pagine Amazon eseguono codice upstream nel proxy:
AlexaPy/AuthCaptureProxy sono dipendenze fidate, non un'integrazione Amazon ufficiale.
HTTPS da remoto, nessuna esposizione diretta della porta interna. Multipart non
supportato e rifiutato prima dell'inoltro.

Sessione in /data privato, processo senza privilegi root; niente host network,
porte host, Docker socket o mount /config. Cookie conservano dominio e path.
Moduli cancellati dalla memoria applicativa dopo la richiesta e proxy chiuso a
scadenza; nessuna garanzia di azzeramento forense della RAM Python. Backup HA
contengono credenziali: vanno protetti. Nessuna cifratura aggiuntiva oltre allo
storage/backup HA. Lingua salvata nel browser; non è una credenziale.

Rinomine solo su identità associate, con verifica collisioni, gruppi e rilettura;
filtro ricontrollato prima delle scritture. Storico persistente prima della
richiesta. Errori esposti limitati a codici noti, mai testo privato Amazon. Esiti
non verificati bloccano altre scritture; recupero richiede nome/identità/gruppi
coerenti. Nessun compare-and-swap Amazon: resta un rischio di modifica esterna
contemporanea. Routine e persistenza richiedono prova reale. Dipendenze congelate
per ripetibilità, da aggiornare e ritestare per sicurezza. Nessuna licenza scelta.

## English


Private pilot, not a promise of an audited integration. Report security issues
privately to the repository owner; do not include account material in GitHub issues.

The trusted boundary is the HA administrator, Supervisor Ingress and this dedicated
container. Direct UI clients and spoofed forwarding headers are rejected by their
actual TCP peer. Unknown or non-administrator Ingress identities are denied; Core user-group status
is read and cached for at most 60 seconds. Sidebar visibility alone is not treated
as authorization. The Supervisor Core token has administrator scope, although this
application only sends registry/user-list reads. It is a privileged runtime secret
and is never sent to the browser. Protected API writes use POST and a per-process CSRF token plus a validated
browser-origin header. This supports WebViews/proxies that omit Origin or send
`null`; an explicit conflicting Origin or cross-site Fetch Metadata is rejected.
The browser-origin value is callback metadata, never an authentication credential.
Native Amazon forms require a session synchronizer nonce; Origin/Referer are additional checks when present. Amazon browser
forms are confined to the short-lived authenticated proxy route; other privileged
operations are blocked during login. No arbitrary session upload/import is offered.

Amazon login pages execute upstream Amazon content through the local proxy;
AlexaPy and AuthCaptureProxy are trusted dependencies, not an official Amazon
integration. Use only your own HA browser session, HTTPS for remote access and
trusted HA users. Do not expose the internal app port through a reverse proxy.

Credentials remain in `/data` (0700, files 0600, umask 077). Runtime drops root to
UID/GID 1000 before launching the web server. Container initialization changes
ownership only of the mounted data directory; no host mounts are requested.
Session cookies retain domain/path scope. Account identity is validated before
login success. The application stores no Amazon password or MFA secret. Submitted
form memory is cleared after each proxy request and the proxy is destroyed on
cancel/expiry; this does not claim forensic memory zeroization in Python.

No raw third-party logging, OAuth query dumps, email in logs or traceback output.
The status UI exposes operation codes and private names/history to authorized
Ingress users, not tokens. Private HA app backups contain credentials: protect them.
State is not encrypted independently of HA's storage/backup encryption.

All writes preserve endpoint identity and use the friendly-name API only. Groups
are compared semantically. External changes and uncertain outcomes block automated
retries. Amazon offers no compare-and-swap API for this rename: a simultaneous
external change after the final read remains a residual race. Inspect unexpected
results; no infinite correction loop is implemented. Routines need live acceptance.

Dependencies and base are pinned for repeatability, not permanently frozen for
security. Review updates and rerun tests before updating the lock/digest. License
selection and automatic update CI are not enabled; the source repository is public.

### Proxied login forms

Each login attempt uses a random synchronizer nonce, bound to the initiating HA
administrator. URL-encoded POST forms carry it as a hidden field; same-proxy
fetch/XHR carries it as a header. Both are removed before forwarding to Amazon.
Origin/Referer are additional checks when present; missing headers never bypass
nonce validation. No token is added to GET URLs or foreign forms. Multipart
authentication submissions are unsupported and rejected before upstream access.


## 0.1.15 opt-in automatic enrollment

The administrator may explicitly enable name-based automatic enrollment together
with synchronization inside a required non-empty label filter. This extends the
original manual-only trust contract. Full HA entity friendly names, compatible types,
current/legacy-name union, duplicate/occupied identities and shared-HA-name checks
are required. Aliases are destinations only. Two agreeing snapshots and the normal
collision planner precede binding persistence; stable IDs govern subsequent writes.
A unique name is operational evidence under this opt-in policy, not cryptographic
proof of a physical device. Ambiguity fails closed. Manual removals create persistent
exclusions cleared only by explicit enrollment. Migration never silently enables
this mode. Existing paused/drifted bindings are not resumed or rebound automatically.
