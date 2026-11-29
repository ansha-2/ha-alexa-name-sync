# Security model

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
Native Amazon forms require same-origin Origin or Referer. Amazon browser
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
selection, a public distribution channel and automatic update CI are not enabled.

### Proxied login forms

Each login attempt uses a random synchronizer nonce, bound to the initiating HA
administrator. URL-encoded POST forms carry it as a hidden field; same-proxy
fetch/XHR carries it as a header. Both are removed before forwarding to Amazon.
Origin/Referer are additional checks when present; missing headers never bypass
nonce validation. No token is added to GET URLs or foreign forms. Multipart
authentication submissions are unsupported and rejected before upstream access.
