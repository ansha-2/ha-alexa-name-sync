# Verification

## Public repository installation — 2026-11-29

The repository is public. Anonymous clone succeeded at
`d2235e8857c2efb427e19d1143d68ca9db97213f`; all 30 tracked files matched reviewed
sources. A full Git object scan checked **8 commits and 45 blob versions**
(179399 bytes), including historical content. No runtime credential artifacts,
JWT/Amazon token values, private-key blocks, personal inventory markers or non-fixture
source email were found by the scoped checks. This does not claim an independent
security audit or proof against every possible secret format.

The public URL was added to the actual HA Store. The repository app
`1095ca39_alexa_name_sync` installed at 0.1.1 and started. The previous local app
was backed up privately, stopped and retained with manual boot. Only the repository
app is exposed in the sidebar. Its automatic update installation and alias writer
remain off; future version updates are offered by the Store for explicit approval.

Actual repository-instance checks: UI/status HTTP 200; HA connected; valid CSRF
without native Origin accepted (200); missing CSRF and foreign Origin rejected
(403). Amazon state was unauthenticated, with no login in progress or mutation
history in the previous local instance. No account/cookie migration was necessary
or performed. The user signs in through the repository app's Ingress interface.
No Amazon sign-in, device rename, Core, bridge, VM or host restart occurred.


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

The 0.1.1 Docker-format image built successfully and all 69 tests also passed
inside it with networking disabled. Image ID:
`36221274f04cceca050caa61ef4f7a7a3f9e2e67ad3a013072e581994ec0e335`.

The installed local app was upgraded to 0.1.1 after a protected app-only backup
and a separately verified source backup. Its real Ingress UI/status returned 200;
a harmless request with valid CSRF but no native Origin returned 200, while missing
CSRF and an explicit foreign Origin both returned 403. The no-op probe first
confirmed automatic synchronization was off. No Amazon sign-in or device mutation
was performed. Actual browser MFA/voice/rename acceptance remains pending.

The public distribution channel is prepared on main; the visibility change and
subsequent repository installation are verified in the section above. No real runtime session, backup contents,
private key, endpoint inventory or operational address is included in Git.
Detailed private deployment evidence is recorded in the HOME delivery report;
earlier 0.1.0 evidence below retains its original image ID.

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

## 0.1.2 form correction — 2026-11-29

78 synthetic tests pass locally, including the real AlexaProxy through the real
Ingress middleware with a mock Amazon transport. Native POST without Origin or
Referer succeeds only with the per-session nonce. Missing/wrong/rotated nonces,
foreign origins, cross-site fetch metadata and another administrator are rejected
before upstream traffic. The nonce is absent from forwarded form bodies and
headers. Foreign/GET forms receive no hidden nonce; multipart fails closed.

Panel reload restores an in-progress login link. Conflicting operations remain
disabled until authentication is closed; restarting requires a valid email and
explicit confirmation. No real Amazon credentials or device renames were used
in these tests. Real credential/MFA completion requires user acceptance.

## 0.1.3 login completion — 2026-11-29

81 synthetic tests pass locally, including successful/failed completion through
the real proxy and Ingress middleware with a mock upstream. The completion page
returns to the Ingress panel without browser Back and preserves authenticated
state. Callback codes never appear in generated content. Node verifies JavaScript
syntax, history cleanup, and panel fallback when close is allowed or throws.
Actual mobile-window acceptance remains a user check. No credentials or real
device writes are used by these tests.

## 0.1.4 expired-tab recovery — 2026-11-29

Regression coverage adds completed-page reload, stale callback URL, expired POST
without replay, restart without in-memory base and malicious redirect targets.
All inactive auth routes return a local 303 to Ingress panel; unknown/invalid
Ingress prefixes fall back to HA root. No upstream traffic or login starts occur.
Panel refreshes local status while authenticating and on visibility/focus return.

## 0.1.5 cached auth-error recovery — 2026-11-29

Login entry URL now carries a new public cache key per attempt; the server strips
it before forwarding. Tests cover live status URL, changed attempt identity,
older-attempt rejection and no-cache headers on native-form/API/admin errors.
The earlier bare 410 bypassed the guard's post-handler no-store header. Browser
cache reuse is a plausible cause of the reported old text, not directly observed
on the user's phone. No-cache middleware now covers all HTTP exception paths.

## 0.1.6 label scope — 2026-11-29

Synthetic coverage includes matching and excluded lights, preservation of bound
outsiders, blocked enrollment/write after label removal, persistence, automatic
pause, invalid labels, stale previews and CSRF-protected configuration. Rollback
remains an explicit independent operation. No real device rename is required
to verify filtering. The first-entry alias contract is unchanged.

## 0.1.7 IT/EN and Apply / Lingue e conferma

