"""Diagnostica Habix Home Suite: nessun dato personale o credenziale."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store

from .const import STORE_KEY, STORE_VERSION, VERSION
from .logic import MODULES, sanitize


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: ConfigEntry
) -> dict:
    state = await Store(hass, STORE_VERSION, STORE_KEY).async_load() or {}
    return {
        "version": VERSION,
        "modules_available": sorted(MODULES),
        "modules_selected": state.get("modules") or [],
        "answers": sanitize(state.get("answers") or {}),
        "has_snapshot": bool(state.get("snapshot")),
    }
