import AppKit

@MainActor
protocol PreviewBoard {
    var changeCount:Int {get}
    var types:[NSPasteboard.PasteboardType]? {get}
    func string(forType type:NSPasteboard.PasteboardType) -> String?
    func clearContents() -> Int
    func writeObjects(_ objects:[NSPasteboardWriting]) -> Bool
    func setString(_ string:String,forType type:NSPasteboard.PasteboardType) -> Bool
}
extension NSPasteboard:PreviewBoard {}

@MainActor
enum PreviewClipboard {
    // Prepare before clearing. Never retry over a newer clipboard owner.
    static func copy(_ text:String, to board:PreviewBoard = NSPasteboard.general) throws {
        let item = NSPasteboardItem()
        guard item.setString(try Smart.bounded(text),forType:.string) else {throw Smart.failed}
        for delay in [0.0,0.015,0.030,0.045] {
            if delay > 0 {Thread.sleep(forTimeInterval:delay)}
            let version = board.changeCount
            guard let types = board.types else {continue}
            let old = types.contains(.string) ? board.string(forType:.string) : nil
            guard (!types.contains(.string) || old != nil), board.changeCount == version else {continue}
            let cleared = board.clearContents()
            guard cleared > version else {continue}
            if board.writeObjects([item]) {return}
            if board.changeCount == cleared, let old { _ = board.setString(old,forType:.string) }
            throw Problem.busy
        }
        throw Problem.busy
    }
}

private final class PreviewEditor:NSTextView {
    var outputAllowed = true
    override func copy(_ sender:Any?) { if outputAllowed {super.copy(sender)} }
    override func cut(_ sender:Any?) { if outputAllowed {super.cut(sender)} }
    override func cancelOperation(_ sender:Any?) {window?.performClose(sender)}
}

@MainActor
final class SmartPreview:NSObject, NSWindowDelegate {
    private static var current:SmartPreview?
    private let window = NSWindow(contentRect:NSRect(x:0,y:0,width:740,height:440),
                                  styleMask:[.titled,.closable,.resizable,.miniaturizable],backing:.buffered,defer:false)
    private let editor = PreviewEditor()
    private let menu = NSPopUpButton()
    private let status = NSTextField(wrappingLabelWithString:"")
    private let copyButton = NSButton()
    private let searchButton = NSButton()
    private let keys = ["select"] + Smart.actions.keys.filter {!["select","clip","search"].contains($0)}.sorted()
    private var state:SmartPreviewState
    private let l:Language

    static var editing:Bool {current?.window.isKeyWindow == true}
    static func undo(_ redo:Bool) {
        guard let manager = current?.editor.undoManager else {return}
        if redo {manager.redo()} else {manager.undo()}
    }
    static func canQuit() -> Bool { current?.allowClose() ?? true }
    static func available() -> Bool {
        guard let current else {return true}
        current.show()
        return false
    }
    static func present(_ text:String,initial:String,language:Language) {
        guard available() else {return}
        let preview = SmartPreview(text,initial,language)
        current = preview
        preview.show()
    }
    private func show() {
        NSApp.activate(ignoringOtherApps:true)
        window.makeKeyAndOrderFront(nil)
        window.makeFirstResponder(editor)
    }

