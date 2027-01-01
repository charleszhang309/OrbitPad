import SwiftUI

private struct RuleDraft: Identifiable {
    let id = UUID()
    var index: Int?
    var rule: ContextRule
}

struct ContextPage: View {
    @EnvironmentObject private var studio: Studio
    @State private var preview = PreviewState()
    @State private var selected = ""
    @State private var editor: RuleDraft?
    @State private var installing = false
    @State private var probe: Task<Void,Never>?
    private var l: Language { studio.l }
    private var p: Profile { studio.p }

    var body: some View {
        ScrollView {
            VStack(alignment:.leading,spacing:14) {
                Surface(15) {
                    VStack(alignment:.leading,spacing:12) {
                        HStack {
                            Toggle(l("跟随前台应用","Follow frontmost app"),isOn:studio.field(\.global_follow))
                            Spacer()
                            Toggle(l("网站识别","Site matching"),isOn:studio.field(\.site_matching))
                            Button { clear(); installing = true } label: {
                                Label(l("网站圆盘","Site wheels"),systemImage:"globe")
                            }.buttonStyle(.borderedProminent)
                        }.toggleStyle(.switch)
                        Text(l("Safari、Chrome 和 Edge 仅在开盘、预览和执行网站动作时通过辅助功能识别域名。关闭后网站动作停用。",
                               "Safari, Chrome and Edge use Accessibility only when opening a wheel, previewing or running a site action. Turning this off disables site actions."))
                            .font(.callout).foregroundStyle(.secondary).fixedSize(horizontal:false,vertical:true)
                        Divider()
                        HStack {
                            Button { start() } label: {
                                Label(l("识别窗口","Identify window"),systemImage:"viewfinder")
                            }.disabled(probe != nil && preview.result == nil && !preview.failed)
                            if preview.remaining > 0 {
                                Text(l("请切换至目标窗口","Switch to the target window") + " · \(preview.remaining) s")
                            } else if preview.failed {
                                Text(l("无法识别，请检查窗口和辅助功能权限。","Check the target window and Accessibility permission."))
                            } else if probe == nil {
                                Text(l("3 秒后读取一次，预览保留 60 秒。","Reads once after 3 seconds. Preview clears after 60 seconds."))
                            }
                            Spacer()
                            if probe != nil {
                                Button(preview.result == nil && !preview.failed ? l("取消","Cancel") : l("清除","Clear")) { clear() }
                            }
                        }.foregroundStyle(.secondary)
                        if let result = preview.result { summary(result) }
                    }
                }
                HStack {
                    Text(l("匹配顺序","Priority")).font(.headline)
                    Text(l("固定触发器 → 网站 → 窗口 → 应用 → 全局","Fixed trigger → Site → Window → App → Global"))
                        .foregroundStyle(.secondary)
                    Spacer()
                    Text("\(p.context_rules.count) / 128").monospacedDigit()
                }.padding(.horizontal,4)
                group(true)
                group(false)
            }.padding(1)
        }
        .sheet(item:$editor,onDismiss:clear) { draft in
            RuleEditor(draft:draft).environmentObject(studio)
        }
        .sheet(isPresented:$installing) { WebInstaller().environmentObject(studio) }
        .onDisappear(perform:clear)
        .onChange(of:p.site_matching) { clear() }
        .onReceive(NotificationCenter.default.publisher(for:NSWindow.willCloseNotification)) { note in
            if (note.object as? NSWindow)?.isSheet == false { clear() }
        }
    }

    private func group(_ site: Bool) -> some View {
        let ids = p.context_rules.indices.filter { p.context_rules[$0].mode.site == site }
        return Surface(15) {
            VStack(alignment:.leading,spacing:10) {
                HStack {
                    Label(site ? l("网站规则","Site rules") : l("窗口规则","Window rules"),
                          systemImage:site ? "globe" : "macwindow").font(.headline)
                    Spacer()
                    Button { create(site) } label: { Label(l("新建规则","New rule"),systemImage:"plus") }
                        .disabled(p.context_rules.count >= 128)
                }
                if ids.isEmpty {
                    Text(l("尚无规则。每组从上到下取第一条匹配项。","No rules yet. The first match in each group wins."))
                        .foregroundStyle(.secondary)
                }
                ForEach(ids,id:\.self) { i in
                    Divider()
                    row(i,ids)
                }
            }
        }
    }

