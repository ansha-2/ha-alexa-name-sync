# Installation and operation — 0.1.6 pilot

## Repository installation and updates

Once the repository is public and the reviewed release is on main, add
`https://github.com/ansha-2/ha-alexa-name-sync` in the HA Store repository dialog,
then install this app from that section. Source builds locally; future version
changes appear as standard HA updates. Check the version in the panel before
retrying login; the missing-Origin correction is in **0.1.6**.

If switching from the local app, stop `local_alexa_name_sync` first. Repository
apps use a different slug/data directory. Sign in again in the new app rather than
copying credentials into source files. Do not enable both writers simultaneously.
Keep the old app available for rollback until the new one has been verified.

## Local installation while repository access is private

1. Download the reviewed `feature/bootstrap` source from GitHub while signed in.
   Check the commit against the accompanying verification report. Do not use a
   URL containing a GitHub token. Extract the archive on your own computer.
2. Copy the **whole `alexa_name_sync` folder** to `/addons/alexa_name_sync` on
   Home Assistant OS, using your existing authorized file access. This is the
   local add-on directory, not `/config` and not the Zigbee2MQTT folder.
   Alternatively build `dist/alexa-name-sync-0.1.0.tar` with `tools/package.py`,
   compare its SHA-256 to the report, then extract it under `/addons`.
3. In Settings → Apps/Add-on Store, use “Check for updates” or reload the store.
   Find **Alexa Name Sync** in Local apps, open it and choose Install. The first
   build needs internet access to Docker Hub and PyPI. amd64 only in this release.
4. Start it manually. Keep “Start on boot” off until the pilot passes. Open Web UI.
   No HA Core, bridge, VM or host restart is needed.

While the repository is private, its URL alone does not grant Supervisor access.
Local copying avoids storing GitHub credentials on HA. No container image is
published; repository installs are also built locally.

## Login browser compatibility

Protected API calls carry a CSRF token and a validated `X-Browser-Origin` from the
panel. An absent/opaque native Origin does not block those calls. A conflicting
explicit Origin or cross-site Fetch Metadata is rejected. Native Amazon form POSTs
still need same-origin Origin or Referer. Do not disable these checks or add tokens
to URLs to bypass a failed login.

## Connect and enroll

- Use HTTPS for remote HA access. Access the panel as a trusted HA administrator.
- Enter the Amazon account email and marketplace in the panel. Click sign in, then
  open the displayed authentication link in a **new tab**, not an embedded frame.
- Enter password/MFA only on that local authentication page. Check the address:
  it must remain under your own HA Ingress URL. A `/ap/cvf/verify` step is not yet
  proof of success. Wait for “Accesso Amazon verificato”.
- Close the tab and click “Chiudi accesso e ricarica”. This destroys transient form
  memory and rotates the panel CSRF token. The session remains saved privately.
  Login expires after ten minutes; failed validation does not permit writes.
- Refresh preview. HA connection and ordered aliases must be available. The app
  uses the Supervisor-provided Core token; it never asks you to paste a HA token.
- Select exactly one HA entity and one Alexa light endpoint. Verify the physical
  device yourself before confirming the stable binding. Similar names are not
  evidence that they are the same device.
- HA entity → voice aliases: put the desired human name in position one; disable
  or move the default technical name if it occupies the first position. A default
  or empty first entry causes no rename, even if another alias follows it.
- Refresh and inspect the preview, then apply. Verify Alexa and voice control.
  Enable automatic synchronization only after the first device passes.

## Automatic behavior and conflicts

Only confirmed bindings participate. Registry changes are debounced by three
seconds. Reconnection triggers a full read; a read-only check runs every five
minutes. Mutations are serialized with at least 15 seconds between requests.
A burst of alias edits may require a fresh preview if a value changes during work.
There is no automatic retry of an uncertain rename.

An external Alexa rename blocks that binding. To accept the new reference, review
both identities, refresh, then use “Accetta nome attuale”. This **does not** adopt
the Alexa name as an HA alias: the next approved sync may still apply the HA alias.
“Rimuovi associazione” stops managing the binding without changing either name.
Use “Metti in pausa” to stop future automatic work, including when Amazon is offline.
A network request already in progress may finish; inspect the history afterwards.

## Recovery and backups

Every rename is journaled before the network request, including the prior name,
endpoint and appliance identity and group membership. Success needs name read-back
on that same identity and unchanged semantic groups. A timeout or restart during
a write is marked uncertain and disables automatic writes.

Review the current Alexa name, endpoint and groups against history. If desired,
use **Ripristina** on the relevant record: it only proceeds if the endpoint still
has that record's resulting name and stable binding. A conflict does not force an
old name onto a changed device. A successful rollback pauses that binding.
After resolving every uncertain record, refresh preview and acknowledge recovery;
automatic mode remains off until explicitly re-enabled. Routine behavior must be
checked independently. The app never deletes or recreates endpoints.

