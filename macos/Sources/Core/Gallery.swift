import Foundation

enum TemplateGroup:String,Codable,CaseIterable {
    case all, installed, updates, context, shared, productivity, applications, office, adobe
    func name(_ l:Language) -> String {
        switch self {
        case .all: return l("全部","All")
        case .installed: return l("已安装","Installed")
        case .updates: return l("可更新","Updates")
        case .context: return l("上下文操作","Context actions")
        case .shared: return l("跨平台","Cross-platform")
        case .productivity: return l("效率","Productivity")
        case .applications: return l("应用","Applications")
        case .office: return "Office"
        case .adobe: return "Adobe"
        }
    }
}

struct TemplateStamp:Codable,Equatable {
    let group:TemplateGroup
    let name:String
    var version:Int
    var id:String { group.rawValue + ":" + name }
}

extension WheelSnapshot {
    var hasAssignedActions:Bool { slots.values.contains { !$0.token.isEmpty } }
}

struct WheelTemplate:Identifiable {
    var stamp:TemplateStamp
    var wheel:WheelSnapshot
    var disabled:[String:String] = [:]
    var id:String { stamp.id }
    var available:Bool { wheel.hasAssignedActions }
    static func bundled(_ l:Language) -> [Self] {
        // Local commands are specified here only. A remote template cannot add one.
        func key(_ zh:String,_ en:String,_ chord:String = "") -> Slot {
            Slot(chord.isEmpty ? "" : "MK:"+chord,name:l(zh,en))
        }
        func od(_ code:String) -> Slot { Slot("OD:"+code) }
        func actions(_ codes:String) -> [Slot] { codes.split(separator:" ").map { od(String($0)) } }
        func make(_ group:TemplateGroup,_ zh:String,_ en:String,_ tone:Int,_ list:[Slot]) -> Self {
            let slots = Dictionary(uniqueKeysWithValues:zip(Layout.keys(8)+["5"],list))
            let style = Style(Paint(label:l(zh,en),accent:Layout.accents[tone]))
            return Self(stamp:TemplateStamp(group:group,name:zh,version:1),
                        wheel:WheelSnapshot(slots:slots,style:style,icons:[:]),
                        disabled:slots.filter { $0.value.token.isEmpty }.mapValues { _ in "Windows" })
        }
        func smart(_ codes:String) -> [Slot] {
            codes.split(separator:" ").map { od($0 == "copy" ? "copy" : "smart_"+$0) }
        }
        return [
            make(.shared,"跨平台编辑","Cross-platform editing",0,actions("copy paste plain select save cut undo redo find")),
            make(.shared,"跨平台浏览","Cross-platform browsing",5,actions("tab tab_next forward zoom_in refresh zoom_out back tab_prev address")),
            make(.productivity,"常用操作","Essentials",1,actions("copy paste redo")+[key("截屏","Screenshot","Shift+Cmd+4")]+actions("save select undo cut find")),
            make(.productivity,"窗口管理","Window management",2,[
                key("最大化","Maximize"),key("下一桌面","Next space","Ctrl+Right"),key("靠右","Tile right"),od("minimize"),
                key("还原","Restore"),key("显示桌面","Desktop","F11"),key("靠左","Tile left"),key("上一桌面","Prev space","Ctrl+Left"),key("调度中心","Mission Ctrl","Ctrl+Up")]),
            make(.productivity,"文件管理","File management",3,[
                od("new_window"),od("folder"),od("forward"),od("properties"),key("重命名","Rename"),key("刷新","Refresh"),
                od("back"),key("复制路径","Copy path","Opt+Cmd+C"),od("go_folder")]),
            make(.applications,"网页浏览","Web browsing",4,actions("tab tab_next forward zoom_in")+[key("强制刷新","Hard reload")]+actions("zoom_out back tab_prev reopen")),
            make(.applications,"编程开发","Development",0,[
                key("打开","Open","Cmd+O"),key("下一标签","Next tab","Ctrl+Tab"),key("全局查找","Search all","Cmd+Shift+F"),
                key("注释","Comment","Cmd+/"),key("调试","Debug","F5"),key("格式化","Format","Opt+Shift+F"),
                key("侧边栏","Sidebar","Cmd+B"),key("上一标签","Prev tab","Ctrl+Shift+Tab"),key("命令面板","Commands","Cmd+Shift+P")]),
            make(.applications,"办公编辑","Office editing",5,[
                key("加粗","Bold","Cmd+B"),key("斜体","Italic","Cmd+I"),key("下划线","Underline","Cmd+U"),key("链接","Link","Cmd+K")]+actions("save print undo redo select")),
            make(.productivity,"媒体控制","Media controls",6,[
                od("dial_volume"),key("下一首","Next track"),key("播放暂停","Play/Pause"),key("静音","Mute"),od("dial_volume"),
                key("窗口截屏","Window shot"),key("上一首","Prev track"),key("录屏工具","Recording","Shift+Cmd+5"),key("快速设置","Settings")]),
            make(.context,"AI 文本助手","AI text assistant",0,smart("translate summary polish explain ask points select clip copy")),
            make(.context,"Codex 开发助手","Codex developer",1,smart("review debug comment refactor explain ask select clip copy")),
            make(.context,"剪贴板工具箱","Clipboard toolbox",2,smart("trim spaces join blank upper lower unique json clip")),
            make(.context,"Windows 效率工具","Windows productivity",3,
                 actions("sys_center sys_next sys_sound")+[key("音量混合器","Volume mixer")]+actions("sys_downloads sys_home sys_prev")+[key("切换窗口置顶","Always on top"),od("settings")]),
            make(.context,"阅读与研究","Reading & research",4,smart("points summary search translate explain ask select clip copy"))
        ]
    }

