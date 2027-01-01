# OrbitPad · macOS

## 0.8.0 Stable · 正式版 · Build 512

[下载 512 · Apple silicon · macOS 14+](https://github.com/charleszhang309/OrbitPad/releases/download/macos-v0.8.0/OrbitPad-0.8.0-macos-arm64.dmg) · [SHA-256](https://github.com/charleszhang309/OrbitPad/releases/download/macos-v0.8.0/OrbitPad-0.8.0-macos-arm64.dmg.sha256) · [安装与回退 / Installation and rollback](Resources/Install.txt)

本地自签名，未经 Apple 公证。升级前备份配置，退出应用后手动安装。Self-signed and unnotarized. Back up settings and quit before replacing the app.

在「圆盘设计 → 更多 → 模板商店」选择「上下文操作」，或在动作库选择选区、剪贴板及系统动作。五套模板包括 AI 文本助手、Codex 开发助手、剪贴板工具箱、Windows 效率工具、阅读与研究。翻译、总结和代码审查只生成提示词，不调用 AI。

在「提示词管理」逐条开启「动态提示词」，追加变量后保存并应用。固定提示词仍按字面在光标处插入。动态提示词只打开预览，不能用于宏。变量只在触发时读取一次，替换所得文字不会再次解析。文件变量要求访达窗口在前台且仅选一项，首次可能请求自动化权限。若权限弹窗中断读取，请重新触发。无法确认窗口、密码框或无有效选区时停止，不会模拟复制。

Open Wheel Designer → More → Gallery → Context actions or choose a selection, clipboard or system action in the library. The five templates cover AI text, Codex development, clipboard tools, Windows productivity and research. Translation, summary and review produce prompt text locally without contacting AI.

Enable Dynamic prompt for an individual entry in the Prompt Library, append variables, then Save & Apply. Fixed prompts insert literal text at the cursor. Dynamic prompts open a preview and cannot run in macros. Each requested field is read once. Inserted values and unknown fields stay literal. File variables require one item in the front Finder window. Retry if the first Automation request interrupted the read. Uncertain targets, secure fields and missing selections stop the action without simulating Copy.

`{selection}` · `{clipboard}` · `{date}` · `{time}` · `{datetime}` · `{app}` · `{window}` · `{filename}` · `{filepath}`

输入和结果各限 32,768 个 Unicode 码点。预览可编辑，每次转换都从原文开始。失败后重选操作才能输出。选区工具及搜索选区需确认才会把预览全文交给 Bing。复制失败保留预览，尽量恢复旧纯文本。预览不保存历史。35 个共享动作和 `orbitpad-wheel-1` 不变。导入的非共享标识停用。置顶和音量混合器仅保留标签，锁屏未绑定。程序路径指应用包。终端操作只支持本机目录并需确认。

Input and output each allow 32,768 Unicode code points. Edit the preview or transform the original again. After failure choose a valid action to resume output. Selection tools and Search selection ask before sending the full preview to Bing. Failed copies keep the preview and attempt to restore prior plain text. No preview history is stored. The 35 shared actions and `orbitpad-wheel-1` stay unchanged. Imported nonshared identifiers remain disabled. Always on top and Volume mixer are labels only. Lock is unbound. Program paths refer to app bundles. Opening Terminal requires confirmation and a local folder.

## 0.7.0 Stable · 正式版 · Build 510

[下载 510 · Apple silicon · macOS 14+](https://github.com/charleszhang309/OrbitPad/releases/download/macos-v0.7.0/OrbitPad-0.7.0-macos-arm64.dmg) · [SHA-256](https://github.com/charleszhang309/OrbitPad/releases/download/macos-v0.7.0/OrbitPad-0.7.0-macos-arm64.dmg.sha256) · [安装与回退 / Installation and rollback](Resources/Install.txt)

在「设置 → 圆盘外观」选择午夜蓝、石墨灰、暮紫或深海绿。试试把背景透明度调到 42%，再调到 100% 查看文字、图标和选中提示。整体不透明度影响整盘。每次拖动可撤销一次。「恢复主题默认」只重置主题、背景透明度与减少动态效果。保存并应用后生效。

鼠标盘在屏幕边缘会临时缩小，通常最低为 75%。从角落呼出时先滑进盘面，再向外划选。回到圆心松手取消。取消时淡出，执行时立即关闭。关闭开合动画、开启减少动态效果或启用系统减弱动态效果均会跳过过渡。

Choose Midnight, Graphite, Plum or Lagoon in Settings → Appearance. Try 42% background transparency, then 100% to see the labels, icons and selection stay visible. Overall opacity affects the entire wheel. Undo reverts one drag. Reset theme restores only the finish, background transparency and Reduce motion. Save & Apply to use your changes.

Mouse wheels shrink temporarily near edges, usually to a minimum of 75%. At a corner, move inside the wheel before pointing outward. Release at the center to cancel. Cancellation fades out and actions close immediately. Disable wheel animations or enable Reduce Motion in OrbitPad or macOS to skip transitions.

本地自签名，未经 Apple 公证。请先核对 SHA-256 并备份配置，退出 OrbitPad 后替换应用。

Self-signed and not notarized by Apple. Verify SHA-256 and back up settings, then quit OrbitPad and replace the app.

[圆盘外观](docs/images/v07-appearance.zh.png) · [Wheel appearance](docs/images/v07-appearance.en.png)

## 0.6.0 Stable · 正式版 · Build 508

[下载 508 · Apple silicon · macOS 14+](https://github.com/charleszhang309/OrbitPad/releases/download/macos-v0.6.0/OrbitPad-0.6.0-macos-arm64.dmg) · [SHA-256](https://github.com/charleszhang309/OrbitPad/releases/download/macos-v0.6.0/OrbitPad-0.6.0-macos-arm64.dmg.sha256) · [安装与回退 / Installation and rollback](Resources/Install.txt)

在「圆盘设计 → 更多」打开模板商店，选择 9 套内置模板或按需获取 Office 和 Adobe 模板。更新仅替换当前应用的关联。拖入单盘 JSON 可预览快捷键和隐藏动作。脱敏分享只保留可见共享动作、标准标签和配色。部分 Windows 动作已停用，Access 不可安装。

Open Wheel Designer → More for nine built-in templates and optional Office and Adobe downloads. Updates preserve the old wheel and other app links. Drop a wheel JSON to preview hidden bindings. Sanitized copies retain visible shared actions, standard labels and colors. Some Windows actions are disabled. Access is unavailable.

本地自签名，未经 Apple 公证。请先核对校验值并备份配置。Self-signed and unnotarized. Verify the checksum and back up settings before installing.

## 0.5.1 Stable · 正式版 · Build 505

[下载 505 · Apple silicon · macOS 14+](https://github.com/charleszhang309/OrbitPad/releases/download/macos-v0.5.1/OrbitPad-0.5.1-macos-arm64.dmg) · [SHA-256](https://github.com/charleszhang309/OrbitPad/releases/download/macos-v0.5.1/OrbitPad-0.5.1-macos-arm64.dmg.sha256) · [安装与回退 / Installation and rollback](Resources/Install.txt)

本地自签名，未经 Apple 公证。请先核对校验值并备份配置。

Self-signed and unnotarized. Verify the checksum and back up your profile before installing.

新增窗口和网站规则、一次性识别预览、三款可编辑网站圆盘。网站动作执行前复核焦点和域名。哔哩哔哩预设兼容省略 www 的地址，右上与圆心均使用一次空格。

Adds window and site rules, one-shot previews and three editable site wheels. Site actions recheck focus and domain. The Bilibili preset accepts either spelling with or without www. Both upper right and center send Space once.

## 0.5.0 Stable · 正式版 · Build 503

[下载 503 · Download for Apple silicon](https://raw.githubusercontent.com/charleszhang309/OrbitPad/2e2a5e1b6520f7579ae3f8dbe612d10779b9c091/macos/downloads/OrbitPad-0.5.0-macos-arm64.dmg) · [SHA-256](https://raw.githubusercontent.com/charleszhang309/OrbitPad/2e2a5e1b6520f7579ae3f8dbe612d10779b9c091/macos/downloads/OrbitPad-0.5.0-macos-arm64.dmg.sha256)

正式版沿用 502 的安装指引和应用功能。

Stable release with the installation guidance and features tested in build 502.

## 0.5.0 Preview · 公开预览 · Build 502

[下载 502 · Download for Apple silicon](https://raw.githubusercontent.com/charleszhang309/OrbitPad/ba6b89b496758d3e97676229105466204c647126/macos/downloads/OrbitPad-0.5.0-macos-arm64.dmg) · [SHA-256](https://raw.githubusercontent.com/charleszhang309/OrbitPad/ba6b89b496758d3e97676229105466204c647126/macos/downloads/OrbitPad-0.5.0-macos-arm64.dmg.sha256)

新增中英文安装与回退指引，下载校验后自动展开，说明如何识别 macOS 警告并核对权限。

Bilingual installation and rollback help opens after verification and covers macOS alerts and permissions.

## 0.5.0 Preview · 501 · 公开预览 / Public preview

[下载 501 · Download for Apple silicon](https://raw.githubusercontent.com/charleszhang309/OrbitPad/520387e2ed517c062998d7c35f9737ba0d788a8e/macos/downloads/OrbitPad-0.5.0-macos-arm64.dmg) · [SHA-256](https://raw.githubusercontent.com/charleszhang309/OrbitPad/520387e2ed517c062998d7c35f9737ba0d788a8e/macos/downloads/OrbitPad-0.5.0-macos-arm64.dmg.sha256)

- 新用户引导、窗口内练习、最近 10 份有效配置的本地预览及草稿恢复。
- 菜单栏暂停、可选热键、应用排除、原生全屏暂停，切换环境时取消待执行动作。
- 最多 8 个额外鼠标触发器、受限的短按补发、音量和缩放及最多 12 个自定义滚轮调节器。
- Getting Started, isolated practice, ten local snapshots and undoable draft restore.
- Menu bar pause, optional shortcut, app exclusions and native fullscreen pause.
- Eight extra triggers, guarded short clicks, volume, app zoom and twelve custom adjusters.

- 修复损坏配置恢复后撤销仍可保存、异常快照时间戳和跨应用滞留鼠标事件。监听失效时自动尝试重连。
- Guard recovery after undo, skip invalid snapshot timestamps, drop stale presses and reconnect a disabled mouse listener.

## 0.4.1 Preview · 410 · 公开预览

[下载 410 · Download for Apple silicon](https://raw.githubusercontent.com/charleszhang309/OrbitPad/80d99a5d8e46aa847b1ecf4ca9f3b84306ae005b/macos/downloads/OrbitPad-0.4.1-macOS-preview-arm64.dmg) · [SHA-256](https://raw.githubusercontent.com/charleszhang309/OrbitPad/80d99a5d8e46aa847b1ecf4ca9f3b84306ae005b/macos/downloads/OrbitPad-0.4.1-macOS-preview-arm64.dmg.sha256)

- 取消鼠标听写时继续拦截本次松手。沿用鼠标长按阈值，避免短按启动听写。单击、Esc、再次长按和切换应用取消均已通过真机复测。

## 0.4.1 Preview · 409

- 修正后侧键按住期间误取消听写的状态检查，保留松手、丢失事件与断开保护。中文、英文和混合长句通过，静音无输入。
- 支持选择 OrbitPad 专用的本地签名身份。公开安装包不变。

## 0.4.1 Preview · 408

- macOS 设计调整。提示词、技能和听写允许插入已有草稿，保留选区原文。目标不明确或窗口改变时停止。不会自动发送。
- Codex 单行提示词三项实测通过。后侧键听写在持续按下时提前取消，尚未通过。
- 公开手动安装包仍为 403，在线清单仍为 401。

## 0.4.1 Preview · 403 · 手动下载预览版

- 新增 ChatGPT / Codex 四个可选圆盘、提示词库、AI 层和设备内按住听写。输入框状态不确定时停止。
- 增加 35 个跨平台动作映射、单盘导出、导入预览、插件目录和部分 Office 映射。只允许声明式数据。
- 启动检查可关闭，分 Stable / Preview，下载后核对大小和 SHA-256，安装由用户确认。403 通过 macOS 分支提供，更新清单仍为 401。
- 修复双击计时、按键重复和非激活窗口首次点击，补充配置草稿恢复及唤醒重建。
- 已知限制见 [STATUS](docs/STATUS.md)。未公证，未完成真机回归，不作为稳定版发布。

## 0.4.1 Preview · 402 · 中间构建

读取真实构建版本、架构与渠道，提供离线双语更新记录、项目链接、许可证和 Mac 专用更新查询。

## 0.4.0 Preview · 401 · 已公开

原生菜单栏、鼠标圆盘、应用匹配、快捷键与宏、可选单盘 ChatGPT 模板。保留 [测试覆盖](docs/ACCEPTANCE.md) 和 [下载入口](README.md)。
