# HA Alexa Name Sync

Home Assistant add-on project to synchronize entity aliases with Alexa endpoint
names while preserving technical Home Assistant names and entity IDs.

**Status: development bootstrap, not an installable add-on.** The current milestone
provides a pure, offline rename planner and tests. Amazon login, Home Assistant
subscriptions, an Ingress UI, persistent storage and the actual writer are not
implemented in this repository yet. Nothing here changes live devices.

## Intended user workflow

1. Connect your Amazon account through the add-on UI, completing MFA yourself.
2. Confirm the initial entity-to-Alexa-endpoint associations in a preview.
3. Put the desired human name first in the entity's Home Assistant aliases.
4. The add-on detects subsequent alias edits and applies verified name changes.

No `alexa_name` alias, suffix or marker is required. Additional aliases remain
available to Assist. If the default technical name is first, turn off its switch
or move the desired alias ahead of it in Home Assistant. Automatic behavior will
be restricted to explicitly enrolled entities and verified endpoint identities.

## Current alias contract

- Accept the ordered registry alias array, with `None` representing HA's computed
  default name. An unordered collection or an expanded name list is not suitable.
- Use the **first entry** only. If it is the computed default or empty, do not
  invent a name or silently select a later alias.
- Alias removal means **leave the current Alexa name unchanged**, not reset it.
- The initial pilot permits light entities and LIGHT endpoints only.
- A missing or inconsistent stable binding blocks the plan. No fuzzy matching.
- Duplicate requested names, existing name collisions and shared endpoint bindings
  block affected plans. Unchanged names produce no write.
- Names are limited to 128 characters in this pilot, with no controls, `#` or `_`.
  This is an application policy, not a claim about all Amazon naming limits.

## Local validation

Python 3.11 or newer. The planner has no third-party runtime dependencies:

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

These are synthetic unit tests; they do not authenticate to HA/Amazon, run Docker,
test Ingress, attest routine preservation or demonstrate automatic synchronization.
No GitHub Actions or MPTR jobs have been configured.

See [TASK.md](TASK.md) for milestones and [addon/PLAN.md](addon/PLAN.md) for the
packaging, authentication and deployment design.

## Git and credentials

Repository: https://github.com/ansha-2/ha-alexa-name-sync

Development on feature branches and reviewable pull requests. No installer is
published from this bootstrap. Runtime cookies, OAuth tokens, backups, endpoint
bindings and personal inventories must never enter Git. The intended application
state is private persistent add-on storage, not source-controlled files.

AlexaPy uses unofficial Amazon APIs. Authentication or mutations may break when
Amazon changes its services. We will reuse the separately tested approach with
scoped cookies and validated identity; this bootstrap does not import any session
or user-specific prototype file.

## References

- [Home Assistant alias behavior](https://www.home-assistant.io/voice_control/aliases/)
- [Home Assistant app configuration](https://contributors.home-assistant.io/apps/reference/configuration/)
- [AlexaPy 1.38.0](https://pypi.org/project/AlexaPy/1.38.0/)

Project-specific development stage; no open-source license selected yet.
