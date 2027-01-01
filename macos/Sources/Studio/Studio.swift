import SwiftUI
import UniformTypeIdentifiers

enum Page: String, CaseIterable, Identifiable {
    case design, apps, library, macros, plugins, settings, about
    var id: String { rawValue }
    func title(_ l: Language) -> String {
        switch self {
        case .design: return l("圆盘设计","Wheel Designer")
        case .apps: return l("应用管理","Applications")
        case .library: return l("动作库","Action Library")
        case .macros: return l("自定义宏","Macros")
        case .plugins: return l("插件商店","Plugin Store")
        case .settings: return l("设置","Settings")
        case .about: return l("关于与更新","About & Updates")
        }
    }
    var symbol: String {
        switch self {
        case .design: return "circle.hexagongrid"
        case .apps: return "macwindow.on.rectangle"
        case .library: return "square.grid.2x2"
        case .macros: return "bolt"
        case .plugins: return "puzzlepiece.extension"
        case .settings: return "slider.horizontal.3"
        case .about: return "info.circle"
        }
    }
}

enum SettingsTab: String, CaseIterable, Identifiable {
    case general, appearance, mouse, keyboard, scroll, via
    var id: String { rawValue }
    func title(_ l: Language) -> String {
        switch self {
        case .general: return l("全局设置","General")
        case .appearance: return l("圆盘外观","Appearance")
        case .mouse: return l("鼠标设置","Mouse")
        case .keyboard: return l("键盘设置","Keyboard")
        case .scroll: return l("滚轮设置","Scrolling")
        case .via: return l("VIA 设备","VIA")
        }
    }
}

struct Review: Identifiable {
    let id = UUID()
    let title: String
    let plan: Plan
}

@MainActor
final class Studio: ObservableObject {
    let runtime: Runtime
    let updates = UpdateCenter()
    private var store: ProfileStore
    @Published private(set) var draft: Draft {
        didSet {
            if oldValue.value.language != draft.value.language { remoteTemplates = [] }
            scheduleRecovery()
        }
    }
    private var checkpoint:DispatchWorkItem?
    private var recoveryURL:URL {store.directory.appendingPathComponent("draft.json")}
    @Published private(set) var pendingDraft=false
    private func scheduleRecovery(){
        checkpoint?.cancel()
        guard !pendingDraft,!recovery else{return}
        let url=recoveryURL
        guard dirty else {try? FileManager.default.removeItem(at:url);return}
        let job=DispatchWorkItem { [weak self] in
            guard let self,self.dirty else{return}
            do {
                try FileManager.default.createDirectory(at:self.store.directory,withIntermediateDirectories:true,attributes:[.posixPermissions:0o700])
                try self.store.export(self.p,to:url)
            } catch { /* Keep the last valid checkpoint during unfinished edits. */ }
        }
        checkpoint=job
        DispatchQueue.main.asyncAfter(deadline:.now()+0.85,execute:job)
    }
    func recoverEdits(_ restore:Bool){
        guard confirm(restore ? l("用上次草稿替换当前编辑？","Replace current edits with the prior draft?"):l("丢弃上次草稿？","Discard the prior draft?"),l("继续","Continue")) else{return}
        do {
            if restore {try draft.replace(ProfileCodec.decode(ProfileStore.read(recoveryURL)),recovery:recovery);normalize()}
            else {try FileManager.default.removeItem(at:recoveryURL)}
            pendingDraft=false
            scheduleRecovery()
        }catch{report(error)}
    }
    @Published var welcome = false {
        didSet {
            runtime.isolate(welcome)
            if !welcome { firstGuide = false }
        }
    }
    var firstGuide = false
    func history() throws -> [ProfileStore.Snapshot] { Array(try store.snapshots().prefix(10)) }
    func restore(_ item:ProfileStore.Snapshot) {
        do {
            let checked = try ProfileCodec.decode(ProfileStore.read(item.id))
            guard checked == item.profile else { throw Problem.conflict }
            try draft.replace(checked,recovery:recovery)
            normalize()
        } catch { report(error) }
    }
    @Published var page = Page.design
    @Published var tab = SettingsTab.general
    @Published var app = Layout.global
    @Published var index = 0
    @Published var key = "8"
    @Published var libraryToken = "OD:copy"
    @Published var macroID = ""
    @Published var step = 0
    @Published var search = false
    @Published var gallery = false
    @Published var remoteTemplates = [WheelTemplate]()
    @Published var incoming:IncomingWheel?
    @Published var review: Review?
    @Published var error = ""
    @Published private(set) var recovery = false
    @Published var layout = false
    var p: Profile { draft.value }
    var l: Language { p.language }
    var dirty: Bool { draft.dirty }
    var diskLocation: URL { store.location }
    var slot: Slot { p.slot(index,key) }
    var wheelID: String { p.titles[index] }
    var useCount: Int { p.users(index).count }
    private var lastWheel: [String:String] = [:]
    var canSave: Bool { recovery ? draft.restored : dirty }

