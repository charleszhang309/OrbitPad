import AppKit
import ApplicationServices
import Carbon

// One short-lived read. No value attribute, clipboard fallback or synthetic Copy.
private struct FocusedContent {
    let target:Target
    let app:AXUIElement
    let element:AXUIElement

    private static func attribute(_ node:AXUIElement,_ key:String) -> CFTypeRef? {
        var result:CFTypeRef?
        guard AXUIElementCopyAttributeValue(node,key as CFString,&result) == .success else {return nil}
        return result
    }
    init(_ target:Target) throws {
        self.target = target
        app = AXUIElementCreateApplication(target.pid)
        AXUIElementSetMessagingTimeout(app,0.1)
        guard let raw = Self.attribute(app,kAXFocusedUIElementAttribute), CFGetTypeID(raw) == AXUIElementGetTypeID() else {throw Smart.failed}
        element = raw as! AXUIElement
        AXUIElementSetMessagingTimeout(element,0.1)
        try verify()
    }
    func verify() throws {
        try Task.checkCancellation()
        var pid:pid_t = 0
        guard !IsSecureEventInputEnabled(), AXUIElementGetPid(element,&pid) == .success, pid == target.pid,
              let window = target.window, let focused = Self.attribute(app,kAXFocusedWindowAttribute), CFEqual(focused,window),
              let current = Self.attribute(app,kAXFocusedUIElementAttribute), CFEqual(current,element),
              let owner = Self.attribute(element,kAXWindowAttribute), CFEqual(owner,window),
              let role = Self.attribute(element,kAXRoleAttribute) as? String,
              role != kAXSecureTextFieldSubrole,
              Self.attribute(element,"AXProtectedContent") as? Bool != true else {throw Smart.failed}
        var raw:CFTypeRef?
        let status = AXUIElementCopyAttributeValue(element,kAXSubroleAttribute as CFString,&raw)
        guard status == .attributeUnsupported || status == .noValue || (status == .success && raw is String),
              raw as? String != kAXSecureTextFieldSubrole else {throw Smart.failed}
    }
    func range() throws -> CFRange {
        guard Self.attribute(element,kAXFocusedAttribute) as? Bool == true,
              Self.attribute(element,kAXEnabledAttribute) as? Bool != false else {throw Smart.failed}
        var raw:CFTypeRef?
        let status = AXUIElementCopyAttributeValue(element,kAXSelectedTextRangesAttribute as CFString,&raw)
        let value:CFTypeRef
        if status == .attributeUnsupported {
            guard let single = Self.attribute(element,kAXSelectedTextRangeAttribute) else {throw Smart.failed}
            value = single
        } else {
            guard status == .success, let ranges = raw as? [AnyObject], ranges.count == 1 else {throw Smart.failed}
            value = ranges[0]
        }
        var span = CFRange()
        guard CFGetTypeID(value) == AXValueGetTypeID(), AXValueGetValue(value as! AXValue,.cfRange,&span),
              span.location >= 0, span.length > 0, span.length <= Smart.limit*2 else {throw Smart.failed}
        return span
    }
    func field(_ key:String) throws -> String {
        try verify()
        switch key {
        case "selection":
            let before = try range()
            guard let text = Self.attribute(element,kAXSelectedTextAttribute) as? String,
                  text.utf16.count == before.length else {throw Smart.failed}
            let after = try range()
            guard before.location == after.location, before.length == after.length else {throw Smart.failed}
            return text
        case "window":
            guard let window = target.window, let title = Self.attribute(window,kAXTitleAttribute) as? String else {throw Smart.failed}
            return title
        case "filepath","folder":
            guard target.bundle == Apps.finder else {throw Smart.failed}
            // Only fixed source is sent to Finder. Paths are never evaluated as script.
            let script = key == "folder" ? """
                tell application "Finder"
                    if not frontmost then error
                    return POSIX path of (target of front Finder window as alias)
                end tell
                """ : """
                tell application "Finder"
                    if not frontmost then error
                    set itemsChosen to selection
                    if (count of itemsChosen) is not 1 then error
                    return POSIX path of ((item 1 of itemsChosen) as alias)
                end tell
                """
            var error:NSDictionary?
            guard let path = NSAppleScript(source:script)?.executeAndReturnError(&error).stringValue,
                  error == nil, path.hasPrefix("/") else {throw Smart.failed}
            return path
        default: throw Smart.failed
        }
    }
}

