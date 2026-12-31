import SwiftUI

struct KeepClickOption: View {
    @EnvironmentObject private var studio: Studio
    @Binding var enabled: Bool
    var body: some View {
        let l = studio.l
        Toggle(l("保留原单击功能","Keep original click"),isOn:$enabled).toggleStyle(.switch)
        if enabled {
            Text(l("仅在原窗口、原控件和指针位置均可确认时补发单击。拖动、连续点击或不支持辅助功能的应用可能无法恢复单击。",
                   "Only replays a single click over the same accessible control in the original window. Drags, rapid clicks and unsupported apps may lose the click."))
                .font(.callout).foregroundStyle(.secondary).fixedSize(horizontal:false,vertical:true)
        }
    }
}

private struct MouseEdit: Identifiable {
    let id = UUID()
    let index: Int?
    let original: MouseBinding
}

struct ExtraMouseSettings: View {
    @EnvironmentObject private var studio: Studio
    @State private var edit: MouseEdit?
    private var l: Language { studio.l }
    private var p: Profile { studio.p }

    var body: some View {
        Surface {
            VStack(alignment:.leading,spacing:13) {
                HStack {
                    PaneHeader(l("额外触发器","Extra Triggers"),"\(p.mouseExtras.count) / \(MouseBinding.limit)")
                    Button {
                        edit = MouseEdit(index:nil,original:MouseBinding())
                    } label: { Label(l("添加","Add"),systemImage:"plus") }
                    .disabled(p.mouseExtras.count >= MouseBinding.limit)
                }
                Text(l("应用专属绑定优先于全局绑定。所有触发器共用长按和双击时间。可在应用管理中添加应用。",
                       "App rules take priority over global rules. All triggers share hold and double-click times. Add apps in Applications."))
                    .font(.callout).foregroundStyle(.secondary).fixedSize(horizontal:false,vertical:true)
                ForEach(Array(p.mouseExtras.enumerated()),id:\.offset) { index,row in
                    Divider()
                    HStack {
                        AppIcon(id:row.app)
                        VStack(alignment:.leading,spacing:3) {
                            Text(Chord.symbols(row.mods) + row.button.title(l) + " · " + row.mode.title(l)).font(.headline)
                            let name = p.titles.firstIndex(of:row.wheel).map { p.title($0) } ?? l("跟随当前应用","Follow app")
                            Text(p.appName(row.app) + " → " + name).foregroundStyle(.secondary)
                        }
                        Spacer()
                        if row.keepShortClick { Image(systemName:"cursorarrow.click").help(l("保留原单击功能","Keep original click")) }
                        GlyphButton("pencil",l("编辑","Edit")) { edit = MouseEdit(index:index,original:row) }
                        GlyphButton("trash",l("移除","Remove")) {
                            studio.change {
                                guard $0.mouseExtras.indices.contains(index), $0.mouseExtras[index] == row else { return }
                                $0.mouseExtras.remove(at:index)
                            }
                        }
                    }
                }
            }
        }
        .sheet(item:$edit) { item in
            MouseBindingEditor(edit:item)
        }
    }
}

private struct MouseBindingEditor: View {
    @EnvironmentObject private var studio: Studio
    @Environment(\.dismiss) private var dismiss
    let edit: MouseEdit
    @State private var row: MouseBinding
    init(edit: MouseEdit) {
        self.edit = edit
        _row = State(initialValue:edit.original)
    }
    @State private var monitor: Any?
    private var l: Language { studio.l }
    private var p: Profile { studio.p }

    private func update(_ profile: inout Profile) throws {
        var next = row
        if !next.canReplay { next.keepShortClick = false }
        if let i = edit.index {
            guard profile.mouseExtras.indices.contains(i), profile.mouseExtras[i] == edit.original else { throw Problem.conflict }
            profile.mouseExtras[i] = next
        } else {
            profile.mouseExtras.append(next)
        }
        try profile.validateMouseBindings()
    }
    private var issue: String? {
        var copy = p
        do { try update(&copy); return nil }
        catch { return (error as? Problem)?.message(l) ?? error.localizedDescription }
    }
    var body: some View {
        VStack(alignment:.leading,spacing:16) {
            PaneHeader(l("额外触发器","Extra Trigger"))
            HStack {
                Picker(l("按键","Button"),selection:$row.button) {
                    ForEach(Trigger.allCases.filter { !$0.scroll },id:\.self) { key in
                        Text(key.title(l)).tag(key)
                    }
                }
                Button(monitor == nil ? l("录入按键","Record Button") : l("请按键 · Esc 取消","Press button · Esc")) { record() }
            }
            HStack {
                ForEach(Chord.modifiers.indices,id:\.self) { i in
                    let m = Chord.modifiers[i]
                    Toggle(m.2+" "+m.1,isOn:Binding(get:{ row.mods & m.0 != 0 }, set:{ enabled in
                        row.mods = enabled ? row.mods | m.0 : row.mods & ~m.0
                    })).toggleStyle(.button)
                }
            }
            Picker(l("生效应用","Application"),selection:$row.app) {
                ForEach(p.apps,id:\.self) { app in Text(p.appName(app)).tag(app) }
                if !p.apps.contains(row.app) { Text(row.app).tag(row.app) }
            }
            Picker(l("打开圆盘","Wheel"),selection:$row.wheel) {
                Text(l("跟随当前应用","Follow app")).tag("")
                ForEach(p.titles.indices,id:\.self) { i in Text(p.title(i)).tag(p.titles[i]) }
            }
            Picker(l("操作方式","Gesture"),selection:$row.mode) {
                ForEach(MouseBinding.Mode.allCases,id:\.self) { mode in Text(mode.title(l)).tag(mode) }
            }
            if row.canReplay { KeepClickOption(enabled:$row.keepShortClick) }
            if let issue { Text(issue).foregroundStyle(.orange).fixedSize(horizontal:false,vertical:true) }
            HStack {
                Spacer()
                Button(l("取消","Cancel")) { dismiss() }.keyboardShortcut(.cancelAction)
                Button(l("完成","Done")) {
                    if studio.change("",update) { dismiss() }
                }.keyboardShortcut(.defaultAction).disabled(issue != nil || monitor != nil)
            }
        }.padding(24).frame(width:460)
        .onDisappear { stop() }
        .onReceive(NotificationCenter.default.publisher(for:NSApplication.didResignActiveNotification)) { _ in stop() }
    }

    private func record() {
        guard monitor == nil else { stop(); return }
        monitor = NSEvent.addLocalMonitorForEvents(matching:[.leftMouseDown,.rightMouseDown,.otherMouseDown,.keyDown]) { event in
            guard NSApp.isActive, monitor != nil, event.window?.isKeyWindow == true else { return event }
            if event.type == .keyDown {
                if event.keyCode == 53 { stop(); return nil }
                return event
            }
            stop()
            if let key = Trigger.allCases.first(where:{ $0.button == event.buttonNumber }) {
                row.button = key
                row.mods = CGEventFlags(rawValue:UInt64(event.modifierFlags.rawValue)).orbitBits
            }
            return nil
        }
    }
    private func stop() {
        if let monitor { NSEvent.removeMonitor(monitor) }
        monitor = nil
    }
}
