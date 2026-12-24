"""Button platform for the uStepper S32 WiFi integration."""

from __future__ import annotations

from collections.abc import Awaitable, Callable

from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .coordinator import UStepperCoordinator
from .entity import UStepperEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: UStepperCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        [
            UStepperButton(coordinator, "stop", "Stop", coordinator.async_stop, "mdi:stop-circle-outline", None),
            UStepperButton(coordinator, "freewheel", "Freewheel", coordinator.async_freewheel, "mdi:rotate-3d-variant", None),
            UStepperButton(coordinator, "home", "Home", coordinator.async_start_homing, "mdi:home-search-outline", None),
            UStepperButton(coordinator, "abort_homing", "Abort homing", coordinator.async_abort_homing, "mdi:stop", EntityCategory.CONFIG),
            UStepperButton(coordinator, "zero_position", "Zero position", coordinator.async_zero, "mdi:crosshairs-gps", EntityCategory.CONFIG),
            UStepperButton(coordinator, "clear_fault", "Clear torque fault", coordinator.async_clear_fault, "mdi:alert-remove-outline", EntityCategory.CONFIG),
            UStepperButton(coordinator, "stop_playback", "Stop playback", coordinator.async_stop_playback, "mdi:stop", None),
        ]
    )


class UStepperButton(UStepperEntity, ButtonEntity):
    """One-shot control action."""

    def __init__(
        self,
        coordinator: UStepperCoordinator,
        key: str,
        name: str,
        action: Callable[[], Awaitable[object]],
        icon: str,
        category: EntityCategory | None,
    ) -> None:
        super().__init__(coordinator, f"button_{key}")
        self._attr_name = name
        self._attr_icon = icon
        self._action = action
        if category is not None:
            self._attr_entity_category = category

    async def async_press(self) -> None:
        await self._action()
