import AppKit
import SwiftUI

@MainActor
final class Runtime: NSObject, ObservableObject {
    @Published private(set) var access = Access()
    @Published private(set) var message = ""
    @Published private(set) var testing = false
    @Published private(set) var listening = false
    @Published private(set) var shortcutReady = false
    var openStudio: (() -> Void)?
    var stateChanged: (() -> Void)?
    private var profile = Profile.fresh()
    private var l: Language { profile.language }
    private let mouse = EventTap()
    private let keys = EventTap()
    private let launcher = Launcher()
    private var gesture = GestureMachine()
    private var target: Target?
    private var selection: Selection?
    private var scroll = ScrollAccumulator()
    private var triggerScroll = ScrollAccumulator()
    private var scrollOpenedAt = -Double.infinity
    private var pressPoint = CGPoint.zero
    private var app = Layout.global
    private var choices = [0]
    private var index = 0
    private var parent: Int?
    private var remembered: [String:Int] = [:]
    private var previousPoint = CGPoint.zero
    private var queuedMove = false
    private var watch: Timer?
    private let focusWatch = FocusWatch()
    private var refresh: Timer?
    private var task: Task<Void,Never>?
    private var generation = 0
    private var countdown: Date?
    private lazy var panel = WheelPanel()
    private var banner: NSPanel?
    private var bannerID = 0
    private var hasStarted = false
    private var suspended = false
    private var now: Double { ProcessInfo.processInfo.systemUptime }
    private var hasActivity: Bool { gesture.active || task != nil || testing }
    private static let mouseEvents: [CGEventType] = [
        .leftMouseDown,.leftMouseUp,.rightMouseDown,.rightMouseUp,.otherMouseDown,.otherMouseUp,
        .leftMouseDragged,.rightMouseDragged,.otherMouseDragged,.mouseMoved,.scrollWheel
    ]

