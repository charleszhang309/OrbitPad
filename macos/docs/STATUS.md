# OrbitPad macOS · 0.4.1 Preview

## 410 公开预览 · 源码、手动下载和预览更新清单

[下载 410 · Download for Apple silicon](https://raw.githubusercontent.com/charleszhang309/OrbitPad/80d99a5d8e46aa847b1ecf4ca9f3b84306ae005b/macos/downloads/OrbitPad-0.4.1-macOS-preview-arm64.dmg) · [SHA-256](https://raw.githubusercontent.com/charleszhang309/OrbitPad/80d99a5d8e46aa847b1ecf4ca9f3b84306ae005b/macos/downloads/OrbitPad-0.4.1-macOS-preview-arm64.dmg.sha256)

Apple 芯片，macOS 14 起。本地自签名，未经 Apple 公证。仅手动安装。

409 中文、英文和混合长句正常，静音无输入。快速单击出现听写提示，Esc 取消后触发原侧键命令。410 快速单击、Esc 取消、再次长按中文听写和切换应用取消均已通过。409 到 410 在本机沿用同一独立签名，四项授权均保留。详见[分版本验收记录](ACCEPTANCE.md)。

## 409 按键状态检查

按住听写用物理按键状态检查是否丢失松手事件。408 的光标插入设计保持不变。未公证，不提供自动安装。

## 历史记录 · 408 验收时的状态

光标插入是 [macOS 平台设计](CROSS-PLATFORM.md)。听写权限和中文设备内识别就绪，后侧键实测在按住时提前取消，阻塞发布。详见[验收记录](ACCEPTANCE.md)。

408 本地版允许在 ChatGPT / Codex 当前聚焦的可编辑输入框中插入提示词、技能符号或听写结果，包括搜索框。请先确认焦点。已有草稿、占位或预测文字不影响准入。默认在光标处插入，有选区时先将光标移到选区末尾。不会自动发送。 用户已在 Codex 真机确认「分析问题」在空框、有草稿、选中部分文字三种情况下均成功插入一次，未发送。多行与听写仍待验收。以下表格记录旧包。

**[403 测试包](https://raw.githubusercontent.com/charleszhang309/OrbitPad/2fee80bccd1d61a591bb2ae94907c0512b7ed818/macos/downloads/OrbitPad-0.4.1-macos-arm64.dmg) 保留用于回退。** 当时的更新清单为 401。本页下半部分保留原包的实测记录。新包请结合 [验收清单](ACCEPTANCE.md)、[跨平台规范](CROSS-PLATFORM.md)、[听写限制](VOICE.md) 和 [更新策略](UPDATES.md) 查看。

| 项目 | 401 | 403 候选 | 证据与边界 |
| --- | --- | --- | --- |
| 关于与更新 | 占位提示 | 真实版本、双语历史、架构和渠道过滤、可关闭的启动检查、校验下载、手动安装 | 402 成功读取公开 401 清单。无更高版本可做真实升级 |
| 鼠标 | A/B/C/D，默认 A | 保留 D，改进重复事件、双击、激活、休眠恢复 | 403 四模式均在文本编辑通过基础真机操作，逐模式重启待测 |
| ChatGPT | 可选单盘 | 主盘、编辑、项目、AI 助手。更新保留自定义项 | 共享 com.openai.codex，未识别独立视图 |
| 提示词与听写 | 无 | 多行文本、分类、搜索、稳定引用、仅空白编辑器插入、Apple 设备内识别 | 已有草稿保护通过，空白框填入失败，未录音 |
| AI 组合键 | 无 | 小键盘可选、模拟器、热键及鼠标听写 | 不识别物理设备身份，无固件或驱动操作 |
| 共享 | 受限导入 | 35 个 OD 映射、单盘双向交换、冲突选项、备份 | Mac 上跑 Windows Python 配置模块。私有宏和设备配置不跨平台执行 |
| 插件 | 本地动作 | 内置预设、远程 JSON 目录、SHA-256、Office 部分映射 | Adobe 仅查看。VS Code、Lightroom Classic 无核验预设。Word、Excel、PowerPoint 未实机验证 |
| 发布 | arm64 临时签名 | arm64 临时签名 | 无 Intel 真机、通用包、Developer ID、公证、独立更新签名或自动替换 |

### ChatGPT / Codex 可用性

- 用户在当前桌面应用确认了命令菜单 ⇧⌘P、模型 ⌃⌘M、推理强度 ⌃⇧M。前者还有 401 真机侧键记录。403 已确认滚轮换盘及模型、推理强度菜单。组合键层待实测。
- 置顶对话 1/2、搜索 ChatGPT、查找和替换保留位置但停用。⌘F 在用户窗口无效。其他菜单动作要求当前应用公开的同名、同键、可用菜单项，缺失时停止。菜单匹配仅覆盖部分中英文名称。[命令参考](https://learn.chatgpt.com/docs/reference/commands)
- 选区截图打开系统截屏工具，由用户自行选择范围。技能入口尝试向空白编辑器插入 $，不保证出现技能菜单。提示词与技能前仅允许等待。界面未提供可靠的编辑器标识、字符数、可写选区或焦点时会拒绝执行。
- 本机选择区域截图和启动指定应用均需主动触发。AI 助手层不会把主键盘数字映射为触发键。主键盘数字在开启键盘控制且圆盘已打开时仍用于选扇区。

### 界面

[关于与更新 · 中文](images/macos-about.zh.png) · [About & Updates](images/macos-about.en.png) · [插件商店 · 中文](images/macos-plugins.zh.png) · [Plugin Store](images/macos-plugins.en.png)

---

# OrbitPad 0.4.0 Preview · macOS

2026-12-30 · 构建 401 · [预览版源码](https://github.com/charleszhang309/OrbitPad/tree/41be6a085a39c1ef9caa09845578626a6d65dc1d/macos) · [安装和构建说明](../README.md) · [第一阶段验收记录](ACCEPTANCE.md)

**只需一只鼠标即可使用。** 全新安装默认开启鼠标、关闭键盘。前侧键长按 400 毫秒后松手留盘，左键确认。下方演示启用了可选的「松手执行」模式，并另行添加了 ChatGPT 预设。

**English summary.** This Apple silicon preview runs in the menu bar. By default, holding the forward button for 400 ms opens the wheel and releasing it leaves the wheel open for a click. The [English demo](images/macos-demo.en.gif) uses Release to Run and an optional ChatGPT shortcut wheel. We verified side-button gestures in Safari, TextEdit and ChatGPT on one M2 Max Mac. The app has an ad hoc signature and no Apple notarization. Intel builds, automatic updates and dedicated keypads are unavailable.

![长按前侧键呼出 Safari 圆盘，滚动换盘，松手新建标签页，再切到 ChatGPT 选择命令菜单](images/macos-demo.zh.gif)

## 展示素材 · Media

| 内容 | 简体中文 | English |
| --- | --- | --- |
| 圆盘设计 | [Safari 浏览器盘](images/macos-design.zh.png) | [Wheel Designer](images/macos-design.en.png) |
| 鼠标设置 | [前侧键与松手执行](images/macos-mouse.zh.png) | [Mouse settings](images/macos-mouse.en.png) |
| 自定义宏 | [复制并查找](images/macos-macros.zh.png) | [Macro editor](images/macos-macros.en.png) |
| 应用管理 | [Safari 的三个关联盘](images/macos-apps.zh.png) | [Applications](images/macos-apps.en.png) |
| ChatGPT 运行画面 | [命令菜单扇区](images/macos-chatgpt.zh.png) | [Live ChatGPT wheel](images/macos-chatgpt.en.png) |
| 同一扇区的主题对照 | [浅色](images/macos-light.zh.png) · [深色](images/macos-dark.zh.png) | [Light](images/macos-light.en.png) · [Dark](images/macos-dark.en.png) |
| 14 秒循环演示 | [GIF · 1.55 MB](images/macos-demo.zh.gif) | [GIF · 1.69 MB](images/macos-demo.en.gif) |
| 14 秒带说明视频 | [MP4](images/macos-demo.zh.mp4) | [MP4](images/macos-demo.en.mp4) |
| 原速无字幕素材 | [MP4 · 10.37 秒](images/source/macos-demo-source.zh.mp4) | [MP4 · 10.53 s](images/source/macos-demo-source.en.mp4) |

控制中心截图来自运行中的应用，裁去系统标题栏。全部 PNG 为 1160 × 770，按本机 1× 原生像素保留。演示配置使用示例宏、扇区配色和 150% 浮层缩放。ChatGPT 运行截图取自实体鼠标录屏。

录制仅采集 OrbitPad 浮层和鼠标指针，不含网页、聊天、其他窗口或声音。无字幕 MP4 按原速拼接两次呼出，去掉了两次之间的等待。展示版为 1280 × 720，加入背景、应用名称和操作说明，调整了停留时间。画面展示选中和收盘，Safari 新标签页的实际结果由操作者确认。

## 已在真机确认

测试环境为一台 Apple M2 Max Mac，macOS 27.4，单屏 2560 × 1440。长按阈值设为 400 毫秒，未测量设备实际延迟。

| 场景 | 观察结果 | 证据范围 |
| --- | --- | --- |
| 启动与权限 | 菜单栏程序和原生控制中心可运行。手动开启辅助功能和输入监控后，系统显示鼠标监听已启用 | 应用与系统状态 |
| 文本编辑 | 前侧键长按后移回圆心松开可取消。向上越过外圈松开可全选文稿 | 实体鼠标，另在文稿中看到选区 |
| Safari | 长按呼出浏览器盘，滚轮切到其他盘再切回，向上选择「新标签页」并松开。英文录制时只新增一个标签页 | 双语实录，新增数量由操作者确认 |
| 切换应用 | 从 Safari 切到 ChatGPT 后再次长按，出现 ChatGPT 专属盘。右移高亮命令菜单 | 双语实录。两次呼出之间已收盘 |
| ChatGPT 命令菜单 | 此前单独验收时，右移越过外圈并松开，实际打开了命令菜单 | 实体鼠标与直接按键均由操作者确认 |
| 全局默认 | 试用未发现异常 | 操作者反馈，未逐个测试扇区 |
| 编辑器 | 中英文、深浅色、应用关联、鼠标设置和宏步骤显示正常。拖动交换扇区、撤销与示例宏预览已观察到结果 | 真实窗口操作。练习区操作和预览不发送输入 |

**直接按键验证。** 在 Safari 和 Chrome 中分别试过新建、上一个和下一个标签页。Safari 用 ⌃⇧Tab 和 ⌃Tab，Chrome 用 ⌥⌘← 和 ⌥⌘→。访达试过新窗口、下载目录、上级目录、后退、前进和前往文件夹。文本编辑试过粗体、斜体、下划线和查找。这里只确认目标应用响应这些键位，实体侧键的执行结果以上表为准。

**模拟验证。** [核心测试](../Tests/PhaseOne.swift) 在预览构建时通过 19 组，失败 0 组，覆盖手势、几何、路由、动作预检、配置和兼容导入。[ChatGPT 配置比对](../Tests/ChatGPTProfile.swift) 另行通过。两者均不操作实体外设，也不验证目标应用的最终效果。

## 默认应用规则

[新配置](../Sources/Core/Model.swift) 内有五个圆盘，四条应用规则。表中每行从默认盘开始，随后为可滚动切换的圆盘。应用内切换后会临时记住选择，重新应用配置后重置。

| 前台目标 | 圆盘顺序 |
| --- | --- |
| Safari、Google Chrome | 浏览器 → 常用操作 → 编辑 |
| 访达文件夹 | 文件管理 → 常用操作 |
| 文本编辑 | 编辑 → 文本与格式 → 常用操作 |
| 桌面、无窗口、未配置应用或暂停跟随 | 全局默认，常用操作 → 编辑 |
| 新版 ChatGPT 桌面应用，另装预设后 | ChatGPT |

匹配按应用 Bundle ID 和窗口状态进行。网页中的 ChatGPT 沿用浏览器盘。无法确认操作目标时，即使显示全局盘也不会发送输入。

## ChatGPT 与 Codex

测试机上的 ChatGPT 26.1218.102019 通过 `com.openai.codex` 匹配。该应用内的 ChatGPT 和 Codex 视图共用**一个可选圆盘，含八个快捷键扇区**。没有单独的 Codex 圆盘或视图识别。全新安装 DMG 后需按[添加预设的步骤](../README.md#可选的-chatgpt-预设)运行[预设工具](../Tools/ChatGPTWheel.swift)。未添加时沿用全局默认。

| 方向 | 动作 | 键位 | 实际验证 |
| --- | --- | --- | --- |
| 上 | 新建对话 · New Chat | ⌘N | 待验证 |
| 右上 | 下一对话或标签 · Next Chat | ⌃Tab | 待验证 |
| 右 | 命令菜单 · Commands | ⇧⌘P | 已在 ChatGPT 中用侧键打开 |
| 右下 | 推理强度 · Effort | ⌃⇧M | 待验证，依赖当前视图 |
| 下 | 最近使用的模型 · Models | ⌃⌘M | 待验证 |
| 左下 | 选择项目 · Projects | ⌥⇧⌘O | 待验证，依赖当前视图 |
| 左 | 切换侧栏 · Sidebar | ⌘B | 待验证 |
| 左上 | 上一对话或标签 · Prev Chat | ⌃⇧Tab | 待验证 |

⌘F 在测试窗口无反应，已排除。八个动作各发送一次组合键。此预设不读对话或草稿，不填入提示词，不听写，不发送消息。Codex 视图中的效果尚未独立验收。

## 已实现，仍待真机验收

| 功能 | 尚需验证的部分 |
| --- | --- |
| 鼠标手势 | 默认松手留盘、按住并左键确认、双击留盘、组合键和滚动呼出。还需确认右键、Esc、再次触发取消，以及关闭圆盘后普通滚动与拖选 |
| 切换与失焦 | 在盘已打开时切换应用或同一应用内的窗口，确认自动关盘和停止执行。核对访达桌面与文件夹的区别、Chrome 侧键、滚轮选扇区和反向滚动 |
| 编辑与动作 | 4、6、8、10、12 扇区、每应用最多六盘、共享与复制、一级子盘。动作库支持快捷键、单行文本、网址、本地文档、目录和应用。仍需逐项核对目标应用响应 |
| 宏与配置 | 1 至 50 步宏、等待、单步和完整测试。需核实真实输入、Esc 中断、切窗保护，以及实际配置导入、导出和备份恢复 |
| 键盘 | 独立开关、⌃⌥Space 呼出、方向键导航、数字键、回车和 Esc 的完整操作 |
| 显示 | 已实现矢量绘制、根据指针选屏和边缘避让。2× Retina、混合缩放多屏、屏幕四角及全屏空间尚未在对应环境中验收 |

详见[手势与窗口处理](../Sources/Desktop/Runtime.swift)、[目标校验](../Sources/Desktop/Target.swift)和[动作定义](../Sources/Core/Actions.swift)。

## 与 Windows 0.4.0 的差异及未实现项

| 项目 | [Windows 0.4.0](../../README.zh-CN.md) | macOS 0.4.0 Preview |
| --- | --- | --- |
| 运行方式 | Windows 压缩包、托盘、可选登录自启 | Swift、SwiftUI 和 AppKit 菜单栏应用。需要手动授予辅助功能和输入监控权限，无登录自启集成 |
| 匹配和快捷键 | Windows 程序规则和键位 | Bundle ID、前台窗口与 Mac 专用动作表。按目标应用区分快捷键 |
| 配置 | Windows schema 4 和共享盘 | 独立的 `orbitpad-macos-1`。可导入 v4 配置和共享盘，转换已知动作及部分规则。Windows 原始键序列、路径、专用宏、图片图标和设备映射不直接生效。[导入实现](../Sources/Core/Storage.swift) |
| 插件与 Codex | 可刷新预设目录，提供 Codex 组合层和受保护的提示词操作 | 仅本地导入和 Mac 动作。远程目录、输入框识别、空草稿保护、提示词插入、听写和组合层均未接入 |
| 独立小键盘 | 已映射的 USB NOVA KINE 有真机记录，通用 VIA 以模拟验证为主 | NOVA KINE、VIA 未接入。独立小键盘入口禁用，当前构建不读写设备配置 |
| 更新 | 可检查 GitHub 更新、下载并核对摘要 | 检查更新入口禁用，无自动检查、下载或安装。需手动更新 |

Adobe SDK 和 Wooting SDK 集成已暂停。Windows 端的 Adobe 预设通过快捷键工作。

## 安装包、架构与签名

[Apple 芯片 DMG](../downloads/OrbitPad-0.4.0-macOS-preview-arm64.dmg) · [SHA-256](../downloads/OrbitPad-0.4.0-macOS-preview-arm64.dmg.sha256) · [构建脚本](../build.sh)

- 预览包只含 `arm64`。部署目标为 macOS 14.0，实测系统为 27.4。未在 macOS 14 上完成验收。
- **Intel Mac 不能使用现有 DMG。** 构建脚本使用当前主机架构，尚未验证 `x86_64` 编译或运行，也未提供通用二进制包。
- 包内应用使用本地 ad hoc 签名，未用 Developer ID 签名，未经过 Apple 公证。已有记录确认磁盘映像、摘要和应用签名校验通过，包内应用与测试机上运行的副本一致。其他 Mac 从网络下载后首次启动仍待验证，系统可能拦截。

## 已知问题与使用限制

- 「关于与更新」仍显示本地开发版和「Mac 版暂未发布」。当前仅提供分支预览包。[界面文案与禁用项](../Sources/Studio/About.swift)
- 同一触发组合会占用所有鼠标的对应输入，包括侧键短按。驱动可能交换或接管前后侧键，可在鼠标设置中录入实际按键。
- 控制中心未激活时曾有一次自动点选和拖动未生效，激活窗口后重试成功。Chrome 空白页的 ⌘L 焦点结果尚未确认。
- 快捷键按 ANSI 虚拟键码处理，输入法、键盘布局、应用版本和自定义快捷键可能影响结果。共享圆盘的改动会影响其他关联应用。
- 配置和备份可能含本地路径、宏文本以及导入的原始 Windows 数据。备份不会自动清理。请勿公开个人配置或用 Mac 配置覆盖 Windows 文件。

下一步优先补齐鼠标、失焦保护和多屏验收，再评估 ChatGPT 与 Codex 输入框集成、已映射的 NOVA KINE 和通用 VIA。硬件阶段先做模拟与只读识别。