    static func online(_ l:Language, fetch:(String) async throws -> Data) async throws -> [Self] {
        let index = try PackIndex.read(await fetch("index.json"))
        var result = [Self]()
        for entry in index.packs {
            guard ["office","adobe"].contains(entry.id), let group = TemplateGroup(rawValue:entry.id) else {continue}
            let pack = try PluginPack.read(await fetch("kine-"+entry.id+".json"),entry:entry)
            for row in pack.profiles {
                var slots = [String:Slot](), blocked = [String:String]()
                for (k,pair) in row.keys {
                    let token = row.title == "Access" ? "" : mapped(row.title,pair)
                    if token.isEmpty && !pair[1].isEmpty { blocked[k] = pair[1] }
                    slots[k] = Slot(token,name:l(pair[0],english[pair[0]] ?? pair[0]))
                }
                let style = Style(Paint(label:row.title,accent:pack.color))
                result.append(Self(stamp:TemplateStamp(group:group,name:row.title,version:entry.version),
                                   wheel:WheelSnapshot(slots:slots,style:style,icons:[:]),disabled:blocked))
            }
        }
        guard !result.isEmpty else {throw Problem.invalid}
        return result
    }

    private static func mapped(_ title:String,_ pair:[String]) -> String {
        let key = pair.joined(separator:"|")
        let common = ["复制|Ctrl+C":"OD:copy","粘贴|Ctrl+V":"OD:paste","撤销|Ctrl+Z":"OD:undo","全选|Ctrl+A":"OD:select",
                      "查找|Ctrl+F":"OD:find","加粗|Ctrl+B":"MK:Cmd+B","斜体|Ctrl+I":"MK:Cmd+I","下划线|Ctrl+U":"MK:Cmd+U"]
        if let known = common[key] { return known }
        let commands:[String:[String:String]] = [
            "Word":["居中|Ctrl+E":"Cmd+E","靠左|Ctrl+L":"Cmd+L","靠右|Ctrl+R":"Cmd+R"],
            "Excel":["单元格格式|Ctrl+1":"Cmd+1","自动求和|Alt+=":"Cmd+Shift+T","筛选|Ctrl+Shift+L":"Cmd+Shift+F","向下填充|Ctrl+D":"Cmd+D"],
            "PowerPoint":["新幻灯片|Ctrl+M":"Cmd+Shift+N","复制对象|Ctrl+D":"Cmd+D","编组|Ctrl+G":"Cmd+Opt+G","取消编组|Ctrl+Shift+G":"Cmd+Opt+Shift+G"],
            "Outlook":["回复|Ctrl+R":"Cmd+R","新建|Ctrl+N":"Cmd+N","转发|Ctrl+F":"Cmd+J"],
            "OneNote":["新建页|Ctrl+N":"Cmd+N","插入链接|Ctrl+K":"Cmd+K"],
            "Photoshop":["新建图层|Ctrl+Shift+N":"Cmd+Shift+N","复制图层|Ctrl+J":"Cmd+J","自由变换|Ctrl+T":"Cmd+T","取消选择|Ctrl+D":"Cmd+D","曲线|Ctrl+M":"Cmd+M","色阶|Ctrl+L":"Cmd+L"],
            "Illustrator":["编组|Ctrl+G":"Cmd+G","取消编组|Ctrl+Shift+G":"Cmd+Shift+G","轮廓|Ctrl+Y":"Cmd+Y","前贴|Ctrl+F":"Cmd+F","后贴|Ctrl+B":"Cmd+B"],
            "Premiere Pro":["添加剪辑|Ctrl+K":"Cmd+K","导入|Ctrl+I":"Cmd+I","导出媒体|Ctrl+M":"Cmd+M","新建序列|Ctrl+N":"Cmd+N"],
            "After Effects":["新建合成|Ctrl+N":"Cmd+N","合成设置|Ctrl+K":"Cmd+K","复制图层|Ctrl+D":"Cmd+D","导入|Ctrl+I":"Cmd+I"],
            "InDesign":["置入|Ctrl+D":"Cmd+D","编组|Ctrl+G":"Cmd+G","取消编组|Ctrl+Shift+G":"Cmd+Shift+G","导出|Ctrl+E":"Cmd+E"],
            "Acrobat":["打开|Ctrl+O":"Cmd+O","高级搜索|Ctrl+Shift+F":"Cmd+Shift+F","实际大小|Ctrl+1":"Cmd+1"]
        ]
        return commands[title]?[key].map { "MK:"+$0 } ?? ""
    }
    private static let english:[String:String] = [
        "加粗":"Bold",
        "斜体":"Italic",
        "下划线":"Underline",
        "居中":"Center",
        "靠左":"Align left",
        "靠右":"Align right",
        "查找":"Find",
        "替换":"Replace",
        "复制":"Copy",
        "粘贴":"Paste",
        "撤销":"Undo",
        "全选":"Select All",
        "单元格格式":"Format cells",
        "自动求和":"AutoSum",
        "筛选":"Filter",
        "向下填充":"Fill down",
        "编辑单元格":"Edit cell",
        "上一工作表":"Prev sheet",
        "下一工作表":"Next sheet",
        "新幻灯片":"New slide",
        "复制对象":"Duplicate",
        "编组":"Group",
        "取消编组":"Ungroup",
        "从头放映":"Start show",
        "当前页放映":"From current",
        "上一页":"Prev page",
        "下一页":"Next page",
        "邮件":"Mail",
        "日历":"Calendar",
        "联系人":"Contacts",
        "搜索":"Search",
        "新建":"New",
        "回复":"Reply",
        "转发":"Forward",
        "标为已读":"Mark read",
        "新建页":"New page",
        "新建分区":"New section",
        "待办":"To-do",
        "插入链接":"Insert link",
        "打开":"Open",
        "导航窗格":"Navigation",
        "帮助":"Help",
        "新建图层":"New layer",
        "复制图层":"Dup. layer",
        "自由变换":"Transform",
        "实际像素":"Actual px",
        "适合屏幕":"Fit screen",
        "取消选择":"Deselect",
        "色阶":"Levels",
        "曲线":"Curves",
        "轮廓":"Outline",
        "适合画板":"Fit artboard",
        "锁定":"Lock",
        "隐藏":"Hide",
        "前贴":"Paste front",
        "后贴":"Paste back",
        "添加剪辑":"Add edit",
        "导出媒体":"Export media",
        "导入":"Import",
        "新建序列":"New sequence",
        "上一剪辑":"Prev edit",
        "下一剪辑":"Next edit",
        "新建合成":"New comp",
        "合成设置":"Comp setup",
        "预合成":"Pre-compose",
        "渲染队列":"Render queue",
        "上一帧":"Prev frame",
        "下一帧":"Next frame",
        "置入":"Place",
        "导出":"Export",
        "适合页面":"Fit page",
        "高级搜索":"Adv. search",
        "实际大小":"Actual size",
        "适合宽度":"Fit width",
    ]
}