    init(_ runtime: Runtime, personal: Bool) {
        self.runtime = runtime
        var store = ProfileStore.local
        do {
            let p = try store.load(personal:personal)
            draft = Draft(p)
        } catch {
            draft = Draft(Profile.fresh())
            recovery = true
            self.error = Language.system("无法读取当前配置。已暂停输入，原文件已保留。请在设置中恢复备份或重新载入。","Cannot load configuration. Input paused. The original file is intact. Restore a backup or reload in Settings.")
        }
        self.store = store
        pendingDraft=FileManager.default.fileExists(atPath:recoveryURL.path)
        index = draft.value.globalIndex
        if recovery { runtime.pause(true) }
    }

    func draftForReview(_ language:Language) {
        guard let id = Bundle.main.bundleIdentifier, id.hasSuffix(".Review") ||
            (id.hasSuffix(".Preview600") && CommandLine.arguments.contains("--review-gallery")) else{return}
        draft=Draft(.fresh(language:language));normalize()
    }
    func report(_ failure: Error) {
        error = (failure as? Problem)?.message(l) ?? failure.localizedDescription
    }
    func go(_ next: Page) { page = next }
    func select(app newApp: String) {
        lastWheel[app] = wheelID
        app = newApp
        let ids = p.indices(newApp)
        if let last = lastWheel[newApp], let i = p.titles.firstIndex(of:last), ids.contains(i) { index = i }
        else { index = ids[0] }
        key = p.keys(index)[0]
    }
    func select(wheel i: Int) {
        guard p.designIndices(app).contains(i) else { return }
        index = i; lastWheel[app] = p.titles[i]; key = p.keys(i)[0]
    }
    func advance(_ step: Int) {
        let ids = p.designIndices(app)
        select(wheel:ids[((ids.firstIndex(of:index) ?? 0)+step+ids.count)%ids.count])
    }
    func normalize() {
        if app != Layout.global && p.rules[app] == nil { app = Layout.global }
        if !p.designIndices(app).contains(index) { index = p.indices(app)[0] }
        if !p.editableKeys(index).contains(key) { key = p.keys(index)[0] }
        if !p.keyboard_enabled { layout = false }
        if p.macros[macroID] == nil { macroID = p.macros.keys.sorted().first ?? "" }
        step = min(max(0,step),max(0,(p.macros[macroID]?.steps.count ?? 0)-1))
        if libraryToken.hasPrefix("OD:dial_") && p.dial(libraryToken)==nil {libraryToken="OD:copy"}
        if libraryToken.hasPrefix("OX:") && p.custom_actions[String(libraryToken.dropFirst(3))] == nil { libraryToken = "OD:copy" }
        if libraryToken.hasPrefix("OP:P"), p.prompts.item(for:libraryToken)==nil { libraryToken = "OD:copy" }
    }
    @discardableResult
    func change(_ group: String = "", _ edit: (inout Profile) throws -> Void) -> Bool {
        var next = draft
        do {
            try next.change(group:group,edit)
            if next.value != p { draft = next; normalize() }
            return true
        } catch { report(error); return false }
    }
    func field<V>(_ path: WritableKeyPath<PadFields,V>, group: String = "") -> Binding<V> {
        Binding(get:{ self.p.fields[keyPath:path] }, set:{ value in self.change(group) { $0.fields[keyPath:path] = value } })
    }
    func undo() { draft.undo(); normalize() }
    func redo() { draft.redo(); normalize() }
    func discard(ask: Bool = true) {
        guard !ask || confirm(l("放弃未保存的修改？","Discard unsaved edits?"), l("放弃","Discard")) else { return }
        draft = Draft(draft.base); normalize()
    }
    func master(_ mouse: Bool, on: Bool) {
        guard !welcome else { return }
        guard !recovery else { report(Problem.invalid); return }
        do {
            try draft.master(mouse:mouse,on:on,store:&store)
            normalize(); runtime.apply(draft.base)
        } catch { report(error) }
    }
    @discardableResult
    func save() -> Bool {
        guard !recovery || draft.restored else { report(Problem.invalid); return false }
        do {
            try draft.apply(to:&store)
            if recovery { recovery = false; runtime.pause(false); scheduleRecovery() }
            runtime.apply(draft.base)
            return true
        } catch { report(error); return false }
    }

