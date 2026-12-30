import Foundation

struct Plan: Equatable {
    var app = ""
    var steps: [Step]
    func validateTarget(_ bundle: String) throws {
        guard app.isEmpty || app == bundle else { throw Problem.unsupported }
        for step in steps where step.type == .builtin {
            guard let action = Catalog.byID[step.value] else { throw Problem.unsupported }
            _ = try action.chord(bundle)
        }
    }
}

extension Record where Fields == PadFields {
    func name(_ token: String) -> String {
        if let b = Catalog.byID[token] { return b.title(self.language) }
        let id = String(token.dropFirst(3))
        if token.hasPrefix("OX:"), let a = self.custom_actions[id] { return a.name }
        if token.hasPrefix("OM:"), let m = self.macros[id] { return m.name }
        if token.hasPrefix("MK:"), let chord = try? Chord(id) { return chord.display }
        if token.hasPrefix("OR:") || token.hasPrefix("OW:"), let i = self.titles.firstIndex(of: id) {
            return (token.hasPrefix("OR:") ? self.language("子盘","Child") : self.language("切换","Switch")) + " · " + title(i)
        }
        return token.isEmpty ? self.language("未分配","Unassigned") : self.language("已停用","Disabled")
    }
    func label(_ i: Int, _ key: String) -> String {
        let s = slot(i,key)
        return s.name.isEmpty ? name(s.token) : s.name
    }
    func icon(_ token: String) -> String {
        if let b = Catalog.byID[token] { return b.icon }
        if token.hasPrefix("OM:") { return "bolt" }
        if token.hasPrefix("OX:") { return self.custom_actions[String(token.dropFirst(3))]?.type.icon ?? "sparkles" }
        if token.hasPrefix("MK:") { return "keyboard" }
        if token.hasPrefix("OR:") || token.hasPrefix("OW:") { return "square.stack.3d.up" }
        return token.isEmpty ? "plus" : "nosign"
    }
    func hint(_ token: String, app: String) -> String {
        if let b = Catalog.byID[token] {
            if b.navigation { return self.language("圆盘导航","Navigation") }
            let target = app == Layout.global || app.isEmpty ? b.apps.first ?? app : app
            return (try? b.chord(target).display) ?? self.language("不适用","Unavailable")
        }
        if token.hasPrefix("OM:"), let m = self.macros[String(token.dropFirst(3))] {
            return "\(m.steps.count) " + self.language("步","steps")
        }
        if token.hasPrefix("OX:"), let custom = self.custom_actions[String(token.dropFirst(3))] {
            if custom.type == .key { return (try? Chord(custom.value).display) ?? "—" }
            return custom.type.name(self.language)
        }
        if token.hasPrefix("MK:") { return name(token) }
        if token.hasPrefix("OR:") || token.hasPrefix("OW:") { return self.language("圆盘导航","Navigation") }
        return ""
    }
    func plan(for token: String, single: Int? = nil) throws -> Plan {
        let id = String(token.dropFirst(3))
        var plan: Plan
        if token.hasPrefix("OD:") { plan = Plan(steps: [Step(.builtin,token)]) }
        else if token.hasPrefix("MK:") { plan = Plan(steps: [Step(.key,id)]) }
        else if token.hasPrefix("OX:"), let a = self.custom_actions[id] { plan = Plan(steps:[Step(a.type,a.value)]) }
        else if token.hasPrefix("OM:"), let m = self.macros[id] { plan = Plan(app:m.app, steps:m.steps) }
        else { throw token.isEmpty ? Problem.unbound : Problem.unsupported }
        guard (1...50).contains(plan.steps.count) else { throw Problem.invalid }
        for step in plan.steps { try step.validate() }
        if let single {
            guard plan.steps.indices.contains(single) else { throw Problem.missing }
            plan.steps = [plan.steps[single]]
        }
        return plan
    }

