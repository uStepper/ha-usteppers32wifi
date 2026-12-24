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

from custom_components.ustepper_wifi.const import CONF_HOST, CONF_PASSWORD, DOMAIN

HOST = os.environ.get("USTEPPER_HOST", "192.168.4.1")
PASSWORD = os.environ.get("USTEPPER_PASSWORD", "")

pytestmark = pytest.mark.skipif(
    not os.environ.get("USTEPPER_LIVE_TEST"),
    reason="set USTEPPER_LIVE_TEST=1 to run against real hardware",
)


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

    # One harmless read-only round trip: fetch status via the service layer is
    # avoided here so the test never moves the motor.
    await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.NOT_LOADED
