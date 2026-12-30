# Hardware / 硬件边界

**Desktop mode** uses the mouse by default. The Keyboard switch also enables Ctrl + Alt + Space. Neither gesture requires keyboard remapping. If the hotkey is already registered by another program, exit the conflicting app and restart OrbitPad.

**桌面模式**默认使用鼠标，打开键盘总开关后还可用 Ctrl + Alt + 空格。两种方式均可直接使用，无需改键。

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

## USB VIA wizard

Experimental in 0.4.0. Only the separate KINE integration has physical validation. For a generic device, use a matching default-layout VIA definition and a standard USB VIA 12 or 13 endpoint. Close other VIA clients first. The wizard does not flash firmware. Unsupported layouts, ambiguous interfaces and special layer keys are blocked.

1. Drop the definition into Settings → VIA devices. Select the USB target, read the current map, then choose a layer. On large boards, select the macro region explicitly.
2. Pick a launch key and select tap, double tap or hold. The latter two replay a short tap when possible. Replay is a single keystroke, with no modifier or repeat emulation. Use a spare key. F13–F24 must be free of conflicting global shortcuts.
3. Review the changes before confirming. Only that layer is remapped. A keymap snapshot and declared encoder mappings are saved under the active data directory in devices/backups. The device stays remapped when OrbitPad exits. Restore on the original USB port before changing computers or reconfiguring. Do not delete devices/*.json. If power fails, reconnect and choose Restore. Unrelated changes block automatic restore.
4. On a three-key pad, tap + to move and Enter to choose. Hold + to change wheels or hold Enter to list them. On a numpad, use minus/plus to move, divide/multiply to change wheels and zero to list them. One device controls an open wheel. Application rules and actions are shared.
5. Run `python development/tests/simulate_via.py` to test eight pinned definitions using synthetic keymaps and a fake USB transport. This downloads JSON only and verifies SHA-256.

### 中文操作

目前仅专用 KINE 方案经过真机验证。通用向导支持标准 USB VIA 12 / 13。关闭其他 VIA 客户端，将与实物默认布局一致的设备定义拖入「设置 → VIA 设备」。选择 USB 目标并读取键位，选层后指定启动键和宏区。大键盘默认空选区。双击或长按模式会尽量补发单次短按，无法还原组合键和长按连发，建议选闲置键并避开系统 F13–F24 快捷键。

「预览并应用」确认后会改写所选层。键位和已声明旋钮的快照保存在数据目录的 devices/backups。退出程序不会自动还原。换电脑或重新配置前，请在原 USB 端口点「恢复原键位」，保留 devices 目录。意外断开后可重连恢复。若有其他改键，向导会停止以防误覆盖。

三键设备用启动键开关圆盘，+ 移动，Enter 确认。长按 + 换盘，长按 Enter 选盘。标准数字区可用减号和加号移动、除号和乘号换盘、0 选盘。设备独立分配按键，共用应用规则与动作库。
