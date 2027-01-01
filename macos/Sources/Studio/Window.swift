import SwiftUI

struct StudioWindow: View {
    @EnvironmentObject private var studio: Studio
    @EnvironmentObject private var runtime: Runtime

    var body: some View {
        HStack(spacing:0) {
            sidebar
            Divider()
            VStack(spacing:15) {
                header
                if studio.pendingDraft && studio.page != .settings {
                    Button(studio.l("上次有未保存的草稿 · 前往恢复","Unsaved draft · Open Recovery")) {studio.tab = .general;studio.page = .settings}
                }
                Divider()
                if studio.recovery || !runtime.access.ready, ![Page.settings,.about,.plugins].contains(studio.page) { accessStrip }
                content.frame(maxWidth:.infinity,maxHeight:.infinity,alignment:.topLeading)
            }.padding(.horizontal,22).padding(.bottom,20).padding(.top,18)
                .background(Color(nsColor:.windowBackgroundColor))
        }
        .frame(minWidth:1010,minHeight:660)
        .tint(Color.orbit)
        .preferredColorScheme(studio.p.palette.scheme)
        .dropDestination(for:URL.self) { urls,_ in studio.dropWheel(urls) }
        .sheet(isPresented:$studio.gallery) { GallerySheet().environmentObject(studio) }
        .sheet(item:$studio.incoming) { item in ImportSheet(incoming:item).environmentObject(studio) }
        .sheet(isPresented:$studio.welcome) { Welcome(profile:studio.p).environmentObject(studio).environmentObject(runtime) }
        .sheet(isPresented:$studio.search) { QuickFind().environmentObject(studio) }
        .sheet(item:$studio.review) { review in ReviewSheet(review:review).environmentObject(studio).environmentObject(runtime) }
        .alert(studio.l("无法完成操作","Couldn’t complete action"),
               isPresented:Binding(get:{ !studio.error.isEmpty },set:{ if !$0 { studio.error = "" } })) {
            Button(studio.l("知道了","OK")) { studio.error = "" }
        } message: { Text(studio.error) }
    }
    private var sidebar: some View {
        VStack(alignment:.leading,spacing:5) {
            HStack(spacing:8) {
                Image(nsImage:NSApp.applicationIconImage).resizable().frame(width:34,height:34)
                Text("OrbitPad").font(.system(size:20,weight:.bold,design:.rounded))
            }.padding(.horizontal,4).padding(.top,18).padding(.bottom,18)
            ForEach(Page.allCases) { item in
                if item == .settings { Divider().padding(.vertical,9).padding(.horizontal,6) }
                ChoiceRow(title:item.title(studio.l),symbol:item.symbol,selected:item == studio.page) { studio.go(item) }
            }
            Spacer(minLength:10)
            Button { studio.welcome = true } label: {
                Label(studio.l("新手引导","Getting Started"),systemImage:"questionmark.circle")
            }.buttonStyle(.plain).disabled(studio.dirty || studio.recovery || studio.pendingDraft)
            if let reason = runtime.pauseReason {
                Label(reason.title(studio.l),systemImage:"pause.circle.fill").foregroundStyle(.orange)
            }
            if runtime.testing {
                Button(studio.l("停止测试 · Esc","Stop Test · Esc")) { runtime.cancel(.stopped) }.foregroundStyle(.orange)
            }
            Divider().padding(.horizontal,5).padding(.bottom,10)
            VStack(spacing:14) { Masters(mouse:true); Masters(mouse:false) }.padding(.horizontal,7).padding(.bottom,19)
        }.padding(.horizontal,12).frame(width:192)
            .background(.ultraThinMaterial)
    }
    private var header: some View {
        let l = studio.l
        return HStack(spacing:9) {
            Text(studio.page.title(l)).font(.system(size:21,weight:.bold))
            if studio.dirty { Circle().fill(Color.orbit).frame(width:7,height:7).help(l("有未保存的草稿","Unsaved draft")) }
            Spacer(minLength:6)
            Button { studio.search = true } label: {
                HStack(spacing:7) { Image(systemName:"magnifyingglass"); Text(l("搜索","Find")); Text("⌘K").font(.caption).foregroundStyle(.secondary) }
            }.keyboardShortcut("k").help(l("找应用、圆盘或动作","Find apps, wheels and actions"))
            GlyphButton("arrow.uturn.backward",l("撤销","Undo")) { studio.undo() }.disabled(studio.draft.past.isEmpty)
            GlyphButton("arrow.uturn.forward",l("重做","Redo")) { studio.redo() }.disabled(studio.draft.future.isEmpty)
            Divider().frame(height:20)
            if studio.dirty { Button(l("放弃","Discard")) { studio.discard() }.buttonStyle(.borderless).foregroundStyle(.secondary) }
            Button { studio.save() } label: {
                Label(l("保存并应用","Save & Apply"),systemImage:"checkmark")
            }.buttonStyle(.borderedProminent).disabled(!studio.canSave).keyboardShortcut("s")
        }.controlSize(.large).frame(height:36)
    }
    private var accessStrip: some View {
        let l = studio.l
        return HStack(spacing:9) {
            Image(systemName:"hand.raised").foregroundStyle(.orange)
            Text(studio.recovery ? l("已暂停输入，请在设置中恢复配置。","Input paused. Restore a backup in Settings.")
                                 : l("尚未授权全局手势。可以先编辑圆盘或在预览中练习。","Global gestures need permission. You can still edit and practice here."))
                .font(.callout).lineLimit(2)
            Spacer()
            Button(l("前往设置","Settings")) { studio.tab = .general; studio.page = .settings }.controlSize(.small)
        }.padding(.horizontal,12).padding(.vertical,8).background(.orange.opacity(0.09),in:RoundedRectangle(cornerRadius:10))
    }
    @ViewBuilder private var content: some View {
        switch studio.page {
        case .design: DesignPage()
        case .apps: AppsPage()
        case .library: LibraryPage()
        case .macros: MacroPage()
        case .settings: SettingsPage()
        case .plugins: PluginPage()
        case .about: AboutPage()
        }
    }
}

