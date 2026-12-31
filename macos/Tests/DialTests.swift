import Foundation

@main
struct DialTests {
    static func main() throws {
        var p = Profile.fresh(language:.en)
        var legacy = try ProfileCodec.object(ProfileCodec.encoded(p))
        legacy.removeValue(forKey:"dials")
        let migrated = try ProfileCodec.decode(JSONSerialization.data(withJSONObject:legacy))
        precondition(migrated == p)
        let token = UserDial.prefix + "one"
        p.dials["one"] = UserDial(name:"Browse",up:"Cmd+[",down:"")
        precondition(p.dial(token)?.action(-1) == "")
        for t in p.dialTokens {
            p.layers[0]["8"] = Slot(t)
            try p.validate()
            precondition((try? Portable.export(p,index:0)) == nil)
            precondition((try? p.plan(for:t)) == nil)
        }
        precondition((try? p.removeDial("one")) == nil)
        p.layers[0]["8"] = Slot("")
        p.assistant.shortPress = token
        let restored = try ProfileCodec.decode(ProfileCodec.encoded(p))
        precondition(restored == p)
        precondition((try? p.removeDial("one")) == nil)
        p.assistant.shortPress = ""
        try p.removeDial("one")
        precondition(p.dial(token) == nil)
        for invalid in ["Cmd+W","Cmd+Q","Opt+Cmd+=","Ctrl+Opt+Shift+Space","OD:copy",UserDial.zoom] {
            precondition((try? UserDial.validateAction(invalid)) == nil)
        }
        for i in 1...12 {
            p.dials[String(i)] = UserDial(name:"Example \(i)",up:UserDial.volume,down:"Cmd+-")
        }
        try p.validate()
        p.dials["extra"] = UserDial(name:"Extra",up:UserDial.volume,down:"")
        precondition((try? p.validate()) == nil)
        p.dials["extra"] = nil
        p.dials["1"]?.name = "EXAMPLE 2"
        precondition((try? p.validate()) == nil)
        p.dials["1"] = UserDial(name:"Neither",up:"",down:"")
        precondition((try? p.validate()) == nil)

        var mode = DialSession(now:1)
        func feed(_ time:Double,_ amount:Int64 = 1,continuous:Bool = false,phased:Bool = false,
                  horizontal:Int64 = 0, reversed:Bool = false, lag:Double = 0) -> DialSession.Response {
            mode.feed(now:time,stamp:time-lag,delta:amount,horizontal:horizontal,
                      continuous:continuous,phased:phased,reversed:reversed)
        }
        precondition(feed(1.1,continuous:true) == .pass)
        precondition(feed(1.2,phased:true) == .pass)
        precondition(feed(1.3,horizontal:1) == .pass)
        precondition(feed(1.5,lag:0.4) == .absorb && mode.deadline == 4)
        precondition(feed(2,100) == .step(1))
        precondition(feed(2.01) == .absorb)
        precondition(feed(3,-1) == .step(-1))
        precondition(feed(5,reversed:true) == .step(-1) && mode.deadline == 8)
        precondition(feed(8) == .pass)
        mode = DialSession(now:10)
        precondition(feed(10.01,lag:0.1) == .absorb)
        mode.stop()
        precondition(!mode.valid(at:10.2,stamp:10.1) && feed(10.3) == .pass)
        print("Dial migration, local bindings, validation, timing and scroll filtering passed (simulation only).")
    }
}
