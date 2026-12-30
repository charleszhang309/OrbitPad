import Foundation

// Opt in only. Uses the installed app's public bundle identifier and the
// existing profile codec. No interaction with ChatGPT and no access to chats.
@main
enum ChatGPTWheel {
    static let bundle = "com.openai.codex"
    static let wheel = "chatgpt.mac"
    static let directions = [
        ("8","新建对话","New Chat","square.and.pencil","Cmd+N"),
        ("9","下一对话","Next Chat","arrow.right.to.line","Ctrl+Tab"),
        ("6","命令菜单","Commands","command","Shift+Cmd+P"),
        ("3","推理强度","Effort","slider.horizontal.3","Ctrl+Shift+M"),
        ("2","选择模型","Models","square.stack.3d.up","Ctrl+Cmd+M"),
        ("1","选择项目","Projects","folder","Opt+Shift+Cmd+O"),
        ("4","切换侧栏","Sidebar","sidebar.left","Cmd+B"),
        ("7","上一对话","Prev Chat","arrow.left.to.line","Ctrl+Shift+Tab")
    ]

    static func adding(to base: Profile) throws -> Profile {
        // Never replace an existing rule, an edited wheel, or a deleted rule's
        // retained wheel. Do not retrofit shortcuts into the shared global wheel.
        guard base.rules[bundle] == nil, !base.titles.contains(wheel) else { return base }
        var p = base
        let index = p.titles.count
        var slots = [String:Slot]()
        var symbols = [String:String]()
        for (key,zh,en,icon,value) in directions {
            let chord = try Chord(value)
            slots[key] = Slot("MK:" + chord.value, name: p.language(zh,en))
            symbols[key] = icon
        }
        p.titles.append(wheel)
        p.layers.append(slots)
        p.wheel_style[wheel] = Style(Paint(label:"ChatGPT", count:8, accent:"#65DEC1",
            colors:["6":"#FFC979","2":"#B8A6FF","3":"#B8A6FF"]))
        p.icons[wheel] = symbols
        try p.link(bundle,[index])
        p.app_labels[bundle] = "ChatGPT"
        try p.validate()
        return p
    }

    static func install() throws {
        let url = URL(fileURLWithPath:"/Applications/ChatGPT.app")
        guard Bundle(url:url)?.bundleIdentifier == bundle else { throw Problem.missing }
        var store = ProfileStore.local
        guard FileManager.default.fileExists(atPath:store.location.path) else { throw Problem.missing }
        let original = try store.load()
        guard original.global_follow else { throw Problem.conflict }
        let changed = try adding(to:original)
        guard changed != original else {
            print("已有 ChatGPT 规则或圆盘，保留原配置。")
            return
        }
        try store.save(changed)
        print("已添加 ChatGPT 专用盘，原配置备份目录为 " + store.backups.path)
    }

    static func main() {
        guard Array(CommandLine.arguments.dropFirst()) == ["--apply"] else {
            print("使用 --apply 将 ChatGPT 圆盘添加到已有的本机配置。")
            return
        }
        do {
            try install()
        } catch {
            FileHandle.standardError.write(Data((error.localizedDescription + "\n").utf8))
            exit(1)
        }
    }
}