Include the app in HA backups. `/data` contains the SQLite state, rename history,
account email, OAuth refresh material and scoped Amazon session cookies. Backups
therefore grant account access and must be encrypted and private. Stop this app
before manually copying its data. Restoring a HA app backup restores its private
state; inspect the preview before enabling automatic work. Restoring files alone
does not undo names already changed at Amazon: use the guarded rename rollback.
History is capped at 1000 mutations; further writes stop rather than discard
rollback records. Version 0.1.0 has no history pruning or data export UI.

## Pilot checklist

1. Start, connect, preview and enroll one light; verify default alias handling.
2. Apply one synthetic/non-sensitive human alias; check current name, voice use,
   endpoint identity, groups and routines. Restore if any check fails.
3. Change its alias in HA and verify exactly one automatic update; removing the
   alias must leave the Alexa name. Re-enabling it should be idempotent.
4. Change the Alexa name manually: verify the conflict blocks further enforcement.
5. Test guarded rollback, app stop/start and app backup/restore. Confirm account
   session resumes. Do not restart HA Core just to test this app.
6. Verify persistence during ordinary operation and a separately authorized bridge
   restart. Bridge rediscovery may overwrite names; review that conflict rather
   than enabling a rename loop.
7. Record actual RAM usage under Supervisor and authentication/MFA results. The
   laboratory evidence does not attest these real-system checks.

## Troubleshooting

Open Web UI must be reached via HA Ingress. A direct TCP request is rejected.
The health endpoint only proves that the service is alive, not that HA/Amazon is
connected; inspect the panel's connection status. The app emits only generic event
codes, never raw requests or debug logs. Expired Amazon sessions need sign-in;
there is no unattended password or MFA submission.

If installation fails, save the generic build error and app version. Never share
`/data`, cookies, OAuth URLs, form content or a raw authenticated network capture.
Removing/stopping this app does not remove your HA aliases or Alexa devices.

### Accesso aperto o modulo scaduto

Durante l'accesso, completa la verifica nella scheda Amazon e poi usa
**Chiudi accesso e ricarica**. Ricaricare il pannello ripristina il link alla
scheda; le operazioni sulle luci rimangono bloccate durante l'accesso. Per
ricominciare, reinserisci l'email e conferma **Ricomincia accesso**. Dopo un
aggiornamento o una scadenza chiudi le vecchie schede Amazon e aprine una nuova
dal pannello. Password e OTP si inseriscono esclusivamente nella scheda Amazon.

### Completamento nella Companion App

Dopo la verifica usa **Torna ad Alexa Names**: il pannello si apre nella stessa
finestra senza tornare nella cronologia Amazon. In alternativa **Chiudi questa
scheda** prova a chiuderla; se il browser lo impedisce, apre il pannello.
La sessione verificata viene conservata. Non è necessario usare Indietro.

### Scheda già conclusa o scaduta

Una vecchia scheda Amazon, anche dopo riavvio dell'add-on, torna automaticamente
al pannello con redirect locale. Non vengono ripetuti moduli o password scaduti.
Il pannello aggiorna lo stato durante l'accesso e quando torna visibile.

### Errore precedente riproposto dalla nuova scheda

Il link è diverso per ogni tentativo e viene riletto dallo stato dell'add-on.
Chiudere le vecchie schede e ricaricare il pannello dopo l'aggiornamento; usare
esclusivamente il link corrente. Errori e pagine di accesso non sono memorizzabili
in cache. Il parametro pubblico del link non è una credenziale e non viene
inoltrato ad Amazon.

### Filtro per etichetta

In **Filtro e associazione**, scegli l'etichetta applicata alle entità luci nel
Matter Hub e premi **Salva filtro**. L'elenco viene letto da HA: nessun nome di
etichetta personale è preimpostato nel codice. Il filtro è persistente e il
salvataggio mette l'automatico in pausa per consentire la revisione.

Luci senza etichetta non compaiono fra le nuove associazioni. Le associazioni
esistenti che perdono l'etichetta restano visibili ma bloccate. Rimuovere il filtro
mostra tutte le luci; non cancella associazioni o storico. Il filtro non modifica
la configurazione del Matter Hub e non dimostra che Alexa abbia già scoperto ogni
luce. Sul lato Alexa si scelgono manualmente le luci non ancora associate.

**Nome predefinito al primo posto**: HA ha mantenuto il nome corrente prima degli
alias aggiunti. Disattiva il nome predefinito nella lista Alias e porta il nome
voluto al primo posto. L'add-on rispetta quest'ordine; non sceglie silenziosamente
un alias secondario e non cambia il nome tecnico in HA.