struct GalleryRow:Identifiable {
    let entry:WheelTemplate
    let previous:Int?
    let update:Bool
    var id:String { entry.id }
}

struct GalleryFilter {
    var category = TemplateGroup.all
    var query = ""
    var selection = ""
    func rows(_ entries:[WheelTemplate],_ profile:Profile,_ app:String) -> [GalleryRow] {
        var list = entries
        var installed = [String:Int]()
        for i in profile.indices(app) {
            guard let stamp = profile.style(i).gallery, installed[stamp.id] == nil else {continue}
            installed[stamp.id] = i
            if !entries.contains(where:{$0.id == stamp.id}) {
                list.append(WheelTemplate(stamp:stamp,wheel:WheelSnapshot(profile,i)))
            }
        }
        return list.compactMap { item in
            let old = installed[item.id]
            let stamp = item.stamp
            let version = old.flatMap {profile.style($0).gallery?.version}
            let update = version.map {$0 < stamp.version} ?? false
            guard category == .all || category == stamp.group || category == .installed && old != nil || category == .updates && update else {return nil}
            let q = query.trimmingCharacters(in:.whitespaces)
            let names = [stamp.name,item.wheel.style.label,old.map {profile.title($0)} ?? "",stamp.group.name(profile.language)]
            guard q.isEmpty || names.contains(where:{$0.localizedCaseInsensitiveContains(q)}) else {return nil}
            if let old, !update, let local = profile.style(old).gallery {
                return GalleryRow(entry:WheelTemplate(stamp:local,wheel:WheelSnapshot(profile,old)),previous:old,update:false)
            }
            return GalleryRow(entry:item,previous:old,update:update)
        }
    }
}

