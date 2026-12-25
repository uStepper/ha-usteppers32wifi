"""Live integration test against a real uStepper S32 WiFi Shield.

Requires a reachable shield on the home network and its admin password:

    USTEPPER_LIVE_TEST=1
    USTEPPER_HOST=192.168.1.80
    USTEPPER_PASSWORD=...
"""

from __future__ import annotations

import asyncio
import os
import re

import pytest
from homeassistant import config_entries
from homeassistant.config_entries import ConfigEntryState

from custom_components.ustepper_wifi.const import (
    CONF_HOST,
    CONF_PASSWORD,
    DOMAIN,
    SERVICE_ABORT_HOMING,
    SERVICE_CONFIGURE_INPUT,
    SERVICE_DELETE_JOB,
    SERVICE_START_HOMING,
    SERVICE_START_RECORDING,
    SERVICE_STOP_RECORDING,
)

HOST = os.environ.get("USTEPPER_HOST", "192.168.4.1")
PASSWORD = os.environ.get("USTEPPER_PASSWORD", "")

pytestmark = pytest.mark.skipif(
    not os.environ.get("USTEPPER_LIVE_TEST"),
    reason="set USTEPPER_LIVE_TEST=1 to run against real hardware",
)


async def _settle(hass, delay: float = 0.6) -> None:
    await asyncio.sleep(delay)
    await hass.async_block_till_done()


