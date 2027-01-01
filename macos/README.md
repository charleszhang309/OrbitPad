# OrbitPad for macOS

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

「应用管理 → 窗口与网站」可按标题包含、完整标题、窗口类型、精确域名或域名及子域名选择首盘。开启跟随前台应用后，固定触发器优先，其次按网站、窗口、应用、全局匹配。每组从上到下取第一条启用的规则，共 128 条。只改变当次首盘。

1. 点「识别窗口」，在 3 秒内切到目标窗口。返回后选中标题片段，或用窗口类型、域名建规则。标题条件默认留空。可随时取消或清除，预览 60 秒后清除。
2. 点「网站圆盘」选择 ChatGPT 网页版、GitHub 或哔哩哔哩。已有覆盖规则会阻止重复安装。点规则中的圆盘名称可编辑。手动开启「网站识别」，再保存并应用。
3. Safari、Chrome、Edge 需提供可验证的辅助功能焦点。请先点网页空白处。无需浏览器扩展或自动化权限。识别失败时回退，网站动作取消。

In **Applications → Windows & sites**, enable Follow frontmost app. A fixed trigger wins, followed by site, window, app and global rules. Within a group the first enabled match wins. Up to 128 rules can change the initial wheel without reordering app wheels.

Choose Identify window and switch within three seconds. Select a title fragment, use the window type or create a domain rule. The title field starts blank. Cancel or clear at any time. The preview expires after 60 seconds. Install ChatGPT Web, GitHub or Bilibili from Site wheels, enable site matching separately and Save & Apply. Click a wheel name to edit. Safari, Chrome and Edge must expose page focus through Accessibility. Click a neutral area first. No extension or Automation permission is required.

[中文界面](docs/images/macos-context.zh.png) · [English UI](docs/images/macos-context.en.png) · [兼容性 / Compatibility](docs/CROSS-PLATFORM.md) · [安装与恢复 / Installation and recovery](docs/UPDATES.md)

## 0.5.0 Stable · 正式版 · Build 503