    private func row(_ i: Int, _ ids: [Int]) -> some View {
        let r = p.context_rules[i]
        let pos = ids.firstIndex(of:i) ?? 0
        let wheel = p.titles.firstIndex(of:r.ring) ?? 0
        return HStack(spacing:9) {
            Toggle("",isOn:Binding(get:{ r.enabled },set:{ value in
                studio.change { $0.context_rules[i].enabled = value }
            })).labelsHidden().toggleStyle(.switch).controlSize(.small).accessibilityLabel(l("启用","Enabled"))
            VStack(alignment:.leading,spacing:3) {
                Text(verbatim:r.value).font(.headline).lineLimit(1).truncationMode(.middle)
                Text(r.mode.label(l) + " · " + (r.app.isEmpty ? l("所有支持的浏览器","All supported browsers") : p.appName(r.app)))
                    .font(.caption).foregroundStyle(.secondary).lineLimit(1)
            }.frame(maxWidth:.infinity,alignment:.leading).opacity(r.enabled ? 1 : 0.55)
            Button {
                studio.select(app:Layout.global); studio.select(wheel:wheel); studio.go(.design)
            } label: {
                Label(p.title(wheel),systemImage:"circle.hexagongrid").lineLimit(1)
            }.buttonStyle(.link).frame(maxWidth:155,alignment:.leading)
            GlyphButton("arrow.up",l("上移","Move up")) { move(i,ids,pos-1) }.disabled(pos == 0)
            GlyphButton("arrow.down",l("下移","Move down")) { move(i,ids,pos+1) }.disabled(pos+1 == ids.count)
            GlyphButton("pencil",l("编辑","Edit")) { clear(); editor = RuleDraft(index:i,rule:r) }
            GlyphButton("trash",l("删除","Delete")) {
                if studio.confirm(l("删除此规则并保留圆盘？","Delete rule and keep the wheel?"),l("删除","Delete")) {
                    studio.change { $0.context_rules.remove(at:i) }
                }
            }
        }
    }
    private func move(_ i: Int, _ ids: [Int], _ pos: Int) {
        guard ids.indices.contains(pos) else { return }
        studio.change { $0.context_rules.swapAt(i,ids[pos]) }
    }

