"""Sensor platform for the uStepper S32 WiFi integration."""

from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import (
    DOMAIN,
    HOMING_RESULT_OPTIONS,
    HOMING_STATE_OPTIONS,
    LOOP_NAME_OPTIONS,
    MOTION_OWNER_OPTIONS,
    STREAM_STATUS_OPTIONS,
    TRAJ_STATE_OPTIONS,
)
from .coordinator import UStepperCoordinator
from .entity import UStepperEntity, dig, round_2

# key, name, path, unit, diagnostic, enabled_default
SENSORS: tuple[tuple[str, str, str, str | None, bool, bool], ...] = (
    ("position", "Position", "motion.position", "°", False, True),
    ("target_position", "Target position", "motion.targetAngle", "°", False, True),
    ("torque", "Torque", "motion.torque", "%", False, True),
    ("target_error", "Target error", "motion.targetError", "°", False, True),
    ("velocity_rpm", "Velocity", "motion.velocityRpm", "RPM", False, True),
    ("driver_rpm", "Driver RPM", "motion.driverRpm", "RPM", False, True),
    ("encoder_rpm", "Encoder RPM", "motion.encoderRpm", "RPM", False, True),
    ("coil_current", "Coil current", "motion.current", "A", False, True),
    ("full_scale_current", "Full-scale current", "motion.fullScaleCurrent", "A", True, False),
    ("effective_yield_band", "Effective yield band", "motion.effectiveYieldBand", "°", True, True),
    ("compliance_torque", "Spring force limit", "motion.complianceTorque", "%", False, True),
    ("torque_limit", "Global torque limit", "motion.torqueLimit", "%", False, True),
    ("yield_band", "Yield band", "motion.yieldBand", "°", False, True),
    ("max_velocity", "Max velocity", "motion.maxVelocity", "RPM", False, True),
    ("max_acceleration", "Max acceleration", "motion.maxAcceleration", "rev/s²", False, True),
    ("run_current", "Run current", "motion.runCurrent", "%", False, True),
    ("stiffness", "Stiffness preset", "motion.stiffness", None, False, True),
    ("kp", "Manual Kp", "motion.kp", "%/°", True, False),
    ("kd", "Manual Kd", "motion.kd", "%/(°/s)", True, False),
    ("ki", "Manual Ki", "motion.ki", "%/(°·s)", True, False),
    ("torque_fault", "Torque fault bits", "motion.torqueFault", None, True, True),
    ("calibration_fault", "Calibration fault", "motion.calFault", None, True, True),
    ("link_age", "S32 link age", "link.ageMs", "ms", True, False),
    ("link_errors", "S32 link errors", "link.errors", None, True, True),
    ("link_timeouts", "S32 link timeouts", "link.timeouts", None, True, False),
    ("rs485_frames_rx", "RS485 frames received", "rs485.framesRx", None, True, True),
    ("rs485_frames_tx", "RS485 frames sent", "rs485.framesTx", None, True, True),
    ("rs485_exceptions", "RS485 exceptions", "rs485.exceptions", None, True, False),
    ("rs485_crc_errors", "RS485 CRC errors", "rs485.crcErrors", None, True, False),
    ("rs485_timeouts", "RS485 timeouts", "rs485.timeouts", None, True, False),
    ("recording_count", "Recording samples", "recording.count", None, False, True),
)

ENUM_SENSORS: tuple[tuple[str, str, str, tuple[str, ...], dict[int, str] | None], ...] = (
    ("loop_mode", "Loop mode", "motion.loopMode", tuple(LOOP_NAME_OPTIONS), {0: "open", 1: "closed", 2: "compliant", 3: "direct_torque"}),
    ("motion_owner", "Motion owner", "motion.owner", tuple(MOTION_OWNER_OPTIONS), None),
    ("stream_status", "Stream status", "motion.stream.status", tuple(STREAM_STATUS_OPTIONS), {0: "idle", 1: "active", 2: "timeout", 3: "rejected"}),
    ("trajectory_state", "Playback state", "motion.traj.state", tuple(TRAJ_STATE_OPTIONS), {0: "idle", 1: "armed", 2: "playing", 3: "paused", 4: "completed", 5: "underrun", 6: "error"}),
    ("homing_state", "Homing state", "motion.homing.state", tuple(HOMING_STATE_OPTIONS), {0: "idle", 1: "homing", 2: "completed", 3: "failed"}),
    ("homing_result", "Homing result", "motion.homing.result", tuple(HOMING_RESULT_OPTIONS), {0: "ok", 1: "invalid", 2: "unavailable", 3: "busy", 4: "gate closed", 5: "hold active", 6: "aborted", 7: "timeout"}),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: UStepperCoordinator = hass.data[DOMAIN][entry.entry_id]
    entities: list[SensorEntity] = [
        UStepperSensor(coordinator, key, name, path, unit, diagnostic, enabled)
        for key, name, path, unit, diagnostic, enabled in SENSORS
    ]
    entities.extend(
        UStepperEnumSensor(coordinator, key, name, path, options, mapping)
        for key, name, path, options, mapping in ENUM_SENSORS
    )
    async_add_entities(entities)


class UStepperSensor(UStepperEntity, SensorEntity):
    """Read-only numeric sensor from the status JSON."""

    def __init__(
        self,
        coordinator: UStepperCoordinator,
        key: str,
        name: str,
        path: str,
        unit: str | None,
        diagnostic: bool,
        enabled_default: bool,
    ) -> None:
        super().__init__(coordinator, key)
        self._attr_name = name
        self._path = path
        if unit:
            self._attr_native_unit_of_measurement = unit
        self._attr_state_class = SensorStateClass.MEASUREMENT
        if diagnostic:
            self._attr_entity_category = EntityCategory.DIAGNOSTIC
        if not enabled_default:
            self._attr_entity_registry_enabled_default = False

    @property
    def native_value(self) -> Any:
        value = self.status_value(self._path)
        if isinstance(value, bool):
            return int(value)
        return round_2(value)


class UStepperEnumSensor(UStepperEntity, SensorEntity):
    """Read-only enum/string sensor."""

    _attr_device_class = SensorDeviceClass.ENUM

    def __init__(
        self,
        coordinator: UStepperCoordinator,
        key: str,
        name: str,
        path: str,
        options: tuple[str, ...],
        mapping: dict[int, str] | None,
    ) -> None:
        super().__init__(coordinator, key)
        self._attr_name = name
        self._attr_options = list(options)
        self._path = path
        self._mapping = mapping

    @property
    def native_value(self) -> str | None:
        value = self.status_value(self._path)
        if value is None:
            return None
        if self._mapping is not None:
            try:
                return self._mapping.get(int(value))
            except (TypeError, ValueError):
                return None
        text = str(value)
        return text if text in self._attr_options else None
