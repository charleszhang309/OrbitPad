# OrbitPad 跨平台圆盘与配置

## 0.5.1 · 窗口与网站 / Windows and sites

Mac 配置沿用 schema 4，缺失的 `context_rules` 和 `site_matching` 分别视为空数组和关闭。应用用 Bundle ID，窗口类型用 AXSubrole 或 AXRole，圆盘引用本机 ID。网站预设的 `web_preset` 仅在本机生效。显式域名规则优先于哔哩哔哩预设的裸域名回退。含 `OS:` 动作的圆盘不能共享。

Mac schema 4 defaults to no context rules and site recognition off. App identifiers, window types and wheel IDs are platform specific. Import and restore cannot enable site recognition from an off state. Explicit domains take precedence over the Bilibili preset alias. Neither site actions nor preset metadata extend `orbitpad-wheel-1`.

## 0.5.0 本地扩展

公共格式仍为 `orbitpad-wheel-1`。鼠标绑定、暂停设置、排除列表和调节器定义仅保存在 Mac 配置。含 `OD:dial_volume`、`OD:dial_zoom` 或 `OD:dial_user_*` 的扇区（包括隐藏位置）阻止整盘导出。

## macOS 输入设计差异 · 408 起

macOS 使用单一光标插入规则。空框正常插入，已有文字时在光标处插入，有选区时先折叠到选区末尾，保留原文。不读取草稿或占位内容，不根据预测文字判断空白，不覆盖、不删除、不自动发送。无法确认目标输入框、选区或原窗口时停止。空白与单个字符在本机辅助功能接口中都可能报告长度 1，因此不依赖字符数。此设计不引入跨平台策略字段，也不要求 Windows 改变行为。

[共享测试文件和预期结果](../Tests/fixtures/cross-platform/README.md)覆盖五种尺寸、35 个动作和两个拒绝映射案例。

本文对照 Windows 0.4.0 的 [圆盘模型](../../development/source/studio_schema.py)、[配置校验](../../development/source/pad_profiles.py)、[动作目录](../../development/source/pad_catalog.py) 和 Mac 的 [公开导出](../Sources/Core/Portable.swift)、[导入与备份](../Sources/Core/Storage.swift)、[导入预览](../Sources/Studio/Sharing.swift)。本次沿用 Windows 既有格式，未修改 Windows 源码或公共协议。

**只分享单个圆盘时，使用 `orbitpad-wheel-1`。** 别把完整配置、备份、草稿或提示词库当作公开文件。即使导出成功，也请检查圆盘名称和所有扇区标签，避免暴露姓名、客户或项目名称。

## 文件用途

| 文件 | 方向 | 当前行为 |
| --- | --- | --- |
| `orbitpad-wheel-1` | Windows ↔ Mac | 单盘交换，目标应用由接收方选择。导出文件为 UTF-8 JSON，遵守 Windows 1 MiB 读取上限。 |
| Windows `schema_version = 4`，无 `format` | Windows → Mac | 完整配置作为本地导入草稿。解析可识别的圆盘、绑定和外观，原始文档存入 `windows_source`。不把 Windows 程序路径、宏、键位、脚本或设备设置转成可执行操作。 |
| `orbitpad-macos-1`，`schema_version = 4` | Mac → Mac | 私人备份。保留本机动作、宏、应用规则、子盘、提示词、输入配置、导入来源和可扩展记录的未知字段。不能覆盖 Windows 的 `pad.json`。 |
| `orbitpad-prompts-1` | Mac → Mac | 独立明文提示词库，保存顺序、分类、图标和稳定 ID。提示词管理页也能手动导入 Windows v4 的 `prompts` 表，遇到同号异文会重新分配编号。请勿公开。 |

完整 Windows 配置导入会按来源重建圆盘列表，替换当前动作库和宏，并初始化 Mac 专属预设及助手状态。需要保留本机自定义项时，优先分享单个圆盘。导入时可检查草稿，保存并应用后生效。原有鼠标与键盘启用状态保持不变。

## 字段与转换边界

