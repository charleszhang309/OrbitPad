# OrbitPad macOS

## 0.8.0 Stable · 正式版 · Build 512

[下载 512 · Apple silicon · macOS 14+](https://github.com/charleszhang309/OrbitPad/releases/download/macos-v0.8.0/OrbitPad-0.8.0-macos-arm64.dmg) · [SHA-256](https://github.com/charleszhang309/OrbitPad/releases/download/macos-v0.8.0/OrbitPad-0.8.0-macos-arm64.dmg.sha256) · [安装与回退 / Installation and rollback](../Resources/Install.txt)

本地自签名，未经 Apple 公证。升级前备份配置，退出应用后手动安装。Self-signed and unnotarized. Back up settings and quit before replacing the app.

在「圆盘设计 → 更多 → 模板商店」选择「上下文操作」，或在动作库选择选区、剪贴板及系统动作。五套模板包括 AI 文本助手、Codex 开发助手、剪贴板工具箱、Windows 效率工具、阅读与研究。翻译、总结和代码审查只生成提示词，不调用 AI。

在「提示词管理」逐条开启「动态提示词」，追加变量后保存并应用。固定提示词仍按字面在光标处插入。动态提示词只打开预览，不能用于宏。变量只在触发时读取一次，替换所得文字不会再次解析。文件变量要求访达窗口在前台且仅选一项，首次可能请求自动化权限。若权限弹窗中断读取，请重新触发。无法确认窗口、密码框或无有效选区时停止，不会模拟复制。

Open Wheel Designer → More → Gallery → Context actions or choose a selection, clipboard or system action in the library. The five templates cover AI text, Codex development, clipboard tools, Windows productivity and research. Translation, summary and review produce prompt text locally without contacting AI.

Enable Dynamic prompt for an individual entry in the Prompt Library, append variables, then Save & Apply. Fixed prompts insert literal text at the cursor. Dynamic prompts open a preview and cannot run in macros. Each requested field is read once. Inserted values and unknown fields stay literal. File variables require one item in the front Finder window. Retry if the first Automation request interrupted the read. Uncertain targets, secure fields and missing selections stop the action without simulating Copy.

`{selection}` · `{clipboard}` · `{date}` · `{time}` · `{datetime}` · `{app}` · `{window}` · `{filename}` · `{filepath}`

输入和结果各限 32,768 个 Unicode 码点。预览可编辑，每次转换都从原文开始。失败后重选操作才能输出。选区工具及搜索选区需确认才会把预览全文交给 Bing。复制失败保留预览，尽量恢复旧纯文本。预览不保存历史。35 个共享动作和 `orbitpad-wheel-1` 不变。导入的非共享标识停用。置顶和音量混合器仅保留标签，锁屏未绑定。程序路径指应用包。终端操作只支持本机目录并需确认。

Input and output each allow 32,768 Unicode code points. Edit the preview or transform the original again. After failure choose a valid action to resume output. Selection tools and Search selection ask before sending the full preview to Bing. Failed copies keep the preview and attempt to restore prior plain text. No preview history is stored. The 35 shared actions and `orbitpad-wheel-1` stay unchanged. Imported nonshared identifiers remain disabled. Always on top and Volume mixer are labels only. Lock is unbound. Program paths refer to app bundles. Opening Terminal requires confirmation and a local folder.

## 0.7.0 Stable · 正式版 · Build 510

[下载 510 · Apple silicon · macOS 14+](https://github.com/charleszhang309/OrbitPad/releases/download/macos-v0.7.0/OrbitPad-0.7.0-macos-arm64.dmg) · [SHA-256](https://github.com/charleszhang309/OrbitPad/releases/download/macos-v0.7.0/OrbitPad-0.7.0-macos-arm64.dmg.sha256) · [安装与回退 / Installation and rollback](../Resources/Install.txt)

在「设置 → 圆盘外观」选择午夜蓝、石墨灰、暮紫或深海绿。试试把背景透明度调到 42%，再调到 100% 查看文字、图标和选中提示。整体不透明度影响整盘。每次拖动可撤销一次。「恢复主题默认」只重置主题、背景透明度与减少动态效果。保存并应用后生效。

鼠标盘在屏幕边缘会临时缩小，通常最低为 75%。从角落呼出时先滑进盘面，再向外划选。回到圆心松手取消。取消时淡出，执行时立即关闭。关闭开合动画、开启减少动态效果或启用系统减弱动态效果均会跳过过渡。

Choose Midnight, Graphite, Plum or Lagoon in Settings → Appearance. Try 42% background transparency, then 100% to see the labels, icons and selection stay visible. Overall opacity affects the entire wheel. Undo reverts one drag. Reset theme restores only the finish, background transparency and Reduce motion. Save & Apply to use your changes.

Mouse wheels shrink temporarily near edges, usually to a minimum of 75%. At a corner, move inside the wheel before pointing outward. Release at the center to cancel. Cancellation fades out and actions close immediately. Disable wheel animations or enable Reduce Motion in OrbitPad or macOS to skip transitions.

本地自签名，未经 Apple 公证。请先核对 SHA-256 并备份配置，退出 OrbitPad 后替换应用。

Self-signed and not notarized by Apple. Verify SHA-256 and back up settings, then quit OrbitPad and replace the app.

[圆盘外观](../docs/images/v07-appearance.zh.png) · [Wheel appearance](../docs/images/v07-appearance.en.png)

## 0.6.0 Stable · 正式版 · Build 508

[下载 508 · Apple silicon · macOS 14+](https://github.com/charleszhang309/OrbitPad/releases/download/macos-v0.6.0/OrbitPad-0.6.0-macos-arm64.dmg) · [SHA-256](https://github.com/charleszhang309/OrbitPad/releases/download/macos-v0.6.0/OrbitPad-0.6.0-macos-arm64.dmg.sha256) · [安装与回退 / Installation and rollback](../Resources/Install.txt)

在「圆盘设计 → 更多」打开模板商店，选择 9 套内置模板或按需获取 Office 和 Adobe 模板。更新仅替换当前应用的关联。拖入单盘 JSON 可预览快捷键和隐藏动作。脱敏分享只保留可见共享动作、标准标签和配色。部分 Windows 动作已停用，Access 不可安装。

Open Wheel Designer → More for nine built-in templates and optional Office and Adobe downloads. Updates preserve the old wheel and other app links. Drop a wheel JSON to preview hidden bindings. Sanitized copies retain visible shared actions, standard labels and colors. Some Windows actions are disabled. Access is unavailable.

本地自签名，未经 Apple 公证。请先核对校验值并备份配置。Self-signed and unnotarized. Verify the checksum and back up settings before installing.

## 0.5.1 Stable · 正式版 · Build 505

[下载 505 · Apple silicon · macOS 14+](https://github.com/charleszhang309/OrbitPad/releases/download/macos-v0.5.1/OrbitPad-0.5.1-macos-arm64.dmg) · [SHA-256](https://github.com/charleszhang309/OrbitPad/releases/download/macos-v0.5.1/OrbitPad-0.5.1-macos-arm64.dmg.sha256) · [安装与回退 / Installation and rollback](../Resources/Install.txt)

本地自签名，未经 Apple 公证。请先核对校验值并备份配置。

Self-signed and unnotarized. Verify the checksum and back up your profile before installing.

对照 Windows v0.5.1。辅助功能读取当前窗口的 AXSubrole，缺失时使用 AXRole。只在开盘、主动预览及网站动作前按需读取网页区域的 AXURL 并提取域名。无历史记录，不保存完整网址、表单值或预览。仅用户确认的规则写入配置和快照。

Safari、Google Chrome、Microsoft Edge 的支持取决于辅助功能树。地址栏、嵌套网页、权限不足和超时都可能导致无法识别。GitHub 和哔哩哔哩在输入框、按钮、链接或焦点不明时取消动作。网页键位可能随网站版本、账号和输入布局变化。Build 504 的 ChatGPT、GitHub 和哔哩哔哩圆盘已通过用户实机试用。各浏览器的逐项兼容性和 ChatGPT 推理强度键位尚未单独确认。

Based on Windows v0.5.1. Window type uses AXSubrole with AXRole as fallback. When enabled, site matching extracts the domain from the focused web area on wheel open, explicit preview or site action. No history, full addresses, form values or previews are saved. Confirmed rules are included in local profiles and snapshots.

Safari, Google Chrome and Microsoft Edge require an accessible page. Address bar focus, frames, missing permissions or timeouts can prevent matching. GitHub and Bilibili actions cancel on editors, buttons, links and uncertain focus. User testing on Build 504 confirmed the ChatGPT, GitHub and Bilibili wheels. Coverage by browser and the ChatGPT thinking effort shortcut were not individually confirmed. Shortcut availability varies by site, account and keyboard layout.

## 0.5.0 Stable · 正式版 · Build 503

[下载 503 · Download for Apple silicon](https://raw.githubusercontent.com/charleszhang309/OrbitPad/2e2a5e1b6520f7579ae3f8dbe612d10779b9c091/macos/downloads/OrbitPad-0.5.0-macos-arm64.dmg) · [SHA-256](https://raw.githubusercontent.com/charleszhang309/OrbitPad/2e2a5e1b6520f7579ae3f8dbe612d10779b9c091/macos/downloads/OrbitPad-0.5.0-macos-arm64.dmg.sha256)

对照 Windows v0.5.0（6944c69）。Swift、SwiftUI、AppKit、CoreGraphics 和 Core Audio。通过 Mac 更新清单提供 Apple 芯片 DMG，macOS 14 起。本地自签名，未公证。

- 引导识别已保存配置、未恢复草稿和历史偏好。配置损坏时保留原文件，暂停输入。自动历史独立于手动备份，恢复时保留输入总开关。
- 手动暂停仅限本次运行。自动暂停依据前台应用 Bundle ID 和辅助功能 AXFullScreen。无该属性的无边框窗口不能保证识别。可选全局暂停键独立于圆盘键盘开关，在排除应用中仍有效。
- 短按仅支持无修饰键的中键、侧键长按绑定。指针偏移超过 3 点、无法确认同一辅助功能控件、重复点击或延迟过高时不补发。驱动可能接管侧键。
- 仅接收离散滚轮，平滑滚轮可能无法调节。音量需设备支持可写主音量，保留静音状态。浏览器及 VS Code 使用 Command 快捷键。Word、Excel、PowerPoint 依赖可识别的中英文缩放控件。缩放只显示方向。
- 真机验收前请参考 [覆盖范围](ACCEPTANCE.md)。

## 410 历史预览 · 源码、手动下载和预览更新清单

[下载 410 · Download for Apple silicon](https://raw.githubusercontent.com/charleszhang309/OrbitPad/80d99a5d8e46aa847b1ecf4ca9f3b84306ae005b/macos/downloads/OrbitPad-0.4.1-macOS-preview-arm64.dmg) · [SHA-256](https://raw.githubusercontent.com/charleszhang309/OrbitPad/80d99a5d8e46aa847b1ecf4ca9f3b84306ae005b/macos/downloads/OrbitPad-0.4.1-macOS-preview-arm64.dmg.sha256)

Apple 芯片，macOS 14 起。本地自签名，未经 Apple 公证。仅手动安装。

## 功能与限制

- 原生菜单栏应用，首次启动默认长按鼠标前侧键 400 毫秒，松手留盘，点击执行。另支持双击、按住点击和松手执行。
- Safari、Chrome、访达文件夹、文本编辑按应用匹配。桌面和未配置的应用使用全局盘。
- ChatGPT 与 Codex 共用应用规则，可选主盘、编辑、项目导航和 AI 助手。网页使用浏览器规则。提示词及设备内听写在光标或选区末尾插入，不自动发送。务必先确认焦点。
- 支持通用键盘快捷键和可选数字键层。数字键层无法区分物理设备。暂不支持独立 VIA 设备配置和 Intel 安装包。
- 可检查并校验更新，需手动安装。升级前请备份设置并保留原应用。

[安装与使用](../README.md) · [各构建测试覆盖](ACCEPTANCE.md) · [听写](VOICE.md) · [跨平台配置](CROSS-PLATFORM.md) · [更新与恢复](UPDATES.md)

## English summary

Build 501 is a self-signed Apple silicon preview for macOS 14 or later. Installation is manual. The optional ChatGPT and Codex wheels share one app rule. Prompts and on-device dictation preserve existing text and never submit. Check the focused field before use. Some actions still need testing.

[English demo](images/macos-demo.en.gif) · [中文演示](images/macos-demo.zh.gif)
