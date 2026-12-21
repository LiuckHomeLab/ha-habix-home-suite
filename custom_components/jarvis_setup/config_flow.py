"""Config flow Habix Home Suite: singola istanza, nessuna credenziale."""

from __future__ import annotations

from homeassistant import config_entries

from .const import DOMAIN


class JarvisSetupConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Apre la configurazione raggruppata dal pannello in barra laterale."""

    VERSION = 1

    async def async_step_user(self, user_input=None):
        await self.async_set_unique_id(DOMAIN)
        self._abort_if_unique_id_configured()
        if user_input is not None:
            return self.async_create_entry(title="Habix Home Suite", data={})
        return self.async_show_form(step_id="user")
