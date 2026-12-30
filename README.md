<div align="center">

# OrbitPad

**A Windows shortcut wheel that changes with the active app.**

**English** · [Chinese edition](README.zh-CN.md)

[Download for Windows x64](https://github.com/charleszhang309/OrbitPad/releases/latest/download/OrbitPad-windows-x64.zip) · [Release notes](https://github.com/charleszhang309/OrbitPad/releases/latest) · [Report a bug](https://github.com/charleszhang309/OrbitPad/issues/new) · [MIT license](LICENSE)

![OrbitPad switches between chat, editing and project navigation wheels](docs/images/demo.gif)

</div>

Open a new browser tab, jump to a file in VS Code, or copy a project link in Codex. Press **Ctrl + Alt + Space** in each app to open its shortcut wheel. An ordinary keyboard and mouse are enough.

> The Windows interface is currently in Simplified Chinese. The animation uses translated labels. The numbered guide below follows the sidebar from top to bottom.

## Try your first shortcut

1. Download the [latest ZIP](https://github.com/charleszhang309/OrbitPad/releases/latest) for Windows 10 or 11 x64. The build is unsigned. Compare the ZIP’s SHA-256 with the release notes, then extract the entire folder.
2. Run **OrbitPad.exe**. Close the control center and switch to Chrome or Edge. OrbitPad stays in the system tray.
3. Press and release **Ctrl + Alt + Space**. Click the top segment to open a tab. To try the scroll gesture, open the wheel again, scroll to highlight an action, then click the center to confirm.
4. Right-click inside the wheel to cycle through the app’s wheels. Press **Esc** to dismiss. Switching windows also closes the wheel.

If the wheel does not appear, check whether another program has registered the same hotkey. Exit that program and restart OrbitPad.

## Set up your workspace

Double-click the tray icon to open the control center. Changes stay in a draft until you click the blue **Save and Apply** button at the bottom right.

| Sidebar | What you can do |
| --- | --- |
| 1 · [Key assignments](docs/images/editor.png) | Click a segment to assign a shortcut. The [macro editor](docs/images/keypad.png) supports up to six steps with individual delays. |
| 2 · My wheels | Select an executable and create or duplicate a wheel. Each app can have up to six. |
| 3 · App rules | Set the default wheel and switch the keypad between numeric and macro modes per app. |
| 4 · [Preset store](docs/images/store.png) | Preview and install Office or Adobe shortcut packs. Check shortcuts against your app version and keyboard layout. |
| 5 · [Preferences](docs/images/settings.png) | Choose 4, 6 or 8 segments, adjust size and opacity, or enter an accent color such as `#80D5FF`. |
| 6 · Dial settings | Assign up and down actions per app. The mapped KINE dial controls volume by default when the wheel is closed. |
| 7 · VIA devices | Import a VIA layout and simulate bindings without writing to the keyboard. |
| 8 · [About and updates](docs/images/about.png) | Read release notes, check for updates, or send feedback. |

Codex and ChatGPT share three wheels for chat controls, editing and project navigation. Some actions require a Codex workspace. Try macros in a blank document first.

## Using a NOVA KINE

Dedicated controls have been tested on a USB LK-KINE with custom key assignments. The stock Fn key and volume dial need separate key codes. Back up your layout and read the [hardware guide](docs/hardware.md) before remapping. OrbitPad does not flash firmware or write key assignments.

Tap and release **Fn** to open the wheel. Use **Scroll** and **Pause** to switch wheels, or press **Print** to choose from a list. **Release Fn before pressing Print** because the firmware combination can reset the keyboard. Bluetooth, 2.4 GHz and other pads remain unverified.

## Updates, privacy and recovery

- Select **One-click update** in the last sidebar section. OrbitPad checks the latest stable GitHub release, verifies the ZIP’s SHA-256 and asks before saving and restarting. A checksum does not authenticate the publisher.
- Packaged builds store settings in `%LOCALAPPDATA%\OrbitPad\data\pad.json`. To return to the original build, exit from the tray, back up the data folder, rename `active-version` if present, then launch the original executable.
- OrbitPad uses Windows Raw Input and sends shortcuts to the foreground window. The online [preset catalog](https://github.com/charleszhang309/kine-bridge-plugins) and update checker contact GitHub on request. No account or AI service is required.

## Run from source

Use Python 3.12 with Tk and PowerShell on Windows. Exit any running copy from the tray first. Run these commands in a writable checkout.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r development/source/requirements.txt
.\.venv\Scripts\python.exe development/source/pad_center.py --edit
```

Source builds store settings in `development/data`. To run the test suite and build the Windows ZIP, exit OrbitPad and run the following commands from the project root.

```powershell
$env:Path = "$PWD\.venv\Scripts;$env:Path"
New-Item -ItemType Directory simulation -Force | Out-Null
python -m unittest discover -s development/tests -p "test_*.py" -v
python -m pip install pyinstaller==6.22.3
.\build.ps1
```

The ZIP appears in `dist`. See the [contribution guide](CONTRIBUTING.md) or [suggest a preset](https://github.com/charleszhang309/OrbitPad/issues/new) with the app version, keyboard layout and three shortcuts you use most.

OrbitPad is an independent project released under the [MIT license](LICENSE). Product names belong to their respective owners.