    func start(_ p: Profile) {
        guard !hasStarted else { return }
        hasStarted = true
        mouse.filter = { [weak self] type,event in self?.handleMouse(type,event) ?? false }
        keys.filter = { [weak self] type,event in self?.handleKey(type,event) ?? false }
        mouse.disabled = { [weak self] in self?.tapLost() }
        keys.disabled = { [weak self] in self?.tapLost() }
        launcher.invoke = { [weak self] in self?.keyboardToggle() }
        let center = NSWorkspace.shared.notificationCenter
        center.addObserver(self,selector:#selector(frontChanged),name:NSWorkspace.didActivateApplicationNotification,object:nil)
        for event in [NSWorkspace.activeSpaceDidChangeNotification, NSWorkspace.willSleepNotification, NSWorkspace.sessionDidResignActiveNotification] {
            center.addObserver(self,selector:#selector(contextChanged),name:event,object:nil)
        }
        NotificationCenter.default.addObserver(self,selector:#selector(contextChanged),name:NSApplication.didChangeScreenParametersNotification,object:nil)
        refresh = Timer.scheduledTimer(withTimeInterval:2,repeats:true) { [weak self] _ in
            MainActor.assumeIsolated { self?.checkAccess() }
        }
        apply(p)
    }
    func apply(_ profile: Profile) {
        cancel()
        self.profile = profile; remembered.removeAll()
        checkAccess(force:true)
    }
    func pause(_ flag: Bool) {
        suspended = flag
        cancel()
        checkAccess(force:true)
    }
    func checkAccess(force: Bool = false) {
        let status = Access.read()
        guard force || status != access else { return }
        if status != access { access = status; cancel() }
        let usable = status.ready && !suspended
        if usable && profile.mouse_enabled {
            listening = mouse.start(Self.mouseEvents)
        } else { mouse.stop(); listening = false; gesture.close(resetButtons:true) }
        if usable && profile.keyboard_enabled { shortcutReady = launcher.start() }
        else { launcher.stop(); shortcutReady = false }
        if usable && profile.mouse_enabled && !listening {
            message = l("无法接收鼠标事件，请检查权限并重新打开应用。","Cannot receive mouse events. Check permissions and reopen.")
        } else if usable && profile.keyboard_enabled && !shortcutReady {
            message = l("⌃⌥空格已被占用。","⌃⌥Space is unavailable.")
        } else { message = "" }
        stateChanged?()
    }
    func stop() {
        refresh?.invalidate(); refresh = nil
        cancel()
        NSWorkspace.shared.notificationCenter.removeObserver(self)
        NotificationCenter.default.removeObserver(self)
        mouse.stop(); keys.stop(); launcher.stop()
        gesture.close(resetButtons:true)
        banner?.orderOut(nil)
    }
    private func tapLost() {
        gesture.close(resetButtons:true)
        cancel()
        DispatchQueue.main.async { [weak self] in self?.checkAccess(force:true) }
    }

    @objc private func contextChanged(_ notification: Notification) {
        if hasActivity { cancel(Problem.target) }
    }
    @objc private func frontChanged(_ notification: Notification) {
        guard hasActivity else { return }
        if testing && countdown != nil && target == nil { captureTestTarget(); return }
        let incoming = (notification.userInfo?[NSWorkspace.applicationUserInfoKey] as? NSRunningApplication)?.processIdentifier
        if incoming != target?.pid || target?.isCurrent() != true { cancel(Problem.target) }
    }
    private func watchFocus() {
        if let target {
            focusWatch.follow(target) { [weak self] in self?.checkTarget() }
        }
        guard watch == nil else { return }
        let timer = Timer(timeInterval:0.085,repeats:true) { [weak self] _ in
            MainActor.assumeIsolated { self?.checkTarget() }
        }
        RunLoop.main.add(timer,forMode:.common)
        watch = timer
    }
    private func checkTarget() {
        if testing && countdown != nil && target == nil { captureTestTarget(); return }
        guard let target, target.isCurrent() else { cancel(Problem.target); return }
    }
    private func captureTestTarget() {
        if let candidate = Target.capture(), candidate.actionable {
            target = candidate
            watchFocus()
        }
    }

    private func armKeys() -> Bool {
        // This temporary tap looks only at Escape and, if enabled, navigation key
        // codes. It never asks for characters and is removed on cancel/finish.
        keys.start([.keyDown])
    }
    private func handleKey(_ type: CGEventType, _ event: CGEvent) -> Bool {
        guard type == .keyDown, hasActivity else { return false }
        let code = event.getIntegerValueField(.keyboardEventKeycode)
        if code == 53 { cancel(Problem.stopped); return true }
        guard profile.keyboard_enabled, gesture.isOpen, event.flags.orbitBits == 0 else { return false }
        if code == 123 || code == 124 { cycle(code == 123 ? -1 : 1,at:previousPoint); return true }
        if code == 125 || code == 126 {
            selection?.rotate(code == 125 ? 1 : -1,at:previousPoint,keys:profile.keys(index))
            paint(); return true
        }
        if code == 36 || code == 76 {
            if event.getIntegerValueField(.keyboardEventAutorepeat) == 0 { choose(selection?.key) }
            return true
        }
        let numbers: [Int64:String] = [18:"1",19:"2",20:"3",21:"4",23:"5",22:"6",26:"7",28:"8",25:"9"]
        if let key = numbers[code], profile.keys(index).contains(key) {
            if event.getIntegerValueField(.keyboardEventAutorepeat) == 0 { choose(key) }
            return true
        }
        return false
    }
    private func keyboardToggle() {
        guard profile.keyboard_enabled, access.ready, !suspended else { return }
        if hasActivity { cancel(); return }
        guard let t = Target.capture() else { return }
        target = t; gesture.show()
        open(at:NSEvent.mouseLocation)
    }

    private func handleMouse(_ type: CGEventType, _ event: CGEvent) -> Bool {
        guard access.ready, !suspended else { return false }
        if type == .scrollWheel { return handleScroll(event) }
        let button: Int
        switch type {
        case .leftMouseDown,.leftMouseUp,.leftMouseDragged: button = 0
        case .rightMouseDown,.rightMouseUp,.rightMouseDragged: button = 1
        default: button = Int(event.getIntegerValueField(.mouseEventButtonNumber))
        }
        switch type {
        case .mouseMoved,.otherMouseDragged,.leftMouseDragged,.rightMouseDragged:
            guard gesture.active || !gesture.owned.isEmpty else { return false }
            let owned = type != .mouseMoved && gesture.owned.contains(button)
            if gesture.isOpen {
                previousPoint = event.appKitPoint
                if !queuedMove {
                    queuedMove = true
                    DispatchQueue.main.async { [weak self] in self?.updatePointer() }
                }
            } else if owned && button <= 1 && gesture.started != nil {
                let point = event.appKitPoint
                if hypot(point.x-pressPoint.x,point.y-pressPoint.y) > 8 { cancel() }
            }
            return owned
        case .leftMouseDown,.rightMouseDown,.otherMouseDown:
            if task != nil || testing { return false }
            let mods = event.flags.orbitBits
            let wasActive = gesture.active
            var allowed = true
            if !gesture.isOpen {
                if profile.mouse_enabled, profile.mouse_button.button == button, mods == profile.mouse_mods {
                    // Don't steal the middle of a normal primary-button drag.
                    if button != 0 && CGEventSource.buttonState(.combinedSessionState,button:.left) { return false }
                    guard let t = Target.capture() else { if wasActive { cancel() }; return false }
                    if wasActive && target?.isCurrent() != true { cancel() }
                    target = t
                    pressPoint = event.appKitPoint
                } else if !wasActive && !gesture.owned.contains(button) { return false }
                else { allowed = false }
            }
            let effect = gesture.down(button,modifiers:mods,at:now,profile:profile,allowed:allowed)
            if wasActive && !gesture.active && effect == .pass { cancel() }
            return perform(effect,at:event.appKitPoint)
        case .leftMouseUp,.rightMouseUp,.otherMouseUp:
            guard gesture.owned.contains(button) else { return false }
            let wasActive = gesture.active
            let lag = now - Double(event.timestamp)/1_000_000_000
            let effect = gesture.up(button,at:now,profile:profile,stale:lag > 0.55)
            if wasActive && !gesture.active && effect == .consume { cancel() }
            return perform(effect,at:event.appKitPoint)
        default: return false
        }
    }

    private func perform(_ effect: GestureMachine.Effect, at point: CGPoint) -> Bool {
        switch effect {
        case .pass: return false
        case .consume: break
        case .wait(let id):
            guard armKeys() else { cancel(Problem.permission); return true }
            watchFocus()
            let ms = profile.mouse_gesture == .hold ? profile.mouse_hold_ms : profile.mouse_double_ms
            DispatchQueue.main.asyncAfter(deadline:.now() + .milliseconds(ms)) { [weak self] in
                guard let self, self.gesture.serial == id else { return }
                let next = self.gesture.timer(id,at:self.now,profile:self.profile)
                if next == .open { self.open(at:NSEvent.mouseLocation) }
                else if !self.gesture.active { self.cancel() }
            }
        case .open: open(at:point)
        case .cancel: cancel()
        case .confirm:
            let key = selection?.final(point,count:profile.style(index).count,release:gesture.mode == .release)
            choose(key)
        }
        return true
    }

    private func handleScroll(_ event: CGEvent) -> Bool {
        guard profile.mouse_enabled, profile.wheel_enabled, let (direction,delta,continuous) = event.orbitScroll else { return false }
        let momentum = event.getIntegerValueField(.scrollWheelEventMomentumPhase) != 0
        if gesture.isOpen {
            guard profile.mouse_wheel != .off, direction == .down || direction == .up else { return false }
            if momentum || now-scrollOpenedAt < 0.28 { return true }
            let step = scroll.feed(delta,continuous:continuous,now:now) * profile.wheel_direction
            if step != 0 {
                let point = event.appKitPoint
                if profile.mouse_wheel == .page { cycle(step,at:point) }
                else { selection?.rotate(step,at:point,keys:profile.keys(index)); paint() }
            }
            return true
        }
        guard !hasActivity, !momentum, profile.mouse_button == direction, profile.mouse_mods != 0,
              event.flags.orbitBits == profile.mouse_mods, let t = Target.capture() else { return false }
        if triggerScroll.feed(delta,continuous:continuous,now:now) != 0 && now-scrollOpenedAt > 0.5 {
            target = t; gesture.show(); scrollOpenedAt = now
            open(at:event.appKitPoint)
        }
        return true
    }

    private func open(at point: CGPoint) {
        guard let target, target.isCurrent(),
              let screen = NSScreen.screens.first(where:{ $0.frame.contains(point) }) ?? NSScreen.main
              else { cancel(Problem.target); return }
        guard armKeys() else { cancel(Problem.permission); return }
        app = profile.group(bundle:target.bundle,hasWindow:target.hasWindow)
        choices = profile.indices(app)
        index = choices[0]
        if app != Layout.global, let last = remembered[app], choices.contains(last) { index = last }
        parent = nil; previousPoint = point
        selection = Selection(geometry:DiscGeometry.placed(at:point,in:screen.visibleFrame,scale:profile.scale))
        scroll = ScrollAccumulator()
        watchFocus()
        paint()
    }
    private func updatePointer() {
        queuedMove = false
        guard gesture.isOpen else { return }
        let before = selection?.key
        selection?.point(previousPoint,count:profile.style(index).count)
        if before != selection?.key { paint() }
    }
    private func paint() {
        guard gesture.isOpen, let selection else { return }
        let tip: String
        switch gesture.mode {
        case .click: tip = l("按住并点击","Hold + click")
        case .release: tip = l("松手执行","Release to run")
        case .stay: tip = l("点击执行","Click to run")
        }
        let face = WheelFace(profile:profile,index:index,app:app,selected:selection.key,
            hint:parent != nil ? l("点圆心返回","Center to return") : tip,
            page:choices.firstIndex(of:parent ?? index) ?? 0,pages:choices.count,child:parent != nil)
        panel.draw(face,geometry:selection.geometry)
    }
    private func switchTo(_ i: Int, at point: CGPoint, remember: Bool = true) {
        guard let geometry = selection?.geometry else { return }
        index = i
        if remember && choices.contains(i) { remembered[app] = i }
        selection = Selection(geometry:geometry)
        selection?.point(point,count:profile.style(i).count)
        paint()
    }
    private func cycle(_ step: Int, at point: CGPoint) {
        let pos = choices.firstIndex(of:parent ?? index) ?? 0
        parent = nil
        switchTo(choices[(pos+step+choices.count)%choices.count],at:point)
    }
    private func choose(_ key: String?) {
        guard gesture.isOpen, let target, target.isCurrent() else { cancel(Problem.target); return }
        guard let key else {
            if let i = parent, gesture.mode != .release {
                parent = nil; switchTo(i,at:previousPoint)
            } else { cancel() }
            return
        }
        let token = profile.slot(index,key).token
        if token == "OD:edit" {
            cancel()
            DispatchQueue.main.async { [weak self] in self?.openStudio?() }
            return
        }
        if token == "OD:next_ring" || token == "OD:prev_ring" {
            if gesture.mode == .release { gesture.show() }
            cycle(token == "OD:next_ring" ? 1 : -1,at:previousPoint)
            return
        }
        if token.hasPrefix("OR:") || token.hasPrefix("OW:"),
           let next = profile.titles.firstIndex(of:String(token.dropFirst(3))) {
            if gesture.mode == .release { gesture.show() }
            parent = token.hasPrefix("OR:") ? index : nil
            switchTo(next,at:previousPoint,remember:parent == nil)
            return
        }
        guard !token.isEmpty else { cancel(); return }
        do {
            let plan = try profile.plan(for:token)
            try plan.validateTarget(target.bundle)
            guard target.actionable else { throw Problem.target }
            hide()
            execute(plan,target:target)
        } catch { cancel(error as? Problem ?? .unsupported) }
    }

    func test(_ plan: Plan) {
        guard !hasActivity else { notify(Problem.busy.message(l)); return }
        guard access.ready, !suspended, armKeys() else { notify(Problem.permission.message(l)); return }
        testing = true; target = nil; generation &+= 1
        countdown = Date()
        watchFocus()
        let id = generation
        task = Task { [weak self] in
            guard let self else { return }
            for number in (1...4).reversed() {
                self.notify(self.l("请切到测试窗口","Switch to a test window") + "   \(number)   ·   Esc")
                do { try await Task.sleep(nanoseconds:1_000_000_000) } catch { return }
            }
            guard self.generation == id else { return }
            self.countdown = nil
            guard let t = self.target, t.isCurrent() else { self.cancel(Problem.target); return }
            self.execute(plan,target:t)
        }
    }
    private func execute(_ plan: Plan, target: Target) {
        generation &+= 1
        let id = generation
        watchFocus()
        task = Task { [weak self] in
            guard let self else { return }
            do {
                try await Task.sleep(nanoseconds:35_000_000)
                try await Output.run(plan,target:target)
                guard self.generation == id else { return }
                let showResult = self.testing
                self.cancel()
                if showResult { self.notify(self.l("测试步骤已发出，请确认效果。","Steps dispatched. Check the result.")) }
            } catch {
                if self.generation == id { self.cancel(error as? Problem ?? .stopped) }
            }
        }
    }
    private func hide() {
        if selection != nil { panel.orderOut(nil) }
        selection = nil; parent = nil
        gesture.close()
    }
    func cancel(_ reason: Problem? = nil) {
        generation &+= 1
        let hadTask = task != nil || testing
        task?.cancel(); task = nil
        if testing { testing = false }
        countdown = nil; target = nil; hide()
        watch?.invalidate(); watch = nil; focusWatch.stop()
        keys.stop()
        if let reason, hadTask || (reason != .target && reason != .stopped) { notify(reason.message(l)) }
    }

    private func notify(_ text: String) {
        message = text
        guard let screen = NSScreen.screens.first(where: { $0.frame.contains(NSEvent.mouseLocation) }) ?? NSScreen.main else { return }
        if banner == nil {
            let p = NSPanel(contentRect:.zero,styleMask:[.nonactivatingPanel,.borderless],backing:.buffered,defer:false)
            p.isReleasedWhenClosed = false; p.isOpaque = false; p.ignoresMouseEvents = true
            p.hidesOnDeactivate = false; p.backgroundColor = .clear; p.level = .popUpMenu
            p.collectionBehavior = [.canJoinAllSpaces,.fullScreenAuxiliary,.ignoresCycle]
            banner = p
        }
        let view = NSHostingView(rootView:Text(text).font(.system(size:14,weight:.medium))
            .lineLimit(2).multilineTextAlignment(.center).padding(.horizontal,18).padding(.vertical,12)
            .background(.regularMaterial,in:Capsule()))
        view.sizingOptions = []
        banner?.contentView = view
        let bounds = screen.visibleFrame
        let width = min(bounds.width-12,560)
        banner?.setFrame(NSRect(x:bounds.midX-width/2,y:bounds.maxY-85,width:width,height:75),display:true)
        banner?.orderFrontRegardless()
        bannerID &+= 1
        let id = bannerID
        DispatchQueue.main.asyncAfter(deadline:.now()+2.8) { [weak self] in
            guard self?.bannerID == id else { return }
            self?.banner?.orderOut(nil)
            if self?.message == text { self?.message = "" }
        }
    }
}
