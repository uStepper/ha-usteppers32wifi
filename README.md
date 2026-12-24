# uStepper S32 WiFi

Home Assistant integration for the **uStepper S32 WiFi Shield** running the
unified firmware 2.0.0:

- one ESP32-C3 firmware serves the browser GUI, the RS485 Modbus gateway and
  this integration
- talks to the shield's local REST API over WiFi (no ESPHome build needed)
- works from automations with one-shot moves, mode changes, tuning, inputs and
  replay services

**Firmware repository:**
[uStepper/uStepperS32WiFiShield](https://github.com/uStepper/uStepperS32WiFiShield)

**Firmware manual:**
[uStepper S32 WiFi Shield Manual](https://ustepper.com/docs/usteppers32wifi/html/index.html)

[![Open in Marketplace](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=uStepper&repository=ha-usteppers32wifi&category=integration)

> **Status:** 0.1.0. Requires the unified firmware 2.0.0 with the shield joined
> to the same 2.4 GHz home WiFi network as Home Assistant. The optional
> separate ESPHome build is not required by this integration.

---

## Start here

You need two things: the unified shield firmware and this integration.

### 1. Prepare the shield

1. Flash `uStepperWiFi-2.0.0-factory.bin` with
   `uStepperWiFiFlasher.exe` (or use the prebuilt file in the firmware repo).
2. Seat the shield on the uStepper S32 and power the stack.
3. Join the open setup hotspot `uStepper-XXXXXX`, open
   `http://192.168.4.1`, name the shield and set the admin password.
4. Under **Settings -> Device & WiFi**, add your **2.4 GHz home WiFi**. Home
   Assistant reaches the shield over this network; the local hotspot remains a
   fallback. Note the shield's IP address or hostname
   (`ustepper-xxxxxx.local`).
5. On the S32, run a Modbus RTU sketch on Serial2 (D4/D5) at **500 kbaud**,
   slave ID 1. Use `ModbusSlaveCompliantPosition` from the updated uStepper S32
   library for Spring/Force and replay; keep the shaft free and stationary
   during reset for TORQUE calibration.

### 2. Install this integration

1. Go to **Settings -> Marketplace** in Home Assistant.
2. Select **Add from link** and enter:

   ```text
   https://github.com/uStepper/ha-usteppers32wifi
   ```

3. Choose **Integration** if asked, install **uStepper S32 WiFi**, and restart
   Home Assistant if prompted.

### 3. Add the shield in Home Assistant

1. Open **Settings -> Devices & services -> Add integration** and choose
   **uStepper S32 WiFi**.
2. Enter the shield's IP address or hostname (for example
   `192.168.1.80` or `ustepper-f64df4.local`) and the admin password.
3. Select **Submit**. The device and entities appear under one shield device.

That is it. The integration logs in again automatically when the shield
reboots or updates (the session token is per boot).

---

## What you get

| Platform | Typical entities |
|---|---|
| `sensor` | Position, target angle, torque, target error, velocities, coil current, limits, spring feel, manual gains, link diagnostics, RS485 counters, enum sensors for loop mode/owner/stream/playback state |
| `binary_sensor` | Shield online, S32 link, extended profile, torque ready, torque outputs enabled, moving, stream/playback/recording active, torque fault, RS485 enabled, home WiFi connected, input D0/D1/D7/D8 active |
| `select` | **Mode**: Hold position, Spring to position, Turn continuously, Apply force, Turn freely |
| `number` | Target angle (absolute move), max velocity/acceleration, running current, stiffness, spring force limit, torque limit, yield band, manual Kp/Kd/Ki |
| `button` | Stop / Hold, Turn freely, Zero position, Clear torque fault, Stop playback |
| `switch` | RS485 bridge enabled, input D0/D1/D7/D8 enabled |

### Mode mapping

| Select option | S32 behaviour | API mode |
|---|---|---|
| Hold position | Closed loop, absolute angle | `hold` |
| Spring to position | Compliant position (TORQUE, outputs enabled) | `spring` |
| Turn continuously | Closed loop, speed | `speed` |
| Apply force | Direct torque (TORQUE, outputs enabled) | `force` |
| Turn freely | Freewheel / outputs released | `free` |

`Spring to position` and `Apply force` require a calibrated TORQUE sketch
(`ModbusSlaveCompliantPosition`).

### Services

All services accept an optional `entry_id` when more than one shield is
configured.

| Service | Data | Purpose |
|---|---|---|
| `ustepper_wifi.move_relative` | `value` (degrees) | Relative move from the current position |
| `ustepper_wifi.move_absolute` | `value` (degrees) | Move to an absolute angle |
| `ustepper_wifi.start_playback` | `job_id`, `speed` (0.25–2), `repeat` | Replay a stored recording |
| `ustepper_wifi.pause_playback` / `resume_playback` / `stop_playback` | — | Buffered replay control |
| `ustepper_wifi.start_recording` | — | Start a 20 Hz teach recording |
| `ustepper_wifi.stop_recording` | `name` | Stop and save the recording |
| `ustepper_wifi.delete_job` | `job_id` | Delete a stored recording |
| `ustepper_wifi.configure_input` | `index` (0–3), `cfg` | Write an input configuration word |

Example automation action:

```yaml
action:
  - service: ustepper_wifi.move_relative
    data:
      value: 90
```

### Notes and limits

- The integration uses the REST API (`http://<shield>/api/*`) and polls every
  2 seconds. It does not open a continuous 20 Hz stream, so automations use
  one-shot moves, modes and Stop/Hold rather than competing with the GUI for
  live streaming ownership.
- The unified firmware has one motion owner at a time. While the browser
  streams a target or replays a job, an RS485 master receives exception `0x06`
  for motion writes; Stop/Hold and reads still pass. Configure inputs and
  motion limits on the shield's web page or with the entities/services here.
- `Stop / Hold` and the input actions are **software safety functions**, not a
  certified emergency stop. Keep a hardwired safety-rated stop for unattended
  machinery, and keep the shaft free during S32 reset for TORQUE calibration.
- The shield serves plain HTTP on the local network. Use it on a trusted
  network and do not expose port 80 from the internet.
- For a Home Assistant-native ESPHome device instead, use the separate
  `ustepper.yaml` and prebuilt ESPHome image shipped with the firmware; do not
  run both on the same shield at once.

## Troubleshooting

| Problem | Try |
|---|---|
| Cannot connect during setup | Check the shield is on the same network/VLAN as Home Assistant, reach `http://<shield-ip>/api/info` in a browser, and check 2.4 GHz WiFi signal |
| Wrong password | Use the shield's admin/hotspot password (the one set during setup); if it was changed, Home Assistant will prompt to re-authenticate |
| Needs setup error | Complete first-time setup in the shield browser UI first |
| S32 link sensor is off | Check the S32 sketch runs Modbus RTU on Serial2 D4/D5 at 500 kbaud, ID 1, and the shield is seated on both headers |
| Torque ready is off / mode select rejects Spring or Force | Check S32 TORQUE calibration; keep the shaft free and stationary during reset, clear the fault and reset |
| Entities are unavailable | Check the shield is still on WiFi and the integration loaded; reload the integration from Devices & services |
| Values are stale | The shield polls the S32 at 20–50 Hz; the integration samples `/api/status` every 2 seconds |

## Compatibility

- Home Assistant 2024.6 or newer (tested against the unified firmware 2.0.0 API)
- uStepper S32 WiFi Shield unified firmware 2.0.0
- uStepper S32 library with extended profile 2 for stream/replay/inputs;
  profile 1 S32 sketches still work with reduced features

## Manual installation

Copy `custom_components/ustepper_wifi` into your Home Assistant
`custom_components` directory, restart Home Assistant, then add the integration
from Devices & services.

## Development

The live test suite uses the Home Assistant test harness and needs a reachable
shield with the admin password:

```powershell
$env:USTEPPER_LIVE_TEST = "1"
$env:USTEPPER_HOST = "192.168.4.1"
$env:USTEPPER_PASSWORD = "your-admin-password"
python -m pytest tests
```

Issue tracker:
<https://github.com/uStepper/ha-usteppers32wifi/issues>
