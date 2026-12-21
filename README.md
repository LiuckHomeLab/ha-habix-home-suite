<p align="center">
  <img src="custom_components/jarvis_setup/brand/logo.png" alt="Habix Home Suite" width="520">
</p>

# Habix Home Suite

Meno cose a cui pensare: la configurazione delle integrazioni Habix in
un'unica pagina, raggruppata per categoria.

![Habix Home Suite](docs/habix-home-suite.png)

## Come funziona

Aggiungi l'integrazione **Habix Home Suite**, poi apri il pannello
**Habix Home Suite** nella barra laterale (solo amministratori).

La pagina rileva le integrazioni Habix installate e le mostra raggruppate:

- **Casa quotidiana** — Smart Basket, Reminder Hub, Waste Collection Calendar
- **Sicurezza** — Fracarro Defender
- **Energia e clima** — Caleffi CODE, Indici Energia, Appliance Monitor
- **Acqua e giardino** — Water & Garden Control
- **Sistema** — Home Doctor, Habix Cards

Ogni scheda mostra versione e stato scritto per esteso
(**✓ Configurata**, **⚠ Da configurare**, **Installata**) e un pulsante:

- **Apri** — pagina di configurazione Habix: ogni integrazione ha la sua
  (Smart Basket, Reminder Hub, Raccolta rifiuti, Fracarro Defender,
  Caleffi CODE, Indici Energia, Appliance Monitor, Water & Garden Control,
  Home Doctor; Habix Cards è informativa, senza opzioni generali),
  con salvataggio reale nelle opzioni dell'integrazione.
- **Configura** — pagina dell'integrazione in Impostazioni, quando è
  installata ma non ancora configurata o non attiva.

Ricerca, filtri (Tutte / Da configurare / A posto / Aggiornamenti) e
categorie laterali su desktop; su telefono le da-configurare sono in testa
e le categorie in basso. Le integrazioni non installate sono elencate in
fondo: quando ne installi una nuova, compare da sola.

## Setup guidato

Dal pulsante **Setup guidato** resta il percorso per una casa nuova:
rilevamento, moduli, persone/notifiche, piano esplicito, applicazione solo
dopo conferma, verifica finale. Il setup **non crea plance**: non può
sapere quante stanze ha una casa. Su una casa già configurata
l'applicazione è bloccata lato server (forzatura solo esplicita), per non
duplicare automazioni o riscrivere i destinatari notifiche.

## Principi

- **Nessun default personale, nessuna credenziale**: codici allarme,
  account e password si inseriscono solo nelle singole integrazioni.
- **Piano prima, applicazione dopo conferma**, con snapshot di rollback.
- **Export/import** JSON (`habix-home-suite/1`, accettato anche il vecchio
  `jarvis-setup/1`), con rimozione automatica di chiavi sensibili.
- Ciò che l'API non può fare viene dichiarato come passo manuale, mai
  presentato come riuscito.

## Migrazione da Jarvis Setup

Habix Home Suite è l'evoluzione di Jarvis Setup. Per compatibilità
restano invariati dominio (`jarvis_setup`), config entry, dati salvati e
comandi websocket: aggiornando non si perde nulla e la entry esistente
viene rinominata automaticamente. Il pannello si apre da
`/habix-home-suite`; il vecchio percorso `/jarvis-setup` continua a
funzionare (nascosto dalla barra laterale). Il repository è stato
rinominato in `ha-habix-home-suite`: stesso repository, aggiornamenti
Marketplace e cronologia preservati.


## Raccolta rifiuti

La pagina Rifiuti configura anche pannolini ed ecocentro: orari
automatici dal PDF Waste Collection Calendar oppure manuali, sezione
collassabile nella modale raccolte, centro principale e avviso se gli
orari cambiano.
