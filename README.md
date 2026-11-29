# HA Alexa Name Sync

Home Assistant add-on for synchronizing the **first ordered entity alias** with
an explicitly associated Alexa light, preserving HA names, entity IDs and devices.

**0.1.1 pilot: source package ready for local installation.** Synthetic integration
tests cover the runtime and browser proxy. A real Supervisor installation and
Amazon/MFA/persistence pilot are separate acceptance checks; see `VERIFICATION.md`.
No production installation or Amazon rename is performed by developing this repo.

## Use

1. Install the local add-on using [these instructions](alexa_name_sync/DOCS.md).
2. Open its Home Assistant Ingress panel and sign in to Amazon in a separate tab.
3. Refresh the preview. Select one HA light and its Alexa endpoint, then confirm
   that they represent the same physical light. No name-based automatic pairing.
4. Put the intended human name first in that entity's HA aliases. A computed
   default (`null`) first means no automatic name; move the human alias ahead.
5. Apply the preview once. Check voice control and device groups, then enable
   automatic synchronization for subsequent alias edits on enrolled lights.

All additional aliases remain available to Assist. No machine prefix or suffix is
needed. Removing an alias leaves the current Alexa name unchanged. This release
supports `light.*` and Amazon `LIGHT` endpoints only, not Echo speaker names.

## Protections

- Stable registry / endpoint / appliance identities, explicit enrollment and
  collision checks; ambiguous, disabled or missing devices do not get renamed.
- Preview revisions, serialized mutations and fresh HA/Amazon reads before writes.
- Durable private write-ahead history and conditional rollback with read-back.
- An external rename blocks that binding. An uncertain write disables automation
  until reviewed. Rollback pauses the binding to avoid immediately reapplying it.
- Ingress-only UI, direct-peer restriction, CSRF checks, no published host ports,
  no host network, Docker socket, privileged mode or HA configuration directory mount.
- Separate process, privilege drop to UID/GID 1000, private `/data`, fixed dependency
  versions and wheel hashes, pinned base image digest, no third-party debug logs.
- Automatic writes initially off. Bounded read-only reconciliation every five
  minutes and debounced registry events. At least 15 seconds between mutations.

Names are limited to 128 characters, without controls, `#` or `_` as application
policy. Amazon's unofficial APIs can change. Group membership is checked after
writes; routine behavior and bridge persistence require the real pilot.

## Installation and updates

After this repository is public and the reviewed code is on `main`, add:

```text
https://github.com/ansha-2/ha-alexa-name-sync
```

in Settings → Apps/Add-on Store → Repositories. Install **Alexa Name Sync** from
that repository. Later version changes are offered as ordinary HA Store updates;
the image builds locally using the pinned dependencies. No GitHub credentials,
Actions workflow or public container registry are required.

A previous **local** installation (`local_alexa_name_sync`) is a separate app
with separate private storage. Stop it before configuring the repository version.
Sign in again in the repository app; do not move cookies through Git or source
archives. Keep the local app until the new one passes its pilot, then remove it
when no longer needed. Do not run both automatic writers concurrently.

If the repository is still private, use the local source folder described in
`alexa_name_sync/DOCS.md`. `python3 tools/package.py` makes an allowlisted source-only
tar in `dist/`. Neither installation path stores private state in this repository.

## Development

CPython 3.12, Linux amd64. In an isolated environment:

```sh
python3 -m venv .venv
.venv/bin/pip install --require-hashes --only-binary=:all: -r alexa_name_sync/requirements.txt
PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -v
python3 tools/package.py
```

No GitHub Actions, remote MPTR profile or public image publishing is configured.
State, cookies, tokens, bindings, backups, account details and personal inventories
stay outside Git. Use synthetic fixtures only. `src/.../planner.py` is the offline
API; its packaged copy must remain byte-identical (tested).

[Tasks](TASK.md) · [Architecture](addon/PLAN.md) · [Security](SECURITY.md)

References: [HA aliases](https://www.home-assistant.io/voice_control/aliases/),
[Ingress](https://contributors.home-assistant.io/apps/guides/ingress/),
[AlexaPy](https://pypi.org/project/AlexaPy/1.38.0/).

No open-source license selected. Repository visibility does not change runtime
credential handling or grant a new software license.
