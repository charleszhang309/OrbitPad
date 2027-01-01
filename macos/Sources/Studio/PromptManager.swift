import SwiftUI
import UniformTypeIdentifiers

struct PromptManager: View {
    @EnvironmentObject private var studio: Studio
    @Environment(\.dismiss) private var dismiss
    @State private var selected: String?
    @State private var query = ""
    @State private var category = ""
    @State private var showIcons = false
    @State private var message = ""
    @FocusState private var editingName: Bool

    init(initialID: String? = nil) { _selected = State(initialValue:initialID) }

    private var l: Language { studio.l }
    private var library: PromptLibrary { studio.p.prompts }
    private var items: [PromptItem] { library.items }
    private var categories: [String] {
        Set(items.map { $0.category }.filter { !$0.isEmpty }).sorted { $0.localizedStandardCompare($1) == .orderedAscending }
    }
    private var filtered: [PromptItem] {
        let pattern = query.trimmingCharacters(in:.whitespacesAndNewlines)
        return items.filter { item in
            guard category.isEmpty || category == item.category else { return false }
            return pattern.isEmpty || [item.token,item.name,item.displayName(l),item.category,item.text].contains {
                $0.localizedCaseInsensitiveContains(pattern)
            }
        }
    }
    private var canReorder: Bool { query.isEmpty && category.isEmpty }

    var body: some View {
        VStack(alignment:.leading,spacing:16) {
            HStack {
                RowTitle("text.bubble",l("提示词管理","Prompt Library"),
                         l("修改会同步到引用这条提示词的圆盘和宏。","Edits apply to every wheel and macro that uses this prompt."))
                Spacer()
                Menu {
                    Button(l("导入提示词…","Import Prompts…")) { importPrompts() }
                    Button(l("导出提示词…","Export Prompts…")) { exportPrompts() }.disabled(items.isEmpty)
                    Divider()
                    Button(l("恢复默认模板…","Restore Templates…")) { restore() }
                } label: { Label(l("管理","Manage"),systemImage:"ellipsis.circle") }.fixedSize()
                Button(l("完成","Done")) { finish() }.keyboardShortcut(.cancelAction)
            }
            HStack(alignment:.top,spacing:14) {
                sidebar.frame(width:244)
                Surface {
                    if let selected, let item = library[selected] {
                        editor(item).id(selected)
                    } else {
                        VStack(spacing:12) {
                            Image(systemName:"text.bubble").font(.largeTitle).foregroundStyle(Color.orbit)
                            Text(items.isEmpty ? l("创建第一条提示词","Create your first prompt")
                                 : l("请选择一条提示词","Select a prompt")).font(.headline)
                        }.frame(maxWidth:.infinity,maxHeight:.infinity)
                    }
                }
            }
            Text(l("修改保留在草稿中，返回控制中心后点「保存并应用」。",
                   "Edits stay in your draft. Choose Save & Apply in the control center to activate them."))
                .font(.caption).foregroundStyle(.secondary)
        }
        .padding(20).frame(width:844,height:580)
        .onAppear {
            if selected.flatMap({library[$0]}) == nil {
                selected = library.item(for:studio.libraryToken)?.id ?? items.first?.id
            }
        }
        .onChange(of:query) { _,_ in matchSelection() }
        .onChange(of:category) { _,_ in matchSelection() }
        .alert(l("提示词管理","Prompt Library"),isPresented:Binding(get:{ !message.isEmpty },set:{ if !$0 { message = "" } })) {
            Button(l("好","OK")) { message = "" }
        } message: { Text(message) }
    }

