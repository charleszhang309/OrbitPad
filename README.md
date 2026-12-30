<div align="center">

# OrbitPad

**A radial shortcut menu for Windows that changes with your active app.**

[Download for Windows x64](https://github.com/charleszhang309/OrbitPad/releases/latest/download/OrbitPad-windows-x64.zip) · [简体中文](README.zh-CN.md) · [Report a bug](https://github.com/charleszhang309/OrbitPad/issues/new) · [MIT](LICENSE)

![OrbitPad cycling through Codex, editing and navigation actions](docs/images/demo.gif)

</div>

## Try it in a minute

1. Download the [Windows build](https://github.com/charleszhang309/OrbitPad/releases/latest), extract the **whole folder** and open **OrbitPad.exe**. The build is unsigned. Compare its SHA-256 with the release notes before running.
2. Close the configuration window and focus an app such as your browser. OrbitPad stays in the system tray. The current UI is in Simplified Chinese.
3. Press **Ctrl + Alt + Space** and release. Click a segment to run its shortcut. Scroll to highlight, click the center to confirm, right-click to change wheels, or press **Esc** to dismiss.

You can try the wheel with an ordinary mouse and keyboard. There is no account setup. The animation above uses the app’s real renderer with sample selections.

## One gesture, different shortcuts

| Focus | What to try |
| --- | --- |
| Browser | Open a tab, go back, change zoom, or focus the address bar. |
| VS Code | Switch files, open search, or toggle the terminal. |
| Codex desktop | Cycle between chat controls, text editing and project navigation. |
| Word, PowerPoint, Excel | Install the Office preset from **插件商店** and adapt it to your version. |

![Visual wheel editor with a selected action and its shortcut](docs/images/editor.png)

**Build a wheel for your workflow.** Open **我的圆盘**, select an executable, then create or duplicate a wheel. Set up to six per app. Edit a segment in **键位设计 → 圆盘动作**. Choose **保存并应用** to save the draft.

| Keypad and macros | Appearance and accent |
| --- | --- |
| ![Keypad editor](docs/images/keypad.png) | ![Live preview and color picker](docs/images/settings.png) |

<details>
<summary>Browse optional Adobe and Office presets</summary>

![The preset store](docs/images/store.png)

</details>

## Using a NOVA KINE

The hardware integration has been exercised on a **USB LK-KINE** with special key assignments. Stock Fn and volume events do not automatically become dedicated controls. Read the [key map and compatibility notes](docs/hardware.md) before changing anything. The Windows app does not flash firmware or remap the keyboard. VIA JSON import is a layout simulator. Wireless modes and other pads have not been verified.

## Updates and privacy

Open **关于与更新 → 一键更新** for the latest stable build. OrbitPad checks GitHub’s release metadata (with a published manifest fallback) and the ZIP’s SHA-256, then offers to save and restart. Older builds are kept. Integrity checking is not a publisher signature.

![About, release notes and GitHub links](docs/images/about.png)

- Settings are local. Packaged builds use `%LOCALAPPDATA%\OrbitPad\data`. Back up `pad.json` before major changes.
- The wheel uses Windows Raw Input and sends shortcuts to the foreground window. It cancels on focus loss. Check the target app and its shortcut assignments before using macros.
- The online [preset catalog](https://github.com/charleszhang309/kine-bridge-plugins) and update check contact GitHub when requested. Presets contain JSON shortcut definitions. No Codex account, model call or light service is needed.

## Build and contribute

Windows 10/11 x64, Python 3.12 with Tk, PowerShell. Run from a writable checkout.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r development/source/requirements.txt
.\.venv\Scripts\python.exe development/source/pad_center.py --edit
```

Exit OrbitPad from the tray before testing another copy. Source runs keep their draft in `development/data`. See [testing and packaging](CONTRIBUTING.md). Optional integration source is documented in [hardware notes](docs/hardware.md).

**Which three shortcuts do you reach for every day?** [Suggest an app preset](https://github.com/charleszhang309/OrbitPad/issues/new?title=Preset%20request%3A%20) with the app name, version, keyboard layout and expected actions.

Independent project. Product names belong to their respective owners. Source released under the [MIT License](LICENSE).
