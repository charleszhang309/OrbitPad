import SwiftUI
import UniformTypeIdentifiers

struct PauseSettings: View {
    @EnvironmentObject var studio: Studio
    @EnvironmentObject var runtime: Runtime
    private var l: Language { studio.l }
    var body: some View {
        Surface {
            VStack(alignment:.leading,spacing:12) {
                HStack {
                    PaneHeader(l("暂停与排除","Pause & Exclusions"))
                    Spacer()
                    Button(runtime.manuallyPaused ? l("解除手动暂停","Resume") : l("暂停快捷操作","Pause Shortcuts")) { runtime.togglePause() }
                }
                Toggle(l("原生全屏时自动暂停","Pause in native fullscreen"),isOn:studio.field(\.pauseFullscreen))
                HStack {
                    Toggle(l("全局暂停快捷键","Global pause shortcut"),isOn:Binding(get:{!studio.p.pauseShortcut.isEmpty},set:{ enabled in
                        studio.change { $0.pauseShortcut = enabled ? "Ctrl+Opt+Shift+Space" : "" }
                    }))
                    if let key = try? Chord(studio.p.pauseShortcut) {
                        ShortcutButton(label:key.display) { value in
                            studio.change { p in p.pauseShortcut = value; try p.validate() }
                        }.frame(width:205)
                    }
                }
                if runtime.pauseConflict {
                    Text(l("暂停快捷键注册失败，可能已占用。请更换后保存。","Pause shortcut unavailable. Choose another and save.")).foregroundStyle(.orange)
                }
                Divider()
                HStack {
                    RowTitle("hand.raised",l("排除应用","Excluded apps"),l("排除应用保留原生输入，全局暂停键除外。","Only the global pause shortcut stays active in excluded apps."))
                    Spacer()
                    Button(l("选择应用…","Choose App…")) {
                        let picker = NSOpenPanel()
                        picker.allowedContentTypes = [.applicationBundle]
                        picker.allowsMultipleSelection = false
                        guard picker.runModal() == .OK, let url = picker.url else { return }
                        guard let id = Bundle(url:url)?.bundleIdentifier, id.isBundleID else { studio.report(Problem.invalid); return }
                        if !studio.p.excludedApps.contains(id) { studio.change { $0.excludedApps.append(id) } }
                    }
                }
                ForEach(studio.p.excludedApps,id:\.self) { id in
                    HStack {
                        AppIcon(id:id,size:20)
                        Text(id).lineLimit(1)
                        Spacer()
                        Button(l("移除","Remove")) { studio.change { $0.excludedApps.removeAll { $0 == id } } }
                    }
                }
            }
        }
    }
}

struct HistoryBrowser: View {
    @EnvironmentObject var studio: Studio
    @State private var items: [ProfileStore.Snapshot] = []
    @State private var showing = false
    @State private var selected = 0
    private var l: Language { studio.l }
    var body: some View {
        Button(l("预览自动快照…","Browse Snapshots…")) {
            do { items = try studio.history(); selected = 0; showing = true }
            catch { studio.report(error) }
        }.sheet(isPresented:$showing,onDismiss:{ items = [] }) {
            VStack(alignment:.leading,spacing:16) {
                Text(l("最近 10 份有效快照","Last 10 valid snapshots")).font(.title2.bold())
                Text(l("只保存在本机，可能含明文宏、提示词和路径。请勿分享。","Local only. May contain plain-text macros, prompts and paths. Keep private."))
                    .foregroundStyle(.secondary)
                if items.indices.contains(selected) {
                    Picker(l("保存时间","Saved"),selection:$selected) {
                        ForEach(items.indices,id:\.self) { i in
                            Text(items[i].date.formatted(date:.abbreviated,time:.standard) + " · #\(i+1)").tag(i)
                        }
                    }
                    let p = items[selected].profile
                    Text(l("\(p.titles.count) 个圆盘 · \(p.rules.count) 个应用 · \(p.macros.count) 个宏","\(p.titles.count) wheels · \(p.rules.count) apps · \(p.macros.count) macros")).font(.headline)
                    Text(p.inputDescription)
                    List(p.titles.indices,id:\.self) { i in
                        VStack(alignment:.leading) {
                            Text(p.title(i)).bold()
                            Text(p.keys(i).map { p.label(i,$0) }.joined(separator:" · ")).foregroundStyle(.secondary)
                        }
                    }
                } else { Text(l("暂无有效快照","No valid snapshots yet")); Spacer() }
                HStack {
                    Button(l("关闭","Close")) { showing = false }.keyboardShortcut(.cancelAction)
                    Spacer()
                    Text(l("保存并应用后生效","Requires Save & Apply")).font(.caption)
                    Button(l("恢复到草稿","Restore to Draft")) {
                        let item = items[selected]
                        showing = false
                        studio.restore(item)
                    }.buttonStyle(.borderedProminent).disabled(items.isEmpty || studio.pendingDraft)
                }
            }.padding(22).frame(width:590,height:460)
        }
    }
}
