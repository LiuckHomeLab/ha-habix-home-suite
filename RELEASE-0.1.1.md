# Jarvis Setup v0.1.1

## Protezione casa già configurata

- Se tutte le integrazioni pubblicate dei moduli scelti sono già
  configurate, l'applicazione viene bloccata: creerebbe solo plance
  parallele dai template, eventuali automazioni duplicate e
  riscriverebbe il gruppo notifiche.
- Il blocco è lato server (`jarvis_setup/apply` rifiuta senza `force`),
  non solo nel pannello: rilevamento e piano restano consultabili.
- Nel pannello, Piano e Applica mostrano i motivi del blocco; per
  forzare serve spuntare esplicitamente «Forza comunque».
- Su una casa nuova o con integrazioni mancanti il percorso è invariato.
- Pannello: solo hamburger per aprire la barra laterale Home Assistant su mobile, nessun pulsante Home separato.
- Pannello: tag versionato e registrazione protetta da `customElements.get`; CI con controllo allineamento versioni (`scripts/check_card_versions.py`).
