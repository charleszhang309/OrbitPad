# OrbitPad for macOS

macOS 开发分支 `macos/port` 基于 [v0.4.0 正式版](https://github.com/charleszhang309/OrbitPad/releases/tag/v0.4.0) 的提交 `ddd0bf2b5c67d003c93139e919ecb7a585867529`。Mac 源码、资源、脚本和测试均在 `macos/` 内。Windows Python 源码、测试、快捷键和发布流程保持原样。

## 下载 Apple 芯片预览版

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
2. 全新安装跟随系统语言，鼠标开启，键盘关闭。默认按住前侧键 400 ms，松开后保留圆盘，左键执行。右键、Esc 或再次按呼出键取消。第一次启动加 `--personal` 会在没有现有配置时写入中文、前侧键、400 ms、松手执行。两种预设也可以在「设置 → 鼠标设置」切换。
3. 先点「圆盘设计 → 练习」。练习在窗口内模拟触发，左键可代替侧键，按住并左键确认时请用中键或侧键。练习不向系统发送动作。随后切换到其他应用试用全局手势，控制中心本身不作为执行目标。
4. 测试松手执行时，先等待圆盘出现，再移过中心区域，向目标方向移动后松开。指针可以移到外圈以外。移回圆心、原地松开或选中空扇区均取消。按住确认模式需要在按住呼出键时点左键。双击固定为留盘模式。滚轮可在换盘、选扇区和系统滚动间切换。
5. 前侧键按 macOS Button 4、后侧键按 Button 3、中键按 Button 2 处理。不同驱动可能交换或接管侧键。可在「设置 → 鼠标设置 → 录入按键」点击窗口内的侧键，按提示确认，再保存。左键和滚动绑定必须配合修饰键，建议备用 `⌃ + 中键`。绑定会占用所有鼠标的同一组合，包括单击。
6. 键盘总开关独立控制 `⌃⌥Space`，启用后在设计页右侧显示布局。开盘时左右键换盘，上下键选扇区，回车执行。数字键对应可见的编号扇区。Esc 取消。若组合键被其他程序占用，设置页会提示。无需独立键盘。

## 应用绑定

在目标应用窗口中呼出圆盘。「跟随前台应用切换」默认开启。Chrome 和 Safari 的首盘为「浏览器」，访达文件夹用「文件管理」，文本编辑用「编辑」。其他应用、访达桌面和无窗口状态使用「全局默认 → 常用操作」。网页按浏览器匹配。匹配过程不读取网页地址、窗口标题或聊天内容。

### 可选的 ChatGPT 预设

ChatGPT 的专用盘作为独立可选预设写入本机配置，正右方是命令菜单，正上方是新建对话。没有发送消息、代填提示词、授权或听写动作。应用内部的 ChatGPT 和 Codex 视图使用同一个 Bundle ID，部分功能受当前视图和用户自定快捷键影响。动作文字按添加时的语言保存，可以在设计页改名。

如需使用，请先确认已安装新版 `/Applications/ChatGPT.app`，在 OrbitPad 中开启「跟随前台应用切换」，保存配置并正常退出。从仓库根目录执行下列命令后重新打开 OrbitPad。工具复用应用自己的校验和备份机制，保留已有的 ChatGPT 规则或同名内部圆盘。若要撤销，可在「应用管理」移除 ChatGPT 的规则，或从「设置 → 全局设置」恢复添加前的备份。

```bash
mkdir -p macos/build
xcrun swiftc -swift-version 5 -parse-as-library -module-name ChatGPTWheelInstaller \
    macos/Sources/Core/*.swift macos/Tools/ChatGPTWheel.swift -o macos/build/ChatGPTWheelInstaller
./macos/build/ChatGPTWheelInstaller --apply
```

维护时可用 `xcrun swift macos/Tests/ChatGPTProfile.swift "添加前的备份路径" "添加后的配置路径"` 比较刚安装的预设与原始文件。该检查只读，核对八个方向、图标和默认规则，并检查原有配置是否完整保留。

## 编辑与恢复

- 左侧选择「圆盘设计」。先选应用，再选圆盘，点击扇区或拖动交换。切换 4、6、8、10、12 扇区只改变可见位置。调色板按钮可改圆盘名称和主题色，右侧可单独指定名称、SF Symbols 图标、颜色、快捷键、内置动作、子圆盘或宏。子圆盘只允许一层。进入子圆盘后点击中心返回。
- 应用管理按 .app 的 Bundle ID 建立规则。每个应用关联 1–6 个圆盘。首个为默认，应用内临时换盘后可记住选择，保存配置后重置。桌面、无窗口和未配置应用回到全局首盘。普通访达文件夹有单独规则。暂停自动切换会使用全局设置。共享圆盘的修改会影响所有关联应用，可先复制再改。
- 动作库支持单行文本、Mac 快捷键、HTTP(S) 网址、本地常用文档、目录和 .app。无 shell 命令或参数。宏支持 1–50 步、10–60000 ms 等待、应用限制、步骤调整和单步／全量预览。相邻非等待步骤间隔 180 ms。点击「开始测试」后，在 4 秒内切到空白测试窗口。宏会锁定首个确认的外部窗口。Esc、窗口切换、配置更新或权限失效会中止。输入已发出不代表目标应用已完成动作。
- `⌘K` 搜索，`⌘S` 保存，使用工具栏箭头撤销和重做。切页保留草稿，关闭或退出会询问。两项总开关即时单独保存，其他修改在「保存并应用」后才进入全局运行时。草稿在内存中，强制结束进程会丢失未保存内容。
- 本机配置为 `~/Library/Application Support/OrbitPad/macOS/pad.json`。覆盖前在同级 `backups/` 下保存原件，采用原子写入。文件被其他程序修改时停止保存。可先导出草稿，再重新载入。恢复备份也先进入草稿。备份可能含路径、宏和明文，注意保密。当前版本不自动清理备份。
- Mac 配置有独立的 `orbitpad-macos-1` 格式标识，沿用 schema 4、双元素扇区、稳定名称、规则与附加盘索引、OD/OX/OM/OR/OW 动作标识。Mac 原生键使用 MK 前缀。保存时保留未知字段。可导入 v0.4 Windows 配置或 `orbitpad-wheel-1` 共享盘。只转换已知 Mac 动作与可映射规则。原始 Windows 文档封存于本地配置中，原始快捷键、程序路径、专用宏、图片图标、硬件映射均不执行。不能用 Mac 配置覆盖 Windows 的 pad.json。仅导入可信的 JSON，文件上限 8 MiB。

## 构建和测试

目标为 macOS 14 或以上，使用当前主机架构，Swift 5 语言模式，依赖系统 AppKit、SwiftUI、CoreGraphics、ApplicationServices 和 Carbon 热键 API。建议安装完整 Xcode。SDK 27 的 SwiftUI 宏需要完整 Xcode 的平台插件，本机的独立命令行工具不含该插件。脚本优先尊重 DEVELOPER_DIR，当前只选中命令行工具时会在本次构建中选用 Xcode.app 或 Xcode-beta.app。不会修改全局 xcode-select。没有 Python、Node、第三方库或网络下载步骤。从仓库根目录运行。

```bash
./macos/build.sh
open macos/build/OrbitPad.app --args --studio
./macos/test.sh
```

若希望从个人应用目录运行，首次将构建命令换成下面的命令，并只打开这一份副本。

```bash
./macos/build.sh --install
open "$HOME/Applications/OrbitPad.app" --args --personal --studio
```

构建脚本将编译结果写到 `macos/build/OrbitPad.app`，使用本地 ad hoc 签名并校验包。未用分发证书，未公证。安装选项不会覆盖个人应用目录中已有的同名应用。请先退出旧版，再选择要使用的副本。重新构建后系统可能要求重新确认权限。脚本不操作系统权限、登录项或硬件。测试只编译核心逻辑及 `Tests/PhaseOne.swift`，输出 `macos/build/phase-one-tests.txt`。

需要制作磁盘映像时，构建应用后运行 `./macos/package-dmg.sh`。脚本使用现有应用生成对应架构的 DMG 和 SHA-256 文件，输出到 `macos/build/`，不会覆盖仓库里已经提供的下载文件。

## 维护入口

- `Sources/Core` 包含配置、兼容导入、草稿、动作解析、手势状态及几何。扇区顺序沿用 `studio_schema.py`，输入编号沿用 `pad_mouse.py`，应用分组和保存语义参考 `studio_session.py`。
- `Sources/Desktop` 管理应用生命周期、会话事件过滤、可选热键、目标窗口校验、浮层和分步执行。仅在已授权时通过 [CGEvent tap](https://developer.apple.com/documentation/coregraphics/cgevent/tapcreate(tap:place:options:eventsofinterest:callback:userinfo:)) 处理指定输入，并用 [NSWorkspace 激活通知](https://developer.apple.com/documentation/appkit/nsworkspace/didactivateapplicationnotification) 及 AX 窗口对象复核目标。[postToPid](https://developer.apple.com/documentation/coregraphics/cgevent/posttopid(_:)) 限定进程。无法确认可执行窗口时不发送。未请求屏幕录制权限。
- `Sources/Studio` 包含控制中心、练习、动作库和设置。绘制与运行时共用同一套几何与 SwiftUI 矢量视图。应用图标复用项目原有的四条竖线标记。
- 快捷键依据、模拟与实机记录、限制和下一阶段计划见 [验收说明](docs/ACCEPTANCE.md)。