    func confirm(_ text: String, _ ok: String, info: String = "") -> Bool {
        let panel = NSAlert()
        panel.messageText = text; panel.informativeText = info
        panel.addButton(withTitle:ok); panel.addButton(withTitle:l("取消","Cancel"))
        return panel.runModal() == .alertFirstButtonReturn
    }

    func canClose() -> Bool {
        guard dirty else { return true }
        let panel = NSAlert()
        panel.messageText = l("保存对圆盘的修改？","Save your edits?")
        panel.informativeText = l("关闭后将丢失未保存的草稿。","Closing will discard the unsaved draft.")
        for label in [l("保存","Save"),l("取消","Cancel"),l("不保存","Don’t Save")] { panel.addButton(withTitle:label) }
        switch panel.runModal() {
        case .alertFirstButtonReturn: return save()
        case .alertThirdButtonReturn: discard(ask:false); return true
        default: return false
        }
    }
    func reload() {
        guard !dirty || confirm(l("重新载入并放弃草稿？","Reload and discard the draft?"),l("载入","Reload")) else { return }
        do {
            var newStore = store
            let configuration = try newStore.load()
            draft = Draft(configuration); store = newStore
            recovery = false; normalize(); runtime.pause(false); runtime.apply(configuration)
        } catch { report(error) }
    }
    func exportConfig() {
        let panel = NSSavePanel()
        panel.nameFieldStringValue = "OrbitPad-Mac.json"; panel.allowedContentTypes = [.json]
        guard panel.runModal() == .OK, let url = panel.url else { return }
        do { try store.export(p,to:url) } catch { report(error) }
    }
    func dropWheel(_ urls:[URL]) -> Bool {
        guard urls.count == 1, let url = urls.first, url.isFileURL, url.pathExtension.lowercased() == "json",
              url.host == nil || url.host == "" || url.host == "localhost",
              (try? url.resourceValues(forKeys:[.volumeIsLocalKey]).volumeIsLocal) == true else {return false}
        do {try prepareImport(ProfileStore.read(url));return true}
        catch {report(error);return false}
    }

    func prepareImport(_ data:Data) throws {
        let parsed = try Portable.parse(ProfileCodec.object(data))
        var test = Profile.fresh()
        test.putWheel(parsed.snapshot,at:0)
        _ = try ProfileCodec.encoded(test)
        incoming = parsed
    }

