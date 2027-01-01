import SwiftUI

struct MacroPage: View {
    @EnvironmentObject private var studio: Studio
    private var l: Language { studio.l }
    private var id: String { studio.macroID }
    private var token: String { "OM:" + id }

    var body: some View {
        HStack(alignment:.top,spacing:14) {
            Surface(14) {
                VStack(spacing:12) {
                    PaneHeader(l("我的宏","My Macros"),"\(studio.p.macros.count)")
                    Button { create() } label: { Label(l("新建宏","New Macro"),systemImage:"plus").frame(maxWidth:.infinity) }
                        .controlSize(.large).buttonStyle(.borderedProminent)
                    ScrollView {
                        LazyVStack(spacing:4) {
                            ForEach(studio.p.macros.keys.sorted(),id:\.self) { key in
                                ChoiceRow(title:studio.p.macros[key]?.name ?? "",symbol:"bolt",selected:key == id) {
                                    studio.macroID = key; studio.step = 0
                                }
                            }
                        }
                    }
                    Divider()
                    Button(l("添加示例 · 复制并查找","Add Copy & Find Example")) { create(example:true) }
                        .buttonStyle(.borderless).controlSize(.small)
                }
            }.frame(width:216)
            Surface {
                if let macro = studio.p.macros[id] {
                    VStack(alignment:.leading,spacing:12) {
                        header(macro)
                        Divider()
                        HStack {
                            PaneHeader(l("执行步骤","Steps"),"\(macro.steps.count) / 50")
                            Menu {
                                ForEach(Kind.allCases,id:\.self) { kind in
                                    Button { add(kind) } label: { Label(kind.name(l),systemImage:kind.icon) }
                                        .disabled(kind == .prompt && !studio.p.prompts.items.contains(where:{$0.dynamic != true}))
                                }
                            } label: { Label(l("添加步骤","Add Step"),systemImage:"plus") }
                                .fixedSize().disabled(macro.steps.count >= 50)
                        }
                        stepList(macro)
                        if macro.steps.indices.contains(studio.step) {
                            editor(macro)
                        }
                        Divider()
                        HStack(spacing:10) {
                            Text(l("间隔 180 ms · Esc 停止","180 ms interval · Esc stops")).font(.caption).foregroundStyle(.secondary)
                            Spacer()
                            Button(l("预览单步","Review Step")) { studio.reviewAction(token,single:studio.step) }
                            Button(l("预览全部","Review All")) { studio.reviewAction(token) }
                        }
                        Assignment(token:token)
                    }
                } else {
                    VStack(spacing:16) {
                        Image(systemName:"bolt.square").font(.system(size:44,weight:.light)).foregroundStyle(Color.orbit)
                        Text(l("把常用操作组合成宏","Combine actions into a macro")).font(.title2.bold())
                        Text(l("最多 50 步。先预览，再决定是否发送真实输入。","Up to 50 steps. Preview before sending real input.")).foregroundStyle(.secondary)
                        Button(l("创建第一个宏","Create a Macro")) { create() }.controlSize(.large)
                    }.frame(maxWidth:.infinity,maxHeight:.infinity)
                }
            }
        }.onAppear { studio.normalize() }
    }

