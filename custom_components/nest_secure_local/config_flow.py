"""Setup dialog: server address and access token."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import voluptuous as vol
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_TOKEN, CONF_URL
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import TextSelector, TextSelectorConfig, TextSelectorType

from .api import ApiError, AuthError, NestSecureClient
from .const import DOMAIN

TOKEN = TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD))


class NestSecureConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def _check(self, url: str, token: str) -> tuple[dict, str | None]:
        client = NestSecureClient(async_get_clientsession(self.hass), url, token)
        try:
            return await client.status(), None
        except AuthError:
            return {}, "invalid_auth"
        except ApiError:
            return {}, "cannot_connect"

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors = {}
        if user_input is not None:
            url = user_input[CONF_URL].strip().rstrip("/")
            token = user_input[CONF_TOKEN].strip()
            status, error = await self._check(url, token)
            if error:
                errors["base"] = error
            else:
                node_id = (status.get("device") or {}).get("node_id")
                await self.async_set_unique_id(str(node_id or url))
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title="Nest Secure", data={CONF_URL: url, CONF_TOKEN: token}
                )
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_URL, default="http://192.168.1.50:8420"): str,
                    vol.Required(CONF_TOKEN): TOKEN,
                }
            ),
            errors=errors,
        )

    async def async_step_reauth(self, entry_data: Mapping[str, Any]) -> ConfigFlowResult:
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors = {}
        entry = self._get_reauth_entry()
        if user_input is not None:
            token = user_input[CONF_TOKEN].strip()
            _, error = await self._check(entry.data[CONF_URL], token)
            if not error:
                return self.async_update_reload_and_abort(entry, data_updates={CONF_TOKEN: token})
            errors["base"] = error
        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=vol.Schema({vol.Required(CONF_TOKEN): TOKEN}),
            errors=errors,
        )
