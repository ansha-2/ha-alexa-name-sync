# Add-on design — planned, not deployed

The application will run in its own Supervisor-managed container. A small Ingress
UI will show Amazon session status, enrolled devices, pending changes, errors and
rollback history. No public listener or extra inbound port by default.

## Data path

HA ordered registry aliases → debounced registry reader → confirmed binding →
offline planner → serialized writer → endpoint read-back → private audit record.

The first explicit alias must occupy the first position. We do not put machine
markers into Assist's alias vocabulary. Once enrollment is confirmed, ordinary
alias edits require no second selection in the add-on.

## Separation of concerns

- Registry reader: HA metadata only, no modification to names, IDs or automations.
- Auth: user enters Amazon password/MFA through a protected browser session.
- Planner: deterministic, offline, no calls to HA or Amazon.
- Writer: only the friendly-name mutation for an enrolled smart-home endpoint;
  no Echo rename, discovery, deletion, enable/disable or physical commands.
- Audit/rollback: private persistent records, expected-current-name checks.
- Drift monitor: bounded read-only checks; an external rename is visible and
  blocks blind enforcement. Authentication failure pauses writes.

## State and security

Use a schema-versioned store for confirmed bindings and mutation history. Session
cookies, OAuth material and rollback snapshots are credential/private runtime data,
never Git/Drive attachments. Secret files 0600 and directories0700. Backend routes
must authorize requests, validate origin and avoid putting tokens in browser URLs
or responses. Log events/codes, not Amazon response dumps or signed URLs.

HA registry permissions, Ingress login redirects, first-boot credentials and the
distribution path for a private repository are unresolved integration gates.
No Dockerfile or manifest is offered yet to avoid presenting the skeleton as an
installable app. Test-only evidence must be labeled as such.

The existing per-user prototype proved login, rename and voice use as reported
by its operator; it does not prove this new add-on or future persistence behavior.
