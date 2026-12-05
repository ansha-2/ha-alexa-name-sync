# 0.1.18

- Full automatic mode reconnects missing saved endpoints by unique exact HA name
  and compatible Alexa type, then applies the first alias with verified read-back.
- Keeps pause/exclusion/scope/alias/collision/recovery checks and requires two
  agreeing inventories. IDs remain operational addresses, refreshed when recreated.
- Manual fallback: preselected unique proposal and confirmed atomic replacement;
  no remove-first step, no write on selection, ambiguity stays unselected.
- Previous identity retained; old name journal kept intact. IT/EN reconnection
  guidance and last automatic reconnection time. No physical commands/deletion.

# 0.1.17

- IT: Menu per funzione con cinque sezioni, barra desktop e selettore mobile;
  stati sempre visibili, conteggio eccezioni, collegamenti a recupero e cronologia.
- EN: Five function-based pages, desktop top navigation, mobile section selector,
  persistent status cards, exception count and recovery/history shortcuts.
- Local page preference only; navigation preserves forms and makes no API calls.
- Authentication failures remain visible; missing/pending sign-in opens Connections.
- IT/EN labels, keyboard focus, native controls; backend static allowlist includes
  the new navigation module. No engine, permission or write-policy changes.

# 0.1.16

- Direct manual mapping controls in exception rows and unbound entity details.
- Compatible unbound endpoint options, persistent per-entity choices and stable ID suffixes.
- In-page confirmation names both identities and the alias; Cancel/selection never save.
- Missing alias and unavailable compatible endpoints have explicit guidance in IT/EN.
- Automatic matching, server enrollment/revision gates and writer safeguards unchanged.

# 0.1.15

- Explicit opt-in for automatic enrollment and first-alias synchronization inside a required HA label scope.
- Match the full HA entity name against the union of current and legacy Alexa names; aliases are destinations, not automatic identity evidence.
- Block duplicate/shared/occupied endpoints, unsupported types, invalid aliases and naming collisions; re-read before enrollment and every write.
- Preserve stable bindings; manual removal suppresses automatic re-enrollment until explicit enrollment.
- Visible IT/EN synchronization controls, confirmation, fixed five-minute interval and last successful cycle.
- Visible per-entity block reasons and next actions, with a global exception summary.
- Pause checks before each automatic Amazon mutation. Existing installations do not silently opt into enrollment.

# 0.1.14

- Suggest compatible unbound Alexa devices by unique HA default/primary-alias name match.
- Explicit legacy-name fallback, ambiguity handling and blank selection when no unique candidate.
- Manual choices persist per entity; confirmation remains required.
- Read HA friendly names without exposing full states in preview. No automatic enrollment.

# 0.1.13

- Compact expandable device rows, with name/status first and controls inside details.
- Count filters prioritize missing aliases and blocked/proposed/aligned entities.
- Direct shortcut to select the entity for explicit binding; never writes automatically.
- Display pagination (20 rows), mobile toolbar and compact connection indicators.
- Advanced synchronization and history collapse independently. IT/EN parity retained.

# 0.1.12

- Inventory light, switch, automation, cover, sensor and binary_sensor entities.
- Explicit class/type compatibility for lights, plugs/switches, blinds, temperature, humidity, contact and motion sensors.
- Alexa selector filtered by selected HA type; enrollment and pre-write type checks.
- Unknown sensor classes remain visible and blocked. No guessed bindings.
- Default device view shows entities included by HA label.

# 0.1.11

- Clear the compact connection status as well as the cards after a failed read.

# 0.1.10

- Always-visible IT/EN Amazon session, HA connection and automatic mode cards.
- Status read time, visible refresh failure and 30-second foreground status refresh.
- A failed status read blocks actions and does not present stale state as current.

# 0.1.9

- IT/EN responsive device cards, summary counts, search and display filters.
- Separate Alexa name, primary alias, other aliases and verified history.
- Read-only excluded catalog kept outside write plans and revision.
- Display filtering never changes Apply targets or binding rules.

# Changelog

## 0.1.8

### Italiano

- Legge il nome principale dell'endpoint Alexa, conservando quello legacy per confronto.
- Ripiega sulla lettura legacy se il campo principale non è supportato dal mercato.
- Registra la fonte del nome nello storico delle scritture e dei controlli.

### English

- Read the Alexa endpoint's own name; retain its legacy name for comparison.
- Fall back to legacy reads when the marketplace does not support the primary field.
- Record the name source in write and recovery history.

## 0.1.7

### Italiano

- Pannello e guida utente Italiano/English, inclusa la scelta del primo alias.
- Conferme dentro la pagina; annullamento esplicito e conteggio rinomine verificate.
- Errori ammessi e tradotti, salvati nello storico senza messaggi privati Amazon.
- Recupero bloccato finché nome, identità e gruppi non risultano verificabili.

### English

- Italiano/English panel and user guide, including first-alias selection.
- In-page confirmations; explicit cancellation and verified rename count.
- Allowlisted translated errors recorded without private Amazon messages.
- Recovery stays blocked unless name, identity and groups can be verified.

## 0.1.6

- Select a persistent HA entity-label filter in the panel; changing it pauses auto.
- Only matching lights are offered for enrollment. Existing bindings outside the
  filter remain visible and blocked; label removal is rechecked before writes.
- Keep rollback available for existing bindings. No automatic name matching.
- Explain computed default name vs first explicit alias in the preview.

## 0.1.5

- Use a fresh public cache key for each login URL to bypass previously cached 410s.
- Strip that key before upstream requests; reject an older attempt entry link.
- Apply no-store/no-cache headers to every response, including guard exceptions.
- Read the live login URL from status rather than restoring a fixed cached URL.

## 0.1.4

- Redirect completed/expired login tabs to the panel instead of a dead-end 410.
- Recover after add-on restart without depending on in-memory login state.
- Never replay expired POST credentials; use a local Ingress-only 303 target.
- Refresh local connection status while login is active and on returning to panel.

## 0.1.3

- Provide a mobile-friendly login completion page with a direct return to the panel.
- Add a close-tab button with same-tab panel fallback when closing is blocked.
- Remove callback query from browser history and never echo it in page content.
- Preserve the verified session while returning; no browser Back required.

## 0.1.2

- Protect Amazon native forms with a session nonce when Origin/Referer are absent.
- Strip the nonce before forwarding; bind authentication to its initiating admin.
- Reject missing/invalid nonce and conflicting origins before contacting Amazon.
- Restore the login link after panel reload; disable conflicting operations and
  allow an explicit restart of the login attempt.
- Multipart authentication forms fail closed; ordinary URL-encoded forms supported.

## 0.1.1

- Fix login when browser/WebView omits Origin or sends an opaque origin.
- Keep mandatory CSRF and administrator/peer checks; reject conflicting origins.
- Validate browser-provided callback origin; preserve same-origin native form checks.
- Prepare repository installation and HA Store version updates.

## 0.1.0

- First local-install pilot: Ingress UI, dedicated Amazon login, ordered HA aliases.
- Explicit stable bindings, preview, automatic event reconciliation and drift guard.
- Private durable mutation journal, identity/group read-back and guarded rollback.
- Fixed amd64 dependency hashes and base digest; no published host ports.
