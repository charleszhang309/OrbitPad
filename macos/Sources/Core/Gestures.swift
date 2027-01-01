import Foundation
import CoreGraphics

// No AppKit clock or OS events here. The adapter captures the target on the first
// matching down and invalidates this state when the target or profile changes.
struct GestureMachine {
    enum Effect: Equatable {
        case pass, consume, wait(Int), open, cancel, confirm
    }
    private(set) var owned: Set<Int> = []
    private(set) var serial = 0
    private(set) var started: Double?
    private(set) var firstUp: Double?
    private(set) var isOpen = false
    private(set) var mode = Confirm.stay
    private(set) var armed: Int?
    var active: Bool { isOpen || started != nil || firstUp != nil }

    mutating func close(resetButtons: Bool = false) {
        serial &+= 1
        started = nil; firstUp = nil; armed = nil; isOpen = false
        if resetButtons { owned.removeAll() }
    }
    mutating func show(_ confirm: Confirm = .stay) {
        isOpen = true; mode = confirm; firstUp = nil; started = nil
        if mode == .stay { armed = nil }
    }
    mutating func down(_ button: Int, modifiers: Int, at now: Double, profile p: Profile,
                       allowed: Bool = true) -> Effect {
        // A missing up must never consume the end of an unrelated future drag.
        if owned.remove(button) != nil && armed == button { close() }
        if isOpen {
            if button == 1 || (button == p.mouse_button.button && p.mouse_enabled &&
                               (button != 0 || modifiers == p.mouse_mods)) {
                owned.insert(button); close(); return .cancel
            }
            if button == 0 {
                owned.insert(button)
                return mode == .release ? .consume : .confirm
            }
            return .pass
        }
        guard allowed, p.mouse_enabled, button == p.mouse_button.button,
              modifiers == p.mouse_mods, button != 0 || modifiers != 0 else {
            if active { close() }
            return .pass
        }
        owned.insert(button)
        serial &+= 1
        if p.mouse_gesture == .double, let firstUp,
           now >= firstUp, now - firstUp <= Double(p.mouse_double_ms)/1000 {
            show(); return .open
        }
        firstUp = nil; started = now; armed = button
        return .wait(serial)
    }
    mutating func timer(_ id: Int, at now: Double, profile p: Profile) -> Effect {
        guard serial == id else { return .pass }
        if let firstUp, now - firstUp + 1e-6 >= Double(p.mouse_double_ms)/1000 { close(); return .pass }
        guard let start = started, p.mouse_gesture == .hold,
              now - start + 0.000_001 >= Double(p.mouse_hold_ms)/1000 else { return .pass }
        show(p.confirm)
        return .open
    }
    mutating func up(_ button: Int, at now: Double, profile p: Profile, stale: Bool = false) -> Effect {
        guard owned.remove(button) != nil else { return .pass }
        guard armed == button else { return .consume }
        armed = nil
        if stale { close(); return .cancel }
        if isOpen {
            if mode == .release { return .confirm }
            if mode == .click { close(); return .cancel }
            return .consume
        }
        guard let start = started else { return .consume }
        started = nil
        if p.mouse_gesture == .double && now - start <= Double(p.mouse_double_ms)/1000 {
            serial &+= 1
            firstUp = now
            return .wait(serial)
        }
        // Release and the hold deadline can arrive on the same run-loop iteration.
        if p.mouse_gesture == .hold && p.confirm == .stay && now - start >= Double(p.mouse_hold_ms)/1000 {
            show(); return .open
        }
        close()
        return .consume
    }
}

struct DiscGeometry {
    // Global positions are in AppKit points (bottom-left origin), never device pixels.
    var center: CGPoint
    var radius: CGFloat
    var origin: CGPoint
    static func placed(at point: CGPoint, in bounds: CGRect, scale: Int, mouse: Bool = true) -> Self {
        let inset = min(16, min(bounds.width,bounds.height)/12)
        let requested = CGFloat(scale)*2
        let margin = min(point.x-bounds.minX,bounds.maxX-point.x,point.y-bounds.minY,bounds.maxY-point.y)
        let preferred = mouse ? min(requested,max(150,margin-inset)) : requested
        let r = min(preferred,min(bounds.width,bounds.height)/2-inset)
        let pad = r + inset
        let x = min(bounds.maxX-pad, max(bounds.minX+pad, point.x))
        let y = min(bounds.maxY-pad, max(bounds.minY+pad, point.y))
        return Self(center:CGPoint(x:x,y:y), radius:r, origin:point)
    }
    func inCenter(_ point:CGPoint)->Bool { hypot(point.x-center.x,point.y-center.y) < radius * 0.42 }
    func direction(_ point: CGPoint, count: Int, bounded: Bool = false) -> String? {
        let dx = point.x-center.x, dy = point.y-center.y
        let distance = hypot(dx,dy)
        let shift = hypot(origin.x-center.x,origin.y-center.y)
        let travel = shift > radius*0.4 ? radius*0.18 : 12
        guard distance >= radius * 0.42, !bounded || distance <= radius,
              bounded || hypot(point.x-origin.x,point.y-origin.y) >= travel else { return nil }
        let sector = Int(floor(atan2(dx,dy) * CGFloat(count) / (2 * .pi) + 0.5))
        return Layout.keys(count)[(sector+count)%count]
    }
}

struct Selection {
    let geometry: DiscGeometry
    private(set) var key: String?
    private var scrollPoint: CGPoint?
    private var enteredDisc: Bool
    init(geometry: DiscGeometry) {
        self.geometry = geometry
        enteredDisc = hypot(geometry.origin.x-geometry.center.x,geometry.origin.y-geometry.center.y) <= geometry.radius
    }
    mutating func point(_ position: CGPoint, count: Int) {
        if let p = scrollPoint, hypot(p.x-position.x,p.y-position.y) < 7 { return }
        scrollPoint = nil
        if !enteredDisc {
            guard hypot(position.x-geometry.center.x,position.y-geometry.center.y) <= geometry.radius else {
                key = nil
                return
            }
            enteredDisc = true
        }
        key = geometry.direction(position, count: count)
    }
    mutating func rotate(_ delta: Int, at point: CGPoint, keys: [String]) {
        let current = key.flatMap { keys.firstIndex(of:$0) } ?? 0
        key = keys[(current+delta%keys.count+keys.count)%keys.count]
        scrollPoint = point
    }
    mutating func final(_ point: CGPoint, count: Int, release: Bool) -> String? {
        self.point(point, count:count)
        if release && geometry.direction(point, count:count) == nil { return nil }
        return key
    }
}

struct ScrollAccumulator {
    private var remainder = 0.0
    private var last = -Double.infinity
    private var lastStep = -Double.infinity
    mutating func feed(_ delta: Double, continuous: Bool, now: Double) -> Int {
        guard delta != 0 else { return 0 }
        if now-last > 0.24 || delta*remainder < 0 { remainder = 0 }
        last = now
        if continuous {
            remainder += delta
            guard abs(remainder) >= 22, now-lastStep >= 0.12 else { return 0 }
            remainder = 0
        }
        lastStep = now
        return delta > 0 ? -1 : 1
    }
}
