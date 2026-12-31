import AppKit
import ApplicationServices

// Treat the front app's menu as a capability check, never as a view detector.
// Do not visit Window, History, open-recent lists, submenus, chat or editor content.
enum ChatActions {
    static let missing = Problem("当前菜单没有对应的可用命令。可在圆盘设计中更换或清空此动作。",
                                 "No matching enabled command in this menu. Reassign or clear this slot in Wheel Designer.")
    private static let sections:Set<String> = [
        "File","Edit","View","Go","Chat","Navigation","Navigate","Conversation","Tools","Tab",
        "文件","编辑","显示","视图","前往","对话","聊天","导航","工具","标签页"
    ]
    private static func value(_ element:AXUIElement, _ key:String) -> CFTypeRef? {
        AXUIElementSetMessagingTimeout(element,0.045)
        var result:CFTypeRef?
        guard AXUIElementCopyAttributeValue(element,key as CFString,&result) == .success else {return nil}
        return result
    }
    private static func children(_ node:AXUIElement, limit:Int) -> [AXUIElement] {
        AXUIElementSetMessagingTimeout(node,0.045)
        var count:CFIndex=0
        let key=kAXChildrenAttribute as CFString
        var result:CFArray?
        guard AXUIElementGetAttributeValueCount(node,key,&count) == .success, count>0, count<=limit,
              AXUIElementCopyAttributeValues(node,key,0,count,&result) == .success,
              let values=result as? [AnyObject],values.allSatisfy({CFGetTypeID($0)==AXUIElementGetTypeID()}) else {return []}
        return values.map { $0 as! AXUIElement }
    }
    private static func matches(_ node:AXUIElement,_ command:ChatCommand,_ chord:Chord) -> Bool {
        guard let flags=value(node,kAXMenuItemCmdModifiersAttribute) as? Int, (0...15).contains(flags) else { return false }
        let mask=(flags & 1) * 2 + (flags & 2) * 2 + (flags & 4) / 4 + (flags & 8 == 0 ? 8:0)
        guard mask == chord.bits else {return false}
        let key=value(node,kAXMenuItemCmdVirtualKeyAttribute) as? Int
        if let key {
            guard key==chord.code else {return false}
        } else {
            guard let char=value(node,kAXMenuItemCmdCharAttribute) as? String,
                  char.uppercased() == Chord.names[chord.code] else {return false}
        }
        guard value(node,kAXEnabledAttribute) as? Bool == true,
              value(node,kAXRoleAttribute) as? String == kAXMenuItemRole,
              let text=value(node,kAXTitleAttribute) as? String else {return false}
        let title=text.trimmingCharacters(in:CharacterSet(charactersIn:" .…"))
        return ([command.zh,command.en]+command.aliases).contains{title.caseInsensitiveCompare($0) == .orderedSame}
    }
    private static func find(_ command:ChatCommand,_ chord:Chord,pid:pid_t) throws -> AXUIElement {
        let deadline=ProcessInfo.processInfo.systemUptime+0.6
        let app=AXUIElementCreateApplication(pid)
        AXUIElementSetMessagingTimeout(app,0.06)
        guard let menu=value(app,kAXMenuBarAttribute),CFGetTypeID(menu)==AXUIElementGetTypeID() else {throw missing}
        var match:AXUIElement?
        for header in children(menu as! AXUIElement,limit:32) {
            guard ProcessInfo.processInfo.systemUptime<deadline else {throw missing}
            guard let name=value(header,kAXTitleAttribute) as? String,sections.contains(name),
                  let group=children(header,limit:1).first else { continue }
            for entry in children(group,limit:128) {
                guard ProcessInfo.processInfo.systemUptime<deadline else {throw missing}
                if matches(entry,command,chord) {
                    guard match == nil else {throw missing}
                    match=entry
                }
            }
        }
        guard let match else {throw missing}
        return match
    }

    @MainActor static func perform(_ command:ChatCommand,target:Target) async throws {
        guard target.bundle == ChatCommand.bundle, target.hasWindow, !command.disabled else {throw Problem.unsupported}
        try Output.check(target)
        switch command.id {
        case "skill":
            try await ProtectedComposer.insert("$",into:target)
        case "capture":
            // Explicitly user-driven region selection. OrbitPad never receives screenshot data.
            let utility=URL(fileURLWithPath:"/System/Applications/Utilities/Screenshot.app")
            guard NSWorkspace.shared.open(utility) else {throw Problem.unsupported}
        default:
            let chord=try Chord(command.shortcut)
            if command.verified {
                try Output.send(chord,to:target)
                return
            }
            let pid=target.pid
            let app=AXUIElementCreateApplication(pid)
            guard let focused=value(app,kAXFocusedUIElementAttribute),CFGetTypeID(focused)==AXUIElementGetTypeID() else {throw Problem.target}
            let entry=try await Task.detached(priority:.userInitiated) {
                try find(command,chord,pid:pid)
            }.value
            try Output.check(target)
            guard !Output.held, matches(entry,command,chord) else {throw missing}
            try Output.check(target)
            guard let current=value(app,kAXFocusedUIElementAttribute),CFEqual(current,focused),!Output.held else {throw Problem.target}
            guard AXUIElementPerformAction(entry,kAXPressAction as CFString) == .success else {throw missing}
        }
    }
}
