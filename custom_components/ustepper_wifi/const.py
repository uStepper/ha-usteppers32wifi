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

# /api/control/mode values -> user-facing options in the Mode select entity
MODE_OPTIONS: dict[str, str] = {
    "Hold position": "hold",
    "Spring to position": "spring",
    "Turn continuously": "speed",
    "Apply force": "force",
    "Turn freely": "free",
}

LOOP_NAME_OPTIONS = ["open", "closed", "compliant", "direct_torque"]
MOTION_OWNER_OPTIONS = ["none", "gui", "playback", "rs485"]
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
