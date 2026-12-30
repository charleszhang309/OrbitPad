import AppKit
import Carbon.HIToolbox

// Every tap is scheduled on the main run loop. Never block it on a hold, a macro,
// disk access or a nested UI. A disabled tap drains all pending gesture state.
@MainActor
final class EventTap {
    var filter: ((CGEventType,CGEvent) -> Bool)?
    var disabled: (() -> Void)?
    private var port: CFMachPort?
    private var source: CFRunLoopSource?
    var active: Bool { port.map { CGEvent.tapIsEnabled(tap:$0) } ?? false }

    func start(_ types: [CGEventType]) -> Bool {
        if active { return true }
        stop()
        let mask = types.reduce(CGEventMask(0)) { $0 | (CGEventMask(1) << $1.rawValue) }
        guard let tap = CGEvent.tapCreate(tap:.cgSessionEventTap,place:.headInsertEventTap,options:.defaultTap,
          eventsOfInterest:mask,callback: { _, type, event, info in
            guard let info else { return .passUnretained(event) }
            let owner = Unmanaged<EventTap>.fromOpaque(info).takeUnretainedValue()
            let consumed: Bool = MainActor.assumeIsolated {
                if type == .tapDisabledByTimeout || type == .tapDisabledByUserInput {
                    owner.disabled?()
                    return false
                }
                return owner.filter?(type,event) ?? false
            }
            return consumed ? nil : .passUnretained(event)
          },userInfo:Unmanaged.passUnretained(self).toOpaque()),
          let src = CFMachPortCreateRunLoopSource(kCFAllocatorDefault,tap,0) else { return false }
        port = tap; source = src
        CFRunLoopAddSource(CFRunLoopGetMain(),src,.commonModes)
        CGEvent.tapEnable(tap:tap,enable:true)
        return active
    }
    func stop() {
        if let port {
            CGEvent.tapEnable(tap:port,enable:false)
            if let source { CFRunLoopRemoveSource(CFRunLoopGetMain(),source,.commonModes) }
            CFMachPortInvalidate(port)
        }
        source = nil; port = nil
    }
}

// Use Carbon registrations for individual shortcuts. A separate ID is used for
// hold-to-dictate only while ChatGPT is active. Never capture a whole layout.
@MainActor
final class Launcher {
    private var handle: EventHotKeyRef?
    private var handler: EventHandlerRef?
    var invoke: (() -> Void)?
    var released: (() -> Void)?
    private var down=false
    private var identifier:UInt32=0
    private static let signature: UInt32 = 0x4f524254
    var active: Bool { handle != nil }
    func start(_ chord:Chord?=nil,id:UInt32=1) -> Bool {
        if active { return true }
        identifier=id
        if handler == nil {
            var spec = [kEventHotKeyPressed,kEventHotKeyReleased].map {
                EventTypeSpec(eventClass:OSType(kEventClassKeyboard),eventKind:UInt32($0))
            }
            let result = InstallEventHandler(GetApplicationEventTarget(), { _, event, data -> OSStatus in
                guard let data, let event else { return OSStatus(eventNotHandledErr) }
                var id = EventHotKeyID()
                let status = GetEventParameter(event,EventParamName(kEventParamDirectObject),
                    EventParamType(typeEventHotKeyID),nil,MemoryLayout<EventHotKeyID>.size,nil,&id)
                guard status == noErr, id.signature == 0x4f524254 else { return OSStatus(eventNotHandledErr) }
                let hotKey = Unmanaged<Launcher>.fromOpaque(data).takeUnretainedValue()
                let pressed=GetEventKind(event)==UInt32(kEventHotKeyPressed)
                return MainActor.assumeIsolated {
                    guard hotKey.identifier == id.id else {return OSStatus(eventNotHandledErr)}
                    if hotKey.down != pressed {
                        hotKey.down=pressed
                        if pressed {hotKey.invoke?()} else {hotKey.released?()}
                    }
                    return noErr
                }
            },2,&spec,Unmanaged.passUnretained(self).toOpaque(),&handler)
            guard result == noErr else { return false }
        }
        let key = EventHotKeyID(signature:Self.signature,id:id)
        let bits=chord?.bits ?? 5
        let flags=[(1,controlKey),(2,shiftKey),(4,optionKey),(8,cmdKey)].reduce(0){$0 | ((bits & $1.0) != 0 ? $1.1:0)}
        let code=UInt32(chord?.code ?? kVK_Space)
        let registered=RegisterEventHotKey(code,UInt32(flags),key,GetApplicationEventTarget(),
                                           OptionBits(kEventHotKeyExclusive),&handle)==noErr
        if !registered {stop()}
        return registered
    }
    func stop() {
        if let handle { UnregisterEventHotKey(handle) }
        if let handler { RemoveEventHandler(handler) }
        handle = nil; handler = nil; down=false
    }
}

extension CGEvent {
    @MainActor var appKitPoint: CGPoint {
        CGPoint(x:location.x, y:(NSScreen.screens.first?.frame.maxY ?? 0)-location.y)
    }
    var orbitScroll: (Trigger,Double,Bool)? {
        let precise = getIntegerValueField(.scrollWheelEventIsContinuous) != 0
        let v = getDoubleValueField(precise ? .scrollWheelEventPointDeltaAxis1 : .scrollWheelEventDeltaAxis1)
        let h = getDoubleValueField(precise ? .scrollWheelEventPointDeltaAxis2 : .scrollWheelEventDeltaAxis2)
        guard v != 0 || h != 0 else { return nil }
        if abs(h) > abs(v) { return (h > 0 ? .tiltLeft : .tiltRight,h,precise) }
        return (v > 0 ? .up : .down,v,precise)
    }
}
