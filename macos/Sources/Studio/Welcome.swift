import SwiftUI

struct Welcome: View {
    @EnvironmentObject private var studio: Studio
    @EnvironmentObject private var runtime: Runtime
    @State private var candidate: Profile
    @State private var step = 0
    @State private var monitor: Any?
    @State private var issue = ""
    @State private var practice = false
    @State private var preview = Layout.global
    private let original: Profile
    private var l: Language { candidate.language }

    init(profile: Profile) {
        original = profile
        _candidate = State(initialValue:profile)
    }

    var body: some View {
        VStack(alignment:.leading,spacing:18) {
            HStack {
                Image(systemName:["computermouse","square.grid.2x2","scope"][step])
                    .font(.title).foregroundStyle(Color.orbit)
                Text([l("欢迎使用 OrbitPad","Welcome to OrbitPad"),l("应用与圆盘","Apps and wheels"),l("试试你的圆盘","Try your wheel")][step])
                    .font(.title.bold())
                Spacer()
                Text("\(step + 1) / 3").foregroundStyle(.secondary)
            }
            ProgressView(value:Double(step + 1),total:3)
            ScrollView {
                VStack(alignment:.leading,spacing:16) {
                    switch step {
                    case 0: inputs
                    case 1: recommendations
                    default:
                        Picker(l("预览应用","Preview app"),selection:$preview) {
                            ForEach(candidate.apps,id:\.self) { Text(candidate.appName($0)).tag($0) }
                        }
                        Text(l("练习只显示动作名称，不执行快捷键、宏或调节操作。","Practice shows action names only. No shortcuts, macros or adjustments run."))
                        Button(l("开始练习","Start Practice")) { practice = true }
                        permissions
                    }
                }.padding(4).frame(maxWidth:.infinity,alignment:.leading)
            }
            if !issue.isEmpty { Text(issue).foregroundStyle(.orange) }
            Divider()
            HStack {
                Button(studio.firstGuide ? l("跳过，使用默认设置","Skip and use defaults") : l("取消","Cancel")) {
                    studio.welcome = false
                }.keyboardShortcut(.cancelAction)
                Spacer()
                if step > 0 { Button(l("上一步","Back")) { issue = ""; step -= 1 } }
                Button(step == 2 ? l("放入草稿","Use in Draft") : l("下一步","Next")) { advance() }
                    .buttonStyle(.borderedProminent).disabled(monitor != nil)
            }
        }.padding(24).frame(width:630,height:505).controlSize(.large)
        .onDisappear { stopRecording() }
        .onReceive(NotificationCenter.default.publisher(for:NSApplication.didResignActiveNotification)) { _ in stopRecording() }
        .sheet(isPresented:$practice) {
            Practice(profile:candidate,app:preview,start:candidate.indices(preview)[0])
        }
    }

    private var inputs: some View {
        VStack(alignment:.leading,spacing:16) {
            Toggle(l("鼠标","Mouse"),isOn:$candidate.mouse_enabled).toggleStyle(.switch)
            if candidate.mouse_enabled {
                HStack {
                    Text(Chord.symbols(candidate.mouse_mods) + candidate.mouse_button.title(l)).font(.headline)
                    Spacer()
                    Button(monitor == nil ? l("录入鼠标按键","Record Button") : l("请在窗口内按键 · Esc 取消","Press inside this window · Esc")) { record() }
                }
                if !candidate.mouse_button.scroll {
                    Picker(l("手势","Gesture"),selection:Binding(get:{
                        candidate.mouse_gesture == .double ? 3 : candidate.confirm == .click ? 1 : candidate.confirm == .release ? 2 : 0
                    },set:{ mode in
                        candidate.mouse_gesture = mode == 3 ? .double : .hold
                        candidate.confirm = mode == 1 ? .click : mode == 2 ? .release : .stay
                    })) {
                        Text(l("长按留盘","Hold & stay")).tag(0)
                        Text(l("按住点击","Hold + click")).tag(1).disabled(candidate.mouse_button == .left)
                        Text(l("松手执行","Release to run")).tag(2)
                        Text(l("双击","Double-click")).tag(3)
                    }.pickerStyle(.segmented)
                }
                Text(candidate.inputDescription).font(.callout).foregroundStyle(.secondary)
            }
            Divider()
            Toggle(l("键盘 · ⌃⌥空格","Keyboard · ⌃⌥Space"),isOn:$candidate.keyboard_enabled).toggleStyle(.switch)
            Text(l("完成后点击「保存并应用」才会生效。","Click Save & Apply after setup to activate changes.")).foregroundStyle(.secondary)
        }
    }