    private var sidebar: some View {
        Surface(12) {
            VStack(alignment:.leading,spacing:10) {
                PaneHeader(l("我的提示词","My Prompts"),"\(items.count) / \(PromptLibrary.capacity)")
                Button { add() } label: {
                    Label(l("新建提示词","New Prompt"), systemImage:"plus").frame(maxWidth:.infinity)
                }.buttonStyle(.borderedProminent).controlSize(.large).disabled(items.count >= PromptLibrary.capacity)
                TextField(l("搜索名称、分类或正文","Search prompts"),text:$query).textFieldStyle(.roundedBorder)
                Picker(l("分类","Category"),selection:$category) {
                    Text(l("全部分类","All Categories")).tag("")
                    ForEach(categories,id:\.self) { Text($0).tag($0) }
                }.labelsHidden().frame(maxWidth:.infinity)
                List(selection:$selected) {
                    ForEach(filtered,id:\.id) { item in
                        HStack(spacing:10) {
                            Image(systemName:item.icon).frame(width:20)
                            VStack(alignment:.leading,spacing:3) {
                                Text(item.displayName(l)).lineLimit(1).fontWeight(.medium)
                                Text(item.category.isEmpty ? l("未分类","Uncategorized") : item.category)
                                    .font(.caption).foregroundStyle(.secondary).lineLimit(1)
                            }
                            Spacer(minLength:2)
                            Text("P"+item.id).font(.caption.monospacedDigit()).foregroundStyle(.secondary).lineLimit(1)
                        }.padding(.vertical,4).tag(item.id).moveDisabled(!canReorder)
                    }.onMove(perform:move)
                }.listStyle(.plain).scrollContentBackground(.hidden)
                if filtered.isEmpty { Text(l("没有匹配的提示词","No matching prompts")).foregroundStyle(.secondary) }
                Divider()
                HStack {
                    Text(canReorder ? l("拖动调整顺序","Drag to reorder") : l("清除筛选后可排序","Clear filters to reorder"))
                        .font(.caption).foregroundStyle(.secondary)
                    Spacer()
                    if canReorder, let i = items.firstIndex(where:{ $0.id == selected }) {
                        GlyphButton("arrow.up",l("上移","Move Up")) { move(IndexSet(integer:i),i-1) }.disabled(i == 0)
                        GlyphButton("arrow.down",l("下移","Move Down")) { move(IndexSet(integer:i),i+2) }.disabled(i+1 == items.count)
                    }
                }
            }
        }
    }

