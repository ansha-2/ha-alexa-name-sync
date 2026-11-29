# Verification

## 0.1.1 correction — 2026-11-29

69 synthetic tests pass in the isolated development environment. Eight added
regression tests exercise missing/opaque Origin with valid CSRF, missing CSRF,
conflicting origin, cross-site metadata, invalid callback origins, login URL
construction and native form Referer fallback. The installed 0.1.0 source matched
the development baseline before any change. Actual browser header loss is not
attributed to a specific proxy without a sanitized request capture.

Pre-publication audit reviewed the four existing commits (35 changed-file patches,
30 distinct source paths, 127022 patch characters). No credential/session artifacts,
JWT/Amazon OAuth values, private key blocks, personal inventory markers or non-fixture
account emails were found. Real runtime state and the separate prototype are not
part of the Git tree or the package. Only reserved-domain synthetic account/cookie
fixtures are present in tests. This is a scoped source/history review, not an
independent security audit or a forensic proof about every possible secret format.

Container, deployment and public-channel results are recorded in the HOME delivery
report; earlier 0.1.0 evidence below remains identified by its original image ID.

## 0.1.0 pilot evidence

Date: 2026-11-28 UTC. Synthetic inputs only; no real HA or Amazon session used.

## Verified in development

- **61 tests passed** in the isolated CPython 3.12 environment. Planner, ordered
  aliases/default, identity/collisions, enrollment, revisions, external changes,
  concurrent writes, late alias edits, write-ahead durability, failed read-back,
  changed groups, rollback, cold SQLite backup/restore and restart recovery.
- Actual aiohttp HTTP and WebSocket clients/servers on loopback: extended HA registry
  schema, CSRF, administrator restriction, peer spoofing rejection, sanitized errors,
  offline pause and enrollment. HA user/group semantics follow Core 2026.6.1 source.
- Actual AlexaPy/AuthCaptureProxy with HTTPX mock transport: initial global Amazon
  OAuth page, form URL rewriting through a synthetic Ingress prefix and form POST.
  Cookie scope is tested across regional/global domains. Intermediate verification
  is not success; failed identity validation never finalizes a session.
- Node syntax check for the embedded UI script; YAML parser and static capability /
  ingress / backup / architecture checks. This is not Supervisor schema acceptance.
- Full amd64 **Docker-format image built** using rootless Podman, fixed wheel hashes
  and pinned Python base. Image ID:
  `46b1a506aa0e1f92496d09e0f3c5f59a7c8081100184c23d049eaea7bf1db3e3`.
- The source in all seven `/app` files matched the built image by SHA-256.
- Service start; actual health endpoint and manual configured healthcheck passed.
  Direct loopback UI access rejected. Service UID/GID **1000/1000**. Idle RSS/high
  water reading **59084 KiB (~57.7 MiB)**, no connected Amazon account. Not a peak
  measurement for authentication or a real inventory.
- Stop exit code **0**; restart retained a synthetic SQLite marker and automatic
  mode remained off. Lab container stopped and removed after the check.
- The prior 59-test suite also passed inside the built image with networking off;
  final 61-test container rerun is recorded in the delivery report.

## Lab limitations and changes

Host Docker socket access was unavailable. Rootless Podman was used instead.
The initial build ran out of space on the already nearly-full root filesystem;
only this task's four temporary image layers were removed. Build/storage/temp were
moved to the `/apps` volume. No unrelated data or service was changed. Root storage
remains nearly full and needs a separate authorized maintenance task.

Podman could not register automatic healthcheck timers without a systemd user
session; the **same configured healthcheck was run manually**. Docker-format
packaging preserves its HEALTHCHECK, unlike the first experimental OCI-format
build. Two deprecation notices in AuthCaptureProxy (`has_body`) appeared in tests;
they did not fail the requests. No production service restart occurred.

## Pending actual acceptance

- Supervisor installation/build and supplied-token registry/admin-list access.
- Correct actual Ingress user headers, HTTPS prefix and new-tab Amazon MFA flow.
- Saved account session restored on app restart; expiry/re-authentication behavior.
- First enrolled light: rename/read-back, voice, existing groups and routines.
- Ordinary persistence and a separately authorized bridge restart.
- Actual idle/authentication/inventory memory and long-running behavior.

The earlier separate prototype's reported success is not evidence that these
add-on-specific live checks have passed. The source package is prepared for local
pilot installation; it is not installed on the user's HA by this delivery.
