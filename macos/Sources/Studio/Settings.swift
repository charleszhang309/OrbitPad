import SwiftUI

struct SettingsPage: View {
    @EnvironmentObject private var studio: Studio
    @EnvironmentObject private var runtime: Runtime
    private var l: Language { studio.l }
    var body: some View {
        VStack(spacing:16) {
            Picker(l("设置","Settings"),selection:$studio.tab) {
                ForEach(SettingsTab.allCases) { tab in Text(tab.title(l)).tag(tab) }
            }.labelsHidden().pickerStyle(.segmented).controlSize(.large)
            ScrollView {
                VStack(spacing:14) {
                    switch studio.tab {
                    case .general: general; PauseSettings()
                    case .appearance: appearance
                    case .mouse: MouseSettings()
                    case .keyboard: keyboard
                    case .scroll: scrolling; DialSettings()
                    case .via: disabledDevices
                    }
                }.padding(.bottom,6).padding(.horizontal,1)
            }.id(studio.tab)
        }
    }

    @ViewBuilder private var general: some View {
        Surface {
            VStack(spacing:14) {
                HStack {
                    RowTitle("globe",l("界面语言","Language"))
                    Spacer()
                    Picker("Language",selection:studio.field(\.language)) {
                        Text("简体中文").tag(Language.zh); Text("English").tag(Language.en)
                    }.labelsHidden().frame(width:160)
                }
                Divider()
                HStack {
                    RowTitle("macwindow",l("自动切换圆盘","Follow Applications"),
                             l("桌面和未配置应用始终使用全局默认。","Use Global Default for the desktop and unassigned apps."))
                    Spacer()
                    Toggle("",isOn:studio.field(\.global_follow)).labelsHidden().toggleStyle(.switch)
                }
            }
        }
        Surface {
            VStack(alignment:.leading,spacing:14) {
                HStack {
                    PaneHeader(l("系统权限","System Permissions"))
                    Button(l("重新检查","Check Again")) { runtime.checkAccess(force:true) }
                }
                permission(runtime.access.ax && runtime.access.post,"accessibility",l("辅助功能","Accessibility"),
                           l("确认前台窗口，只向原目标发送已选动作。","Verify the front window and post the selected action to that app.")) {
                    Access.requestAccessibility()
                }
                Divider()
                permission(runtime.access.listen,"computermouse",l("输入监控","Input Monitoring"),
                           l("识别鼠标手势和临时取消键，不保存输入内容。","Recognize mouse gestures and the temporary cancel key. No typed content is saved.")) {
                    Access.requestInput()
                }
                if !runtime.message.isEmpty { Text(runtime.message).font(.callout).foregroundStyle(.orange) }
                if !runtime.access.ready {
                    Text(l("未授权时仍可编辑和练习。授权后如系统提示，请退出并重新打开 OrbitPad。","Editing and practice remain available. After granting permission, reopen OrbitPad if macOS asks."))
                        .font(.caption).foregroundStyle(.secondary).fixedSize(horizontal:false,vertical:true)
                }
            }
        }
        Surface {
            VStack(alignment:.leading,spacing:12) {
                PaneHeader(l("配置与恢复","Configuration & Recovery"))
                HistoryBrowser()
                Button(l("导出选中圆盘供 Windows 使用…","Export Selected Wheel for Windows…")){studio.shareWheel()}
                if studio.pendingDraft {
                    HStack {
                        Text(l("发现上次未保存的草稿","Unsaved edits found"))
                        Button(l("恢复草稿","Recover Draft")){studio.recoverEdits(true)}
                        Button(l("丢弃草稿","Discard Draft")){studio.recoverEdits(false)}
                    }
                }
                Text(l("备份可能包含明文文本和本机路径。只恢复可信文件。","Backups may include plain text and local paths. Restore only trusted files."))
                    .font(.callout).foregroundStyle(.secondary)
                HStack {
                    Button(l("导出草稿…","Export Draft…")) { studio.exportConfig() }
                    Button(l("导入配置或圆盘…","Import…")) { studio.importConfig() }
                    Button(l("恢复备份…","Restore Backup…")) { studio.importConfig(backup:true) }
                    Button(l("重新载入","Reload")) { studio.reload() }
                    Spacer()
                    Button(l("打开目录","Show in Finder")) {
                        let folder = studio.diskLocation.deletingLastPathComponent()
                        do { try FileManager.default.createDirectory(at:folder,withIntermediateDirectories:true,attributes:[.posixPermissions:0o700]); NSWorkspace.shared.open(folder) }
                        catch { studio.report(error) }
                    }
                }
            }
        }
    }
    private func permission(_ granted: Bool,_ symbol: String,_ name: String,_ description: String,request: @escaping ()->Void) -> some View {
        HStack {
            RowTitle(symbol,name,description)
            Spacer()
            if granted {
                Label(l("已授权","Allowed"),systemImage:"checkmark.circle.fill").foregroundStyle(Color.orbit)
            } else { Button(l("前往授权…","Grant Access…"),action:request) }
        }
    }
    @ViewBuilder private var appearance: some View {
        Surface {
            VStack(spacing:18) {
                HStack {
                    RowTitle("circle.lefthalf.filled",l("外观","Appearance"))
                    Spacer()
                    Picker("",selection:studio.field(\.palette)) {
                        Text(l("跟随系统","System")).tag(Palette.system)
                        Text(l("浅色","Light")).tag(Palette.light)
                        Text(l("深色","Dark")).tag(Palette.dark)
                    }.labelsHidden().pickerStyle(.segmented).frame(width:280)
                }
                Divider()
                HStack {
                    RowTitle("arrow.up.left.and.arrow.down.right",l("浮层大小","Wheel Size"))
                    Spacer()
                    Slider(value:Binding(get:{ Double(studio.p.scale) },set:{ n in studio.change("scale") { $0.scale = Int(n) } }),in:75...150,step:5)
                        .frame(width:220)
                    Text("\(studio.p.scale)%").monospacedDigit().frame(width:46)
                }
                Divider()
                HStack {
                    RowTitle("sparkles",l("圆盘淡入","Fade In"))
                    Spacer()
                    Toggle("",isOn:studio.field(\.animations)).labelsHidden().toggleStyle(.switch)
                }
            }
        }
        WheelFace(profile:studio.p,index:studio.index,app:studio.app,selected:studio.key)
            .frame(width:280,height:280).padding()
    }
    @ViewBuilder private var keyboard: some View {
        Surface {
            VStack(alignment:.leading,spacing:16) {
                Masters(mouse:false)
                Divider()
                RowTitle("keyboard",l("呼出或关闭","Open or dismiss"),"⌃  Control   +   ⌥  Option   +   Space")
                RowTitle("arrowkeys",l("圆盘打开时","With a wheel open"),
                         l("左右换盘，上下选择，回车确认。数字键对应右侧键盘布局，Esc 取消。","Left and right switch wheels. Up and down select. Return confirms. Number keys follow the layout. Esc cancels."))
                if studio.p.keyboard_enabled && !runtime.shortcutReady { Text(l("快捷键未启用，请检查权限或组合键冲突。","Shortcut unavailable. Check permissions and conflicts.")).foregroundStyle(.orange) }
            }.frame(maxWidth:.infinity,alignment:.leading)
        }
        AssistantSettingsView(voice:runtime.dictation)
        disabledDevices
    }
    private var disabledDevices: some View {
        Surface {
            HStack {
                RowTitle("keyboard.badge.ellipsis",l("独立小键盘","Dedicated Keypads"),
                         l("NOVA KINE 和通用 VIA 将在鼠标真机验收后适配。当前版本不读取或写入设备配置。","NOVA KINE and VIA support follows mouse acceptance. This build does not access device configurations."))
                Spacer()
                Button(l("连接设备","Connect")) {}.disabled(true)
            }
        }
    }
    private var scrolling: some View {
        Surface {
            VStack(alignment:.leading,spacing:18) {
                Toggle(l("启用滚轮控制","Enable Scrolling"),isOn:studio.field(\.wheel_enabled)).toggleStyle(.switch)
                Divider()
                RowTitle("arrow.triangle.2.circlepath",l("打开圆盘后滚动","Scroll With Wheel Open"),
                         l("关盘后恢复系统滚动。关闭滚轮控制也会禁用滚动呼出。","Closing the wheel restores scrolling. Disabling this control also disables scroll triggers."))
                Picker("",selection:studio.field(\.mouse_wheel)) {
                    Text(l("切换圆盘","Switch Wheels")).tag(WheelMode.page)
                    Text(l("选择扇区","Select Sector")).tag(WheelMode.select)
                    Text(l("系统滚动","Pass Through")).tag(WheelMode.off)
                }.pickerStyle(.segmented).labelsHidden().disabled(!studio.p.wheel_enabled)
                Toggle(l("反转方向","Reverse Direction"),isOn:Binding(get:{ studio.p.wheel_direction == -1 },set:{ on in
                    studio.change { $0.wheel_direction = on ? -1 : 1 }
                })).disabled(!studio.p.wheel_enabled || studio.p.mouse_wheel == .off).toggleStyle(.switch)
            }
        }
    }
}
