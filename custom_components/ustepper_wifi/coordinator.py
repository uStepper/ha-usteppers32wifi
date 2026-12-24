"""Data coordinator and command helpers for the uStepper S32 WiFi Shield."""

from __future__ import annotations

import logging
from datetime import timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed, HomeAssistantError
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import (
    ShieldAuthError,
    ShieldApiError,
    ShieldClient,
    ShieldConnectionError,
)
from .const import (
    CONF_HOST,
    CONF_MAC,
    CONF_PASSWORD,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    MANUFACTURER,
    MODEL,
)

_LOGGER = logging.getLogger(__name__)


class UStepperCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Poll /api/status and send one-shot control commands."""

    def __init__(
        self,
        hass: HomeAssistant,
        entry: ConfigEntry,
        client: ShieldClient,
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"{DOMAIN}_{entry.unique_id or entry.entry_id}",
            update_interval=DEFAULT_SCAN_INTERVAL,
        )
        self.entry = entry
        self.client = client

    @property
    def unique_id(self) -> str:
        return str(self.entry.unique_id or self.entry.data.get(CONF_MAC) or self.entry.entry_id)

    @property
    def device_info(self) -> DeviceInfo:
        data = self.data or {}
        info = data.get("info") or {}
        network = data.get("network") or {}
        mac = network.get("mac") or self.entry.data.get(CONF_MAC)
        return DeviceInfo(
            identifiers={(DOMAIN, self.unique_id)},
            name=info.get("name") or self.entry.title,
            manufacturer=MANUFACTURER,
            model=MODEL,
            sw_version=data.get("version"),
            serial_number=mac,
            configuration_url=self.client.base_url,
        )

    async def _async_update_data(self) -> dict[str, Any]:
        try:
            return await self.client.async_get_status()
        except ShieldAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except (ShieldConnectionError, ShieldApiError) as err:
            raise UpdateFailed(str(err)) from err

    async def _async_command(self, path: str, payload: dict[str, Any] | None = None) -> Any:
        try:
            result = await self.client.async_post(path, payload)
        except ShieldApiError as err:
            raise HomeAssistantError(str(err)) from err
        await self.async_refresh()
        return result

    async def async_set_loop_mode(self, mode: int) -> None:
        await self._async_command("/api/control/loop-mode", {"mode": int(mode)})

    async def async_set_motion_mode(self, mode: int) -> None:
        await self._async_command("/api/control/motion-mode", {"mode": int(mode)})

    async def async_set_brake_mode(self, mode: int) -> None:
        await self._async_command("/api/control/brake-mode", {"mode": int(mode)})

    async def async_start_homing(self) -> None:
        await self._async_command("/api/control/home")

    async def async_abort_homing(self) -> None:
        await self._async_command("/api/control/home-abort")

    async def async_move(self, value: float, relative: bool = False) -> None:
        await self._async_command(
            "/api/control/move", {"value": value, "relative": relative}
        )

    async def async_stop(self) -> None:
        await self._async_command("/api/control/stop")

    async def async_freewheel(self) -> None:
        await self._async_command("/api/control/free")

    async def async_zero(self) -> None:
        await self._async_command("/api/control/zero")

    async def async_clear_fault(self) -> None:
        await self._async_command("/api/control/clear-fault")

    async def async_post_config(self, payload: dict[str, Any]) -> None:
        await self._async_command("/api/config", payload)

    async def async_set_rs485_enabled(self, enabled: bool) -> None:
        rs485 = (self.data or {}).get("rs485") or {}
        await self._async_command(
            "/api/rs485",
            {
                "enabled": enabled,
                "baud": int(rs485.get("baud", 9600)),
                "unit": int(rs485.get("unit", 1)),
            },
        )

    async def async_set_input_cfg(self, index: int, cfg: int) -> None:
        await self._async_command("/api/input", {"index": index, "cfg": int(cfg) & 0xFFFF})

    async def async_start_playback(
        self, job_id: str, speed: float = 1.0, repeat: bool = False
    ) -> None:
        await self._async_command(
            "/api/playback/start",
            {"id": job_id, "speed": float(speed), "repeat": bool(repeat)},
        )

    async def async_pause_playback(self) -> None:
        await self._async_command("/api/playback/pause")

    async def async_resume_playback(self) -> None:
        await self._async_command("/api/playback/resume")

    async def async_stop_playback(self) -> None:
        await self._async_command("/api/playback/stop")

    async def async_start_recording(self) -> None:
        await self._async_command("/api/recording/start")

    async def async_stop_recording(self, name: str) -> Any:
        return await self._async_command("/api/recording/stop", {"name": name})

    async def async_delete_job(self, job_id: str) -> None:
        await self._async_command("/api/jobs/delete", {"id": job_id})
