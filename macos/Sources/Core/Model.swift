import Foundation

enum Language: String, Codable, CaseIterable {
    case zh, en
    static var system: Language { Locale.preferredLanguages.first?.hasPrefix("zh") == true ? .zh : .en }
    func callAsFunction(_ zh: String, _ en: String) -> String { self == .zh ? zh : en }
}

struct Problem: LocalizedError, Equatable {
    let zh: String
    let en: String
    init(_ zh: String, _ en: String) { self.zh = zh; self.en = en }
    var errorDescription: String? { Language.system(zh, en) }
    func message(_ l: Language) -> String { l(zh, en) }
    static let invalid = Problem("配置格式不正确，未应用任何修改。", "Invalid configuration. No changes applied.")
    static let missing = Problem("找不到对应的应用、圆盘或动作。", "Missing application, wheel, or action.")
    static let unsupported = Problem("这个动作尚未适配当前 Mac 应用。", "This action isn't available for the current Mac app.")
    static let shortcut = Problem("快捷键无效或已保留。请使用 ⌘、⌥、⌃ 等修饰键。", "Invalid or reserved shortcut. Include ⌘, ⌥ or ⌃.")
    static let conflict = Problem("磁盘配置已变化。请先导出草稿，再重新载入。", "File changed outside OrbitPad. Export your draft before reloading.")
    static let limit = Problem("每个应用需关联 1 至 6 个不同圆盘。", "Link 1 to 6 distinct wheels per app.")
    static let child = Problem("子圆盘限一层，不能嵌套或循环。", "Child wheels cannot be nested or circular.")
    static let target = Problem("原窗口已改变或无法确认，已停止。", "Original window changed or could not be verified. Stopped.")
    static let mods = Problem("请先松开修饰键。", "Release modifier keys first.")
    static let permission = Problem("请先在设置中检查辅助功能和输入监控权限。", "Check Accessibility and Input Monitoring in Settings.")
    static let unbound = Problem("该扇区尚未分配动作。", "No action assigned to this sector.")
    static let busy = Problem("请先结束当前操作。", "Finish the current action first.")
    static let path = Problem("请选择本机文档、文件夹或 .app。", "Choose a local document, folder or .app.")
    static let stopped = Problem("已取消。", "Cancelled.")
    static let invalidName = Problem("名称为空、重复或过长。", "Name is empty, duplicated, or too long.")
    static let input = Problem("鼠标绑定无效。左键和滚动需修饰键，左键不能按住再左键确认。", "Left click and scrolling need a modifier. Left click cannot confirm itself while held.")
}

// Preserve additions made by other versions, even inside a moved macro step or a copied style.
enum JSON: Codable, Equatable {
    case null, bool(Bool), number(Decimal), string(String), array([JSON]), object([String: JSON])
    init(from decoder: Decoder) throws {
        let c = try decoder.singleValueContainer()
        if c.decodeNil() { self = .null }
        else if let b = try? c.decode(Bool.self) { self = .bool(b) }
        else if let n = try? c.decode(Decimal.self) { self = .number(n) }
        else if let s = try? c.decode(String.self) { self = .string(s) }
        else if let a = try? c.decode([JSON].self) { self = .array(a) }
        else { self = .object(try c.decode([String: JSON].self)) }
    }
    func encode(to encoder: Encoder) throws {
        var c = encoder.singleValueContainer()
        switch self {
        case .null: try c.encodeNil()
        case .bool(let b): try c.encode(b)
        case .number(let n): try c.encode(n)
        case .string(let s): try c.encode(s)
        case .array(let a): try c.encode(a)
        case .object(let o): try c.encode(o)
        }
    }
}

private struct Field: CodingKey {
    var stringValue: String
    init(stringValue: String) { self.stringValue = stringValue }
    var intValue: Int? { nil }
    init?(intValue: Int) { nil }
}

