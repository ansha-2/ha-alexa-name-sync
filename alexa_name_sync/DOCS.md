# Alexa Name Sync 0.1.18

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

Scegli l'etichetta applicata alle **entità supportate** nel Matter Hub e premi **Salva
filtro**. Le etichette vengono lette da HA, senza un nome personale preimpostato.
Il salvataggio mette l'automatico in pausa. Le associazioni fuori filtro restano
visibili ma bloccate; la rimozione dell'etichetta è controllata anche prima della
scrittura. **Tutte le entità supportate** toglie il filtro senza cancellare dati. Il filtro non
modifica il Matter Hub e non garantisce che Alexa abbia già scoperto ogni luce.

Il **primo elemento** della lista Alias determina il nome. Se prima è abilitato
“nome predefinito”, un alias aggiunto dopo non viene usato. Apri l'entità HA →
Impostazioni → Assistenti vocali → Alias: **disattiva il nome predefinito e porta
l'alias desiderato al primo posto**. Il nome tecnico e l'entity_id HA restano uguali.
Gli altri alias restano utilizzabili da Assist. Nessun prefisso o suffisso richiesto.

**Modalità completa:** nella sezione sempre visibile **Sincronizzazione e recupero**,
premi **Attiva associazione e sincronizzazione automatica**, leggi e conferma.
Serve un filtro etichetta non vuoto. Il nome dell'entità HA (friendly_name, non il
nome del dispositivo contenitore) viene confrontato con tutti i nomi Alexa attuali
e legacy di tipo compatibile. Solo una corrispondenza univoca può creare il binding;
il primo alias valido determina il nuovo nome. Si ricontrollano dati e collisioni.
L'alias non serve a identificare automaticamente l'endpoint. Le corrispondenze
ambigue restano manuali; i suggerimenti non salvano nulla da soli.

Le associazioni già salvate conservano gli identificativi stabili. Modificare
l'alias avvia il successivo aggiornamento senza una nuova ricerca per nome.
Rimuovere un'associazione impedisce di ricrearla automaticamente; una successiva
conferma manuale rimuove l'esclusione. Sono supportati light, switch, automation,
cover e sensori con classe temperatura, umidità, contatto/apertura o movimento.
Tipi sconosciuti sono bloccati; i nomi Echo non sono gestiti.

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

L’attivazione richiede conferma: eventi registro e controllo ogni cinque minuti;
almeno 15 secondi fra scritture. L’ultimo ciclo riuscito è visibile; non è una
scadenza garantita. Aggiornamenti e installazione non abilitano da soli le nuove
associazioni. Modifiche contemporanee possono ancora verificarsi,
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

### Installation and authentication

Add the public repository to the HA Store and install **Alexa Name Sync**. Updates
build locally from pinned source/dependencies. Experimental Linux amd64; unofficial
Amazon APIs. Use the administrator-only Ingress panel over HTTPS. Password and MFA
belong only in the dedicated sign-in tab, never in options, chat or Git. The attempt
expires after ten minutes. Wait for verified account identity, then return to the
panel. Completed/expired tabs provide a return path. Do not run two automatic writers.
An older local installation has separate private state; do not transfer cookies via Git.

### Scope, aliases and automatic mode

Select/save the label applied to supported HA entities exposed by your bridge.
Saving pauses automatic mode. A non-empty label is required for automatic enrollment.
HA entity → Voice assistants → Aliases: disable the computed default name and move
the desired alias first. Secondary aliases remain available to Assist. HA names
and IDs remain unchanged. The first ordered alias alone determines the destination.

In the visible **Synchronization and recovery** section, click **Enable automatic
binding and synchronization** and confirm. Match the full entity friendly_name
against the union of current/legacy Alexa names with compatible types. A unique
match, valid first alias, enabled scoped entity, stable identities, no collision
and a fresh confirming snapshot are required. Bound endpoints remain in ambiguity
checks. Aliases do not establish automatic identity. Ambiguous cases remain manual.
Manual suggestions can also consider aliases, but never save on their own.

Existing bindings use stable registry/endpoint/appliance IDs for future alias edits.
An external Alexa rename blocks that binding. Removing a binding suppresses automatic
re-enrollment until explicit manual enrollment. No Alexa device is deleted.
Supported domains: light, switch, automation, cover, sensor and binary_sensor; sensor
classes include temperature, humidity, contact/opening and motion. Unknown classes
and Echo names are unsupported. Scope is not proof of bridge exposure/connectivity.

### Timing, verification and recovery

Registry events are debounced about three seconds; a periodic cycle runs every
five minutes. At least 15 seconds separate writes. These are scheduling intervals,
not delivery guarantees: network failures and queues can delay results. The panel
shows the last successful cycle. Install/upgrade never enables enrollment silently.
Pause stops new automatic writes; a mutation already sent must finish verification.

Manual Apply lists all proposed renames, including other visual pages, in an in-page
confirmation. Cancel/Esc sends no write. Verified counts and private history distinguish
actual writes from already-aligned names. Writes verify canonical endpoint names and
groups, retaining legacy names for compatibility only. Unverified writes stop auto
and require recovery review; never repeatedly Apply blindly. Recovery verifies
identity/name/groups and does not itself rename. Conditional rollback restores the
previous name and pauses the binding. Deleting an alias leaves the current Alexa name.

### Backup and security

Private `/data` and app-only backups contain credentials, session, bindings and
history. Protect them. Restoring the app state does not reverse names already changed
on Amazon. No public ports, host networking, Docker socket or HA configuration mount.
Ingress admin, trusted-peer and CSRF checks remain mandatory. Password/OTP forms are
not persisted; third-party logs are disabled. This is not a forensic RAM-erasure claim.
History is capped at 1000 records and blocks further writes when full; it is not
silently discarded. Export/review privately before continuing. Amazon has no atomic
compare-and-swap: concurrent external changes remain possible. Voice/routine behavior
and bridge persistence need separate real acceptance tests. Updates need no HA Core
or bridge restart; protect a verified app-only backup before upgrading.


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


## 0.1.16 · Manual mapping for exceptions / Associazione delle eccezioni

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
