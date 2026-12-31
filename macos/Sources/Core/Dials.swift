import Foundation

/// Private to the local profile. A dial cannot be expanded as a macro step.
struct UserDial: Equatable, Codable {
    static let volume = "OD:dial_volume"
    static let zoom = "OD:dial_zoom"
    static let prefix = "OD:dial_user_"
    static let limit = 12
    var name: String
    var up: String
    var down: String

    func action(_ sign: Int) -> String { sign > 0 ? up : down }

    static func validateAction(_ action: String) throws {
        if action.isEmpty || action == volume { return }
        let key = try Chord(action)
        // Repeating close/quit, the pause default or macOS accessibility zoom
        // would make a single scroll particularly destructive.
        guard !(key.code == 13 && key.bits & 8 != 0),
              !(key.code == 118 && key.bits & 1 != 0),
              !(key.code == 49 && key.bits == 7),
              !([24,27,28].contains(key.code) && key.bits & 12 == 12)
        else { throw Problem.shortcut }
    }
}

extension Record where Fields == PadFields {
    var dialTokens: [String] {
        [UserDial.volume, UserDial.zoom] + self.dials.keys.sorted().map { UserDial.prefix + $0 }
    }

    func dial(_ token: String) -> UserDial? {
        switch token {
        case UserDial.volume: return UserDial(name:self.language("调节音量","Adjust Volume"),up:token,down:token)
        case UserDial.zoom: return UserDial(name:self.language("调节缩放","Adjust Zoom"),up:token,down:token)
        default:
            guard token.hasPrefix(UserDial.prefix) else { return nil }
            return self.dials[String(token.dropFirst(UserDial.prefix.count))]
        }
    }

    func validateDials() throws {
        guard self.dials.count <= UserDial.limit else {
            throw Problem("最多可添加 12 个调节器。","You can create up to 12 adjusters.")
        }
        var names: Set<String> = ["调节音量","调节缩放","adjust volume","adjust zoom"]
        for (id,item) in self.dials {
            guard id.isIdentifier, id.count <= 40 else { throw Problem.invalid }
            let name = item.name.trimmingCharacters(in:.whitespaces).lowercased()
            guard item.name.visible(max:48), names.insert(name).inserted else { throw Problem.invalidName }
            guard !item.up.isEmpty || !item.down.isEmpty else {
                throw Problem("至少启用一个滚动方向。","Enable at least one direction.")
            }
            try UserDial.validateAction(item.up)
            try UserDial.validateAction(item.down)
        }
    }

    mutating func removeDial(_ id: String) throws {
        guard !references(UserDial.prefix + id) else {
            throw Problem("请先解除调节器的所有扇区或按键绑定。","Remove the adjuster from all sectors and keypad bindings first.")
        }
        self.dials[id] = nil
    }
}

/// Discrete wheels only. No delayed accumulation: one detent burst produces
/// at most one step per interval regardless of driver acceleration.
struct DialSession {
    enum Response: Equatable { case pass, absorb, step(Int) }
    private let start: Double
    private var lastStep = -Double.infinity
    private(set) var deadline: Double

    init(now: Double) {
        start = now
        deadline = now + 3
    }
    mutating func stop() { deadline = -.infinity }
    func valid(at now: Double, stamp: Double) -> Bool {
        stamp >= start && stamp <= now && now - stamp <= 0.30 && now < deadline
    }
    mutating func feed(now: Double, stamp: Double, delta: Int64, horizontal: Int64,
                       continuous: Bool, phased: Bool, reversed: Bool) -> Response {
        guard now < deadline, !continuous, !phased, delta != 0, horizontal == 0 else { return .pass }
        guard valid(at:now, stamp:stamp) else { return .absorb }
        deadline = now + 3
        guard stamp - lastStep >= 0.05 else { return .absorb }
        lastStep = stamp
        return .step((delta > 0) != reversed ? 1 : -1)
    }
}
