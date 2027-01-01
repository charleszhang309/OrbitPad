import Foundation

// The token identifies the prompt. Its position in the list and its label can change.
struct PromptFields: Codable, Equatable {
    var id: String
    var name: String
    var text: String
    var dynamic: Bool?
    var category = ""
    var icon = "sparkles"
}
typealias PromptItem = Record<PromptFields>

extension Record where Fields == PromptFields {
    var token: String { "OP:P" + self.id }

    func displayName(_ l: Language) -> String {
        guard PromptLibrary.defaults[self.id]?.name == self.name else { return self.name }
        switch self.id {
        case "1": return l(self.name, "Analyze")
        case "2": return l(self.name, "Continue")
        case "3": return l(self.name, "Review")
        default: return self.name
        }
    }

    func validatePrompt() throws {
        guard PromptLibrary.number(self.id) != nil else { throw Problem.invalid }
        guard self.name.visible(max:48), self.category.isEmpty || self.category.visible(max:32),
              self.icon.isSymbol else {
            throw Problem("请输入 1–48 字名称、有效图标和不超过 32 字的分类。",
                          "Use a 1–48 character name, a valid symbol and a category up to 32 characters.")
        }
        guard self.text.unicodeScalars.count <= 2_000, ComposerPolicy.validPayload(self.text) else {
            throw Problem("提示词正文需为 1–2000 字，可包含换行。","Enter 1–2,000 characters. Line breaks are allowed.")
        }
    }
}

struct PromptLibraryFields: Codable, Equatable {
    var format = "orbitpad-prompts-1"
    var items: [PromptItem] = []
    // Persist the high-water mark so a new prompt never inherits a deleted prompt's token.
    var nextID = 4
}
typealias PromptLibrary = Record<PromptLibraryFields>

extension Record where Fields == PromptLibraryFields {
    static var defaults: PromptLibrary {
        PromptLibrary(PromptLibraryFields(items:[
            PromptItem(PromptFields(id:"1",name:"分析问题",text:"请分析当前问题，列出可能原因和判断依据，先不要修改。",
                                    category:"ChatGPT",icon:"magnifyingglass")),
            PromptItem(PromptFields(id:"2",name:"继续执行",text:"请按照刚才确认的方案继续执行，完成后汇报结果。",
                                    category:"ChatGPT",icon:"play.circle")),
            PromptItem(PromptFields(id:"3",name:"检查结果",text:"请复查刚才的修改，运行相关测试，说明剩余风险。",
                                    category:"ChatGPT",icon:"checkmark.seal"))
        ]))
    }
    static var capacity: Int { 50 }
    static var full: Problem { Problem("最多保存 50 条提示词。","A library can hold up to 50 prompts.") }
    static func number(_ id: String) -> Int? {
        guard id.utf8.count <= 15, let n = Int(id), n > 0, String(n) == id else { return nil }
        return n
    }
    subscript(_ id: String) -> PromptItem? { self.items.first { $0.id == id } }
    func item(for token: String) -> PromptItem? {
        token.hasPrefix("OP:P") ? self[String(token.dropFirst(4))] : nil
    }
    func validate() throws {
        guard self.items.count <= Self.capacity else { throw Self.full }
        guard self.format == "orbitpad-prompts-1", Set(self.items.map(\.id)).count == self.items.count,
              self.nextID >= 4, Self.number(String(self.nextID)) != nil else { throw Problem.invalid }
        for prompt in self.items {
            try prompt.validatePrompt()
            guard let n = Self.number(prompt.id), n < self.nextID else { throw Problem.invalid }
        }
    }

    @discardableResult mutating func append(_ input: PromptItem) throws -> String {
        try insert(input, draft:false)
    }

    // An empty draft is editable, but cannot be assigned, saved or exported.
    mutating func newDraft(_ name: String, category: String) throws -> String {
        try insert(PromptItem(PromptFields(id:"",name:name,text:"",category:category)), draft:true)
    }

    private mutating func insert(_ input: PromptItem, draft: Bool) throws -> String {
        guard self.items.count < Self.capacity else { throw Self.full }
        guard self.nextID >= 4, Self.number(String(self.nextID)) != nil, Self.number(String(self.nextID+1)) != nil,
              self[String(self.nextID)] == nil else { throw Problem.invalid }
        var item = input
        item.id = String(self.nextID)
        if !draft { try item.validatePrompt() }
        self.nextID += 1
        self.items.append(item)
        return item.id
    }

    mutating func duplicate(_ id: String, _ l: Language) throws -> String {
        guard var copy = self[id] else { throw Problem.missing }
        let base = String(copy.displayName(l).prefix(38)) + l(" 副本"," Copy")
        copy.name = base
        var n = 1
        while self.items.contains(where:{ $0.name == copy.name }) {
            n += 1
            copy.name = "\(base) \(n)"
        }
        return try append(copy)
    }

    mutating func restoreTemplates() throws {
        var next = self
        for item in Self.defaults.items {
            if let i = next.items.firstIndex(where:{ $0.id == item.id }) {
                next.items[i].fields = item.fields
            } else {
                next.items.append(item)
            }
        }
        try next.validate()
        self = next
    }

