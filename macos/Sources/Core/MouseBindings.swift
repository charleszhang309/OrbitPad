import Foundation

/// Extra triggers reference stable local wheel IDs. Empty means use normal routing.
struct MouseBinding: Codable, Equatable {
    enum Mode: String, Codable, CaseIterable {
        case hold, click, release, double
        func title(_ l: Language) -> String {
            switch self {
            case .hold: return l("长按留盘","Hold & stay open")
            case .click: return l("按住并左键确认","Hold + click")
            case .release: return l("松手执行","Release to run")
            case .double: return l("双击留盘","Double-click")
            }
        }
    }
    static let limit = 8
    var button: Trigger = .back
    var mods = 0
    var app = Layout.global
    var wheel = ""
    var mode = Mode.hold
    var keepShortClick = false

    var canReplay: Bool {
        mods == 0 && mode != .double && [.forward,.back,.middle].contains(button)
    }
    func matches(_ number: Int, _ bits: Int) -> Bool {
        button.button == number && mods == bits
    }
    func gestureProfile(_ base: Profile) -> Profile {
        var p = base
        p.mouse_button = button
        p.mouse_mods = mods
        p.mouse_gesture = mode == .double ? .double : .hold
        p.confirm = mode == .release ? .release : mode == .click ? .click : .stay
        p.keepShortClick = keepShortClick
        return p
    }
}

extension Record where Fields == PadFields {
    var primaryMouse: MouseBinding {
        let mode: MouseBinding.Mode = self.mouse_gesture == .double ? .double :
            confirm == .click ? .click : confirm == .release ? .release : .hold
        return MouseBinding(button:self.mouse_button, mods:self.mouse_mods, mode:mode, keepShortClick:self.keepShortClick)
    }
    func validateMouseBindings() throws {
        guard self.mouseExtras.count <= MouseBinding.limit else {
            throw Problem("最多添加 8 个额外触发器。","Add up to 8 extra triggers.")
        }
        for row in [primaryMouse] + self.mouseExtras where row.keepShortClick && !row.canReplay {
            throw Problem("保留单击仅适用于无修饰键的侧键或中键长按。","Keep original click requires a side or middle button held without modifiers.")
        }
        for (i,row) in self.mouseExtras.enumerated() {
            guard let button = row.button.button, (0...15).contains(row.mods),
                  row.app == Layout.global || row.app.isBundleID else { throw Problem.invalid }
            guard row.wheel.isEmpty || self.titles.contains(row.wheel) else {
                throw Problem("鼠标触发器引用的圆盘不存在。请重新选择圆盘。","A mouse trigger refers to a missing wheel. Choose another wheel.")
            }
            if button < 2 && row.mods == 0 {
                throw Problem("额外触发器使用左键或右键时需添加修饰键。","Add a modifier for extra left or right button triggers.")
            }
            if button == 0 && row.mode == .click { throw Problem.input }
            if primaryMouse.matches(button,row.mods) {
                throw Problem("该组合已用于主触发器。","This combination is reserved by the primary trigger.")
            }
            if row.mods == 0 && self.assistant.voiceButton == row.button.rawValue {
                throw Problem("该按键已用于听写。","This button is reserved for dictation.")
            }
            if self.mouseExtras.prefix(i).contains(where:{ $0.matches(button,row.mods) && $0.app == row.app }) {
                throw Problem("同一应用范围内已有相同的鼠标组合。","Duplicate mouse combination for this app scope.")
            }
        }
    }

    func mouseBinding(button: Int, mods: Int, bundle: String) -> MouseBinding? {
        guard self.mouse_enabled else { return nil }
        if primaryMouse.matches(button,mods) { return primaryMouse }
        var fallback: MouseBinding?
        for row in self.mouseExtras where row.matches(button,mods) {
            if row.app == bundle { return row }
            if row.app == Layout.global { fallback = row }
        }
        return fallback
    }
}

/// A consumed press can only be replayed once, on its own fresh release.
/// All positions are Quartz global points. Moving away then back disarms it.
struct ShortClick {
    let button: Int
    let number: Int64
    let point: CGPoint
    let start: Double

    static func freshDown(stamp:Double, since boundary:Double, now:Double) -> Bool {
        stamp >= boundary && stamp <= now && now - stamp <= 0.12
    }

    func near(_ position: CGPoint) -> Bool {
        hypot(point.x-position.x,point.y-position.y) <= 3
    }
    func accepts(button: Int, number: Int64, position: CGPoint, mods: Int,
                 end: Double, now: Double, holdMS: Int) -> Bool {
        self.button == button && self.number == number && near(position) && mods == 0 &&
            end >= start && end-start + 1e-6 < Double(holdMS)/1000 && now >= end && now-end <= 0.12
    }
}
