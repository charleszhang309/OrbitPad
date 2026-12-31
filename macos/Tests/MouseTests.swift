import Foundation

@main
struct MouseTests {
    static func main() throws {
        var p = Profile.fresh(language:.en)
        p.confirm = .release
        var legacy = try ProfileCodec.object(ProfileCodec.encoded(p))
        legacy.removeValue(forKey:"mouseExtras")
        legacy.removeValue(forKey:"keepShortClick")
        let migrated = try ProfileCodec.decode(JSONSerialization.data(withJSONObject:legacy))
        precondition(migrated == p && migrated.mouse_hold_ms == 400 && migrated.confirm == .release)

        let fallback = MouseBinding(button:.back,wheel:"edit",mode:.click,keepShortClick:true)
        let specific = MouseBinding(button:.back,app:Apps.safari,wheel:"browser",mode:.double)
        let middle = MouseBinding(button:.middle,mods:8,wheel:"files",mode:.release)
        p.mouseExtras = [fallback,specific,middle]
        p.keepShortClick = true
        let saved = try ProfileCodec.decode(ProfileCodec.encoded(p))
        precondition(saved == p)
        precondition(p.mouseBinding(button:3,mods:0,bundle:Apps.safari) == specific)
        precondition(p.mouseBinding(button:3,mods:0,bundle:Apps.chrome) == fallback)
        precondition(p.mouseBinding(button:2,mods:8,bundle:Apps.safari) == middle)
        precondition(p.mouseBinding(button:2,mods:9,bundle:Apps.safari) == nil)
        precondition(p.mouseBinding(button:4,mods:0,bundle:Apps.safari) == p.primaryMouse)
        p.mouse_enabled = false
        precondition(p.mouseBinding(button:3,mods:0,bundle:Apps.safari) == nil)
        p.mouse_enabled = true
        p.mouseExtras.reverse()
        precondition(p.mouseBinding(button:3,mods:0,bundle:Apps.safari) == specific)

        func rejected(_ edit: (inout Profile) -> Void) {
            var next = p
            edit(&next)
            precondition((try? next.validate()) == nil)
        }
        rejected { $0.mouseExtras.append(specific) }
        rejected { $0.mouseExtras.append(MouseBinding(button:.forward,app:Apps.safari)) }
        rejected { $0.mouseExtras.append(MouseBinding(button:.left,mods:1,mode:.click)) }
        rejected { $0.mouseExtras.append(MouseBinding(button:.right)) }
        rejected { $0.mouseExtras.append(MouseBinding(button:.up,mods:1)) }
        rejected { $0.mouseExtras.append(MouseBinding(button:.middle,wheel:"missing")) }
        rejected { $0.mouseExtras.append(MouseBinding(button:.middle,mode:.double,keepShortClick:true)) }
        rejected { $0.mouseExtras.append(MouseBinding(button:.middle,mods:1,keepShortClick:true)) }
        rejected { $0.assistant.voiceButton = Trigger.back.rawValue }
        rejected { $0.mouse_gesture = .double }
        var many = p
        many.mouseExtras = (1...8).map { MouseBinding(button:.middle,mods:$0) }
        try many.validate()
        many.mouseExtras.append(MouseBinding(button:.middle,mods:9))
        precondition((try? many.validate()) == nil)

        var machine = GestureMachine()
        let profile = middle.gestureProfile(p)
        let effect = machine.down(2,modifiers:8,at:1,profile:profile)
        guard case .wait(let id) = effect else { fatalError("Expected hold") }
        precondition(machine.timer(id,at:1.4,profile:profile) == .open)
        precondition(machine.up(2,at:1.5,profile:profile) == .confirm)
        machine.close()
        let twice = specific.gestureProfile(p)
        _ = machine.down(3,modifiers:0,at:2,profile:twice)
        _ = machine.up(3,at:2.1,profile:twice)
        precondition(machine.down(3,modifiers:0,at:2.2,profile:twice) == .open)
        machine.close()
        precondition(machine.up(3,at:2.3,profile:twice) == .consume)
        precondition(machine.up(3,at:2.4,profile:twice) == .pass)
        precondition(fallback.gestureProfile(p).confirm == .click && p.confirm == .release)

        precondition(ShortClick.freshDown(stamp:1.01,since:1,now:1.02))
        precondition(!ShortClick.freshDown(stamp:0.99,since:1,now:1.02))
        precondition(!ShortClick.freshDown(stamp:1.01,since:1,now:1.20))
        precondition(!ShortClick.freshDown(stamp:1.10,since:1,now:1.05))
        let tap = ShortClick(button:3,number:42,point:.zero,start:1)
        func accepts(_ button:Int = 3, number:Int64 = 42, x:CGFloat = 0, mods:Int = 0,
                     end:Double = 1.1, lag:Double = 0.01) -> Bool {
            tap.accepts(button:button,number:number,position:CGPoint(x:x,y:0),mods:mods,
                        end:end,now:end+lag,holdMS:400)
        }
        precondition(accepts() && accepts(x:2))
        precondition(!accepts(4) && !accepts(number:43) && !accepts(x:4) && !accepts(mods:1))
        precondition(!accepts(end:1.4) && !accepts(end:0.9) && !accepts(lag:0.25))
        print("Mouse routing, conflicts, migration, gestures and short-click eligibility passed (simulation only).")
    }
}
