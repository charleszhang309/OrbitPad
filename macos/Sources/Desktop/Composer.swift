import AppKit
import ApplicationServices

/// Pins an explicit, already focused ChatGPT composer. There is no UI tree search or focus
/// transfer. When an app does not expose a safe insertion API, no keystrokes are substituted.
@MainActor
struct ProtectedComposer {
    private let target: Target
    private let application: AXUIElement
    private let editor: AXUIElement
    private static let unavailable = Problem(
        "无法确认可安全插入的空白输入框。请点入 ChatGPT 对话输入框。",
        "Cannot verify a safe, empty composer. Focus the ChatGPT message field.")
    private static let existing = Problem("已有草稿，已保留原内容。","Existing draft left untouched.")
    private static let uncertain = Problem(
        "请手动核对草稿。未发送，也不会自动重试。",
        "Check the draft manually. Nothing was sent and there will be no retry.")

    private static func read(_ element: AXUIElement, _ key: String) -> CFTypeRef? {
        var raw: CFTypeRef?
        guard AXUIElementCopyAttributeValue(element, key as CFString, &raw) == .success else { return nil }
        return raw
    }

    private static func focus(_ application: AXUIElement, pid: pid_t) throws -> AXUIElement {
        guard let raw = read(application, kAXFocusedUIElementAttribute),
              CFGetTypeID(raw) == AXUIElementGetTypeID() else { throw unavailable }
        let element = raw as! AXUIElement
        var owner: pid_t = 0
        guard AXUIElementGetPid(element, &owner) == .success, owner == pid,
              AXUIElementSetMessagingTimeout(element, 0.055) == .success else { throw unavailable }
        return element
    }

    init(target: Target) throws {
        guard target.bundle == ComposerPolicy.bundle, target.hasWindow,
              target.actionable, target.isCurrent() else { throw Problem.target }
        guard AXIsProcessTrusted() else { throw Problem.permission }
        self.target = target
        application = AXUIElementCreateApplication(target.pid)
        guard AXUIElementSetMessagingTimeout(application, 0.055) == .success else { throw Self.unavailable }
        editor = try Self.focus(application, pid: target.pid)
        try check()
    }

    private static func caret(_ raw: AnyObject) -> NSRange? {
        guard CFGetTypeID(raw) == AXValueGetTypeID() else { return nil }
        let value = raw as! AXValue
        var span = CFRange()
        guard AXValueGetType(value) == .cfRange, AXValueGetValue(value, .cfRange, &span),
              span.location >= 0, span.length >= 0 else { return nil }
        return NSRange(location: span.location, length: span.length)
    }

    /// Check a batch of editor metadata immediately before capture and again before insertion.
    func check() throws {
        try Task.checkCancellation()
        guard AXIsProcessTrusted() else { throw Problem.permission }
        guard target.isCurrent(), let window = target.window else { throw Problem.target }
        let identity = Self.read(editor, kAXIdentifierAttribute) as? String
        let placeholder = Self.read(editor, kAXPlaceholderValueAttribute) as? String
        let identified = ComposerPolicy.identifiesEditor(identifier: identity, placeholder: placeholder)
        var writable: DarwinBoolean = false
        let settable = AXUIElementIsAttributeSettable(editor, kAXSelectedTextAttribute as CFString,
                                                      &writable) == .success && writable.boolValue
        let keys = [kAXRoleAttribute, kAXWindowAttribute, kAXFocusedAttribute, kAXEnabledAttribute,
                    kAXSelectedTextRangeAttribute, kAXNumberOfCharactersAttribute]
        var fields: CFArray?
        // Read selection and count last. Do not make another round trip to the target between
        // this snapshot and the write. Accessibility offers no cross-process transaction.
        guard CFEqual(try Self.focus(application, pid: target.pid), editor),
              target.isCurrent() else { throw Problem.target }
        guard AXUIElementCopyMultipleAttributeValues(editor, keys as CFArray, .stopOnError, &fields) == .success,
              let values = fields as? [AnyObject], values.count == keys.count,
              values[0] as? String == kAXTextAreaRole,
              CFGetTypeID(values[1]) == AXUIElementGetTypeID(),
              CFGetTypeID(values[2]) == CFBooleanGetTypeID(), CFGetTypeID(values[3]) == CFBooleanGetTypeID(),
              CFGetTypeID(values[5]) == CFNumberGetTypeID() else { throw Self.unavailable }
        let result = ComposerPolicy.decide(bundleID: target.bundle, currentWindow: CFEqual(values[1], window),
            focused: values[2] as? Bool == true, identified: identified,
            enabled: values[3] as? Bool == true, writable: settable,
            count: values[5] as? Int, caret: Self.caret(values[4]))
        switch result {
        case .allowed: return
        case .existingDraft: throw Self.existing
        case .uncertain: throw Self.unavailable
        }
    }

    func insert(_ text: String) throws {
        guard ComposerPolicy.validPayload(text) else { throw Problem.invalid }
        try check()
        try Task.checkCancellation()
        // Never set AXValue, change the selection, press Return, or alter the clipboard. Writing
        // AXSelectedText is permitted only when the provider explicitly offers this capability.
        guard AXUIElementSetAttributeValue(editor, kAXSelectedTextAttribute as CFString,
                                           text as CFString) == .success,
              target.isCurrent(), let count = Self.read(editor, kAXNumberOfCharactersAttribute) as? Int,
              count == text.utf16.count || count == text.count else { throw Self.uncertain }
    }

    static func insert(_ text: String, into target: Target) throws {
        try ProtectedComposer(target: target).insert(text)
    }
}