struct QuickFind: View {
    @EnvironmentObject private var studio: Studio
    @Environment(\.dismiss) private var dismiss
    @State private var query = ""
    @FocusState private var focused: Bool
    var body: some View {
        let l = studio.l
        VStack(spacing:14) {
            HStack {
                Image(systemName:"magnifyingglass").foregroundStyle(.secondary)
                TextField(l("搜索应用、圆盘、动作…","Find an app, wheel or action…"),text:$query).textFieldStyle(.plain).focused($focused)
                Button(l("完成","Done")) { dismiss() }.keyboardShortcut(.cancelAction)
            }.font(.title3)
            Divider()
            ScrollView {
                LazyVStack(alignment:.leading,spacing:4) {
                    ForEach(studio.p.apps,id:\.self) { app in
                        if matches(studio.p.appName(app)+" "+app) {
                            ChoiceRow(title:studio.p.appName(app),symbol:"app",selected:false,detail:l("应用","App")) {
                                studio.select(app:app); studio.go(.design); dismiss()
                            }
                        }
                    }
                    ForEach(studio.p.titles.indices,id:\.self) { i in
                        if matches(studio.p.title(i)), let owner = studio.p.users(i).first {
                            ChoiceRow(title:studio.p.title(i),symbol:"circle.hexagongrid",selected:false,detail:studio.p.appName(owner)) {
                                studio.select(app:owner); studio.select(wheel:i); studio.go(.design); dismiss()
                            }
                        }
                    }
                    ForEach(Catalog.all.map(\.id) + studio.p.custom_actions.keys.sorted().map { "OX:"+$0 } + studio.p.macros.keys.sorted().map { "OM:"+$0 },id:\.self) { token in
                        if matches(studio.p.name(token)) {
                            ChoiceRow(title:studio.p.name(token),symbol:studio.p.icon(token),selected:false,detail:l("动作","Action")) {
                                if token.hasPrefix("OM:") { studio.macroID = String(token.dropFirst(3)); studio.step = 0; studio.go(.macros) }
                                else { studio.libraryToken = token; studio.go(.library) }
                                dismiss()
                            }
                        }
                    }
                }
            }
        }.padding(20).frame(width:520,height:440).onAppear { focused = true }
    }
    private func matches(_ value: String) -> Bool { query.isEmpty || value.localizedCaseInsensitiveContains(query) }
}
