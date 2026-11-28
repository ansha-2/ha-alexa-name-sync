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
- The current planner has no network or write capability. Do not claim the add-on
  is installable or validated on Supervisor until the milestone gates are met.

Test: `PYTHONPATH=src python3 -m unittest discover -s tests -v`.
