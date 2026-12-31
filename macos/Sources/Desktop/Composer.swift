import AppKit
import ApplicationServices

/// Pins an explicit, already focused ChatGPT composer. There is no UI tree search or focus
/// transfer. Decide the write mechanism before posting anything. No automatic retries.
@MainActor
struct ProtectedComposer {
    private let target: Target
    private let application: AXUIElement
    private let editor: AXUIElement
    private static let unavailable = Problem(
        "请点入 ChatGPT 或 Codex 的可编辑输入框。",
        "Focus an editable field in ChatGPT or Codex.")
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

    func check() throws { _ = try snapshot() }

    private func snapshot() throws -> (selection: NSRange, point: Int) {
        try Task.checkCancellation()
        guard AXIsProcessTrusted() else { throw Problem.permission }
        guard target.isCurrent(), let window = target.window else { throw Problem.target }
        var writable: DarwinBoolean = false
        let settable = AXUIElementIsAttributeSettable(editor, kAXSelectedTextAttribute as CFString,
                                                      &writable) == .success && writable.boolValue
        let keys = [kAXRoleAttribute, kAXWindowAttribute, kAXFocusedAttribute, kAXEnabledAttribute,
                    kAXSelectedTextRangeAttribute, kAXSubroleAttribute]
        var fields: CFArray?
        guard AXUIElementCopyMultipleAttributeValues(editor, keys as CFArray, [], &fields) == .success,
              let values = fields as? [AnyObject], values.count == keys.count,
              CFGetTypeID(values[1]) == AXUIElementGetTypeID(), CFEqual(values[1], window),
              let range = Self.caret(values[4]),
              let point = ComposerPolicy.insertionPoint(role: values[0] as? String,
                  secure: values[5] as? String == kAXSecureTextFieldSubrole,
                  focused: values[2] as? Bool == true, enabled: values[3] as? Bool == true,
                  writable: settable, selection: range) else { throw Self.unavailable }
        guard CFEqual(try Self.focus(application, pid: target.pid), editor),
              target.isCurrent() else { throw Problem.target }
        return (range, point)
    }

    func insert(_ text: String) async throws {
        guard ComposerPolicy.validPayload(text) else { throw Problem.invalid }
        try Output.check(target)
        guard !Output.held else { throw Problem.mods }
        let (range, point) = try snapshot()
        guard text.utf16.count < NSNotFound - point else { throw Problem.invalid }
        if range.length > 0 {
            // Collapse the selection without deleting the selected text.
            var end = CFRange(location: point, length: 0)
            guard let value = AXValueCreate(.cfRange, &end),
                  AXUIElementSetAttributeValue(editor, kAXSelectedTextRangeAttribute as CFString,
                                               value) == .success else { throw Self.unavailable }
        }
        guard try snapshot().selection == NSRange(location: point, length: 0) else { throw Self.unavailable }
        if ComposerPolicy.singleEvent(text) {
            // Chromium may ignore AXSelectedText. Post one literal event pair.
            try Output.pair(0, flags: [], text: Array(text.utf16), target: target)
        } else {
            // Never simulate Return or Tab.
            guard AXUIElementSetAttributeValue(editor, kAXSelectedTextAttribute as CFString,
                                               text as CFString) == .success else { throw Self.uncertain }
        }
        let expected = NSRange(location: point + text.utf16.count, length: 0)
        for _ in 0..<12 {
            try await Task.sleep(nanoseconds: 40_000_000)
            guard target.isCurrent(), let current = try? Self.focus(application, pid: target.pid),
                  CFEqual(current, editor) else { throw Self.uncertain }
            if let raw = Self.read(editor, kAXSelectedTextRangeAttribute),
               Self.caret(raw) == expected { return }
        }
        throw Self.uncertain
    }

    static func insert(_ text: String, into target: Target) async throws {
        try await ProtectedComposer(target: target).insert(text)
    }
}