| 项目 | 共用格式与实际限制 |
| --- | --- |
| 名称 | 单盘使用 `name`，最多 48 个可见字符。Windows 创建圆盘时取前 14 个字符，并可能为重名项加序号。Mac 导出的扇区标签限 1–12 个可见字符，按 Unicode 码位计数。自动生成的英文 Chrome 历史和下载标签分别缩写为 `History`、`Downloads`。自定义标签超限会提示修改。名称及标签不能含路径分隔符。 |
| 位置、数量、顺序 | `slots` 的每项是 `[显示名, 动作 ID]`。基础键为 `8963214750/*`，大盘另用 `abcd`。Mac 公开导出写入全部 16 个位置，未分配项的动作为空串。`style.count` 控制外圈，4、6、8、10、12 个扇区从正上方顺时针分别为 `8624`、`893217`、`89632147`、`8a9632b147`、`8a96c32b14d7`。`5` 是圆心保留位。单盘文件不含应用内盘序。 |
| 配色与图标 | `style.accent` 和 `style.colors` 使用 `#RRGGBB`。Windows `icons` 是 PNG 缩略图数据，Mac 本地保留源文档。Mac 导出将 `icons` 置为空对象，显式 SF Symbols 覆盖保存在可选顶层 `macSymbols`。Windows 0.4.0 忽略该字段，再导出时不会带回。 |
| 应用与盘序 | 完整 Windows 配置按前六个固定盘加 `titles` 展开 `layers`，使用 `global_ring`、`rules` 和 `extras` 恢复已知关联及顺序。`chrome`、`explorer`、`notepad` 分别映射为 Google Chrome、访达和文本编辑。其他应用需手动匹配。Mac 以 Bundle ID 区分应用，应用显示名和安装路径不随单盘传递。 |
| 外观、手势和设备 | 单盘仅分享盘级外观。全局主题、鼠标按键、修饰键、手势、阈值、滚轮设置、键盘映射及硬件信息保留在各自平台。Windows 全量导入可读取默认扇区数量和盘级配色，沿用 Mac 输入设置。 |
| 宏、提示词和导航 | `OM:` 为宏，`OX:` 为自定义动作，`OP:P1` 等为提示词，`OR:` 和 `OW:` 分别指向子盘和指定圆盘。它们依赖本地库或盘 ID。单盘公开导出检查所有位置，包括隐藏位置，遇到本地引用、`MK:`、`OP:`、`LR:`、路径或未知动作就拒绝整次导出。请在副本中改绑。 |
| 未知数据 | 导入单盘时，原始 JSON 归档在本机配置的 `source_` 前缀字段下。无法转换的动作保留标签并停用。公开导出只重建允许的字段，不附带源文档、未知扩展、本机规则或其他盘的数据。完整备份可能含私人路径、明文和原始 Windows 数据。 |

## 语义动作表

Mac 识别下表中的 35 个精确别名，也直接接受对应的 `OD:` ID。表内每一行左右两列按位置一一对应。分享给 Windows 时写出 `OD:` ID。英文别名是 Mac 导入器接受的输入，Windows 0.4.0 未定义这些英文别名。

| 语义别名 | 共享 ID |
| --- | --- |
| `edit.copy`、`edit.paste`、`edit.cut` | `OD:copy`、`OD:paste`、`OD:cut` |
| `edit.undo`、`edit.redo`、`edit.select_all` | `OD:undo`、`OD:redo`、`OD:select` |
| `edit.find`、`edit.save`、`edit.print` | `OD:find`、`OD:save`、`OD:print` |
| `edit.paste_plain`、`edit.line_start`、`edit.line_end` | `OD:plain`、`OD:line_home`、`OD:line_end` |
| `edit.bold`、`edit.italic`、`edit.underline` | `OD:bold`、`OD:italic`、`OD:underline` |
| `window.minimize` | `OD:minimize` |
| `browser.new_tab`、`browser.next_tab`、`browser.previous_tab` | `OD:tab`、`OD:tab_next`、`OD:tab_prev` |
| `browser.address_bar`、`browser.refresh`、`browser.reopen_tab` | `OD:address`、`OD:refresh`、`OD:reopen` |
| `browser.back`、`browser.forward`、`browser.bookmark` | `OD:back`、`OD:forward`、`OD:bookmark` |
| `browser.zoom_in`、`browser.zoom_out` | `OD:zoom_in`、`OD:zoom_out` |
| `browser.history`、`browser.downloads` | `OD:history`、`OD:downloads` |
| `files.parent`、`files.properties`、`files.new_folder` | `OD:up`、`OD:properties`、`OD:folder` |
| `wheel.previous`、`wheel.next`、`wheel.edit` | `OD:prev_ring`、`OD:next_ring`、`OD:edit` |

