import Foundation

enum Apps {
    static let chrome = "com.google.Chrome"
    static let safari = "com.apple.Safari"
    static let finder = "com.apple.finder"
    static let textEdit = "com.apple.TextEdit"
    static let browsers = [chrome, safari]
}

// macOS virtual key codes (HIToolbox/Events.h). Configuration contains a Mac-specific
// token, never the Windows chord string. Only an explicit record action captures a key.
struct Chord: Equatable {
    static let names: [Int:String] = [
        0:"A",1:"S",2:"D",3:"F",4:"H",5:"G",6:"Z",7:"X",8:"C",9:"V",11:"B",
        12:"Q",13:"W",14:"E",15:"R",16:"Y",17:"T",18:"1",19:"2",20:"3",21:"4",
        22:"6",23:"5",24:"=",25:"9",26:"7",27:"-",28:"8",29:"0",30:"]",31:"O",
        32:"U",33:"[",34:"I",35:"P",37:"L",38:"J",39:"'",40:"K",41:";",42:"\u{5c}",
        43:",",44:"/",45:"N",46:"M",47:".",48:"Tab",49:"Space",50:"\u{60}",51:"Delete",
        96:"F5",97:"F6",98:"F7",99:"F3",100:"F8",101:"F9",103:"F11",109:"F10",111:"F12",
        115:"Home",116:"PageUp",118:"F4",119:"End",120:"F2",121:"PageDown",122:"F1",
        123:"Left",124:"Right",125:"Down",126:"Up"
    ]
    static let modifiers = [(1,"Ctrl","⌃"),(4,"Opt","⌥"),(2,"Shift","⇧"),(8,"Cmd","⌘")]
    static func symbols(_ bits: Int) -> String { modifiers.filter { bits & $0.0 != 0 }.map { $0.2 }.joined() }
    let code: Int
    let bits: Int
    init(code: Int, bits: Int) throws {
        guard let key = Self.names[code], (0...15).contains(bits),
              bits & 13 != 0 || key.hasPrefix("F") && key.count > 1,
              !(code == 49 && [5,8].contains(bits)), !(code == 48 && bits & 8 != 0),
              !(code == 12 && bits & 8 != 0) else { throw Problem.shortcut }
        self.code = code; self.bits = bits
    }
    init(_ string: String) throws {
        let parts = string.split(separator:"+", omittingEmptySubsequences:false).map(String.init)
        guard let key = parts.last, let code = Self.names.first(where: { $0.value == key })?.key else { throw Problem.shortcut }
        var mask = 0
        for part in parts.dropLast() {
            guard let flag = Self.modifiers.first(where: { $0.1 == part })?.0, flag & mask == 0 else { throw Problem.shortcut }
            mask |= flag
        }
        try self.init(code: code, bits: mask)
    }
    var value: String { (Self.modifiers.filter { bits & $0.0 != 0 }.map { $0.1 } + [Self.names[code]!]).joined(separator: "+") }
    var display: String {
        let glyphs = [123:"←",124:"→",125:"↓",126:"↑",48:"⇥",51:"⌫"]
        return Self.symbols(bits) + (glyphs[code] ?? Self.names[code]!)
    }
}

struct Builtin: Identifiable, Equatable {
    let id: String
    let zh: String
    let en: String
    let icon: String
    let value: String
    let apps: [String]
    init(_ name: String, _ zh: String, _ en: String, _ icon: String, _ command: String, _ apps: [String] = []) {
        id = "OD:" + name; self.zh = zh; self.en = en; self.icon = icon; value = command; self.apps = apps
    }
    func title(_ l: Language) -> String { l(zh,en) }
    var navigation: Bool { value.hasPrefix("@") }
    func supports(_ bundle: String) -> Bool { apps.isEmpty || apps.contains(bundle) }
    func chord(_ bundle: String) throws -> Chord {
        guard supports(bundle), !navigation else { throw Problem.unsupported }
        if bundle == Apps.safari {
            if id == "OD:tab_next" { return try Chord("Ctrl+Tab") }
            if id == "OD:tab_prev" { return try Chord("Ctrl+Shift+Tab") }
        }
        return try Chord(value)
    }
}

