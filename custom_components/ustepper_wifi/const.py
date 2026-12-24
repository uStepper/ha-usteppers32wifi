"""Constants for the uStepper S32 WiFi integration."""

from __future__ import annotations

from datetime import timedelta

DOMAIN = "ustepper_wifi"
NAME = "uStepper S32 WiFi"
MANUFACTURER = "uStepper ApS"
MODEL = "S32 WiFi Shield"

CONF_HOST = "host"
CONF_PASSWORD = "password"
CONF_MAC = "mac"
CONF_NAME = "name"

DEFAULT_SCAN_INTERVAL = timedelta(seconds=2)

PLATFORMS = [
    "sensor",
    "binary_sensor",
    "select",
    "number",
    "button",
    "switch",
]

# Canonical mode labels shared with the shield GUI and S32 register map.
LOOP_OPTIONS: dict[str, int] = {
    "Open loop": 0,
    "Closed loop": 1,
    "Compliant": 2,
    "Direct torque": 3,
}
MOTION_OPTIONS: dict[str, int] = {
    "Absolute Angle": 0,
    "Speed": 1,
    "Relative Angle": 3,
}
BRAKE_OPTIONS: dict[str, int] = {
    "Freewheel": 0,
    "Cool brake": 1,
    "Hard brake": 2,
    "Compliant stop": 3,
}
HOMING_DIRECTION_OPTIONS: dict[str, int] = {
    "Counter-clockwise (CCW)": 0,
    "Clockwise (CW)": 1,
}

LOOP_NAME_OPTIONS = ["open", "closed", "compliant", "direct_torque"]
MOTION_OWNER_OPTIONS = ["none", "gui", "playback", "rs485", "homing"]
HOMING_STATE_OPTIONS = ["idle", "homing", "completed", "failed"]
HOMING_RESULT_OPTIONS = [
    "ok",
    "invalid",
    "unavailable",
    "busy",
    "gate closed",
    "hold active",
    "aborted",
    "timeout",
]
STREAM_STATUS_OPTIONS = ["idle", "active", "timeout", "rejected"]
TRAJ_STATE_OPTIONS = ["idle", "armed", "playing", "paused", "completed", "underrun", "error"]

SERVICE_MOVE_RELATIVE = "move_relative"
SERVICE_MOVE_ABSOLUTE = "move_absolute"
SERVICE_START_PLAYBACK = "start_playback"
SERVICE_PAUSE_PLAYBACK = "pause_playback"
SERVICE_RESUME_PLAYBACK = "resume_playback"
SERVICE_STOP_PLAYBACK = "stop_playback"
SERVICE_START_RECORDING = "start_recording"
SERVICE_STOP_RECORDING = "stop_recording"
SERVICE_DELETE_JOB = "delete_job"
SERVICE_CONFIGURE_INPUT = "configure_input"
SERVICE_START_HOMING = "start_homing"
SERVICE_ABORT_HOMING = "abort_homing"