@MainActor
enum SmartContent {
    private static var reading = false
    static func read(_ target:Target,template:String, folder:Bool = false, program:Bool = false) async throws -> String {
        guard !reading else {throw Problem.busy}
        reading = true
        defer {reading = false}
        let deadline = ProcessInfo.processInfo.systemUptime + 2
        func check() throws {
            try Output.check(target)
            guard target.hasWindow, !IsSecureEventInputEnabled(), ProcessInfo.processInfo.systemUptime < deadline else {throw Smart.failed}
        }
        try check()
        let focus = try await Task.detached(priority:.userInitiated) {try FocusedContent(target)}.value
        try check()
        var fields = [String:String]()
        if template.contains("{clipboard}") {
            let board = NSPasteboard.general
            let revision = board.changeCount
            guard let text = board.string(forType:.string), revision == board.changeCount else {throw Smart.failed}
            fields["clipboard"] = try Smart.bounded(text)
        }
        if template.contains("{app}") {
            fields["app"] = NSRunningApplication(processIdentifier:target.pid)?.localizedName
        }
        try check()
        if program {
            guard let url = NSRunningApplication(processIdentifier:target.pid)?.bundleURL, url.isFileURL else {throw Problem.path}
            fields["program"] = try Smart.bounded(url.path)
        }
        let worker = Task.detached(priority:.userInitiated) { [fields] in
            try focus.verify()
            let text:String
            if let path = fields["program"] {
                text = path
            } else if folder {
                text = try Smart.bounded(focus.field("folder"))
            } else {
                text = try Smart.render(template) { key in
                    try Task.checkCancellation()
                    guard ProcessInfo.processInfo.systemUptime < deadline else {throw Smart.failed}
                    if let value = fields[key] {return value}
                    return try focus.field(key)
                }
            }
            try focus.verify()
            return text
        }
        let result = try await withTaskCancellationHandler(operation:{try await worker.value},onCancel:{worker.cancel()})
        try check()
        return result
    }
}

@MainActor
enum SmartSystem {
    static func perform(_ key:String,target:Target,language l:Language) async throws {
        try Output.check(target)
        guard target.hasWindow, Smart.system[key] != nil else {throw Problem.unsupported}
        let workspace = NSWorkspace.shared
        func open(_ url:URL) throws {
            try Output.check(target)
            guard workspace.open(url) else {throw Problem.path}
        }
        switch key {
        case "center","prev","next": try move(key,target)
        case "home": try open(FileManager.default.homeDirectoryForCurrentUser)
        case "downloads":
            guard let folder = FileManager.default.urls(for:.downloadsDirectory,in:.userDomainMask).first else {throw Problem.path}
            try open(folder)
        case "settings","sound","network","bluetooth":
            let panes = ["sound":"com.apple.Sound-Settings.extension","network":"com.apple.Network-Settings.extension","bluetooth":"com.apple.BluetoothSettings"]
            guard let url = URL(string:"x-apple.systempreferences:"+(panes[key] ?? "")) else {throw Problem.path}
            try open(url)
        case "location","program":
            let path = try await SmartContent.read(target,template:"",program:true)
            if key == "location" {try open(URL(fileURLWithPath:path).deletingLastPathComponent()); return}
            try Output.check(target)
            SmartPreview.present(path,initial:"clip",language:l)
        case "filename","directory","title","terminal":
            let field = key == "title" ? "window" : key == "filename" ? "filename" : "filepath"
            var text = try await SmartContent.read(target,template:"{"+field+"}",folder:key == "terminal")
            if key == "directory" {text = try Smart.bounded((text as NSString).deletingLastPathComponent)}
            if key == "terminal" {
                let folder = URL(fileURLWithPath:text,isDirectory:true)
                let values = try folder.resourceValues(forKeys:[.isDirectoryKey,.volumeIsLocalKey])
                guard values.isDirectory == true, values.volumeIsLocal == true else {throw Problem.path}
                let alert = NSAlert()
                alert.messageText = l("在此目录打开终端？","Open Terminal in this folder?")
                alert.informativeText = text
                alert.addButton(withTitle:l("取消","Cancel"))
                alert.addButton(withTitle:l("打开","Open"))
                guard alert.runModal() == .alertSecondButtonReturn else {return}
                try Output.check(target)
                let terminal = URL(fileURLWithPath:"/System/Applications/Utilities/Terminal.app")
                _ = try await workspace.open([folder],withApplicationAt:terminal,configuration:NSWorkspace.OpenConfiguration())
            } else {
                try Output.check(target)
                SmartPreview.present(text,initial:"clip",language:l)
            }
        default: throw Problem.unsupported
        }
    }
    private static func move(_ key:String,_ target:Target) throws {
        let screens = NSScreen.screens
        guard !target.nativeFullscreen, let window = target.window, let primary = screens.first else {throw Problem.target}
        func attribute(_ name:String) throws -> AXValue {
            var raw:CFTypeRef?
            guard AXUIElementCopyAttributeValue(window,name as CFString,&raw) == .success,
                  let raw, CFGetTypeID(raw) == AXValueGetTypeID() else {throw Problem.target}
            return raw as! AXValue
        }
        var origin = CGPoint.zero, size = CGSize.zero
        guard AXValueGetValue(try attribute(kAXPositionAttribute),.cgPoint,&origin),
              AXValueGetValue(try attribute(kAXSizeAttribute),.cgSize,&size) else {throw Problem.target}
        let top = primary.frame.maxY
        let center = CGPoint(x:origin.x+size.width/2,y:top-origin.y-size.height/2)
        guard let i = screens.firstIndex(where:{$0.frame.contains(center)}),
              key == "center" || screens.count > 1 else {throw Problem.unsupported}
        let offset = key == "center" ? 0 : key == "prev" ? -1 : 1
        let frame = screens[(i+offset+screens.count)%screens.count].visibleFrame
        var point = CGPoint(x:max(frame.minX,frame.midX-size.width/2),y:max(top-frame.maxY,top-frame.midY-size.height/2))
        try Output.check(target)
        guard let p = AXValueCreate(.cgPoint,&point),
              AXUIElementSetAttributeValue(window,kAXPositionAttribute as CFString,p) == .success else {throw Problem.unsupported}
    }
}
