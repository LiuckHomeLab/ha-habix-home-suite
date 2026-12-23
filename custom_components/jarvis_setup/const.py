"""Costanti Habix Home Suite.

Il dominio resta ``jarvis_setup`` per compatibilità con l'installazione
esistente: config entry, Store e comandi websocket non cambiano.
"""

DOMAIN = "jarvis_setup"
VERSION = "0.5.4"
FRONTEND_VERSION = VERSION
FRONTEND_URL = "/jarvis_setup"
PANEL_URL = "/jarvis_setup/jarvis-setup-panel.js"  # nome file legacy: evita file orfani in aggiornamento
PANEL_ELEMENT = f"habix-home-suite-panel-{VERSION.replace('.', '-')}"  # tag versionato: bypassa la classe vecchia già registrata nella sessione frontend
PANEL_TITLE = "Habix Home Suite"
PANEL_ICON = "mdi:home-heart"
PANEL_URL_PATH = "habix-home-suite"
LEGACY_PANEL_URL_PATH = "jarvis-setup"
STORE_KEY = "jarvis_setup.state"
STORE_VERSION = 1
EXPORT_SCHEMA = "habix-home-suite/1"
LEGACY_EXPORT_SCHEMA = "jarvis-setup/1"

# Setup guidato nascosto al momento su richiesta di Luca (23/12/2026):
# codice e dati restano, basta rimettere True per riattivarlo in UI.
GUIDED_SETUP_VISIBLE = False
