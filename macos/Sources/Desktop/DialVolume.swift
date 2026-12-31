import Foundation
import CoreAudio
import AudioToolbox

/// Use Core Audio's virtual main control so the device retains its channel
/// balance. Never substitute a guessed volume or force an output to unmute.
struct DialVolume: Equatable {
    let device: AudioObjectID
    let level: Float32
    let muted: Bool?
    let writable: Bool
    var percent: Int { Int((level * 100).rounded()) }

    static let unavailable = Problem("当前输出设备无法调节音量。","Volume control is unavailable on this output.")
    static let changed = Problem("音频输出已切换，请重新选择调节器。","Audio output changed. Select the adjuster again.")

    private static func address(_ selector: AudioObjectPropertySelector,
                                _ scope: AudioObjectPropertyScope = kAudioDevicePropertyScopeOutput) -> AudioObjectPropertyAddress {
        AudioObjectPropertyAddress(mSelector:selector,mScope:scope,mElement:kAudioObjectPropertyElementMain)
    }

    private static func read(_ object: AudioObjectID, _ property: AudioObjectPropertyAddress) -> UInt32? {
        var key = property
        var bytes = UInt32(MemoryLayout<UInt32>.size)
        var result: UInt32 = 0
        guard AudioObjectHasProperty(object,&key),
              AudioObjectGetPropertyData(object,&key,0,nil,&bytes,&result) == noErr,
              bytes == MemoryLayout<UInt32>.size else { return nil }
        return result
    }
    private static var output: AudioObjectID? {
        read(AudioObjectID(kAudioObjectSystemObject),
             address(kAudioHardwarePropertyDefaultOutputDevice,kAudioObjectPropertyScopeGlobal))
    }
    static func current() -> DialVolume? {
        var key = address(kAudioHardwareServiceDeviceProperty_VirtualMainVolume)
        guard let id = output, id != kAudioObjectUnknown,
              let bits = read(id,key) else { return nil }
        let scalar = Float32(bitPattern:bits)
        guard scalar.isFinite, (0...1).contains(scalar) else { return nil }
        let mute = read(id,address(kAudioDevicePropertyMute))
        var flag: DarwinBoolean = false
        let writable = AudioObjectIsPropertySettable(id,&key,&flag) == noErr && flag.boolValue
        return DialVolume(device:id,level:scalar,muted:mute.map { $0 != 0 },writable:writable)
    }
    func adjust(_ sign: Int) throws {
        guard writable else { throw Self.unavailable }
        var key = Self.address(kAudioHardwareServiceDeviceProperty_VirtualMainVolume)
        var next = max(0,min(1,level + Float32(sign) / 32))
        guard Self.output == device else { throw Self.changed }
        guard AudioObjectSetPropertyData(device,&key,0,nil,UInt32(MemoryLayout<Float32>.size),&next) == noErr
        else { throw Self.unavailable }
    }
}
