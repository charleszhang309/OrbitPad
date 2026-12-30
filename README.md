<div align="center">

# OrbitPad

**A shortcut wheel for the app in front of you.**

**English** · [Chinese edition](README.zh-CN.md)

[Windows releases](https://github.com/charleszhang309/OrbitPad/releases) · [Hardware guide](docs/hardware.md) · [Report a bug](https://github.com/charleszhang309/OrbitPad/issues/new) · [MIT](LICENSE)

![OrbitPad switching between Codex, browser and VS Code shortcuts](docs/images/v04-demo.en.gif)

</div>

Keep one gesture and change what it does. Open a tab in your browser, find a file in VS Code or pick a model in Codex. OrbitPad brings the right set of commands to your pointer. A mouse is enough. You can share the same wheels with an optional keyboard or macro pad.

> This guide covers **0.4.0** on Windows 10 and 11 x64. Check the version on the release page. For a build from this checkout, see [Run from source](#run-from-source). The animation shows the optional **release to run** gesture.

## Your first wheel

1. Download the Windows ZIP from [Releases](https://github.com/charleszhang309/OrbitPad/releases). Compare its SHA-256 with the published digest, extract the entire folder and start **OrbitPad.exe**. The build is unsigned.
2. On a new install, **Mouse** is on and **Keyboard** is off. The default trigger uses the **Forward** mouse button. To keep browser navigation or use a different button, go to **Settings → Mouse → Record input**. Try **Ctrl + middle button**. Click **Save & apply**.
3. Switch to Chrome or Edge. Hold the trigger for **400 ms** and release it. Click the top segment for a new tab. Open the wheel again and scroll to switch wheels. Right-click or press **Esc** to dismiss. Changing windows also closes the wheel.
4. Double-click the tray icon to return to the editor. In **Settings → General**, choose English or Simplified Chinese. First launch uses the Windows display language, with English as the fallback. Upgrades keep existing bindings.

## Design around your apps

![Wheel design with the app selector, live preview and action inspector](docs/images/v04-design.en.png)

Pick an **app** first, then choose or create one of its **wheels**. The Windows desktop, an idle session with a desktop shell and apps without a rule use the global wheel. File Explorer windows keep their own rules. An app can have up to six wheels. Link the same wheel to several apps for shared edits, or duplicate it for an independent copy.

- **Wheel design** — Click a segment to edit it. Drag to swap actions. Set its icon and color or open a subwheel. Choose 4, 6, 8, 10 or 12 segments.
- **Apps** — Map executables to wheels, change the order and set the default. Pause automatic switching in **Settings → General**.
- **Action library** — Find a built-in action, record a shortcut, insert text or open a local file, program or URL. Keep your own actions and prompts for reuse.
- **Custom macros** — Combine up to 50 steps. Inspect the plan before testing one step or the whole sequence. Use a blank document. Tests send real input after a countdown. Press **Esc** to stop.
- **Plug-ins** — Preview Office and Adobe shortcut packs, import a local preset or refresh the [catalog](https://github.com/charleszhang309/kine-bridge-plugins). App versions and keyboard layouts can change shortcut behavior.

Press **Ctrl + K** to search, then **Ctrl + S** to save. Other edits stay in a draft while you switch pages. The input switches and Windows startup setting take effect immediately.

![Reusable macros with a step list and editable details](docs/images/v04-macros.en.png)

## Choose a gesture

| In Settings → Mouse | Result |
| --- | --- |
| Hold, then release · default | Release to leave the wheel open. Click an action. Press the trigger again, right-click or press Esc to cancel. |
| Keep holding · require left-click | Aim while holding the trigger. Left-click to run. Release without clicking to cancel. |
| Keep holding · left-click off | Aim in any direction, even past the rim. Release to run once. Return to the center and release to cancel. |
| Double-click | Open with a double-click and choose with a left-click. |
| Scroll trigger | Use a modifier and one scroll or tilt step to open. Left-click to choose. |

![Light theme, mouse input recording and gesture options](docs/images/v04-mouse.en.png)

OrbitPad recognizes the two Windows side buttons, middle, right, left, vertical scrolling and horizontal tilt. Add **Ctrl**, **Shift** or **Alt** in any combination. Left-click and scroll triggers require a modifier. A binding takes over the matching input on **all mice** that report it, including single taps on a bound side button. Proprietary buttons need to emit a supported Windows input. In **Settings → Scrolling**, choose wheel switching, action selection or off, and reverse the direction if needed.

## Optional keyboard and pad

Turn on **Keyboard** for **Ctrl + Alt + Space** and the **Key layout** tab in the right panel. The main editor still opens on the wheel. Mapped pads support direct macros and normal number entry. The optional Codex assistant layer can use a tap for the original command, a hold for a temporary layer and a double tap to lock. Built-in prompt insertion checks for an empty, accessible composer and does not submit. That check only covers supported prompt actions. Review macros, pasted text and app shortcuts separately.

A USB NOVA KINE with dedicated mappings has been tested. Tap and **release Fn** before pressing **Print** to list wheels. Holding both can trigger a firmware reset. Scroll Lock and Pause switch wheels while open. See the [hardware guide](docs/hardware.md) before changing a layout.

**Settings → VIA devices** reads a matching VIA definition and previews a mapping, including layouts without a dial. Importing a definition does not flash firmware. Applying a real map is a separate, confirmed operation that can persist on the device. Keep the keymap backup. Generic VIA layouts have simulator coverage. Bluetooth and 2.4 GHz remain unverified.

## Data and updates

- **Settings → General** exports or restores settings. A backup may contain local paths, macros and prompts in plain text. Keep it private. Only restore trusted files. Device mappings have separate backups.
- The Windows ZIP uses `%LOCALAPPDATA%\OrbitPad\data\pad.json`. Older KINE installations may use `%LOCALAPPDATA%\KINEBridge03\data`. The first save of a pre-0.4 configuration creates a backup in `data\backups`.
- **About & updates** checks GitHub for a newer stable build and verifies the download digest before restart. The checksum checks integrity. Verify the source of the release separately.
- OrbitPad uses local Windows input hooks and sends actions to the foreground app. GitHub requests for updates and presets are optional. Actions that open sites or use third-party apps follow those apps’ policies. The ZIP requires no OrbitPad account and installs no Codex hook.

## Run from source

Use PowerShell and Python 3.12 with Tk on Windows. Exit any running copy from the tray first. Start in a writable checkout.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r development/source/requirements.txt
.\.venv\Scripts\python.exe development/source/pad_center.py --edit
```

Source settings live in `development/data`. See [Contributing](CONTRIBUTING.md) for tests, packaging and demo rendering. To suggest a preset, [open an issue](https://github.com/charleszhang309/OrbitPad/issues/new) with the app version, keyboard layout and three shortcuts you use most.

OrbitPad is an independent [MIT-licensed project](LICENSE). [Third-party notices](docs/third-party.md) apply to bundled components.
