import Foundation

// In-memory fixtures only. Nothing is sent to an application or written to the user's profile.
@main
enum PromptLibraryTests {
    private static var passed = 0
    private static func expect(_ value: Bool, line: UInt = #line) {
        precondition(value, "Prompt check failed", line:line)
        passed += 1
    }
    private static func rejects(_ work: () throws -> Void, line: UInt = #line) {
        do { try work(); preconditionFailure("Expected rejection",line:line) }
        catch { passed += 1 }
    }

    static func main() throws {
        try templatesAndDrafts()
        try references()
        try imports()
        try limits()
        print("Prompt Library · \(passed) checks passed")
    }

    private static func templatesAndDrafts() throws {
        var library = PromptLibrary.defaults
        expect(library.items.map { $0.token } == ["OP:P1","OP:P2","OP:P3"])
        expect(library.items.map { $0.name } == ["分析问题","继续执行","检查结果"])
        expect(library.items.map { $0.text } == [
            "请分析当前问题，列出可能原因和判断依据，先不要修改。",
            "请按照刚才确认的方案继续执行，完成后汇报结果。",
            "请复查刚才的修改，运行相关测试，说明剩余风险。"
        ])
        expect(library["2"]?.displayName(.en) == "Continue")
        expect(library.item(for:"OP:P02") == nil && library.item(for:"OP:2") == nil)
        let id = try library.newDraft("Review",category:"Code")
        expect(id == "4" && library[id]?.text == "")
        rejects { _ = try library.exported() }
        library.items[3].text = "  Review\n\t检查：\n🧪  "
        library.items[3].icon = "hammer"
        library.items[3].unknown["future"] = .array([.string("preserved")])
        library.unknown["futureLibrary"] = .bool(true)
        let copy = try library.duplicate(id,.en)
        expect(copy == "5" && library[copy]?.name == "Review Copy")
        expect(library[copy]?.text == library[id]?.text && library[copy]?.category == "Code")
        library.items[0].unknown["extension"] = .bool(true)
        library.items[0].text = "edited"
        library.items.remove(at:1)
        library.items.reverse()
        let custom = library[id]
        try library.restoreTemplates()
        expect(library[id] == custom && library.items.count == 5)
        expect(library["1"]?.text == PromptLibrary.defaults["1"]?.text && library["1"]?.unknown["extension"] == .bool(true))
        expect(library["2"] == PromptLibrary.defaults["2"])
        expect(try PromptLibrary.importing(library.exported()) == library)
    }

    private static func references() throws {
        var p = Profile.fresh(language:.zh)
        rejects { try p.removePrompt("1") } // AI layer
        let id = try p.prompts.duplicate("1",.zh)
        let token = "OP:P" + id
        p.layers[0]["8"] = Slot(token)
        rejects { try p.removePrompt(id) }
        p.macros["review"] = Macro(MacroFields(name:"Review",steps:[Step(.delay,"25")]))
        try p.bindPrompt(id,toMacro:"review")
        rejects { try p.bindPrompt("1",toMacro:"review") }
        p.prompts.items[3].text = "New\nBody"
        p.prompts.items[3].name = "Check"
        p.prompts.items[3].icon = "eye"
        p.prompts.items.swapAt(0,3)
        expect(p.label(0,"8") == "Check" && p.icon(token) == "eye")
        let wheel = try p.plan(for:p.slot(0,"8").token)
        let macro = try p.plan(for:"OM:review")
        expect(macro.steps.last == Step(.prompt,id) && macro.prompt?.text == "New\nBody")
        expect(wheel.prompt == macro.prompt && wheel.app == ChatCommand.bundle)
        rejects { try macro.validateTarget(Apps.safari) }
        let encoded = try ProfileCodec.encoded(p)
        expect(try ProfileCodec.decode(encoded) == p)
        expect(try PromptLibrary.importing(encoded) == p.prompts)
        p.layers[0]["8"] = Slot()
        rejects { try p.removePrompt(id) } // macro remains
        p.macros["review"] = nil
        try p.removePrompt(id)
        expect(p.prompts[id] == nil)
        rejects { _ = try p.plan(for:token) }
        p = try ProfileCodec.decode(ProfileCodec.encoded(p))
        let next = try p.prompts.duplicate("1",.zh)
        expect(next == "5")
        p.macros["other"] = Macro(MacroFields(name:"Other",app:Apps.safari))
        p.macros["full"] = Macro(MacroFields(name:"Full",steps:Array(repeating:Step(.delay,"10"),count:50)))
        p.macros["skills"] = Macro(MacroFields(name:"Skills",steps:[Step(.chat,"skill")]))
        for key in ["other","full","skills","missing"] {
            rejects { try p.bindPrompt(next,toMacro:key) }
        }
        p.macros["chat"] = Macro(MacroFields(name:"Chat",app:ChatCommand.bundle))
        try p.bindPrompt(next,toMacro:"chat")
        expect(p.macros["chat"]?.steps == [Step(.prompt,next)])
    }

    private static func imports() throws {
        let table = ["1":["Localize","one\r\ntwo"],"4":["Inspect","Run tests"]]
        let windows = try JSONSerialization.data(withJSONObject:["schema_version":4,"prompts":table] as [String:Any])
        let incoming = try PromptLibrary.importing(windows)
        expect(incoming["1"]?.text == "one\ntwo")
        expect(try PromptLibrary.importing(JSONEncoder().encode(table)) == incoming)
        var library = PromptLibrary.defaults
        let remap = try library.merge(incoming)
        expect(remap == ["1":"5","4":"4"])
        expect(library["1"] == PromptLibrary.defaults["1"] && library["5"]?.text == "one\ntwo")
        expect(try library.merge(incoming) == remap && library.items.count == 5)
        library.items.removeAll { $0.id == "4" }
        expect(try library.merge(incoming)["4"] == "6")
        for json in [#"{"1":["only one"]}"#, #"{"01":["a","b"]}"#, #"{"format":"unknown","items":[]}"#] {
            rejects { _ = try PromptLibrary.importing(Data(json.utf8)) }
        }
    }

    private static func limits() throws {
        var library = PromptLibrary.defaults
        let base = library.items[0]
        for text in [" \n\t","\u{0}","test\u{1b}",String(repeating:"x",count:2001)] {
            var item = base
            item.text = text
            rejects { try library.append(item) }
        }
        expect(library == PromptLibrary.defaults)
        library.items[0].id = "2"
        rejects { try library.validate() }
        library.items[0] = base
        library.nextID = 3
        rejects { try library.validate() }
        library.nextID = 4
        while library.items.count < PromptLibrary.capacity { try library.append(base) }
        let snapshot = library
        rejects { _ = try library.duplicate("1",.en) }
        rejects { _ = try library.merge(PromptLibrary.windows(["99":["More","More"]])) }
        expect(library == snapshot)
    }
}
