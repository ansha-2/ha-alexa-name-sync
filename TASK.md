# 0.1.0 delivery and acceptance

## Implemented

- [x] First ordered alias, computed default, collisions and stable identity planner.
- [x] Read-only extended HA registry client, reconnecting subscription, debounce.
- [x] Explicit enrollment, revision checks, removal and reviewed conflict resume.
- [x] Dedicated Amazon browser flow, scoped cookies, account validation and expiry.
- [x] Serialized writer, fresh snapshots, read-back and semantic group comparison.
- [x] Private SQLite state, durable write-ahead history, restart recovery and rollback.
- [x] Ingress panel, actual-peer restriction, POST/CSRF, sanitized errors and logs.
- [x] amd64 manifest, Dockerfile, privilege drop, pinned base/dependency hashes.
- [x] Private-repo local installation guide and deterministic allowlisted tar package.
- [x] Synthetic integration/fault tests. See VERIFICATION.md for run evidence.

## Delivery gates

- [x] Docker-format build, manual healthcheck, UID/GID drop, source hashes,
  idle memory and clean stop/restart persistence verified with rootless Podman.
- [x] Public repository registration, Supervisor install, provided-token registry /
  administrator checks and Ingress/CSRF acceptance. Repository instance running;
  local instance stopped and retained. No Amazon sign-in performed by these checks.
- [ ] Actual Amazon login + MFA through that Ingress path; session restart validation.
- [ ] First enrolled light: rename/readback, voice, groups/routines and rollback.
- [ ] Ordinary persistence; separately authorized bridge restart persistence test.
- [ ] Expand enrollment after pilot acceptance; enable start-on-boot deliberately.

Real tests require the user's HA/Amazon environment and remain separate from
synthetic evidence. No HA Core, bridge, VM or host restart is part of development.
No GitHub Actions/remote MPTR job, automatic release or public repository enabled.

## 0.1.15 authorized extension

- [x] Explicit administrator opt-in for full automatic enrollment/synchronization.
- [x] Exact default-name and type matching, current/legacy union, duplicate guards.
- [x] Persistent manual-removal exclusions and pause checks before automatic writes.
- [x] Visible IT/EN controls, interval and last successful cycle.
- [x] Synthetic planner/runtime/HTTP/UI acceptance.
- [ ] Physical voice and future bridge persistence acceptance for automatic enrollment.

Older manual-only bullets above describe the original release contract. Current
user guide and SECURITY.md describe the explicitly enabled 0.1.15 extension.
