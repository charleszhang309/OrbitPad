# macOS 更新与恢复

## 0.8.0 Stable · Build 512

Apple 芯片的正式版与预览版可检测 Build 512。固定提示词保持原行为。开发版 511 请手动安装正式版。

Stable and Preview on Apple silicon offer Build 512. Existing fixed prompts retain their behavior. Install this update manually over development build 511.

## 0.7.0 Stable · Build 510

Apple 芯片的正式版与预览版可检测 Build 510。下载并校验后手动安装。已有圆盘和快捷键继续使用原配置。

Stable and Preview on Apple silicon offer Build 510. Install manually after downloading and verifying the package. Existing wheels and shortcuts retain their settings.

## 0.6.0 Stable · Build 508

正式与预览渠道均可检测 508。独立预览版的配置不会自动合并，请先导出备份。回退时使用升级前的应用和配置。

Stable and Preview channels offer 508. Export a backup before moving from an isolated preview. Its settings do not merge automatically. Restore the previous app and profile together to roll back.

## 0.5.1 Stable · Build 505

正式与预览渠道均可从 503 等旧版检测 505。开发版 504 需手动安装。保留原应用并备份配置后退出，替换应用并重新打开。网站识别默认关闭，已有选择保持不变。回退至 503 时请使用升级前配置，旧版不支持网站动作。

Both Stable and Preview offer 505 to earlier releases including 503. Development build 504 requires manual installation. Back up the app and profile, quit, replace the app and reopen it. Site recognition defaults to off and preserves existing preferences. Restore a pre-upgrade profile when reverting to 503 because older builds cannot read site actions.

## 当前行为

在「关于与更新」选择稳定版（界面显示「正式版」）或预览版。稳定版只接收正式包，预览版也接收正式包。渠道与启动检查开关保存在当前应用的偏好设置中，不改动个人圆盘配置。普通发布版默认打开启动检查，每个渠道在 24 小时内至多自动检查一次。失败也计入冷却，手动检查随时可用。关闭开关会取消正在进行的启动检查。检查只请求公开清单，不自动下载。开发版只供手动比较，`.Review` 副本禁用在线更新。

1. 点击「检查更新」，查看适用于本机的版本、构建号、架构和中英文说明。安装前保存或导出未应用的改动。
2. 有更高版本时，点击「下载并校验」。可取消或重试。应用将已验证的 DMG 放在个人缓存的专用目录，已有相同摘要的文件会重新校验并复用。缓存被系统清理后可重新下载。
3. 点击「在访达中显示」时再次核对文件并备份已保存的配置。此操作只定位文件。请保留可用的旧版应用，正常退出 OrbitPad，自行检查下载来源后再手动安装。打开 DMG 后将《安装说明》复制到桌面。遇到「无法验证」时点「完成」，按[安装与回退说明](../Resources/Install.txt)核实来源、警告类型和操作条件。若校验失败或提示已损坏、含恶意软件、会损害电脑，请停止安装。
4. 下载或验证失败时，原应用和配置保持不变。手动升级后如需回退，退出新版，使用保留的旧版应用，在「设置 → 全局设置」恢复 `before-update-目标构建号-摘要前缀.json`，确认后保存。备份保留 `pad.json` 的原始字节，包括未知字段，保存在配置旁的 `backups` 目录。相同配置和目标构建号只保留一份。尚无已保存配置时不生成备份。请勿公开这些文件。

## 来源与限制

- 仅从固定的 [Mac 更新清单](../updates.json) 选择 `macos` 包。Apple 芯片、Intel 和通用包分别使用 `arm64`、`x86_64`、`universal`。同版本同构建优先使用正式版与本机专用包。运行于 Rosetta 的进程也会检查实际芯片。只有版本号不降低且构建号严格递增才允许下载。
- 新文件名使用 `OrbitPad-版本号-macos-架构.dmg`。兼容既有预览包名称。410 使用兼容的预览文件名，保留同版本号的 403 原文件。更新清单中的 `commit` 必须是先前已存放该文件的 40 位提交编号。下载地址由应用固定拼接为仓库内 `macos/downloads/` 下的文件。不得使用可变分支链接或清单指定的任意外部 URL。
- HTTPS 请求拒绝重定向，只接受原地址的完整 HTTP 200 响应。下载时限制字节数，完成后逐段核对精确长度与 SHA-256。先验证临时文件并设置 [macOS 下载隔离属性](https://developer.apple.com/documentation/foundation/urlresourcevalues/quarantineproperties)，再移入缓存。应用不挂载、不打开、不执行下载包，也不移除隔离标记。
- HTTPS 和同仓库的校验值能发现传输损坏、错误文件与缓存篡改。仓库若同时被改写，这套机制无法独立证明发布者身份。508、505、503 正式包、502、501 和 410 预览包采用 OrbitPad 本地自签名，403 和 401 采用 ad hoc 签名，缺少 Developer ID、公证和独立的更新签名，因此仅提供验证和手动安装。
- [Sparkle 2 官方文档](https://sparkle-project.org/documentation/)推荐 HTTPS、Developer ID 签名、公证和独立的 EdDSA 更新签名。后续可由发布负责人保管独立密钥，在应用内固定公钥，并在 [Apple 公证](https://developer.apple.com/documentation/security/notarizing-macos-software-before-distribution)与独立 Mac appcast 流程就绪后评估接入。当前未嵌入 Sparkle，未更改 Windows 发布机制。

## 离线验证

在仓库根目录运行以下定向检查。测试使用本地构造的响应、短文本样本和临时配置，不联网，不接触个人配置，不执行安装。

```bash
mkdir -p macos/build
xcrun swiftc -swift-version 5 -parse-as-library macos/Sources/Core/*.swift \
  macos/Sources/Desktop/Updates.swift macos/Tests/DownloadCheck.swift \
  -o macos/build/download-check
macos/build/download-check
```

真实网络进度、系统隔离属性写入、访达定位和手动升级回退需要在可用的新版本发布后单独验收。
