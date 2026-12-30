# OrbitPad

一个随前台应用切换的 Windows 快捷键圆盘。可以直接用鼠标，也可以搭配配置好独立键码的 NOVA KINE。

[下载 Windows x64 版](https://github.com/charleszhang309/OrbitPad/releases/latest) · [使用反馈](https://github.com/charleszhang309/OrbitPad/issues/new) · [English](README.md)

![三套圆盘切换示意](docs/images/demo.gif)

## 第一次使用

1. 下载 ZIP 并完整解压，核对发布页 SHA-256 后运行 OrbitPad.exe。当前程序未签名。
2. 保存或关闭控制中心，切到浏览器，按下并松开 **Ctrl + Alt + 空格**。
3. 左键点扇区执行，或滚轮选择后点中心确认。右键切盘，Esc 退出。切换到其他软件时圆盘自动关闭。

![圆盘编辑器](docs/images/editor.png)

## 从日常操作开始

- **键位设计**　点击扇区配置快捷键。独立宏最多六步，支持每步延时。
- **我的圆盘**　每个程序最多六套。Codex 和 ChatGPT 预置对话、编辑、项目导航，部分动作只适用于 Codex 工作区。
- **应用规则**　开启跟随前台应用切换模式后，按程序选择数字或宏模式。请先在空白文档测试。
- **偏好设置**　切换精简圆盘、扇区数量、尺寸和透明度。可输入六位色值，例如 #80D5FF。
- **滚轮设置**　给指定应用设置上滚、下滚操作。圆盘关闭后默认调节系统音量。
- **插件商店**　提供 Office、Adobe 快捷键配置包，可预览再安装。各应用版本和语言的快捷键可能不同。
- **VIA 设备**　可导入布局和模拟绑定。请先看[硬件说明](docs/hardware.md)。
- **关于与更新**　查看版本、检查更新、打开仓库或反馈问题。

![偏好设置](docs/images/settings.png)

![插件商店](docs/images/store.png)

## 数据与回退

普通发行版配置在 `%LOCALAPPDATA%\OrbitPad\data\pad.json`。原 KINE Bridge 本机开发版保留原路径。更新仅在点击按钮后检查 GitHub 正式发布，校验 ZIP 后确认重启，旧版本仍保留。要回到最初版本，请退出托盘程序、备份配置，将 data 目录中的 active-version 文件重命名，再运行原始程序。

[开发与测试](CONTRIBUTING.md) · [MIT 许可证](LICENSE)
