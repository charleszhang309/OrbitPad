import SwiftUI

struct AppsPage: View {
    @EnvironmentObject private var studio: Studio
    @State private var query = ""
    private var l: Language { studio.l }
    private var ids: [Int] { studio.p.indices(studio.app) }
    @State var context = false
    var body: some View {
        VStack(alignment:.leading,spacing:14) {
            Picker("",selection:$context) {
                Text(l("应用列表","Apps")).tag(false)
                Text(l("窗口与网站","Windows & sites")).tag(true)
            }.labelsHidden().pickerStyle(.segmented).frame(width:330)
            if context { ContextPage() } else { applications }
        }
    }
    private var applications: some View {
        HStack(alignment:.top,spacing:15) {
            Surface(14) {
                VStack(spacing:12) {
                    TextField(l("搜索应用或 Bundle ID","Find app or bundle ID"),text:$query).textFieldStyle(.roundedBorder)
                    ScrollView {
                        LazyVStack(spacing:5) {
                            ForEach(studio.p.apps.filter { query.isEmpty || studio.p.appName($0).localizedCaseInsensitiveContains(query) || $0.localizedCaseInsensitiveContains(query) },id:\.self) { id in
                                Button { studio.select(app:id) } label: {
                                    HStack(spacing:10) {
                                        AppIcon(id:id,size:23)
                                        Text(studio.p.appName(id)).fontWeight(id == studio.app ? .semibold : .regular).lineLimit(1)
                                        Spacer()
                                        Text("\(studio.p.indices(id).count)").foregroundStyle(.secondary).font(.callout)
                                    }.padding(.horizontal,10).frame(height:40)
                                        .background(Color.orbit.opacity(id == studio.app ? 0.13 : 0),in:RoundedRectangle(cornerRadius:10))
                                        .contentShape(Rectangle())
                                }.buttonStyle(.plain)
                            }
                        }
                    }
                    ChatPresetButton()
                    Button { studio.addApplication() } label: {
                        Label(l("添加应用","Add App"),systemImage:"plus").frame(maxWidth:.infinity)
                    }.buttonStyle(.borderedProminent).controlSize(.large)
                }
            }.frame(width:238)
            Surface {
                VStack(alignment:.leading,spacing:17) {
                    HStack(spacing:12) {
                        AppIcon(id:studio.app,size:40)
                        VStack(alignment:.leading,spacing:4) {
                            Text(studio.p.appName(studio.app)).font(.title2.bold()).lineLimit(1)
                            Text(studio.app == Layout.global ? l("桌面、无活动窗口和未配置的应用","Desktop, no active window and unassigned apps") : studio.app)
                                .font(.callout).foregroundStyle(.secondary).textSelection(.enabled)
                        }
                        Spacer()
                        if studio.app != Layout.global {
                            GlyphButton("trash",l("移除规则","Remove Rule")) {
                                let id = studio.app
                                if studio.confirm(l("移除这条应用规则？","Remove this rule?"),l("移除","Remove"),info:l("圆盘和动作会保留。","All wheels and actions are kept.")) {
                                    studio.change { p in
                                        guard !p.context_rules.contains(where:{ $0.app == id }) else {
                                            throw Problem("请先移除引用此应用的窗口或网站规则。","Remove window or site rules for this app first.")
                                        }
                                        p.removeApp(id)
                                    }
                                }
                            }
                        }
                    }
                    Divider()
                    HStack {
                        PaneHeader(l("关联圆盘","Linked Wheels"),"\(ids.count) / 6")
                        Menu(l("关联已有圆盘","Link Existing")) {
                            ForEach(studio.p.titles.indices.filter { !ids.contains($0) },id:\.self) { i in
                                Button(studio.p.title(i)) { studio.link(ids+[i]) }
                            }
                        }.fixedSize().disabled(ids.count >= 6 || ids.count == studio.p.titles.count)
                        Button { studio.addWheel(copy:false); studio.go(.design) } label: {
                            Label(l("新建","New"),systemImage:"plus")
                        }.disabled(ids.count >= 6)
                    }
                    ScrollView {
                        VStack(spacing:7) {
                            ForEach(ids,id:\.self) { i in linked(i) }
                        }
                    }
                    Text(l("首个圆盘为默认盘。共享圆盘的修改会同步到所有关联应用，取消关联不会删除圆盘。","The first wheel is the default. Shared edits reach all linked apps. Unlinking keeps the wheel."))
                        .font(.callout).foregroundStyle(.secondary).fixedSize(horizontal:false,vertical:true)
                    Divider()
                    Toggle(l("跟随前台应用切换","Follow frontmost application"),isOn:studio.field(\.global_follow)).toggleStyle(.switch)
                }
            }
        }
    }
    private func linked(_ i: Int) -> some View {
        let pos = ids.firstIndex(of:i) ?? 0
        let owners = studio.p.users(i)
        return HStack(spacing:9) {
            Button { studio.select(wheel:i); studio.go(.design) } label: {
                HStack(spacing:10) {
                    Image(systemName:"circle.hexagongrid").font(.title2).foregroundStyle(Color(hex:studio.p.style(i).accent))
                    VStack(alignment:.leading,spacing:4) {
                        Text(studio.p.title(i)).font(.headline).lineLimit(1)
                        Text(owners.map { studio.p.appName($0) }.joined(separator:" · ")).foregroundStyle(.secondary).font(.caption).lineLimit(1)
                    }
                }.frame(maxWidth:.infinity,alignment:.leading).contentShape(Rectangle())
            }.buttonStyle(.plain)
            if pos == 0 { Text(l("默认","Default")).font(.caption.bold()).foregroundStyle(Color.orbit) }
            else {
                GlyphButton("star",l("设为默认","Set Default")) { studio.link([i] + ids.filter { $0 != i }) }
            }
            GlyphButton("arrow.up",l("上移","Move Up")) { move(pos,-1) }.disabled(pos == 0)
            GlyphButton("arrow.down",l("下移","Move Down")) { move(pos,1) }.disabled(pos == ids.count-1)
            GlyphButton("pencil",l("编辑","Edit")) { studio.select(wheel:i); studio.go(.design) }
            GlyphButton("link.badge.plus",l("复制为独立圆盘","Duplicate")) {
                studio.select(wheel:i); studio.addWheel(copy:true)
            }.disabled(ids.count >= 6)
            GlyphButton("minus.circle",l("取消关联","Unlink")) { studio.link(ids.filter { $0 != i }) }.disabled(ids.count == 1)
        }.padding(11).background(Color.secondary.opacity(0.07),in:RoundedRectangle(cornerRadius:11))
    }
    private func move(_ i: Int,_ direction: Int) {
        var list = ids
        guard list.indices.contains(i+direction) else { return }
        list.swapAt(i,i+direction); studio.link(list)
    }
}
