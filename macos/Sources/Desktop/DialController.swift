import SwiftUI
import AppKit
import ApplicationServices

private struct DialMeter: View, Equatable {
    let title: String
    let caption: String
    let volume: DialVolume?
    let language: Language

    var body: some View {
        ZStack {
            Circle().fill(.regularMaterial)
            Circle().stroke(Color.secondary.opacity(0.18),lineWidth:7)
            if let volume {
                Circle().trim(from:0,to:CGFloat(volume.level))
                    .stroke(volume.muted == true ? Color.secondary : Color.accentColor,
                            style:StrokeStyle(lineWidth:7,lineCap:.round))
                    .rotationEffect(.degrees(-90))
            }
            VStack(spacing:6) {
                Text(title).font(.headline).lineLimit(1)
                if let volume {
                    Text("\(volume.percent)%").font(.system(size:27,weight:.medium)).monospacedDigit()
                    if volume.muted == true {
                        Label(language("静音","Muted"),systemImage:"speaker.slash.fill").font(.caption)
                    }
                } else {
                    Text(caption).font(.title3).lineLimit(1).minimumScaleFactor(0.7)
                }
                Text(language("Esc 退出","Esc to exit")).foregroundStyle(.secondary).font(.caption)
            }.frame(width:120)
        }.padding(8)
    }
}

@MainActor
final class DialController {
    private var session = DialSession(now:0)
    private var epoch = 0
    private var dial: UserDial?
    private var target: Target?
    private var language = Language.system
    private var reversed = false
    private var pauseFullscreen = false
    private var timer: Timer?
    private var finish: ((Problem?) -> Void)?
    private var pending: Task<Void,Never>?
    private var panel: NSPanel?
    private var shown: DialMeter?
    private var point = CGPoint.zero
    private var device: UInt32?
    private var controls: [Int:DialZoom.Control] = [:]
    private var now: Double { ProcessInfo.processInfo.systemUptime }
    var active: Bool { dial != nil }

    func start(_ dial:UserDial, profile:Profile, target:Target, finish:@escaping (Problem?) -> Void) {
        stop()
        self.dial = dial
        self.target = target
        self.finish = finish
        language = profile.language
        reversed = profile.wheel_direction == -1
        pauseFullscreen = profile.pauseFullscreen
        session = DialSession(now:now)
        point = NSEvent.mouseLocation
        guard profile.wheel_enabled else {
            finish(Problem("请先在设置中启用滚轮控制。","Enable scrolling in Settings first.")); return
        }
        if dial.up == UserDial.zoom && !DialZoom.keyboard.contains(target.bundle) && !DialZoom.office.contains(target.bundle) {
            finish(DialZoom.missing); return
        }
        let id = epoch
        let timer = Timer(timeInterval:0.12,repeats:true) { [weak self] _ in
            MainActor.assumeIsolated {
                guard let self, self.epoch == id else { return }
                self.refresh()
            }
        }
        RunLoop.main.add(timer,forMode:.common)
        self.timer = timer
        DispatchQueue.main.async { [weak self] in
            guard let self, self.epoch == id else {return}
            self.refresh()
        }
    }

    func stop() {
        epoch &+= 1
        session.stop()
        timer?.invalidate(); timer = nil
        pending?.cancel(); pending = nil
        panel?.orderOut(nil)
        shown = nil; dial = nil; finish = nil; target = nil; device = nil
        controls.removeAll()
    }

    func scroll(_ event:CGEvent) -> Bool {
        guard now < session.deadline else {finish?(nil);return false}
        guard event.flags.orbitBits == 0 else {finish?(nil);return false}
        let stamp = Double(event.timestamp) / 1_000_000_000
        let response = session.feed(now:now,stamp:stamp,
            delta:event.getIntegerValueField(.scrollWheelEventDeltaAxis1),
            horizontal:event.getIntegerValueField(.scrollWheelEventDeltaAxis2),
            continuous:event.getIntegerValueField(.scrollWheelEventIsContinuous) != 0,
            phased:event.getIntegerValueField(.scrollWheelEventMomentumPhase) != 0 ||
                   event.getIntegerValueField(.scrollWheelEventScrollPhase) != 0,
            reversed:reversed)
        switch response {
        case .pass: return false
        case .absorb: return true
        case .step(let sign):
            guard pending == nil else {return true}
            let id = epoch
            pending = Task { [weak self] in
                guard let self, self.epoch == id else {return}
                do { try await self.apply(sign,stamp:stamp) }
                catch { if self.epoch == id { self.finish?(error as? Problem ?? .stopped) } }
                if self.epoch == id { self.pending = nil }
            }
            return true
        }
    }

