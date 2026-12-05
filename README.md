# HA Alexa Name Sync

[Italiano](#italiano) · [English](#english)

## Italiano

Add-on sperimentale **0.1.18** per sincronizzare il **primo alias ordinato** di
un'entità Home Assistant con il nome del dispositivo esposto su Alexa. Nome tecnico,
entity_id e dispositivo HA rimangono invariati. Interfaccia e guida Italiano/English.

### Installazione e uso

1. Aggiungi `https://github.com/ansha-2/ha-alexa-name-sync` ai repository dello Store HA.
2. Installa **Alexa Name Sync**, aprilo come amministratore e accedi ad Amazon
   nella scheda Ingress dedicata. Password/MFA soltanto nella pagina di accesso.
3. Seleziona e salva l'etichetta delle entità esposte dal tuo bridge. Il filtro
   deve essere non vuoto per abilitare l'associazione automatica; salvarlo mette in pausa.
4. Nell'entità HA → Assistenti vocali → Alias, disattiva **nome predefinito** e
   porta al primo posto l'alias da usare su Alexa. Gli altri restano per Assist.
5. Nella sezione visibile **Sincronizzazione e recupero**, premi **Attiva associazione
   e sincronizzazione automatica** e conferma. I nuovi dispositivi identificabili
   saranno associati e rinominati; restano disponibili associazione e Apply manuali.

### Automatico e limiti

- Le nuove associazioni richiedono nome completo HA e tipo Alexa compatibile.
  Si considerano insieme nomi Alexa attuali e legacy, anche degli endpoint già associati:
  più copie dello stesso nome restano bloccate. Nessuna ricerca approssimata.
- L'alias è la destinazione della rinomina, non una prova di identità automatica.
  Il suggerimento manuale può usare anche l'alias, ma non scrive da solo.
- Sono richiesti primo alias valido, entità abilitata nel filtro, identità univoche
  e assenza di collisioni. Segue una seconda lettura prima di salvare l'associazione.
- Dopo l'associazione si conservano registry/endpoint/appliance ID: cambiare alias
  non richiede una nuova ricerca per nome. Modifiche esterne al nome Alexa bloccano
  la relativa associazione invece di sovrascriverle senza verifica.
- Rimuovere un'associazione esclude il successivo abbinamento automatico di quella
  entità. Una nuova associazione manuale rimuove l'esclusione. Nessun dispositivo è eliminato.
- Controllo ogni **5 minuti**, eventi registro con circa 3 secondi di attesa,
  almeno 15 secondi fra rinomine. Non è una scadenza garantita: rete, errori e
  numero di modifiche possono allungare i tempi. Il pannello mostra l'ultimo ciclo riuscito.
- Automatico inizialmente spento. Gli aggiornamenti non abilitano da soli le nuove
  associazioni automatiche. Pausa, filtro salvato e nuovo accesso fermano l'automatico.

Supportati light, switch, automation, cover, sensor e binary_sensor con tipo/classe
compatibile. Sensori: temperatura/umidità, contatto/apertura e movimento. Classi
sconosciute restano bloccate; non si rinominano Echo. L'etichetta non certifica la
presenza nel bridge, e l'inventario Alexa non prova raggiungibilità fisica.

Anteprima, elenco compatto espandibile e filtri visivi; Apply conferma tutte le
rinomine proposte anche su altre pagine. Storico privato e ripristino condizionale.
Le API Amazon non sono ufficiali. Nessuna licenza open source ancora scelta.

## English

Experimental **0.1.18** Home Assistant add-on synchronizing the **first ordered
entity alias** to an Alexa endpoint name. HA names, entity IDs and devices remain
unchanged. Add the public repository URL above to the HA Store and install
**Alexa Name Sync**. Open as an administrator, sign in through the dedicated
Ingress tab, select/save a non-empty entity label and put your intended alias
first in HA, disabling the computed default name.

In the visible **Synchronization and recovery** section, click **Enable automatic
binding and synchronization** and confirm. Automatic enrollment uses only exact,
normalized full HA entity names and compatible Alexa types. Current and legacy
Alexa names are checked together, including occupied endpoints: duplicates remain
blocked. Aliases are rename destinations, not automatic identity evidence. Existing
manual suggestions may use aliases and require enrollment confirmation.

New associations require a valid first alias, enabled scoped entity, unique
identities, no naming collisions and a second matching snapshot. Subsequent edits
use saved registry/endpoint/appliance IDs. External Alexa name changes block the
binding. Manual removal suppresses automatic re-enrollment; explicit manual
association clears the exclusion. No endpoint deletion or physical commands.

Periodic checks run every **5 minutes**, with approximately 3-second event debounce
and at least 15 seconds between writes. Network errors and queues can delay results;
this is not a guaranteed deadline. The last successful cycle is visible. Automatic
mode starts off; upgrades never silently enable automatic enrollment. Manual Apply
and binding remain available. Unknown sensor types, duplicates and collisions block.
Supported domains: light, switch, automation, cover, sensor and binary_sensor;
known sensor classes include temperature, humidity, contact/opening and motion.
Echo names are not supported. Inventory presence does not prove connectivity.

## Safety, backup and development

- Ingress-only administrator UI; direct-peer and CSRF checks, no host ports,
  privileged container, host networking, Docker socket or HA configuration mount.
- HA registry reads only. No HA name, alias, label or bridge changes are made by the app.
- Fresh snapshots, serialized writes, private durable journal before each mutation,
  same endpoint/appliance canonical-name read-back and semantic group comparison.
- Unverified writes stop automatic mode and require recovery review. Conditional
  rollback restores a prior name and pauses that binding. Amazon provides no atomic
  compare-and-swap; external concurrent changes cannot be ruled out completely.
- Private `/data` contains account/session cookies, OAuth state, bindings and history.
  Protect app-only backups; never commit state, credentials, private inventories or logs.
  A restored app backup does not undo names already written to Amazon.
- Pinned Python/dependency/base-image versions and hashes, privilege drop, third-party
  logging disabled. No new dependencies in 0.1.15. Linux amd64 pilot.

[User guide IT/EN](alexa_name_sync/DOCS.md) · [Security](SECURITY.md) ·
[Verification evidence and limits](VERIFICATION.md) · [Architecture](addon/PLAN.md).

Updates are ordinary HA Store updates built locally. No GitHub credentials, Actions,
public image registry or remote MPTR onboarding is required. Older local installations
have separate private data: do not run two automatic writers. Voice/routine behavior
and persistence after bridge changes remain distinct real acceptance checks.

Development uses isolated CPython 3.12 and synthetic fixtures only:

```sh
python3 -m venv .venv
.venv/bin/pip install --require-hashes --only-binary=:all: -r alexa_name_sync/requirements.txt
PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -v
node tests/test_ui.mjs
node tests/test_ui_flow.mjs
node tests/test_ui_manual_mapping.mjs
node tests/test_ui_navigation.mjs
node tests/test_ui_rebind.mjs
python3 tools/package.py
```

The deterministic allowlisted source package goes to `dist/`. The offline planner
in `src/` must match its packaged copy. No license has been selected; public visibility
does not grant a new license. See [Tasks](TASK.md) for historical acceptance gates.


### Blocchi visibili / Visible blocks

IT: La sezione sincronizzazione mostra il conteggio delle nuove associazioni univoche
ed entità da verificare. “Blocchi ed eccezioni” e il dettaglio della singola entità
spiegano motivo e azione: copie Alexa, nome HA condiviso o assente, alias non valido,
nome già utilizzato, identità occupata o esclusione manuale. Un blocco locale non
ferma le altre entità; un errore di scrittura non verificato ferma l'automatico globale.

EN: Synchronization shows unique-new-binding and review counts. The exception list
and entity details explain reasons and next actions: Alexa copies, shared/missing HA
name, invalid alias, name collision, occupied identity or manual exclusion. A local
block does not stop valid entities; an unverified write pauses global automation.


## 0.1.18 · Manual mapping for exceptions / Associazione delle eccezioni

IT: In “Blocchi ed eccezioni” e nelle schede non associate, il selettore mostra solo
endpoint Alexa compatibili e liberi. Puoi scegliere e confermare direttamente;
la conferma riporta nome/entità HA, nome Alexa, finale dell’ID e primo alias.
Il sottoelenco iniziale usa nomi attuali/legacy esatti o alias; “Cerca fra tutti
i compatibili” apre esplicitamente gli altri dispositivi con un avviso.
Candidati univoci già suggeriti possono essere preselezionati; le ambiguità automatiche
restano vuote. La scelta viene conservata per entità durante la pagina. Nomi uguali
sono distinti dall’identificativo finale. Nessun salvataggio o rinomina alla sola
selezione; Annulla non scrive. Se manca l’alias, l’associazione può essere salvata
ma la rinomina attende il primo alias valido. Senza endpoint compatibili la pagina
spiega di verificare esposizione e associazioni esistenti. Nessun matching approssimato.
Con automatico attivo, un’associazione manuale confermata può essere rinominata al
ciclo successivo. Le revisioni obsolete sono bloccate dal server: aggiorna e verifica.

EN: Exception rows and unbound entity cards offer a direct compatible/unbound Alexa
selector and explicit confirmation showing HA entity/name, Alexa name, trailing ID
and first alias. Existing unique suggestions may be preselected; automatic ambiguities
remain blank. Choices persist per entity within the page. Selection alone and Cancel
save nothing. Missing aliases do not prevent enrollment, but renaming waits for a valid
first alias. No compatible endpoints means check bridge exposure/existing bindings;
no fuzzy or invented match. Active automatic mode may rename a confirmed manual binding
on the next cycle. Stale revisions are rejected server-side: refresh and review.

The initial manual shortlist uses exact current/legacy HA names or aliases only.
An explicit “Browse all compatible devices” action exposes other typed candidates
with an identity warning. This presentation shortlist never creates automatic bindings.

## 0.1.17 · Navigazione / Navigation

IT: Menu per funzione: **Dispositivi**, **Blocchi ed eccezioni**,
**Sincronizzazione**, **Connessioni**, **Cronologia**. Barra superiore su PC,
selettore di sezione su smartphone. Stati Amazon/HA/automatico sempre visibili.
Le eccezioni mostrano un conteggio nel menu desktop. Dispositivi contiene ricerca,
filtri, anteprima, Apply e associazione avanzata; Sincronizzazione contiene
attivazione/pausa, filtro HA e recupero. La cronologia ha un collegamento al recupero.
La sezione scelta viene ricordata nello stesso browser. Un accesso mancante o in
corso apre Connessioni all’ingresso nel pannello. Passare fra sezioni non esegue
richieste API e conserva scelte e filtri nella pagina; non conferma operazioni.
Navigazione con tastiera e titoli focalizzabili; senza JavaScript le sezioni restano
leggibili. Lingua e contenuti IT/EN. Nessuna modifica al motore di sincronizzazione.

EN: Function-based pages: **Devices**, **Blocks and exceptions**,
**Synchronization**, **Connections**, **History**. Desktop top navigation and a
native section selector on phones. Amazon/HA/automatic status stays visible.
Desktop navigation shows an exception count. Devices contains search, filters,
preview, Apply and advanced binding. Synchronization contains enable/pause, HA
scope and recovery. History links back to recovery. The browser remembers the
selected page; missing/pending sign-in opens Connections when the panel starts.
Switching pages sends no API request, keeps in-page selections/filters and never
confirms operations. Keyboard-accessible controls and focusable headings. Without
JavaScript all pages remain readable. No synchronization-engine change.

## 0.1.18 · Automatic name-based reconnection / Ricollegamento per nome

IT: In modalità automatica completa, se il vecchio endpoint scompare, l’app cerca
nuovamente il **nome completo HA esatto** fra nomi Alexa attuali/legacy e verifica
il tipo. Una sola corrispondenza, primo alias valido, filtro non vuoto, identità
libere e nessuna collisione consentono di aggiornare gli ID salvati e applicare
l’alias. Due letture devono concordare; duplicati restano bloccati, anche se una
copia è già associata. L’alias è la destinazione, non l’identità automatica.
Pause manuali, esclusioni, recupero pendente e modalità automatica spenta restano
rispettati. Una modifica esterna al nome di un endpoint ancora presente conserva
le protezioni precedenti. Nessuna eliminazione o comando fisico.

Gli ID sono indirizzi operativi per API/read-back; non impediscono di ritrovare
un dispositivo ricreato con lo stesso nome HA. Il collegamento precedente viene
conservato come metadato privato. Lo storico delle rinomine resta distinto:
il rollback del nome non riporta automaticamente in vita un vecchio endpoint.
Lo stato mostra l’ultimo ricollegamento automatico e le proposte bloccate.

Come alternativa, il pannello offre un selettore già compilato quando esiste
un solo candidato compatibile/libero. **Ricollega il dispositivo selezionato**
mostra una conferma con vecchio e nuovo ID; sostituzione in un solo passaggio,
senza Remove binding e senza fase intermedia non associata. Non scrive alla sola
selezione. Rifiuta revisione obsoleta, vecchio ID ancora presente/duplicato,
nuova identità occupata o ambigua, entità disabilitata/fuori filtro e recupero
pendente. Una pausa precedente resta conservata. Identità ambigue richiedono
scelta consapevole; non vengono preselezionate.

EN: Full automatic mode resolves a missing saved endpoint again by the exact full
HA name across current/legacy Alexa names and compatible types. A unique free
identity, valid primary alias, non-empty scope and no naming collision allow
refreshing saved IDs, followed by the normal verified alias rename. Two snapshots
must agree. Duplicate names (including occupied copies), manual pauses/exclusions,
pending recovery and disabled automation remain protected. Aliases are rename
destinations, never automatic identity evidence. Existing endpoint name drift keeps
its previous protection. No deletion or physical commands.

IDs address the API and same-identity read-back; recreated IDs can be found through
the HA name. Previous identity metadata is retained privately. Name rollback is
separate and cannot restore a disappeared endpoint. The UI also offers a confirmed
atomic replacement without removing first: unique candidates are preselected,
ambiguous ones stay blank; selecting/cancelling writes nothing. Stale revisions,
present/duplicated old IDs, occupied or duplicate new identities, disabled/out-of-scope
entities and pending recovery are rejected. Existing binding pause is preserved.