    private func editor(_ item: PromptItem) -> some View {
        let problem = validation(item)
        return VStack(alignment:.leading,spacing:12) {
            HStack(spacing:10) {
                Button { showIcons.toggle() } label: {
                    Image(systemName:item.icon).font(.title3).foregroundStyle(Color.orbit).frame(width:32,height:29)
                }.buttonStyle(.borderless).background(Color.orbit.opacity(0.1),in:RoundedRectangle(cornerRadius:8))
                    .accessibilityLabel(l("选择图标","Choose icon")).popover(isPresented:$showIcons) { icons(item.id) }
                TextField(l("提示词名称","Prompt name"),text:field(item.id,\.name,"name"))
                    .textFieldStyle(.roundedBorder).controlSize(.large).focused($editingName)
                Text("P"+item.id).font(.callout.monospacedDigit()).foregroundStyle(.secondary)
                GlyphButton("doc.on.doc",l("复制提示词","Duplicate Prompt")) { duplicate(item.id) }
                    .disabled(problem != nil || items.count >= PromptLibrary.capacity)
                GlyphButton("trash",l("删除提示词","Delete Prompt")) { remove(item.id) }
            }
            HStack {
                Text(l("分类","Category")).foregroundStyle(.secondary)
                TextField(l("输入分类名称","Enter category"),text:field(item.id,\.category,"category"))
                    .textFieldStyle(.roundedBorder)
                Menu(l("已有分类","Choose Category")) {
                    Button(l("未分类","Uncategorized")) { field(item.id,\.category,"category").wrappedValue = "" }
                    ForEach(categories,id:\.self) { name in
                        Button(name) { field(item.id,\.category,"category").wrappedValue = name }
                    }
                }.fixedSize()
            }
            Divider()
            HStack {
                Text(l("提示词正文","Prompt text")).font(.headline)
                Spacer()
                Text("\(item.text.unicodeScalars.count) / 2000").font(.caption.monospacedDigit()).foregroundStyle(.secondary)
            }
            TextEditor(text:field(item.id,\.text,"text")).font(.body).autocorrectionDisabled()
                .scrollContentBackground(.hidden).padding(9).frame(minHeight:72)
                .background(.quaternary.opacity(0.4),in:RoundedRectangle(cornerRadius:9))
                .overlay(alignment:.topLeading) {
                    if item.text.isEmpty {
                        Text(l("输入提示词，支持多行","Enter a prompt. Line breaks are supported."))
                            .foregroundStyle(.tertiary).padding(.horizontal,14).padding(.vertical,9).allowsHitTesting(false)
                    }
                }
                .accessibilityLabel(l("提示词正文","Prompt text"))
            if let problem { Text(problem).font(.caption).foregroundStyle(.orange) }
            HStack {
                Toggle(l("动态提示词 · 仅预览","Dynamic prompt · Preview only"),isOn:Binding(
                    get:{item.dynamic == true},set:{ enabled in
                        if enabled && studio.p.macros.values.contains(where: { macro in
                            macro.steps.contains { $0.type == .prompt && $0.value == item.id }
                        }) {
                            message = l("请先解除宏引用，或复制此提示词。","Remove macro references or duplicate this prompt first.")
                            return
                        }
                        studio.change { p in
                            if let i = p.prompts.items.firstIndex(where:{$0.id == item.id}) {
                                p.prompts.items[i].dynamic = enabled ? true : nil
                            }
                        }
                    }))
                if item.dynamic == true {
                    Menu(l("追加变量","Append variable")) {
                        ForEach(Smart.variables,id:\.self) { key in
                            Button("{"+key+"}") { field(item.id,\.text,"text").wrappedValue += "{"+key+"}" }
                        }
                    }.fixedSize()
                }
            }
            Label(item.dynamic == true ? l("只读取所用变量。文件需在访达中单选。不能用于宏。","Only referenced fields are read. Select one Finder item for files. Unavailable in macros.") : l("在 ChatGPT 或 Codex 当前输入框的光标处插入，不会发送。",
                    "Inserts at the cursor in the focused ChatGPT or Codex field. Never sends."),
                  systemImage:"lock.shield").font(.callout).foregroundStyle(.secondary).fixedSize(horizontal:false,vertical:true)
            Divider()
            assignment(item).disabled(problem != nil)
        }
    }

    private func field(_ id: String, _ path: WritableKeyPath<PromptFields,String>, _ field: String) -> Binding<String> {
        Binding(get:{ library[id]?.fields[keyPath:path] ?? "" },set:{ text in
            studio.change("prompt.\(id).\(field)") { p in
                guard let i = p.prompts.items.firstIndex(where:{ $0.id == id }) else { return }
                p.prompts.items[i].fields[keyPath:path] = text
            }
            if !canReorder && !filtered.contains(where:{ $0.id == id }) { reveal(id) }
        })
    }

    private func icons(_ id: String) -> some View {
        let names = ["sparkles","magnifyingglass","play.circle","checkmark.seal","text.bubble","bubble.left",
                     "star","heart","bolt","pencil","doc.text","list.bullet","lightbulb","wand.and.stars","globe",
                     "terminal","hammer","ladybug","chevron.left.forwardslash.chevron.right","paintbrush",
                     "bookmark","folder","paperclip","questionmark.circle","flag","timer","eye","checklist",
                     "book","person","chart.bar","brain.head.profile","bolt.circle","keyboard","doc.on.doc","character.book.closed"]
        return LazyVGrid(columns:Array(repeating:GridItem(.fixed(36)),count:6),spacing:6) {
            ForEach(names,id:\.self) { symbol in
                Button {
                    field(id,\.icon,"icon").wrappedValue = symbol
                    showIcons = false
                } label: {
                    Image(systemName:symbol).font(.title3).frame(width:31,height:31)
                        .background(Color.orbit.opacity(library[id]?.icon == symbol ? 0.15:0),in:RoundedRectangle(cornerRadius:7))
                }.buttonStyle(.plain).accessibilityLabel(symbol)
            }
        }.padding(14)
    }

