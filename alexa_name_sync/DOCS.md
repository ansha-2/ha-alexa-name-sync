# Alexa Name Sync 0.1.14

[Italiano](#italiano) · [English](#english)

## Italiano

### Installazione e aggiornamenti

Aggiungi `https://github.com/ansha-2/ha-alexa-name-sync` ai repository dello Store
Home Assistant e installa **Alexa Name Sync**. Gli aggiornamenti successivi sono
proposti nello Store; l'immagine viene compilata localmente da sorgenti e dipendenze
congelate. Non servono credenziali GitHub, CI o un registro immagini pubblico.
Versione sperimentale, Linux amd64; le API Amazon non sono ufficiali.

Apri il pannello come amministratore HA. Usa HTTPS da remoto. Non esporre la porta
interna, non disabilitare i controlli Ingress/CSRF. Le opzioni dell'add-on non devono
contenere password. Scegli **Italiano / English** nel pannello: la preferenza resta
nel browser, non modifica il marketplace né l'account Amazon.

Una precedente installazione locale è una app separata, con dati privati separati.
Fermala prima di usare quella repository; non avviare due scrittori automatici.
Non spostare cookie tramite Git o archivi sorgenti. Per installazione locale
alternativa copia l'intera cartella `alexa_name_sync` in `/addons/alexa_name_sync`,
ricarica lo Store e installa dalle app locali. `tools/package.py` genera il pacchetto
sorgenti consentiti; verifica commit e SHA-256. Nessun riavvio Core o bridge richiesto.

### Accesso

1. Inserisci email e marketplace. Apri il link corrente in una nuova scheda.
2. Password e MFA si inseriscono solo nella scheda di accesso sotto il tuo URL
   Ingress HA. Non inserirli in chat, opzioni, issue o documenti. Le pagine Amazon
   eseguono codice Amazon nel proxy locale: usa solo utenti HA fidati.
3. Il passaggio `/ap/cvf/verify` non prova il successo. Attendi la conferma di
   account verificato; poi premi **Torna ad Alexa Names**. Il pulsante di chiusura
   ha un ritorno al pannello se il browser impedisce di chiudere la finestra.
4. Il tentativo scade dopo 10 minuti. Vecchie schede tornano al pannello; il link
   cambia per ogni tentativo per evitare vecchie risposte in cache. Nessun nonce
   CSRF è inserito nell'URL. I moduli usano un nonce di sessione rimosso prima
   dell'inoltro; Origin/Referer sono controlli aggiuntivi quando presenti.
5. Un accesso già verificato non va ricominciato. Operazioni sulle luci bloccate
   durante un tentativo aperto; annulla o completa l'accesso per continuare.

### Filtro, alias e associazione

Scegli l'etichetta applicata alle **entità luci** nel Matter Hub e premi **Salva
filtro**. Le etichette vengono lette da HA, senza un nome personale preimpostato.
Il salvataggio mette l'automatico in pausa. Le associazioni fuori filtro restano
visibili ma bloccate; la rimozione dell'etichetta è controllata anche prima della
scrittura. **Tutte le luci** toglie il filtro senza cancellare dati. Il filtro non
modifica il Matter Hub e non garantisce che Alexa abbia già scoperto ogni luce.

Il **primo elemento** della lista Alias determina il nome. Se prima è abilitato
“nome predefinito”, un alias aggiunto dopo non viene usato. Apri l'entità HA →
Impostazioni → Assistenti vocali → Alias: **disattiva il nome predefinito e porta
l'alias desiderato al primo posto**. Il nome tecnico e l'entity_id HA restano uguali.
Gli altri alias restano utilizzabili da Assist. Nessun prefisso o suffisso richiesto.

Aggiorna l'anteprima e associa esplicitamente una luce HA al suo dispositivo Alexa.
Verifica che siano la stessa entità esposta: nessun abbinamento automatico per nome. Il lato
Alexa mostra le luci non ancora associate, poiché non conosce l'etichetta HA.
Solo `light.*` e endpoint Alexa `LIGHT` sono supportati; non i nomi degli Echo.

### Applica, errori e ripristino

**Applica questa anteprima** apre una conferma **dentro il pannello**, con l'elenco
delle rinomine. Solo **Conferma** invia la richiesta; **Annulla** ed Esc non scrivono.
Non dipende dalle finestre `confirm()` del browser. Al termine viene mostrato il
numero di rinomine verificate. Senza modifiche Apply è disabilitato.

L'anteprima deve essere ancora valida. Il nome principale Alexa è riletto sullo stesso endpoint e
applianceId; identità, collisioni e gruppi sono controllati prima e dopo. Un esito
non verificato mette auto in pausa e blocca ulteriori scritture. Non ripetere Apply
alla cieca: controlla lo storico e usa **Verifica e chiudi il recupero**. Il recupero
verifica identità, nome e gruppi; se non coincidono resta bloccato. Può attestare
“modifica non applicata” oppure “verificato dopo controllo”; non rinomina dispositivi.
I codici di errore sono limitati a un elenco fisso, senza messaggi privati Amazon.

**Ripristina** riporta il nome precedente se identità, nome corrente e gruppi lo
consentono e mette in pausa l'associazione. “Accetta nome attuale” aggiorna il
riferimento dopo una tua modifica esterna; “Rimuovi associazione” non elimina il
dispositivo. Rimuovere un alias non ripristina automaticamente il vecchio nome.

Attiva auto solo dopo il collaudo: eventi registro e controllo ogni cinque minuti;
almeno 15 secondi fra scritture. Modifiche contemporanee possono ancora verificarsi,
poiché Amazon non offre compare-and-swap. Controlla comandi vocali, gruppi, routine
e persistenza dopo un aggiornamento del bridge: sono prove reali separate.

### Backup e sicurezza

Sessione, associazioni e storico restano privati in `/data` (directory 0700, file
0600). I backup HA dell'add-on contengono credenziali: proteggili. Password/OTP non
sono salvati; form in memoria cancellati a ogni richiesta, proxy distrutto su
annullamento/scadenza. Non è una garanzia di azzeramento forense della RAM Python.
Il processo perde privilegi root prima di avviarsi. Niente porte pubblicate,
host network, Docker socket o mount di `/config`. Nessun log grezzo di terze parti.

Per tornare a una versione precedente usa un backup protetto del solo add-on,
verificato prima dell'aggiornamento. Non avviare insieme la copia ripristinata e
un'altra copia con sincronizzazione attiva. Lo storico ha un limite di 1000 voci:
quando pieno, esporta e verifica prima di continuare; non viene cancellato da solo.

Quando disponibili, i nomi principali dell’endpoint Alexa prevalgono sui nomi
legacy di compatibilità, che possono essere obsoleti. La fonte viene registrata.

## English

### Installation and updates

Add `https://github.com/ansha-2/ha-alexa-name-sync` to the Home Assistant Store
repositories and install **Alexa Name Sync**. Updates appear in the Store; images
build locally from source and pinned dependencies. No GitHub credentials, CI or
public image registry is required. Experimental Linux amd64 release; unofficial
Amazon APIs. Choose **Italiano / English** in the panel. The preference is local to
the browser and does not change your Amazon marketplace or account.

Open as a trusted HA administrator; use HTTPS remotely. Do not expose the internal
port or disable Ingress/CSRF checks. Never store passwords in add-on options.
An older local install is a separate app with separate private data. Stop it before
using the repository app; never run two automatic writers. Do not move cookies
through Git or source archives. For local installation, copy the full
`alexa_name_sync` folder to `/addons/alexa_name_sync`, reload the Store and install
from local apps. `tools/package.py` creates an allowlisted source bundle; verify
commit and SHA-256. No Core or bridge restart is required.

### Sign-in

1. Enter email and marketplace; open the current link in a new tab.
2. Enter password/MFA only in the authentication tab under your own HA Ingress URL,
   never in chat, options, issues or documents. Amazon pages run Amazon content
   through the local proxy: only trusted HA users should access it.
3. `/ap/cvf/verify` alone is not success. Wait for verified account status, then
   **Return to Alexa Names**. Close-tab has a same-tab fallback if closing is blocked.
4. Attempts expire after ten minutes. Old tabs return to the panel. Each attempt
   has a different public cache key; no CSRF nonce is placed in the URL. Native
   forms use a session nonce stripped before forwarding; Origin/Referer remain
   additional checks when present.
5. Do not restart an already verified sign-in. Light operations remain blocked
   while authentication is open; complete or cancel it first.

### Filter, aliases and binding

Select the label applied to **HA entities** by Matter Hub and **Save filter**.
Labels come from HA; no personal label is hardcoded. Saving pauses automatic mode.
Existing out-of-filter bindings remain visible but blocked; label removal is
rechecked immediately before writing. **All lights** removes the filter without
deleting state. This does not change Matter Hub or prove Alexa discovered a light.

The **first item** in the HA Aliases list determines the name. If the enabled
default name is first, a later alias is not selected. Open the HA entity → Settings
→ Voice assistants → Aliases: **turn off the default name and move the intended
alias first**. Technical HA names and entity IDs stay unchanged. Other aliases
remain available to Assist. No machine prefix/suffix is needed.

Refresh preview and explicitly bind the supported HA entity to its Alexa device after checking
they are the same physical light. Never matched automatically by name. The Alexa
selector contains unbound lights because Amazon does not know HA labels. Only
`light.*` and Alexa `LIGHT` endpoints are supported, not Echo speaker names.

### Apply, errors and recovery

**Apply this preview** opens an **in-panel confirmation** listing the renames.
Only **Confirm** sends the request; **Cancel** and Escape cause no writes. Browser
`confirm()` dialogs are not used. Success reports the count of verified renames;
Apply is disabled when there are no changes.

The primary Alexa endpoint name is used when supported; its legacy compatibility
name is retained for comparison. Preview revision must still match. Identity, name collisions and groups are checked
before and after; read-back uses the same endpoint and applianceId. Unverified
outcomes pause auto and block further writes. Do not blindly retry: review history
and use **Verify and close recovery**. Recovery verifies identity, name and groups;
unresolved differences keep it blocked. It may record “change not applied” or
“verified after review”; recovery itself does not rename devices. Only fixed error
codes are exposed, never private Amazon exception messages.

**Roll back** restores the previous name if identity, current name and groups allow
it, then pauses the binding. “Accept current name” updates its baseline after an
external edit; “Remove binding” does not delete the device. Removing an alias does
not automatically restore a previous name.

Enable auto only after acceptance: registry events plus a five-minute check, at
least 15 seconds between writes. Amazon has no compare-and-swap operation, so a
concurrent external edit remains possible. Voice control, groups, routines and
persistence after a bridge update require separate real-world acceptance.

### Backups and security

Private `/data` holds sessions, bindings and history (0700 directories, 0600 files).
App backups contain credentials: protect them. Passwords/OTP are not stored;
submitted form memory is cleared after requests and proxy closed on cancel/expiry.
This does not claim forensic Python RAM zeroization. Runtime drops root privileges.
No published host ports, host network, Docker socket or `/config` mount; no raw
third-party logs. For rollback use a protected, previously verified app-only backup.
Do not run the restored app and another automatic writer together. History is
limited to 1000 records: export and review when full; it is never silently deleted.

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
