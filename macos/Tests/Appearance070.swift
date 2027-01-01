import AppKit
import SwiftUI

// Compile with Sources/Core/*.swift and Sources/Desktop/WheelFace.swift.
// Only the optional --displays check presents a nonactivating panel.
@main
struct Appearance070 {
    @MainActor static func main() async throws {
        var p = Profile.fresh(language:.en)
        let original = try Portable.export(p,index:0)
        for compact in [true,false] {
            try p.importAppearance(["compact":compact])
            precondition(p.transparency == (compact ? 5 : 0))
        }
        for bad in [["finish":"other"] as [String:Any],["transparency":true],["transparency":1.5],
                    ["transparency":101],["transparency":-1],["reduce_motion":1],["opacity":0]] {
            var invalid = p
            do {
                try invalid.importAppearance(["theme":bad])
                try invalid.validate()
                fatalError("Invalid theme accepted")
            } catch {}
        }
        try p.importAppearance(["theme":["finish":"plum","opacity":65,"scale":125,"transparency":100,"reduce_motion":true] as [String:Any]])
        precondition(p.finish == .plum && p.transparency == 100 && !p.motionEnabled(systemReduced:false))
        p.resetFinish()
        precondition(p.finish == .midnight && p.transparency == 5 && !p.reduceMotion && p.scale == 125 && p.wheelOpacity == 65)
        precondition(p.motionEnabled(systemReduced:false) && !p.motionEnabled(systemReduced:true))
        p.animations = false
        precondition(!p.motionEnabled(systemReduced:false))
        for finish in WheelFinish.allCases {
            p.finish = finish
            let output = try Portable.export(p,index:0)
            precondition(output == original)
        }
        print("PASS themes, Windows defaults, validation, motion, reset and portable fields")
        var d = Draft(p)
        for n in 6...42 { d.change(group:"drag1") { $0.transparency = n } }
        d.change(group:"drag2") { $0.transparency = 100 }
        precondition(d.past.count == 2)
        d.undo()
        precondition(d.value.transparency == 42)
        d.undo()
        precondition(d.value == p)
        d.redo()
        let dir = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
        try FileManager.default.createDirectory(at:dir,withIntermediateDirectories:true)
        defer { try? FileManager.default.removeItem(at:dir) }
        var store = ProfileStore(directory:dir)
        var old = try ProfileCodec.object(ProfileCodec.encoded(p))
        for key in ["finish","transparency","reduceMotion","wheelOpacity"] { old.removeValue(forKey:key) }
        let legacy = try JSONSerialization.data(withJSONObject:old)
        try legacy.write(to:store.location)
        let loaded = try store.load()
        let unchanged = try Data(contentsOf:store.location)
        precondition(legacy == unchanged && loaded.transparency == 5 && loaded.layers == p.layers)
        try store.save(d.value)
        var reopened = ProfileStore(directory:dir)
        let saved = try reopened.load()
        let snapshots = try reopened.snapshots()
        precondition(saved == d.value && snapshots.first?.profile == loaded)
        print("PASS two drags, undo/redo, legacy read without rewrite, snapshot and restart")
        let bounds = CGRect(x:-1920,y:-180,width:1920,height:1080)
        for scale in [75,100,125,150] {
            let g = DiscGeometry.placed(at:bounds.origin,in:bounds,scale:scale)
            precondition(g.radius == 150)
            var s = Selection(geometry:g)
            precondition(s.final(CGPoint(x:-1888,y:-180),count:8,release:true) == nil)
            s.point(g.center,count:8)
            precondition(s.key == nil)
            s.point(CGPoint(x:g.center.x+500,y:g.center.y),count:8)
            precondition(s.key == "6")
            s.point(CGPoint(x:g.center.x,y:g.center.y+500),count:8)
            precondition(s.key == "8")
            precondition(s.final(g.center,count:8,release:true) == nil)
            let mid = DiscGeometry.placed(at:CGPoint(x:-900,y:300),in:bounds,scale:scale)
            precondition(mid.radius == CGFloat(scale)*2)
        }
        let tiny = DiscGeometry.placed(at:.zero,in:CGRect(x:0,y:0,width:240,height:300),scale:150)
        precondition(tiny.radius <= 120)
        print("PASS simulated negative origin, corner guard, outer directions, center cancel, restored scale and tiny display")
        guard CommandLine.arguments.contains("--displays") else { return }
        _ = NSApplication.shared
        let panel = WheelPanel()
        precondition(!panel.canBecomeKey && !panel.canBecomeMain && panel.ignoresMouseEvents)
        precondition(!NSScreen.screens.isEmpty)
        p.animations = true
        p.wheelOpacity = 100
        p.transparency = 100
        let wheel = WheelFace(profile:p,index:0,app:Layout.global,selected:"8")
        for screen in NSScreen.screens {
            let frame = screen.visibleFrame
            let g = DiscGeometry.placed(at:frame.origin,in:frame,scale:125)
            panel.draw(wheel,geometry:g)
            try await Task.sleep(nanoseconds:160_000_000)
            precondition(frame.contains(panel.frame) && panel.isVisible && panel.alphaValue == 1)
            panel.dismissWheel(cancelled:true)
            let center = CGPoint(x:frame.midX,y:frame.midY)
            panel.draw(wheel,geometry:.placed(at:center,in:frame,scale:125))
            try await Task.sleep(nanoseconds:160_000_000)
            precondition(panel.isVisible && panel.frame.width == 500 && frame.contains(panel.frame))
            panel.dismissWheel(cancelled:false)
            precondition(!panel.isVisible)
            panel.draw(wheel,geometry:g)
            try await Task.sleep(nanoseconds:140_000_000)
            panel.dismissWheel(cancelled:true)
            try await Task.sleep(nanoseconds:140_000_000)
            precondition(!panel.isVisible)
            print("PASS AppKit display",frame,"scale",screen.backingScaleFactor,"reopen, immediate close, cancel")
        }
    }
}
