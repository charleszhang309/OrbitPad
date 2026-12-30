import SwiftUI

struct PluginPage: View {
    @EnvironmentObject private var studio: Studio
    var body: some View {
        let l = studio.l
        ScrollView {
            VStack(alignment:.leading,spacing:16) {
                Surface {
                    HStack {
                        RowTitle("puzzlepiece.extension",l("本地预设","Local Presets"),
                                 l("可导入 v0.4 共享圆盘。Windows 特有按键会停用，请检查后重新录入。","Import a v0.4 shared wheel. Windows-only bindings are disabled for review."))
                        Spacer()
                        Button(l("导入圆盘…","Import Wheel…")) { studio.importConfig() }
                    }
                }
                Surface {
                    VStack(spacing:18) {
                        HStack {
                            RowTitle("square.grid.2x2",l("远程插件目录","Remote Catalog"),l("本阶段只提供内置 Mac 动作，不下载或执行插件。","This version uses the local Mac catalog. Remote downloads are unavailable."))
                            Spacer(); Button(l("刷新","Refresh")) {}.disabled(true)
                        }
                        Divider()
                        HStack {
                            RowTitle("bubble.left.and.bubble.right","Codex & ChatGPT",l("鼠标验收后再接入。当前版本不读取会话，也不发送消息。","Planned after mouse testing. No conversation access or messaging."))
                            Spacer(); Button(l("配置","Configure")) {}.disabled(true)
                        }
                        Divider()
                        HStack {
                            RowTitle("pause.circle","Adobe SDK · Wooting SDK",l("已暂停，未加载 SDK。","On hold. No SDK loaded."))
                            Spacer(); Button(l("启用","Enable")) {}.disabled(true)
                        }
                    }
                }
            }
        }
    }
}
