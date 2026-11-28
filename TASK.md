# Development milestones

## M1 — Git and offline contract (current)

- [x] Private repository identified and empty baseline checked.
- [x] Define first ordered alias, default-name handling and no-alias behavior.
- [x] Pure rename planner with stable identity and collision guards.
- [x] Synthetic unit tests; no credentials or runtime imports.
- [x] Published `feature/bootstrap` and [draft PR #1](https://github.com/ansha-2/ha-alexa-name-sync/pull/1) with 23 passing synthetic tests.

## M2 — Home Assistant reader and enrollment

- Read registry schema/version and verify ordered aliases via WebSocket.
- Subscribe to registry updates with reconnect and full reconcile after gaps.
- Preview enrollment of eligible entities; bind stable registry ID to endpoint ID
  and appliance ID. Name equality may suggest a candidate, never authorize it.
- Persist confirmed bindings privately; detect duplicate bindings and stale IDs.
- Start with one confirmed living-room light. Opt-in scope before wider rollout.
- Verify token scope needed for registry WebSocket access on the real Supervisor;
  do not assume `homeassistant_api` alone grants registry administrative access.

## M3 — Amazon auth, writer and rollback

- Port the proven browser flow without copying runtime data or HA credentials.
- Preserve cookie domain/path; validate regional account identity before success.
- Protected persistent storage; no password/OTP retention, no raw auth logs.
- Test Ingress paths, MFA redirects and expired sessions. If Ingress is not
  compatible, document a protected enrollment alternative before installation.
- Debounce edits, serialize mutations, bounded retries/rate limiting, token refresh
  and a visible reauthentication state. No repeated login loop on failure.
- Before each write re-read identity/current name and save private rollback data.
- Detect out-of-band rename conflicts; do not overwrite an external change blindly.
- Read back expected name on the same endpoint; compare groups. Routine references
  and persistence require a separate real pilot, not inferred success.
- Alias removal does not erase history or rename anything automatically.

## M4 — Installable HA add-on

- Add validated manifest, pinned image/dependencies and Dockerfile; amd64 first.
- Separate process from HA Core; no host networking, Docker socket or privileged
  host permissions required by design. Measure actual memory before release.
- HA-authenticated Ingress UI; POST/CSRF protection and private auth routes.
- Supervisor-managed data/backup, health checks and bounded sanitized logs.
- Test build/start/stop, restart recovery, backups and scoped rollback in a lab.
- A private Git repository is not automatically installable through Supervisor:
  choose a reviewed distribution path without embedding GitHub credentials.

## M5 — Pilot and release

- Package first release on a reviewed commit/tag after the previous gates.
- User-authorized install and dry run; no production change during bootstrap.
- Living-room rename/voice test, ordinary persistence, then controlled bridge and
  add-on restart tests. Record each separately, including battery/memory impact
  where relevant. No HA Core/VM restart required by design.
- Introduce periodic read-only drift checks. Conflicting bridge name changes should
  alert and pause the affected binding rather than cause a rename tug-of-war.
- Expand opt-in enrollment only after pilot acceptance; record Drive evidence.
