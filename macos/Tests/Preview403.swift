import Foundation
import CryptoKit

@main enum PreviewChecks {
    static var count=0
    static func check(_ condition:Bool,line:UInt = #line){
        precondition(condition,"Preview check failed",line:line)
        count+=1
    }
    static func main() throws {
        var base=Profile.fresh(language:.en)
        check(base.confirm == .stay && base.mouse_hold_ms==400 && !base.assistant.keypad)
        var old=try ProfileCodec.object(ProfileCodec.encoded(base))
        for k in ["prompts","assistant","managed"] {old.removeValue(forKey:k)}
        old["mouse_release"]=true
        let upgraded=try ProfileCodec.decode(JSONSerialization.data(withJSONObject:old))
        check(upgraded.confirm == .release && upgraded.prompts.items.count==3)
        for (gesture,mode) in [(Gesture.hold,Confirm.stay),(.double,.stay),(.hold,.click),(.hold,.release)] {
            base.confirm=mode; base.mouse_gesture=gesture
            let p=try ProfileCodec.decode(ProfileCodec.encoded(base))
            check(p.effectiveConfirm==mode && p.mouse_gesture==gesture)
            var g=GestureMachine()
            check(g.down(3,modifiers:0,at:0,profile:p) == .pass)
            _=g.down(4,modifiers:0,at:1,profile:p)
            let serial=g.serial
            if gesture == .double {
                _=g.up(4,at:1.1,profile:p)
                check(g.serial != serial)
                check(g.down(4,modifiers:0,at:1.3,profile:p) == .open)
            }else{check(g.timer(serial,at:1.4,profile:p) == .open)}
            if mode == .click {check(g.down(0,modifiers:0,at:1.42,profile:p) == .confirm);g.close()}
            check(g.up(4,at:1.5,profile:p) == (mode == .release ? .confirm:.consume))
            if mode == .stay {check(g.down(0,modifiers:0,at:1.6,profile:p) == .confirm)}
            g.close()
            check(g.up(4,at:1.7,profile:p) == .pass)
            check(g.timer(serial,at:3,profile:p) == .pass)
        }
        for b in [Trigger.forward,.back,.middle,.left,.right] {
            for mods in 0...15 where b != .left || mods != 0 {
                base.mouse_button=b;base.mouse_mods=mods
                var g=GestureMachine()
                let button=b.button!
                check(g.down(button,modifiers:mods^1,at:0,profile:base) == .pass)
                _=g.down(button,modifiers:mods,at:0,profile:base)
                check(g.timer(g.serial,at:0.4,profile:base) == .open)
                check(g.up(button,at:0.5,profile:base,stale:true) == .cancel)
            }
        }
        for scale in [75,100,125,150] {
            for rect in [CGRect(x:-1920,y:0,width:1920,height:1080),CGRect(x:0,y:-900,width:1440,height:900),CGRect(x:0,y:900,width:1680,height:1050),CGRect(x:1512,y:0,width:1280,height:720)] {
                for x in [rect.minX,rect.maxX-1] { for y in [rect.minY,rect.maxY-1] {
                    let start=CGPoint(x:x,y:y)
                    let d=DiscGeometry.placed(at:start,in:rect,scale:scale)
                    check(rect.insetBy(dx:d.radius,dy:d.radius).contains(d.center))
                    var s=Selection(geometry:d)
                    check(s.final(start,count:8,release:true)==nil)
                    check(s.final(CGPoint(x:d.center.x,y:d.center.y+800),count:8,release:true)=="8")
                    check(s.final(d.center,count:8,release:true)==nil)
                }}
            }
        }
        let settings=AssistantSettings.defaults
        var layer=AssistantLayer()
        check(AssistantLayer.padCodes[19]==nil)
        _=layer.down("2",0,settings);_=layer.up("2",0.08,settings)
        check(layer.advance(0.4,settings)==[.run("OP:model")])
        _=layer.down("2",1,settings);_=layer.up("2",1.1,settings)
        check(layer.down("2",1.2,settings)==[.lock(true)])
        _=layer.up("2",1.25,settings)
        check(layer.down("5",1.3,settings)==[.voiceStart])
        check(layer.up("5",1.4,settings)==[.voiceFinish])
        check(layer.down("2",1.6,settings)==[.lock(false)])
        layer.clear()
        _=layer.down("2",3,settings)
        check(layer.advance(3.5,settings)==[.held])
        check(layer.down("6",3.6,settings)==[.run("OP:P2")])
        check(layer.down("6",3.7,settings).isEmpty)
        check(layer.up("2",3.8,settings)==[.leave])
        var p=Profile.fresh()
        try p.installChat(Set(ChatWheel.allCases),preferred:.editing)
        check(p.indices(ChatCommand.bundle).count==4)
        check(p.indices(ChatCommand.bundle)[0]==p.managedIndex("chat.editing"))
        let main=p.managedIndex("chat.main")!
        check(p.centerSlot(main))
        p.layers[main]["2"]=Slot("OD:copy")
        try p.installChat([.main])
        check(p.slot(main,"2").token=="OD:copy")
        try p.uninstall("chat.main")
        check(p.layers[main]["2"]?.token=="OD:copy")
        try p.validate()
        check((try? Plan.validateComposition([Step(.chat,"cut"),Step(.prompt,"1")],app:""))==nil)
        check((try? p.plan(for:"OP:find").validateTarget(ChatCommand.bundle))==nil)
        check((try? p.plan(for:"OP:model").validateTarget(Apps.chrome))==nil)
        check(p.group(bundle:Apps.finder,hasWindow:false)==Layout.global)
        check(p.group(bundle:Apps.chrome,hasWindow:true)==Apps.chrome)
        check(p.group(bundle:"org.example.unknown",hasWindow:true)==Layout.global)
        let data=Data("{}".utf8)
        check((try? PackIndex.read(data))==nil)
        if CommandLine.arguments.count==3 {
            let index=try PackIndex.read(Data(contentsOf:URL(fileURLWithPath:CommandLine.arguments[1])))
            let entry=index.packs.first{$0.id=="office"}!
            let file=try Data(contentsOf:URL(fileURLWithPath:CommandLine.arguments[2]))
            let pack=try PluginPack.read(file,entry:entry)
            check((try? PluginPack.read(file+data,entry:entry))==nil)
            check(pack.profiles.contains{pack.adaptation($0) != nil})
            for row in pack.profiles {
                if let (app,wheel)=pack.adaptation(row){
                    try p.install(wheel,id:"test."+app,app:app,appName:row.title,revision:"1")
                }
            }
            try p.validate()
        }
        let start=DispatchTime.now().uptimeNanoseconds
        var hits=0
        for i in 0..<10000 {
            var machine=GestureMachine()
            _=machine.down(base.mouse_button.button!,modifiers:base.mouse_mods,at:Double(i),profile:base)
            _=machine.timer(machine.serial,at:Double(i)+0.45,profile:base)
            if machine.up(base.mouse_button.button!,at:Double(i)+0.55,profile:base) == .confirm {hits+=1}
            machine.close()
        }
        check(hits==10000)
        print("Preview checks",count,"passed · 10000 simulated releases (ns)",DispatchTime.now().uptimeNanoseconds-start)
    }
}