    func stageImport(_ wheel:WheelSnapshot,mode:Int) throws {
        var next = p, result = wheel
        let unique = p.uniqueTitle(wheel.style.label)
        if mode == 3 && unique != wheel.style.label {return}
        let add = mode == 0 || mode == 3
        let i = add ? try next.addWheel(to:app) : index
        if mode == 1 {
            result = WheelSnapshot(p,i)
            for (key,slot) in wheel.slots where (result.slots[key]?.token ?? "").isEmpty && !slot.token.isEmpty {
                result.slots[key] = slot
                result.icons[key] = wheel.icons[key]
                result.style.colors[key] = wheel.style.colors[key]
                var png = result.style.pngIcons ?? [:]
                png[key] = wheel.style.pngIcons?[key]
                result.style.pngIcons = png.isEmpty ? nil : png
            }
        } else {result.style.label = add ? unique : p.uniqueTitle(wheel.style.label,excluding:i)}
        next.putWheel(result,at:i)
        _ = try ProfileCodec.encoded(next)
        if !recovery {try store.snapshot(p)}
        draft.change { $0 = next }
        normalize()
        select(wheel:i)
        go(.design)
    }

    func importConfig(backup: Bool = false) {
        let panel = NSOpenPanel()
        panel.allowedContentTypes = [.json]; panel.canChooseDirectories = false
        if backup { panel.directoryURL = store.backups }
        guard panel.runModal() == .OK, let file = panel.url else { return }
        do {
            let data = try ProfileStore.read(file)
            if try ProfileCodec.object(data)["format"] as? String == "orbitpad-wheel-1" {
                try prepareImport(data)
                return
            }
            let (next,disabled) = try ProfileCodec.importing(data,into:p,app:app)
            let details = l("仅从可信来源恢复。请检查快捷键、文件路径和宏。保存后才生效，两项输入开关保持原状。",
                            "Only restore a trusted file. Review shortcuts, paths and macros. Input switches stay unchanged until you adjust them.")
            let count = l("圆盘 \(next.layers.count) 个，停用 \(disabled) 个不兼容的绑定。","\(next.layers.count) wheels, \(disabled) incompatible bindings disabled.")
            guard confirm(l("载入为草稿？","Load as draft?"),l("载入","Load"),info:count + "\n" + details) else { return }
            if !recovery {try store.snapshot(p)}
            try draft.replace(next,recovery:recovery)
            normalize()
            if next.layers.count > draft.base.layers.count, next.indices(app).contains(next.layers.count-1) {
                select(wheel:next.layers.count-1)
            }
            go(.design)
        } catch { report(error) }
    }

    func addWheel(copy: Bool) {
        var i = 0
        if change("", { p in i = try p.addWheel(to:self.app,copying:copy ? self.index : nil) }) { select(wheel:i) }
    }
    func link(_ ids: [Int]) { change { try $0.link(self.app,ids) } }
    func assign(_ token: String) {
        if change("", { p in
            if token != p.slot(self.index,self.key).token && token.hasPrefix("OP:") {
                p.icons[self.wheelID]?[self.key] = nil
            }
            p.wheel_style[self.wheelID]?.pngIcons?[self.key] = nil
            p.layers[self.index][self.key] = Slot(token)
            if token.isEmpty {
                p.icons[self.wheelID]?[self.key] = nil
                p.wheel_style[self.wheelID]?.colors[self.key] = nil
            }
            try p.checkChildren()
        }) { page = .design }
    }
    func addApplication() {
        let panel = NSOpenPanel()
        panel.directoryURL = URL(fileURLWithPath:"/Applications")
        panel.allowedContentTypes = [.applicationBundle]
        guard panel.runModal() == .OK, let url = panel.url else { return }
        guard let bundle = Bundle(url:url), let id = bundle.bundleIdentifier, id.isBundleID, id != Bundle.main.bundleIdentifier else {
            report(Problem.invalid); return
        }
        let name = (bundle.object(forInfoDictionaryKey:"CFBundleDisplayName") as? String) ?? url.deletingPathExtension().lastPathComponent
        if p.rules[id] == nil {
            guard change("", { p in
                try p.link(id,[p.globalIndex]); p.app_labels[id] = String(name.prefix(100))
            }) else { return }
        }
        select(app:id)
    }
    func reviewAction(_ token: String, single: Int? = nil) {
        do { review = Review(title:p.name(token),plan:try p.plan(for:token,single:single)) }
        catch { report(error) }
    }
}
