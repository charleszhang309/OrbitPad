import SwiftUI
import UniformTypeIdentifiers

struct Assignment: View {
    @EnvironmentObject private var studio: Studio
    let token: String
    var body: some View {
        let l = studio.l
        let number = (studio.p.keys(studio.index).firstIndex(of:studio.key) ?? 0)+1
        HStack(spacing:9) {
            VStack(alignment:.leading,spacing:4) {
                Text(l("当前扇区","Selected sector")).foregroundStyle(.secondary).font(.caption)
                Text(studio.p.appName(studio.app) + "  ›  " + studio.p.title(studio.index) + "  ›  " + (studio.key=="5" ? l("圆心","Center") : String(number))).lineLimit(1)
            }
            Spacer()
            Button { studio.assign(token) } label: {
                Label(l("分配到圆盘","Assign to Wheel"),systemImage:"circle.hexagongrid")
            }.buttonStyle(.borderedProminent)
        }
    }
}

struct PayloadEditor: View {
    @EnvironmentObject var studio: Studio
    @Binding var value: Step
    var custom = false
    private var l: Language { studio.l }
    private var text: Binding<String> {
        Binding(get:{ value.value },set:{ updated in
            var step = value
            step.value = String(updated.prefix(2048)); value = step
        })
    }
    private var type: Binding<Kind> {
        Binding(get:{ value.type },set:{ selected in
            guard selected != value.type else { return }
            var next = value; next.type = selected
            next.value = selected == .prompt ? (studio.p.prompts.items.first(where:{$0.dynamic != true})?.id ?? "") : selected.initial
            value = next
        })
    }
    var body: some View {
        VStack(alignment:.leading,spacing:12) {
            Picker(l("类型","Type"),selection:type) {
                ForEach(Kind.allCases.filter { !custom || ![.builtin,.delay,.prompt,.chat].contains($0) },id:\.self) { kind in
                    Label(kind.name(l),systemImage:kind.icon).tag(kind)
                }
            }.frame(maxWidth:300)
            switch value.type {
            case .prompt:
                Picker(l("提示词","Prompt"),selection:text) {
                    ForEach(studio.p.prompts.items.filter {$0.dynamic != true},id:\.id) { item in
                        Text("P"+item.id+"  ·  "+item.displayName(l)).tag(item.id)
                    }
                }.frame(maxWidth:350)
                Text(l("仅可作为最后一步。在光标处插入，永不发送。","Last step only. Inserts at the cursor. Never sends.")).font(.caption)
            case .chat:
                Picker("ChatGPT",selection:text) {
                    ForEach(ChatCommand.list.filter{!$0.disabled}) { c in
                        Text(c.name(l)+"  ·  "+c.hint(l)).tag(c.id)
                    }
                }.frame(maxWidth:430)
            case .builtin:
                Menu {
                    ForEach(Catalog.groups.indices,id:\.self) { i in
                        let group = Catalog.groups[i]
                        if !group.2.contains(where:\.navigation) {
                            Menu(l(group.0,group.1)) {
                                ForEach(group.2) { b in Button(b.title(l)) { text.wrappedValue = b.id } }
                            }
                        }
                    }
                } label: { Label(value.summary(l),systemImage:studio.p.icon(value.value)) }.frame(maxWidth:300)
            case .delay:
                HStack {
                    TextField("250",text:text).frame(width:94).textFieldStyle(.roundedBorder)
                    Text("ms").foregroundStyle(.secondary)
                    Stepper("",value:Binding(get:{ Int(value.value) ?? 250 }, set:{ text.wrappedValue = String($0) }),in:10...60000,step:10).labelsHidden()
                    Text(l("10 至 60,000 毫秒","10 to 60,000 ms")).font(.caption).foregroundStyle(.secondary)
                }
            case .key:
                HStack {
                    Text((try? Chord(value.value).display) ?? "—").monospaced().frame(minWidth:84,minHeight:29).background(.quaternary,in:RoundedRectangle(cornerRadius:8))
                    ShortcutButton(label:l("录入快捷键","Record Shortcut")) { text.wrappedValue = $0 }.frame(maxWidth:220)
                }
            case .text,.url:
                TextField(value.type == .text ? l("单行文本，不含回车","Single line, no Return") : "https://",text:text,axis:.vertical)
                    .textFieldStyle(.roundedBorder).lineLimit(1...4)
            case .file,.app:
                HStack {
                    Text(value.value.isEmpty ? l("未选择","Not selected") : value.value)
                        .truncationMode(.middle).lineLimit(1).textSelection(.enabled).frame(maxWidth:.infinity,alignment:.leading)
                    Button(l("选择…","Choose…")) {
                        let panel = NSOpenPanel()
                        if value.type == .app { panel.allowedContentTypes = [.applicationBundle] }
                        else { panel.canChooseDirectories = true }
                        if panel.runModal() == .OK, let url = panel.url { text.wrappedValue = url.path }
                    }
                }
            }
            if let problem = validation {
                Text(problem).font(.caption).foregroundStyle(.orange).fixedSize(horizontal:false,vertical:true)
            }
        }
    }
    private var validation: String? {
        do { try value.validate(); return nil }
        catch { return (error as? Problem)?.message(l) ?? error.localizedDescription }
    }
}

