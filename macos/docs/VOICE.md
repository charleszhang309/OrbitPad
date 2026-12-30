# 按住听写与草稿保护

本页记录开发分支中的实现和待验收项目。旧版预览安装包不含这些改动。

## 使用与权限

1. 在控制中心主动申请「麦克风」和「语音识别」权限。系统此前拒绝过授权时，请打开「系统设置 → 隐私与安全性」逐项检查。授权不会开始录音。启动程序、触发手势和模拟测试均不申请这两项权限。
2. 在 ChatGPT 桌面应用中，点入一个空白的对话编辑框，保持原窗口和输入焦点。已有文字时会提示保留草稿。无法确认编辑框时操作停止。
3. 按住已绑定的听写键，等到「正在本机听写」再讲话。松开结束采集，等待「正在本机转写」。听写中和转写中都可以按 Esc 取消。结果只填入原编辑框，用户核对后自行发送。
4. 识别语言跟随 OrbitPad 的界面语言，中文使用 `zh-CN`，英文使用 `en-US`。语言、设备和权限都会影响可用性。设备内识别不可用时，请改用手动输入。

## 语音处理边界

[OpenAI 的听写说明](https://help.openai.com/en/articles/12168547-voice-dictation-faq)指出，使用 ChatGPT 内置听写会把语音交给模型转写。[macOS 系统听写](https://support.apple.com/en-gb/guide/mac-help/mh40584/27/mac/27)的处理位置取决于系统和语言等条件。OrbitPad 不调用这两种听写入口。

OrbitPad 通过 AVFoundation 从默认麦克风向 Apple Speech 提供音频。开始前要求 [设备内识别能力](https://developer.apple.com/documentation/speech/sfspeechrecognizer/supportsondevicerecognition)可用，并在请求中强制启用 [requiresOnDeviceRecognition](https://developer.apple.com/documentation/speech/sfspeechrecognitionrequest/requiresondevicerecognition)。不调用其他语音服务，不自动下载模型，也不切换到云端。OrbitPad 不把音频、转写结果或草稿文本写入文件或日志。插入后的草稿由目标应用管理。

- 设备准备超过 5 秒、收到首帧后连续超过 3 秒未收到音频、采集超过 45 秒或松手后等待转写超过 15 秒，均取消本轮。麦克风中断、断开或权限失效也会取消。
- 每次按住生成新的会话标识。只有本轮收到过音频且已经松手时，才接受一次最终结果。取消、超时或完成后丢弃迟到的回调。
- 预览检查副本（包标识后缀 `.Review`）禁用麦克风和听写授权。全局手势仍需正常版本所用的辅助功能和输入监控权限。

## 提示词与转写共用的保护

`ProtectedComposer` 只接受已确认的 `com.openai.codex` 进程、原前台窗口和当前唯一的焦点元素。ChatGPT 和 Codex 共用规则。标识或占位符必须与允许列表精确匹配，元素必须是启用的多行编辑框。不遍历会话，不读标题、正文、选区文字或编辑框的值，也不主动移动焦点。

插入前重新核对进程、窗口和编辑器，要求 [字符数](https://developer.apple.com/documentation/applicationservices/kaxnumberofcharactersattribute)为零、选区位于起点且长度为零，并确认 `AXSelectedText` 可写。只写一次，保留剪贴板，不设置整个 `AXValue`，不模拟按键。写入后只核对目标窗口和字符数。结果不确定时提醒用户检查，禁止自动重试。

跨进程读取和写入无法合并为原子操作。用户在最后一次检查和写入之间同时编辑仍有竞争风险，建议等待本次操作结束。某些应用版本可能不公开字符数、编辑器标识或可写的选区，此时功能会停止。应用的空白占位符、控件角色和可写性需逐版本实机验证。

## 验证范围

在仓库根目录执行以下独立策略检查。它覆盖焦点、窗口、字符数、选区、拒绝写入、过期回调和取消，不会操作真实应用或录音。

```bash
mkdir -p macos/build
xcrun swiftc -swift-version 5 -parse-as-library macos/Sources/Core/ComposerPolicy.swift \
    macos/Tests/VoicePolicy.swift -o macos/build/voice-policy-tests
macos/build/voice-policy-tests
```

以下项目需另行记录实机验收结果。策略检查不能证明当前 ChatGPT 版本开放了安全写入，也不能证明录音和转写成功。

- 在空白测试会话分别插入多行提示词和短听写，确认只填入一次、没有发送、剪贴板保持原样。
- 保留一段测试草稿，分别测试光标在末尾和整段选中。确认原文不变，输入框非空时不启动录音。
- 测试搜索框、其他窗口、其他应用、未知控件、权限拒绝、无设备内语言支持等情况。确认无法判定时不输入。
- 在采集和转写期间分别测试 Esc、切换同应用窗口、切换应用、编辑草稿、退出。另测麦克风和触发设备断开。确认无延迟插入，录音指示消失。