// Fields are required and non-optional. Migration fills only missing keys before decoding.
@dynamicMemberLookup
struct Record<Fields: Codable & Equatable>: Codable, Equatable {
    var fields: Fields
    var unknown: [String: JSON] = [:]
    init(_ fields: Fields) { self.fields = fields }
    subscript<T>(dynamicMember path: WritableKeyPath<Fields, T>) -> T {
        get { fields[keyPath: path] }
        set { fields[keyPath: path] = newValue }
    }
    init(from decoder: Decoder) throws {
        fields = try Fields(from: decoder)
        let c = try decoder.container(keyedBy: Field.self)
        let known = try JSONSerialization.jsonObject(with: JSONEncoder().encode(fields)) as? [String: Any] ?? [:]
        for key in c.allKeys where known[key.stringValue] == nil {
            unknown[key.stringValue] = try c.decode(JSON.self, forKey: key)
        }
    }
    func encode(to encoder: Encoder) throws {
        try fields.encode(to: encoder)
        if unknown.isEmpty { return }
        var c = encoder.container(keyedBy: Field.self)
        for (key,v) in unknown { try c.encode(v, forKey: Field(stringValue: key)) }
    }
}

enum Layout {
    static let counts = [4, 6, 8, 10, 12]
    static let all = Set("8963214750/*abcd".map(String.init))
    static func keys(_ count: Int) -> [String] {
        let order = [4:"8624", 6:"893217", 8:"89632147", 10:"8a9632b147", 12:"8a96c32b14d7"]
        return (order[count] ?? "89632147").map(String.init)
    }
    static let global = "__global__"
    static let accents = ["#74DECC","#73C8FF","#A0AAFF","#DAA5FF","#FF97AF","#FFBD76","#DFE987"]
}

struct Slot: Equatable, Codable {
    var name = ""
    var token = ""
    init(_ token: String = "", name: String = "") { self.name = name; self.token = token }
    init(from decoder: Decoder) throws {
        var pair = try decoder.unkeyedContainer()
        name = try pair.decode(String.self)
        token = try pair.decode(String.self)
        guard pair.isAtEnd else { throw Problem.invalid }
    }
    func encode(to encoder: Encoder) throws {
        var pair = encoder.unkeyedContainer()
        try pair.encode(name); try pair.encode(token)
    }
}

struct Rule: Equatable, Codable {
    var direct: Bool = false
    var index: Int
    init(_ index: Int, direct: Bool = false) { self.index = index; self.direct = direct }
    init(from decoder: Decoder) throws {
        var c = try decoder.unkeyedContainer()
        direct = try c.decode(Bool.self)
        index = try c.decode(Int.self)
        guard c.isAtEnd else { throw Problem.invalid }
    }
    func encode(to encoder: Encoder) throws {
        var c = encoder.unkeyedContainer()
        try c.encode(direct); try c.encode(index)
    }
}

struct Paint: Codable, Equatable {
    var label = ""
    var count = 8
    var accent = Layout.accents[0]
    var colors: [String:String] = [:]
    var web_preset: String?
    var pngIcons: [String:String]?
    var extensions: [String:JSON]?
    var gallery: TemplateStamp?
}
typealias Style = Record<Paint>

enum Gesture: String, Codable, CaseIterable { case hold, double }
enum Confirm: String, CaseIterable { case stay, click, release }
enum WheelMode: String, Codable, CaseIterable { case page, select, off }
enum Palette: String, Codable, CaseIterable { case system, light, dark }

enum Trigger: Int, Codable, CaseIterable {
    case forward = 2, back = 1, middle = 3, right = 4, left = 5
    case up = 6, down = 7, tiltLeft = 8, tiltRight = 10
    var scroll: Bool { rawValue >= 6 }
    var needsModifier: Bool { self == .left || scroll }
    var button: Int? {
        switch self {
        case .left: return 0
        case .right: return 1
        case .middle: return 2
        case .back: return 3
        case .forward: return 4
        default: return nil
        }
    }
    func title(_ l: Language) -> String {
        switch self {
        case .forward: return l("前侧键","Forward")
        case .back: return l("后侧键","Back")
        case .middle: return l("中键","Middle")
        case .right: return l("右键","Right")
        case .left: return l("左键","Left")
        case .up: return l("滚轮向上","Scroll up")
        case .down: return l("滚轮向下","Scroll down")
        case .tiltLeft: return l("横滚向左","Scroll left")
        case .tiltRight: return l("横滚向右","Scroll right")
        }
    }
}

