# Jarvis Setup

Wizard guidato per installare e configurare l'ecosistema Jarvis su una casa
Home Assistant nuova, senza rifare a mano repository, dashboard e automazioni.

## Come funziona

Aggiungi l'integrazione **Jarvis Setup**, poi apri il pannello **Jarvis Setup**
nella barra laterale (solo amministratori). Sei passi:

1. **Rilevamento** — versione Home Assistant, utenti, persone, telefoni per le
   notifiche, backup, integrazioni e plance già presenti.
2. **Moduli** — Base, Sicurezza, Riscaldamento, Energia, Rifiuti,
   Elettrodomestici, Spesa, Giardino, Acqua.
3. **Casa e persone** — destinatari del gruppo notifiche famiglia, lista spesa.
4. **Piano** — elenco esplicito: cosa installa, cosa configura, cosa resta
   manuale. Niente viene applicato senza conferma.
5. **Applica** — snapshot di rollback prima di modificare; le plance esistenti
   non vengono mai sovrascritte.
6. **Verifica** — health check finale con punteggio e voci da completare.

## Moduli e integrazioni

| Modulo | Integrazioni | Plance |
|---|---|---|
| Base | Jarvis Cards, Jarvis API, Home Doctor | Home |
| Sicurezza | Fracarro Defender | Sicurezza |
| Riscaldamento | Caleffi CODE | Riscaldamento |
| Energia | Indici Energia | Consumi |
| Rifiuti | Serit Rifiuti | — |
| Elettrodomestici | Appliance Monitor | Elettrodomestici |
| Spesa | Jarvis Cards (lista `todo`) | Spesa (nascosta, da pulsante) |
| Giardino | Giardino | Giardino |
| Acqua | Water Monitor *(non ancora pubblicato: segnalato, non installato)* | — |

Le integrazioni vengono aggiunte dal Marketplace (ponte Jarvis API dove
disponibile); installazione e riavvio restano da confermare dall'utente.
Le automazioni standard nascono con categoria ed etichetta dello stesso nome.

## Principi

- **Nessun default personale, nessuna credenziale nel wizard**: codici
  allarme, account e password si inseriscono solo nelle singole integrazioni.
- **Piano prima, applicazione dopo conferma**, con snapshot di rollback.
- **Export/import** della configurazione in JSON (`jarvis-setup/1`), con
  rimozione automatica di chiavi sensibili.
- Ciò che l'API non può fare viene dichiarato come passo manuale, mai
  presentato come riuscito.

## Limiti noti (v0.1.0)

- Pairing hardware, lavori elettrici e scelte personali restano fuori.
- Alcune creazioni (plance/automazioni) dipendono dagli handler websocket
  disponibili nella versione di Home Assistant: in assenza, il wizard genera
  il contenuto e lo segnala come passo manuale.
- Water Monitor non è ancora pubblicato.
