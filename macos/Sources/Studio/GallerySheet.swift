import SwiftUI

struct WheelReview:View {
    let wheel:WheelSnapshot
    let disabled:[String:String]
    let target:Profile
    let app:String
    private var l:Language { target.language }
    private var visible:[String] { Layout.keys(wheel.style.count)+["5"] }
    private var positions:[String] {
        visible + Layout.all.subtracting(visible).sorted().filter {
            disabled[$0] != nil || !(wheel.slots[$0]?.token ?? "").isEmpty ||
                (wheel.style.gallery != nil && !(wheel.slots[$0]?.name ?? "").isEmpty)
        }
    }
    private var incompatible:Bool { !wheel.hasAssignedActions && !disabled.isEmpty }
    private var compatibility:String {
        if incompatible { return l("不兼容 · 所有动作已停用","Incompatible · All actions disabled") }
        if limited { return l("部分兼容 · 请核对目标应用","Limited support · Check target app") }
        return l("适用于当前应用","Supported in target app")
    }
    private var limited:Bool {
        !disabled.isEmpty || wheel.slots.values.contains {
            if $0.token.isEmpty && !$0.name.isEmpty && wheel.style.gallery != nil {return true}
            guard let b = Catalog.byID[$0.token] else {return $0.token.hasPrefix("MK:")}
            return !b.supports(app)
        }
    }
    var body:some View {
        var sample = target
        sample.putWheel(wheel,at:0)
        return HStack(spacing:16) {
            VStack(spacing:10) {
                Text(wheel.style.label).font(.headline).lineLimit(1).help(wheel.style.label)
                WheelFace(profile:sample,index:0,app:app,selected:nil).frame(maxWidth:355,maxHeight:355)
                Label(compatibility,systemImage:incompatible ? "nosign" : limited ? "exclamationmark.triangle" : "checkmark.circle")
                    .foregroundStyle(limited ? Color.orange : Color.orbit).font(.callout)
                Text(wheel.style.accent+"  ·  "+String(wheel.style.count)+l(" 扇区"," sectors")).font(.caption).foregroundStyle(.secondary)
            }.frame(maxWidth:.infinity)
            Divider()
            ScrollView {
                VStack(spacing:0) {
                    ForEach(positions,id:\.self) { key in
                        row(key)
                        Divider()
                    }
                }
            }.frame(width:306)
        }
    }
    private func row(_ key:String) -> some View {
        let slot = wheel.slots[key] ?? Slot()
        let name = slot.name.isEmpty ? target.name(slot.token) : slot.name
        let hidden = !visible.contains(key)
        let hint = target.hint(slot.token,app:app)
        let reason = disabled[key] ?? (wheel.style.gallery != nil && slot.token.isEmpty && !slot.name.isEmpty ? "—" : nil)
        let builtin = Catalog.byID[slot.token]
        let action = builtin?.title(l) ?? ""
        return HStack(spacing:7) {
            Text((hidden ? l("隐藏 ","Hidden ") : "")+key)
                .font(.system(.caption,design:.monospaced).weight(.semibold))
                .padding(.horizontal,6).padding(.vertical,4).background(Color.orbit.opacity(0.14),in:RoundedRectangle(cornerRadius:5))
            VStack(alignment:.leading,spacing:2) {
                Text(name).lineLimit(1).help(name)
                if !action.isEmpty && name != action { Text(action).font(.caption).foregroundStyle(.secondary) }
                if let reason {
                    Text(reason == "OD:reload" ? l("强制刷新 · 已停用","Hard reload · Disabled") : l("已停用","Disabled"))
                        .font(.caption).foregroundStyle(.orange)
                } else if app == Layout.global, let b = builtin, !b.apps.isEmpty {
                    Text(target.appName(b.apps[0])).font(.caption).foregroundStyle(.secondary)
                }
            }
            Spacer(minLength:2)
            Text(reason ?? hint).font(.callout.monospaced()).lineLimit(1).help(reason ?? hint)
                .foregroundStyle(reason == nil ? Color.secondary : Color.orange)
            if let hex = wheel.style.colors[key] { Circle().fill(Color(hex:hex)).frame(width:10,height:10).help(hex) }
        }.padding(.vertical,7).padding(.trailing,6)
    }
}