@pytest.mark.timeout(180)
async def test_live_config_flow_and_entities(hass) -> None:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] == "form"

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {CONF_HOST: HOST, CONF_PASSWORD: PASSWORD},
    )
    assert result["type"] == "create_entry", result
    entry = result["result"]
    await hass.async_block_till_done()

    for _ in range(30):
        if entry.state is ConfigEntryState.LOADED:
            break
        await asyncio.sleep(0.5)
    assert entry.state is ConfigEntryState.LOADED

    sensor_ids = hass.states.async_entity_ids("sensor")
    binary_ids = hass.states.async_entity_ids("binary_sensor")
    select_ids = hass.states.async_entity_ids("select")
    number_ids = hass.states.async_entity_ids("number")
    button_ids = hass.states.async_entity_ids("button")
    switch_ids = hass.states.async_entity_ids("switch")
    print(
        "entity counts:",
        {
            "sensor": len(sensor_ids),
            "binary_sensor": len(binary_ids),
            "select": len(select_ids),
            "number": len(number_ids),
            "button": len(button_ids),
            "switch": len(switch_ids),
        },
    )
    assert len(sensor_ids) >= 26
    assert len(binary_ids) >= 10
    assert len(select_ids) == 4
    assert len(number_ids) >= 14
    assert len(button_ids) >= 7
    assert len(switch_ids) >= 5

    # Live state values come from the real shield/S32.
    position = hass.states.get("sensor.ustepper_s32_position")
    assert position is not None and position.state not in ("unknown", "unavailable")
    assert float(position.state) == pytest.approx(float(position.state))
    coordinator = hass.data[DOMAIN][entry.entry_id]
    api_status = await coordinator.client.async_get_status()
    link = hass.states.get("binary_sensor.ustepper_s32_s32_link")
    assert link is not None and link.state == ("on" if api_status["link"]["ok"] else "off")
    torque_ready = hass.states.get("binary_sensor.ustepper_s32_torque_ready")
    expected_ready = "on" if api_status["motion"]["torqueReady"] else "off"
    assert torque_ready is not None and torque_ready.state == expected_ready
    loop_names = {0: "open", 1: "closed", 2: "compliant", 3: "direct_torque"}
    assert hass.states.get("sensor.ustepper_s32_loop_mode").state == loop_names.get(
        api_status["motion"]["loopMode"]
    )
    print("torqueReady from live S32:", api_status["motion"]["torqueReady"])

    # Numeric telemetry and input entities must never show more than two decimals.
    numeric_re = re.compile(r"^-?\d+(\.\d+)?$")
    for platform in ("sensor", "number"):
        for entity_id in hass.states.async_entity_ids(platform):
            state = hass.states.get(entity_id)
            if state is None or not numeric_re.match(state.state):
                continue
            decimals = state.state.partition(".")[2]
            assert len(decimals) <= 2, f"{entity_id} has more than two decimals: {state.state}"

    # Canonical mode selects mirror the S32 state.
    loop_labels = {0: "Open loop", 1: "Closed loop", 2: "Compliant", 3: "Direct torque"}
    loop_select = hass.states.get("select.ustepper_s32_loop_mode")
    assert loop_select is not None and loop_select.state == loop_labels.get(
        api_status["motion"]["loopMode"]
    )
    motion_labels = {0: "Absolute Angle", 1: "Speed", 3: "Relative Angle"}
    motion_select = hass.states.get("select.ustepper_s32_motion_mode")
    if api_status["motion"]["loopMode"] != 3:
        assert motion_select is not None and motion_select.state == motion_labels.get(
            api_status["motion"]["opMode"]
        )
    brake_select = hass.states.get("select.ustepper_s32_brake_mode")
    assert brake_select is not None

    # Safe loop select round-trip through Closed loop and back.
    original_loop = loop_labels[api_status["motion"]["loopMode"]]
    if original_loop != "Closed loop":
        await hass.services.async_call(
            "select",
            "select_option",
            {"entity_id": "select.ustepper_s32_loop_mode", "option": "Closed loop"},
            blocking=True,
        )
        await _settle(hass)
        assert hass.states.get("select.ustepper_s32_loop_mode").state == "Closed loop"
        await hass.services.async_call(
            "select",
            "select_option",
            {"entity_id": "select.ustepper_s32_loop_mode", "option": original_loop},
            blocking=True,
        )
        await _settle(hass)

    # Safe brake select: Freewheel releases the outputs and does not move.
    await hass.services.async_call(
        "select",
        "select_option",
        {"entity_id": "select.ustepper_s32_brake_mode", "option": "Freewheel"},
        blocking=True,
    )
    await _settle(hass)
    assert hass.states.get("select.ustepper_s32_brake_mode").state == "Freewheel"
    outputs = hass.states.get("binary_sensor.ustepper_s32_torque_outputs_enabled")
    assert outputs is not None and outputs.state == "off"

    # Homing settings round-trip when the S32 profile supports homing.
    homing_capable = hass.states.get("binary_sensor.ustepper_s32_homing_capable")
    if homing_capable is not None and homing_capable.state == "on":
        homing_velocity = hass.states.get("number.ustepper_s32_homing_velocity")
        assert homing_velocity is not None and homing_velocity.state not in ("unknown", "unavailable")
        original_homing_velocity = float(homing_velocity.state)
        await hass.services.async_call(
            "number",
            "set_value",
            {"entity_id": "number.ustepper_s32_homing_velocity", "value": 35},
            blocking=True,
        )
        await _settle(hass)
        assert float(hass.states.get("number.ustepper_s32_homing_velocity").state) == pytest.approx(35.0)
        await hass.services.async_call(
            "number",
            "set_value",
            {"entity_id": "number.ustepper_s32_homing_velocity", "value": original_homing_velocity},
            blocking=True,
        )
        await _settle(hass)

        direction = hass.states.get("select.ustepper_s32_homing_direction")
        assert direction is not None and direction.state in (
            "Clockwise (CW)",
            "Counter-clockwise (CCW)",
        )
        other_direction = (
            "Counter-clockwise (CCW)"
            if direction.state == "Clockwise (CW)"
            else "Clockwise (CW)"
        )
        await hass.services.async_call(
            "select",
            "select_option",
            {"entity_id": "select.ustepper_s32_homing_direction", "option": other_direction},
            blocking=True,
        )
        await _settle(hass)
        assert hass.states.get("select.ustepper_s32_homing_direction").state == other_direction
        await hass.services.async_call(
            "select",
            "select_option",
            {"entity_id": "select.ustepper_s32_homing_direction", "option": direction.state},
            blocking=True,
        )
        await _settle(hass)

        homing_state = hass.states.get("sensor.ustepper_s32_homing_state")
        homing_result = hass.states.get("sensor.ustepper_s32_homing_result")
        assert homing_state is not None and homing_state.state in (
            "idle",
            "homing",
            "completed",
            "failed",
        )
        assert homing_result is not None

        # Actual homing motion is opt-in because the shaft moves to an end stop.
        if os.environ.get("USTEPPER_LIVE_HOMING"):
            await hass.services.async_call(
                DOMAIN, SERVICE_START_HOMING, {}, blocking=True
            )
            await _settle(hass, 0.5)
            await hass.services.async_call(
                DOMAIN, SERVICE_ABORT_HOMING, {}, blocking=True
            )
            await _settle(hass, 0.5)
            assert hass.states.get("sensor.ustepper_s32_homing_state").state in (
                "failed",
                "idle",
                "completed",
            )

    # Configuration number round-trip (restores the original limit).
    velocity = hass.states.get("number.ustepper_s32_max_velocity")
    assert velocity is not None
    original_velocity = float(velocity.state)
    await hass.services.async_call(
        "number",
        "set_value",
        {"entity_id": "number.ustepper_s32_max_velocity", "value": 400},
        blocking=True,
    )
    await _settle(hass)
    assert float(hass.states.get("number.ustepper_s32_max_velocity").state) == pytest.approx(400.0)
    await hass.services.async_call(
        "number",
        "set_value",
        {"entity_id": "number.ustepper_s32_max_velocity", "value": original_velocity},
        blocking=True,
    )
    await _settle(hass)
    assert float(hass.states.get("number.ustepper_s32_max_velocity").state) == pytest.approx(original_velocity)

    # Button path: Stop then Freewheel.
    await hass.services.async_call(
        "button", "press", {"entity_id": "button.ustepper_s32_stop"}, blocking=True
    )
    await _settle(hass, 0.4)
    await hass.services.async_call(
        "button", "press", {"entity_id": "button.ustepper_s32_freewheel"}, blocking=True
    )
    await _settle(hass)
    assert hass.states.get("binary_sensor.ustepper_s32_torque_outputs_enabled").state == "off"

    # Switch path: toggle RS485 bridge off and back on.
    await hass.services.async_call(
        "switch", "turn_off", {"entity_id": "switch.ustepper_s32_rs485_bridge"}, blocking=True
    )
    await _settle(hass)
    assert hass.states.get("switch.ustepper_s32_rs485_bridge").state == "off"
    await hass.services.async_call(
        "switch", "turn_on", {"entity_id": "switch.ustepper_s32_rs485_bridge"}, blocking=True
    )
    await _settle(hass)
    assert hass.states.get("switch.ustepper_s32_rs485_bridge").state == "on"

    # Service paths: configure_input and recording start/stop/delete.
    await hass.services.async_call(
        DOMAIN, SERVICE_CONFIGURE_INPUT, {"index": 0, "cfg": 0}, blocking=True
    )
    await hass.services.async_call(DOMAIN, SERVICE_START_RECORDING, {}, blocking=True)
    await asyncio.sleep(0.6)
    await hass.services.async_call(
        DOMAIN, SERVICE_STOP_RECORDING, {"name": "HA integration test"}, blocking=True
    )
    await _settle(hass)
    jobs = (await coordinator.client.async_get("/api/jobs")).get("jobs", [])
    matching = [j for j in jobs if j.get("name") == "HA integration test"]
    assert matching, "recording service did not create a job"
    for job in matching:
        await hass.services.async_call(
            DOMAIN, SERVICE_DELETE_JOB, {"job_id": job["id"]}, blocking=True
        )
    await _settle(hass)
    jobs = (await coordinator.client.async_get("/api/jobs")).get("jobs", [])
    assert not any(j.get("name") == "HA integration test" for j in jobs)

    await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.NOT_LOADED
