# Repository instructions

Scope: HOME; repository `ansha-2/ha-alexa-name-sync`.

- This is an add-on development project, not the live Home Assistant config.
- Follow the HOME bootstrap and relevant DEV/container instructions. Never use
  another account's credentials. No sudo, HA restarts or bridge changes implied.
- Source and technical project files are maintained in this Git repository.
  User-specific HOME reports remain on Drive; do not embed private inventories
  or operational credentials in project files.
- Work on feature branches; inspect diffs and test before publishing. No forced
  push or deployment from a draft change. No GitHub Actions/MPTR onboarding by
  implication. Read the current common MPTR guide/status before remote testing.
- Runtime secrets and stable endpoint bindings stay outside Git. Synthetic data
  only in tests. Never copy the private Amazon session or HA prototype backup.
- Keep the first-ordered-alias contract explicit. Block ambiguous identities,
  duplicate names and concurrent name changes rather than guessing.
- Treat authentication, enrollment, preview, write and rollback as separate phases.
  Amazon acceptance requires read-back on the same endpoint/appliance identity.
- The runtime can authenticate and rename enrolled endpoints. Tests must inject
  synthetic HA/Amazon services; never run tests against real accounts implicitly.
- Distinguish source-package availability, container verification, real Supervisor
  acceptance and Amazon/voice/persistence acceptance. Do not conflate these gates.

Test: install `alexa_name_sync/requirements.txt` into an isolated CPython 3.12
environment with `--require-hashes --only-binary=:all:`, then run
`PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -v`.
