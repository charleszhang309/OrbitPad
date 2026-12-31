import AppKit
import ApplicationServices

/// No global mouse synthesis. Only replay a matched pair to the original PID
/// after verifying the focused window and hit-tested accessibility element.
/// Unsupported elements, desktop, delayed events and drags fail closed.
@MainActor
struct MouseReplay {
    static let marker: Int64 = 0x4F50434C49434B
    let press: ShortClick
    private let down: CGEvent
    private let element: AXUIElement
    private let target: Target

    private static func hit(_ point: CGPoint, in target: Target) -> AXUIElement? {
        guard let window = target.window, target.hasWindow, target.actionable else { return nil }
        let system = AXUIElementCreateSystemWide()
        guard AXUIElementSetMessagingTimeout(system,0.04) == .success else { return nil }
        // A timeout set on the system-wide element is process-wide.
        defer { AXUIElementSetMessagingTimeout(system,0) }
        var hit: AXUIElement?
        guard AXUIElementCopyElementAtPosition(system,Float(point.x),Float(point.y),&hit) == .success,
              let hit else { return nil }
        AXUIElementSetMessagingTimeout(hit,0.04)
        var pid: pid_t = 0
        var owner: CFTypeRef?
        guard AXUIElementGetPid(hit,&pid) == .success, pid == target.pid,
              AXUIElementCopyAttributeValue(hit,kAXWindowAttribute as CFString,&owner) == .success,
              let owner, CFEqual(owner,window) else { return nil }
        return hit
    }

    init?(_ event: CGEvent, button: Int, target: Target) {
        guard event.type == .otherMouseDown, (2...4).contains(button),
              event.flags.orbitBits == 0, event.getIntegerValueField(.mouseEventClickState) == 1,
              let copy = event.copy(), let element = Self.hit(event.location,in:target) else { return nil }
        self.target = target
        self.element = element
        down = copy
        press = ShortClick(button:button,number:event.getIntegerValueField(.mouseEventNumber),
                           point:event.location,start:Double(event.timestamp)/1e9)
    }

    func finish(_ event: CGEvent, button: Int, holdMS: Int) {
        guard event.type == .otherMouseUp,
              let up = event.copy(), target.isCurrent(),
              let current = Self.hit(event.location,in:target), CFEqual(current,element),
              let pointer = CGEvent(source:nil)?.location, press.near(pointer),
              hypot(pointer.x-event.location.x,pointer.y-event.location.y) < 0.5,
              press.accepts(button:button,number:event.getIntegerValueField(.mouseEventNumber),
                            position:event.location,mods:event.flags.orbitBits,
                            end:Double(event.timestamp)/1e9,now:ProcessInfo.processInfo.systemUptime,holdMS:holdMS),
              NSWorkspace.shared.frontmostApplication?.processIdentifier == target.pid,
              !Output.held, CGPreflightPostEventAccess() else { return }
        for copy in [down,up] {
            copy.setIntegerValueField(.eventSourceUserData,value:Self.marker)
            copy.postToPid(target.pid)
        }
    }
}
