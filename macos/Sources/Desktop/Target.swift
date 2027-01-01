import AppKit
import ApplicationServices

struct Access: Equatable {
    var ax = false
    var listen = false
    var post = false
    var ready: Bool { ax && listen && post }
    static func read() -> Access {
        if Bundle.main.bundleIdentifier?.hasSuffix(".Review") == true { return Access() }
        return Access(ax:AXIsProcessTrusted(), listen:CGPreflightListenEventAccess(), post:CGPreflightPostEventAccess())
    }

    @MainActor static func requestAccessibility() {
        let options = ["AXTrustedCheckOptionPrompt": true] as CFDictionary
        _ = AXIsProcessTrustedWithOptions(options)
        reveal("Accessibility")
    }
    @MainActor static func requestInput() {
        _ = CGRequestListenEventAccess()
        reveal("ListenEvent")
    }
    @MainActor static func reveal(_ section: String) {
        if let url = URL(string:"x-apple.systempreferences:com.apple.preference.security?Privacy_" + section) {
            NSWorkspace.shared.open(url)
        }
    }
}

// Capture only process, bundle & AX window identity. Never read a window title,
// document, text selection or editable value to identify the user’s target.
struct Target {
    let pid: pid_t
    let bundle: String
    let window: AXUIElement?
    let desktop: Bool
    let confirmed: Bool
    var hasWindow: Bool { window != nil && !desktop }
    var actionable: Bool { confirmed && (hasWindow || desktop) }

    @MainActor static func capture() -> Target? {
        guard let app = NSWorkspace.shared.frontmostApplication else {
            return Target(pid:0,bundle:"",window:nil,desktop:false,confirmed:false)
        }
        guard app.processIdentifier != getpid(), app.processIdentifier > 0, !app.isTerminated else { return nil }
        let id = app.bundleIdentifier ?? ""
        let pid = app.processIdentifier
        let ax = AXUIElementCreateApplication(pid)
        AXUIElementSetMessagingTimeout(ax, 0.065)
        var raw: CFTypeRef?
        let result = AXUIElementCopyAttributeValue(ax, kAXFocusedWindowAttribute as CFString, &raw)
        var window: AXUIElement?
        var desktop = false
        var confirmed = false
        if result == .success, let raw, CFGetTypeID(raw) == AXUIElementGetTypeID() {
            let focused = raw as! AXUIElement
            window = focused
            confirmed = true
            if id == Apps.finder {
                var role: CFTypeRef?
                AXUIElementSetMessagingTimeout(focused, 0.065)
                if AXUIElementCopyAttributeValue(focused, kAXSubroleAttribute as CFString, &role) == .success {
                    let subrole = role as? String
                    desktop = subrole == "AXDesktop" || subrole == "AXDesktopWindow"
                }
            }
        } else if result == .noValue && id == Apps.finder {
            desktop = true; confirmed = true
        }
        guard NSWorkspace.shared.frontmostApplication?.processIdentifier == pid else { return nil }
        return Target(pid:pid,bundle:id,window:window,desktop:desktop,confirmed:confirmed)
    }

    @MainActor func isCurrent() -> Bool {
        guard let now = Target.capture(), now.pid == pid, now.bundle == bundle,
              now.desktop == desktop, now.confirmed == confirmed else { return false }
        switch (now.window,window) {
        case (.none,.none): return true
        case (.some(let a),.some(let b)): return CFEqual(a,b)
        default: return false
        }
    }
}

extension CGEventFlags {
    static let orbitModifiers: [(Int,CGEventFlags)] = [(1,.maskControl),(2,.maskShift),(4,.maskAlternate),(8,.maskCommand)]
    var orbitBits: Int { Self.orbitModifiers.reduce(0) { contains($1.1) ? $0 | $1.0 : $0 } }
    static func orbit(_ bits: Int) -> CGEventFlags {
        var flags: CGEventFlags = []
        for (bit,flag) in orbitModifiers where bits & bit != 0 { flags.insert(flag) }
        return flags
    }
}

@MainActor
enum Output {
    static var held: Bool { CGEventSource.flagsState(.combinedSessionState).orbitBits != 0 }
    static func check(_ target: Target) throws {
        try Task.checkCancellation()
        guard target.actionable, target.isCurrent() else { throw Problem.target }
        guard AXIsProcessTrusted(), CGPreflightPostEventAccess() else { throw Problem.permission }
    }

    static func pair(_ code: Int, flags: CGEventFlags, text: [UInt16]? = nil, target: Target) throws {
        let source = CGEventSource(stateID:.privateState)
        guard let down = CGEvent(keyboardEventSource:source,virtualKey:CGKeyCode(code),keyDown:true),
              let up = CGEvent(keyboardEventSource:source,virtualKey:CGKeyCode(code),keyDown:false)
        else { throw Problem.permission }
        down.flags = flags; up.flags = flags
        if let text {
            text.withUnsafeBufferPointer { buffer in
                if let data = buffer.baseAddress {
                    down.keyboardSetUnicodeString(stringLength:buffer.count,unicodeString:data)
                    up.keyboardSetUnicodeString(stringLength:buffer.count,unicodeString:data)
                }
            }
        }
        try check(target)
        guard !held else { throw Problem.mods }
        // No global key posting or modifier-down sequence. Pair both events to
        // the captured PID even if a shortcut itself opens a different app.
        down.postToPid(target.pid)
        up.postToPid(target.pid)
    }
    static func send(_ chord: Chord, to target: Target) throws {
        try pair(chord.code,flags:.orbit(chord.bits),target:target)
    }
    static func text(_ string: String, to target: Target) async throws {
        var buffer: [UInt16] = []
        for scalar in string.unicodeScalars {
            if buffer.count + scalar.utf16.count > 16 {
                try pair(0,flags:[],text:buffer,target:target)
                try await Task.sleep(nanoseconds:12_000_000)
                buffer.removeAll(keepingCapacity:true)
            }
            buffer.append(contentsOf:scalar.utf16)
        }
        if !buffer.isEmpty { try pair(0,flags:[],text:buffer,target:target) }
    }

