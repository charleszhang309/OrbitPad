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

struct AboutPage: View {
    @EnvironmentObject private var studio: Studio
    var body: some View {
        let l = studio.l
        VStack(spacing:15) {
            Image(nsImage:NSApp.applicationIconImage).resizable().frame(width:102,height:102).padding(.top,12)
            Text("OrbitPad").font(.system(size:28,weight:.bold,design:.rounded))
            Text(l("macOS 本地开发版 · 基于 v0.4.0","Local macOS build · Based on v0.4.0")).foregroundStyle(.secondary)
            Surface {
                VStack(alignment:.leading,spacing:16) {
                    HStack {
                        RowTitle("arrow.triangle.2.circlepath",l("更新","Updates"),l("Mac 版暂未发布。请勿用 Windows 压缩包覆盖。","The Mac build is local. Windows packages are incompatible."))
                        Spacer(); Button(l("检查更新","Check for Updates")) {}.disabled(true)
                    }
                    Divider()
                    RowTitle("lock.shield",l("仅在本机处理","Local Processing"),
                             l("未安装驱动或登录项。退出时释放监听。你的配置和备份保存在 Application Support。","No driver or login item. Monitoring ends on quit. Profiles and backups stay in Application Support."))
                    Divider()
                    HStack {
                        Text("MIT License · OrbitPad").foregroundStyle(.secondary)
                        Spacer()
                        if let doc = Bundle.main.url(forResource:"README",withExtension:"md") {
                            Button(l("使用与构建说明","Local Guide")) { NSWorkspace.shared.open(doc) }
                        }
                        Link(l("项目主页","Repository"),destination:URL(string:"https://github.com/charleszhang309/OrbitPad")!)
                    }
                }
            }.frame(maxWidth:650)
            Spacer()
        }.frame(maxWidth:.infinity)
    }
}
