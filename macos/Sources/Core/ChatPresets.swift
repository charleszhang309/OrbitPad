import Foundation

// A symbolic action keeps its meaning across systems. Never infer "pinned" from
// a chat's index or "search" from a command-palette shortcut.
struct ChatCommand: Identifiable, Equatable {
    static let bundle = "com.openai.codex"
    let id: String
    let zh: String
    let en: String
    let icon: String
    let shortcut: String
    let aliases:[String]
    init(_ id:String,_ zh:String,_ en:String,_ icon:String,_ shortcut:String="",_ aliases:[String]=[]) {
        self.id=id; self.zh=zh; self.en=en; self.icon=icon; self.shortcut=shortcut; self.aliases=aliases
    }
    var token:String { "OP:"+id }
    func name(_ l:Language)->String { l(zh,en) }
    var verified:Bool { ["commands","model","effort"].contains(id) }
    var disabled:Bool { shortcut.isEmpty && !["skill","capture"].contains(id) }
    func hint(_ l:Language)->String {
        if disabled { return l("不可用 · 可改绑","Unavailable · rebind") }
        if id == "skill" { return l("在光标处插入","Insert at cursor") }
        if id == "capture" {return l("系统截屏工具 · 手选区域","Screenshot · choose a region")}
        let keys=(try? Chord(shortcut).display) ?? "—"
        return verified ? keys : keys+l(" · 核对菜单"," · menu check")
    }
    static let list:[ChatCommand] = [
        .init("pin1","置顶对话 1","Pinned 1","pin"),
        .init("new","新建对话","New Chat","square.and.pencil","Cmd+N",["新对话","新建聊天","New Thread","New Conversation"]),
        .init("pin2","置顶对话 2","Pinned 2","pin.fill"),
        .init("files","文件搜索","Search Files","doc.text.magnifyingglass","Cmd+P",["搜索文件","查找文件","Find File","Go to File"]),
        .init("search","搜索 ChatGPT","Search ChatGPT","magnifyingglass"),
        .init("pending","待处理","Needs Attention","tray","Opt+Cmd+A",["Next Chat Needing Attention","下一个需关注的对话"]),
        .init("review","审查面板","Review","checklist","Ctrl+Shift+G",["Open Review Tab","Toggle Review Panel","打开审查标签页"]),
        .init("model","选择模型","Models","square.stack.3d.up","Ctrl+Cmd+M"),
        .init("effort","推理强度","Effort","slider.horizontal.3","Ctrl+Shift+M"),
        .init("find","查找","Find","magnifyingglass"),
        .init("select","全选","Select All","selection.pin.in.out","Cmd+A"),
        .init("copy","复制","Copy","doc.on.doc","Cmd+C",["拷贝"]),
        .init("cut","剪切","Cut","scissors","Cmd+X"),
        .init("replace","替换","Replace","arrow.left.arrow.right"),
        .init("paste","粘贴","Paste","doc.on.clipboard","Cmd+V"),
        .init("undo","撤销","Undo","arrow.uturn.backward","Cmd+Z",["还原"]),
        .init("save","保存","Save","square.and.arrow.down","Cmd+S",["存储"]),
        .init("redo","重做","Redo","arrow.uturn.forward","Shift+Cmd+Z"),
        .init("standalone","独立对话","Standalone","bubble.left","Opt+Cmd+O",["New Standalone Chat","新建独立对话"]),
        .init("folder","打开文件夹","Open Folder","folder","Cmd+O",["打开文件夹"]),
        .init("side","侧边对话","Side Chat","sidebar.right","Opt+Cmd+S",["Open Side Chat","打开侧边对话"]),
        .init("back","后退","Back","chevron.left","Cmd+[",["Navigate Back","Go Back"]),
        .init("bottom","底部面板","Bottom Panel","rectangle.bottomthird.inset.filled","Cmd+J",["Toggle Bottom Panel","切换底部面板"]),
        .init("forward","前进","Forward","chevron.right","Cmd+]",["Navigate Forward","Go Forward"]),
        .init("directory","复制项目目录","Copy Folder","folder.badge.gearshape","Shift+Cmd+C",["Copy Working Directory","复制工作目录"]),
        .init("link","复制对话链接","Copy Link","link","Opt+Cmd+L",["Copy Chat Deep Link","Copy Chat Link","拷贝对话链接"]),
        .init("path","复制会话路径","Copy Path","doc.on.doc","Opt+Shift+Cmd+C",["Copy Conversation Path","拷贝会话路径"]),
        .init("prev","上一对话","Prev Chat","arrow.left.to.line","Ctrl+Shift+Tab",["Previous Chat or Tab","上一对话或标签页","Previous Tab","上一个标签页"]),
        .init("next","下一对话","Next Chat","arrow.right.to.line","Ctrl+Tab",["Next Chat or Tab","下一对话或标签页","Next Tab","下一个标签页"]),
        .init("capture","区域截图","Capture Area","viewfinder"),
        .init("skill","技能菜单","Skills","sparkles"),
        .init("commands","命令菜单","Commands","command","Shift+Cmd+P")
    ]
    static let byID=Dictionary(uniqueKeysWithValues:list.map{($0.id,$0)})
    static func get(_ token:String)->ChatCommand? {
        token.hasPrefix("OP:") ? byID[String(token.dropFirst(3))] : nil
    }
}