    func validate() throws {
        guard self.format == "orbitpad-macos-1", self.schema_version == 4, (1...256).contains(self.titles.count),
              self.titles.count == self.layers.count, Set(self.titles).count == self.titles.count,
              self.titles.contains(self.global_ring), self.titles.allSatisfy({ $0.visible(max: 64) }),
              Set(self.wheel_style.keys) == Set(self.titles), Set(self.icons.keys).isSubset(of: Set(self.titles)),
              (75...150).contains(self.scale), [-1,1].contains(self.wheel_direction),
              (150...1500).contains(self.mouse_hold_ms), (150...700).contains(self.mouse_double_ms)
        else { throw Problem.invalid }
        guard (0...15).contains(self.mouse_mods), !self.mouse_button.needsModifier || self.mouse_mods != 0,
              !(self.mouse_button == .left && effectiveConfirm == .click),
              !(self.mouse_hold_click && self.mouse_release) else { throw Problem.input }
        guard self.rules.count <= 512, self.rules.keys.allSatisfy(\.isBundleID),
              self.app_labels.allSatisfy({ self.rules[$0.key] != nil && $0.value.visible(max: 100) }),
              self.extras.keys.allSatisfy({ $0 == Layout.global || self.rules[$0] != nil }) else { throw Problem.invalid }
        for app in apps {
            let ids = indices(app)
            guard (1...6).contains(ids.count), ids.allSatisfy(self.layers.indices.contains),
                  Set(ids).count == ids.count else { throw Problem.limit }
        }
        guard self.macros.count <= 500, self.custom_actions.count <= 500 else { throw Problem.invalid }
        for (id, a) in self.custom_actions {
            guard id.isIdentifier, a.name.visible(max:48), ![.delay,.builtin].contains(a.type) else { throw Problem.invalid }
            try Step(a.type,a.value).validate()
        }
        for (id, m) in self.macros {
            guard id.isIdentifier, m.name.visible(max: 48), m.app.isEmpty || m.app.isBundleID,
                  (1...50).contains(m.steps.count) else { throw Problem.invalid }
            for step in m.steps { try step.validate() }
        }
        for i in self.layers.indices {
            let id = self.titles[i], style = style(i)
            guard (style.label.isEmpty || style.label.visible(max: 48)), Layout.counts.contains(style.count),
                  style.accent.isHex, style.colors.allSatisfy({ Layout.all.contains($0.key) && $0.value.isHex }),
                  (self.icons[id] ?? [:]).allSatisfy({ Layout.all.contains($0.key) && $0.value.isSymbol })
            else { throw Problem.invalid }
            for (key, slot) in self.layers[i] {
                guard Layout.all.contains(key), slot.name.isEmpty || slot.name.visible(max: 64) else { throw Problem.invalid }
                let t = slot.token, payload = String(t.dropFirst(3))
                if t.isEmpty || Catalog.byID[t] != nil { continue }
                if t.hasPrefix("MK:") { _ = try Chord(payload); continue }
                if t.hasPrefix("OM:"), self.macros[payload] != nil { continue }
                if t.hasPrefix("OX:"), self.custom_actions[payload] != nil { continue }
                if t.hasPrefix("OR:") || t.hasPrefix("OW:"), self.titles.contains(payload) { continue }
                throw Problem.unsupported
            }
        }
        try checkChildren()
    }
}

extension String {
    var isHex: Bool { count == 7 && first == "#" && dropFirst().allSatisfy { $0.isASCII && $0.isHexDigit } }
    var isIdentifier: Bool { (1...64).contains(count) && allSatisfy { $0.isASCII && ($0.isLetter || $0.isNumber || "-_".contains($0)) } }
    var isBundleID: Bool {
        (3...255).contains(count) && contains(".") && !hasPrefix(".") && !hasSuffix(".") && !contains("..") &&
            allSatisfy { $0.isASCII && ($0.isLetter || $0.isNumber || ".-_".contains($0)) }
    }
    var isSymbol: Bool {
        (1...70).contains(count) && allSatisfy { $0.isASCII && ($0.isLetter || $0.isNumber || "." == $0) }
    }
}
