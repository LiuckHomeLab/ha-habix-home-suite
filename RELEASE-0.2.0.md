# Habix Home Suite v0.2.0

Il plugin di setup diventa **Habix Home Suite**: meno cose a cui pensare,
configurazione delle integrazioni Habix in un'unica pagina.

## Novità

- Pannello **Habix Home Suite** (solo amministratori): rileva le
  integrazioni Habix installate e le raggruppa per categoria
  (Casa quotidiana, Sicurezza, Energia e clima, Acqua e giardino, Sistema).
- Ogni scheda mostra versione rilevata e stato scritto per esteso:
  **✓ Configurata**, **⚠ Da configurare** (installata senza configurazione
  o con configurazione non attiva), **Installata** (nessuna configurazione
  richiesta, es. Jarvis Cards). Aggiornamenti disponibili segnalati.
- Pulsante **Apri** verso la pagina propria dell'integrazione
  (Reminder Hub, Home Doctor) o la sua pagina in Impostazioni HA;
  **Configura** quando manca la configurazione.
- Ricerca, filtri Tutte/Da configurare/A posto/Aggiornamenti, categorie
  laterali su desktop e in basso su telefono; da-configurare in testa su
  telefono. Integrazioni non installate elencate in fondo.
- Setup guidato mantenuto come percorso secondario, aggiornato alle
  integrazioni attuali (Smart Basket, Reminder Hub, Waste Collection
  Calendar, Water & Garden Control) e **senza creazione di plance**.
- Protezione casa già configurata (dalla 0.1.1 non pubblicata): blocco
  lato server dell'applicazione quando creerebbe solo doppioni,
  forzatura solo esplicita; pannello con solo pulsante ☰ su mobile.

## Migrazione da Jarvis Setup

- Dominio `jarvis_setup`, config entry, dati salvati e comandi websocket
  invariati: aggiornando non si perde nulla; la entry esistente viene
  rinominata automaticamente in Habix Home Suite.
- Nuovo percorso pannello `/habix-home-suite`; il vecchio `/jarvis-setup`
  continua a funzionare, nascosto dalla barra laterale.
- Export nuovo formato `habix-home-suite/1`; import accetta anche il
  vecchio `jarvis-setup/1`.
- Repository rinominato in `ha-habix-home-suite` (stesso repository:
  aggiornamenti Marketplace e cronologia preservati).
