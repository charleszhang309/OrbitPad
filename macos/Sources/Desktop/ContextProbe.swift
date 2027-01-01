import AppKit
import ApplicationServices

struct WindowSample {
    let title: String
    let kind: String
    let host: String
    let window: AXUIElement
}

enum ContextProbe {
    // An unresponsive provider may occupy one worker. Never queue another query
    // behind it, or return an old tab's answer to a subsequent invocation.
    private static let available = DispatchSemaphore(value: 1)
    private final class ResultBox: @unchecked Sendable {
        let done = DispatchSemaphore(value: 0)
        var sample: WindowSample?
    }

    static func read(pid: pid_t, title: Bool, site: Bool, pageOnly: Bool, timeout: Double,
                     expected: AXUIElement? = nil) -> WindowSample? {
        guard pid > 0, pid != getpid(), timeout > 0, timeout.isFinite,
              available.wait(timeout: .now()) == .success else { return nil }
        let deadline = DispatchTime.now() + timeout
        let result = ResultBox()
        DispatchQueue.global(qos: .userInitiated).async {
            defer { available.signal(); result.done.signal() }
            result.sample = autoreleasepool {
                Query(deadline: deadline).sample(pid, title: title, site: site,
                                                 pageOnly: pageOnly, expected: expected)
            }
        }
        guard result.done.wait(timeout: deadline) == .success, DispatchTime.now() < deadline else { return nil }
        return result.sample
    }

    // Only a web area can supply a URL. Never use the URL of a focused link,
    // a text field's value, a window title, or another tab as a fallback.
    static func host(_ address: String) -> String {
        let prefix = address.prefix(8).lowercased()
        guard prefix.hasPrefix("https://") || prefix.hasPrefix("http://") else { return "" }
        return SiteHost.parse(address) ?? ""
    }

    static func safeTitle(_ text: String) -> String {
        // A page can use its URL as the window title.
        guard text.utf8.count <= 8192, !text.contains("://"),
              text.range(of: #"(?i)\b[\w.-]+\.[a-z]{2,}[/?#]"#, options: .regularExpression) == nil
        else { return "" }
        return text
    }

    // Walk only the focused element's parent chain, never page children.
    // Requiring exactly one web area rejects browser chrome and nested frames.
    static func webArea<Node>(from focus: Node, pageOnly: Bool, isWindow: (Node) -> Bool,
                              role: (Node) -> String?, readOnly: (Node) -> Bool,
                              parent: (Node) -> Node?) -> Node? {
        var node = focus
        var area: Node?
        for _ in 0..<48 {
            if isWindow(node) { return area }
            guard let kind = role(node), !kind.isEmpty else { return nil }
            if pageOnly && area == nil {
                switch kind {
                case "AXWebArea", "AXGroup", "AXImage", "AXStaticText",
                     "AXScrollArea", "AXList", "AXListItem", "AXHeading", "AXTable", "AXRow",
                     "AXCell", "AXVideo", "AXSection", "AXLandmark", "AXArticle":
                    guard readOnly(node) else { return nil }
                default: return nil
                }
            }
            if kind == "AXWebArea" {
                guard area == nil else { return nil }
                area = node
            }
            guard let next = parent(node) else { return nil }
            node = next
        }
        return nil
    }

    private struct Query {
        let deadline: DispatchTime
        func prepare(_ node: AXUIElement) -> Bool {
            DispatchTime.now() < deadline && AXUIElementSetMessagingTimeout(node, 0.045) == .success
        }

        func value(_ node: AXUIElement, _ key: String) -> CFTypeRef? {
            var raw: CFTypeRef?
            guard prepare(node),
                  AXUIElementCopyAttributeValue(node, key as CFString, &raw) == .success else { return nil }
            return raw
        }

        func element(_ node: AXUIElement, _ key: String) -> AXUIElement? {
            guard let raw = value(node, key), CFGetTypeID(raw) == AXUIElementGetTypeID() else { return nil }
            return (raw as! AXUIElement)
        }

        // Detect contenteditable, ARIA editors and writable controls without
        // retrieving either the value or the selection.
        func readOnly(_ node: AXUIElement) -> Bool {
            for key in ["AXEditableAncestor", "AXHighestEditableAncestor", "AXEditable", "AXARIARole"] {
                guard prepare(node) else { return false }
                var raw: CFTypeRef?
                switch AXUIElementCopyAttributeValue(node, key as CFString, &raw) {
                case .attributeUnsupported, .noValue: continue
                case .success:
                    if key == "AXEditable" && raw as? Bool == false { continue }
                    if key == "AXARIARole", let role = raw as? String,
                       !["textbox","searchbox","combobox","spinbutton"].contains(role.lowercased()) { continue }
                    return false
                default: return false
                }
            }
            guard prepare(node) else { return false }
            var confirmed = false
            for key in [kAXSelectedTextAttribute,kAXValueAttribute] {
                var writable: DarwinBoolean = false
                switch AXUIElementIsAttributeSettable(node, key as CFString, &writable) {
                case .attributeUnsupported: continue
                case .success:
                    if writable.boolValue { return false }
                    confirmed = true
                default: return false
                }
            }
            return confirmed
        }

        func domain(_ area: AXUIElement) -> String {
            guard let raw = value(area, kAXURLAttribute) else { return "" }
            if let address = raw as? String { return ContextProbe.host(address) }
            if let url = raw as? NSURL { return ContextProbe.host(url.absoluteString ?? "") }
            return ""
        }

        func currentHost(_ app: AXUIElement, _ window: AXUIElement, pageOnly: Bool) -> String {
            guard let focus = element(app, kAXFocusedUIElementAttribute),
                  let area = ContextProbe.webArea(from: focus, pageOnly: pageOnly,
                    isWindow: { CFEqual($0, window) },
                    role: { value($0, kAXRoleAttribute) as? String },
                    readOnly: readOnly, parent: { element($0, kAXParentAttribute) }) else { return "" }
            let host = domain(area)
            guard !host.isEmpty, let now = element(app, kAXFocusedUIElementAttribute),
                  CFEqual(now, focus), domain(area) == host else { return "" }
            return host
        }

        func sample(_ pid: pid_t, title: Bool, site: Bool, pageOnly: Bool,
                    expected: AXUIElement?) -> WindowSample? {
            guard AXIsProcessTrusted(), let process = NSRunningApplication(processIdentifier: pid),
                  process.isActive else { return nil }
            let app = AXUIElementCreateApplication(pid)
            guard value(app, kAXFrontmostAttribute) as? Bool == true,
                  let window = element(app, kAXFocusedWindowAttribute),
                  expected.map({ CFEqual(window, $0) }) ?? true else { return nil }
            let kind = (value(window, kAXSubroleAttribute) as? String)
                ?? (value(window, kAXRoleAttribute) as? String) ?? ""
            func windowTitle() -> String {
                ContextProbe.safeTitle(value(window, kAXTitleAttribute) as? String ?? "")
            }
            let name = title ? windowTitle() : ""
            let browser = site && SiteHost.browsers.contains(process.bundleIdentifier ?? "")
            let host = browser ? currentHost(app, window, pageOnly: pageOnly) : ""
            if browser && title && name != windowTitle() { return nil }
            guard let now = element(app, kAXFocusedWindowAttribute), CFEqual(now, window),
                  value(app, kAXFrontmostAttribute) as? Bool == true, process.isActive else { return nil }
            return WindowSample(title: name, kind: kind, host: host, window: window)
        }
    }
}
