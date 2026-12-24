"""Live integration test against a real uStepper S32 WiFi Shield.

Requires a reachable shield on the home network and its admin password:

    USTEPPER_LIVE_TEST=1
    USTEPPER_HOST=192.168.1.80
    USTEPPER_PASSWORD=...
"""

from __future__ import annotations

import asyncio
import os

import pytest
from homeassistant import config_entries
from homeassistant.config_entries import ConfigEntryState

from custom_components.ustepper_wifi.const import (
    CONF_HOST,
    CONF_PASSWORD,
    DOMAIN,
    SERVICE_CONFIGURE_INPUT,
    SERVICE_DELETE_JOB,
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
    assert len(sensor_ids) >= 20
    assert len(binary_ids) >= 8
    assert len(select_ids) == 1
    assert len(number_ids) >= 10
    assert len(button_ids) >= 4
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

    # Safe control path: mode select -> Turn freely, then button -> Turn freely.
    await hass.services.async_call(
        "select",
        "select_option",
        {"entity_id": "select.ustepper_s32_mode", "option": "Turn freely"},
        blocking=True,
    )
    await _settle(hass)
    outputs = hass.states.get("binary_sensor.ustepper_s32_torque_outputs_enabled")
    assert outputs is not None and outputs.state == "off"
    if api_status["motion"]["torqueReady"]:
        # In TORQUE mode freewheel is distinguishable from Hold/Spring.
        mode = hass.states.get("select.ustepper_s32_mode")
        assert mode is not None and mode.state == "Turn freely"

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

    # Button path: Stop / Hold then Turn freely.
    await hass.services.async_call(
        "button", "press", {"entity_id": "button.ustepper_s32_stop_hold"}, blocking=True
    )
    await _settle(hass, 0.4)
    await hass.services.async_call(
        "button", "press", {"entity_id": "button.ustepper_s32_turn_freely"}, blocking=True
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
