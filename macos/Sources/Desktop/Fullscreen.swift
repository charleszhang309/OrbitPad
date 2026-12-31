import AppKit
import ApplicationServices

extension Target {
    var nativeFullscreen: Bool {
        guard hasWindow, let window else { return false }
        AXUIElementSetMessagingTimeout(window,0.05)
        var value: CFTypeRef?
        return AXUIElementCopyAttributeValue(window,"AXFullScreen" as CFString,&value) == .success && value as? Bool == true
    }
}