struct PadFields: Codable, Equatable {
    var format = "orbitpad-macos-1"
    var schema_version = 4
    var language = Language.system
    var palette = Palette.system
    var dials: [String:UserDial] = [:]
    var mouseExtras: [MouseBinding] = []
    var keepShortClick = false
    var excludedApps: [String] = []
    var pauseFullscreen = false
    var pauseShortcut = ""
    var mouse_enabled = true
    var keyboard_enabled = false
    var mouse_button = Trigger.forward
    var mouse_mods = 0
    var mouse_gesture = Gesture.hold
    var mouse_hold_ms = 400
    var mouse_double_ms = 350
    var mouse_release = false
    var mouse_hold_click = false
    var mouse_wheel = WheelMode.page
    var wheel_direction = 1
    var wheel_enabled = true
    var global_follow = true
    var context_rules: [ContextRule] = []
    var site_matching = false
    var scale = 100
    var animations = true
    var finish = WheelFinish.midnight
    var transparency = 5
    var wheelOpacity = 100
    var reduceMotion = false
    var titles: [String] = []
    var layers: [[String:Slot]] = []
    var wheel_style: [String:Style] = [:]
    var icons: [String:[String:String]] = [:]
    var rules: [String:Rule] = [:]
    var global_ring = "common"
    var extras: [String:[Int]] = [:]
    var app_labels: [String:String] = [:]
    var custom_actions: [String:CustomAction] = [:]
    var macros: [String:Macro] = [:]
    var prompts = PromptLibrary.defaults
    var assistant = AssistantSettings.defaults
    var managed:[String:InstalledWheel] = [:]
}

typealias Profile = Record<PadFields>

extension Record where Fields == PadFields {
    static func fresh(language: Language = .system) -> Self {
        var p = Profile(PadFields(language: language))
        p.appendWheel("common", ["copy","paste","redo","find","save","select","undo","cut"])
        p.appendWheel("browser", ["tab","tab_next","forward","address","refresh","reopen","back","tab_prev"], accent: 5)
        p.appendWheel("files", ["up","new_window","forward","downloads_folder","go_folder","properties","back","home_folder"], accent: 1)
        p.appendWheel("edit", ["select","copy","paste","redo","save","undo","cut","find"], accent: 2)
        p.appendWheel("text", ["line_home","bold","italic","underline","line_end","plain","find_next","print"], accent: 3)
        p.global_ring = "common"
        p.extras[Layout.global] = [3]
        for (id, label, first, others) in [
            (Apps.chrome,"Google Chrome",1,[0,3]), (Apps.safari,"Safari",1,[0,3]),
            (Apps.finder,"Finder",2,[0]), (Apps.textEdit,"TextEdit",3,[4,0])
        ] {
            p.rules[id] = Rule(first); p.app_labels[id] = label; p.extras[id] = others
        }
        return p
    }

    mutating func appendWheel(_ id: String, _ codes: [String], accent: Int = 0) {
        self.titles.append(id)
        self.layers.append(Dictionary(uniqueKeysWithValues: zip(Layout.keys(8), codes.map { Slot("OD:" + $0) })))
        self.wheel_style[id] = Style(Paint(accent: Layout.accents[accent]))
    }

