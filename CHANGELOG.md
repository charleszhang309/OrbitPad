# OrbitPad · Changelog / 更新日志

## [Windows 0.8.0](https://github.com/charleszhang309/OrbitPad/releases/tag/v0.8.0)

### English

- Preview selected text or clipboard transformations locally. Build prompts with nine optional fields, review the result and copy it manually. Bing search requires confirmation.
- Switch actions without losing edits by cancelling the discard prompt. Invalid conversions disable copy and search. Clipboard writes retry briefly when busy and attempt to restore prior plain text on failure.
- Add five optional templates, window and Explorer actions, and a two-second pin status hint at the wheel center. Existing prompts and bindings keep their behavior.

### 中文

- 选中文字或使用剪贴板，按需处理文本。动态提示词支持九种变量，结果可编辑、手动复制，使用 Bing 搜索前需确认。
- 放弃编辑前请求确认，转换失败后暂停复制和搜索。剪贴板忙时短暂重试，写入失败时尝试恢复先前的纯文本。
- 新增五套可选模板、窗口与资源管理器动作。切换置顶后在圆心提示两秒。原有提示词和绑定保持原行为。

## [macOS 0.7.0 · Build 510](https://github.com/charleszhang309/OrbitPad/releases/tag/macos-v0.7.0)

- Four themes, independent background transparency, reduced motion and edge-aware wheel sizing. Apple silicon, macOS 14 or later. Self-signed and not notarized.
- 四种主题、独立背景透明度、减少动态效果和屏幕边缘缩放。适用于 macOS 14 及以上的 Apple 芯片设备。本地自签名，未经 Apple 公证。

## [Windows 0.7.0](https://github.com/charleszhang309/OrbitPad/releases/tag/v0.7.0)

### English

- Preview Midnight, Graphite, Dusk and Lagoon in Settings → Appearance. Adjust background transparency from 0 to 100% independently of overall opacity. Outlines help text and icons stand out on light backgrounds.
- Compact mouse wheels shrink near screen edges without rotating actions. Return to the center to cancel.
- Wheels fade in on open and fade out on cancellation. Actions run immediately. Reduce motion skips these effects and page transitions.
- Reset the theme, background transparency and motion preference together. Wheel size, accent color, overall opacity and bindings stay intact.

### 简体中文

- 在「设置 → 圆盘外观」实时预览午夜蓝、石墨灰、暮紫、深海绿。背景透明度可在 0–100% 之间独立调节，高透明度下文字和图标增加描边。
- 靠近屏幕边缘时，鼠标呼出的精简圆盘会自动缩小，保留扇区方向。移回圆心即可取消选择。
- 打开圆盘时淡入，取消时淡出。选中动作立即执行。「减少动态效果」可关闭这些动画和页面过渡。
- 恢复主题默认值会重置主题、背景透明度和减少动态效果选项，保留尺寸、强调色、整体不透明度和动作绑定。

## [macOS 0.6.0 · Build 508](https://github.com/charleszhang309/OrbitPad/releases/tag/macos-v0.6.0)

- Browse built-in and online templates, preview wheel imports and share sanitized copies. Unknown actions stay disabled with their labels intact. The Access preview now matches its disabled install button.
- Apple silicon, macOS 14 or later. The DMG is self-signed and has not been notarized by Apple.
- 支持内置与在线模板、圆盘导入预览和脱敏分享。未知动作停用并保留标签。Access 预览和安装按钮统一显示不兼容。
- 适用于 Apple 芯片和 macOS 14 及以上版本。安装包使用本地自签名，未经 Apple 公证。

## [Windows 0.6.0](https://github.com/charleszhang309/OrbitPad/releases/tag/v0.6.0)

### English

- Browse nine offline templates and fetch twelve Office and Adobe wheels on demand. Check shortcuts and hidden bindings before installing a single wheel.
- Find installed templates and updates per app. Updating switches this app to a new copy. The previous wheel stays in All wheels, including local edits and other app bindings.
- Drop a local wheel JSON onto the editor to preview it. Imports validate a separate draft first. Unknown built-in IDs are disabled. Local references are rejected.
- Keep up to 48 characters in wheel names. Duplicate names gain a numeric suffix. Mac symbol names survive a normal round trip. Optional namespaced extensions stay local unless explicitly included.
- Share a sanitized copy with standard labels, visible shared actions and colors. Review omitted positions before sharing.
- Fixed black menu corners, search resets during refresh, a timer after editor close and missing HTTPS runtime data in packaged builds.
- Back up your profile before upgrading. If an older Windows build cannot check for updates, download and extract the complete ZIP manually.

### 中文

- 新增 9 套离线模板，可按需获取 12 套 Office 和 Adobe 圆盘。安装前可检查快捷键和隐藏动作。
- 支持按应用查看已安装模板与更新。更新只替换当前应用的关联，旧盘、本地修改和其他应用的关联都会保留。
- 拖入单个圆盘 JSON 可预览。导入在独立草稿中校验，未知内置动作停用，本地引用会被拒绝。
- 圆盘名称最多 48 个字符，重名自动编号。普通导入导出保留 Mac 图标名称，带命名空间的扩展默认只留在本机。
- 脱敏分享使用标准标签，仅保留可见的共享动作和配色。分享前可查看省略的位置。
- 修复菜单黑角、刷新重置搜索、编辑器关闭后残留定时器和打包版缺少 HTTPS 运行文件的问题。
- 升级前请备份配置。若旧版无法检查更新，请手动下载并完整解压 ZIP。

## [macOS 0.5.1 · Build 505](https://github.com/charleszhang309/OrbitPad/releases/tag/macos-v0.5.1)

Window and site rules, previews and three site wheels. 网站识别默认关闭，支持窗口与网站规则、预览和三套网站圆盘。

[Earlier releases / 历史版本](https://github.com/charleszhang309/OrbitPad/releases)
