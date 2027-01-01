<div align="center">

# OrbitPad

**App-aware radial menus for Windows and macOS.**

**English** · [Chinese edition](README.zh-CN.md)

[Downloads](#downloads) · [Windows demo](#windows-quick-start) · [macOS demo](#macos-quick-start) · [Hardware guide](docs/hardware.md) · [Report a bug](https://github.com/charleszhang309/OrbitPad/issues/new) · [MIT](LICENSE)

</div>

Hold a mouse button to bring commands to your pointer. Open a tab in your browser, then use the same gesture to select all in a text editor. Give each app its own wheels and scroll between them. All you need is a mouse.

## Downloads

| Platform | Requirements | Download and install |
| --- | --- | --- |
| Windows 0.8.0 stable | Windows 10 or 11, x64 | [Download ZIP](https://github.com/charleszhang309/OrbitPad/releases/download/v0.8.0/OrbitPad-windows-x64.zip) · [SHA-256](https://github.com/charleszhang309/OrbitPad/releases/download/v0.8.0/OrbitPad-windows-x64.zip.sha256) · [Release notes](https://github.com/charleszhang309/OrbitPad/releases/tag/v0.8.0) · [Quick start](#windows-quick-start) |
| macOS 0.7.0 stable · 510 | macOS 14 or later, Apple silicon | [Download DMG](https://github.com/charleszhang309/OrbitPad/releases/download/macos-v0.7.0/OrbitPad-0.7.0-macos-arm64.dmg) · [SHA-256](https://github.com/charleszhang309/OrbitPad/releases/download/macos-v0.7.0/OrbitPad-0.7.0-macos-arm64.dmg.sha256) · [Quick start](#macos-quick-start) |

On either platform, hold the **Forward** mouse button for **400 ms**, release it and left-click an action. Both demos below use the optional **release to run** gesture. Aim past the rim to select by direction, or return to the center and release to cancel.

[Changelog](CHANGELOG.md) · [All releases](https://github.com/charleszhang309/OrbitPad/releases)

## What can you do with OrbitPad?

Put everyday commands around your pointer and choose one by direction. Start with a global wheel, then give the apps you use most their own actions.

| When you’re… | Try putting these on a wheel |
| --- | --- |
| Browsing the web | Switch tabs, reopen a closed tab or zoom the page |
| Editing a document | Copy, paste plain text, find or undo |
| Working in Excel | Switch sheets, run AutoSum or filter rows |
| Repeating a task | Combine shortcuts into a macro and assign it to one segment |

Keep related actions in the same place across apps. For example, point right to go forward and left to go back. If an app has several wheels, scroll while the menu is open to switch between them. Pause shortcuts from the Windows tray or the macOS menu bar.

## Windows wheel guide

### See through the wheel

Open **Settings → Appearance** and choose Midnight, Graphite, Dusk or Lagoon. Drag **Background transparency** to preview the result. Try 40% to keep a spreadsheet in view. Even at 100%, labels, icons and the selected segment remain visible. Use **Overall opacity** to fade the entire wheel, including its labels.

![Live preview of the Lagoon wheel with 42% background transparency](docs/images/v07-appearance.en.png)

Choose **Save & apply**. Near a screen edge, the compact wheel can shrink to fit while keeping each action in its usual direction. Open it again near the center to restore your preferred size. Turn on **Reduce motion** to skip fades.

### Start with a template

In Wheel design, select the app that should use the wheel, then open **⋯ → Template gallery**. Nine templates work offline. **Refresh from GitHub** adds 12 Office and Adobe templates to browse. Search for Excel and check AutoSum and Filter before choosing **Install in draft → Save & apply**. If the name is taken, the new wheel becomes Excel 2.

![Excel template with shortcuts and hidden assignments](docs/images/v06-gallery.en.png)

### See what you’re sharing

Drop one wheel JSON file onto the editor to inspect its actions, including hidden slots. Unknown built-in actions keep their labels and stay disabled. A failed import leaves your draft intact. **Share sanitized copy** keeps visible shared actions and colors, uses standard labels and strips custom icons and extensions. Keep full profile backups private.

![Previewing a browser wheel with shared actions](docs/images/v06-preview.en.png)

### Adjust the appearance

In **Settings → Appearance**, choose a size, accent color and overall opacity. Try 85% to see the content underneath. Text and icons fade along with the wheel. Check the preview before saving.

### Switch wheels by window or website

On Windows, go to **Apps → Windows & sites**. Click **Identify window**, switch to your target within three seconds and return to preview the default wheel. Select a short, stable part of the title for your rule. Choose **Save & apply** to activate changes.

Fixed mouse bindings take priority. Otherwise, with app switching on, OrbitPad checks sites, windows, apps and the global default in that order. Within a group, the first match wins. Rules change the starting wheel for both inputs and leave direct macros and numeric mode alone.

**Site matching** is off by default. When enabled, a matching browser rule or a manual preview can read the visible address bar locally and extract the domain. If the address bar has focus or the lookup fails, OrbitPad falls back to window and app rules. It keeps no browsing history. Conditions you save are part of your private profile and backups.

Under **Apps → Windows & sites → Site wheels**, select your presets, enable site matching and save. Edit them under Chrome or Edge in Wheel design. ChatGPT Web offers chat search and reasoning effort. On GitHub, use the file finder in a repository or the permalink shortcut on a file. On Bilibili, click the player before using playback controls. GitHub and Bilibili shortcuts need page focus outside text fields. Browser shortcuts may take precedence if the site has disabled or changed its bindings.

## Compare platforms

| Feature | Windows stable | macOS stable |
| --- | --- | --- |
| Wheels and macros | App switching, segment editing and custom macros | App switching, segment editing and custom macros |
| Window and site rules | Window title or class, optional Chrome and Edge domains | Window title or type, optional Safari, Chrome and Edge domains |
| Scroll adjusters | Mouse wheel or compatible keypad dial | Discrete mouse wheel. Trackpad and momentum scrolling pass through. |
| Text tools | Selection, clipboard, dynamic prompts and local preview | Not available yet |
| ChatGPT and Codex | Dedicated wheels, AI key layer and empty-draft checks | Four optional wheels, cursor insertion and on-device dictation |
| Keyboard | Ctrl + Alt + Space, optional macro pad and VIA setup | ⌃⌥Space. Dedicated pads and VIA are not connected yet. |
| Updates | Check in About & updates | Choose Stable, verify the DMG and install manually |

## macOS quick start

![Switch wheels in Safari, release to open a tab, then select Commands in ChatGPT](https://raw.githubusercontent.com/charleszhang309/OrbitPad/4aa7d681e2e941fc5cf382d8342139067965694c/macos/docs/images/macos-demo.en.gif)

In this earlier preview demo, scroll between wheels in Safari and release at the top to open a tab. Switch to ChatGPT, open the wheel again and release on the right to open Commands. [14-second video](https://raw.githubusercontent.com/charleszhang309/OrbitPad/4aa7d681e2e941fc5cf382d8342139067965694c/macos/docs/images/macos-demo.en.mp4)

**Upgrading from an earlier preview?** In **About & Updates**, select **Stable**, check for updates and download the verified DMG. Install the DMG manually. [Update and recovery guide (Chinese)](https://github.com/charleszhang309/OrbitPad/blob/b2eabe668d3c7ceec0f9d213ce558589d78adb33/macos/docs/UPDATES.md)

1. In your download folder, run `shasum -a 256 OrbitPad-0.7.0-macos-arm64.dmg` and compare the result with the checksum above. Build 510 is self-signed, without Developer ID or Apple notarization. macOS may block it. You can also [build from source](https://github.com/charleszhang309/OrbitPad/blob/b2eabe668d3c7ceec0f9d213ce558589d78adb33/macos/README.md#构建和测试).
2. If upgrading, back up settings, quit OrbitPad and keep the previous app. Open the DMG, drag **OrbitPad.app** to **Applications**, eject the disk image and launch the app from Applications. Click the four bars in the menu bar to open the editor. Open **Getting Started** in the sidebar to choose your inputs and apps. Practice without sending actions to other apps, then click **Save & Apply**.
3. Check permissions in general settings. For global gestures, grant Accessibility or Input Monitoring when prompted. Switch to Safari, hold the **Forward** mouse button for **400 ms**, release it and click an action. Press **Esc** to cancel.
4. Try a Finder folder and TextEdit to see the wheel change. Record another trigger in mouse settings if needed. Use **⌘K** to search and **⌘S** to save.

**Try a scroll adjuster.** Assign **Adjust Volume** or **Adjust Zoom** to a segment in **Action Library**. Select it and scroll. Click, press Esc, switch windows or stop scrolling for three seconds to exit. Volume requires an output with adjustable master volume. Office zoom depends on accessible zoom controls.

**Recover settings.** Under **Settings → General**, preview a snapshot and restore it as a draft. Your mouse and keyboard switches stay as they are. Keep snapshots private because they can contain plain-text macros, prompts and local paths.

**Set up ChatGPT and Codex.** In app management, select ChatGPT / Codex. Choose the main, editing, project navigation or AI assistant wheels, add them and save. Both views share one rule. Web chats use the browser rule.

**Prompts and dictation.** Check the focused field first. Search boxes can also receive text. Mac preserves existing text and inserts at the cursor or the end of a selection without sending. On-device dictation is off by default. Bind a trigger in Settings → Keyboard and grant microphone and speech recognition access. Hold until listening starts, speak, then release to transcribe. Press Esc to cancel.

**Browse templates.** Start with nine built-in wheels or refresh the online catalog for twelve Office and Adobe templates. Preview each shortcut before installing. Access is unavailable on macOS.

**Share a wheel.** Both platforms support 35 common actions in `orbitpad-wheel-1`. Standard export rejects local adjusters. Sanitized sharing on either platform keeps only visible shared actions and colors. Include extensions only when you trust the recipient. Program paths, private macros and hardware mappings stay local. [Compatibility notes (Chinese)](https://github.com/charleszhang309/OrbitPad/blob/b2eabe668d3c7ceec0f9d213ce558589d78adb33/macos/docs/CROSS-PLATFORM.md)

**Test coverage.** Build 510 is the stable release. Site wheels were tried on build 504. Browser and shortcut coverage varies. Mixed display scales, audio devices and Office versions still need broader testing. [Test details (Chinese)](https://github.com/charleszhang309/OrbitPad/blob/b2eabe668d3c7ceec0f9d213ce558589d78adb33/macos/docs/STATUS.md)

![Editing the Safari wheel in the Mac control center](https://raw.githubusercontent.com/charleszhang309/OrbitPad/4aa7d681e2e941fc5cf382d8342139067965694c/macos/docs/images/macos-design.en.png)

<details>
<summary>More Mac screenshots, including scrolling, actions, triggers and themes</summary>

| Scrolling | Action Library |
| --- | --- |
| ![Scrolling](https://raw.githubusercontent.com/charleszhang309/OrbitPad/4aa7d681e2e941fc5cf382d8342139067965694c/macos/docs/images/macos-settings.en.png) | ![Action Library](https://raw.githubusercontent.com/charleszhang309/OrbitPad/4aa7d681e2e941fc5cf382d8342139067965694c/macos/docs/images/macos-library.en.png) |
| **Mouse settings** | **App rules** |
| ![Forward button and release to run](https://raw.githubusercontent.com/charleszhang309/OrbitPad/4aa7d681e2e941fc5cf382d8342139067965694c/macos/docs/images/macos-mouse.en.png) | ![Three wheels linked to Safari](https://raw.githubusercontent.com/charleszhang309/OrbitPad/4aa7d681e2e941fc5cf382d8342139067965694c/macos/docs/images/macos-apps.en.png) |
| **Custom macros** | **ChatGPT** |
| ![Copy and find macro](https://raw.githubusercontent.com/charleszhang309/OrbitPad/4aa7d681e2e941fc5cf382d8342139067965694c/macos/docs/images/macos-macros.en.png) | ![Commands segment](https://raw.githubusercontent.com/charleszhang309/OrbitPad/4aa7d681e2e941fc5cf382d8342139067965694c/macos/docs/images/macos-chatgpt.en.png) |
| **Light theme** | **Dark theme** |
| ![Light appearance](https://raw.githubusercontent.com/charleszhang309/OrbitPad/4aa7d681e2e941fc5cf382d8342139067965694c/macos/docs/images/macos-light.en.png) | ![Dark appearance](https://raw.githubusercontent.com/charleszhang309/OrbitPad/4aa7d681e2e941fc5cf382d8342139067965694c/macos/docs/images/macos-dark.en.png) |

</details>

[Mac source](https://github.com/charleszhang309/OrbitPad/tree/macos-v0.7.0/macos) · [Setup and build guide (Chinese)](https://github.com/charleszhang309/OrbitPad/blob/b2eabe668d3c7ceec0f9d213ce558589d78adb33/macos/README.md) · [Status and limitations (Chinese)](https://github.com/charleszhang309/OrbitPad/blob/b2eabe668d3c7ceec0f9d213ce558589d78adb33/macos/docs/STATUS.md)

## Windows quick start

![OrbitPad switching between Codex, browser and VS Code shortcuts](docs/images/v04-demo.en.gif)

The screenshots, shortcuts and hardware instructions below cover Windows.

1. Download the Windows ZIP from [Releases](https://github.com/charleszhang309/OrbitPad/releases/tag/v0.8.0). Compare its SHA-256 with the published digest, extract the entire folder and start **OrbitPad.exe**. The build is unsigned.
2. Use **Quick start** to choose input devices, record a trigger and practice opening the wheel. By default, **Mouse** is on and **Keyboard** is off. The default trigger uses the **Forward** mouse button. To keep browser navigation or use a different button, go to **Settings → Mouse → Record input**. Try **Ctrl + middle button**. Click **Save & apply**.
3. Switch to Chrome or Edge. Hold the trigger for **400 ms** and release it. Click the top segment for a new tab. Open the wheel again and scroll to switch wheels. Right-click or press **Esc** to dismiss. Changing windows also closes the wheel.
4. Double-click the tray icon to return to the editor. In **Settings → General**, choose English or Simplified Chinese. First launch uses the Windows display language, with English as the fallback. Upgrades keep existing bindings.

## Tips for Windows

### 0.8.0 · Selection and clipboard tools

Assign **Selection tools** to a sector and trigger it over selected text. Choose a prompt for translation, summarization or code review. **Clipboard tools** can trim, deduplicate or format JSON. Each operation starts from the original. Review the result, choose **Copy as plain text**, then paste manually. Esc cancels. Selection requires Windows UI Automation support. If unavailable, copy text yourself and use Clipboard tools.

![A summary prompt with the selected text](docs/images/v08-selection.en.png)

**Edit and restore.** Picking a suggestion updates the action menu. Choose Original to reset. OrbitPad asks before replacing or closing an edited preview. Cancel keeps your edits. If conversion fails, the text stays visible and copying and searching pause until you choose a valid action. OrbitPad briefly retries a busy clipboard. Copying plain text replaces existing formatting.

![Formatted clipboard JSON](docs/images/v08-clipboard.en.png)

Choose dynamic mode for a prompt such as `Explain {selection}`. Available fields are `{selection}`, `{clipboard}`, `{date}`, `{time}`, `{datetime}`, `{app}`, `{window}`, `{filename}` and `{filepath}`. File variables require one selected Explorer item. Fixed prompts retain their original behavior. Dynamic prompts read requested fields only on activation. Input and output are each limited to 32,768 characters. OrbitPad keeps no content history, edits no draft and never submits prompts. Only clicking Bing and confirming sends preview text to the browser for search.

![A dynamic prompt using selected text](docs/images/v08-prompt.en.png)

Find five optional wheels under **Context actions** in the gallery. **System and files** adds monitor moves, centering, settings and file tools. Opening a terminal requires Windows Terminal. Locking the computer and opening the terminal require confirmation. Toggling a window’s pin state from a wheel shows a two-second hint at its center.

![Five optional wheels in Context actions](docs/images/v08-gallery.en.png)

### More shortcuts

**Scroll adjusters.** In **Action library → Scroll adjusters**, assign **Adjust volume**, **Adjust zoom** or a custom pair of shortcuts to a sector or direct key. Select the action, then scroll with the mouse or keyboard dial. Click, press Esc, switch windows or stop scrolling for three seconds to exit. Opening the wheel again restores its usual controls.

![Assign volume, zoom and a custom scroll adjuster in the action library](docs/images/v05-adjusters.en.png)

Volume uses the Windows audio endpoint when available. Zoom and shortcut feedback show the direction or command without guessing a percentage. In Word, Excel and PowerPoint, select **Adjust zoom** and scroll over the document. OrbitPad handles Ctrl for you. Supported browsers use zoom shortcuts. For other apps, set both directions under **Settings → Scrolling**. Adjusters are local to this Windows profile and cannot be exported in a portable wheel.

**One button for editing, another for navigation.** In **Settings → Mouse → Additional triggers**, choose **Add trigger**. Pick a button and optional modifiers, then select an app, a starting wheel and a gesture. Save to apply. A specific app takes priority over an all-apps binding for the same input. The main trigger stays reserved. Hold and double-click timing are shared across triggers.

**Keep normal clicks** lets an unmodified side or middle button do two jobs. A short press replays one click on release if the pointer stays on the same control in the active window. Holding opens the wheel. This option is off by default. It does not support dragging or double-click triggers.

Open **Quick start** from the sidebar to repeat the tutorial. **Apps** manages exclusions. **Settings → General** contains snapshots and the optional full-screen and pause shortcut switches. The tray menu pauses shortcuts for this session. Enable **Ctrl + Alt + Shift + Space** to toggle pause from the keyboard. Full-screen detection can also match video players. Snapshots include private macros and prompts in plain text. Keep the data folder private.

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