    private func assignment(_ item: PromptItem) -> some View {
        let current = studio.p.appName(studio.app) + "  ›  " + studio.p.title(studio.index) + "  ›  " + studio.key
        let macros = studio.p.macros
        return VStack(alignment:.leading,spacing:8) {
            Text(l("当前扇区","Selected sector")+"  ·  "+current).font(.callout).lineLimit(1).truncationMode(.middle)
            HStack {
                Menu {
                    Button(l("创建新宏","Create New Macro")) { bindMacro(item,nil) }.disabled(macros.count >= 500)
                    if !macros.isEmpty { Divider() }
                    ForEach(macros.keys.sorted(),id:\.self) { key in
                        if let macro = macros[key] {
                            Button(macro.name) { bindMacro(item,key) }
                                .disabled(!macro.canAppendPrompt(item.id))
                        }
                    }
                } label: { Label(l("添加到宏","Add to Macro"),systemImage:"bolt") }.fixedSize().disabled(item.dynamic == true)
                    .help(l("提示词只能是通用或 ChatGPT 宏中的最后一步。","A prompt must end a general or ChatGPT macro."))
                Spacer()
                Button {
                    studio.assign(item.token)
                    if studio.slot.token == item.token { dismiss() }
                } label: { Label(l("分配到圆盘","Assign to Wheel"),systemImage:"circle.hexagongrid") }
                    .buttonStyle(.borderedProminent)
            }
        }
    }

    private func validation(_ item: PromptItem) -> String? {
        do { try item.validatePrompt(); return nil }
        catch { return (error as? Problem ?? Problem.invalid).message(l) }
    }
    private func matchSelection() {
        if !filtered.contains(where:{ $0.id == selected }) { selected = filtered.first?.id }
    }
    private func finish() {
        for item in items {
            if let problem = validation(item) {
                reveal(item.id)
                message = "P" + item.id + " · " + problem
                return
            }
        }
        dismiss()
    }
    private func reveal(_ id: String?) {
        query = ""; category = ""; selected = id
    }
    private func move(_ offsets: IndexSet,_ target: Int) {
        guard canReorder, offsets.allSatisfy(items.indices.contains), (0...items.count).contains(target) else { return }
        studio.change { $0.prompts.items.move(fromOffsets:offsets,toOffset:target) }
    }
    private func add() {
        var id = ""
        if studio.change("",{ id = try $0.prompts.newDraft(l("新提示词","New Prompt"),category:category) }) {
            reveal(id)
            editingName = true
        }
    }
    private func duplicate(_ source: String) {
        var id = ""
        if studio.change("",{ id = try $0.prompts.duplicate(source,l) }) { reveal(id); editingName = true }
    }
    private func remove(_ id: String) {
        guard !studio.p.promptInUse(id) else {
            let p = studio.p, token = "OP:P" + id
            var uses: [String] = []
            if p.hasAIReference(token) { uses.append(l("AI 组合键层","AI layer")) }
            for (i,wheel) in p.layers.enumerated() where wheel.values.contains(where:{ $0.token == token }) {
                uses.append(l("圆盘 · ","Wheel · ") + p.title(i))
            }
            for macro in p.macros.values where macro.steps.contains(where:{ $0.type == .prompt && $0.value == id }) {
                uses.append(l("宏 · ","Macro · ") + macro.name)
            }
            for action in p.custom_actions.values where action.type == .prompt && action.value == id {
                uses.append(l("动作 · ","Action · ") + action.name)
            }
            if uses.count > 8 { uses = Array(uses.prefix(8)) + [l("另有 \(uses.count - 8) 个引用","And \(uses.count - 8) more")] }
            message = ([l("删除前请先解除以下引用。","Remove these references before deleting.")] + uses).joined(separator:"\n")
            return
        }
        guard studio.confirm(l("删除提示词 P\(id)？","Delete prompt P\(id)?"),l("删除","Delete")) else { return }
        if studio.change("",{ try $0.removePrompt(id) }) { reveal(items.first?.id) }
    }
    private func restore() {
        guard studio.confirm(l("恢复三个默认模板？","Restore the three default templates?"),l("恢复","Restore"),
                             info:l("P1、P2、P3 的修改将被还原。其他提示词保留，现有引用同步生效。",
                                    "Resets P1, P2 and P3 for all uses. Your other prompts are kept.")) else { return }
        do {
            var next = library
            try next.restoreTemplates()
            studio.change { $0.prompts = next }
            reveal("1")
        } catch { message = (error as? Problem ?? Problem.invalid).message(l) }
    }

