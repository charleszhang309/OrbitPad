<div align="center">

# OrbitPad

**随前台应用切换的 Windows 快捷键圆盘**

[英文版](README.md) · **简体中文**

[下载 Windows 64 位版](https://github.com/charleszhang309/OrbitPad/releases/latest/download/OrbitPad-windows-x64.zip) · [更新日志](https://github.com/charleszhang309/OrbitPad/releases/latest) · [问题反馈](https://github.com/charleszhang309/OrbitPad/issues/new) · [MIT 许可证](LICENSE)

![在对话、编辑和项目导航三套圆盘之间切换](docs/images/demo.zh-CN.gif)

</div>

在浏览器里新建标签页，在 VS Code 里快速打开文件，在 Codex 里复制对话链接。切到不同应用，按同一组 **Ctrl + Alt + 空格** 就能打开对应的圆盘。用普通键盘和鼠标就能上手。

## 第一次使用

1. 从[最新版发布页](https://github.com/charleszhang309/OrbitPad/releases/latest)下载适用于 Windows 10 或 11 的 64 位压缩包。当前程序尚未签名，请先核对压缩包的 SHA-256 与发布页是否一致，再完整解压。
2. 运行 **OrbitPad.exe**。关闭控制中心，切到 Chrome 或 Edge。程序会继续在系统托盘运行。
3. 按下并松开 **Ctrl + Alt + 空格**，点击圆盘正上方的「新建标签页」。再打开一次圆盘，试试滚动选中动作，然后点击中心确认。
4. 在圆盘内单击鼠标右键可切换到下一套圆盘。按 **Esc** 退出，切换窗口也会自动关闭圆盘。

如果圆盘没有出现，先检查其他程序是否占用了这组快捷键。退出冲突的程序后，重新启动 OrbitPad。

## 配置自己的圆盘

双击托盘图标打开控制中心。修改会保留在草稿中，点击右下角的蓝色「保存并应用」后生效。

![直接点击圆盘扇区，修改动作名称和快捷键](docs/images/editor.png)

| 侧栏页面 | 可以做什么 |
| --- | --- |
| 键位设计 | 点击扇区分配快捷键。独立宏最多支持六步，每一步都能单独设置延时。 |
| 我的圆盘 | 选择程序，新建或复制圆盘。每个应用最多关联六套。 |
| 应用规则 | 为每个应用指定默认圆盘，并让小键盘随前台应用切换数字模式和宏模式。 |
| 插件商店 | 预览并安装 Office、Adobe 快捷键包。请根据应用版本和键盘布局核对快捷键。 |
| 偏好设置 | 选择精简视图或完整视图，设置 4、6 或 8 个扇区，调整大小和透明度，也可以直接输入色值，例如 `#80D5FF`。 |
| 滚轮设置 | 为不同程序分别设置上滚、下滚操作。圆盘关闭后，已映射的 KINE 滚轮默认调节系统音量。 |
| VIA 设备 | 导入 VIA 布局并模拟按键绑定，不会写入键盘。 |
| 关于与更新 | 查看版本和更新内容，检查更新，或直接反馈问题。 |

Codex 和 ChatGPT 共用「Codex」「编辑」「项目导航」三套圆盘。部分操作需要在 Codex 工作区使用。建议先在空白文档中测试新宏。

| 独立宏与键位设计 | 圆盘外观与自定义颜色 |
| --- | --- |
| ![小键盘键位编辑器](docs/images/keypad.png) | ![圆盘实时预览与取色器](docs/images/settings.png) |

<details>
<summary>查看插件商店中的快捷键包</summary>

![插件商店](docs/images/store.png)

</details>

## 搭配 NOVA KINE 使用

已在通过 USB 连接、配置过独立键码的 LK-KINE 上进行真机验证。原厂 Fn 和滚轮需要先映射到独立键码。改键前请备份原始布局，阅读[硬件说明和键码对照表](docs/hardware.md)。OrbitPad 不会刷写固件或改写键位。

轻按并松开 **Fn** 打开圆盘。按 **Scroll** 切到上一盘，按 **Pause** 切到下一盘，也可以按 **Print** 打开选盘列表。**务必先松开 Fn 再按 Print**，同时按住可能触发原厂重置功能。蓝牙、2.4 GHz 和其他小键盘尚未完成真机验证。

## 更新、隐私与回退

![关于与更新页面](docs/images/about.png)

- 在「关于与更新」中点击「一键更新」。程序会检查 GitHub 最新正式版，核对压缩包的 SHA-256，确认后保存并重启。校验值只能检查文件完整性，不能代替发布者签名。
- 发行版配置保存在 `%LOCALAPPDATA%\OrbitPad\data\pad.json`。如需回到最初版本，请先从托盘退出，备份整个配置目录，将其中的 `active-version` 文件重命名，再启动原始程序。没有该文件时可跳过重命名。
- OrbitPad 通过 Windows 原始输入接口读取按键，向当前前台窗口发送快捷键。只有主动使用[在线预设目录](https://github.com/charleszhang309/kine-bridge-plugins)或检查更新时才会连接 GitHub。使用圆盘无需登录账号或调用人工智能服务。

## 从源码运行

使用带有 Tk 的 Python 3.12 和 Windows PowerShell。先从托盘退出正在运行的 OrbitPad，再在可写的项目根目录执行以下命令。

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r development/source/requirements.txt
.\.venv\Scripts\python.exe development/source/pad_center.py --edit
```

源码版配置保存在 `development/data`。如需运行测试并打包，请先退出程序，再在项目根目录执行以下命令。

```powershell
$env:Path = "$PWD\.venv\Scripts;$env:Path"
New-Item -ItemType Directory simulation -Force | Out-Null
python -m unittest discover -s development/tests -p "test_*.py" -v
python -m pip install pyinstaller==6.22.3
.\build.ps1
```

生成的压缩包位于 `dist` 目录。欢迎阅读[贡献指南](CONTRIBUTING.md)，或[提交预设建议](https://github.com/charleszhang309/OrbitPad/issues/new)，告诉我们应用版本、键盘布局和你最常用的三个快捷键。

OrbitPad 是独立项目，源码采用 [MIT 许可证](LICENSE)。各产品名称归相应权利人所有。
