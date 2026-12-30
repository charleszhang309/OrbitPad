# Hardware / 硬件边界

**Desktop mode** works with the global hotkey, mouse and Esc. No keyboard modification required. If the hotkey is already registered by another program, exit the conflicting app and restart OrbitPad.

**Dedicated pad mode** targets Windows USB Raw Input for VID 36B0, PID 3124, keyboard interfaces MI_00 and MI_02 collection 04. Two identical devices may both match. The following assignments describe the tested setup. They are not written by the app.

| Control | Key code | Result |
| --- | --- | --- |
| Fn tap | F13 | Open or dismiss |
| 1 2 3 4 5 6 7 8 9 | F14 F15 F16 F17 F18 F21 F22 F23 F24 | Numeric input or app-specific actions |
| Wheel up / down | F19 / F20 | Select while open, otherwise volume or assigned actions |
| Scroll / Pause / Print | Original keys | Previous / next / picker while the wheel has focus |

Tap and **release Fn** before Print. Avoid holding Fn while pressing Print because firmware shortcuts can reset the keyboard. When the wheel has focus, the temporary Windows hook can also capture those three special keys on a second keyboard. Your system keyboard’s own volume buttons are separate.

Back up both base layers and the encoder in the manufacturer’s editor before changing assignments. Preserve the original Fn hold behavior. A mapped pad sends function keys when the application is closed or used on a different computer. Restore the backup with your device editor to recover stock behavior. Do not guess layer numbers on a different device.

## Optional developer integrations

- The Windows package does not install Codex hooks. The status adapter is available as source in development/source/kine_event.py and kine_service.py. It requires a separately provisioned service, a matching board, known LED baseline and explicit ORBITPAD_LED_DEVICE. It is inactive by default. Mock tests do not establish compatibility with another board.
- The experimental Lightroom Classic plug-in is source-only. Its Lua simulator uses synthetic data. Real photo adjustment has not been fully verified.
- VIA JSON import previews layouts and bindings. No general hardware compatibility is claimed. USB was tested on a single LK-KINE. Bluetooth and 2.4 GHz remain unverified.
