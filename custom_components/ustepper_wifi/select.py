"""Select platform for the uStepper S32 WiFi integration."""

from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN, MODE_OPTIONS
from .coordinator import UStepperCoordinator
from .entity import UStepperEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: UStepperCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([UStepperModeSelect(coordinator)])


class UStepperModeSelect(UStepperEntity, SelectEntity):
    """Plain-language motion mode selector."""

    _attr_name = "Mode"
    _attr_options = list(MODE_OPTIONS)

    def __init__(self, coordinator: UStepperCoordinator) -> None:
        super().__init__(coordinator, "mode_select")

    @property
    def current_option(self) -> str | None:
        motion = (self.coordinator.data or {}).get("motion") or {}
        loop = motion.get("loopMode")
        op = motion.get("opMode")
        outputs = motion.get("outputsEnabled")
        try:
            loop = int(loop)
            op = int(op)
        except (TypeError, ValueError):
            return None

        if loop == 3:
            return "Apply force"
        if loop == 2:
            return "Spring to position" if outputs else "Turn freely"
        if loop == 1 and op == 1:
            return "Turn continuously"
        if loop in (0, 1) and op == 0:
            return "Hold position"
        return None

    async def async_select_option(self, option: str) -> None:
        api_mode = MODE_OPTIONS.get(option)
        if api_mode:
            await self.coordinator.async_set_mode(api_mode)
