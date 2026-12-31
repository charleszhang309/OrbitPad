# 按住听写与草稿保护

本页记录开发分支中的实现和待验收项目。旧版预览安装包不含这些改动。

## 使用与权限

1. 在控制中心主动申请「麦克风」和「语音识别」权限。系统此前拒绝过授权时，请打开「系统设置 → 隐私与安全性」逐项检查。授权不会开始录音。启动程序、触发手势和模拟测试均不申请这两项权限。
2. 408 本地版允许在 ChatGPT / Codex 当前聚焦的可编辑输入框中插入提示词、技能符号或听写结果，包括搜索框。请先确认焦点。已有草稿、占位或预测文字不影响准入。默认在光标处插入，有选区时先将光标移到选区末尾。不会自动发送。
3. 按住已绑定的听写键，等到「正在本机听写」再讲话。松开结束采集，等待「正在本机转写」。听写中和转写中都可以按 Esc 取消。结果只填入原编辑框，用户核对后自行发送。
4. 识别语言跟随 OrbitPad 的界面语言，中文使用 `zh-CN`，英文使用 `en-US`。语言、设备和权限都会影响可用性。设备内识别不可用时，请改用手动输入。

## 语音处理边界

[OpenAI 的听写说明](https://help.openai.com/en/articles/12168547-voice-dictation-faq)指出，使用 ChatGPT 内置听写会把语音交给模型转写。[macOS 系统听写](https://support.apple.com/en-gb/guide/mac-help/mh40584/27/mac/27)的处理位置取决于系统和语言等条件。OrbitPad 不调用这两种听写入口。

OrbitPad 通过 AVFoundation 从默认麦克风向 Apple Speech 提供音频。开始前要求 [设备内识别能力](https://developer.apple.com/documentation/speech/sfspeechrecognizer/supportsondevicerecognition)可用，并在请求中强制启用 [requiresOnDeviceRecognition](https://developer.apple.com/documentation/speech/sfspeechrecognitionrequest/requiresondevicerecognition)。不调用其他语音服务，不自动下载模型，也不切换到云端。OrbitPad 不把音频、转写结果或草稿文本写入文件或日志。插入后的草稿由目标应用管理。

- 设备准备超过 5 秒、收到首帧后连续超过 3 秒未收到音频、采集超过 45 秒或松手后等待转写超过 15 秒，均取消本轮。麦克风中断、断开或权限失效也会取消。
- 每次按住生成新的会话标识。只有本轮收到过音频且已经松手时，才接受一次最终结果。取消、超时或完成后丢弃迟到的回调。
- 预览检查副本（包标识后缀 `.Review`）禁用麦克风和听写授权。全局手势仍需正常版本所用的辅助功能和输入监控权限。

## 提示词与转写共用的保护

`ProtectedComposer` 只接受已确认的 `com.openai.codex` 进程、原前台窗口和当前唯一的焦点元素。ChatGPT 和 Codex 共用规则。检查输入框类型、可写性和选区范围，拒绝密码框，不读取输入内容或占位文字，不修改剪贴板。

单行文本在 2048 个 UTF-16 单元以内且没有控制字符时向目标进程发送一次 Unicode 输入。其他内容只尝试写入 AXSelectedText，不模拟回车。写入后检查光标位移，无法确认时请手动核对，不自动重试。检查与写入之间仍可能发生焦点变化，请等待操作结束后再编辑。

## 验证范围

在仓库根目录执行以下独立策略检查。它覆盖焦点、控件类型、密码框、选区、拒绝写入、过期回调和取消，不会操作真实应用或录音。

```bash
mkdir -p macos/build
xcrun swiftc -swift-version 5 -parse-as-library macos/Sources/Core/*.swift \
    macos/Tests/VoicePolicy.swift -o macos/build/voice-policy-tests
macos/build/voice-policy-tests
```

以下项目需另行记录实机验收结果。策略检查不能证明当前 ChatGPT 版本开放了安全写入，也不能证明录音和转写成功。

- 在空白测试会话分别插入多行提示词和短听写，确认只填入一次、没有发送、剪贴板保持原样。
- 保留一段测试草稿，分别测试光标在末尾和整段选中。确认在末尾插入且原文保留。
- 测试密码框、其他窗口、其他应用、未知控件、权限拒绝、无设备内语言支持等情况。确认无法判定时不输入。
- 在采集和转写期间分别测试 Esc、切换同应用窗口、切换应用、退出。另测麦克风和触发设备断开。确认无延迟插入，录音指示消失。
