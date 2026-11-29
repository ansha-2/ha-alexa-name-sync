# Runtime architecture — 0.1.0

```text
HA extended registry (ordered aliases) + registry events
  -> 3s debounce / 5min reconciliation
  -> explicit or opt-in uniquely matched stable bindings in private SQLite
  -> offline planner + preview revision + external drift guard
  -> serialized writer (15s minimum between requests)
  -> durable journal BEFORE request
  -> same endpoint/appliance name read-back + semantic group comparison
  -> baseline update, or stop automatic writes and request recovery review
```

The packaged app lives in `alexa_name_sync/`, which is a complete local Supervisor
build context. Container data is `/data`, not the HA configuration directory.
SQLite schema version 1 keeps settings, bindings and the capped mutation journal.
A pending journal record found on restart causes recovery mode. HA app backups
include the private data; a filesystem restore is separate from an Amazon rename
rollback. No endpoint deletion, discovery or physical light commands are used.

AlexaPy 1.38.0 and AuthCaptureProxy 1.3.9 provide browser authentication through
an embedded aiohttp handler behind Ingress. Password/OTP forms are never logged
or saved. Domain/path-scoped cookies are transferred to the dedicated login and
account identity must validate before success. The proxy expires after ten minutes.
Cookie/session data and OAuth refresh state are privately persisted. No existing
integration session or user-specific prototype is imported.

Ingress strips its prefix; the proxy handler reconstructs the exact external URL
for form/action rewriting. The real proxy is exercised with HTTPX's mock transport
in the synthetic tests. A real HA Ingress + Amazon MFA pilot remains necessary.
All other control operations are blocked while login is active. Signing in pauses
automation; cancel closes the proxy and rotates the CSRF token.

An HA registry event subscriber reconnects with a bounded delay and forces a full
reconcile. Extended entries preserve raw ordered aliases, including `null` for the
computed default. Unsupported schemas block writes. There is no HA registry writer.
Supervisor's token is used only to read Core; no extra Supervisor API permission.

A private Git repository is distributed via a reviewed local source package;
Supervisor is not given a GitHub token. Source packaging uses an allowlist and
reproducible timestamps. See `VERIFICATION.md` for actual test/build acceptance,
and `SECURITY.md` for remaining trust assumptions and race limits.

## 0.1.15 automatic enrollment

The worker may enroll strict unique candidates only after explicit full-mode opt-in
and within a non-empty label scope. Union current/legacy matches, existing endpoint
occupancy, shared names and alias collisions are checked; a fresh snapshot must
agree. Enrollment metadata records source/name/UTC privately. Removed bindings have
persistent exclusions. The worker reports last successful cycle UTC and verified
rename count. Periodic interval remains fixed at 300 seconds plus event debounce;
no new dependency, timer service, HA writer or physical-device action is introduced.
