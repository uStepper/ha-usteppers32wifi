"""Config and re-auth flow for the uStepper S32 WiFi integration."""

from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import (
    ShieldAuthError,
    ShieldApiError,
    ShieldClient,
    ShieldConnectionError,
    ShieldSetupRequired,
    normalize_host,
)
from .const import CONF_HOST, CONF_MAC, CONF_PASSWORD, DOMAIN, NAME

_LOGGER = logging.getLogger(__name__)

STEP_USER_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_HOST): str,
        vol.Required(CONF_PASSWORD): str,
    }
)


def _normalize_mac(mac: str) -> str:
    return mac.replace(":", "").replace("-", "").upper().strip()


class UStepperConfigFlow(ConfigFlow, domain=DOMAIN):
    """Configure one uStepper S32 WiFi Shield."""

    VERSION = 1

    async def _async_validate(
        self,
        host: str,
        password: str,
    ) -> tuple[dict[str, Any], dict[str, Any]]:
        client = ShieldClient(
            async_get_clientsession(self.hass),
            normalize_host(host),
            password,
        )
        return await client.async_probe()

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            host = normalize_host(user_input[CONF_HOST])
            password = user_input[CONF_PASSWORD]
            try:
                info, status = await self._async_validate(host, password)
            except ShieldAuthError:
                errors["base"] = "invalid_auth"
            except ShieldSetupRequired:
                errors["base"] = "needs_setup"
            except (ShieldConnectionError, ShieldApiError):
                errors["base"] = "cannot_connect"
            except Exception:  # noqa: BLE001
                _LOGGER.exception("Unexpected error talking to shield at %s", host)
                errors["base"] = "unknown"
            else:
                product = str(info.get("product", ""))
                if "ustepper" not in product.lower():
                    errors["base"] = "invalid_device"
                else:
                    mac = _normalize_mac(
                        str(
                            (status.get("network") or {}).get("mac")
                            or info.get("mac")
                            or host
                        )
                    )
                    await self.async_set_unique_id(mac)
                    self._abort_if_unique_id_configured(
                        updates={
                            CONF_HOST: host,
                            CONF_PASSWORD: password,
                            CONF_MAC: mac,
                        }
                    )
                    title = str(info.get("name") or host)
                    return self.async_create_entry(
                        title=title,
                        data={
                            CONF_HOST: host,
                            CONF_PASSWORD: password,
                            CONF_MAC: mac,
                        },
                    )

        return self.async_show_form(
            step_id="user",
            data_schema=STEP_USER_SCHEMA,
            errors=errors,
            description_placeholders={"name": NAME},
        )

    async def async_step_reauth(self, entry_data: dict[str, Any]) -> FlowResult:
        """Start re-authentication when the stored password is rejected."""
        self._reauth_entry = self.hass.config_entries.async_get_entry(
            self.context["entry_id"]
        )
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        errors: dict[str, str] = {}
        entry = getattr(self, "_reauth_entry", None)
        if entry is None:
            return self.async_abort(reason="reauth_failed")

        if user_input is not None:
            password = user_input[CONF_PASSWORD]
            try:
                await self._async_validate(entry.data[CONF_HOST], password)
            except ShieldAuthError:
                errors["base"] = "invalid_auth"
            except (ShieldConnectionError, ShieldApiError):
                errors["base"] = "cannot_connect"
            except Exception:  # noqa: BLE001
                _LOGGER.exception("Unexpected error during re-auth")
                errors["base"] = "unknown"
            else:
                self.hass.config_entries.async_update_entry(
                    entry,
                    data={**entry.data, CONF_PASSWORD: password},
                )
                await self.hass.config_entries.async_reload(entry.entry_id)
                return self.async_abort(reason="reauth_successful")

        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=vol.Schema({vol.Required(CONF_PASSWORD): str}),
            errors=errors,
            description_placeholders={"host": entry.data.get(CONF_HOST, "")},
        )
