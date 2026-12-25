"""Number platform for the uStepper S32 WiFi integration."""

from __future__ import annotations

from dataclasses import dataclass

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .coordinator import UStepperCoordinator
from .entity import UStepperEntity, round_2


@dataclass(frozen=True)
class NumberDescription:
    key: str
    name: str
    path: str
    min_value: float
    max_value: float
    step: float
    unit: str | None = None
    config_key: str | None = None
    category: EntityCategory | None = None
    icon: str | None = None


NUMBERS: tuple[NumberDescription, ...] = (
    NumberDescription("target_angle", "Target angle", "motion.targetAngle", -36000, 36000, 0.1, "°", None, None, "mdi:angle-acute"),
    NumberDescription("max_velocity", "Max velocity", "motion.maxVelocity", 1, 1000, 1, "RPM", "maxVelocity", EntityCategory.CONFIG),
    NumberDescription("max_acceleration", "Max acceleration", "motion.maxAcceleration", 1, 330, 1, "rev/s²", "maxAcceleration", EntityCategory.CONFIG),
    NumberDescription("run_current", "Run current", "motion.runCurrent", 1, 100, 1, "%", "runCurrent", EntityCategory.CONFIG),
    NumberDescription("homing_velocity", "Homing velocity", "motion.homing.configuredVelocity", 10, 1000, 1, "RPM", "homingVelocity", EntityCategory.CONFIG),
    NumberDescription("homing_threshold", "Homing threshold", "motion.homing.configuredThreshold", -64, 63, 1, None, "homingThreshold", EntityCategory.CONFIG),
    NumberDescription("homing_timeout", "Homing timeout", "motion.homing.configuredTimeout", 1, 600, 1, "s", "homingTimeout", EntityCategory.CONFIG),
    NumberDescription("stiffness", "Stiffness preset", "motion.stiffness", 1, 5, 1, None, "stiffness", EntityCategory.CONFIG, "mdi:tune-variant"),
    NumberDescription("compliance_torque", "Spring force limit", "motion.complianceTorque", 0, 100, 0.5, "%", "complianceTorque", EntityCategory.CONFIG),
    NumberDescription("torque_limit", "Global torque limit", "motion.torqueLimit", 0, 100, 0.5, "%", "torqueLimit", EntityCategory.CONFIG),
    NumberDescription("yield_band", "Yield band", "motion.yieldBand", 0.05, 30, 0.05, "°", "yieldBand", EntityCategory.CONFIG),
    NumberDescription("kp", "Manual Kp", "motion.kp", 0.01, 20, 0.01, "%/°", "kp", EntityCategory.CONFIG),
    NumberDescription("kd", "Manual Kd", "motion.kd", 0, 5, 0.01, "%/(°/s)", "kd", EntityCategory.CONFIG),
    NumberDescription("ki", "Manual Ki", "motion.ki", 0, 50, 0.1, "%/(°·s)", "ki", EntityCategory.CONFIG),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: UStepperCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(UStepperNumber(coordinator, desc) for desc in NUMBERS)


class UStepperNumber(UStepperEntity, NumberEntity):
    """Writable configuration setting or absolute target."""

    _attr_mode = NumberMode.BOX

    def __init__(self, coordinator: UStepperCoordinator, desc: NumberDescription) -> None:
        super().__init__(coordinator, desc.key)
        self.desc = desc
        self._attr_name = desc.name
        self._attr_native_min_value = desc.min_value
        self._attr_native_max_value = desc.max_value
        self._attr_native_step = desc.step
        if desc.unit:
            self._attr_native_unit_of_measurement = desc.unit
        if desc.category is not None:
            self._attr_entity_category = desc.category
        if desc.icon:
            self._attr_icon = desc.icon

    @property
    def native_value(self):
        value = self.status_value(self.desc.path)
        if isinstance(value, (int, float)):
            rounded = round_2(float(value))
            return rounded if rounded is not None else None
        return None

    async def async_set_native_value(self, value: float) -> None:
        value = round(float(value), 2)
        if self.desc.config_key is None:
            await self.coordinator.async_move(value, False)
            return
        payload_value: float | int = value
        if self.desc.config_key in ("stiffness", "homingThreshold", "homingTimeout"):
            payload_value = int(round(value))
        await self.coordinator.async_post_config({self.desc.config_key: payload_value})
