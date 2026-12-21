"""Habix Home Suite: configurazione raggruppata delle integrazioni Habix.

Dominio, config entry e Store restano quelli di Jarvis Setup
(``jarvis_setup``): l'aggiornamento migra nome e pannello senza perdere
la configurazione esistente. Il vecchio percorso ``/jarvis-setup``
continua a funzionare, nascosto dalla barra laterale.
"""

from __future__ import annotations

import inspect
import logging
import os

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv

from .const import (
    DOMAIN,
    FRONTEND_URL,
    FRONTEND_VERSION,
    LEGACY_PANEL_URL_PATH,
    PANEL_ELEMENT,
    PANEL_ICON,
    PANEL_TITLE,
    PANEL_URL,
    PANEL_URL_PATH,
)
from .websocket import async_register_websocket

_LOGGER = logging.getLogger(__name__)
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


def _register_panel(hass: HomeAssistant, url_path: str,
                    show_in_sidebar: bool) -> None:
    from homeassistant.components.frontend import (
        async_register_built_in_panel,
        async_remove_panel,
    )

    # Sostituisci sempre la registrazione: dopo un aggiornamento/reload
    # non devono restare titolo, tag o module_url della versione vecchia.
    try:
        async_remove_panel(hass, url_path)
    except (KeyError, ValueError):
        pass
    kwargs = {
        "component_name": "custom",
        "sidebar_title": PANEL_TITLE,
        "sidebar_icon": PANEL_ICON,
        "frontend_url_path": url_path,
        "config": {"_panel_custom": {
            "name": PANEL_ELEMENT,
            "module_url": f"{PANEL_URL}?v={FRONTEND_VERSION}",
            "embed_iframe": False,
            "trust_external": False,
        }},
        "require_admin": True,
    }
    params = inspect.signature(async_register_built_in_panel).parameters
    if "show_in_sidebar" in params:
        kwargs["show_in_sidebar"] = show_in_sidebar
    elif not show_in_sidebar:
        # HA senza show_in_sidebar: niente secondo pannello in sidebar.
        return
    async_register_built_in_panel(hass, **kwargs)


async def _async_register_frontend(hass: HomeAssistant) -> None:
    if "frontend" not in hass.config.components or "http" not in hass.config.components:
        return
    try:
        from homeassistant.components.http import StaticPathConfig

        frontend_dir = os.path.join(os.path.dirname(__file__), "frontend")
        await hass.http.async_register_static_paths(
            [StaticPathConfig(FRONTEND_URL, frontend_dir, False)]
        )
        _register_panel(hass, PANEL_URL_PATH, show_in_sidebar=True)
        # Compatibilità: vecchi segnalibri/link a /jarvis-setup.
        _register_panel(hass, LEGACY_PANEL_URL_PATH, show_in_sidebar=False)
    except Exception:  # noqa: BLE001
        _LOGGER.exception("Registrazione pannello Habix Home Suite fallita")


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    async_register_websocket(hass)
    await _async_register_frontend(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    # Migrazione nome: la entry esistente Jarvis Setup diventa Habix.
    if entry.title == "Jarvis Setup":
        hass.config_entries.async_update_entry(entry, title=PANEL_TITLE)
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = True
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    hass.data.get(DOMAIN, {}).pop(entry.entry_id, None)
    return True
