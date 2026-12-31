import SwiftUI

// An in-window exercise. No global input tap, target lookup or Output calls.
private struct PracticeInput: NSViewRepresentable {
    var onEvent: (NSEvent,CGPoint) -> Void
    final class Pad: NSView {
        var handle: ((NSEvent,CGPoint) -> Void)?
        override func updateTrackingAreas() {
            super.updateTrackingAreas()
            for area in trackingAreas { removeTrackingArea(area) }
            addTrackingArea(NSTrackingArea(rect:.zero,options:[.activeInKeyWindow,.mouseMoved,.inVisibleRect,.enabledDuringMouseDrag],owner:self,userInfo:nil))
        }
        private func deliver(_ event: NSEvent) { handle?(event,convert(event.locationInWindow,from:nil)) }
        override func mouseDown(with event:NSEvent) { deliver(event) }
        override func mouseUp(with event:NSEvent) { deliver(event) }
        override func mouseDragged(with event:NSEvent) { deliver(event) }
        override func otherMouseDown(with event:NSEvent) { deliver(event) }
        override func otherMouseUp(with event:NSEvent) { deliver(event) }
        override func otherMouseDragged(with event:NSEvent) { deliver(event) }
        override func rightMouseDown(with event:NSEvent) { deliver(event) }
        override func rightMouseUp(with event:NSEvent) { deliver(event) }
        override func mouseMoved(with event:NSEvent) { deliver(event) }
        override func scrollWheel(with event:NSEvent) { deliver(event) }
    }
    func makeNSView(context:Context) -> Pad { let view = Pad(); view.handle = onEvent; return view }
    func updateNSView(_ view:Pad,context:Context) { view.handle = onEvent }
}

