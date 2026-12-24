"""Select platform for the uStepper S32 WiFi integration."""

from __future__ import annotations

from collections.abc import Awaitable, Callable

from homeassistant.components.select import SelectEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import (
    BRAKE_OPTIONS,
    DOMAIN,
    HOMING_DIRECTION_OPTIONS,
    LOOP_OPTIONS,
    MOTION_OPTIONS,
)
from .coordinator import UStepperCoordinator
from .entity import UStepperEntity, dig


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: UStepperCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        [
            UStepperLoopModeSelect(coordinator),
            UStepperMotionModeSelect(coordinator),
            UStepperBrakeModeSelect(coordinator),
            UStepperHomingDirectionSelect(coordinator),
        ]
    )


class UStepperSelect(UStepperEntity, SelectEntity):
    """Base select backed by an integer register value in the status JSON."""

    def __init__(
        self,
        coordinator: UStepperCoordinator,
        key: str,
        name: str,
        labels: dict[str, int],
        path: str,
        setter: Callable[[int], Awaitable[object]],
        options_provider: Callable[[dict], list[str]] | None = None,
        available_provider: Callable[[dict], bool] | None = None,
        category: EntityCategory | None = None,
    ) -> None:
        super().__init__(coordinator, key)
        self._attr_name = name
        self._labels = labels
        self._reverse = {value: label for label, value in labels.items()}
        self._path = path
        self._setter = setter
        self._options_provider = options_provider
        self._available_provider = available_provider
        if category is not None:
            self._attr_entity_category = category

    def _status(self) -> dict:
        return self.coordinator.data or {}

    @property
    def options(self) -> list[str]:
        if self._options_provider is not None:
            return self._options_provider(self._status())
        return list(self._labels)

    @property
    def available(self) -> bool:
        if not super().available:
            return False
        if self._available_provider is not None:
            return self._available_provider(self._status())
        return True

    @property
    def current_option(self) -> str | None:
        value = dig(self._status(), self._path)
        try:
            number = int(value)
        except (TypeError, ValueError):
            return None
        label = self._reverse.get(number)
        if label in self.options:
            return label
        return None

    async def async_select_option(self, option: str) -> None:
        value = self._labels.get(option)
        if value is None:
            raise ValueError(f"Unknown option: {option}")
        await self._setter(value)


def _loop_options(data: dict) -> list[str]:
    motion = data.get("motion") or {}
    if motion.get("torqueCapable") and motion.get("torqueReady"):
        return ["Open loop", "Closed loop", "Compliant", "Direct torque"]
    return ["Open loop", "Closed loop"]


def _brake_options(data: dict) -> list[str]:
    motion = data.get("motion") or {}
    loop = int(motion.get("loopMode", 0) or 0)
    options = ["Freewheel"]
    if loop not in (2, 3):
        options.extend(["Cool brake", "Hard brake"])
    if motion.get("torqueCapable") and motion.get("torqueReady"):
        options.append("Compliant stop")
    return options


def _motion_available(data: dict) -> bool:
    motion = data.get("motion") or {}
    return int(motion.get("loopMode", 0) or 0) != 3


def _homing_available(data: dict) -> bool:
    motion = data.get("motion") or {}
    return bool((motion.get("homing") or {}).get("capable", motion.get("homingCapable", False)))


class UStepperLoopModeSelect(UStepperSelect):
    def __init__(self, coordinator: UStepperCoordinator) -> None:
        super().__init__(
            coordinator,
            "loop_mode_select",
            "Loop mode",
            LOOP_OPTIONS,
            "motion.loopMode",
            coordinator.async_set_loop_mode,
            _loop_options,
        )


class UStepperMotionModeSelect(UStepperSelect):
    def __init__(self, coordinator: UStepperCoordinator) -> None:
        super().__init__(
            coordinator,
            "motion_mode_select",
            "Motion mode",
            MOTION_OPTIONS,
            "motion.opMode",
            coordinator.async_set_motion_mode,
            available_provider=_motion_available,
        )


class UStepperBrakeModeSelect(UStepperSelect):
    def __init__(self, coordinator: UStepperCoordinator) -> None:
        super().__init__(
            coordinator,
            "brake_mode_select",
            "Brake mode",
            BRAKE_OPTIONS,
            "motion.brakeMode",
            coordinator.async_set_brake_mode,
            _brake_options,
        )


class UStepperHomingDirectionSelect(UStepperSelect):
    def __init__(self, coordinator: UStepperCoordinator) -> None:
        super().__init__(
            coordinator,
            "homing_direction_select",
            "Homing direction",
            HOMING_DIRECTION_OPTIONS,
            "motion.homing.configuredDirection",
            lambda value: coordinator.async_post_config({"homingDirection": value}),
            available_provider=_homing_available,
            category=EntityCategory.CONFIG,
        )