Italiano: guide utente e pannello IT/EN; test del modulo UI completo con DOM
simulato verificano cambio lingua, annullamento senza POST, conferma con un solo
POST, conteggio verificato e Apply disabilitato senza modifiche. Non è una prova
sul telefono. Recupero verificato in test per nome vecchio, nome nuovo, gruppi
cambiati e modifica esterna. La rinomina reale resta una verifica separata.

English: bilingual user guides and panel. Full UI module tests with a synthetic
DOM cover language switching, cancellation without POST, confirmation with exactly
one POST, verified counts and disabled no-op Apply. This is not a phone acceptance
test. Recovery tests cover old/new names, changed groups and external edits.
Real rename acceptance is a separate gate.

## 0.1.8 primary vs legacy names / Nome principale e legacy

Italiano: test sintetici confrontano nome principale e nome legacy divergenti e
il ripiego quando il mercato non supporta il campo principale. Identità e
controlli gruppi restano obbligatori; le fonti di lettura sono registrate.
English: synthetic tests cover differing primary and legacy names and fallback
when the primary field is unsupported. Identity/group checks remain mandatory;
write and recovery history records the read-back source.

## 0.1.9 device view / Vista dispositivi

110 synthetic Python tests pass, including excluded-catalog isolation: excluded
entities cannot be enrolled, do not enter plans and do not affect the optimistic
revision. Both Node suites pass; the full UI test hides every row and confirms
that Apply still lists the complete pending rename set, with zero POST on cancel.
A local Chromium check with synthetic inventory passes in Italian and English,
at desktop 1280 px and mobile 390 px: no horizontal overflow, five cards, search,
status filter, empty state and confirmation. No Amazon writes during these checks.
This is not acceptance on a physical Companion App device.

IT: schede e filtri verificati anche in Chromium locale con inventario sintetico;
nessun accesso o modifica a dispositivi reali durante i test.

## 0.1.11 connection status / Stato connessioni

IT: Tre riquadri sempre visibili mostrano sessione Amazon disponibile/accesso
necessario/in corso, collegamento HA e modalità automatica. L’ora indica l’ultima
lettura del pannello, non una nuova autenticazione Amazon. Aggiornamento ogni
30 secondi a pannello visibile e al ritorno sulla pagina. In caso di errore lo
stato diventa non disponibile e le operazioni sono disabilitate fino al recupero.

EN: Always-visible cards show Amazon session, HA connection and automatic mode.
The timestamp is the panel’s last status read, not a new Amazon authentication.
Status refreshes every 30 seconds while visible and on return. Failed reads show
unavailable status and disable operations until connectivity recovers. Synthetic
UI checks cover available, pending, missing and failed states in IT/EN.

## 0.1.12 · Entity types / Tipi di entità

IT: Inventario light, switch, automation, cover, sensor e binary_sensor. I tipi
Alexa ammessi dipendono dal dominio e, per i sensori, dalla device_class HA:
temperatura, umidità, contatto/apertura e movimento. Classi sconosciute o non
supportate restano visibili ma bloccate. Il selettore Alexa mostra solo endpoint
compatibili non associati. Un’associazione richiede conferma esplicita: identità
HA registry, endpoint e appliance Alexa vengono poi ricontrollati. Alias principale,
collisioni, modifiche esterne, gruppi e rilettura rimangono obbligatori. Nessuna
associazione automatica per nome. Il filtro HA è distinto dall’inventario effettivo
del Matter Hub: un’etichetta può includere anche entità non esposte dal bridge.
La presenza nell’inventario non certifica raggiungibilità fisica o connettività.

EN: Inventory includes light, switch, automation, cover, sensor and binary_sensor.
Alexa type compatibility depends on domain and sensor device_class. Supported
classes include temperature, humidity, contact/opening and motion. Unknown classes
remain visible and blocked. The selector lists compatible, unbound Alexa endpoints.
Bindings require explicit confirmation, never friendly-name guessing. Registry,
endpoint/appliance identities, primary alias, collisions, groups and read-back are
checked before/after writes. HA label scope is not the bridge inventory: labels
may contain entities the bridge does not expose. Inventory presence is not proof
of physical connectivity. Existing bindings persist; no renames during upgrade.

## 0.1.13 · Compact mobile view / Vista mobile compatta

IT: Ogni riga mostra nome, tipo e stato. Toccare la riga apre nome Alexa, alias,
identificativo HA, motivo dello stato e azioni. I conteggi filtrano la sola vista;
“senza alias” evidenzia le attività rimaste. La scorciatoia di associazione seleziona
l’entità nella configurazione, senza creare binding o rinominare. Elenco paginato
a 20 righe; Applica considera sempre tutte le proposte dell’anteprima, anche nelle
altre pagine. Sincronizzazione avanzata e storico sono espandibili.

