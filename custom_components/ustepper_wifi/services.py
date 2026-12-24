"""Services for the uStepper S32 WiFi integration."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import HomeAssistantError

from .const import (
    DOMAIN,
    SERVICE_ABORT_HOMING,
    SERVICE_CONFIGURE_INPUT,
    SERVICE_DELETE_JOB,
    SERVICE_MOVE_ABSOLUTE,
    SERVICE_MOVE_RELATIVE,
    SERVICE_PAUSE_PLAYBACK,
    SERVICE_RESUME_PLAYBACK,
    SERVICE_START_HOMING,
    SERVICE_START_PLAYBACK,
    SERVICE_START_RECORDING,
    SERVICE_STOP_RECORDING,
    SERVICE_STOP_PLAYBACK,
)
from .coordinator import UStepperCoordinator

ATTR_ENTRY_ID = "entry_id"


def _coordinator(hass: HomeAssistant, call: ServiceCall) -> UStepperCoordinator:
    entries: dict[str, UStepperCoordinator] = hass.data.get(DOMAIN, {})
    entry_id = call.data.get(ATTR_ENTRY_ID)
    if entry_id:
        coordinator = entries.get(entry_id)
        if coordinator is None:
            raise HomeAssistantError(f"Unknown uStepper entry_id: {entry_id}")
        return coordinator
    if len(entries) == 1:
        return next(iter(entries.values()))
    if not entries:
        raise HomeAssistantError("No uStepper S32 WiFi device is configured")
    raise HomeAssistantError(
        "Multiple uStepper devices are configured; include entry_id in the service call"
    )


def _entry_selector() -> dict:
    return {vol.Optional(ATTR_ENTRY_ID): str}


def _handler(hass: HomeAssistant, name: str):
    if name == SERVICE_MOVE_RELATIVE:
        async def handler(call: ServiceCall) -> None:
            await _coordinator(hass, call).async_move(float(call.data["value"]), True)
    elif name == SERVICE_MOVE_ABSOLUTE:
        async def handler(call: ServiceCall) -> None:
            await _coordinator(hass, call).async_move(float(call.data["value"]), False)
    elif name == SERVICE_START_PLAYBACK:
        async def handler(call: ServiceCall) -> None:
            await _coordinator(hass, call).async_start_playback(
                str(call.data["job_id"]),
                float(call.data.get("speed", 1.0)),
                bool(call.data.get("repeat", False)),
            )
    elif name == SERVICE_PAUSE_PLAYBACK:
        async def handler(call: ServiceCall) -> None:
            await _coordinator(hass, call).async_pause_playback()
    elif name == SERVICE_RESUME_PLAYBACK:
        async def handler(call: ServiceCall) -> None:
            await _coordinator(hass, call).async_resume_playback()
    elif name == SERVICE_STOP_PLAYBACK:
        async def handler(call: ServiceCall) -> None:
            await _coordinator(hass, call).async_stop_playback()
    elif name == SERVICE_START_RECORDING:
        async def handler(call: ServiceCall) -> None:
            await _coordinator(hass, call).async_start_recording()
    elif name == SERVICE_STOP_RECORDING:
        async def handler(call: ServiceCall) -> None:
            await _coordinator(hass, call).async_stop_recording(
                str(call.data.get("name", "Recorded motion"))
            )
    elif name == SERVICE_DELETE_JOB:
        async def handler(call: ServiceCall) -> None:
            await _coordinator(hass, call).async_delete_job(
                str(call.data["job_id"])
            )
    elif name == SERVICE_CONFIGURE_INPUT:
        async def handler(call: ServiceCall) -> None:
            await _coordinator(hass, call).async_set_input_cfg(
                int(call.data["index"]), int(call.data["cfg"])
            )
    elif name == SERVICE_START_HOMING:
        async def handler(call: ServiceCall) -> None:
            await _coordinator(hass, call).async_start_homing()
    elif name == SERVICE_ABORT_HOMING:
        async def handler(call: ServiceCall) -> None:
            await _coordinator(hass, call).async_abort_homing()
    else:  # pragma: no cover
        raise ValueError(name)
    return handler


SERVICE_SCHEMAS: dict[str, vol.Schema] = {
    SERVICE_MOVE_RELATIVE: vol.Schema({**_entry_selector(), vol.Required("value"): vol.Coerce(float)}),
    SERVICE_MOVE_ABSOLUTE: vol.Schema({**_entry_selector(), vol.Required("value"): vol.Coerce(float)}),
    SERVICE_START_PLAYBACK: vol.Schema({
        **_entry_selector(),
        vol.Required("job_id"): str,
        vol.Optional("speed", default=1.0): vol.All(vol.Coerce(float), vol.Range(min=0.25, max=2.0)),
        vol.Optional("repeat", default=False): bool,
    }),
    SERVICE_PAUSE_PLAYBACK: vol.Schema(_entry_selector()),
    SERVICE_RESUME_PLAYBACK: vol.Schema(_entry_selector()),
    SERVICE_STOP_PLAYBACK: vol.Schema(_entry_selector()),
    SERVICE_START_RECORDING: vol.Schema(_entry_selector()),
    SERVICE_STOP_RECORDING: vol.Schema({
        **_entry_selector(),
        vol.Optional("name", default="Recorded motion"): str,
    }),
    SERVICE_DELETE_JOB: vol.Schema({**_entry_selector(), vol.Required("job_id"): str}),
    SERVICE_CONFIGURE_INPUT: vol.Schema({
        **_entry_selector(),
        vol.Required("index"): vol.All(vol.Coerce(int), vol.Range(min=0, max=3)),
        vol.Required("cfg"): vol.All(vol.Coerce(int), vol.Range(min=0, max=65535)),
    }),
    SERVICE_START_HOMING: vol.Schema(_entry_selector()),
    SERVICE_ABORT_HOMING: vol.Schema(_entry_selector()),
}


async def async_setup_services(hass: HomeAssistant) -> None:
    """Register integration services once."""
    for service, schema in SERVICE_SCHEMAS.items():
        if hass.services.has_service(DOMAIN, service):
            continue
        hass.services.async_register(
            DOMAIN, service, _handler(hass, service), schema=schema
        )
