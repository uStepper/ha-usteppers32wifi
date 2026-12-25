# uStepper S32 WiFi

Home Assistant integration for the **uStepper S32 WiFi Shield** running the
unified firmware 2.0.0:

- one ESP32-C3 firmware serves the browser GUI, the RS485 Modbus gateway and
  this integration
- talks to the shield's local REST API over WiFi (no separate smart-home firmware)
- works from automations with one-shot moves, mode changes, homing, tuning,
  inputs and replay services

**Firmware repository:**
[uStepper/uStepperS32WiFiShield](https://github.com/uStepper/uStepperS32WiFiShield)

**Firmware manual:**
[uStepper S32 WiFi Shield Manual](https://ustepper.com/docs/usteppers32wifi/html/index.html)

[![Open in Marketplace](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=uStepper&repository=ha-usteppers32wifi&category=integration)

> **Status:** 0.2.1. Requires the unified firmware 2.0.0 with the shield joined
> to the same 2.4 GHz home WiFi network as Home Assistant.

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
   Assistant reaches the shield over this network. The local hotspot remains a
   fallback. Note the shield's IP address or hostname
   (`ustepper-xxxxxx.local`).
5. On the S32, run a Modbus RTU sketch on Serial2 (D4/D5) at **500 kbaud**,
   slave ID 1. Use `ModbusSlaveCompliantPosition` from the updated uStepper S32
   library for Compliant, Direct torque, homing and replay. Keep the shaft free
   and stationary during reset for TORQUE calibration.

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
| `sensor` | Position, target position, torque, target error, velocities, coil current, limits, compliant feel, manual gains, link diagnostics, RS485 counters, homing state/result, enum sensors for loop mode/owner/stream/playback state |
| `binary_sensor` | Shield online, S32 link, extended profile, torque capable/ready, torque outputs enabled, homing capable/active, moving, stream/playback/recording active, torque fault, RS485 enabled, home WiFi connected, input D0/D1/D7/D8 active |
| `select` | **Loop mode**, **Motion mode**, **Brake mode**, **Homing direction** |
| `number` | Target angle (absolute move), max velocity/acceleration, **Run current**, stiffness, spring force limit, torque limit, yield band, manual Kp/Kd/Ki, homing velocity/threshold/timeout |
| `button` | Stop, Freewheel, Home, Abort homing, Zero position, Clear torque fault, Stop playback |
| `switch` | RS485 bridge enabled, input D0/D1/D7/D8 enabled |

### Modes

The select labels match the shield GUI, S32 register map and S32 examples.

| Select | Options |
|---|---|
| **Loop mode** (register 22) | Open loop `0`, Closed loop `1`, Compliant `2`, Direct torque `3` |
| **Motion mode** (register 17) | Absolute Angle `0`, Speed `1`, Relative Angle `3` |
| **Brake mode** (register 16) | Freewheel `0`, Cool brake `1`, Hard brake `2`, Compliant stop `3` |
| **Homing direction** | Counter-clockwise (CCW) `0`, Clockwise (CW) `1` |

- **Open loop** runs the step driver without encoder correction. **Closed loop**
  uses encoder position and speed control.
- **Compliant** and **Direct torque** require a calibrated TORQUE sketch
  (`ModbusSlaveCompliantPosition`). Their options are hidden when calibration
  is not ready.
- In **Compliant** and **Direct torque**, **Cool brake** and **Hard brake** are
  hidden because they are step-driver standstill modes. Only Freewheel and
  Compliant stop apply there.
- **Hard brake** uses the same current as **Run current**.
- **Stop** applies the currently selected **Brake mode**. **Freewheel** is a
  one-shot action that selects Freewheel and releases the outputs.
- **Motion mode** is not used in Direct torque and its select is unavailable
  there.
- **Home** runs the configured StallGuard homing sequence and then sets that
  position as 0°. From Compliant or Direct torque it temporarily uses Closed
  loop and restores the previous mode afterwards. Defaults are 40 RPM,
  threshold 4, direction CW and a 60 second timeout.

### Services

All services accept an optional `entry_id` when more than one shield is
configured.

| Service | Data | Purpose |
|---|---|---|
| `ustepper_wifi.move_relative` | `value` (degrees) | Relative move from the current position |
| `ustepper_wifi.move_absolute` | `value` (degrees) | Move to an absolute angle |
| `ustepper_wifi.start_homing` | - | Start the configured homing sequence |
| `ustepper_wifi.abort_homing` | - | Abort a running homing sequence |
| `ustepper_wifi.start_playback` | `job_id`, `speed` (0.25-2), `repeat` | Replay a stored recording |
| `ustepper_wifi.pause_playback` / `resume_playback` / `stop_playback` | - | Buffered replay control |
| `ustepper_wifi.start_recording` | - | Start a 20 Hz teach recording |
| `ustepper_wifi.stop_recording` | `name` | Stop and save the recording |
| `ustepper_wifi.delete_job` | `job_id` | Delete a stored recording |
| `ustepper_wifi.configure_input` | `index` (0-3), `cfg` | Write an input configuration word |

Example automation action:

```yaml
action:
  - service: ustepper_wifi.move_relative
    data:
      value: 90
```

### Command ownership and handover

The GUI, Home Assistant (REST) and an external RS485 master share one motor
without a permanent reservation:

- **Browser GUI:** A held speed lever/torque slider is a live stream; replay
  owns motion while playing. Releasing, hiding the tab or losing the WebSocket
  stops the stream. A mode change or move stops a running stream first.
- **Home Assistant / REST:** Manual one-shot commands (mode selects, target
  angle, moves, homing, replay, Stop/Freewheel) share the manual owner with the
  browser GUI and are last-writer-wins. If a browser stream is active, the
  shield stops it and sends a WebSocket `release` message so the browser drops
  its hold instead of retrying. Manual commands are refused while replay is
  active, homing is running or an RS485 lease is active; press **Stop** first.
  **Stop** from Home Assistant also stops a browser stream/replay and tells the
  browser to release.
- **RS485 master:** Reads always pass. Motion writes return exception `0x06`
  while the browser stream/replay, homing or an active manual command owns
  motion. Once accepted, a motion write takes a 1.5 s lease refreshed by each
  motion write and held while the shaft moves. GUI/Home Assistant manual
  commands wait while that lease/motion is active. Stop/hold is always accepted
  and clears ownership.
- **Local inputs/homing:** A Hold input stops the S32 immediately and clears
  browser/replay ownership. Homing owns the drive until it finishes or is
  aborted.
- **No automatic mirroring beyond status polling:** Every interface reads the
  actual S32/shield state back; a change in one appears in the others on the
  next status poll (2 seconds in Home Assistant, 20 Hz in the browser).

**Closed loop hold:** Switching from Compliant or Direct torque to Closed loop
re-initialises the S32 step driver with **Run current** applied to both run and
standstill (hold) current, and re-aligns position/target coordinates, so Closed
loop holds firmly and reports position/target in the same frame. If TORQUE boot
calibration failed, the integration shows **Torque capable** on, **Torque ready**
off and the **Calibration fault** code.

**Telemetry:** **Moving** follows real shaft displacement, significant filtered
velocity, active motion or a clearly non-zero compliant target error with dwell,
ignoring tiny compliant-hold corrections. **Velocity** is low-pass filtered with
a hysteresis zero band, so a compliant hold stays at 0 RPM and does not flicker
between Moving and Compliant.

### Notes and limits

- The integration uses the REST API (`http://<shield>/api/*`) and polls every
  2 seconds. It does not open a continuous 20 Hz stream, so automations use
  one-shot moves, modes, homing and Stop rather than competing with the GUI for
  live streaming ownership.
- The unified firmware has one motion owner at a time. While the browser
  streams a target or replays a job, an RS485 master receives exception `0x06`
  for motion writes. Stop and reads still pass. Configure inputs and motion
  limits on the shield's web page or with the entities/services here.
- **Stop**, **Home** and the input actions are **software functions**, not a
  certified emergency stop. Keep a hardwired safety-rated stop for unattended
  machinery, and keep the shaft free during S32 reset for TORQUE calibration.
- The shield serves plain HTTP on the local network. Use it on a trusted
  network and do not expose port 80 from the internet.

## Troubleshooting

| Problem | Try |
|---|---|
| Cannot connect during setup | Check the shield is on the same network/VLAN as Home Assistant, reach `http://<shield-ip>/api/info` in a browser, and check 2.4 GHz WiFi signal |
| Wrong password | Use the shield's admin/hotspot password (the one set during setup). If it was changed, Home Assistant will prompt to re-authenticate |
| Needs setup error | Complete first-time setup in the shield browser UI first |
| S32 link sensor is off | Check the S32 sketch runs Modbus RTU on Serial2 D4/D5 at 500 kbaud, ID 1, and the shield is seated on both headers |
| Torque ready is off or Compliant/Direct torque are missing | Check S32 TORQUE calibration. Keep the shaft free and stationary during reset, clear the fault and reset. A failed TORQUE boot shows Torque capable on, Torque ready off and the Calibration fault reason |
| Closed loop does not hold after leaving Compliant | Update the S32 sketch with uStepperS32 1.6.0 or later (restores step-driver run/hold current and coordinate alignment on loop switch), and check Run current |
| Homing is unavailable | Use the updated S32 profile 2 firmware with the homing capability bit and confirm the shield firmware is 2.0.0 or later |
| Homing times out or triggers too early | Adjust homing velocity and StallGuard threshold, then save the settings and try again |
| Entities are unavailable | Check the shield is still on WiFi and the integration loaded. Reload the integration from Devices & services |
| Values are stale | The shield polls the S32 at 20-50 Hz. The integration samples `/api/status` every 2 seconds |

## Compatibility

- Home Assistant 2024.6 or newer (tested against the unified firmware 2.0.0 API)
- uStepper S32 WiFi Shield unified firmware 2.0.0
- uStepper S32 library with extended profile 2 including homing support for
  homing, stream/replay/inputs. Older profile 2 sketches work without homing.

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