    static func localURL(_ step: Step) throws -> URL {
        let url = URL(fileURLWithPath:step.value).standardizedFileURL.resolvingSymlinksInPath()
        let metadata = try url.resourceValues(forKeys:[.isRegularFileKey,.isDirectoryKey,.isPackageKey,.isApplicationKey,.isExecutableKey,.volumeIsLocalKey,.isAliasFileKey])
        guard metadata.volumeIsLocal == true, metadata.isAliasFile != true else { throw Problem.path }
        if step.type == .app {
            guard url.pathExtension.lowercased() == "app", metadata.isApplication == true else { throw Problem.path }
        } else if metadata.isDirectory == true {
            guard metadata.isPackage != true, metadata.isApplication != true else { throw Problem.path }
        } else {
            let documents = "txt md rtf pdf csv tsv json xml log yaml yml ini toml doc docx xls xlsx ppt pptx odt ods odp epub jpg jpeg png gif webp bmp tiff tif heic avif wav mp3 aac m4a flac ogg mp4 m4v mov avi mkv webm".split(separator:" ")
            guard metadata.isRegularFile == true, metadata.isExecutable != true,
                  documents.contains(Substring(url.pathExtension.lowercased())) else { throw Problem.path }
        }
        return url
    }

    static func waitForModifiers(_ target: Target) async throws {
        try check(target)
        for _ in 0..<50 {
            if !held { break }
            try await Task.sleep(nanoseconds:20_000_000)
            try check(target)
        }
        guard !held else { throw Problem.mods }
    }

    static func run(_ plan: Plan, target: Target, pauseFullscreen:Bool = false) async throws {
        guard plan.prompt?.dynamic != true else {throw Problem.unsupported}
        try plan.validateTarget(target.bundle)
        for step in plan.steps {
            try step.validate()
            if [.file,.app].contains(step.type) { _ = try localURL(step) }
        }
        try await waitForModifiers(target)
        let needsEditor=plan.steps.contains{$0.type == .prompt || ($0.type == .chat && $0.value=="skill")}
        let editor = needsEditor ? try ProtectedComposer(target: target) : nil
        for (i,step) in plan.steps.enumerated() {
            if i > 0 && step.type != .delay && plan.steps[i-1].type != .delay {
                try await Task.sleep(nanoseconds:180_000_000)
            }
            try check(target)
            guard !held else { throw Problem.mods }
            if pauseFullscreen && target.nativeFullscreen { throw Problem.target }
            switch step.type {
            case .delay:
                guard let ms = UInt64(step.value) else { throw Problem.invalid }
                try await Task.sleep(nanoseconds:ms*1_000_000)
            case .key:
                try send(Chord(step.value),to:target)
            case .builtin:
                guard let action = Catalog.byID[step.value] else { throw Problem.unsupported }
                try send(action.chord(target.bundle),to:target)
            case .text: try await text(step.value,to:target)
            case .chat:
                if step.value=="skill",let editor {try await editor.insert("$");break}
                guard let command=ChatCommand.byID[step.value] else { throw Problem.unsupported }
                try await ChatActions.perform(command, target:target)
            case .prompt:
                guard let item=plan.prompt, item.id==step.value else {throw Problem.missing}
                guard let editor else {throw Problem.target}
                try await editor.insert(item.text)
            case .file,.app,.url:
                let url: URL
                if step.type == .url {
                    guard let parsed = URL(string:step.value) else { throw Problem.invalid }
                    url = parsed
                } else { url = try localURL(step) }
                try check(target)
                guard NSWorkspace.shared.open(url) else { throw Problem.path }
            }
        }
    }
}

// Window changes inside the same application do not generate a workspace
// activation. Observe them for the lifetime of one gesture/run only. Some apps
// do not expose AX notifications, so the runtime also compares the AX object.
@MainActor
final class FocusWatch {
    private var observer: AXObserver?
    private var app: AXUIElement?
    private var changed: (() -> Void)?
    func follow(_ target: Target, changed: @escaping () -> Void) {
        guard observer == nil, target.pid > 0, target.confirmed else { return }
        var token: AXObserver?
        let result = AXObserverCreate(target.pid, { _,_,_,ref in
            guard let ref else { return }
            let watch = Unmanaged<FocusWatch>.fromOpaque(ref).takeUnretainedValue()
            MainActor.assumeIsolated { watch.changed?() }
        },&token)
        guard result == .success,let token else { return }
        let application = AXUIElementCreateApplication(target.pid)
        AXUIElementSetMessagingTimeout(application,0.055)
        guard AXObserverAddNotification(token,application,kAXFocusedWindowChangedNotification as CFString,
                                         Unmanaged.passUnretained(self).toOpaque()) == .success else { return }
        self.changed = changed
        observer = token; app = application
        CFRunLoopAddSource(CFRunLoopGetMain(),AXObserverGetRunLoopSource(token),.commonModes)
    }
    func stop() {
        changed = nil
        if let observer,let app {
            CFRunLoopRemoveSource(CFRunLoopGetMain(),AXObserverGetRunLoopSource(observer),.commonModes)
            AXObserverRemoveNotification(observer,app,kAXFocusedWindowChangedNotification as CFString)
        }
        observer = nil; app = nil
    }
}
