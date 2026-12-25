# uStepper S32 WiFi - Quick Start

Your WiFi Shield is flashed with the unified firmware and you want to use it
from Home Assistant. You only need the shield on your home WiFi and this
integration.

**You need**

- A 2.4 GHz WiFi network shared by Home Assistant and the shield
- Home Assistant 2024.6 or newer with **Marketplace**
- A uStepper S32 with the updated Modbus RTU sketch on Serial2 at 500 kbaud,
  slave ID 1 (`ModbusSlaveCompliantPosition` for compliant control, direct
  torque and homing)
- The shield's admin password

> The shield is 2.4 GHz only. If your router uses separate names, use the
> 2.4 GHz one.

---

## 1. Put the shield on your home WiFi

Power the shield and join its hotspot `uStepper-XXXXXX`, open
`http://192.168.4.1`, log in, and under **Settings** add your 2.4 GHz home
network. The hotspot stays available as fallback.

Find the shield's IP address or hostname `ustepper-xxxxxx.local` on your
router. Open it in a browser to confirm the UI loads from your normal network.

## 2. Install the integration

1. Go to **Settings -> Marketplace**.
2. Select **Add from link** and enter:

   ```text
   https://github.com/uStepper/ha-usteppers32wifi
   ```

3. Choose **Integration** if asked, install **uStepper S32 WiFi**, and restart
   Home Assistant if prompted.

## 3. Add the shield

1. Open **Settings -> Devices & services -> Add integration**.
2. Choose **uStepper S32 WiFi**.
3. Enter the shield's IP address or hostname and the admin password.
4. Press **Submit**.

## 4. Check the entities

You should see one **uStepper S32 WiFi** device with:

- **Position**, **Target position**, **Torque**, **Spring force limit**,
  **Homing state** and other sensors
- **S32 link**, **Torque ready**, **Homing capable** and **Homing active**
  binary sensors
- selects for **Loop mode**, **Motion mode**, **Brake mode** and
  **Homing direction**
- buttons for **Stop**, **Freewheel**, **Home**, **Abort homing**,
  **Zero position** and **Clear torque fault**
- number controls for limits, tuning, target angle and homing settings

The mode labels match the shield web page and S32 register map:

- **Loop mode:** Open loop, Closed loop, Compliant, Direct torque
- **Motion mode:** Absolute Angle, Speed, Relative Angle
- **Brake mode:** Freewheel, Cool brake, Hard brake, Compliant stop

Try setting a target angle while **Loop mode** is Closed loop, then press
**Stop**. **Stop** uses the selected **Brake mode**. Hard brake uses the same
current as **Run current**. Keep the shaft free and stationary when resetting
the S32 with the compliant sketch.

A target, mode change, Stop or Freewheel from Home Assistant stops any speed or
torque control currently held in the browser; the browser then asks you to
press a control again. Stop replay in the browser or from Home Assistant before
changing loop mode or moving manually from another source.

## If something does not work

| Problem | Try |
|---|---|
| Cannot connect | Check the shield and Home Assistant are on the same network. Open `http://<shield-ip>/api/info` in a browser |
| Wrong password | Use the shield's admin password. If it changed, Home Assistant prompts you to re-authenticate |
| S32 link sensor is off | Check the S32 sketch, 500 kbaud on Serial2 D4/D5, slave ID 1, and shield seating |
| Compliant or Direct torque unavailable | Fix S32 TORQUE calibration. Keep the shaft free during reset, clear the fault and reset |
| Homing unavailable | Update the S32 sketch to the profile 2 firmware with homing support |
| No entities | Reload the integration or check the Home Assistant logs |

Need help? Open an issue:

```text
https://github.com/uStepper/ha-usteppers32wifi/issues
```