动作在目标平台由本机目录解析。Mac [动作目录](../Sources/Core/Actions.swift) 还会限制目标应用。Safari 的下一标签使用 Control-Tab，Chrome 使用 Option-Command-右箭头。历史和下载记录限 Chrome。文件动作限访达，文字格式、行首行尾及匹配样式粘贴限文本编辑。`OD:plain` 在 Mac 使用“粘贴并匹配样式”，效果取决于编辑器。兼容表只说明可识别的动作，不能替代逐应用快捷键验收。

原始 `Ctrl+C`、`MK:Cmd+C` 和未知键串不做按键替换。Windows `OD:reload` 表示强制刷新，不能降级为普通刷新 `OD:refresh`。`browser.close_tab`、`chat.*`、`ai.dictation`、`ai.skills`、`prompt.*`、`capture.region`、`app.launch`、`system.volume_up` 和 `system.volume_down` 目前均无公开映射。ChatGPT / Codex 使用本机专属动作及草稿保护，不能以通用查找、粘贴或回车代替。

## 示例

下面是可交给两端读取的四扇区纯数据文件。示例只列 Windows 要求的 12 个基础键。Mac 导出还会补齐四个扩展位置。

```json
{
  "format": "orbitpad-wheel-1",
  "name": "编辑示例",
  "slots": {
    "8": ["复制", "OD:copy"],
    "9": ["未分配", ""],
    "6": ["粘贴", "OD:paste"],
    "3": ["未分配", ""],
    "2": ["撤销", "OD:undo"],
    "1": ["未分配", ""],
    "4": ["剪切", "OD:cut"],
    "7": ["未分配", ""],
    "5": ["未分配", ""],
    "0": ["未分配", ""],
    "/": ["未分配", ""],
    "*": ["未分配", ""]
  },
  "style": {"count": 4, "accent": "#156B7A", "colors": {"8": "#11AA22"}},
  "icons": {},
  "macSymbols": {"8": "doc.on.doc"}
}
```

## 预览与恢复

导入共享盘时，预览分别统计直接识别的 ID、转换后的别名、需改绑的动作和不支持的 ID，并提示同名冲突及未安装的目标应用。当前预览不解析第三方插件依赖。完整配置使用单独的恢复确认流程。

- 新建圆盘会关联当前应用。每个应用最多六个圆盘。
- 合并只填补当前盘的空位，保留原有绑定和整体样式。
- 替换作用于当前选择的盘，先确认该盘还与哪些应用共享。
- 跳过同名项会保留已有配置。未发现冲突时按新盘处理。
- 正常导入前保存 `before-import-*.json` 本地快照。保存前可撤销，保存后可从备份恢复。配置损坏进入恢复模式时，优先保留原文件。

## 双向验证

在仓库根目录使用本机 Swift 编译器运行单项测试。`--windows` 额外要求 Python 3 和 Pillow 可用。去掉该参数即可只测试 Swift 端。

```bash
cd macos
mkdir -p build
xcrun swiftc -swift-version 5 -parse-as-library -module-name OrbitPadPortable \
  Sources/Core/*.swift \
  Tests/PortableWheel.swift -o build/OrbitPadPortable
./build/OrbitPadPortable --windows
```

[测试脚本](../Tests/PortableWheel.swift) 用合成数据覆盖五种尺寸和全部共享动作。带 `--windows` 时依次经过 Mac 导出、Windows 仓库中的 `import_wheel`、`public_wheel`、Mac 再导入和导出，比较所有共用字段。Windows 原生输入模块 `pad_win` 被空模块替代。这个测试只检查数据交换，不会启动 Windows、操作外设、读取个人配置或验证真实快捷键。

双机验收请在测试配置中进行并单独记录。

1. 在 Windows 新建示例盘，导出后在 Mac 导入为新盘。核对位置、数量、颜色、动作和目标应用，在测试文稿中确认复制、粘贴和撤销。
2. 在 Mac 调整颜色和标签，导出后在 Windows 导入并重新导出。比对共用字段，记录同名处理、长名称截断和 `macSymbols` 丢失情况。
3. 在测试副本中加入 `OM:`、`OP:P1` 或本机程序动作，确认公开导出会拒绝。把示例单个动作改为未知 ID，核对 Mac 预览、停用状态与本机原始文档保留情况。
4. 分别试验合并、替换、跳过同名盘和恢复备份，确认不会自动开启键盘、改写外设或执行导入动作。
