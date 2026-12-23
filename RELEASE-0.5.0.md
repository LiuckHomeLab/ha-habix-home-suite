# Habix Home Suite 0.5.0

- **Backup configurazioni** (nuova sezione del pannello): scarica un
  file versionato `habix-backup/1` con le sezioni scelte — Suite
  (moduli/risposte), opzioni delle integrazioni Habix, Habix Shortcuts,
  Reminder Hub, Waste Collection Calendar, Smart Basket
  (associazioni e codici a barre). Key Vault, credenziali, token,
  codici e carte fedeltà sono esclusi sempre, a ogni livello.
- **Cifratura facoltativa con password**, fatta nel browser
  (WebCrypto AES-GCM + PBKDF2-SHA256, formato
  `habix-backup-encrypted/1`): la password non arriva a Home Assistant
  e senza password il file non si apre.
- **Import con anteprima**: conflitti dichiarati sezione per sezione,
  selezione e ripristino solo amministratore con conferma esplicita.
  Il ripristino unisce e aggiorna, non elimina; chiavi nascoste e
  segreti esistenti restano intatti; le sezioni non ripristinabili
  automaticamente sono dichiarate.
- **Centro aggiornamenti** (nuova sezione): aggrega le entità update
  di Home Assistant (sistema, integrazioni, dispositivi), il catalogo
  Habix inclusi Habix Confirm e Habix Shortcuts, e l'app Habix Home
  (versione da Habix Confirm, dichiarata se non leggibile). Novità
  della release da summary/URL, compatibilità nota o ignota in chiaro.
- Installazione in blocco solo amministratore con conferma esplicita
  (`update.install`), mai automatica; riavvio solo col pulsante
  separato e sua conferma.
- Catalogo: Habix Shortcuts e Habix Confirm compaiono nelle categorie
  Casa quotidiana e Sicurezza.