EN: Compact rows show name, type and status; tap to expand aliases, Alexa name,
HA identity, reason and actions. Count filters affect display only. The binding
shortcut selects the entity in settings without creating a binding or rename.
Display pages contain at most 20 rows; Apply still confirms every preview rename
including hidden pages. Advanced synchronization and history are collapsible.

## 0.1.14 · Suggested bindings / Associazioni suggerite

IT: Il selettore propone un candidato solo per corrispondenza univoca del nome
predefinito HA o alias principale con un endpoint Alexa compatibile, non associato.
Prima si confronta il nome attuale Alexa; il nome legacy viene usato come fallback
e segnalato. Mai corrispondenze parziali o approssimate. Nomi ambigui, identità
duplicate e candidati condivisi da più entità non vengono preselezionati. Puoi
cambiare scelta; la scelta manuale resta per quell’entità. Occorre confermare
l’associazione; il suggerimento non salva nulla e non rinomina. Alias e controlli
di identità/tipo/collisioni/rilettura rimangono invariati. Il nome HA è letto da
friendly_name dello stato corrente; gli altri attributi non sono esportati.

EN: The selector suggests only a unique compatible unbound Alexa endpoint matching
the HA default name or primary alias. Current Alexa names take precedence; legacy
names are a labelled fallback. No partial or fuzzy matching. Ambiguous/shared
candidates and duplicate identities are not selected. Manual choices persist per
entity. Explicit enrollment confirmation is still required; suggestions never
create bindings or rename devices. HA names come from current friendly_name; full
state attributes are not included in preview. Writer safeguards remain unchanged.


## 0.1.15 · Automatic enrollment and visible exceptions

Verified in local Linux/CPython 3.12 development: 141 synthetic Python tests,
both Node UI suites, and Chromium IT/EN at 390/1280 pixels. Tests cover exact
HA default/legacy matches, union ambiguity including bound endpoints, shared HA
names, alias destination-only semantics, invalid/default aliases, disabled/outside
scope/type mismatch, occupied/duplicate identities, collision visibility, two-read
candidate changes, stable-ID alias edits, idempotence, manual-removal exclusions,
explicit full-mode HTTP opt-in, offline pause and pause during a rate-limit wait.
Failed writes preserve the binding/journal and require recovery; no implicit retry.
The UI proves cancel sends zero requests, explicit confirmation enables full mode,
and pause stops it. Reasons/actions for duplicates and manual exclusions are shown.
No browser errors or horizontal overflow. All browser endpoints are synthetic.

Docker-format build with unchanged pinned dependencies is verified locally using
rootless Podman. The synthetic suite also runs with network disabled and sources
read-only; no production sessions, credentials or physical devices are provided.
The host does not permit requested cgroup quotas; no resource-limit acceptance is
claimed. Real Supervisor installation, automatic Amazon renames, voice behavior and
future bridge persistence are separate gates documented privately, not inferred
from these tests. This repository contains no private inventory or runtime state.

Explicit full-mode activation extends the original manual-only contract. New
installations and upgrades do not silently opt in. Required label scope and strict
unique-name checks are enforced server-side. Read-only manual suggestions remain
separate from durable automatic enrollment and the verified rename journal.


## 0.1.16 · Manual exception mapping

UI-only change; Python engine/server/planner/dependencies are unchanged from 0.1.15.
Three Node suites passed, including new regression coverage for ambiguous typed
options, missing name candidates, explicit extended browsing, no-alias guidance,
confirmation/cancel, persisted choices and stale-revision rejection without retry.
Chromium synthetic IT/EN390/1280 passed: shared choices across inline/main forms,
compatible type filtering, ID suffixes for identical names, no compatible endpoint,
no guessed shortlists, cancel zero requests, one confirmed simulated enrollment,
and stale rejection. No page errors or horizontal overflow. No real enrollment or
Amazon rename is implied by these UI tests. Prior 141 Python PASS evidence belongs
to 0.1.15; it is not presented as a new run for this UI-only change.

## 0.1.17 · Function-based navigation

Five pages with responsive desktop/mobile navigation, remembered local page,
shared status overview, exception count, cross-page binding/recovery shortcuts.
UI navigation tests and existing confirmation/manual mapping regressions run
against synthetic data. Page changes make zero API calls and keep form selections.
Browser and runtime deployment results belong to the private acceptance report;
no real-device voice, physical switching or new Amazon rename acceptance implied.
Python runtime differs only in the explicit static-module allowlist.

## 0.1.18 · Missing endpoint reconnection

Synthetic tests cover exact-name automatic replacement and subsequent verified
rename; opt-in/pause, duplicate name, changed second snapshot, occupied/duplicate
new identities, present/duplicate old endpoint, scope/disabled entity, stale
revision, pending recovery and CSRF. Atomic manual replacement preserves other
bindings/history/pause. UI tests cover unique preselection, blank ambiguities,
cancel and confirmed/stale replacements. Private real deployment results are
separate; source tests do not attest physical device/voice acceptance.
