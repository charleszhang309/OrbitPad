import Foundation

func probeChecks() throws {
    // Synthetic AX focus paths. No application access or privacy prompt.
    func area(_ roles: [String], strict: Bool = true, editable: Int? = nil) -> Int? {
        ContextProbe.webArea(from: 0, pageOnly: strict, isWindow: { roles[$0] == "AXWindow" },
            role: { roles[$0] }, readOnly: { $0 != editable },
            parent: { $0 + 1 < roles.count ? $0 + 1 : nil })
    }
    let page = ["AXWebArea", "AXScrollArea", "AXGroup", "AXWindow"]
    precondition(area(page) == 0)
    precondition(area(["AXLink"] + page) == nil)
    precondition(area(["AXVideo"] + page) == 1)
    precondition(area(["AXButton"] + page) == nil)
    precondition(area(["AXTextField", "AXToolbar", "AXWindow"], strict: false) == nil)
    precondition(area(["AXTextArea"] + page, strict: false) == 1)
    precondition(area(["AXWebArea"] + page, strict: false) == nil)
    precondition(area(["AXWebArea", "AXGroup"]) == nil)
    precondition(area(page, editable: 0) == nil)
    precondition(area(["AXStaticText", "AXGroup"] + page, editable: 1) == nil)
    for role in ["AXTextArea", "AXTextField", "AXComboBox", "AXUnknown", "AXSearchField"] {
        precondition(area([role] + page) == nil)
    }
    precondition(ContextProbe.host("https://github.com/test?x=1#fragment") == "github.com")
    precondition(ContextProbe.host("https://chatgpt.com/") == "chatgpt.com")
    precondition(ContextProbe.host("file:///tmp/github.com").isEmpty)
    precondition(ContextProbe.host("github.com").isEmpty)
    precondition(ContextProbe.safeTitle("https://example.com/?x=1 — Browser").isEmpty)
    precondition(ContextProbe.safeTitle("example.com/path?query").isEmpty)
    precondition(ContextProbe.safeTitle("Project — Browser") == "Project — Browser")
    precondition(ContextProbe.read(pid: 0, title: true, site: true, pageOnly: false, timeout: 0) == nil)
}