    private var recommendations: some View {
        ForEach(original.apps,id:\.self) { app in
            HStack {
                AppIcon(id:app,size:24)
                Text(original.appName(app)).lineLimit(1)
                Spacer()
                Picker("",selection:Binding(get:{ candidate.rules[app]?.index ?? (app == Layout.global ? candidate.globalIndex : -1) },set:{ i in
                    do { try candidate.setWelcomeWheel(i,for:app,original:original) }
                    catch { issue = Problem.limit.message(l) }
                })) {
                    if app != Layout.global { Text(l("跟随全局","Use global")).tag(-1) }
                    ForEach(original.indices(app),id:\.self) { Text(original.title($0)).tag($0) }
                }.labelsHidden().frame(width:220)
            }
        }
    }

    private var permissions: some View {
        VStack(alignment:.leading,spacing:10) {
            Divider()
            HStack {
                Text(l("系统权限","System Permissions")).font(.headline)
                Spacer()
                Button(l("重新检测","Check Again")) { runtime.checkAccess(force:true) }
            }
            access(l("辅助功能","Accessibility"),runtime.access.ax && runtime.access.post) { Access.requestAccessibility() }
            access(l("输入监控","Input Monitoring"),runtime.access.listen) { Access.requestInput() }
            Text(l("全局输入需要授权。可先练习，按系统提示重新打开应用。","Global input needs permission. Practice works offline. Reopen if macOS asks.")).font(.caption)
        }
    }

    private func access(_ name:String,_ allowed:Bool,_ request:@escaping () -> Void) -> some View {
        HStack {
            Label(name,systemImage:allowed ? "checkmark.circle.fill" : "circle")
            Spacer()
            if allowed { Text(l("已授权","Allowed")).foregroundStyle(Color.orbit) }
            else { Button(l("前往授权…","Grant Access…"),action:request) }
        }
    }

    private func advance() {
        do {
            guard candidate.mouse_enabled || candidate.keyboard_enabled else { throw Problem("请选择输入方式","Choose an input method") }
            if !candidate.primaryMouse.canReplay { candidate.keepShortClick = false }
            try candidate.validate()
            issue = ""
            if step < 2 { step += 1; preview = Layout.global; return }
            guard studio.p == original else { throw Problem.conflict }
            studio.change { $0 = candidate }
            studio.welcome = false
        } catch { issue = (error as? Problem)?.message(l) ?? error.localizedDescription }
    }

    private func record() {
        stopRecording()
        monitor = NSEvent.addLocalMonitorForEvents(matching:[.otherMouseDown,.leftMouseDown,.rightMouseDown,.keyDown]) { event in
            guard NSApp.isActive, event.window?.isKeyWindow == true else { return event }
            if event.type == .keyDown {
                if event.keyCode == 53 { stopRecording(); return nil }
                return event
            }
            stopRecording()
            let bits = event.cgEvent?.flags.orbitBits ?? 0
            guard let key = Trigger.allCases.first(where:{$0.button == event.buttonNumber}),
                  !key.needsModifier || bits != 0 else { issue = Problem.input.message(l); return nil }
            candidate.mouse_button = key
            candidate.mouse_mods = bits
            if key == .left && candidate.confirm == .click { candidate.confirm = .stay }
            issue = ""
            return nil
        }
    }
    private func stopRecording() {
        if let monitor { NSEvent.removeMonitor(monitor) }
        monitor = nil
    }
}