    private func verify(_ target:Target) throws {
        try Output.check(target)
        if pauseFullscreen && target.nativeFullscreen { throw Problem.target }
        guard !Output.held else { throw Problem.mods }
    }

    private func apply(_ sign:Int,stamp:Double) async throws {
        guard let dial, let target, session.valid(at:now,stamp:stamp) else {return}
        try verify(target)
        let action = dial.action(sign)
        var caption = sign > 0 ? language("↑ 增大","↑ Increase") : language("↓ 减小","↓ Decrease")
        switch action {
        case "":
            caption = language("禁用","Off")
        case UserDial.volume:
            guard let current = DialVolume.current() else {throw DialVolume.unavailable}
            if let device, device != current.device {throw DialVolume.changed}
            device = current.device
            try verify(target)
            guard session.valid(at:now,stamp:stamp) else {return}
            try current.adjust(sign)
            refresh(volume:true)
            return
        case UserDial.zoom:
            if DialZoom.keyboard.contains(target.bundle) {
                try Output.send(Chord(sign > 0 ? "Cmd+=" : "Cmd+-"),to:target)
            } else {
                guard DialZoom.office.contains(target.bundle),let window = target.window else {throw DialZoom.missing}
                var control = controls[sign]
                if control == nil {
                    control = await Task.detached(priority:.userInitiated) {
                        DialZoom.find(in:window,sign:sign)
                    }.value
                }
                try verify(target)
                guard session.valid(at:now,stamp:stamp), !Output.held else {return}
                guard let control, AXUIElementPerformAction(control.node,control.action as CFString) == .success
                else {throw DialZoom.missing}
                controls[sign] = control
            }
        default:
            let chord = try Chord(action)
            try Output.send(chord,to:target)
            caption = (sign > 0 ? "↑ " : "↓ ") + chord.display
        }
        draw(dial,caption:caption,volume:nil)
    }

    private func refresh(volume:Bool = false) {
        guard let dial else {return}
        guard now < session.deadline else {finish?(nil);return}
        if volume || shown?.volume != nil || (dial.up == UserDial.volume && dial.down == UserDial.volume) {
            guard let current = DialVolume.current(), current.writable else {finish?(DialVolume.unavailable);return}
            if let device, current.device != device {finish?(DialVolume.changed);return}
            device = current.device
            draw(dial,caption:"",volume:current)
        } else if shown == nil {
            draw(dial,caption:language("↕ 滚动","↕ Scroll"),volume:nil)
        }
    }

    private func draw(_ dial:UserDial,caption:String,volume:DialVolume?) {
        let meter = DialMeter(title:dial.name,caption:caption,volume:volume,language:language)
        guard meter != shown else {return}
        shown = meter
        guard let frame = (NSScreen.screens.first { $0.frame.contains(point) } ?? NSScreen.main)?.visibleFrame else {return}
        if panel == nil {
            let p = NSPanel(contentRect:.zero,styleMask:[.nonactivatingPanel,.borderless],backing:.buffered,defer:false)
            p.isReleasedWhenClosed = false; p.isOpaque = false; p.ignoresMouseEvents = true
            p.hidesOnDeactivate = false; p.backgroundColor = .clear; p.level = .popUpMenu
            p.collectionBehavior = [.canJoinAllSpaces,.fullScreenAuxiliary,.ignoresCycle]
            panel = p
        }
        let x = max(frame.minX,min(point.x - 90,frame.maxX - 180))
        let y = max(frame.minY,min(point.y - 90,frame.maxY - 180))
        if let host = panel?.contentView as? NSHostingView<DialMeter> {host.rootView = meter}
        else {
            let host = NSHostingView(rootView:meter)
            host.sizingOptions = []
            panel?.contentView = host
        }
        panel?.setFrame(NSRect(x:x,y:y,width:180,height:180),display:true)
        panel?.orderFrontRegardless()
    }
}