[下载 503 · Download for Apple silicon](https://raw.githubusercontent.com/charleszhang309/OrbitPad/2e2a5e1b6520f7579ae3f8dbe612d10779b9c091/macos/downloads/OrbitPad-0.5.0-macos-arm64.dmg) · [SHA-256](https://raw.githubusercontent.com/charleszhang309/OrbitPad/2e2a5e1b6520f7579ae3f8dbe612d10779b9c091/macos/downloads/OrbitPad-0.5.0-macos-arm64.dmg.sha256)

Apple silicon · macOS 14+。此版本使用本地自签名，无 Developer ID 和 Apple 公证。核对 SHA-256、导出配置备份，退出并保留旧版，将 OrbitPad.app 拖到「应用程序」，推出映像后手动打开。应用内更新请先保存修改，再点「关于与更新 → 检查更新 → 下载并校验 → 在访达中显示」，打开 DMG 手动安装。

**看到 “OrbitPad” Not Opened？** 如果 Apple 无法验证应用，点「完成」(Done)。仅在信任来源且校验一致时，尝试启动后 1 小时内进入「系统设置 → 隐私与安全性 → 安全性」，找到 OrbitPad，点「仍要打开」(Open Anyway) 并按提示确认。若提示已损坏、含恶意软件或会损害电脑，请停止安装。

**If Apple can’t verify OrbitPad**, choose Done. Only if you trust the source and verified the checksum, go to System Settings → Privacy & Security within an hour, find OrbitPad under Security and choose Open Anyway. Stop for damage or malware warnings.

[安装、权限与回退 · Installation & rollback](Resources/Install.txt) · [Apple 官方说明 · Apple Support](https://support.apple.com/guide/mac-help/mh40616/mac)

### 快速上手 · Getting started

1. 点侧栏「新手引导」选择鼠标、键盘和各应用的首盘。跳过保留原设置。完成后点击「保存并应用」。练习期间暂停全局动作。
2. 「设置 → 全局设置」预览最近 10 份本机快照。恢复先进入草稿，可撤销。快照可能含明文宏、提示词和路径，请勿外传。输入总开关保持不变。
3. 从菜单栏暂停或恢复。全局设置可排除应用、开启原生全屏暂停和录入暂停快捷键（默认关闭，建议 ⌃⌥⇧Space）。全局暂停键在排除应用中仍然生效。
4. 「鼠标设置」可添加 8 个触发器。应用绑定优先，主组合保留。无修饰键的侧键或中键长按可选择保留单击。无法确认同一窗口、控件和指针位置时放弃补发。
5. 「滚轮设置」可新建 12 个调节器，在动作库分配音量、缩放或自定义方向。单击、Esc、切窗或停滚 3 秒退出。连续和惯性滚动直接通过。调节器仅限本机，不能随单盘导出。

**English** · This build is self-signed without Developer ID or notarization. Verify SHA-256, back up your settings, quit and keep the old app, then drag OrbitPad.app into Applications. Eject the image and open manually. Use Getting Started to practice, then Save & Apply. General settings provide private local history (10 revisions), exclusions, native fullscreen pause and an optional global pause shortcut that also works in excluded apps. Restores are drafts and keep the input switches. Mouse supports eight extra triggers. Short clicks require the same accessible control and window. Assign volume, zoom or up to twelve custom adjusters in Action Library. Use a discrete wheel. Click, switch windows, press Esc or wait three seconds to exit. Adjusters are local only.

[滚轮设置](docs/images/macos-settings.zh.png) · [动作库](docs/images/macos-library.zh.png) · [关于与更新](docs/images/macos-about.zh.png) · [Scrolling](docs/images/macos-settings.en.png) · [Action Library](docs/images/macos-library.en.png) · [About](docs/images/macos-about.en.png)

## 历史下载 · 0.4.1 Preview · Build 410

[下载 410 · Download for Apple silicon](https://raw.githubusercontent.com/charleszhang309/OrbitPad/80d99a5d8e46aa847b1ecf4ca9f3b84306ae005b/macos/downloads/OrbitPad-0.4.1-macOS-preview-arm64.dmg) · [SHA-256](https://raw.githubusercontent.com/charleszhang309/OrbitPad/80d99a5d8e46aa847b1ecf4ca9f3b84306ae005b/macos/downloads/OrbitPad-0.4.1-macOS-preview-arm64.dmg.sha256)

适用于 Apple 芯片 Mac，macOS 14 或以上。下载后运行 `shasum -a 256 OrbitPad-0.4.1-macOS-preview-arm64.dmg`，与校验文件比对。退出并保留旧版，导出配置备份，将磁盘映像中的 OrbitPad.app 拖到「应用程序」，推出映像后手动启动。升级时可能需要重新授权。此包使用本地自签名，无 Developer ID 和 Apple 公证。若 macOS 阻止启动，请保留旧版或从源码构建，无需安装证书或修改系统信任设置。

在 ChatGPT 或 Codex 中先点入目标输入框。提示词和听写在光标处或选区末尾插入，保留已有文字，不自动发送。听写默认关闭。在「设置 → 键盘设置」绑定听写键并授权麦克风与语音识别。按住至出现听写提示再说话，松手转写，Esc 取消。仅使用本机识别。

**English** · Apple silicon, macOS 14 or later. Verify the checksum, back up your configuration, quit and keep the previous app, then drag OrbitPad.app to Applications and eject the disk image. This build is self-signed and has no Developer ID or Apple notarization. If blocked, keep the previous version or build from source. Optional on-device dictation is under Settings → Keyboard. Hold until listening starts, release to transcribe, or press Esc to cancel. Insertions preserve existing text. Send manually.

[验收记录](docs/ACCEPTANCE.md) · [更新与回退](docs/UPDATES.md)

macOS 开发分支 `macos/port` 基于 [v0.4.0 正式版](https://github.com/charleszhang309/OrbitPad/releases/tag/v0.4.0) 的提交 `ddd0bf2b5c67d003c93139e919ecb7a585867529`。Mac 源码、资源、脚本和测试均在 `macos/` 内。Windows Python 源码、测试、快捷键和发布流程保持原样。

## 历史下载 · Build 403

[下载 403 · Apple Silicon](https://raw.githubusercontent.com/charleszhang309/OrbitPad/2fee80bccd1d61a591bb2ae94907c0512b7ed818/macos/downloads/OrbitPad-0.4.1-macos-arm64.dmg) · [SHA-256](https://raw.githubusercontent.com/charleszhang309/OrbitPad/2fee80bccd1d61a591bb2ae94907c0512b7ed818/macos/downloads/OrbitPad-0.4.1-macos-arm64.dmg.sha256)

403 为手动下载的预览测试包，使用临时签名，未公证。全局输入和听写仍待真机验收。新版本可用控制中心安装 ChatGPT 四盘。请先保存并退出旧版，另外保留原应用和配置备份。升级后请检查系统授权，勿同时运行两个版本。

[版本记录](CHANGELOG.md) · [功能与限制](docs/STATUS.md) · [共享圆盘](docs/CROSS-PLATFORM.md) · [设备内听写](docs/VOICE.md) · [更新安全](docs/UPDATES.md)

**English** · Build 403 is an ad hoc signed, unnotarized preview for manual testing. The earlier DMG below is Build 401. In 403 open Applications → ChatGPT / Codex, choose wheels and click Add or Update, then Save & Apply. Edit prompts in Action Library. AI Layer and dictation are optional in Settings → Keyboard. No firmware changes are required.

## 历史下载 · 401

[下载 OrbitPad 0.4.0 macOS DMG](https://github.com/charleszhang309/OrbitPad/raw/refs/heads/macos/port/macos/downloads/OrbitPad-0.4.0-macOS-preview-arm64.dmg) · [SHA-256 校验文件](downloads/OrbitPad-0.4.0-macOS-preview-arm64.dmg.sha256) · [验收记录](docs/ACCEPTANCE.md)

此包适用于 Apple 芯片 Mac，部署目标为 macOS 14 或以上。使用本地 ad hoc 签名，未经过 Apple 公证，macOS 可能阻止从互联网下载的副本启动。请参阅 [Apple 的安全说明](https://support.apple.com/zh-cn/102445)，也可按[构建和测试](#构建和测试)说明从源码构建。

下载后可在文件所在目录运行以下命令，将结果与校验文件比对。

```bash
shasum -a 256 OrbitPad-0.4.0-macOS-preview-arm64.dmg
```

校验后打开 DMG，将 OrbitPad.app 拖到 Applications，推出磁盘映像，再从「应用程序」打开。请先退出并备份旧版。预览包不包含个人配置。首次启动采用松手留盘模式，ChatGPT 专用盘可按下方步骤另行添加。

## 使用方法

打开构建好的 `OrbitPad.app`。如需移入「应用程序」，请先退出应用，移动后从目标位置重新启动。菜单栏的四条竖线可以打开控制中心、切换鼠标和键盘、检查权限或退出。关闭控制中心后，程序仍在菜单栏运行。退出会移除监听和已注册的快捷键。

1. 在「设置 → 全局设置」查看当前应用的授权状态。需要时点击「前往授权」，只为正在使用的 OrbitPad 副本开启系统提示的辅助功能或输入监控。按 macOS 提示重新打开应用。未授权时可编辑、备份和练习，全局动作不会运行。
2. 全新安装跟随系统语言，鼠标开启，键盘关闭。默认按住前侧键 400 ms，松开后保留圆盘，左键执行。右键、Esc 或再次按呼出键取消。手势也可以在「设置 → 鼠标设置」切换。
3. 先点「圆盘设计 → 练习」。练习在窗口内模拟触发，左键可代替侧键，按住并左键确认时请用中键或侧键。练习不向系统发送动作。随后切换到其他应用试用全局手势，控制中心本身不作为执行目标。
4. 测试松手执行时，先等待圆盘出现，再移过中心区域，向目标方向移动后松开。指针可以移到外圈以外。移回圆心、原地松开或选中空扇区均取消。按住确认模式需要在按住呼出键时点左键。双击固定为留盘模式。滚轮可在换盘、选扇区和系统滚动间切换。
5. 前侧键按 macOS Button 4、后侧键按 Button 3、中键按 Button 2 处理。不同驱动可能交换或接管侧键。可在「设置 → 鼠标设置 → 录入按键」点击窗口内的侧键，按提示确认，再保存。左键和滚动绑定必须配合修饰键，建议备用 `⌃ + 中键`。绑定会占用所有鼠标的同一组合，默认包括单击。
6. 键盘总开关独立控制 `⌃⌥Space`，启用后在设计页右侧显示布局。开盘时左右键换盘，上下键选扇区，回车执行。数字键对应可见的编号扇区。Esc 取消。若组合键被其他程序占用，设置页会提示。无需独立键盘。

## 应用绑定

在目标应用窗口中呼出圆盘。「跟随前台应用切换」默认开启。Chrome 和 Safari 的首盘为「浏览器」，访达文件夹用「文件管理」，文本编辑用「编辑」。其他应用、访达桌面和无窗口状态使用「全局默认 → 常用操作」。未设置窗口和网站规则时，网页按浏览器匹配。窗口规则按需读取标题或类型。网站识别默认关闭，不读取聊天正文。

### ChatGPT / Codex · Build 410

1. 打开「应用管理 → ChatGPT / Codex」，确认已检测到应用。勾选主圆盘、编辑、项目导航、AI 助手中的任意组合，选择默认盘，点「添加或更新所选」，再「保存并应用」。现有单盘可继续使用。单个应用最多关联六盘。更新保留修改，重置会把原盘留在库中。
2. 两个视图共享规则。滚轮换盘，中心第 5 项需主动点击，指回圆心松手仍取消。带禁用符号的动作可在设计页替换。默认隐藏已知无效的查找快捷键。模型、推理强度和命令菜单经过本机按键确认，其余命令依赖可用菜单。功能以实际窗口为准。
3. 「动作库 → 提示词管理」支持搜索、分类、拖动排序、导入导出和绑定宏。提示词宏只可在插入前等待。仅在原窗口及聚焦的可写输入框仍可确认时填入。已有草稿时保留原文。使用后请自行核对。
4. 「设置 → 键盘设置」提供不发按键的 AI 层练习区。额外启用数字小键盘时，按住 2 临时进入，短按选模型，双击锁定，再按解锁。只识别数字小键盘键码，不区分物理设备。听写按键可单独指定，需主动授权。未授权不会自动请求。
5. 插件商店可管理内置盘或主动刷新 GitHub 目录。Windows 包只展示原数据，Office 部分操作提供独立的 Mac 映射。导入共享盘前仔细检查目标应用和重复名称。在「设置 → 全局设置」导出选中的共享盘。完整备份仅用于私人恢复。
6. 公开的 401 版仍为旧单盘实现，缺少以上新界面。要使用新功能，请从本分支构建或下载 501 预览包。

## 编辑与恢复

- 左侧选择「圆盘设计」。先选应用，再选圆盘，点击扇区或拖动交换。切换 4、6、8、10、12 扇区只改变可见位置。调色板按钮可改圆盘名称和主题色，右侧可单独指定名称、SF Symbols 图标、颜色、快捷键、内置动作、子圆盘或宏。子圆盘只允许一层。进入子圆盘后点击中心返回。
- 应用管理按 .app 的 Bundle ID 建立规则。每个应用关联 1–6 个圆盘。首个为默认，应用内临时换盘后可记住选择，保存配置后重置。桌面、无窗口和未配置应用回到全局首盘。普通访达文件夹有单独规则。暂停自动切换会使用全局设置。共享圆盘的修改会影响所有关联应用，可先复制再改。
- 动作库支持单行文本、Mac 快捷键、HTTP(S) 网址、本地常用文档、目录和 .app。无 shell 命令或参数。宏支持 1–50 步、10–60000 ms 等待、应用限制、步骤调整和单步／全量预览。相邻非等待步骤间隔 180 ms。点击「开始测试」后，在 4 秒内切到空白测试窗口。宏会锁定首个确认的外部窗口。Esc、窗口切换、配置更新或权限失效会中止。输入已发出不代表目标应用已完成动作。
- `⌘K` 搜索，`⌘S` 保存，使用工具栏箭头撤销和重做。切页保留草稿，关闭或退出会询问。两项总开关即时单独保存，其他修改在「保存并应用」后才进入全局运行时。连续编辑暂停约 0.85 秒后，将有效草稿存为本地 draft.json。异常退出后在全局设置中选择恢复或丢弃。最后一次写入前的更改、无效编辑和磁盘写入失败时的更改可能丢失。
- 本机配置为 `~/Library/Application Support/OrbitPad/macOS/pad.json`。每次保存变更前在同级 `Snapshots/` 保存原件，原子写入成功后保留最近 10 份有效快照。文件被其他程序修改时停止保存。可先导出草稿，再重新载入。恢复备份也先进入草稿。备份可能含路径、宏和明文，注意保密。`backups/` 中的导入前备份、升级备份及旧版备份不参与轮换。
- Mac 配置有独立的 `orbitpad-macos-1` 格式标识，沿用 schema 4、双元素扇区、稳定名称、规则与附加盘索引、OD/OX/OM/OR/OW 动作标识。Mac 原生键使用 MK 前缀。保存时保留未知字段。可导入 Windows 0.4 和 0.5 的 schema 4 配置或 `orbitpad-wheel-1` 共享盘。只转换已知 Mac 动作与可映射规则。原始 Windows 文档封存于本地配置中，原始快捷键、程序路径、专用宏、图片图标、硬件映射均不执行。不能用 Mac 配置覆盖 Windows 的 pad.json。仅导入可信的 JSON，文件上限 8 MiB。

## 构建和测试

目标为 macOS 14 或以上，使用当前主机架构，Swift 5 语言模式，依赖系统 AppKit、SwiftUI、CoreGraphics、ApplicationServices 和 Carbon 热键 API。建议安装完整 Xcode。SDK 27 的 SwiftUI 宏需要完整 Xcode 的平台插件，本机的独立命令行工具不含该插件。脚本优先尊重 DEVELOPER_DIR，当前只选中命令行工具时会在本次构建中选用 Xcode.app 或 Xcode-beta.app。不会修改全局 xcode-select。没有 Python、Node、第三方库或网络下载步骤。从仓库根目录运行。

```bash
./macos/build.sh
open macos/build/OrbitPad.app --args --studio
./macos/test-preview.sh
```

若希望从个人应用目录运行，首次将构建命令换成下面的命令，并只打开这一份副本。

```bash
./macos/build.sh --install
open "$HOME/Applications/OrbitPad.app" --args --studio
```

如已在登录钥匙串创建仅用于本机的代码签名身份 `OrbitPad Local Signing`，使用 `ORBITPAD_LOCAL_SIGNING=1 ./macos/build.sh`。同名身份缺失或不唯一时停止。首次变更签名可能需要重新授权。证书和私钥不得提交到仓库。自签名不能替代 Developer ID 或公证，跨版本权限延续需真机验证。

构建脚本将编译结果写到 `macos/build/OrbitPad.app`，默认使用本地 ad hoc 签名并校验包。未用分发证书，未公证。安装选项不会覆盖个人应用目录中已有的同名应用。请先退出旧版，再选择要使用的副本。重新构建后系统可能要求重新确认权限。脚本不操作系统权限、登录项或硬件。定向测试使用 `Tests/Preview403.swift`，输出 `macos/build/preview-403.txt`。可额外传入已下载的插件目录与 Office JSON 文件，路径相对 macos/。

需要制作磁盘映像时，构建应用后运行 `./macos/package-dmg.sh`。脚本使用现有应用生成对应架构的 DMG 和 SHA-256 文件，输出到 `macos/build/`，不会覆盖仓库里已经提供的下载文件。

## 维护入口

- `Sources/Core` 包含配置、兼容导入、草稿、动作解析、手势状态及几何。扇区顺序沿用 `studio_schema.py`，输入编号沿用 `pad_mouse.py`，应用分组和保存语义参考 `studio_session.py`。
- `Sources/Desktop` 管理应用生命周期、会话事件过滤、可选热键、目标窗口校验、浮层和分步执行。仅在已授权时通过 [CGEvent tap](https://developer.apple.com/documentation/coregraphics/cgevent/tapcreate(tap:place:options:eventsofinterest:callback:userinfo:)) 处理指定输入，并用 [NSWorkspace 激活通知](https://developer.apple.com/documentation/appkit/nsworkspace/didactivateapplicationnotification) 及 AX 窗口对象复核目标。[postToPid](https://developer.apple.com/documentation/coregraphics/cgevent/posttopid(_:)) 限定进程。无法确认可执行窗口时不发送。未请求屏幕录制权限。
- `Sources/Studio` 包含控制中心、练习、动作库和设置。绘制与运行时共用同一套几何与 SwiftUI 矢量视图。应用图标复用项目原有的四条竖线标记。
- 快捷键依据、测试覆盖和已知限制见 [验收说明](docs/ACCEPTANCE.md)。
