"""Binary sensor platform for the uStepper S32 WiFi integration."""

from __future__ import annotations

from collections.abc import Callable

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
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
    entities: list[BinarySensorEntity] = [
        UStepperBinarySensor(
            coordinator,
            "online",
            "Shield online",
            lambda data: True,
            BinarySensorDeviceClass.CONNECTIVITY,
            False,
            True,
        ),
        UStepperBinarySensor(
            coordinator,
            "link_ok",
            "S32 link",
            lambda data: (data.get("link") or {}).get("ok", False),
            BinarySensorDeviceClass.CONNECTIVITY,
            False,
            True,
        ),
        UStepperBinarySensor(
            coordinator,
            "extended_profile",
            "Extended S32 profile",
            lambda data: (data.get("link") or {}).get("v2", False),
            None,
            True,
            True,
        ),
        UStepperBinarySensor(
            coordinator,
            "torque_capable",
            "Torque capable",
            lambda data: (data.get("motion") or {}).get("torqueCapable", False),
            None,
            True,
            True,
        ),
        UStepperBinarySensor(
            coordinator,
            "torque_ready",
            "Torque ready",
            lambda data: (data.get("motion") or {}).get("torqueReady", False),
            None,
            False,
            True,
        ),
        UStepperBinarySensor(
            coordinator,
            "outputs_enabled",
            "Torque outputs enabled",
            lambda data: (data.get("motion") or {}).get("outputsEnabled", False),
            None,
            False,
            True,
        ),
        UStepperBinarySensor(
            coordinator,
            "homing_capable",
            "Homing capable",
            lambda data: bool(((data.get("motion") or {}).get("homing") or {}).get("capable", (data.get("motion") or {}).get("homingCapable", False))),
            None,
            True,
            True,
        ),
        UStepperBinarySensor(
            coordinator,
            "homing_active",
            "Homing active",
            lambda data: bool(((data.get("motion") or {}).get("homing") or {}).get("active", False)),
            BinarySensorDeviceClass.RUNNING,
            False,
            True,
        ),
        UStepperBinarySensor(
            coordinator,
            "moving",
            "Moving",
            lambda data: (data.get("motion") or {}).get("moving", False),
            BinarySensorDeviceClass.RUNNING,
            False,
            True,
        ),
        UStepperBinarySensor(
            coordinator,
            "stream_active",
            "Live stream active",
            lambda data: ((data.get("motion") or {}).get("stream") or {}).get("active", False),
            None,
            True,
            True,
        ),
        UStepperBinarySensor(
            coordinator,
            "playback_active",
            "Playback active",
            lambda data: (data.get("playback") or {}).get("active", False),
            BinarySensorDeviceClass.RUNNING,
            False,
            True,
        ),
        UStepperBinarySensor(
            coordinator,
            "recording_active",
            "Recording active",
            lambda data: (data.get("recording") or {}).get("active", False),
            BinarySensorDeviceClass.RUNNING,
            False,
            True,
        ),
        UStepperBinarySensor(
            coordinator,
            "torque_fault",
            "Torque fault",
            lambda data: int((data.get("motion") or {}).get("torqueFault", 0) or 0) != 0,
            BinarySensorDeviceClass.PROBLEM,
            True,
            True,
        ),
        UStepperBinarySensor(
            coordinator,
            "rs485_enabled",
            "RS485 bridge enabled",
            lambda data: (data.get("rs485") or {}).get("enabled", False),
            None,
            False,
            True,
        ),
        UStepperBinarySensor(
            coordinator,
            "station_connected",
            "Home WiFi connected",
            lambda data: (data.get("network") or {}).get("stationConnected", False),
            BinarySensorDeviceClass.CONNECTIVITY,
            True,
            True,
        ),
    ]
    for index, pin in enumerate(INPUT_PINS):
        entities.append(
            UStepperInputBinarySensor(coordinator, index, pin)
        )
    async_add_entities(entities)


class UStepperBinarySensor(UStepperEntity, BinarySensorEntity):
    """Boolean view onto the status JSON."""

    def __init__(
        self,
        coordinator: UStepperCoordinator,
        key: str,
        name: str,
        reader: Callable[[dict], bool],
        device_class: BinarySensorDeviceClass | None,
        diagnostic: bool,
        enabled_default: bool,
    ) -> None:
        super().__init__(coordinator, key)
        self._attr_name = name
        self._reader = reader
        if device_class is not None:
            self._attr_device_class = device_class
        if diagnostic:
            self._attr_entity_category = EntityCategory.DIAGNOSTIC
        if not enabled_default:
            self._attr_entity_registry_enabled_default = False

    @property
    def is_on(self) -> bool:
        try:
            return bool(self._reader(self.coordinator.data or {}))
        except (TypeError, ValueError):
            return False


class UStepperInputBinarySensor(UStepperEntity, BinarySensorEntity):
    """Live state of one S32 service input."""

    def __init__(self, coordinator: UStepperCoordinator, index: int, pin: str) -> None:
        super().__init__(coordinator, f"input_{index}_active")
        self._index = index
        self._attr_name = f"Input {pin} active"

    def _input(self) -> dict:
        inputs = (self.coordinator.data or {}).get("motion", {}).get("inputs") or []
        for item in inputs:
            if int(item.get("index", -1)) == self._index:
                return item
        return {}

    @property
    def is_on(self) -> bool:
        return bool(self._input().get("active", False))

    @property
    def extra_state_attributes(self) -> dict:
        item = self._input()
        return {
            "pin": item.get("pin"),
            "counter": item.get("counter"),
            "cfg": item.get("cfg"),
        }
