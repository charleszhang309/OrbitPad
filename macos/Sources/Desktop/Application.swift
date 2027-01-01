import AppKit
import SwiftUI
import Combine

@main
@MainActor
struct OrbitPad {
    static func main() {
        let app = NSApplication.shared
        let delegate = ApplicationDelegate()
        app.delegate = delegate
        app.setActivationPolicy(.accessory)
        withExtendedLifetime(delegate) { app.run() }
    }
}

@MainActor
final class StudioHost<Content:View>:NSHostingView<Content> {
    override func acceptsFirstMouse(for event:NSEvent?) -> Bool {true}
}

@MainActor
final class ApplicationDelegate: NSObject, NSApplicationDelegate, NSWindowDelegate, NSMenuDelegate {
    private let runtime = Runtime()
    private lazy var studio = Studio(runtime,personal:CommandLine.arguments.contains("--personal"))
    private var item: NSStatusItem?
    private var window: NSWindow?
    private var observer: AnyCancellable?
    private var wasDirty = false
    private var previousLanguage: Language?
    private var previousPalette: Palette?
    private var l: Language { studio.l }
    private var duplicate = false

    func applicationDidFinishLaunching(_ notification: Notification) {
        if CommandLine.arguments.contains("--review-gallery"),
           Bundle.main.bundleIdentifier?.hasSuffix(".Preview600") == true || CommandLine.arguments.contains("--network-only") {
            Task {await self.reviewGallery()}
            return
        }
        if let id = Bundle.main.bundleIdentifier,
           let other = NSRunningApplication.runningApplications(withBundleIdentifier:id).first(where:{ $0.processIdentifier != getpid() && !$0.isTerminated }) {
            duplicate = true
            other.activate(options:[])
            NSApp.terminate(nil); return
        }
        let first = !FileManager.default.fileExists(atPath:ProfileStore.local.location.path)
        // Load a damaged profile into recovery mode before installing callbacks.
        _ = studio
        if Bundle.main.bundleIdentifier?.hasSuffix(".Review")==true,CommandLine.arguments.contains("--review-pages") {
            Task {await self.reviewPages()}
            return
        }
        let defaults = UserDefaults.standard
        let previous = defaults.bool(forKey:"welcomeSeen") || defaults.string(forKey:"NSWindow Frame OrbitPadStudio") != nil ||
            defaults.dictionaryRepresentation().keys.contains { $0.hasPrefix("macUpdates.") }
        studio.firstGuide = SessionPolicy.needsWelcome(saved:!first || studio.recovery || CommandLine.arguments.contains("--personal"),
                                                      draft:studio.pendingDraft,previous:previous)
        if studio.firstGuide { studio.welcome = true }
        defaults.set(true,forKey:"welcomeSeen")
        studio.updates.startIfNeeded()
        runtime.openStudio = { [weak self] in self?.showStudio() }
        runtime.stateChanged = { [weak self] in self?.refreshStatus() }
        let status = NSStatusBar.system.statusItem(withLength:NSStatusItem.variableLength)
        item = status
        status.button?.image = mark()
        status.button?.setAccessibilityLabel("OrbitPad")
        let menu = NSMenu(title:"OrbitPad")
        menu.delegate = self; status.menu = menu
        runtime.start(studio.draft.base)
        updateInterface()
        observer = studio.$draft.sink { [weak self] _ in
            DispatchQueue.main.async { self?.updateInterface() }
        }
        refreshStatus()
        if first || studio.recovery || !runtime.access.ready || CommandLine.arguments.contains("--studio") { showStudio() }
    }

