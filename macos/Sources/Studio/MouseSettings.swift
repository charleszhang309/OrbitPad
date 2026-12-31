import SwiftUI

struct MouseSettings: View {
    @EnvironmentObject private var studio: Studio
    @State private var monitor: Any?
    @State private var capture = false
    @State private var hint = ""
    private var l: Language { studio.l }
    private var p: Profile { studio.p }

    var body: some View {
        VStack(spacing:14) {
            Surface {
                HStack {
                    RowTitle("computermouse",l("当前绑定","Current Binding"),p.inputDescription)
                    Spacer()
                    Masters(mouse:true).frame(width:135)
                }
            }
            Surface {
                VStack(alignment:.leading,spacing:14) {
                    PaneHeader(l("呼出圆盘","Trigger"))
                    HStack {
                        Picker("",selection:Binding(get:{ p.mouse_button },set:{ value in
                            apply(value,mods:p.mouse_mods == 0 && value.needsModifier ? 1 : p.mouse_mods)
                        })) {
                            ForEach(Trigger.allCases,id:\.self) { trigger in Text(trigger.title(l)).tag(trigger) }
                        }.labelsHidden().frame(width:160)
                        Button(capture ? l("请按键 · Esc 取消","Press button · Esc") : l("录入按键","Record Button")) { beginCapture() }
                        Spacer()
                        ForEach(Chord.modifiers.indices,id:\.self) { i in
                            let m = Chord.modifiers[i]
                            Toggle(m.2+" "+m.1,isOn:Binding(get:{ p.mouse_mods & m.0 != 0 },set:{ enabled in
                                let bits = enabled ? p.mouse_mods | m.0 : p.mouse_mods & ~m.0
                                apply(p.mouse_button,mods:bits)
                            })).toggleStyle(.button).controlSize(.regular)
                        }
                    }.controlSize(.large)
                    Text(l("绑定会接管所有鼠标上的同一输入。左键和滚动需搭配修饰键。","The chosen input is reserved on every mouse. Left click and scrolling require a modifier."))
                        .font(.callout).foregroundStyle(.secondary).fixedSize(horizontal:false,vertical:true)
                    if capture || !hint.isEmpty {
                        Text(capture ? l("把鼠标放在此窗口内，按下目标键或滚动，Esc 取消。","Press or scroll inside this window. Esc cancels.") : hint)
                            .font(.callout).foregroundStyle(Color.orbit)
                    }
                }
            }
            if !p.mouse_button.scroll { gestureSettings }
            else {
                Surface {
                    RowTitle("arrow.up.and.down",l("滚动呼出 · 松手留盘","Scroll to Open"),
                        p.wheel_enabled ? l("按住修饰键并滚动，左键执行。","Hold the modifier and scroll. Click to confirm.")
                                      : l("请先在滚轮设置中启用滚轮控制。","Enable scrolling in the Scrolling tab."))
                        .frame(maxWidth:.infinity,alignment:.leading)
                }
            }
            HStack {
                Button(l("恢复默认 · 松手留盘","Defaults · Stay Open")) { preset(release:false) }
                Button(l("前侧键 400 ms · 松手执行","Forward 400 ms · Release to Run")) { preset(release:true) }
                Spacer()
                Button(l("练习手势","Practice")) { studio.go(.design) }.help(l("在圆盘设计中点击练习","Open Practice in the designer"))
            }
            ExtraMouseSettings()
        }.onDisappear { stopCapture() }
            .onReceive(NotificationCenter.default.publisher(for:NSApplication.didResignActiveNotification)) { _ in stopCapture() }
    }
    private var gestureSettings: some View {
        Surface {
            VStack(alignment:.leading,spacing:15) {
                PaneHeader(l("打开方式","Gesture"))
                Picker("",selection:Binding(get:{ p.mouse_gesture == .double ? 3 : p.confirm == .stay ? 0 : p.confirm == .click ? 1 : 2 },set:{ n in
                    studio.change { p in
                        p.mouse_gesture = n == 3 ? .double : .hold
                        p.confirm = n == 2 ? .release : n == 1 ? .click : .stay
                        if !p.primaryMouse.canReplay { p.keepShortClick = false }
                    }
                })) {
                    Text(l("松手留盘","Stay Open")).tag(0)
                    Text(l("按住并左键确认","Hold + Click")).tag(1).disabled(p.mouse_button == .left)
                    Text(l("松手执行","Release to Run")).tag(2)
                    Text(l("双击留盘","Double-click")).tag(3)
                }.labelsHidden().pickerStyle(.segmented).controlSize(.large)
                let hold = p.mouse_gesture == .hold
                let value = Binding<Double>(get:{ Double(hold ? p.mouse_hold_ms : p.mouse_double_ms) },set:{ ms in
                    studio.change(hold ? "hold" : "double") { p in
                        if hold { p.mouse_hold_ms = Int(ms) } else { p.mouse_double_ms = Int(ms) }
                    }
                })
                HStack(spacing:14) {
                    Text(hold ? l("长按时间","Hold Duration") : l("双击间隔","Double-click Gap"))
                    Slider(value:value,in:150...(hold ? 1500 : 700),step:10)
                    Text("\(Int(value.wrappedValue)) ms").monospacedDigit().frame(width:69)
                }
                Text(helpText).font(.callout).foregroundStyle(.secondary).fixedSize(horizontal:false,vertical:true)
                if p.primaryMouse.canReplay {
                    KeepClickOption(enabled:studio.field(\.keepShortClick))
                }
            }
        }
    }
    private var helpText: String {
        switch p.effectiveConfirm {
        case .stay: return l("打开后左键选择。再次按呼出键、右键或 Esc 取消。","Click to choose. Press the trigger again, right-click or use Esc to cancel.")
        case .click: return l("持续按住，左键确认。直接松开呼出键会取消。","Keep holding and left-click to confirm. Releasing the trigger cancels.")
        case .release: return l("指向目标后松开执行一次。超出外圈仍按方向选择，移回圆心取消。","Aim and release once. Keep aiming past the rim. Return to center to cancel.")
        }
    }
    private func preset(release: Bool) {
        studio.change {
            $0.mouse_button = .forward; $0.mouse_mods = 0; $0.mouse_hold_ms = 400
            $0.mouse_gesture = .hold; $0.confirm = release ? .release : .stay
            $0.keepShortClick = false
            try $0.validateMouseBindings()
        }
        hint = ""
    }
    private func apply(_ button: Trigger, mods: Int) {
        if button.needsModifier && mods == 0 { hint = Problem.input.message(l); return }
        let ok = studio.change {
            $0.mouse_button = button; $0.mouse_mods = mods
            if button == .left && $0.confirm == .click { $0.confirm = .stay }
            if !$0.primaryMouse.canReplay { $0.keepShortClick = false }
            try $0.validateMouseBindings()
        }
        hint = ok ? "" : studio.error
    }
    private func beginCapture() {
        guard !capture else { stopCapture(); return }
        capture = true; hint = ""
        monitor = NSEvent.addLocalMonitorForEvents(matching:[.leftMouseDown,.rightMouseDown,.otherMouseDown,.scrollWheel,.keyDown]) { event in
            guard capture, NSApp.isActive, event.window?.isKeyWindow == true else { return event }
            if event.type == .keyDown {
                if event.keyCode == 53 { stopCapture(); return nil }
                return event
            }
            let found: Trigger?
            if event.type == .scrollWheel { found = event.cgEvent?.orbitScroll?.0 }
            else { found = Trigger.allCases.first { $0.button == event.buttonNumber } }
            guard let found else { hint = l("未识别此输入","Unrecognized input"); stopCapture(); return nil }
            let bits = CGEventFlags(rawValue:UInt64(event.modifierFlags.rawValue)).orbitBits
            apply(found,mods:bits)
            if hint.isEmpty {
                let code = found.button.map { " · Button \($0)" } ?? ""
                hint = l("已识别 ","Captured ") + Chord.symbols(bits) + found.title(l) + code
            }
            stopCapture()
            return nil
        }
    }
    private func stopCapture() {
        if let monitor { NSEvent.removeMonitor(monitor) }
        monitor = nil; capture = false
    }
}