enum Catalog {
    static let groups: [(String,String,[Builtin])] = [
        ("常用操作","Essentials",[
            Builtin("copy","复制","Copy","doc.on.doc","Cmd+C"),
            Builtin("paste","粘贴","Paste","doc.on.clipboard","Cmd+V"),
            Builtin("undo","撤销","Undo","arrow.uturn.backward","Cmd+Z"),
            Builtin("redo","重做","Redo","arrow.uturn.forward","Shift+Cmd+Z"),
            Builtin("cut","剪切","Cut","scissors","Cmd+X"),
            Builtin("select","全选","Select All","selection.pin.in.out","Cmd+A"),
            Builtin("find","查找","Find","magnifyingglass","Cmd+F"),
            Builtin("save","保存","Save","square.and.arrow.down","Cmd+S"),
            Builtin("print","打印","Print","printer","Cmd+P"),
            Builtin("minimize","最小化","Minimize","minus.square","Cmd+M")
        ]),
        ("浏览器","Browser",[
            Builtin("tab","新标签页","New Tab","plus.square","Cmd+T",Apps.browsers),
            Builtin("tab_next","下一标签","Next Tab","arrow.right.to.line","Opt+Cmd+Right",Apps.browsers),
            Builtin("tab_prev","上一标签","Prev Tab","arrow.left.to.line","Opt+Cmd+Left",Apps.browsers),
            Builtin("address","地址栏","Address","location","Cmd+L",Apps.browsers),
            Builtin("refresh","刷新","Reload","arrow.clockwise","Cmd+R",Apps.browsers),
            Builtin("reopen","恢复标签","Reopen","arrow.counterclockwise","Shift+Cmd+T",Apps.browsers),
            Builtin("back","后退","Back","chevron.left","Cmd+[",Apps.browsers + [Apps.finder]),
            Builtin("forward","前进","Forward","chevron.right","Cmd+]",Apps.browsers + [Apps.finder]),
            Builtin("bookmark","添加书签","Bookmark","bookmark","Cmd+D",Apps.browsers),
            Builtin("zoom_in","放大","Zoom In","plus.magnifyingglass","Cmd+=",Apps.browsers),
            Builtin("zoom_out","缩小","Zoom Out","minus.magnifyingglass","Cmd+-",Apps.browsers),
            Builtin("history","Chrome 历史记录","Chrome History","clock","Cmd+Y",[Apps.chrome]),
            Builtin("downloads","Chrome 下载记录","Chrome Downloads","arrow.down.circle","Shift+Cmd+J",[Apps.chrome])
        ]),
        ("访达","Finder",[
            Builtin("up","上级目录","Enclosing","arrow.up","Cmd+Up",[Apps.finder]),
            Builtin("new_window","新建窗口","New Window","macwindow.badge.plus","Cmd+N",[Apps.finder]),
            Builtin("go_folder","前往文件夹","Go to Folder","folder","Shift+Cmd+G",[Apps.finder]),
            Builtin("downloads_folder","下载","Downloads","arrow.down.circle","Opt+Cmd+L",[Apps.finder]),
            Builtin("properties","显示简介","Get Info","info.circle","Cmd+I",[Apps.finder]),
            Builtin("home_folder","个人目录","Home","house","Shift+Cmd+H",[Apps.finder]),
            Builtin("folder","新建文件夹","New Folder","folder.badge.plus","Shift+Cmd+N",[Apps.finder]),
            Builtin("list","列表显示","List View","list.bullet","Cmd+2",[Apps.finder]),
            Builtin("column","分栏显示","Columns","rectangle.split.3x1","Cmd+3",[Apps.finder])
        ]),
        ("文本编辑","TextEdit",[
            Builtin("line_home","行首","Line Start","text.alignleft","Cmd+Left",[Apps.textEdit]),
            Builtin("line_end","行尾","Line End","text.alignright","Cmd+Right",[Apps.textEdit]),
            Builtin("bold","粗体","Bold","bold","Cmd+B",[Apps.textEdit]),
            Builtin("italic","斜体","Italic","italic","Cmd+I",[Apps.textEdit]),
            Builtin("underline","下划线","Underline","underline","Cmd+U",[Apps.textEdit]),
            Builtin("plain","匹配样式","Match Style","paintbrush","Opt+Shift+Cmd+V",[Apps.textEdit]),
            Builtin("find_next","查找下一个","Find Next","text.magnifyingglass","Cmd+G",[Apps.textEdit])
        ]),
        ("圆盘导航","Navigation",[
            Builtin("prev_ring","上一圆盘","Prev Wheel","chevron.left.circle","@previous"),
            Builtin("next_ring","下一圆盘","Next Wheel","chevron.right.circle","@next"),
            Builtin("edit","控制中心","Studio","slider.horizontal.3","@studio")
        ])
    ]
    static let all = groups.flatMap { $0.2 }
    static let byID = Dictionary(uniqueKeysWithValues: all.map { ($0.id,$0) })
}