    private func bindMacro(_ item: PromptItem, _ existing: String?) {
        let key = existing ?? UUID().uuidString
        guard studio.change("", { p in
            if existing == nil {
                p.macros[key] = Macro(MacroFields(name:item.displayName(l),app:ChatCommand.bundle))
            }
            try p.bindPrompt(item.id,toMacro:key)
        }) else { return }
        studio.macroID = key
        studio.step = max(0,(studio.p.macros[key]?.steps.count ?? 1)-1)
        studio.go(.macros)
        dismiss()
    }

    private func importPrompts() {
        let panel = NSOpenPanel()
        panel.allowedContentTypes = [.json]
        guard panel.runModal() == .OK, let file = panel.url else { return }
        do {
            let incoming = try PromptLibrary.importing(ProfileStore.read(file))
            var next = library
            let ids = try next.merge(incoming)
            let added = next.items.count - items.count
            let mapped = ids.filter { $0.key != $0.value }.count
            let summary = l("新增 \(added) 条，复用 \(ids.count-added) 条，重新映射 \(mapped) 个编号。保留已有的提示词和绑定。",
                            "Add \(added), reuse \(ids.count-added), remap \(mapped) IDs. Existing prompts and bindings are kept.")
            guard studio.confirm(l("合并到提示词库？","Merge into the library?"),l("导入","Import"),info:summary) else { return }
            studio.change { $0.prompts = next }
            reveal(incoming.items.first.flatMap { ids[$0.id] } ?? items.first?.id)
        } catch { message = (error as? Problem ?? Problem.invalid).message(l) }
    }

    private func exportPrompts() {
        let panel = NSSavePanel()
        panel.allowedContentTypes = [.json]
        panel.nameFieldStringValue = "OrbitPad-Prompts.json"
        panel.message = l("导出所有提示词。文件包含明文正文，请妥善保管。","The export includes all prompts in plain text. Keep it private.")
        guard panel.runModal() == .OK, let file = panel.url else { return }
        do {
            let url = file.resolvingSymlinksInPath().standardizedFileURL
            let home = studio.diskLocation.deletingLastPathComponent().resolvingSymlinksInPath().standardizedFileURL
            guard !url.path.hasPrefix(home.path + "/") else {
                throw Problem("请选择 OrbitPad 配置文件夹以外的位置。","Choose a destination outside OrbitPad’s configuration folder.")
            }
            let data = try library.exported()
            let fm = FileManager.default
            let folder = try fm.url(for:.itemReplacementDirectory,in:.userDomainMask,appropriateFor:file,create:true)
            defer { try? fm.removeItem(at:folder) }
            let temp = folder.appendingPathComponent("Prompts.json")
            guard fm.createFile(atPath:temp.path,contents:data,attributes:[.posixPermissions:0o600]) else { throw Problem.invalid }
            if fm.fileExists(atPath:file.path) { _ = try fm.replaceItemAt(file,withItemAt:temp,options:.usingNewMetadataOnly) }
            else { try fm.moveItem(at:temp,to:file) }
        } catch {
            message = (error as? Problem)?.message(l) ?? l("无法导出提示词。请选择其他位置。","Unable to export. Choose another location.")
        }
    }
}
