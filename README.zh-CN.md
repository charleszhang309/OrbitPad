<div align="center">

# OrbitPad

**随应用切换的快捷圆盘，支持 Windows 和 macOS。**

[英文版](README.md) · **简体中文**

[下载](#下载) · [Windows 演示](#windows-快速上手) · [macOS 演示](#macos-快速上手) · [硬件指南](docs/hardware.md) · [反馈问题](https://github.com/charleszhang309/OrbitPad/issues/new) · [MIT 开源协议](LICENSE)

</div>

按住鼠标侧键，常用操作就出现在光标旁。切到浏览器可以新建标签页，切到文本编辑器，同一位置就能用来全选。你可以为每个应用设计多套圆盘，用滚轮切换。只用鼠标就能上手。

## 下载

| 平台 | 系统要求 | 下载与安装 |
| --- | --- | --- |
| Windows 0.8.0 正式版 | Windows 10 / 11，x64 | [下载 ZIP](https://github.com/charleszhang309/OrbitPad/releases/download/v0.8.0/OrbitPad-windows-x64.zip) · [SHA-256](https://github.com/charleszhang309/OrbitPad/releases/download/v0.8.0/OrbitPad-windows-x64.zip.sha256) · [发布说明](https://github.com/charleszhang309/OrbitPad/releases/tag/v0.8.0) · [使用指南](#windows-快速上手) |
| macOS 0.7.0 正式版 · 510 | macOS 14 或更高版本，Apple 芯片 | [下载 DMG](https://github.com/charleszhang309/OrbitPad/releases/download/macos-v0.7.0/OrbitPad-0.7.0-macos-arm64.dmg) · [SHA-256](https://github.com/charleszhang309/OrbitPad/releases/download/macos-v0.7.0/OrbitPad-0.7.0-macos-arm64.dmg.sha256) · [使用指南](#macos-快速上手) |

两个平台默认都用鼠标前侧键呼出圆盘。按住 **400 毫秒**，松手后左键选择。下方两段演示都开启了可选的**松手执行**，指针越过外圈仍可选择，移回圆心松手即可取消。

[更新日志](CHANGELOG.md) · [全部发行版](https://github.com/charleszhang309/OrbitPad/releases)

## OrbitPad 能做什么？

把常用命令放在光标周围，按方向选取。你可以从一套通用圆盘开始，再给经常使用的应用分配专属操作。

| 使用场景 | 圆盘里的操作 |
| --- | --- |
| 浏览网页 | 切换标签页、恢复刚关闭的标签页、调整网页缩放 |
| 编辑文档 | 复制、纯文本粘贴、查找、撤销 |
| 处理表格 | 在 Excel 中切换工作表、自动求和、筛选 |
| 执行重复工作 | 将多个快捷键串成宏，给它分配一个扇区 |

可以把同类动作固定在相同方向，例如始终向右前进、向左返回。同一个应用有多套圆盘时，打开后滚动鼠标滚轮即可换盘。想暂时停用快捷操作，可以从 Windows 托盘或 macOS 菜单栏暂停。

## Windows 圆盘使用指南

### 让圆盘透出背后的内容

打开 **设置 → 圆盘外观**，从午夜蓝、石墨灰、暮紫和深海绿中选一个主题。拖动 **背景透明度** 滑块，右侧预览会同步变化。想看清底下的表格，可以先试试 40%。即使调到 100%，文字、图标和选中提示也会保留。**整体不透明度** 会连同文字和图标一起调整。

![深海绿圆盘在 42% 背景透明度下的实时预览](docs/images/v07-appearance.zh.png)

点击 **保存并应用** 后，用鼠标在屏幕边缘呼出精简圆盘。圆盘会按可用空间缩小，扇区方向不变。回到屏幕中央重新打开，就会恢复设定尺寸。喜欢立即开关圆盘，可以开启 **减少动态效果**。

### 从模板开始

先在「圆盘设计」选择要使用圆盘的应用，再打开 **⋯ → 模板商店**。内置模板离线可用。点 **刷新 GitHub 目录** 可以获取 12 套 Office 和 Adobe 模板。搜索 Excel，核对「自动求和」和「筛选」，再点 **安装到草稿 → 保存并应用**。如果 Excel 名称已被占用，副本会自动命名为 Excel 2。

![模板商店中的 Excel 圆盘、快捷键和隐藏动作](docs/images/v06-gallery.zh.png)

### 分享前先看一眼

把单个圆盘 JSON 拖到控制中心，先核对预览和隐藏动作。未知的内置动作会停用并保留名称，导入失败不会改动草稿。**脱敏分享** 只保留可见的共享动作和配色，使用标准标签，去掉自定义图标和扩展。完整配置备份可能含有私人内容，请勿公开。

![网页圆盘的导入预览及跨平台兼容提示](docs/images/v06-preview.zh.png)

### 调整圆盘外观

在 **设置 → 圆盘外观** 中调整尺寸、强调色和整体不透明度。选择 100% 时圆盘最清晰，降低到 85% 可以透过圆盘看到下方内容。文字和图标也会一起变淡。用预览检查效果，再保存并应用。

### 按窗口或网站自动换盘

在 Windows 上进入「应用管理 → 窗口与网站」，点击「识别窗口」，在 3 秒内切到目标窗口。回来后可以查看草稿匹配的默认圆盘，选取稳定的标题片段创建规则，点击「保存并应用」生效。

指定圆盘的鼠标触发器优先。开启「跟随前台应用」后，依次匹配网站、窗口、应用和全局默认。同组按列表顺序取第一条命中规则。鼠标和键盘开盘都适用，数字模式与独立宏保持原设置。

「网站识别」默认关闭。开启后，仅在浏览器有适用的网站规则并开盘时，或主动预览时，在本机读取可见地址栏并提取域名。正在编辑地址或读取失败时，继续匹配窗口和应用。软件不记录浏览历史，主动保存的条件会随个人配置一起备份。

在「应用管理 → 窗口与网站 → 网站圆盘」选择预设，开启网站识别并保存。在「圆盘设计」选择 Chrome 或 Edge 即可编辑。ChatGPT 网页版支持搜索对话和选择推理强度，GitHub 支持在仓库找文件、在文件页切到永久链接，哔哩哔哩支持播放控制。GitHub 和哔哩哔哩请先点网页空白处或播放器。网站快捷键被禁用或改动时，浏览器可能接管快捷键。

## 平台对比

| 功能 | Windows 正式版 | macOS 正式版 |
| --- | --- | --- |
| 圆盘与宏 | 按应用换盘、编辑扇区、自定义宏 | 按应用换盘、编辑扇区、自定义宏 |
| 窗口与网站规则 | 窗口标题、类名，可选 Chrome 和 Edge 域名 | 窗口标题或类型，可选 Safari、Chrome 和 Edge 域名 |
| 滚轮调节 | 鼠标滚轮或兼容的小键盘旋钮 | 有刻度的鼠标滚轮，触控板和惯性滚动保持原行为 |
| 文本处理 | 选区、剪贴板、动态提示词和本地预览 | 暂未移植 |
| ChatGPT 与 Codex | 专属圆盘、AI 组合键层、空草稿保护 | 四套可选圆盘、光标插入、设备内听写 |
| 键盘 | Ctrl + Alt + Space，可选独立小键盘及 VIA 配置 | ⌃⌥Space，暂未接入独立小键盘和 VIA |
| 更新 | 在「关于与更新」中检查更新 | 选择正式版渠道，校验 DMG 后手动安装 |

## macOS 快速上手

![在 Safari 滚动换盘，松手新建标签页，再到 ChatGPT 选择命令菜单](https://raw.githubusercontent.com/charleszhang309/OrbitPad/4aa7d681e2e941fc5cf382d8342139067965694c/macos/docs/images/macos-demo.zh.gif)

早期预览版演示中，在 Safari 里滚动换盘，向上松手新建标签页。切到 ChatGPT 再呼出圆盘，向右松手打开命令菜单。[14 秒视频](https://raw.githubusercontent.com/charleszhang309/OrbitPad/4aa7d681e2e941fc5cf382d8342139067965694c/macos/docs/images/macos-demo.zh.mp4)

**从旧版升级**　在「关于与更新」中选择「正式版」，点击「检查更新」和「下载并校验」。已校验的 DMG 仍需手动安装。[更新与恢复说明](https://github.com/charleszhang309/OrbitPad/blob/b2eabe668d3c7ceec0f9d213ce558589d78adb33/macos/docs/UPDATES.md)

1. 在下载目录运行 `shasum -a 256 OrbitPad-0.7.0-macos-arm64.dmg`，与上表的校验文件比对。Build 510 使用本地自签名，无 Developer ID 签名，未经 Apple 公证，macOS 可能阻止启动。也可以[从源码构建](https://github.com/charleszhang309/OrbitPad/blob/b2eabe668d3c7ceec0f9d213ce558589d78adb33/macos/README.md#构建和测试)。
2. 升级前请备份配置，退出并保留旧版应用。打开 DMG，把 **OrbitPad.app** 拖到「应用程序」，推出磁盘映像后从「应用程序」启动。点击菜单栏的四条竖线打开控制中心。打开侧栏的「新手引导」选择输入方式和应用，练习后点「保存并应用」。练习不会向其他应用发送操作。
3. 在 **设置 → 全局设置** 查看权限。使用全局手势时按系统提示授予辅助功能或输入监控权限。切到 Safari，按住鼠标前侧键 **400 毫秒**，松开后左键选择操作。按 **Esc** 取消。
4. 再试试访达文件夹和文本编辑，观察圆盘如何随应用切换。可在 **设置 → 鼠标设置** 录入其他按键。用 **⌘K** 搜索，**⌘S** 保存。

**试试滚轮调节**　在「动作库」把「调节音量」或「调节缩放」分配到扇区。选中后滚动鼠标滚轮。点击、按 Esc、切换窗口或停滚 3 秒即可退出。音量调节需要输出设备支持主音量控制，Office 缩放需要能识别窗口里的缩放控件。

**找回旧配置**　在「设置 → 全局设置」中预览快照并恢复为草稿。恢复时鼠标、键盘总开关保持原状。快照可能含明文宏、提示词和本地路径，请勿公开分享。

**配置 ChatGPT 和 Codex**　进入「应用管理 → ChatGPT / Codex」，选择主盘、编辑、项目导航或 AI 助手，添加后保存。两个视图共用应用规则。网页版沿用浏览器规则。

**插入与听写**　先确认光标在目标输入框中，搜索框也可能接收文字。Mac 版保留原文，在光标处或选区末尾插入，不自动发送。听写默认关闭。在「设置 → 键盘设置」绑定按键并授权麦克风和语音识别。按住等到听写提示后说话，松开转写，Esc 取消。

**浏览模板**　可离线使用 9 套内置圆盘，刷新在线目录可查看 12 套 Office 和 Adobe 模板。安装前请核对快捷键。macOS 不支持 Access 模板。

**共享圆盘**　两端通过 `orbitpad-wheel-1` 交换 35 个通用动作。普通导出会拒绝本地调节器，两端的脱敏分享都只保留可见的通用动作和配色。仅在信任接收方时选择导出扩展。程序路径、私人宏和硬件映射留在本地。[跨平台说明](https://github.com/charleszhang309/OrbitPad/blob/b2eabe668d3c7ceec0f9d213ce558589d78adb33/macos/docs/CROSS-PLATFORM.md)

**验证范围**　Build 510 为正式版。网站圆盘于候选版 504 完成试用，未逐一验证所有浏览器和快捷键。混合缩放双屏、不同音频设备和 Office 版本仍需补测。[查看测试覆盖](https://github.com/charleszhang309/OrbitPad/blob/b2eabe668d3c7ceec0f9d213ce558589d78adb33/macos/docs/STATUS.md)

![在 Mac 控制中心编辑 Safari 圆盘](https://raw.githubusercontent.com/charleszhang309/OrbitPad/4aa7d681e2e941fc5cf382d8342139067965694c/macos/docs/images/macos-design.zh.png)

<details>
<summary>展开查看滚轮设置、动作库、鼠标、应用、宏、ChatGPT 和主题</summary>

| 滚轮设置 | 动作库 |
| --- | --- |
| ![滚轮设置](https://raw.githubusercontent.com/charleszhang309/OrbitPad/4aa7d681e2e941fc5cf382d8342139067965694c/macos/docs/images/macos-settings.zh.png) | ![动作库](https://raw.githubusercontent.com/charleszhang309/OrbitPad/4aa7d681e2e941fc5cf382d8342139067965694c/macos/docs/images/macos-library.zh.png) |
| **鼠标设置** | **应用管理** |
| ![前侧键与松手执行](https://raw.githubusercontent.com/charleszhang309/OrbitPad/4aa7d681e2e941fc5cf382d8342139067965694c/macos/docs/images/macos-mouse.zh.png) | ![Safari 关联的三个圆盘](https://raw.githubusercontent.com/charleszhang309/OrbitPad/4aa7d681e2e941fc5cf382d8342139067965694c/macos/docs/images/macos-apps.zh.png) |
| **自定义宏** | **ChatGPT** |
| ![复制并查找](https://raw.githubusercontent.com/charleszhang309/OrbitPad/4aa7d681e2e941fc5cf382d8342139067965694c/macos/docs/images/macos-macros.zh.png) | ![命令菜单扇区](https://raw.githubusercontent.com/charleszhang309/OrbitPad/4aa7d681e2e941fc5cf382d8342139067965694c/macos/docs/images/macos-chatgpt.zh.png) |
| **浅色主题** | **深色主题** |
| ![浅色界面](https://raw.githubusercontent.com/charleszhang309/OrbitPad/4aa7d681e2e941fc5cf382d8342139067965694c/macos/docs/images/macos-light.zh.png) | ![深色界面](https://raw.githubusercontent.com/charleszhang309/OrbitPad/4aa7d681e2e941fc5cf382d8342139067965694c/macos/docs/images/macos-dark.zh.png) |

</details>

[Mac 源码](https://github.com/charleszhang309/OrbitPad/tree/macos-v0.7.0/macos) · [安装与构建](https://github.com/charleszhang309/OrbitPad/blob/b2eabe668d3c7ceec0f9d213ce558589d78adb33/macos/README.md) · [功能状态、实测与已知限制](https://github.com/charleszhang309/OrbitPad/blob/b2eabe668d3c7ceec0f9d213ce558589d78adb33/macos/docs/STATUS.md)

## Windows 快速上手

![在 Codex、浏览器与 VS Code 之间切换快捷操作](docs/images/v04-demo.zh.gif)

以下截图、快捷键和设备说明适用于 Windows 版。

1. 在[发布页](https://github.com/charleszhang309/OrbitPad/releases/tag/v0.8.0)下载 Windows 压缩包，对照发布说明检查 SHA-256，完整解压后运行 **OrbitPad.exe**。当前构建未签名。
2. 首次启动时，可跟随新手引导选择输入设备、录入按键并练习开盘。选择默认值会打开「鼠标」、关闭「键盘」。呼出键默认为鼠标**前侧键**。如果希望保留浏览器前进功能，或鼠标没有侧键，可进入「设置 → 鼠标设置 → 录入按键」，试试 **Ctrl + 鼠标中键**，再点「保存并应用」。
3. 切到 Chrome 或 Edge。长按呼出键 **400 毫秒**，看到圆盘后松开，左键点击正上方就能新建标签页。再次呼出，滚动滚轮可以换盘。按右键或 Esc 取消，切换窗口也会自动关盘。
4. 双击托盘图标回到控制中心。在「设置 → 全局设置」里切换简体中文或英文。首次启动跟随 Windows 显示语言，非中文系统默认英文。升级会保留已有绑定。

## Windows 使用技巧

### 0.8.0 · 选中文字和剪贴板

在「动作库 → 选中文字」中将「处理选中文字」分配到扇区。选中一段文字后主动触发，预览中可选翻译、总结、代码审查等提示词，或在「剪贴板工具」中选择清理、去重、JSON 格式化等操作。每次转换均基于原文。检查结果后点「复制为纯文本」，再到目标应用手动粘贴。Esc 取消。选区依赖 Windows 辅助功能接口，不支持时可自行复制并使用「处理剪贴板」。

![本地预览总结提示词和选中原文](docs/images/v08-selection.zh.png)

**编辑和恢复。** 推荐按钮和下拉框显示同一操作。点「原文」可以重置预览。若你已手动编辑，切换操作或关闭前会请求确认，选「取消」保留编辑。转换失败时保留当前文字并停用复制和搜索，请重新选择有效操作。剪贴板忙时会短暂重试。复制纯文本会替换原有格式。

![剪贴板 JSON 格式化结果](docs/images/v08-clipboard.zh.png)

新建提示词时选择动态模式，例如 `请解释 {selection}`。支持 `{selection}`、`{clipboard}`、`{date}`、`{time}`、`{datetime}`、`{app}`、`{window}`、`{filename}` 和 `{filepath}`。文件变量需要在资源管理器中选中单项。固定提示词保留原行为。动态模式仅在触发时读取所需内容，输入和结果各限 32,768 字符，不保存内容历史，不修改草稿或自动发送。仅在点击 Bing 并确认后才会将预览文本交给浏览器搜索。

![用选区变量创建动态提示词](docs/images/v08-prompt.zh.png)

「模板商店 → 上下文操作」提供五套可选圆盘。「系统与文件」包含显示器切换、窗口居中、设置入口和文件工具。在此打开终端需要 Windows Terminal。锁屏和打开终端均需确认。 从圆盘切换窗口置顶时，状态提示会在圆心显示两秒。

![上下文操作分类中的五套可选模板](docs/images/v08-gallery.zh.png)

### 其他快捷操作

**滚轮调节器。** 在「动作库 → 滚轮调节器」将「调节音量」「调节缩放」或自定义调节器分配到扇区或独立按键。选中动作后，用鼠标或键盘滚轮连续调节。点击、按 Esc、切换窗口或停滚 3 秒即退出。重新打开圆盘时仍按原设置换盘或选择扇区。

![在动作库中分配音量、缩放和自定义调节器](docs/images/v05-adjusters.zh.png)

音量刻度来自 Windows 音频设备。缩放和快捷键仅提示方向或命令，不推算数值。在 Word、Excel 和 PowerPoint 中，选中「调节缩放」后将指针移到文档上并滚动即可，无需按住 Ctrl。支持的浏览器使用缩放快捷键。其他应用可在「设置 → 滚轮设置」分别指定上下滚的动作。调节器仅保存在 Windows 本地配置中，不随单个圆盘导出。

**一颗键打开编辑盘，另一颗键打开导航盘。** 在「设置 → 鼠标设置 → 额外触发器」点「添加触发器」，选择按键和可选修饰键，再选应用范围、目标圆盘和打开方式，保存后生效。相同组合优先匹配指定应用，再匹配所有应用。主触发器的按键组合始终保留。所有触发器共用长按时间和双击间隔。

**短按保留原功能** 默认关闭。单独使用侧键或中键时，可让长按打开圆盘，短按松手时补发一次原点击。仅当指针仍在前台窗口的同一控件上时补发。该选项不适用于拖动和双击触发。

在侧栏点「新手引导」可以重练。在「应用管理」添加排除项，在「设置 → 全局设置」查看快照、开启全屏暂停或暂停快捷键。托盘菜单可在本次运行中暂停快捷操作，也可启用 **Ctrl + Alt + Shift + 空格** 切换暂停状态。全屏检测也可能匹配视频播放器。快照含明文宏和提示词，请妥善保管数据目录。

## 为每个应用设计圆盘

![圆盘设计，左上选应用，右上选圆盘，右侧编辑动作](docs/images/v04-design.zh.png)

先选**应用**，再选或新建该应用的**圆盘**。每个应用最多关联六个圆盘，Windows 桌面、没有活动窗口时和未设置规则的应用（例如抖音客户端）使用全局默认盘。资源管理器的文件夹窗口沿用自己的规则。多个应用可以共用一个圆盘，改一次就都生效。想分别修改时，先复制一份。

- **圆盘设计**　点击扇区编辑，拖动交换位置。图标、颜色和子圆盘都能单独设置，支持 4、6、8、10、12 个扇区。
- **应用管理**　按程序关联圆盘、调整顺序、选定默认盘。在「设置 → 全局设置」里可以暂停自动切换。
- **动作库**　搜索常用动作，录入快捷键，插入文字，打开文件、程序或网址，也能保存自己的动作和提示词。
- **自定义宏**　组合最多 50 步。先预览，再测试单步或完整流程。倒计时结束后会向当前窗口发送真实输入，建议在空白文档中试用，按 Esc 可停止。
- **插件商店**　预览 Office 和 Adobe 的快捷键预设，导入本地预设，或从 [GitHub 目录](https://github.com/charleszhang309/kine-bridge-plugins)刷新。不同应用版本和键盘布局可能使用不同快捷键。

按 **Ctrl + K** 搜索，按 **Ctrl + S** 保存。切换页面会保留草稿。鼠标、键盘的总开关和登录自启设置即时生效。

![自定义宏，左侧管理宏，右侧编辑并测试步骤](docs/images/v04-macros.zh.png)

## 选择适合你的手势

| 鼠标设置 | 操作 |
| --- | --- |
| 长按留盘 · 默认 | 长按呼出，松手后保持打开。左键执行，再按一次呼出键、右键或 Esc 取消。 |
| 持续按住 · 需要左键确认 | 按住呼出键，指向扇区后单击左键执行。直接松开呼出键会取消。 |
| 持续按住 · 关闭左键确认 | 指向目标后松手执行一次。超出外圈仍按方向选择，移回圆心松手取消。 |
| 双击留盘 | 双击呼出，单击左键确认。 |
| 滚动呼出 | 按住修饰键，滚动或横向拨动一格呼出，左键确认。 |

![浅色主题下的鼠标输入和手势设置](docs/images/v04-mouse.zh.png)

可识别 Windows 的前后侧键、中键、右键、左键、上下滚动和左右横滚，可以搭配 **Ctrl、Shift、Alt**。左键和滚动方向至少需要一个修饰键。绑定会接管**所有鼠标**上相同的输入，包括已绑定侧键的单击。其他厂商专用键需要先映射为系统可识别的输入。在「设置 → 滚轮设置」里可以选择换盘、选择动作、关闭滚轮控制或反转方向。

## 可选的键盘和小键盘

打开「键盘」后，可使用 **Ctrl + Alt + 空格** 呼出圆盘，右侧也会出现「键盘布局」。首页默认仍编辑圆盘。已映射的小键盘可在数字输入和独立宏之间切换。为 Codex 添加 AI 助手并绑定组合层后，可短按保留原动作、长按临时切层、双击锁定。内置提示词会检查可访问的输入框是否为空，插入后不会自动发送。普通粘贴、自定义快捷键和宏需自行检查。

已在完成专用映射的 USB NOVA KINE 上进行过真机测试。轻按并**松开 Fn** 后再按 Print 可查看圆盘列表。切勿同时按住 Fn 和 Print，原厂组合可能重置键盘。开盘后 Scroll Lock 和 Pause 可直接换盘。改键前请看[硬件指南](docs/hardware.md)。

「设置 → VIA 设备」可读取匹配的设备定义，预览键位分配，也支持没有滚轮的布局。导入定义不会刷写固件。实际改键需另行确认，写入结果可能在设备断电后保留，请妥善保存原键位备份。通用 VIA 设备目前以模拟测试为主，蓝牙和 2.4G 尚未完成真机验收。

## 本地数据与更新

- 在「设置 → 全局设置」导出或恢复配置。备份可能含有本地路径、宏和明文提示词，请妥善保管，只恢复可信文件。设备键位另有独立备份。
- Windows 压缩包版使用 `%LOCALAPPDATA%\OrbitPad\data\pad.json`。旧版 KINE 安装可能使用 `%LOCALAPPDATA%\KINEBridge03\data`。首次保存 0.4 之前的配置时，原文件会备份到 `data\backups`。
- 「关于与更新」可检查 GitHub 上的更新版本，下载后核对摘要再重启。摘要用于检查文件完整性，仍需核对发布来源。
- OrbitPad 在本机处理 Windows 输入，并把操作发送到前台应用。检查更新和刷新预设时会访问 GitHub。打开网站或调用外部工具时，数据由对应应用处理。无需注册 OrbitPad 账号，压缩包不会安装 Codex 钩子。

## 从源码运行

使用 Windows PowerShell 和带 Tk 的 Python 3.12。先从托盘退出已运行的副本，再在可写的项目目录运行以下命令。

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r development/source/requirements.txt
.\.venv\Scripts\python.exe development/source/pad_center.py --edit
```

源码版将配置保存在 `development/data`。测试、打包与生成演示图的步骤见[贡献指南](CONTRIBUTING.md)。想要新的预设，欢迎[提交建议](https://github.com/charleszhang309/OrbitPad/issues/new)，附上应用版本、键盘布局和最常用的三个快捷键。

OrbitPad 是采用 [MIT 协议](LICENSE)的独立开源项目。随附组件适用各自的[第三方许可](docs/third-party.md)。
