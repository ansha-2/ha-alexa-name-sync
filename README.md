# HA Alexa Name Sync

[Italiano](#italiano) · [English](#english)

## Italiano

Add-on Home Assistant per sincronizzare il **primo elemento della lista Alias**
di un’entità HA supportata con il nome del dispositivo Alexa associato esplicitamente. Mantiene
nomi tecnici, entity_id e dispositivi HA. Versione sperimentale **0.1.14**.

- Interfaccia **Italiano / English**, preferenza conservata nel browser.
- Filtro per etichetta delle entità HA; associazioni fuori filtro conservate ma bloccate.
- Disattiva il **nome predefinito** nella lista Alias e porta il nome desiderato
  al primo posto. Un alias secondario non viene scelto automaticamente.
- Anteprima, conferma dentro il pannello e conteggio delle rinomine verificate.
- Auto inizialmente spento; esiti non verificati bloccano le scritture fino al
  controllo di nome, identità e gruppi. Storico privato e ripristino controllato.
- Luci, prese/switch, automazioni, tapparelle e sensori con classe supportata; non nomi Echo. API Amazon non ufficiali; nessuna licenza open source
  ancora scelta. Visibilità pubblica del repository non equivale a licenza.

Aggiungi questo repository allo Store HA, installa, apri il pannello come
amministratore e leggi la [guida bilingue](alexa_name_sync/DOCS.md).
Non pubblicare password, cookie, token o inventari nei sorgenti, issue o log.
[Modello di sicurezza](SECURITY.md) · [Evidenze e limiti](VERIFICATION.md).

## English

Home Assistant add-on for synchronizing the **first ordered entity alias** with
an explicitly associated Alexa light, preserving HA names, entity IDs and devices.

**0.1.14 experimental pilot, installable from the HA Store repository.** Synthetic
tests cover runtime and browser proxy; actual Supervisor installation, HA registry
access and Ingress protection have also been checked. Amazon/MFA, voice and name
persistence remain separate acceptance checks; see `VERIFICATION.md`.

## Use

Choose Italiano / English in the panel. User documentation is available in both
languages. Apply uses an in-page confirmation and reports verified rename counts.


1. Install the local add-on using [these instructions](alexa_name_sync/DOCS.md).
2. Open its Home Assistant Ingress panel and sign in to Amazon in a separate tab.
3. Refresh the preview. Select one supported HA entity and its Alexa endpoint, then confirm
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

Add this public repository in Home Assistant:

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

For an alternative local source installation, follow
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

## Device overview / Vista dispositivi

IT: Il riepilogo distingue entità nel filtro HA, rinomine proposte, nomi già
allineati, associazioni mancanti e dispositivi esclusi. Ogni scheda separa nome
Alexa, alias principale e altri alias. Ricerca e filtro “Mostra” sono solo visivi:
Applica include tutte le rinomine dell’anteprima, elencate nella conferma.
“Già allineato” descrive il nome attuale, non prova una scrittura dell’add-on;
le operazioni verificate sono nello storico. I dispositivi esclusi non entrano
nel piano. Connessione e associazione sono espandibili.

EN: The overview separates HA scope, proposed renames, aligned names, missing
bindings and excluded devices. Cards show Alexa names, primary and other aliases
separately. Search and “Show” only filter the display: Apply includes all preview
renames, listed in confirmation. “Already aligned” describes the current name,
not a write performed by the add-on; verified operations appear in history.
Excluded devices never enter the plan. Connection and binding settings expand.

## 0.1.12 connection status / Stato connessioni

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
