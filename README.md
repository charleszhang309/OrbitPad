<div align="center">

# OrbitPad

**App-aware radial menus for Windows and macOS (preview).**

**English** · [Chinese edition](README.zh-CN.md)

[Downloads](#downloads) · [Windows demo](#windows-quick-start) · [macOS demo](#macos-quick-start) · [Hardware guide](docs/hardware.md) · [Report a bug](https://github.com/charleszhang309/OrbitPad/issues/new) · [MIT](LICENSE)

</div>

Hold a mouse button to bring commands to your pointer. Open a tab in your browser, then use the same gesture to select all in a text editor. Give each app its own wheels and scroll between them. All you need is a mouse.

## Downloads

| Platform | Requirements | Download and install |
| --- | --- | --- |
| Windows 0.4.1 stable | Windows 10 or 11, x64 | [ZIP and checksum](https://github.com/charleszhang309/OrbitPad/releases/tag/v0.4.1) · [Quick start](#windows-quick-start) |
| macOS 0.4.1 Preview · 410 | macOS 14 or later, Apple silicon | [Download DMG](https://raw.githubusercontent.com/charleszhang309/OrbitPad/80d99a5d8e46aa847b1ecf4ca9f3b84306ae005b/macos/downloads/OrbitPad-0.4.1-macOS-preview-arm64.dmg) · [SHA-256](https://raw.githubusercontent.com/charleszhang309/OrbitPad/80d99a5d8e46aa847b1ecf4ca9f3b84306ae005b/macos/downloads/OrbitPad-0.4.1-macOS-preview-arm64.dmg.sha256) · [Quick start](#macos-quick-start) |

On either platform, hold the **Forward** mouse button for **400 ms**, release it and left-click an action. Both demos below use the optional **release to run** gesture. Aim past the rim to select by direction, or return to the center and release to cancel.

## What's new

**Windows 0.4.1**

- Mouse gestures now show centered icons without key badges. Keyboard shortcuts keep the badges.
- Keep segment counts and colors when importing wheels with long names.
- Import a wheel again even when its shortened name ends at a space.

**macOS 0.4.1 Preview · 410**

- Choose from four ChatGPT and Codex wheels. Insert text at the cursor or dictate on device without sending the draft.
- Short clicks and cancelled gestures no longer trigger unintended actions. [See what has been tested](https://github.com/charleszhang309/OrbitPad/blob/0391cf5a01c97b969b6b5b97ad2a4a0222fb6315/macos/docs/STATUS.md).

## Compare platforms

| Feature | Windows stable | macOS preview |
| --- | --- | --- |
| Wheels and macros | App switching, segment editing and custom macros | App switching, segment editing and custom macros |
| ChatGPT and Codex | Dedicated wheels, AI key layer and empty-draft checks | Four optional wheels, cursor insertion and on-device dictation |
| Keyboard | Ctrl + Alt + Space, optional macro pad and VIA setup | ⌃⌥Space. Dedicated pads and VIA are not connected yet. |
| Updates | Check in About & updates | Check and verify downloads, install manually |

## macOS quick start

![Switch wheels in Safari, release to open a tab, then select Commands in ChatGPT](https://raw.githubusercontent.com/charleszhang309/OrbitPad/0391cf5a01c97b969b6b5b97ad2a4a0222fb6315/macos/docs/images/macos-demo.en.gif)

In this earlier preview demo, scroll between wheels in Safari and release at the top to open a tab. Switch to ChatGPT, open the wheel again and release on the right to open Commands. [14-second video](https://raw.githubusercontent.com/charleszhang309/OrbitPad/0391cf5a01c97b969b6b5b97ad2a4a0222fb6315/macos/docs/images/macos-demo.en.mp4) · [Add the ChatGPT preset (Chinese)](https://github.com/charleszhang309/OrbitPad/blob/0391cf5a01c97b969b6b5b97ad2a4a0222fb6315/macos/README.md#chatgpt--codex--build-410)

1. In your download folder, run `shasum -a 256 OrbitPad-0.4.1-macOS-preview-arm64.dmg` and compare the result with the checksum above. Build 410 is self-signed, without Developer ID or Apple notarization. macOS may block it. You can also [build from source](https://github.com/charleszhang309/OrbitPad/blob/0391cf5a01c97b969b6b5b97ad2a4a0222fb6315/macos/README.md#构建和测试).
2. If upgrading, back up settings, quit OrbitPad and keep the previous app. Open the DMG, drag **OrbitPad.app** to **Applications**, eject the disk image and launch the app from Applications. Click the four bars in the menu bar to open the editor. Try the practice mode in the wheel designer first. It sends no actions to other apps.
3. Check permissions in general settings. For global gestures, grant Accessibility or Input Monitoring when prompted. Switch to Safari, hold the **Forward** mouse button for **400 ms**, release it and click an action. Press **Esc** to cancel.
4. Try a Finder folder and TextEdit to see the wheel change. Record another trigger in mouse settings if needed. Use **⌘K** to search and **⌘S** to save.

**Set up ChatGPT and Codex.** In app management, select ChatGPT / Codex. Choose the main, editing, project navigation or AI assistant wheels, add them and save. Both views share one rule. Web chats use the browser rule.

**Prompts and dictation.** Check the focused field first. Search boxes can also receive text. Mac preserves existing text and inserts at the cursor or the end of a selection without sending. On-device dictation is off by default. Bind a trigger in Settings → Keyboard and grant microphone and speech recognition access. Hold until listening starts, speak, then release to transcribe. Press Esc to cancel.

**Share a wheel.** Mac can import compatible parts of Windows 0.4 settings. Single-wheel exchange supports 35 common actions. Windows program paths, private macros and hardware mappings stay local. Keep separate backups.

**Preview limits.** Apple silicon only. Some actions, switching chats within a window, multiple displays and sustained load still need testing. [Test coverage (Chinese)](https://github.com/charleszhang309/OrbitPad/blob/0391cf5a01c97b969b6b5b97ad2a4a0222fb6315/macos/docs/ACCEPTANCE.md) · [Build 403 fallback](https://github.com/charleszhang309/OrbitPad/blob/0391cf5a01c97b969b6b5b97ad2a4a0222fb6315/macos/README.md#历史下载--build-403)

![Editing the Safari wheel in the Mac control center](https://raw.githubusercontent.com/charleszhang309/OrbitPad/0391cf5a01c97b969b6b5b97ad2a4a0222fb6315/macos/docs/images/macos-design.en.png)

<details>
<summary>More Mac screenshots: mouse, apps, macros, ChatGPT and themes</summary>

| Mouse settings | App rules |
| --- | --- |
| ![Forward button and release to run](https://raw.githubusercontent.com/charleszhang309/OrbitPad/0391cf5a01c97b969b6b5b97ad2a4a0222fb6315/macos/docs/images/macos-mouse.en.png) | ![Three wheels linked to Safari](https://raw.githubusercontent.com/charleszhang309/OrbitPad/0391cf5a01c97b969b6b5b97ad2a4a0222fb6315/macos/docs/images/macos-apps.en.png) |
| **Custom macros** | **ChatGPT** |
| ![Copy and find macro](https://raw.githubusercontent.com/charleszhang309/OrbitPad/0391cf5a01c97b969b6b5b97ad2a4a0222fb6315/macos/docs/images/macos-macros.en.png) | ![Commands segment](https://raw.githubusercontent.com/charleszhang309/OrbitPad/0391cf5a01c97b969b6b5b97ad2a4a0222fb6315/macos/docs/images/macos-chatgpt.en.png) |
| **Light theme** | **Dark theme** |
| ![Light appearance](https://raw.githubusercontent.com/charleszhang309/OrbitPad/0391cf5a01c97b969b6b5b97ad2a4a0222fb6315/macos/docs/images/macos-light.en.png) | ![Dark appearance](https://raw.githubusercontent.com/charleszhang309/OrbitPad/0391cf5a01c97b969b6b5b97ad2a4a0222fb6315/macos/docs/images/macos-dark.en.png) |

</details>

[Mac source](https://github.com/charleszhang309/OrbitPad/tree/0391cf5a01c97b969b6b5b97ad2a4a0222fb6315/macos) · [Setup and build guide (Chinese)](https://github.com/charleszhang309/OrbitPad/blob/0391cf5a01c97b969b6b5b97ad2a4a0222fb6315/macos/README.md) · [Test results and limitations (English summary)](https://github.com/charleszhang309/OrbitPad/blob/0391cf5a01c97b969b6b5b97ad2a4a0222fb6315/macos/docs/STATUS.md)

## Windows quick start

![OrbitPad switching between Codex, browser and VS Code shortcuts](docs/images/v04-demo.en.gif)

The screenshots, shortcuts and hardware instructions below cover Windows.

1. Download the Windows ZIP from [Releases](https://github.com/charleszhang309/OrbitPad/releases/tag/v0.4.1). Compare its SHA-256 with the published digest, extract the entire folder and start **OrbitPad.exe**. The build is unsigned.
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
