import AppKit
import ApplicationServices

/// Office overloads Cmd+= and Cmd+- with formatting and cell edits. Accept only
/// explicit zoom buttons/sliders in its window chrome, never fire those keys.
enum DialZoom {
    static let keyboard: Set<String> = [
        Apps.chrome, Apps.safari, "com.microsoft.edgemac", "org.mozilla.firefox",
        "com.brave.Browser", "com.microsoft.VSCode", "com.microsoft.VSCodeInsiders",
        "com.todesktop.230313mzl4w4u92", "com.apple.Preview"
    ]
    static let office: Set<String> = ["com.microsoft.Word","com.microsoft.Excel","com.microsoft.Powerpoint"]
    static let missing = Problem("此窗口没有可用的缩放控件。","No accessible zoom control in this window.")
    struct Control {
        let node: AXUIElement
        let action: String
    }

    private static func value(_ node: AXUIElement, _ attribute: String) -> CFTypeRef? {
        AXUIElementSetMessagingTimeout(node,0.03)
        var result: CFTypeRef?
        guard AXUIElementCopyAttributeValue(node,attribute as CFString,&result) == .success else {return nil}
        return result
    }

    /// Inspect only control labels. Do not descend into text, document,
    /// spreadsheet or web content. This bounded lookup runs off the event tap.
    static func find(in window: AXUIElement, sign: Int) -> Control? {
        let end = ProcessInfo.processInfo.systemUptime + 0.20
        let names = sign > 0 ? ["zoom in","放大","增大显示比例"] : ["zoom out","缩小","减小显示比例"]
        var queue = [(window,0)]
        var cursor = 0
        while cursor < queue.count, cursor < 160 {
            let (parent,depth) = queue[cursor]
            cursor += 1
            var raw: CFArray?
            AXUIElementSetMessagingTimeout(parent,0.03)
            guard AXUIElementCopyAttributeValues(parent,kAXChildrenAttribute as CFString,0,60,&raw) == .success,
                  let children = raw as? [AnyObject] else { continue }
            for child in children.reversed() where CFGetTypeID(child) == AXUIElementGetTypeID() {
                guard ProcessInfo.processInfo.systemUptime < end else {return nil}
                let node = child as! AXUIElement
                guard let role = value(node,kAXRoleAttribute) as? String else { continue }
                if depth < 4, ["AXGroup","AXSplitGroup","AXToolbar","AXStatusBar"].contains(role) {
                    queue.append((node,depth+1))
                }
                guard role == kAXButtonRole || role == kAXSliderRole else { continue }
                for attribute in [kAXDescriptionAttribute,kAXTitleAttribute,kAXHelpAttribute] {
                    guard let title = (value(node,attribute) as? String)?.lowercased() else { continue }
                    if role == kAXButtonRole && names.contains(title) { return Control(node:node,action:kAXPressAction) }
                    if role == kAXSliderRole && ["zoom","zoom slider","缩放","显示比例","缩放滑块"].contains(title) {
                        return Control(node:node,action:sign > 0 ? kAXIncrementAction : kAXDecrementAction)
                    }
                }
            }
        }
        return nil
    }
}
