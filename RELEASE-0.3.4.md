# Habix Home Suite 0.3.4

- Corretto "Unknown error" aprendo la configurazione Reminder Hub: gli handler websocket registrati con `async_response` sono callback sincroni che schedulano un task; Habix ora attende la risposta reale invece di attendere il valore restituito (`None`).