extension Record where Fields == PadFields {
    func staging(_ item:WheelTemplate,app:String,replacing old:Int? = nil) throws -> Profile {
        guard apps.contains(app), item.available, item.stamp.version > 0 else {throw Problem.unsupported}
        var draft = self, links = indices(app)
        let existing = links.first {style($0).gallery?.id == item.id}
        guard existing == old else {throw Problem.conflict}
        if let old {
            guard let stamp = style(old).gallery, stamp.version < item.stamp.version else {throw Problem.conflict}
            try draft.link(app,Array(links.prefix(1)))
        }
        let i = try draft.addWheel(to:app)
        var wheel = item.wheel
        wheel.style.gallery = item.stamp
        wheel.style.label = uniqueTitle(wheel.style.label)
        draft.putWheel(wheel,at:i)
        if let old, let pos = links.firstIndex(of:old) {
            links[pos] = i
            try draft.link(app,links)
        }
        _ = try ProfileCodec.encoded(draft)
        return draft
    }

    func detaching(_ index:Int,app:String) throws -> Profile {
        guard apps.contains(app),indices(app).contains(index),style(index).gallery != nil else {throw Problem.missing}
        var draft = self
        try draft.link(app,indices(app).filter {$0 != index})
        _ = try ProfileCodec.encoded(draft)
        return draft
    }
}
