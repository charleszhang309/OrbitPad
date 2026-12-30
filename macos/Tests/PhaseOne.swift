import Foundation
import CoreGraphics

// Focused deterministic tests only. No event posting, clipboard, window access,
// input monitoring, hardware or network. The only disk writes use a private fixture.
struct Failure: Error, CustomStringConvertible {
    let description: String
    init(_ detail: String) { description = detail }
}
func expect(_ condition: @autoclosure () throws -> Bool, _ note: String = "", line: Int = #line) throws {
    if try !condition() { throw Failure("PhaseOne.swift:\(line) \(note)") }
}
func rejects(_ work: () throws -> Void, line: Int = #line) throws {
    do { try work() } catch { return }
    throw Failure("PhaseOne.swift:\(line) expected rejection")
}

@main
struct PhaseOne {
    static func main() throws {
        var passed = [String](), failed = [String]()
        func test(_ name: String, _ work: () throws -> Void) {
            do { try work(); passed.append(name); print("PASS  \(name)") }
            catch { let failure = "\(name) · \(error)"; failed.append(failure); print("FAIL  \(failure)") }
        }
        let standard = Profile.fresh(language:.zh)
        var release = standard
        release.confirm = .release

        test("默认留盘、前侧键 400 ms、键盘默认关闭") {
            try standard.validate()
            try expect(standard.mouse_enabled && !standard.keyboard_enabled)
            try expect(standard.mouse_button.button == 4 && standard.mouse_hold_ms == 400)
            try expect(standard.effectiveConfirm == .stay && release.effectiveConfirm == .release)
        }
        test("未达阈值不触发，松手留盘，左键确认，再按或右键取消") {
            var g = GestureMachine()
            _ = g.down(4,modifiers:0,at:0,profile:standard)
            let old = g.serial
            try expect(g.timer(old,at:0.399,profile:standard) == .pass)
            try expect(g.up(4,at:0.399,profile:standard) == .consume && !g.active)
            _ = g.down(4,modifiers:0,at:1,profile:standard)
            try expect(g.timer(old,at:1.6,profile:standard) == .pass)
            try expect(g.timer(g.serial,at:1.4,profile:standard) == .open)
            try expect(g.up(4,at:1.5,profile:standard) == .consume && g.isOpen)
            try expect(g.down(0,modifiers:0,at:2,profile:standard) == .confirm)
            g.close()
            try expect(g.up(0,at:2.1,profile:standard) == .consume)
            for key in [1,4] {
                g.show()
                try expect(g.down(key,modifiers:0,at:3,profile:standard) == .cancel && !g.active)
                try expect(g.up(key,at:3.1,profile:standard) == .consume)
            }
        }
        test("持续按住左键确认，直接松开取消，配对释放不泄漏") {
            var p = standard; p.confirm = .click
            var g = GestureMachine()
            for click in [false,true] {
                _ = g.down(4,modifiers:0,at:0,profile:p)
                try expect(g.timer(g.serial,at:0.4,profile:p) == .open)
                if click {
                    try expect(g.down(0,modifiers:0,at:0.6,profile:p) == .confirm)
                    g.close()
                    try expect(g.up(0,at:0.7,profile:p) == .consume)
                }
                try expect(g.up(4,at:0.8,profile:p) == (click ? .consume : .cancel))
                try expect(!g.active && g.owned.isEmpty)
            }
        }
        test("松手只执行一次，重复抬键、延迟事件和失焦失效") {
            var g = GestureMachine()
            _ = g.down(4,modifiers:0,at:0,profile:release)
            _ = g.timer(g.serial,at:0.41,profile:release)
            try expect(g.up(4,at:0.5,profile:release) == .confirm)
            try expect(g.up(4,at:0.501,profile:release) == .pass)
            g.close()
            _ = g.down(4,modifiers:0,at:1,profile:release)
            let serial = g.serial
            g.close()
            try expect(g.timer(serial,at:1.5,profile:release) == .pass)
            try expect(g.up(4,at:1.55,profile:release) == .consume && !g.active)
            _ = g.down(4,modifiers:0,at:2,profile:release)
            _ = g.timer(g.serial,at:2.5,profile:release)
            try expect(g.up(4,at:3.8,profile:release,stale:true) == .cancel)
        }
        test("双击时限、跨目标清理与留盘") {
            var g = GestureMachine(), p = release; p.mouse_gesture = .double
            for (a,b) in [(0.0,0.12),(1.0,1.11)] {
                _ = g.down(4,modifiers:0,at:a,profile:p)
                _ = g.up(4,at:b,profile:p)
                try expect(!g.isOpen)
            }
            g.close()
            _ = g.down(4,modifiers:0,at:1.15,profile:p)
            try expect(!g.isOpen)
            _ = g.up(4,at:1.20,profile:p)
            try expect(g.down(4,modifiers:0,at:1.35,profile:p) == .open)
            _ = g.up(4,at:1.4,profile:p)
            try expect(g.isOpen && g.mode == .stay)
        }
        test("修饰键精确匹配，不截获普通左键和拖动的抬键") {
            var p = standard, g = GestureMachine()
            p.mouse_button = .left
            try rejects { try p.validate() }
            p.mouse_mods = 1; try p.validate()
            try expect(g.down(0,modifiers:0,at:0,profile:p) == .pass)
            try expect(g.up(0,at:1,profile:p) == .pass)
            try expect(g.down(0,modifiers:5,at:2,profile:p) == .pass)
            try expect(g.down(0,modifiers:1,at:3,profile:p) != .pass)
            try expect(g.up(0,at:3.5,profile:p) == .open)
            try expect(g.down(0,modifiers:1,at:4,profile:p) == .cancel)
            p.confirm = .click; try rejects { try p.validate() }
            p.mouse_button = .up; p.mouse_mods = 0; try rejects { try p.validate() }
        }
        test("五种扇区布局、外圈 900 点射线与圆心取消") {
            let g = DiscGeometry(center:.zero,radius:200,origin:.zero)
            for count in Layout.counts {
                let keys = Layout.keys(count)
                try expect(keys.count == count && Set(keys).count == count)
                for (i,k) in keys.enumerated() {
                    let angle = Double(i)*2*Double.pi/Double(count)
                    let outside = CGPoint(x:sin(angle)*900,y:cos(angle)*900)
                    try expect(g.direction(outside,count:count) == k)
                    try expect(g.direction(outside,count:count,bounded:true) == nil)
                    try expect(g.direction(CGPoint(x:sin(angle)*150,y:cos(angle)*150),count:count,bounded:true) == k)
                }
                try expect(g.direction(CGPoint(x:3,y:45),count:count) == nil)
            }
        }
        test("负坐标副屏、四角夹取、不同缩放与原地松手") {
            for screen in [CGRect(x:-1920,y:90,width:1920,height:990),CGRect(x:0,y:-1280,width:1600,height:1280),CGRect(x:0,y:0,width:480,height:320)] {
                for scale in [75,100,150] {
                    for x in [screen.minX,screen.maxX] {
                        for y in [screen.minY,screen.maxY] {
                            let p = CGPoint(x:x,y:y)
                            let g = DiscGeometry.placed(at:p,in:screen,scale:scale)
                            try expect(screen.contains(CGRect(x:g.center.x-g.radius,y:g.center.y-g.radius,width:2*g.radius,height:2*g.radius)))
                            try expect(g.direction(p,count:8) == nil && g.direction(g.center,count:8) == nil)
                        }
                    }
                }
            }
        }
        test("连续滚动阈值、反向、微移和回心取消") {
            var a = ScrollAccumulator()
            try expect(a.feed(9,continuous:true,now:1) == 0 && a.feed(15,continuous:true,now:1.01) == -1)
            try expect(a.feed(28,continuous:true,now:1.03) == 0)
            try expect(a.feed(-24,continuous:true,now:1.24) == 1)
            try expect(a.feed(-1,continuous:false,now:1.28) == 1)
            var s = Selection(geometry:DiscGeometry(center:.zero,radius:200,origin:.zero))
            let top = CGPoint(x:0,y:200)
            s.point(top,count:8); s.rotate(1,at:top,keys:Layout.keys(8))
            try expect(s.final(CGPoint(x:1,y:202),count:8,release:true) == "9")
            try expect(s.final(.zero,count:8,release:true) == nil)
        }
        test("按 Bundle ID 路由，访达窗口、桌面、未知应用与暂停跟随") {
            var p = standard
            try expect(p.group(bundle:Apps.finder,hasWindow:true) == Apps.finder)
            for (id,hasWindow) in [(Apps.finder,false),("org.example.Unknown",true),(Apps.chrome,false)] {
                try expect(p.group(bundle:id,hasWindow:hasWindow) == Layout.global)
            }
            try expect(p.group(bundle:nil,hasWindow:false) == Layout.global)
            try expect(p.indices(Apps.chrome) == p.indices(Apps.safari))
            p.global_follow = false
            try expect(p.group(bundle:Apps.textEdit,hasWindow:true) == Layout.global)
            try expect(p.indices(Apps.textEdit).first != p.globalIndex)
        }

        test("共享、复制、独立编辑、交换、隐藏扇区与六盘限制") {
            var p = standard
            let i = p.globalIndex, id = p.titles[i]
            try expect(p.users(i).count > 1)
            p.wheel_style[id]?.colors["8"] = "#BD73FF"; p.icons[id] = ["8":"heart"]
            let original = p.slot(i,"8")
            let copy = try p.addWheel(to:Layout.global,copying:i)
            p.swap(copy,"8","a")
            try expect(p.slot(copy,"a") == original && p.slot(i,"8") == original)
            try expect(p.icons[p.titles[copy]]?["a"] == "heart" && p.style(copy).colors["a"] == "#BD73FF")
            p.wheel_style[p.titles[copy]]?.count = 12
            try expect(p.keys(copy).contains("a"))
            p.wheel_style[p.titles[copy]]?.count = 4
            try expect(!p.keys(copy).contains("a") && p.slot(copy,"a") == original)
            for _ in 0..<3 { _ = try p.addWheel(to:Layout.global) }
            try rejects { _ = try p.addWheel(to:Layout.global) }
            try rejects { try p.link(Apps.chrome,[1,1]) }
            try p.validate()
        }
        test("子盘引用、循环与悬空引用") {
            var p = standard
            p.layers[0]["9"] = Slot("OR:browser"); try p.validate()
            p.layers[1]["9"] = Slot("OR:files"); try rejects { try p.validate() }
            p.layers[1]["9"] = Slot("OR:common"); try rejects { try p.validate() }
            p.layers[1]["9"] = Slot("OW:common"); try p.validate()
            p.layers[1]["9"] = Slot("OM:missing"); try rejects { try p.validate() }
        }
        test("快捷键表逐项可解析、浏览器差异与应用限制") {
            for builtin in Catalog.all where !builtin.navigation {
                for id in builtin.apps.isEmpty ? ["com.example.General"] : builtin.apps {
                    let chord = try builtin.chord(id)
                    try expect(try Chord(chord.value) == chord)
                }
            }
            let next = try standard.plan(for:"OD:tab_next")
            try next.validateTarget(Apps.safari)
            try rejects { try next.validateTarget(Apps.finder) }
            try expect(try Catalog.byID["OD:tab_next"]?.chord(Apps.chrome).display == "⌥⌘→")
            try expect(try Catalog.byID["OD:tab_next"]?.chord(Apps.safari).display == "⌃⇥")
            try expect(try Chord("Shift+Cmd+Z").display == "⇧⌘Z")
            for value in ["Win+E","Ctrl+Opt+Space","Cmd+Q","A","Cmd+Cmd+A","Cmd+Return"] { try rejects { _ = try Chord(value) } }
        }
        test("宏单步快照、目标约束、上限和全量预检") {
            var p = standard
            p.macros["copy"] = Macro(MacroFields(name:"Example",app:Apps.textEdit,steps:[Step(.key,"Cmd+C"),Step(.delay,"220"),Step(.text,"中文 Orbit")]))
            try p.validate()
            let plan = try p.plan(for:"OM:copy",single:1)
            try expect(plan.steps == [Step(.delay,"220")])
            try rejects { try plan.validateTarget(Apps.finder) }
            try rejects { _ = try p.plan(for:"OM:copy",single:3) }
            p.macros["copy"]?.steps.append(Step(.url,"javascript:alert(1)"))
            try rejects { _ = try p.plan(for:"OM:copy",single:0) }
            p.macros["copy"]?.steps = Array(repeating:Step(.delay,"100"),count:51)
            try rejects { try p.validate() }
            try expect(plan.steps == [Step(.delay,"220")])
        }
        test("拒绝可执行路径、含凭据网址、换行、错误时长与未知动作") {
            for step in [Step(.file,"C:\\app.exe"),Step(.app,"/tmp/demo.exe"),Step(.file,"/tmp/test.app"),
                         Step(.url,"https://a:b@example.com"),Step(.text,"send\n"),Step(.delay,"0"),Step(.builtin,"OD:edit")] {
                try rejects { try step.validate() }
            }
            try Step(.url,"https://example.org").validate()
            try Step(.app,"/Applications/Safari.app").validate()
            var p = standard; p.layers[0]["8"] = Slot("Ctrl+C")
            try rejects { try p.validate() }
        }
        test("中英切换不改用户文字，嵌套未知字段和数字延迟往返") {
            var p = standard
            p.layers[0]["8"] = Slot("OD:copy",name:"我的名字")
            p.unknown["future_Flag"] = .object(["k":.array([.number(42),.bool(true),.null])])
            p.wheel_style["common"]?.unknown["experimental"] = .string("keep")
            var step = Step(.delay,"300"); step.unknown["future"] = .bool(true)
            p.macros["sample"] = Macro(MacroFields(name:"demo",steps:[step]))
            p.language = .en
            try expect(p.name("OD:copy") == "Copy" && p.label(0,"8") == "我的名字")
            try expect(try ProfileCodec.decode(ProfileCodec.encoded(p)) == p)
        }
        test("拒绝损坏、过大、新版和错误类型的配置，补全旧版缺项") {
            var root = try ProfileCodec.object(ProfileCodec.encoded(release))
            root["schema_version"] = 3; root["animations"] = nil
            let updated = try ProfileCodec.decode(JSONSerialization.data(withJSONObject:root))
            try expect(updated == release)
            for (key,bad) in [("schema_version",5 as Any),("mouse_button",13),("layers","invalid"),("rules",["bad":[false,99]]),("icons",["common":["8":[]]])] {
                var invalid = root; invalid[key] = bad
                try rejects { _ = try ProfileCodec.decode(JSONSerialization.data(withJSONObject:invalid)) }
            }
            try rejects { _ = try ProfileCodec.decode(Data("{}".utf8)) }
            try rejects { _ = try ProfileCodec.decode(Data(count:ProfileCodec.maximum+1)) }
        }
        test("导入 Windows v4 及共享盘，隔离原始键序列和路径") {
            var slots = Dictionary(uniqueKeysWithValues:"8963214750/*".map { (String($0),["未分配",""]) })
            slots["8"] = ["复制","OD:copy"]; slots["9"] = ["旧快捷键","Ctrl+N"]
            let win: [String:Any] = ["schema_version":4,"titles":["全局"],"global_ring":"全局","layers":Array(repeating:slots,count:7),
                "rules":["chrome":[false,2]],"extras":[Layout.global:[]] as [String:[Int]],"wheel_style":[:],
                "custom_actions":["abc":["type":"app","value":"C:\\A.exe"]]]
            let result = try ProfileCodec.importing(JSONSerialization.data(withJSONObject:win),into:standard,app:Layout.global)
            try expect(result.0.slot(6,"8").token == "OD:copy" && result.0.slot(6,"9").token.isEmpty && result.1 == 7)
            try expect(result.0.unknown["windows_source"] != nil && result.0.custom_actions.isEmpty)
            let doc: [String:Any] = ["format":"orbitpad-wheel-1","name":"Shared","slots":slots,"style":["count":10]]
            let wheel = try ProfileCodec.importing(JSONSerialization.data(withJSONObject:doc),into:standard,app:Apps.finder)
            try expect(wheel.0.style(5).count == 10 && wheel.1 == 1)
        }
        test("持久化、个人预设、独立开关、草稿撤销、备份恢复与并发保护") {
            let fm = FileManager.default
            let dir = fm.temporaryDirectory.appendingPathComponent("OrbitPadTests-"+UUID().uuidString,isDirectory:true)
            defer { try? fm.removeItem(at:dir) }
            var store = ProfileStore(directory:dir)
            try expect(try store.load().confirm == .stay)
            var draft = Draft(try store.load(personal:true))
            try expect(draft.base.confirm == .release && draft.base.language == .zh)
            draft.change { $0.palette = .dark }
            try draft.master(mouse:false,on:true,store:&store)
            var reader = ProfileStore(directory:dir)
            let base = try reader.load()
            try expect(base.keyboard_enabled && base.palette == .system && draft.dirty)
            draft.undo(); try expect(draft.value.keyboard_enabled && !draft.dirty)
            draft.redo(); try draft.apply(to:&store)
            try expect(try reader.load() == draft.base && !draft.dirty)
            let backups = try fm.contentsOfDirectory(at:store.backups,includingPropertiesForKeys:nil)
            try expect(backups.count == 2)
            for backup in backups { _ = try ProfileCodec.decode(ProfileStore.read(backup)) }
            try draft.replace(standard)
            try expect(draft.value.keyboard_enabled)
            try rejects { try store.export(standard,to:store.location) }
            try Data("{}".utf8).write(to:store.location)
            try rejects { try draft.apply(to:&store) }
            try expect(try Data(contentsOf:store.location) == Data("{}".utf8))
        }
        print("RESULT \(passed.count) passed, \(failed.count) failed · deterministic macOS core only")
        if !failed.isEmpty { exit(1) }
    }
}
