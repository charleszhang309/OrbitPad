# OrbitPad macOS · 0.5.0 Preview

## 0.5.0 Preview · 公开预览 · Build 502

[下载 502 · Download for Apple silicon](https://raw.githubusercontent.com/charleszhang309/OrbitPad/ba6b89b496758d3e97676229105466204c647126/macos/downloads/OrbitPad-0.5.0-macos-arm64.dmg) · [SHA-256](https://raw.githubusercontent.com/charleszhang309/OrbitPad/ba6b89b496758d3e97676229105466204c647126/macos/downloads/OrbitPad-0.5.0-macos-arm64.dmg.sha256)

对照 Windows v0.5.0（6944c69）。Swift、SwiftUI、AppKit、CoreGraphics 和 Core Audio。通过 Mac 预览更新清单提供 Apple 芯片 DMG，macOS 14 起。本地自签名，未公证。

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