enum Kind: String, CaseIterable, Codable {
    case builtin, key, text, delay, url, file, app, prompt, chat
    func name(_ l: Language) -> String {
        switch self {
        case .builtin: return l("内置动作","Built-in")
        case .key: return l("快捷键","Shortcut")
        case .text: return l("插入文本","Insert text")
        case .delay: return l("等待","Delay")
        case .url: return l("打开网址","Open URL")
        case .file: return l("打开文档或文件夹","Open document or folder")
        case .app: return l("启动应用","Open app")
        case .prompt: return l("提示词","Prompt")
        case .chat: return "ChatGPT / Codex"
        }
    }
    var icon: String {
        switch self {
        case .builtin: return "sparkle"
        case .key: return "keyboard"
        case .text: return "text.cursor"
        case .delay: return "clock"
        case .url: return "globe"
        case .file: return "doc"
        case .app: return "app"
        case .prompt: return "sparkles"
        case .chat: return "bubble.left.and.bubble.right"
        }
    }
    var initial: String {
        switch self {
        case .builtin: return "OD:copy"
        case .delay: return "250"
        case .key: return "Cmd+C"
        case .prompt: return "1"
        case .chat: return "commands"
        default: return ""
        }
    }
}

// Delay is stored as a number in v0.4, unlike the other payloads.
struct StepFields: Equatable, Codable {
    var type: Kind
    var value: String
    enum Keys: String, CodingKey { case type, value }
    init(_ kind: Kind, _ value: String? = nil) {
        self.type = kind; self.value = value ?? kind.initial
    }
    init(from decoder: Decoder) throws {
        let c = try decoder.container(keyedBy: Keys.self)
        type = try c.decode(Kind.self, forKey: .type)
        value = type == .delay ? String(try c.decode(Int.self, forKey:.value)) : try c.decode(String.self, forKey:.value)
    }
    func encode(to encoder: Encoder) throws {
        var c = encoder.container(keyedBy: Keys.self)
        try c.encode(type,forKey:.type)
        if type == .delay {
            guard let n = Int(value) else { throw Problem.invalid }
            try c.encode(n,forKey:.value)
        } else { try c.encode(value,forKey:.value) }
    }
}

typealias Step = Record<StepFields>
struct ActionFields: Codable, Equatable {
    var name: String
    var type: Kind
    var value: String
}
typealias CustomAction = Record<ActionFields>
struct MacroFields: Codable, Equatable {
    var name: String
    var app = ""
    var steps: [Step] = []
}
typealias Macro = Record<MacroFields>

extension Record where Fields == StepFields {
    init(_ kind: Kind, _ value: String? = nil) { self.init(StepFields(kind,value)) }
    func summary(_ l: Language, bundle: String = "") -> String {
        let value = fields.value
        switch fields.type {
        case .builtin:
            guard let b = Catalog.byID[value] else { return "—" }
            return b.title(l) + "   " + ((try? b.chord(bundle.isEmpty ? (b.apps.first ?? "") : bundle).display) ?? "")
        case .key: return (try? Chord(value).display) ?? value
        case .delay: return value + " ms"
        case .prompt: return "P" + value
        case .chat: return ChatCommand.byID[value]?.name(l) ?? "—"
        default: return value
        }
    }
    func validate() throws {
        let value = fields.value
        guard value.visible(max: 2048) else { throw Problem("内容不能为空或包含换行，最多 2048 字。","Use 1–2048 characters on one line.") }
        switch fields.type {
        case .key: _ = try Chord(value)
        case .builtin: guard Catalog.byID[value]?.navigation == false else { throw Problem.unsupported }
        case .delay:
            guard let ms = Int(value), (10...60_000).contains(ms) else { throw Problem("等待时间需在 10 到 60000 毫秒之间。","Delay must be 10–60000 ms.") }
        case .prompt: guard PromptLibrary.number(value) != nil else {throw Problem.invalid}
        case .chat: guard ChatCommand.byID[value] != nil else {throw Problem.invalid}
        case .text: break
        case .url:
            guard let url = URLComponents(string:value), let scheme = url.scheme?.lowercased(), ["https","http"].contains(scheme),
                  url.host?.isEmpty == false, url.user == nil, url.password == nil,
                  !value.contains(where: { $0.isWhitespace }), !value.contains("\u{5c}"),
                  url.url != nil, url.port.map({ (1...65535).contains($0) }) ?? true
            else { throw Problem("请输入不含登录信息的 HTTP 或 HTTPS 网址。","Use an HTTP or HTTPS URL without credentials.") }
        case .file, .app:
            guard value.hasPrefix("/"), !value.hasPrefix("//"), !value.contains("/../"),
                  !value.lowercased().hasSuffix(".exe"), !value.contains("\u{5c}"),
                  (value.lowercased().hasSuffix(".app") == (fields.type == .app)) else { throw Problem.path }
        }
    }
}

extension String {
    func visible(max: Int) -> Bool {
        !trimmingCharacters(in:.whitespacesAndNewlines).isEmpty && count <= max &&
        rangeOfCharacter(from: .controlCharacters.union(.newlines)) == nil
    }
}