    private func summary(_ r: PreviewState.Result) -> some View {
        let match = p.matching(r.app,title:r.title,kind:r.kind,host:r.host)
        let app = p.group(bundle:r.app,hasWindow:true)
        let wheel = p.startWheel(group:app,fixed:"",match:match,last:nil).1
        let hit = match.map { $0.mode.label(l) + " · " + $0.value } ?? p.appName(app)
        return VStack(alignment:.leading,spacing:7) {
            Text(verbatim:"\(r.name) · \(r.app) · \(r.kind)").font(.headline).lineLimit(2)
            if !r.title.isEmpty {
                TitleSelection(text:r.title,selected:$selected).frame(height:42)
            }
            if p.site_matching && SiteHost.browsers.contains(r.app) {
                Text(r.host.isEmpty ? l("未能确认域名","Domain unavailable") : r.host)
            }
            Text(verbatim:"\(hit) → \(p.title(wheel))").foregroundStyle(Color.orbit).lineLimit(2)
            HStack {
                Button(l("创建窗口规则","Create window rule")) { create(false,r) }
                if !r.kind.isEmpty {
                    Button(l("按类型","Use type")) {
                        clear()
                        editor = RuleDraft(rule:ContextRule(app:r.app,mode:.class,value:r.kind,ring:studio.wheelID))
                    }
                }
                if !r.host.isEmpty { Button(l("创建网站规则","Create site rule")) { create(true,r) } }
                Text(l("选中标题中的关键词，默认留空。","Select a title fragment. The keyword starts blank."))
                    .font(.caption).foregroundStyle(.secondary)
            }.disabled(p.context_rules.count >= 128)
        }
    }
    private func create(_ site: Bool, _ sample: PreviewState.Result? = nil) {
        let app = sample?.app ?? (site ? "" : studio.app == Layout.global ? "" : studio.app)
        let value = site ? sample?.host ?? "" : sample == nil ? "" : selected
        let rule = ContextRule(app:app,mode:site ? .host : .contains,value:value,ring:studio.wheelID)
        clear()
        editor = RuleDraft(rule:rule)
    }
    private func clear() {
        probe?.cancel(); probe = nil
        preview.clear(); selected = ""
    }
    private func start() {
        clear()
        preview.start()
        let id = preview.ticket
        probe = Task { @MainActor in
            for _ in 0..<3 {
                do { try await Task.sleep(for:.seconds(1)) } catch { return }
                if preview.tick(id) { break }
            }
            guard !Task.isCancelled, id == preview.ticket,
                  let app = NSWorkspace.shared.frontmostApplication, let bundle = app.bundleIdentifier,
                  app.processIdentifier != getpid(), !p.excludedApps.contains(bundle) else {
                preview.finish(id,nil); return
            }
            let pid = app.processIdentifier, site = p.site_matching
            let result = await Task.detached(priority:.userInitiated) {
                ContextProbe.read(pid:pid,title:true,site:site,pageOnly:false,timeout:0.6)
            }.value
            guard !Task.isCancelled, id == preview.ticket, let result, app.isActive else {
                preview.finish(id,nil); return
            }
            preview.finish(id,.init(app:bundle,name:app.localizedName ?? bundle,title:result.title,kind:result.kind,host:result.host))
            do { try await Task.sleep(for:.seconds(PreviewState.lifetime)) } catch { return }
            if preview.ticket == id { clear() }
        }
    }
}

private struct TitleSelection: NSViewRepresentable {
    let text: String
    @Binding var selected: String
    final class Delegate: NSObject, NSTextViewDelegate {
        var selection: Binding<String>
        init(_ selection: Binding<String>) { self.selection = selection }
        func textViewDidChangeSelection(_ notification: Notification) {
            guard let view = notification.object as? NSTextView else { return }
            selection.wrappedValue = (view.string as NSString).substring(with:view.selectedRange())
        }
    }
    func makeCoordinator() -> Delegate { Delegate($selected) }
    func makeNSView(context: Context) -> NSScrollView {
        let scroll = NSTextView.scrollableTextView()
        if let view = scroll.documentView as? NSTextView {
            view.isEditable = false; view.isSelectable = true; view.isRichText = false
            view.font = .systemFont(ofSize:13); view.string = text
            view.delegate = context.coordinator
        }
        return scroll
    }
    func updateNSView(_ view: NSScrollView, context: Context) {}
    static func dismantleNSView(_ scroll: NSScrollView, coordinator: Delegate) {
        if let view = scroll.documentView as? NSTextView { view.delegate = nil; view.string = "" }
    }
}