    private func mark() -> NSImage {
        let image = NSImage(size:NSSize(width:20,height:18),flipped:false) { _ in
            NSColor.black.setFill()
            for (i,h) in [9.0,17.0,13.0,7.0].enumerated() {
                let rect = NSRect(x:1+CGFloat(i)*5,y:(18-h)/2,width:3,height:h)
                NSBezierPath(roundedRect:rect,xRadius:1.5,yRadius:1.5).fill()
            }
            return true
        }
        image.isTemplate = true
        return image
    }
    private func refreshStatus() {
        let state = runtime.pauseReason?.title(l) ?? (runtime.access.ready ? studio.draft.base.inputDescription : l("需要授权","Permission needed"))
        item?.button?.image = runtime.pauseReason == nil ? mark() : NSImage(systemSymbolName:"pause.circle.fill",accessibilityDescription:state)
        item?.button?.toolTip = "OrbitPad · " + state
    }
    private func updateInterface() {
        if previousLanguage != l {
            previousLanguage = l; setupMainMenu()
            window?.title = "OrbitPad · " + l("控制中心","Control Center")
            refreshStatus()
        }
        if studio.dirty != wasDirty { wasDirty = studio.dirty; window?.isDocumentEdited = wasDirty }
        if previousPalette != studio.p.palette {
            previousPalette = studio.p.palette
            switch studio.p.palette {
            case .system: NSApp.appearance = nil
            case .dark: NSApp.appearance = NSAppearance(named:.darkAqua)
            case .light: NSApp.appearance = NSAppearance(named:.aqua)
            }
        }
    }
    @discardableResult private func add(_ menu: NSMenu, _ title: String, _ action: Selector?, _ key: String = "") -> NSMenuItem {
        let item = NSMenuItem(title:title,action:action,keyEquivalent:key)
        item.target = self
        if action == nil { item.isEnabled = false }
        menu.addItem(item)
        return item
    }
    func menuNeedsUpdate(_ menu:NSMenu) {
        menu.removeAllItems()
        add(menu,"OrbitPad  ·  macOS",nil)
        if let reason = runtime.pauseReason { add(menu,reason.title(l),nil) }
        add(menu,runtime.manuallyPaused ? l("解除手动暂停","Resume") : l("暂停快捷操作","Pause Shortcuts"),#selector(togglePause))
        add(menu,runtime.access.ready ? studio.draft.base.inputDescription : l("权限尚未就绪","Permission needed"),nil)
        menu.addItem(.separator())
        add(menu,l("打开控制中心…","Open Control Center…"),#selector(showStudio),"o")
        add(menu,l("关于与更新…","About & Updates…"),#selector(openAbout))
        add(menu,l("鼠标设置…","Mouse Settings…"),#selector(openMouse))
        add(menu,l("设置与权限…","Settings & Permissions…"),#selector(openSettings),",")
        menu.addItem(.separator())
        let mouse = add(menu,l("启用鼠标","Enable Mouse"),#selector(toggleMouse))
        mouse.state = studio.p.mouse_enabled ? .on : .off
        let keyboard = add(menu,l("启用键盘","Enable Keyboard"),#selector(toggleKeyboard))
        keyboard.state = studio.p.keyboard_enabled ? .on : .off
        if runtime.testing { add(menu,l("停止测试","Stop Test"),#selector(stopTest)) }
        menu.addItem(.separator())
        add(menu,l("退出 OrbitPad","Quit OrbitPad"),#selector(quit),"q")
    }

    private func setupMainMenu() {
        let main = NSMenu()
        let appMenu = NSMenu(title:"OrbitPad")
        main.addItem(withTitle:"OrbitPad",action:nil,keyEquivalent:"").submenu = appMenu
        add(appMenu,l("关于 OrbitPad…","About OrbitPad…"),#selector(openAbout))
        add(appMenu,l("设置…","Settings…"),#selector(openSettings),",")
        add(appMenu,l("退出 OrbitPad","Quit OrbitPad"),#selector(quit),"q")
        let edit = NSMenu(title:l("编辑","Edit"))
        main.addItem(withTitle:edit.title,action:nil,keyEquivalent:"").submenu = edit
        add(edit,l("撤销","Undo"),#selector(undoEdit),"z")
        add(edit,l("重做","Redo"),#selector(redoEdit),"Z")
        edit.addItem(.separator())
        for (name,sel,key) in [
            (l("剪切","Cut"),#selector(NSText.cut(_:)),"x"), (l("复制","Copy"),#selector(NSText.copy(_:)),"c"),
            (l("粘贴","Paste"),#selector(NSText.paste(_:)),"v"),(l("全选","Select All"),#selector(NSText.selectAll(_:)),"a")
        ] { edit.addItem(withTitle:name,action:sel,keyEquivalent:key) }
        edit.addItem(.separator())
        add(edit,l("搜索","Find"),#selector(quickFind),"k")
        add(edit,l("保存并应用","Save & Apply"),#selector(save),"s")
        edit.addItem(withTitle:l("关闭窗口","Close Window"),action:#selector(NSWindow.performClose(_:)),keyEquivalent:"w")
        NSApp.mainMenu = main
    }
    @objc private func quickFind() { studio.search = true }
    @objc private func save() { if !SmartPreview.editing && studio.canSave { studio.save() } }
    @objc private func undoEdit() {
        if SmartPreview.editing {SmartPreview.undo(false); return}
        if let editor = window?.firstResponder as? NSTextView, let undo = editor.undoManager, undo.canUndo { undo.undo() }
        else { studio.undo() }
    }
    @objc private func redoEdit() {
        if SmartPreview.editing {SmartPreview.undo(true); return}
        if let editor = window?.firstResponder as? NSTextView, let undo = editor.undoManager, undo.canRedo { undo.redo() }
        else { studio.redo() }
    }

    @objc private func showStudio() {
        runtime.cancel()
        if window == nil {
            let visible = NSScreen.main?.visibleFrame ?? NSRect(x:0,y:0,width:1280,height:800)
            let size = NSSize(width:min(1160,visible.width-24),height:min(770,visible.height-48))
            let w = NSWindow(contentRect:NSRect(origin:.zero,size:size),styleMask:[.titled,.closable,.miniaturizable,.resizable],backing:.buffered,defer:false)
            w.isReleasedWhenClosed = false; w.delegate = self
            w.title = "OrbitPad · " + l("控制中心","Control Center")
            w.contentMinSize = NSSize(width:1010,height:660)
            let hosted = StudioHost(rootView:StudioWindow().environmentObject(studio).environmentObject(runtime))
            hosted.sizingOptions = [.minSize]
            w.contentView = hosted
            w.setContentSize(size)
            w.center()
            w.setFrameAutosaveName("OrbitPadStudio")
            window = w
        }
        NSApp.activate(ignoringOtherApps:true)
        window?.makeKeyAndOrderFront(nil)
    }
    @objc private func openAbout() { studio.page = .about; showStudio() }
    @objc private func openMouse() { studio.tab = .mouse; studio.page = .settings; showStudio() }
    @objc private func openSettings() { studio.tab = .general; studio.page = .settings; showStudio() }
    @objc private func togglePause() { runtime.togglePause() }
    @objc private func toggleMouse() { studio.master(true,on:!studio.p.mouse_enabled) }
    @objc private func toggleKeyboard() { studio.master(false,on:!studio.p.keyboard_enabled) }
    @objc private func stopTest() { runtime.cancel(.stopped) }
    @objc private func quit() { NSApp.terminate(nil) }
    func applicationShouldHandleReopen(_ sender:NSApplication,hasVisibleWindows flag:Bool) -> Bool { showStudio(); return true }
    func applicationShouldTerminateAfterLastWindowClosed(_ sender:NSApplication) -> Bool { false }
    func windowShouldClose(_ sender:NSWindow) -> Bool { studio.canClose() }
    func applicationShouldTerminate(_ sender:NSApplication) -> NSApplication.TerminateReply {
        if duplicate { return .terminateNow }
        guard SmartPreview.canQuit() else {return .terminateCancel}
        runtime.cancel()
        return studio.canClose() ? .terminateNow : .terminateCancel
    }
    func applicationWillTerminate(_ notification:Notification) {
        if !duplicate { studio.updates.cancel();runtime.stop() }
        if let item { NSStatusBar.system.removeStatusItem(item) }
    }
}

// This harness is reachable only in the isolated review bundle. Use the actual
// AppKit view hierarchy without capturing the desktop or activating any app.
extension ApplicationDelegate {
    private func reviewPages() async {
        let dir=ProfileStore.local.directory.appendingPathComponent("Screens")
        do {
            try FileManager.default.createDirectory(at:dir,withIntermediateDirectories:true)
            guard !studio.pendingDraft,!studio.recovery else {throw Problem.conflict}
            for lang in [Language.zh,.en] {
                studio.draftForReview(lang)
                let appearance = CommandLine.arguments.contains("--appearance")
                for page in appearance ? [Page.settings] : [Page.about,.settings,.library] {
                    studio.tab = appearance ? .appearance : .scroll
                    studio.libraryToken = UserDial.volume
                    if appearance { studio.change { $0.finish = .lagoon; $0.transparency = 42 } }
                    studio.page=page
                    let rect=NSRect(x:-15000,y:-15000,width:1160,height:770)
                    let w=NSWindow(contentRect:rect,styleMask:[.borderless],backing:.buffered,defer:false)
                    w.isReleasedWhenClosed=false
                    w.ignoresMouseEvents=true
                    w.appearance=NSAppearance(named:.aqua)
                    let host=StudioHost(rootView:StudioWindow().environmentObject(studio).environmentObject(runtime))
                    host.sizingOptions=[]
                    w.contentView=host;w.setContentSize(rect.size)
                    w.orderBack(nil)
                    try await Task.sleep(nanoseconds:450_000_000)
                    host.layoutSubtreeIfNeeded()
                    guard let rep=NSBitmapImageRep(bitmapDataPlanes:nil,pixelsWide:2320,pixelsHigh:1540,bitsPerSample:8,samplesPerPixel:4,hasAlpha:true,isPlanar:false,colorSpaceName:.deviceRGB,bytesPerRow:0,bitsPerPixel:0) else {throw Problem.invalid}
                    rep.size=host.bounds.size
                    host.cacheDisplay(in:host.bounds,to:rep)
                    let file="macos-"+page.rawValue+"."+lang.rawValue+".png"
                    guard let png=rep.representation(using:.png,properties:[:]) else {throw Problem.invalid}
                    try png.write(to:dir.appendingPathComponent(file),options:.atomic)
                    w.orderOut(nil)
                    if appearance { studio.discard(ask:false) }
                }
            }
            print(dir.path)
            NSApp.terminate(nil)
        } catch {exit(1)}
    }
}

// Stable packages allow only the read-only network check. No event taps, live configuration or desktop capture.
extension ApplicationDelegate {
    private func reviewGallery() async {
        do {
            let build = BuildInfo.current
            let feed = try await GitHubTransport.shared.fetch(Project.feed,maximum:262144)
            guard let latest = try MacUpdates.latest(feed,chip:build.chip,channel:build.channel) else {throw MacUpdates.invalid}
            print("App \(build.version) (\(build.build)), feed \(latest.version) (\(latest.build))")
            if CommandLine.arguments.contains("--network-only") {
                let templates = try await GitHubTransport.templates(.en)
                print("Verified templates: \(templates.count)")
                exit(0)
            }
            let dir = ProfileStore.local.directory.appendingPathComponent("Screens")
            try FileManager.default.createDirectory(at:dir,withIntermediateDirectories:true)
            for language in [Language.zh,.en] {
                let templates = try await GitHubTransport.templates(language)
                print("Verified templates: \(templates.count)")
                studio.draftForReview(language)
                studio.remoteTemplates = templates
                _ = studio.change {
                    try $0.link("com.microsoft.Excel",[0])
                    $0.app_labels["com.microsoft.Excel"] = "Excel"
                }
                studio.select(app:"com.microsoft.Excel")
                let filter = GalleryFilter(category:.office,selection:"office:Excel")
                try await captureSheet(GallerySheet(filter:filter),language,"gallery",dir)
                studio.draftForReview(language)
                studio.select(app:Apps.chrome)
                let sample = WheelTemplate.bundled(language)[1]
                var p = Profile.fresh(language:language)
                p.putWheel(sample.wheel,at:0)
                try studio.prepareImport(Portable.export(p,index:0))
                guard let wheel = studio.incoming else {throw Problem.invalid}
                try await captureSheet(ImportSheet(incoming:wheel),language,"preview",dir)
                studio.incoming = nil
            }
            print(dir.path)
            exit(0)
        } catch {print("Preview check failed: \(error)");exit(1)}
    }

    private func captureSheet<V:View>(_ view:V,_ language:Language,_ name:String,_ dir:URL) async throws {
        let host = StudioHost(rootView:view.environmentObject(studio).background(Color(nsColor:.windowBackgroundColor)))
        let size = host.fittingSize
        let rect = NSRect(origin:NSPoint(x:-15000,y:-15000),size:size)
        let window = NSWindow(contentRect:rect,styleMask:.borderless,backing:.buffered,defer:false)
        window.isReleasedWhenClosed = false
        window.ignoresMouseEvents = true
        window.appearance = NSAppearance(named:language == .zh ? .darkAqua : .aqua)
        window.contentView = host
        window.orderBack(nil)
        try await Task.sleep(nanoseconds:400_000_000)
        host.layoutSubtreeIfNeeded()
        guard let rep = host.bitmapImageRepForCachingDisplay(in:host.bounds) else {throw Problem.invalid}
        host.cacheDisplay(in:host.bounds,to:rep)
        guard let png = rep.representation(using:.png,properties:[:]) else {throw Problem.invalid}
        try png.write(to:dir.appendingPathComponent(name+"."+language.rawValue+".png"))
        window.orderOut(nil)
    }
}