    private func header(_ macro: Macro) -> some View {
        let current = id
        let scopes = Set(studio.p.rules.keys).union([macro.app]).subtracting([""]).sorted()
        return HStack {
            Image(systemName:"bolt").font(.title2).foregroundStyle(Color.orbit)
            TextField(l("宏名称","Macro name"),text:Binding(get:{ studio.p.macros[current]?.name ?? "" },set:{ name in
                studio.change("macroName"+current) { $0.macros[current]?.name = String(name.prefix(48)) }
            })).textFieldStyle(.roundedBorder).controlSize(.large)
            Picker(l("适用应用","Application"),selection:Binding(get:{ studio.p.macros[current]?.app ?? "" },set:{ value in
                studio.change { $0.macros[current]?.app = value }
            })) {
                Text(l("所有应用","All Applications")).tag("")
                ForEach(scopes,id:\.self) { app in Text(studio.p.appName(app)).tag(app) }
            }.labelsHidden().frame(width:162)
            GlyphButton("trash",l("删除宏","Delete Macro")) { remove() }
        }
    }
    private func stepList(_ macro: Macro) -> some View {
        ScrollViewReader { reader in
            ScrollView {
                LazyVStack(spacing:4) {
                    ForEach(macro.steps.indices,id:\.self) { n in
                        let s = macro.steps[n]
                        HStack(spacing:9) {
                            Button { studio.step = n } label: {
                                HStack(spacing:10) {
                                    Text(String(format:"%02d",n+1)).font(.caption.monospacedDigit()).foregroundStyle(.secondary)
                                    Image(systemName:s.type.icon).foregroundStyle(Color.orbit)
                                    Text(s.type == .prompt ? studio.p.name("OP:P"+s.value) : s.summary(l,bundle:macro.app)).lineLimit(1).truncationMode(.middle)
                                    Spacer()
                                    Text(s.type.name(l)).font(.caption).foregroundStyle(.secondary)
                                }.contentShape(Rectangle())
                            }.buttonStyle(.plain)
                            GlyphButton("arrow.up",l("上移","Move Up")) { move(n,-1) }.disabled(n == 0)
                            GlyphButton("arrow.down",l("下移","Move Down")) { move(n,1) }.disabled(n+1 == macro.steps.count)
                            GlyphButton("minus.circle",l("删除步骤","Remove Step")) {
                                studio.change { $0.macros[id]?.steps.remove(at:n) }
                            }.disabled(macro.steps.count == 1)
                        }.padding(.horizontal,9).frame(height:36).id(n)
                            .background(Color.orbit.opacity(studio.step == n ? 0.14 : 0.02),in:RoundedRectangle(cornerRadius:9))
                    }
                }
            }.frame(minHeight:60).onChange(of:studio.step) { _,value in reader.scrollTo(value) }
        }
    }
    private func editor(_ macro: Macro) -> some View {
        let current = id, n = studio.step
        return PayloadEditor(value:Binding(get:{
            guard let m = studio.p.macros[current],m.steps.indices.contains(n) else { return Step(.delay) }
            return m.steps[n]
        },set:{ next in
            studio.change("step\(current)-\(n)-\(next.type.rawValue)") { p in
                guard p.macros[current]?.steps.indices.contains(n) == true else { return }
                p.macros[current]?.steps[n] = next
            }
        })).id(current+String(n)).padding(13).background(.quaternary.opacity(0.45),in:RoundedRectangle(cornerRadius:12))
    }
    private func add(_ kind: Kind) {
        guard let m=studio.p.macros[id] else {return}
        let last=m.steps.last
        let offset=(last?.type == .prompt || last == Step(.chat,"skill")) ? 1:0
        let at=m.steps.count-offset
        if studio.change("", { p in
            let newStep=Step(kind,kind == .prompt ? p.prompts.items.first(where:{$0.dynamic != true})?.id:nil)
            p.macros[id]?.steps.insert(newStep,at:at)
            try Plan.validateComposition(p.macros[id]?.steps ?? [],app:m.app)
        }) {studio.step=at}
    }
    private func move(_ n: Int,_ by: Int) {
        guard studio.p.macros[id]?.steps.indices.contains(n+by) == true else { return }
        studio.change { $0.macros[id]?.steps.swapAt(n,n+by) }
        studio.step = n+by
    }
    private func create(example: Bool = false) {
        let new = UUID().uuidString
        let sample = [Step(.builtin,"OD:copy"),Step(.delay,"220"),Step(.builtin,"OD:find"),Step(.delay,"250"),Step(.builtin,"OD:paste")]
        let macro = Macro(MacroFields(name:example ? l("复制并查找","Copy & Find") : l("新建宏","New Macro"),
                                    steps:example ? sample : [Step(.delay,"250")]))
        studio.change { $0.macros[new] = macro }
        studio.macroID = new; studio.step = 0
    }
    private func remove() {
        guard !studio.p.references(token) else {
            studio.report(Problem("先解除此宏的所有扇区绑定。","Remove the macro from all sectors first.")); return
        }
        if studio.confirm(l("删除这个宏？","Delete this macro?"),l("删除","Delete")) { studio.change { $0.macros[id] = nil } }
    }
}