    var confirm: Confirm {
        get { self.mouse_release ? .release : self.mouse_hold_click ? .click : .stay }
        set { self.mouse_release = newValue == .release; self.mouse_hold_click = newValue == .click }
    }
    var effectiveConfirm: Confirm { self.mouse_gesture == .double || self.mouse_button.scroll ? .stay : confirm }
    var inputDescription: String {
        let l = self.language
        let name = Chord.symbols(self.mouse_mods) + self.mouse_button.title(l)
        if self.mouse_button.scroll { return name + l(" · 留盘"," · Stay open") }
        if self.mouse_gesture == .double { return name + l(" · 双击留盘"," · Double-click") }
        let action: String
        switch confirm {
        case .stay: action = l("松手留盘","Stay open")
        case .click: action = l("按住并点击","Hold + click")
        case .release: action = l("松手执行","Release to run")
        }
        return "\(name) · \(self.mouse_hold_ms) ms · \(action)"
    }
    var globalIndex: Int { self.titles.firstIndex(of: self.global_ring) ?? 0 }
    func group(bundle: String?, hasWindow: Bool) -> String {
        guard self.global_follow, hasWindow, let bundle, self.rules[bundle] != nil else { return Layout.global }
        return bundle
    }
    func indices(_ app: String) -> [Int] {
        let key = self.rules[app] == nil ? Layout.global : app
        return [self.rules[key]?.index ?? globalIndex] + (self.extras[key] ?? [])
    }
    func users(_ index: Int) -> [String] { apps.filter { indices($0).contains(index) } }
    var apps: [String] { [Layout.global] + self.rules.keys.sorted { appName($0).localizedStandardCompare(appName($1)) == .orderedAscending } }
    func appName(_ id: String) -> String {
        if id == Layout.global { return self.language("全局默认","Global Default") }
        if id == Apps.finder && self.app_labels[id] == "Finder" { return self.language("访达","Finder") }
        if id == Apps.textEdit && self.app_labels[id] == "TextEdit" { return self.language("文本编辑","TextEdit") }
        return self.app_labels[id] ?? id
    }
    func title(_ i: Int) -> String {
        guard self.titles.indices.contains(i) else { return "—" }
        let id = self.titles[i]
        if let s = self.wheel_style[id]?.label, !s.isEmpty { return s }
        let l = self.language
        switch id {
        case "common": return l("常用操作","Essentials")
        case "browser": return l("浏览器","Browser")
        case "files": return l("文件管理","Files")
        case "edit": return l("编辑","Editing")
        case "text": return l("文本与格式","Text & Format")
        default: return id
        }
    }
    func style(_ i: Int) -> Style { self.wheel_style[self.titles[i]] ?? Style(Paint()) }
    func keys(_ i: Int) -> [String] { Layout.keys(style(i).count) }
    func slot(_ i: Int, _ k: String) -> Slot { self.layers[i][k] ?? Slot() }
    mutating func link(_ app: String, _ ids: [Int]) throws {
        guard (1...6).contains(ids.count), Set(ids).count == ids.count, ids.allSatisfy(self.layers.indices.contains) else { throw Problem.limit }
        if app == Layout.global { self.global_ring = self.titles[ids[0]] }
        else { self.rules[app] = Rule(ids[0], direct: self.rules[app]?.direct ?? false) }
        self.extras[app] = Array(ids.dropFirst())
    }
    mutating func removeApp(_ id: String) {
        guard id != Layout.global else { return }
        self.rules[id] = nil; self.extras[id] = nil; self.app_labels[id] = nil
    }
    mutating func addWheel(to app: String, copying source: Int? = nil) throws -> Int {
        let id = UUID().uuidString
        let current = indices(app)
        guard current.count < 6, self.titles.count < 256 else { throw Problem.limit }
        var style = source.map { self.style($0) } ?? Style(Paint())
        let base = source.map { String(title($0).prefix(28)) + self.language(" 副本"," Copy") } ?? self.language("新圆盘","New wheel")
        var name = base, suffix = 1
        while self.titles.indices.contains(where: { title($0) == name }) { suffix += 1; name = "\(base) \(suffix)" }
        style.gallery = nil
        style.label = name
        let index = self.titles.count
        if let source { self.icons[id] = self.icons[self.titles[source]] }
        let slots = source.map { self.layers[$0] } ?? [:]
        self.titles.append(id); self.layers.append(slots); self.wheel_style[id] = style
        try link(app, current + [index])
        return index
    }
    mutating func swap(_ i: Int, _ a: String, _ b: String) {
        guard a != b else { return }
        let id = self.titles[i]
        if var png = self.wheel_style[id]?.pngIcons {
            (png[a],png[b]) = (png[b],png[a])
            self.wheel_style[id]?.pngIcons = png
        }
        let slot = self.layers[i][a], icon = self.icons[id]?[a], color = self.wheel_style[id]?.colors[a]
        self.layers[i][a] = self.layers[i][b]; self.layers[i][b] = slot
        let otherIcon = self.icons[id]?[b], otherColor = self.wheel_style[id]?.colors[b]
        self.icons[id]?[a] = otherIcon; self.icons[id]?[b] = icon
        self.wheel_style[id]?.colors[a] = otherColor; self.wheel_style[id]?.colors[b] = color
    }
    func references(_ token: String) -> Bool { hasAIReference(token) || self.layers.contains { $0.values.contains { $0.token == token } } }
    func checkChildren() throws {
        let parents = Set(self.layers.indices.filter { i in self.layers[i].values.contains { $0.token.hasPrefix("OR:") } })
        for i in parents {
            for slot in self.layers[i].values where slot.token.hasPrefix("OR:") {
                guard let j = self.titles.firstIndex(of: String(slot.token.dropFirst(3))), !parents.contains(j) else { throw Problem.child }
            }
        }
    }
}