private struct RuleEditor: View {
    @EnvironmentObject private var studio: Studio
    @Environment(\.dismiss) private var dismiss
    let draft: RuleDraft
    @State private var rule: ContextRule
    @State private var error = ""
    init(draft: RuleDraft) {
        self.draft = draft
        _rule = State(initialValue:draft.rule)
    }
    private var l: Language { studio.l }
    var body: some View {
        VStack(alignment:.leading,spacing:16) {
            Text(rule.mode.site ? l("网站规则","Site rule") : l("窗口规则","Window rule")).font(.title2.bold())
            Form {
                if rule.mode.site {
                    Picker(l("浏览器","Browser"),selection:$rule.app) {
                        Text(l("所有支持的浏览器","All supported browsers")).tag("")
                        Text("Safari").tag(Apps.safari)
                        Text("Google Chrome").tag(Apps.chrome)
                        Text("Microsoft Edge").tag("com.microsoft.edgemac")
                    }
                } else {
                    HStack {
                        TextField("Bundle ID",text:$rule.app)
                        Menu(l("选择应用","Choose app")) {
                            ForEach(studio.p.apps.filter { $0 != Layout.global },id:\.self) { app in
                                Button(studio.p.appName(app)) { rule.app = app }
                            }
                        }.fixedSize()
                    }
                }
                Picker(l("匹配条件","Match"),selection:$rule.mode) {
                    ForEach(ContextMode.allCases.filter { $0.site == draft.rule.mode.site },id:\.self) { mode in
                        Text(mode.label(l)).tag(mode)
                    }
                }
                TextField(rule.mode.site ? l("域名","Domain") : l("条件值","Value"),text:$rule.value,
                          prompt:Text(rule.mode.site ? "github.com" : rule.mode == .class ? "AXStandardWindow" : l("标题文字","Title text")))
                Picker(l("打开圆盘","Open wheel"),selection:$rule.ring) {
                    ForEach(studio.p.titles.indices,id:\.self) { i in
                        Text(studio.p.title(i)).tag(studio.p.titles[i])
                    }
                }
                Toggle(l("启用规则","Enabled"),isOn:$rule.enabled)
            }.textFieldStyle(.roundedBorder)
            if !error.isEmpty { Text(error).foregroundStyle(.red) }
            HStack {
                Spacer()
                Button(l("取消","Cancel")) { dismiss() }.keyboardShortcut(.cancelAction)
                Button(l("完成","Done")) {
                    do {
                        let row = try rule.normalized()
                        var next = studio.p
                        if let i = draft.index { next.context_rules[i] = row }
                        else { next.context_rules.append(row) }
                        try next.validateContext()
                        studio.change { $0 = next }
                        dismiss()
                    } catch { self.error = (error as? Problem)?.message(l) ?? error.localizedDescription }
                }.keyboardShortcut(.defaultAction)
            }
        }.padding(24).frame(width:500)
    }
}

private struct WebInstaller: View {
    @EnvironmentObject private var studio: Studio
    @Environment(\.dismiss) private var dismiss
    @State private var selection = Set<WebWheel>()
    private var l: Language { studio.l }
    var body: some View {
        VStack(alignment:.leading,spacing:16) {
            Text(l("网站圆盘","Site wheels")).font(.title2.bold())
            Text(l("新增独立圆盘和精确域名规则。安装后可在圆盘设计中编辑，网站识别需手动开启。",
                   "Adds separate wheels and exact domain rules. Edit them in Wheel Designer. Turn on site matching separately."))
                .foregroundStyle(.secondary).fixedSize(horizontal:false,vertical:true)
            ForEach(WebWheel.allCases,id:\.self) { wheel in
                let covered = studio.p.context_rules.contains { $0.covers(wheel.rawValue) }
                HStack {
                    Toggle(isOn:Binding(get:{selection.contains(wheel)},set:{ value in
                        if value { selection.insert(wheel) } else { selection.remove(wheel) }
                    })) {
                        Label(wheel.name(l),systemImage:"circle.hexagongrid").foregroundStyle(Color(hex:wheel.accent))
                    }.disabled(covered)
                    Spacer()
                    Text(covered ? l("已有覆盖规则","Already covered") : wheel.rawValue).foregroundStyle(.secondary)
                }
            }
            Divider()
            HStack {
                Spacer()
                Button(l("取消","Cancel")) { dismiss() }.keyboardShortcut(.cancelAction)
                Button(l("安装","Install")) {
                    if studio.change("", { profile in
                        for wheel in WebWheel.allCases where selection.contains(wheel) { try profile.installWeb(wheel) }
                    }) { dismiss() }
                }.disabled(selection.isEmpty || selection.count + studio.p.context_rules.count > 128 ||
                           selection.count + studio.p.titles.count > 256).keyboardShortcut(.defaultAction)
            }
        }.padding(24).frame(width:460)
    }
}
