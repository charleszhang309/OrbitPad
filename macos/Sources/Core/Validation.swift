import Foundation

struct Plan: Equatable {
    var app = ""
    var steps: [Step]
    var prompt:PromptItem?
    static func validateComposition(_ steps:[Step],app:String) throws {
        for (n,item) in steps.enumerated() {
            if item.type == .prompt || item.type == .chat {
                guard app.isEmpty || app == ChatCommand.bundle else {throw Problem.unsupported}
            }
            if item.type == .prompt || (item.type == .chat && item.value == "skill") {
                guard steps.prefix(n).allSatisfy({$0.type == .delay}) else {
                    throw Problem("为保护草稿，提示词或技能前只允许等待。","Only delays may precede a prompt or Skills to protect drafts.")
                }
                guard n == steps.count-1 else {
                    throw Problem("提示词和技能只可作为宏的最后一步。","Prompts and Skills must be the final macro step.")
                }
            }
        }
    }
    func validateTarget(_ bundle: String) throws {
        guard app.isEmpty || app == bundle else { throw Problem.unsupported }
        if prompt?.dynamic == true {
            guard steps.count == 1, steps.first?.type == .prompt, steps.first?.value == prompt?.id else {throw Problem.unsupported}
            return
        }
        try Self.validateComposition(steps,app:bundle)
        for step in steps {
            if step.type == .prompt && prompt?.id != step.value { throw Problem.missing }
            if step.type == .chat && ChatCommand.byID[step.value]?.disabled != false {throw Problem.unsupported}
        }
        for step in steps where step.type == .builtin {
            guard let action = Catalog.byID[step.value] else { throw Problem.unsupported }
            _ = try action.chord(bundle)
        }
    }
}

extension Record where Fields == PadFields {
    func name(_ token: String) -> String {
        if let name = Smart.titles[token] {return self.language(name.0,name.1)}
        if let a = WebWheel.catalog[token]?.action { return self.language(a.zh,a.en) }
        if let d = self.dial(token) { return d.name }
        if let prompt=self.prompts.item(for:token) {return prompt.displayName(self.language)}
        if let c=ChatCommand.get(token){return c.name(self.language)}
        if token=="OP:voice" {return self.language("按住听写","Hold to Dictate")}
        if token=="OP:launch" {return self.language("启动指定应用","Launch App")}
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
        if Smart.titles[token] != nil {return token.hasPrefix("OD:smart_") ? "text.alignleft" : "gearshape"}
        if let a = WebWheel.catalog[token]?.action { return a.icon }
        if self.dial(token) != nil { return "dial.medium" }
        if let prompt=self.prompts.item(for:token) {return prompt.icon}
        if let c=ChatCommand.get(token){return c.icon}
        if token=="OP:voice" {return "mic"}
        if token=="OP:launch" {return "app"}
        if let b = Catalog.byID[token] { return b.icon }
        if token.hasPrefix("OM:") { return "bolt" }
        if token.hasPrefix("OX:") { return self.custom_actions[String(token.dropFirst(3))]?.type.icon ?? "sparkles" }
        if token.hasPrefix("MK:") { return "keyboard" }
        if token.hasPrefix("OR:") || token.hasPrefix("OW:") { return "square.stack.3d.up" }
        return token.isEmpty ? "plus" : "nosign"
    }
    func hint(_ token: String, app: String) -> String {
        if let a = WebWheel.catalog[token]?.action { return a.hint }
        if self.dial(token) != nil { return self.language("滚轮调节器","Scroll adjuster") }
        if Smart.titles[token] != nil {
            if !token.hasPrefix("OD:smart_") {return self.language("本机系统操作","Local system action")}
            return Smart.selection.contains(String(token.dropFirst(9))) ? self.language("选区预览","Selection preview") : self.language("剪贴板预览","Clipboard preview")
        }
        if self.prompts.item(for:token)?.dynamic == true {return self.language("动态预览","Dynamic preview")}
        if self.prompts.item(for:token) != nil {return self.language("在光标处插入","Insert at cursor")}
        if let c=ChatCommand.get(token){return c.hint(self.language)}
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
        if let p=self.prompts.item(for:token) {plan=Plan(app:ChatCommand.bundle,steps:[Step(.prompt,p.id)])}
        else if let c=ChatCommand.get(token) {plan=Plan(app:ChatCommand.bundle,steps:[Step(.chat,c.id)])}
        else if token.hasPrefix("OD:") { plan = Plan(steps: [Step(.builtin,token)]) }
        else if token.hasPrefix("MK:") { plan = Plan(steps: [Step(.key,id)]) }
        else if token.hasPrefix("OX:"), let a = self.custom_actions[id] { plan = Plan(steps:[Step(a.type,a.value)]) }
        else if token.hasPrefix("OM:"), let m = self.macros[id] { plan = Plan(app:m.app, steps:m.steps) }
        else { throw token.isEmpty ? Problem.unbound : Problem.unsupported }
        guard (1...50).contains(plan.steps.count) else { throw Problem.invalid }
        for step in plan.steps { try step.validate() }
        try Plan.validateComposition(plan.steps,app:plan.app)
        if plan.steps.contains(where:{$0.type == .prompt || $0.type == .chat}) {plan.app=ChatCommand.bundle}
        if let item=plan.steps.last, item.type == .prompt {
            guard let prompt=self.prompts[item.value] else {throw Problem.missing}
            try prompt.validatePrompt()
            if prompt.dynamic == true {
                guard token == prompt.token else {throw Problem.unsupported}
                plan.app = ""
            }
            plan.prompt=prompt
        }
        if let single {
            guard plan.steps.indices.contains(single) else { throw Problem.missing }
            plan.steps = [plan.steps[single]]
        }
        return plan
    }