struct GallerySheet:View {
    @EnvironmentObject private var studio:Studio
    @Environment(\.dismiss) private var dismiss
    @State private var filter:GalleryFilter
    init(filter:GalleryFilter = GalleryFilter()) {
        _filter = State(initialValue:filter)
    }
    @State private var loading = false
    @State private var notice = ""
    private var l:Language { studio.l }
    private var rows:[GalleryRow] {
        filter.rows(WheelTemplate.bundled(l)+studio.remoteTemplates,studio.p,studio.app)
    }
    var body:some View {
        let items = rows
        let selected = items.first { $0.id == filter.selection } ?? items.first
        return VStack(alignment:.leading,spacing:13) {
            HStack {
                Label(l("模板商店","Template gallery"),systemImage:"square.grid.2x2").font(.title2.bold())
                Spacer()
                AppIcon(id:studio.app)
                Text(studio.p.appName(studio.app)).lineLimit(1).help(studio.p.appName(studio.app))
            }
            HStack {
                Picker("",selection:$filter.category) {
                    ForEach(TemplateGroup.allCases,id:\.self) { group in Text(group.name(l)).tag(group) }
                }.labelsHidden().frame(width:182)
                TextField(l("搜索模板","Search templates"),text:$filter.query).textFieldStyle(.roundedBorder)
                Button {refresh()} label: {
                    Label(loading ? l("正在刷新…","Refreshing…") : l("刷新 GitHub 目录","Refresh from GitHub"),systemImage:"arrow.clockwise")
                }.disabled(loading)
            }.controlSize(.large)
            HStack(spacing:14) {
                ScrollView {
                    VStack(spacing:3) {
                        ForEach(items) { row in
                            let entry = row.entry, name = entry.wheel.style.label
                            let group = row.update ? TemplateGroup.updates : row.previous == nil ? entry.stamp.group : .installed
                            Button {filter.selection = row.id} label: {
                                VStack(alignment:.leading,spacing:3) {
                                    Text(name).fontWeight(.medium).lineLimit(1)
                                    Text(group.name(l)+"  ·  v"+String(entry.stamp.version)).font(.caption).foregroundStyle(.secondary)
                                }.padding(9).frame(maxWidth:.infinity,alignment:.leading)
                                    .background(selected?.id == row.id ? Color.orbit.opacity(0.18) : Color.clear,in:RoundedRectangle(cornerRadius:8))
                                    .contentShape(Rectangle())
                            }.buttonStyle(.plain).help(name)
                        }
                    }.padding(5)
                }.frame(width:182).background(Color.secondary.opacity(0.065),in:RoundedRectangle(cornerRadius:12))
                if let selected {
                    WheelReview(wheel:selected.entry.wheel,disabled:selected.entry.disabled,target:studio.p,app:studio.app)
                } else {
                    ContentUnavailableView(l("没有匹配的模板","No matching templates"),systemImage:"magnifyingglass",
                        description:Text(l("可尝试刷新 GitHub 目录。","Try refreshing from GitHub.")))
                }
            }
            if !notice.isEmpty {Text(notice).font(.callout).lineLimit(2).help(notice)}
            Divider()
            HStack {
                if let row = selected, let old = row.previous {
                    Button(l("移除模板","Remove template")) {remove(old)}.disabled(studio.p.indices(studio.app).count <= 1)
                }
                Spacer()
                Button(l("取消","Cancel")) {dismiss()}.keyboardShortcut(.cancelAction)
                if let row = selected { primary(row) }
            }.controlSize(.large)
        }.padding(20).frame(width:920,height:590).tint(Color.orbit)
        .onChange(of:items.map(\.id)) { _, ids in
            if !ids.contains(filter.selection), let first = ids.first {filter.selection = first}
        }
    }

    private func primary(_ row:GalleryRow) -> some View {
        let open = row.previous != nil && !row.update
        let full = row.previous == nil && studio.p.indices(studio.app).count >= 6
        let action = open ? l("打开","Open") : !row.entry.available ? l("不兼容","Incompatible") :
            full ? l("已满六盘","Six-wheel limit") : row.update ? l("更新到草稿","Update in draft") : l("安装到草稿","Install in draft")
        let name = row.entry.wheel.style.label
        return Button(action+" · "+name) {
            if open, let i = row.previous {studio.select(wheel:i);dismiss();return}
            do {
                let next = try studio.p.staging(row.entry,app:studio.app,replacing:row.previous)
                if [.office,.adobe].contains(row.entry.stamp.group) {
                    let target = studio.p.appName(studio.app)
                    guard studio.confirm(name+" → "+target+"?",action,info:l("快捷键仅针对模板对应的 Mac 应用。请核对目标，尤其是全局默认。","Shortcuts are app-specific. Verify the target, especially Global Default.")) else {return}
                }
                if row.update && !studio.confirm(l("仅更新当前应用的关联，保留旧盘和修改。","Update only this link and keep the edited original?"),action) {return}
                if studio.change("",{ $0 = next }) { studio.select(wheel:next.layers.count-1);dismiss() }
            } catch {notice = (error as? Problem)?.message(l) ?? error.localizedDescription}
        }.buttonStyle(.borderedProminent).disabled(!open && (full || !row.entry.available || loading))
            .lineLimit(1).help(name)
    }

    private func remove(_ old:Int) {
        guard studio.confirm(l("仅解除当前应用关联，保留圆盘和修改？","Unlink from this app and keep the wheel and edits?"),l("移除","Remove")) else {return}
        do {
            let next = try studio.p.detaching(old,app:studio.app)
            if studio.change("",{$0 = next}) {dismiss()}
        } catch {notice = (error as? Problem)?.message(l) ?? error.localizedDescription}
    }

    private func refresh() {
        loading = true
        notice = ""
        Task { @MainActor in
            defer {loading = false}
            do {
                let entries = try await GitHubTransport.templates(l)
                filter.selection = rows.first { $0.id == filter.selection }?.id ?? rows.first?.id ?? ""
                studio.remoteTemplates = entries
                notice = l("已刷新 GitHub 目录","Refreshed from GitHub")+" · "+String(entries.count)
            } catch {
                let cause = (error as? Problem)?.message(l) ?? error.localizedDescription
                notice = l("刷新失败，已保留原目录。","Refresh failed. Previous catalog retained. ")+cause
            }
        }
    }
}
