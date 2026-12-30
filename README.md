<p align="center">
  <img src="custom_components/jarvis_setup/brand/logo.png" alt="Habix Home Suite" width="520">
</p>

# Habix Home Suite

Meno cose a cui pensare: la configurazione delle integrazioni Habix in
un'unica pagina, raggruppata per categoria. Rileva quelle installate,
dice in chiaro quali sono a posto e quali vanno configurate, e apre la
pagina di configurazione di ciascuna.

<p align="center">
  <img src="docs/pannello-habix.png" alt="Pannello Habix Home Suite con le integrazioni raggruppate per categoria" width="900">
</p>

> Screenshot del pannello reale con dati di esempio.

## Funzioni

- **Rilevamento automatico** delle integrazioni Habix installate, con
  versione e stato per esteso: **✓ Configurata**, **⚠ Da configurare**
  oppure **Installata**. Quelle non installate sono elencate in fondo e
  compaiono da sole quando le installi.
- **Categorie**: Casa quotidiana (Smart Basket, Reminder Hub, Habix
  Shortcuts, Waste Collection Calendar), Sicurezza (Fracarro Defender,
  Key Vault, Habix Confirm), Energia e clima
  (Caleffi CODE, Indici Energia, Habix Insights, Appliance Monitor),
  Acqua e giardino
  (Water & Garden Control), Sistema (Home Doctor, Habix Cards).
- **Una pagina di configurazione per integrazione**, con salvataggio
  reale nelle opzioni dell'integrazione: spesa, promemoria, rifiuti
  (pannolini ed ecocentro inclusi), allarme, riscaldamento, tariffe,
  elettrodomestici, irrigazione, salute del sistema e analisi clima
  e prezzi (Habix Insights: sorgenti Clima ed Energia/Prezzi, con
  selettori entità cercabili). Se un'integrazione non è installata o
  non è ancora configurata, la sua pagina lo dichiara e propone
  installazione dal Centro aggiornamenti o configurazione in Home
  Assistant. Habix Cards è informativa, senza opzioni generali. Se un'integrazione è installata
  ma non attiva, il pulsante porta alla sua pagina in Impostazioni.
- **Ricerca e filtri** (Tutte / Da configurare / A posto /
  Aggiornamenti); su telefono le da-configurare sono in testa.
- **Export/import** JSON (`habix-home-suite/1`, accettato anche il
  vecchio `jarvis-setup/1`) con rimozione automatica delle chiavi
  sensibili e snapshot di rollback.
- **Backup configurazioni** (`habix-backup/1`): file versionato per
  sezioni (Suite, opzioni integrazioni Habix, Shortcut, Reminder Hub,
  Waste, Smart Basket), cifratura facoltativa con password nel browser
  (AES-GCM/PBKDF2, la password non arriva a Home Assistant), import con
  anteprima, conflitti dichiarati e ripristino selettivo. Key Vault,
  credenziali, codici e carte fedeltà non sono mai nel file.
- **Centro aggiornamenti**: solo integrazioni della suite Habix
  (incluse Suite, Confirm e Shortcuts) e app Habix Home. Se è tutto
  aggiornato ogni voce mostra solo nome e versione installata;
  compatibilità e novità compaiono solo per un aggiornamento reale.
  Installazione in blocco solo su conferma esplicita
  dell'amministratore, mai automatica; riavvio solo col pulsante
  separato. Un'app della suite non installata mostra **Non installata**
  e pulsante **Installa**: dopo conferma esplicita viene installata dal
  Marketplace, sempre con riavvio separato.

## Installazione

### Marketplace / HACS

Aggiungi questo repository come repository personalizzato
(`https://github.com/LiuckHomeLab/ha-habix-home-suite`, categoria
Integrazione), scarica **Habix Home Suite** e riavvia Home Assistant.

### Manuale

Copia `custom_components/jarvis_setup/` nella cartella
`custom_components/` della tua configurazione e riavvia.

> Scaricare l'integrazione non la installa: va poi aggiunta da
> **Impostazioni → Dispositivi e servizi → Aggiungi integrazione →
> Habix Home Suite**. Il pannello compare nella barra laterale, solo
> per gli amministratori.

## Configurazione

Nessuna credenziale e nessun default personale: codici allarme, account
e password si inseriscono solo nelle singole integrazioni, mai da qui.
Dal pannello configuri le opzioni; ciò che l'API non può fare viene
dichiarato come passo manuale, mai presentato come riuscito.

## Limiti noti

- Il pannello è **solo per amministratori**.
- Dal Centro aggiornamenti può installare un'app della suite mancante
  dal Marketplace, ma non sostituisce la sua configurazione iniziale
  (account, codici, dispositivi).

## Compatibilità

Habix Home Suite è l'evoluzione di Jarvis Setup: dominio
(`jarvis_setup`), config entry, dati salvati e comandi websocket restano
invariati, quindi aggiornando non si perde nulla. Il pannello si apre da
`/habix-home-suite`; il vecchio percorso `/jarvis-setup` continua a
funzionare.

## Licenza

MIT — vedi [LICENSE](LICENSE).
