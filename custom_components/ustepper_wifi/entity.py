"""Base entity helpers for the uStepper S32 WiFi integration."""

from __future__ import annotations

from typing import Any

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .coordinator import UStepperCoordinator


def dig(data: Any, path: str, default: Any = None) -> Any:
    """Read a dotted key from nested dictionaries."""
    current = data
    for part in path.split("."):
        if not isinstance(current, dict) or part not in current:
            return default
        current = current[part]
    return current


class UStepperEntity(CoordinatorEntity[UStepperCoordinator]):
    """Base entity tied to one shield device."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: UStepperCoordinator, key: str) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.unique_id}_{key}"

    @property
    def device_info(self) -> DeviceInfo:
        return self.coordinator.device_info

    def status_value(self, path: str, default: Any = None) -> Any:
        return dig(self.coordinator.data or {}, path, default)