    private init(_ text:String,_ initial:String,_ language:Language) {
        state = SmartPreviewState(source:text)
        l = language
        super.init()
        window.delegate = self
        window.isReleasedWhenClosed = false
        window.isRestorable = false
        window.title = "OrbitPad · "+l("本地预览","Local preview")
        window.center()
        func title(_ key:String) -> String {
            guard key != "select", let pair = Smart.actions[key] else {return l("原文","Original")}
            return l(pair.0,pair.1)
        }
        menu.addItems(withTitles:keys.map(title))
        menu.addItem(withTitle:l("请重新选择操作","Choose an action again"))
        menu.autoenablesItems = false
        menu.lastItem?.isEnabled = false
        menu.target = self
        menu.action = #selector(choose)
        let top = NSStackView(views:[menu])
        for key in ["select"] + Smart.recommend(text).filter({$0 != initial}) {
            let b = NSButton(title:title(key),target:self,action:#selector(suggest))
            b.identifier = NSUserInterfaceItemIdentifier(key)
            top.addArrangedSubview(b)
        }
        let scroll = NSScrollView()
        scroll.hasVerticalScroller = true
        scroll.borderType = .bezelBorder
        editor.isRichText = false
        editor.maxSize = NSSize(width:CGFloat.greatestFiniteMagnitude,height:CGFloat.greatestFiniteMagnitude)
        editor.importsGraphics = false
        editor.allowsUndo = true
        editor.isAutomaticQuoteSubstitutionEnabled = false
        editor.isAutomaticDashSubstitutionEnabled = false
        editor.isAutomaticTextReplacementEnabled = false
        editor.isAutomaticSpellingCorrectionEnabled = false
        editor.isContinuousSpellCheckingEnabled = false
        editor.isGrammarCheckingEnabled = false
        editor.isAutomaticLinkDetectionEnabled = false
        editor.font = .systemFont(ofSize:15)
        editor.textContainerInset = NSSize(width:10,height:10)
        editor.isVerticallyResizable = true
        editor.isHorizontallyResizable = false
        editor.autoresizingMask = [.width]
        editor.textContainer?.containerSize = NSSize(width:0,height:CGFloat.greatestFiniteMagnitude)
        editor.textContainer?.widthTracksTextView = true
        scroll.documentView = editor
        editor.string = text
        copyButton.title = l("复制","Copy")
        searchButton.title = "Bing…"
        searchButton.isHidden = !["select","search"].contains(initial)
        for b in [copyButton,searchButton] {
            b.bezelStyle = .rounded
            b.target = self
            b.action = #selector(output)
        }
        let close = NSButton(title:l("关闭","Close"),target:window,action:#selector(NSWindow.performClose(_:)))
        close.keyEquivalent = "\u{1b}"
        let bottom = NSStackView(views:[status,NSView(),close,searchButton,copyButton])
        status.font = .systemFont(ofSize:12)
        status.setContentCompressionResistancePriority(.defaultLow,for:.horizontal)
        let root = NSStackView(views:[top,scroll,bottom])
        root.orientation = .vertical
        root.alignment = .leading
        root.spacing = 14
        root.edgeInsets = NSEdgeInsets(top:16,left:16,bottom:16,right:16)
        window.contentView = root
        NSLayoutConstraint.activate([scroll.widthAnchor.constraint(equalTo:root.widthAnchor,constant:-32),
            bottom.widthAnchor.constraint(equalTo:scroll.widthAnchor),scroll.heightAnchor.constraint(greaterThanOrEqualToConstant:160)])
        window.contentMinSize = NSSize(width:680,height:300)
        apply(["clip","search"].contains(initial) ? "select" : initial)
    }

    @objc private func choose() {
        guard keys.indices.contains(menu.indexOfSelectedItem) else {return}
        apply(keys[menu.indexOfSelectedItem])
    }
    @objc private func suggest(_ sender:NSButton) {
        if let key = sender.identifier?.rawValue {apply(key)}
    }
    private func sync() {
        menu.selectItem(at:state.valid ? keys.firstIndex(of:state.active) ?? 0 : keys.count)
        copyButton.isEnabled = state.valid
        searchButton.isEnabled = state.valid
        editor.outputAllowed = state.valid
    }
    private func apply(_ key:String) {
        sync()
        var next = state
        let changed = next.apply(key,current:editor.string,language:l) {
            confirm(l("放弃手动编辑的内容？","Discard your edits?"),l("放弃","Discard"))
        }
        state = next
        sync()
        if !state.valid {
            status.textColor = .systemRed
            status.stringValue = l("转换失败，内容已保留。请重选操作。","Conversion failed. Text kept. Choose another action.")
        } else if changed {
            if !editor.string.utf8.elementsEqual(state.baseline.utf8) {
                editor.string = state.baseline
                editor.undoManager?.removeAllActions()
                let cursor = key == "ask" ? (editor.string as NSString).range(of:"\n").location : 0
                editor.setSelectedRange(NSRange(location:cursor,length:0))
                editor.scrollRangeToVisible(editor.selectedRange())
            }
            status.textColor = .secondaryLabelColor
            status.stringValue = l("仅本地预览。操作始终基于原文。","Local preview. Actions use the original text.")
            window.makeFirstResponder(editor)
        }
    }
    private func confirm(_ title:String,_ action:String) -> Bool {
        let alert = NSAlert()
        alert.messageText = title
        alert.addButton(withTitle:l("取消","Cancel"))
        alert.addButton(withTitle:action)
        return alert.runModal() == .alertSecondButtonReturn
    }
    private func allowClose() -> Bool {
        editor.string.utf8.elementsEqual(state.baseline.utf8) || confirm(l("放弃手动编辑的内容？","Discard your edits?"),l("放弃","Discard"))
    }
    func windowShouldClose(_ sender:NSWindow) -> Bool {allowClose()}
    func windowWillClose(_ notification:Notification) {Self.current = nil}
    @objc private func output(_ sender:NSButton) {
        guard state.valid else {return}
        do {
            let value = try Smart.bounded(editor.string)
            if sender === searchButton {
                let query = try Smart.encoded(value)
                guard query.utf8.count <= 1800 else {throw Problem("搜索内容过长。","Search query too long.")}
                guard confirm(l("将当前预览全文发送至 Bing 搜索？","Send the entire preview to Bing?"),l("搜索","Search")) else {return}
                guard let url = URL(string:"https://www.bing.com/search?q="+query), NSWorkspace.shared.open(url) else {throw Smart.failed}
            } else {
                try PreviewClipboard.copy(value)
                window.close()
            }
        } catch {
            status.textColor = .systemRed
            status.stringValue = (error as? Problem) == .busy ? l("剪贴板正忙，请重试。","Clipboard busy. Try again.") :
                (error as? Problem ?? Smart.failed).message(l)
        }
    }
}