struct LibraryPage: View {
    @EnvironmentObject private var studio: Studio
    @State private var search = ""
    @State private var prompts = false
    private var token: String { studio.libraryToken }
    private var id: String { String(token.dropFirst(3)) }
    private var l: Language { studio.l }
    private var item: CustomAction? { token.hasPrefix("OX:") ? studio.p.custom_actions[id] : nil }

    var body: some View {
        HStack(alignment:.top,spacing:15) {
            Surface(14) {
                VStack(spacing:11) {
                    TextField(l("搜索动作或快捷键","Find action or shortcut"),text:$search).textFieldStyle(.roundedBorder)
                    Button { add() } label: { Label(l("新建动作","New Action"),systemImage:"plus").frame(maxWidth:.infinity) }
                    Button { prompts=true } label: { Label(l("提示词管理","Prompt Library"),systemImage:"text.bubble").frame(maxWidth:.infinity) }
                    ScrollView {
                        LazyVStack(alignment:.leading,spacing:3) {
                            if studio.p.dialTokens.contains(where:matches) {
                                groupLabel(l("滚轮调节器","Scroll Adjusters"))
                                ForEach(studio.p.dialTokens,id:\.self) { t in row(t) }
                            }
                            if !studio.p.custom_actions.isEmpty {
                                groupLabel(l("我的动作","My Actions"))
                                ForEach(studio.p.custom_actions.keys.sorted(),id:\.self) { key in row("OX:"+key) }
                            }
                            if studio.p.prompts.items.contains(where:{matches($0.token)}) {
                                groupLabel(l("提示词","Prompts"))
                                ForEach(studio.p.prompts.items,id:\.id) { item in row(item.token) }
                            }
                            ForEach(Smart.groups.indices,id:\.self) { i in
                                let group = Smart.groups[i]
                                if group.2.contains(where:matches) {
                                    groupLabel(l(group.0,group.1))
                                    ForEach(group.2,id:\.self) { id in row(id) }
                                }
                            }
                            ForEach(Catalog.groups.indices,id:\.self) { i in
                                let group = Catalog.groups[i]
                                if group.2.contains(where:{ matches($0.id) }) {
                                    groupLabel(l(group.0,group.1))
                                    ForEach(group.2) { b in row(b.id) }
                                }
                            }
                            if ChatCommand.list.contains(where:{matches($0.token)}) {
                                groupLabel("ChatGPT / Codex")
                                ForEach(ChatCommand.list) { c in row(c.token) }
                            }
                        }
                    }
                }
            }.frame(width:280)
            Surface {
                VStack(alignment:.leading,spacing:18) {
                    HStack {
                        RowTitle(studio.p.icon(token),studio.p.name(token),studio.p.dial(token) != nil ? l("滚轮调节器","Scroll Adjusters") : (item == nil ? l("内置动作","Built-in") : l("自定义动作","Custom")))
                        Spacer()
                        if item != nil { GlyphButton("trash",l("删除","Delete")) { remove() } }
                    }
                    Divider()
                    ScrollView {
                        VStack(alignment:.leading,spacing:16) {
                            if let item { customEditor(item) }
                            else if let dial = studio.p.dial(token) { dialInfo(dial) }
                            else if Smart.titles[token] != nil {
                                Text(studio.p.hint(token,app:studio.app)).font(.headline)
                                Text(l("仅在手动触发时执行。文本在本地预览，复制需手动操作，搜索需确认外发。文件操作要求访达在前台。","Runs on request. Text stays in a local preview until you copy or confirm a search. File actions require Finder in front."))
                            }
                            else if let builtin = Catalog.byID[token] { builtInInfo(builtin) }
                            else if let prompt=studio.p.prompts.item(for:token) {
                                Text("P"+prompt.id+"  ·  "+prompt.category).font(.headline)
                                Text(prompt.text).textSelection(.enabled)
                                Text(prompt.dynamic == true ? l("仅在本地预览。","Local preview only.") : l("在当前输入框的光标处插入。请手动发送。","Inserts at the cursor in the focused field. Send manually.")).foregroundStyle(.secondary)
                                Button(l("编辑提示词","Edit Prompt")) {prompts=true}
                            } else if let command=ChatCommand.get(token) {
                                Text(command.hint(l)).font(.headline)
                                Text(command.details(l)).foregroundStyle(.secondary)
                            }
                        }.frame(maxWidth:.infinity,alignment:.leading)
                    }
                    if Smart.titles[token] == nil && studio.p.dial(token) == nil && Catalog.byID[token]?.navigation != true && ChatCommand.get(token)?.disabled != true {
                        Button { studio.reviewAction(token) } label: {
                            Label(l("预览与测试","Preview & Test"),systemImage:"eye")
                        }
                    }
                    Divider()
                    Assignment(token:token)
                }
            }
        }.sheet(isPresented:$prompts) { PromptManager(initialID:studio.p.prompts.item(for:token)?.id) }
    }
    @ViewBuilder private func dialInfo(_ dial: UserDial) -> some View {
        Text(dial.summary(l)).font(.headline)
        Text(l("在圆盘中选择后，滚动鼠标调节。点击、按 Esc、切换窗口或停滚 3 秒退出。仅限本机，含此动作的圆盘无法共享。","Select on the wheel, then turn the mouse wheel. Click, press Esc, switch windows or pause for 3 seconds to exit. Wheels with local adjusters cannot be shared."))
        if token == UserDial.zoom {
            Text(l("浏览器和 VS Code 使用 ⌘ 加减键，办公软件需提供可用的缩放控件。","Browsers and VS Code use Command plus/minus. Office apps require an accessible zoom control.")).foregroundStyle(.secondary)
        }
        Button(l("管理调节器…","Manage Adjusters…")) { studio.tab = .scroll; studio.page = .settings }
    }
    private func groupLabel(_ value: String) -> some View {
        Text(value).font(.caption.bold()).foregroundStyle(.secondary).padding(.top,10).padding(.horizontal,8)
    }
    private func matches(_ t: String) -> Bool {
        search.isEmpty || (studio.p.name(t)+" "+studio.p.hint(t,app:studio.app)+" "+(Catalog.byID[t]?.value ?? "")).localizedCaseInsensitiveContains(search)
    }
    @ViewBuilder private func row(_ t: String) -> some View {
        if matches(t) {
            ChoiceRow(title:studio.p.name(t),symbol:studio.p.icon(t),selected:token == t,detail:studio.p.hint(t,app:studio.app)) {
                studio.libraryToken = t
            }
        }
    }
    @ViewBuilder private func builtInInfo(_ builtin: Builtin) -> some View {
        if builtin.navigation {
            Text(l("直接在圆盘中导航，不向应用发送快捷键。","Navigates within OrbitPad without posting a shortcut."))
        } else {
            Text(l("适用范围与快捷键","Applications & shortcuts")).font(.headline)
            ForEach(builtin.apps.isEmpty ? [Layout.global] : builtin.apps,id:\.self) { app in
                HStack {
                    AppIcon(id:app)
                    Text(app == Layout.global ? l("通用操作","General") : studio.p.appName(app))
                    Spacer()
                    Text((try? builtin.chord(app).display) ?? "—").font(.system(size:15,weight:.medium,design:.monospaced))
                        .padding(.horizontal,10).padding(.vertical,5).background(.quaternary,in:RoundedRectangle(cornerRadius:8))
                }.padding(12).background(Color.secondary.opacity(0.06),in:RoundedRectangle(cornerRadius:12))
            }
            Text(l("可用性取决于当前窗口、应用版本和键盘布局。先在空白窗口测试。","Availability depends on the window, app version and keyboard layout. Test in a blank window first."))
                .font(.callout).foregroundStyle(.secondary)
        }
    }
    @ViewBuilder private func customEditor(_ action: CustomAction) -> some View {
        let key = id
        TextField(l("动作名称","Action name"),text:Binding(get:{ studio.p.custom_actions[key]?.name ?? "" },set:{ name in
            studio.change("actionName"+key) { $0.custom_actions[key]?.name = String(name.prefix(48)) }
        })).textFieldStyle(.roundedBorder).controlSize(.large)
        PayloadEditor(value:Binding(get:{
            let a = studio.p.custom_actions[key] ?? action
            return Step(a.type,a.value)
        },set:{ step in
            studio.change("actionPayload"+key+step.type.rawValue) {
                $0.custom_actions[key]?.type = step.type; $0.custom_actions[key]?.value = step.value
            }
        }),custom:true).id(key)
    }
    private func add() {
        let key = UUID().uuidString
        studio.change { $0.custom_actions[key] = CustomAction(ActionFields(name:l("新动作","New Action"),type:.key,value:"Cmd+C")) }
        search = ""; studio.libraryToken = "OX:"+key
    }
    private func remove() {
        guard !studio.p.references(token) else {
            studio.report(Problem("先解除此动作的所有扇区绑定。","Remove the action from all sectors first.")); return
        }
        if studio.confirm(l("删除这个动作？","Delete this action?"),l("删除","Delete")) {
            let key = id
            studio.change { $0.custom_actions[key] = nil }
        }
    }
}
