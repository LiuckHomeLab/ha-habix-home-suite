"""Jarvis Setup: wizard guidato per l'ecosistema Jarvis."""

from __future__ import annotations

import logging
import os

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv

from .const import (
    DOMAIN,
    FRONTEND_URL,
    FRONTEND_VERSION,
    PANEL_ELEMENT,
    PANEL_ICON,
    PANEL_TITLE,
    PANEL_URL,
    PANEL_URL_PATH,
)
from .websocket import async_register_websocket

_LOGGER = logging.getLogger(__name__)
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def _async_register_frontend(hass: HomeAssistant) -> None:
    if "frontend" not in hass.config.components or "http" not in hass.config.components:
        return
    try:
        from homeassistant.components.frontend import async_register_built_in_panel
        from homeassistant.components.http import StaticPathConfig

        frontend_dir = os.path.join(os.path.dirname(__file__), "frontend")
        await hass.http.async_register_static_paths(
            [StaticPathConfig(FRONTEND_URL, frontend_dir, False)]
        )
        try:
            async_register_built_in_panel(
                hass,
                component_name="custom",
                sidebar_title=PANEL_TITLE,
                sidebar_icon=PANEL_ICON,
                frontend_url_path=PANEL_URL_PATH,
                config={"_panel_custom": {
                    "name": PANEL_ELEMENT,
                    "module_url": f"{PANEL_URL}?v={FRONTEND_VERSION}",
                    "embed_iframe": False,
                    "trust_external": False,
                }},
                require_admin=True,
            )
        except ValueError:
            _LOGGER.debug("Pannello Jarvis Setup già registrato")
    except Exception:  # noqa: BLE001
        _LOGGER.exception("Registrazione pannello Jarvis Setup fallita")


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    async_register_websocket(hass)
    await _async_register_frontend(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = True
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    hass.data.get(DOMAIN, {}).pop(entry.entry_id, None)
    return True