    func validate() throws {
        try validateContext()
        try self.prompts.validate()
        try checkAssistant()
        try validateDials()
        try validateMouseBindings()
        guard self.excludedApps.count <= 512, Set(self.excludedApps).count == self.excludedApps.count,
              self.excludedApps.allSatisfy(\.isBundleID) else { throw Problem.invalid }
        if !self.pauseShortcut.isEmpty {
            let chord = try Chord(self.pauseShortcut)
            guard chord.bits & 13 != 0, chord != (try? Chord(self.assistant.voiceHotkey)),
                  !self.dials.values.contains(where:{ (try? Chord($0.up)) == chord || (try? Chord($0.down)) == chord })
            else { throw Problem.shortcut }
        }
        guard self.format == "orbitpad-macos-1", self.schema_version == 4, (1...256).contains(self.titles.count),
              self.titles.count == self.layers.count, Set(self.titles).count == self.titles.count,
              self.titles.contains(self.global_ring), self.titles.allSatisfy({ $0.visible(max: 64) }),
              Set(self.wheel_style.keys) == Set(self.titles), Set(self.icons.keys).isSubset(of: Set(self.titles)),
              (0...100).contains(self.transparency), (65...100).contains(self.wheelOpacity),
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
        guard self.macros.count <= 500, self.custom_actions.count <= 500,self.managed.count <= 256,
              self.managed.values.allSatisfy({ self.titles.contains($0.wheel) && $0.app.isBundleID }),
              Set(self.managed.values.map(\.wheel)).count == self.managed.count else { throw Problem.invalid }
        for (id, a) in self.custom_actions {
            guard id.isIdentifier, a.name.visible(max:48), ![.delay,.builtin,.chat,.prompt].contains(a.type) else { throw Problem.invalid }
            try Step(a.type,a.value).validate()
        }
        for (id, m) in self.macros {
            guard id.isIdentifier, m.name.visible(max: 48), m.app.isEmpty || m.app.isBundleID,
                  (1...50).contains(m.steps.count) else { throw Problem.invalid }
            try Plan.validateComposition(m.steps,app:m.app)
            for step in m.steps {
                try step.validate()
                if step.type == .prompt {
                    guard let p = self.prompts[step.value] else {throw Problem.missing}
                    guard p.dynamic != true else {throw Problem("请先从宏中移除动态提示词。","Remove dynamic prompts from macros first.")}
                }
            }
        }
        for i in self.layers.indices {
            let id = self.titles[i], style = style(i)
            try Portable.validateExtras(style)
            guard (style.label.isEmpty || style.label.visible(max: 48)), Layout.counts.contains(style.count),
                  style.accent.isHex, style.colors.allSatisfy({ Layout.all.contains($0.key) && $0.value.isHex }),
                  (self.icons[id] ?? [:]).allSatisfy({ Layout.all.contains($0.key) && $0.value.isSymbol })
            else { throw Problem.invalid }
            for (key, slot) in self.layers[i] {
                guard Layout.all.contains(key), slot.name.isEmpty || slot.name.visible(max: 64) else { throw Problem.invalid }
                let t = slot.token, payload = String(t.dropFirst(3))
                if t.isEmpty || Smart.titles[t] != nil || WebWheel.catalog[t] != nil || self.dial(t) != nil || Catalog.byID[t] != nil { continue }
                if ChatCommand.get(t) != nil || self.prompts.item(for:t) != nil {continue}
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