enum ChatWheel:String, CaseIterable, Identifiable {
    case main, editing, project, assistant
    var id:String { "chat."+rawValue }
    var symbol:String {
        switch self {
        case .main:return "bubble.left.and.bubble.right"
        case .editing:return "text.cursor"
        case .project:return "folder"
        case .assistant:return "sparkles"
        }
    }
    func title(_ l:Language)->String {
        switch self {
        case .main:return "ChatGPT / Codex"
        case .editing:return l("编辑","Editing")
        case .project:return l("项目导航","Project")
        case .assistant:return l("AI 助手","AI Assistant")
        }
    }
    static let order="789456123".map(String.init)
    var actions:[String] {
        switch self {
        case .main:return ["pin1","new","pin2","files","search","pending","review","model","effort"]
        case .editing:return ["find","select","copy","cut","replace","paste","undo","save","redo"]
        case .project:return ["standalone","folder","side","back","bottom","forward","directory","link","path"]
        case .assistant:return ["prev","new","next","P1","paste","P2","capture","P3","skill"]
        }
    }
    func wheel(_ l: Language)->WheelSnapshot {
        let slots = Dictionary(uniqueKeysWithValues:zip(Self.order,actions).map { ($0,Slot("OP:"+$1)) })
        let tones = ["#80C5FA","#74DECC","#80C5FA","#FFBD76","#74DECC","#FFBD76","#A0AAFF","#74DECC","#DAA5FF"]
        return WheelSnapshot(slots:slots,style:Style(Paint(label:title(l),colors:Dictionary(uniqueKeysWithValues:zip(Self.order,tones)))),icons:[:])
    }
}

