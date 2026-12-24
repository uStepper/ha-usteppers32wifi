"""Switch platform for the uStepper S32 WiFi integration."""

from __future__ import annotations

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .coordinator import UStepperCoordinator
from .entity import UStepperEntity

INPUT_PINS = ("D0", "D1", "D7", "D8")


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: UStepperCoordinator = hass.data[DOMAIN][entry.entry_id]
    entities: list[SwitchEntity] = [UStepperRs485Switch(coordinator)]
    for index, pin in enumerate(INPUT_PINS):
        entities.append(UStepperInputSwitch(coordinator, index, pin))
    async_add_entities(entities)


class UStepperRs485Switch(UStepperEntity, SwitchEntity):
    """Enable or disable the RS485 Modbus bridge."""

    _attr_name = "RS485 bridge"
    _attr_icon = "mdi:lan-connect"

    def __init__(self, coordinator: UStepperCoordinator) -> None:
        super().__init__(coordinator, "rs485_bridge")

    @property
    def is_on(self) -> bool:
        return bool(self.status_value("rs485.enabled", False))

    async def async_turn_on(self, **kwargs) -> None:
        await self.coordinator.async_set_rs485_enabled(True)

    async def async_turn_off(self, **kwargs) -> None:
        await self.coordinator.async_set_rs485_enabled(False)


class UStepperInputSwitch(UStepperEntity, SwitchEntity):
    """Enable/disable one S32 service input (preserves its action settings)."""

    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, coordinator: UStepperCoordinator, index: int, pin: str) -> None:
        super().__init__(coordinator, f"input_{index}_enabled")
        self._index = index
        self._attr_name = f"Input {pin} enabled"

    def _input(self) -> dict:
        inputs = (self.coordinator.data or {}).get("motion", {}).get("inputs") or []
        for item in inputs:
            if int(item.get("index", -1)) == self._index:
                return item
        return {}

    def _cfg(self) -> int:
        item = self._input()
        if isinstance(item.get("cfg"), int):
            return int(item["cfg"])
        cfg = 1 if item.get("enabled") else 0
        if item.get("activeLow"):
            cfg |= 2
        cfg |= (int(item.get("action", 0)) & 0x07) << 2
        cfg |= (int(item.get("debounceMs", 0)) & 0x1FF) << 7
        return cfg

    @property
    def is_on(self) -> bool:
        item = self._input()
        if "cfg" in item:
            return bool(int(item["cfg"]) & 1)
        return bool(item.get("enabled", False))

    async def async_turn_on(self, **kwargs) -> None:
        await self.coordinator.async_set_input_cfg(self._index, self._cfg() | 1)

    async def async_turn_off(self, **kwargs) -> None:
        await self.coordinator.async_set_input_cfg(self._index, self._cfg() & ~1)