struct Practice: View {
    let profile: Profile
    let app: String
    let start: Int
    @Environment(\.dismiss) private var dismiss
    @State private var machine = GestureMachine()
    @State private var scroll = ScrollAccumulator()
    @State private var selection = Selection(geometry:DiscGeometry(center:CGPoint(x:320,y:225),radius:190,origin:CGPoint(x:320,y:225)))
    @State private var current: Int?
    @State private var result = ""
    @State private var monitor: Any?
    @State private var leftTrigger = false
    private var index: Int { current ?? start }
    private var l: Language { profile.language }
    private var time: Double { ProcessInfo.processInfo.systemUptime }
    private var simulation: Profile {
        var p = profile
        p.mouse_button = .middle; p.mouse_mods = 0; p.mouse_enabled = true
        if profile.mouse_button.scroll { p.mouse_gesture = .hold; p.confirm = .stay }
        return p
    }
    private var instructions: String {
        if profile.mouse_button.scroll { return l("在圆心滚动呼出，再左键选择。","Scroll at the center to open, then click.") }
        if profile.mouse_gesture == .double { return l("双击圆心，再点击扇区。","Double-click the center, then click a sector.") }
        switch profile.confirm {
        case .stay: return l("长按圆心后松开，再点击扇区。","Hold the center, release, then click a sector.")
        case .release: return l("长按圆心，移向目标后松开。移回圆心取消。","Hold the center, aim and release. Return to center to cancel.")
        case .click: return l("按住中键或侧键，保持按住并用左键确认。","Hold a middle or side button and confirm with a left click.")
        }
    }
    var body: some View {
        let ids = profile.indices(app)
        VStack(spacing:14) {
            HStack {
                Text(l("手势练习","Practice")).font(.title2.bold())
                Spacer()
                Text(l("只预览，不执行动作","Preview only · No actions sent")).foregroundStyle(.secondary)
                Button(l("完成","Done")) { dismiss() }.keyboardShortcut(.cancelAction)
            }
            Text(instructions).frame(maxWidth:.infinity,alignment:.leading)
            ZStack {
                RoundedRectangle(cornerRadius:14).fill(.quaternary.opacity(0.55))
                DotField()
                WheelFace(profile:profile,index:index,app:app,selected:selection.key,hint:machine.isOpen ? l("已呼出","Open") : l("从圆心开始","Start here"),page:ids.firstIndex(of:index) ?? 0,pages:ids.count)
                    .frame(width:380,height:380).opacity(machine.isOpen ? 1 : 0.62)
                PracticeInput(onEvent:input)
            }.frame(width:640,height:450)
            HStack {
                Text(result.isEmpty ? l("左键模拟侧键，右键取消。也可按数字键。","Left click simulates a side button. Right click cancels. Try number keys.") : result)
                    .font(.headline).foregroundStyle(Color.orbit)
                Spacer()
                Text(profile.title(index)).foregroundStyle(.secondary)
            }
        }.padding(20).onAppear {
            monitor = NSEvent.addLocalMonitorForEvents(matching:.keyDown) { event in
                guard NSApp.isActive, event.window?.isKeyWindow == true, !event.isARepeat else { return event }
                let code = Int64(event.keyCode)
                if code == 49 && event.cgEvent?.flags.orbitBits == 5 {
                    if machine.isOpen { machine.close() } else { machine.show(); begin() }
                    return nil
                }
                let keys: [Int64:String] = [18:"1",19:"2",20:"3",21:"4",23:"5",22:"6",26:"7",28:"8",25:"9"]
                guard event.cgEvent?.flags.orbitBits == 0, let key = keys[code] ?? AssistantLayer.padCodes[code],
                      profile.editableKeys(index).contains(key) else { return event }
                result = l("选中 · ","Selected · ") + profile.label(index,key)
                machine.close()
                return nil
            }
        }.onDisappear {
            if let monitor { NSEvent.removeMonitor(monitor) }
            monitor = nil
            machine.close(resetButtons:true)
        }
    }
    private func input(_ event:NSEvent, _ pt:CGPoint) {
        let p = simulation
        let count = p.style(index).count
        var effect = GestureMachine.Effect.pass
        switch event.type {
        case .leftMouseDown,.rightMouseDown,.otherMouseDown:
            leftTrigger = event.buttonNumber == 0 && !machine.isOpen && p.effectiveConfirm != .click
            let button = leftTrigger || event.buttonNumber >= 2 ? 2 : event.buttonNumber
            effect = machine.down(button,modifiers:0,at:time,profile:p)
        case .leftMouseUp,.rightMouseUp,.otherMouseUp:
            let button = event.buttonNumber >= 2 || event.buttonNumber == 0 && leftTrigger ? 2 : event.buttonNumber
            effect = machine.up(button,at:time,profile:p)
            if !machine.active && effect == .consume && result == l("按住…","Hold…") { result = "" }
        case .scrollWheel:
            if !machine.isOpen && profile.mouse_button.scroll { machine.show(); effect = .open; break }
            guard machine.isOpen, p.wheel_enabled, p.mouse_wheel != .off, event.momentumPhase.isEmpty else { return }
            let step = scroll.feed(event.scrollingDeltaY,continuous:event.hasPreciseScrollingDeltas,now:time)*p.wheel_direction
            if step == 0 { return }
            if p.mouse_wheel == .select { selection.rotate(step,at:pt,keys:p.keys(index)) }
            else {
                let ids = p.indices(app)
                current = ids[((ids.firstIndex(of:index) ?? 0)+step+ids.count)%ids.count]
                selection = Selection(geometry:selection.geometry); selection.point(pt,count:p.style(index).count)
            }
        default: if machine.isOpen { selection.point(pt,count:count) }
        }
        switch effect {
        case .wait(let serial):
            result = p.mouse_gesture == .double ? l("等待双击…","Waiting for double-click…") : l("按住…","Hold…")
            let ms = p.mouse_gesture == .hold ? p.mouse_hold_ms : p.mouse_double_ms
            DispatchQueue.main.asyncAfter(deadline:.now() + .milliseconds(ms)) {
                guard serial == machine.serial else { return }
                if machine.timer(serial,at:time,profile:p) == .open { begin() }
                else if !machine.active { result = "" }
            }
        case .open: begin()
        case .confirm:
            if let k = selection.final(pt,count:count,release:machine.mode == .release) {
                result = l("选中 · ","Selected · ") + p.label(index,k)
            } else { result = l("已取消","Cancelled") }
            machine.close()
        case .cancel: result = l("已取消","Cancelled"); selection = Selection(geometry:selection.geometry)
        default: break
        }
    }
    private func begin() {
        result = l("指向扇区，滚轮可换盘或选择。","Aim at a sector. Scroll to switch or select.")
        selection = Selection(geometry:selection.geometry)
    }
}
