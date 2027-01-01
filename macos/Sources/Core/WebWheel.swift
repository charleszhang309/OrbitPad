import Foundation

struct WebAction {
    let zh: String
    let en: String
    let icon: String
    let code: Int
    let bits: Int
    init(_ zh: String, _ en: String, _ icon: String, _ code: Int, _ bits: Int = 0) {
        self.zh = zh; self.en = en; self.icon = icon; self.code = code; self.bits = bits
    }
    var hint: String { Chord.symbols(bits) + (Chord.names[code] ?? "") }
}

enum WebWheel: String, CaseIterable {
    case chat = "chatgpt.com", github = "github.com", bili = "www.bilibili.com"
    var accent: String {
        switch self {
        case .chat: return "#66DDB6"
        case .github: return "#BAABFF"
        case .bili: return "#FF91B4"
        }
    }
    func name(_ l: Language) -> String {
        switch self {
        case .chat: return l("ChatGPT 网页版","ChatGPT Web")
        case .github: return "GitHub"
        case .bili: return l("哔哩哔哩","Bilibili")
        }
    }
    // Clockwise from north, then center. Only this table can authorize bare keys.
    var actions: [WebAction] {
        switch self {
        case .chat: return [
            .init("新建对话","New chat","square.and.pencil",31,10),
            .init("上传文件","Upload file","paperclip",32,8),
            .init("搜索对话","Search chats","magnifyingglass",40,8),
            .init("页面查找","Find on page","doc.text.magnifyingglass",3,8),
            .init("推理强度","Thinking effort","brain",46,3),
            .init("缩小","Zoom out","minus.magnifyingglass",27,8),
            .init("切换侧栏","Toggle sidebar","sidebar.left",1,10),
            .init("放大","Zoom in","plus.magnifyingglass",24,8),
            .init("快捷键列表","Shortcuts","keyboard",44,8)]
        case .github: return [
            .init("搜索 GitHub","Search GitHub","magnifyingglass",44),
            .init("查找文件","Find file","folder",17),
            .init("前进","Forward","arrow.right",30,8),
            .init("永久链接","Permalink","link",16),
            .init("快捷键列表","Shortcuts","keyboard",44,2),
            .init("行级追溯","Blame","list.bullet",11),
            .init("后退","Back","arrow.left",33,8),
            .init("页面查找","Find on page","doc.text.magnifyingglass",3,8),
            .init("网页编辑器","Web editor","chevron.left.forwardslash.chevron.right",47)]
        case .bili: return [
            .init("提高音量","Volume up","speaker.wave.3",126),
            .init("播放或暂停","Play / pause","playpause",49),
            .init("快进","Seek forward","goforward",124),
            .init("全屏","Fullscreen","arrow.up.left.and.arrow.down.right",3),
            .init("降低音量","Volume down","speaker.wave.1",125),
            .init("静音切换","Mute","speaker.slash",46),
            .init("快退","Seek back","gobackward",123),
            .init("弹幕开关","Danmaku","text.bubble",2),
            .init("播放或暂停","Play / pause","playpause",49)]
        }
    }
    static let keys = Layout.keys(8) + ["5"]
    func token(_ key: String) -> String { "OS:" + rawValue + ":" + key }
    static let catalog: [String:(wheel:WebWheel, action:WebAction)] = {
        var table = [String:(WebWheel,WebAction)]()
        for wheel in allCases {
            for (key,action) in zip(keys,wheel.actions) { table[wheel.token(key)] = (wheel,action) }
        }
        return table
    }()
}

extension Record where Fields == PadFields {
    mutating func installWeb(_ wheel: WebWheel) throws {
        let host = wheel.rawValue
        guard !self.context_rules.contains(where:{ $0.covers(host) }) else {
            throw Problem("已有规则覆盖此网站，请检查原规则。","A rule already covers this site. Review it first.")
        }
        guard self.titles.count < 256 else { throw Problem.limit }
        let base = wheel.name(self.language)
        var name = base, n = 1
        while self.titles.indices.contains(where:{ title($0) == name }) { n += 1; name = "\(base) \(n)" }
        let id = UUID().uuidString
        var next = self
        next.titles.append(id)
        next.layers.append(Dictionary(uniqueKeysWithValues:WebWheel.keys.map { ($0,Slot(wheel.token($0))) }))
        next.wheel_style[id] = Style(Paint(label:name,accent:wheel.accent,web_preset:host))
        next.context_rules.append(ContextRule(app:"",mode:.host,value:host,ring:id))
        try next.validateContext()
        self = next
    }
}