    static func windows(_ table: [String:[String]]) throws -> PromptLibrary {
        guard table.count <= capacity else { throw full }
        var next = PromptLibrary(PromptLibraryFields())
        for (id, pair) in table {
            guard let n = number(id), pair.count == 2 else { throw Problem.invalid }
            var prompt = defaults[id] ?? PromptItem(PromptFields(id:id,name:pair[0],text:pair[1]))
            prompt.name = pair[0]
            prompt.text = pair[1].replacingOccurrences(of:"\r\n",with:"\n").replacingOccurrences(of:"\r",with:"\n")
            next.items.append(prompt)
            next.nextID = max(next.nextID, n+1)
        }
        next.items.sort { (Int($0.id) ?? 0) < (Int($1.id) ?? 0) }
        try next.validate()
        return next
    }

    static func importing(_ data: Data) throws -> PromptLibrary {
        guard data.count <= ProfileCodec.maximum else { throw Problem.invalid }
        let root = try ProfileCodec.object(data)
        if root["format"] != nil {
            let payload: Data
            switch root["format"] as? String {
            case "orbitpad-prompts-1": payload = data
            case "orbitpad-macos-1":
                guard let nested = root["prompts"] as? [String:Any] else { throw Problem.invalid }
                payload = try JSONSerialization.data(withJSONObject:nested)
            default: throw Problem.invalid
            }
            let result = try JSONDecoder().decode(Self.self,from:payload)
            try result.validate()
            return result
        }
        if root["schema_version"] as? Int == 4, let table = root["prompts"] as? [String:[String]] {
            var library = try windows(table)
            if let raw = root["dynamic_prompts"] {
                guard let ids = raw as? [String], ids.allSatisfy({library[$0] != nil}) else {throw Problem.invalid}
                for i in library.items.indices where ids.contains(library.items[i].id) { library.items[i].dynamic = true }
            }
            return library
        }
        if let table = root as? [String:[String]], !table.isEmpty { return try windows(table) }
        throw Problem.invalid
    }

    func exported() throws -> Data {
        try validate()
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.prettyPrinted,.sortedKeys,.withoutEscapingSlashes]
        let data = try encoder.encode(self)
        guard data.count <= ProfileCodec.maximum else { throw Problem.invalid }
        return data
    }

    // Reuse the same prompt on an exact match. Reserve all incoming numbers before
    // assigning fresh IDs to conflicts. Callers use the map for wheel and macro imports.
    @discardableResult mutating func merge(_ incoming: PromptLibrary) throws -> [String:String] {
        try validate()
        try incoming.validate()
        var next = self
        next.nextID = max(self.nextID,incoming.nextID)
        var map = [String:String]()
        for item in incoming.items {
            if self[item.id] == item {
                map[item.id] = item.id
            } else if let n = Self.number(item.id), n >= self.nextID {
                next.items.append(item)
                map[item.id] = item.id
            } else if let same = self.items.first(where:{ existing in
                var equivalent = item
                equivalent.id = existing.id
                return equivalent == existing && !map.values.contains(existing.id) && incoming[existing.id] == nil
            }) {
                map[item.id] = same.id
            } else {
                map[item.id] = try next.append(item)
            }
        }
        next.unknown.merge(incoming.unknown,uniquingKeysWith:{ existing, _ in existing })
        try next.validate()
        self = next
        return map
    }
}

extension Record where Fields == MacroFields {
    func canAppendPrompt(_ id: String) -> Bool {
        guard self.steps.count < 50 else { return false }
        return (try? Plan.validateComposition(self.steps + [Step(.prompt,id)], app:self.app)) != nil
    }
}

extension Record where Fields == PadFields {
    func promptInUse(_ id: String) -> Bool {
        let token = "OP:P" + id
        return references(token)
            || self.macros.values.contains { $0.steps.contains { $0.type == .prompt && $0.value == id } }
            || self.custom_actions.values.contains { $0.type == .prompt && $0.value == id }
    }

    mutating func removePrompt(_ id: String) throws {
        guard !promptInUse(id) else {
            throw Problem("请先解除圆盘、宏、动作和 AI 组合键层的引用。","Remove references from wheels, macros, actions and the AI layer first.")
        }
        guard let index = self.prompts.items.firstIndex(where:{ $0.id == id }) else { throw Problem.missing }
        self.prompts.items.remove(at:index)
    }

    mutating func bindPrompt(_ id: String, toMacro key: String) throws {
        guard let prompt = self.prompts[id], var macro = self.macros[key] else { throw Problem.missing }
        try prompt.validatePrompt()
        guard prompt.dynamic != true, macro.canAppendPrompt(id) else {
            throw Problem("请选择不足 50 步且未包含提示词或技能菜单的通用或 ChatGPT 宏。",
                          "Choose a general or ChatGPT macro with fewer than 50 steps and no prompt or Skills step.")
        }
        macro.steps.append(Step(.prompt,id))
        self.macros[key] = macro
    }
}