struct WheelSnapshot: Codable,Equatable {
    var slots:[String:Slot]
    var style:Style
    var icons:[String:String]
    init(slots:[String:Slot],style:Style,icons:[String:String]) {
        self.slots=slots; self.style=style; self.icons=icons
    }
    init(_ p: Profile,_ i:Int) {
        slots=p.layers[i]; style=p.style(i); icons=p.icons[p.titles[i]] ?? [:]
    }
    // Three-way update. Never reset a renamed, cleared, moved, or recolored slot.
    func updating(from base:Self,to new:Self)->Self {
        var result=self
        for k in Layout.all {
            if slots[k] == base.slots[k] { result.slots[k] = new.slots[k] }
            if icons[k] == base.icons[k] { result.icons[k] = new.icons[k] }
            if style.colors[k] == base.style.colors[k] { result.style.colors[k]=new.style.colors[k] }
        }
        if style.label == base.style.label { result.style.label=new.style.label }
        if style.count == base.style.count { result.style.count=new.style.count }
        if style.accent == base.style.accent { result.style.accent=new.style.accent }
        return result
    }
}
struct InstalledWheel:Codable,Equatable {
    let wheel:String
    let app:String
    let revision:String
    let original:WheelSnapshot
}
extension Record where Fields==PadFields {
    func managedIndex(_ id:String)->Int? {
        guard let entry=self.managed[id] else {return nil}
        return self.titles.firstIndex(of:entry.wheel)
    }
    func centerSlot(_ index:Int)->Bool {
        self.layers.indices.contains(index) && (self.layers[index]["5"] != nil ||
            self.managed.values.contains(where: { $0.wheel == self.titles[index] && $0.original.slots["5"] != nil }))
    }
    func editableKeys(_ i:Int)->[String] { keys(i) + (centerSlot(i) ? ["5"]:[]) }
    mutating func putWheel(_ wheel:WheelSnapshot,at i:Int) {
        self.layers[i]=wheel.slots
        let key=self.titles[i]
        self.wheel_style[key]=wheel.style
        self.icons[key]=wheel.icons
    }
    @discardableResult
    mutating func install(_ wheel:WheelSnapshot,id:String,app:String,appName:String,revision:String,reset:Bool=false) throws ->Int {
        let existing=self.rules[app] == nil ? [] : indices(app)
        let old=managedIndex(id)
        var links=existing
        let pos:Int
        if let i=old,let record=self.managed[id],!reset {
            guard record.app == app else {throw Problem.conflict}
            pos=i
            let updated=WheelSnapshot(self,i).updating(from:record.original,to:wheel)
            putWheel(updated,at:i)
        } else {
            guard self.titles.count < 256 else { throw Problem.limit }
            let identity=UUID().uuidString
            pos=self.titles.count
            self.titles.append(identity); self.layers.append([:])
            putWheel(wheel,at:pos)
            if let old, let at=links.firstIndex(of:old) { links[at]=pos }
        }
        if !links.contains(pos) { links.append(pos) }
        try link(app,links)
        if self.app_labels[app] == nil { self.app_labels[app]=appName }
        self.managed[id]=InstalledWheel(wheel:self.titles[pos],app:app,revision:revision,original:wheel)
        return pos
    }
    mutating func uninstall(_ id:String) throws {
        guard let item=self.managed[id], let i=managedIndex(id) else {throw Problem.missing}
        self.managed[id]=nil
        if self.rules[item.app] != nil {
            let rest=indices(item.app).filter{$0 != i}
            if rest.isEmpty { removeApp(item.app) } else { try link(item.app,rest) }
        }
        // An edited or shared wheel stays in the local wheel library for re-linking.
        guard WheelSnapshot(self,i)==item.original, users(i).isEmpty, self.global_ring != item.wheel,
              !self.mouseExtras.contains(where:{ $0.wheel == item.wheel }),
              !self.context_rules.contains(where:{ $0.ring == item.wheel }),
              !references("OR:"+item.wheel),!references("OW:"+item.wheel) else {return}
        self.titles.remove(at:i); self.layers.remove(at:i)
        self.wheel_style[item.wheel]=nil; self.icons[item.wheel]=nil
        for key in Array(self.rules.keys) where (self.rules[key]?.index ?? 0) > i { self.rules[key]?.index -= 1 }
        for key in Array(self.extras.keys) { self.extras[key]=self.extras[key]?.map{$0>i ? $0-1:$0} }
    }
    mutating func installChat(_ selection:Set<ChatWheel>,preferred:ChatWheel?=nil,reset:Bool=false) throws {
        guard !selection.isEmpty else {throw Problem.missing}
        var p=self
        for preset in ChatWheel.allCases where selection.contains(preset) {
            let wheel=preset.wheel(p.language)
            for s in wheel.slots.values where s.token.hasPrefix("OP:P") && p.prompts.item(for:s.token) == nil {
                throw Problem("请先在提示词管理中恢复默认模板。","Restore the default templates in Prompts first.")
            }
            try p.install(wheel,id:preset.id,app:ChatCommand.bundle,appName:"ChatGPT",revision:"1",reset:reset)
        }
        if let preferred, let index=p.managedIndex(preferred.id) {
            try p.link(ChatCommand.bundle,[index]+p.indices(ChatCommand.bundle).filter{$0 != index})
        }
        try p.validate()
        self=p
    }
}
