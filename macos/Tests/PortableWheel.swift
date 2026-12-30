import Foundation

/// All profiles, labels and paths below are synthetic. The Python check uses the
/// repository's Windows model only when explicitly requested with --windows.
@main
enum PortableWheelTests {
    private static var checked = 0
    private static func expect(_ result: Bool, line: UInt = #line) {
        precondition(result,"Portable wheel check failed",line:line)
        checked += 1
    }
    private static func rejects(_ profile: Profile, index: Int = 0, line: UInt = #line) {
        do { _ = try Portable.export(profile,index:index); preconditionFailure("Expected rejection",line:line) }
        catch { checked += 1 }
    }

    static func main() throws {
        let base = Profile.fresh(language:.en)
        let aliases = Portable.aliases
        expect(aliases.count == 35 && Set(aliases.values).count == 35)
        for (meaning,wire) in aliases {
            expect(Portable.token(meaning) == wire && Portable.token(wire) == wire)
        }
        expect(Portable.token("edit.select_all") == "OD:select")
        expect(Portable.token("browser.previous_tab") == "OD:tab_prev")
        let unsupported = ["Ctrl+C","MK:Cmd+C","OM:private","OX:private","OP:P1","OP:new","OR:text","OW:edit",
                           "LR:P","OD:reload","OD:close_tab","OD:home_folder"," OD:copy","OD:copy\n","chat.new",
                           "ai.dictation","prompt.analysis","capture.region","app.launch","system.volume_up",
                           "/Applications/Example.app","C:\\test.exe","https://example.invalid"]
        for raw in unsupported {
            expect(Portable.token(raw) == nil)
            var local = base
            local.layers[0]["d"] = Slot(raw) // hidden by an eight-sector layout
            rejects(local)
        }
        rejects(base,index:-1)
        rejects(base,index:base.layers.count)
        for invalid in ["extra long label","C:\\test.exe","/tmp/private","in\u{200B}visible"] {
            var p = base
            p.layers[0]["8"] = Slot("OD:copy",name:invalid)
            rejects(p)
        }
        var malformed = base
        malformed.icons["common"] = ["8":"file:///bad/path"]
        rejects(malformed)
        malformed = base
        malformed.wheel_style["common"]?.accent = "red"
        rejects(malformed)

        var docs = [[String:Any]]()
        let meanings = aliases.keys.sorted()
        var cursor = 0
        for count in Layout.counts {
            var p = base
            p.language = count == 6 || count == 10 ? .zh : .en
            p.wheel_style["common"] = Style(Paint(label:"Interop \(count)",count:count,
                                                   accent:"#156B7A",colors:["8":"#11AA22"]))
            p.icons["common"] = ["8":"star"]
            p.unknown["windows_source"] = .string("PRIVATE")
            p.wheel_style["common"]?.unknown["metadata"] = .string("PRIVATE")
            p.app_labels[Apps.safari] = "PRIVATE"
            p.assistant.appPath = "/Applications/PRIVATE.app"
            p.macros["private"] = Macro(MacroFields(name:"PRIVATE",steps:[Step(.text,"PRIVATE")]))
            p.prompts.items[0].text = "PRIVATE"
            p.layers[0] = [:]
            for key in Layout.keys(count) {
                let alias = meanings[cursor % meanings.count]
                p.layers[0][key] = Slot(cursor.isMultiple(of:2) ? alias : aliases[alias]!)
                cursor += 1
            }
            let data = try Portable.export(p,index:0)
            expect(!String(decoding:data,as:UTF8.self).contains("PRIVATE"))
            let doc = try ProfileCodec.object(data)
            expect(Set(doc.keys) == ["format","name","style","slots","icons","macSymbols"])
            expect(doc["format"] as? String == "orbitpad-wheel-1")
            expect((doc["icons"] as? [String:String])?.isEmpty == true)
            let slots = doc["slots"] as! [String:[String]]
            expect(Set(slots.keys) == Layout.all)
            expect(slots.values.allSatisfy { $0.count == 2 && (1...12).contains($0[0].unicodeScalars.count) })
            let (roundTrip,disabled) = try ProfileCodec.importing(data,into:base,app:Layout.global)
            let i = roundTrip.layers.count - 1
            expect(disabled == 0 && roundTrip.style(i).fields == p.style(0).fields)
            expect(roundTrip.icons[roundTrip.titles[i]] == p.icons["common"])
            for key in Layout.keys(count) {
                expect(roundTrip.slot(i,key).token == Portable.token(p.slot(0,key).token))
            }
            docs.append(doc)
        }
        expect(cursor >= aliases.count)

        var foreign = docs[0]
        var slots = foreign["slots"] as! [String:[String]]
        slots["8"] = ["Copy","edit.copy"]
        slots["6"] = ["Unknown","chat.new"]
        slots["4"] = ["Shortcut","Ctrl+C"]
        foreign["slots"] = slots
        foreign["future"] = "keep"
        let (p,disabled) = try ProfileCodec.importing(JSONSerialization.data(withJSONObject:foreign),into:base,app:Layout.global)
        let i = p.layers.count - 1
        expect(disabled == 2 && p.slot(i,"8").token == "OD:copy")
        expect(p.slot(i,"6").token.isEmpty && p.slot(i,"4").token.isEmpty)
        let archiveKey = "source_" + p.titles[i]
        if case .object(let original) = p.unknown[archiveKey] { expect(original["future"] == .string("keep")) }
        else { preconditionFailure("Missing inert source") }

        if CommandLine.arguments.contains("--windows") { try windows(docs,into:base) }
        print("Portable wheels · \(checked) checks passed")
    }

    private static func windows(_ docs: [[String:Any]], into base: Profile) throws {
        let task = Process(), input = Pipe(), output = Pipe()
        let source = URL(fileURLWithPath:#filePath).deletingLastPathComponent()
            .deletingLastPathComponent().deletingLastPathComponent().appendingPathComponent("development/source")
        let program = #"""
        import json, sys, types
        sys.path.insert(0, sys.argv[1])
        sys.modules["pad_win"] = types.ModuleType("pad_win")  # No Win32 input layer on macOS.
        import pad_profiles as pf, studio_schema as model, pad_catalog as catalog
        results, used = [], set()
        for doc in json.load(sys.stdin):
            cfg = pf.validate(model.migrate(pf.first_run(), fresh=True))
            idx = model.import_wheel(cfg, model.GLOBAL, doc)
            used.update(action for label, action in doc["slots"].values() if action)
            result = model.public_wheel(cfg, idx)
            assert result == {k:v for k,v in doc.items() if k != "macSymbols"}
            results.append(result)
        assert len(used) == 35 and used <= catalog.BUILTINS.keys()
        json.dump(results, sys.stdout, ensure_ascii=False)
        """#
        task.executableURL = URL(fileURLWithPath:"/usr/bin/env")
        task.arguments = ["python3","-I","-B","-c",program,source.path]
        task.standardInput = input
        task.standardOutput = output
        try task.run()
        try input.fileHandleForWriting.write(contentsOf:JSONSerialization.data(withJSONObject:docs))
        try input.fileHandleForWriting.close()
        let data = output.fileHandleForReading.readDataToEndOfFile()
        task.waitUntilExit()
        expect(task.terminationStatus == 0)
        let returned = try JSONSerialization.jsonObject(with:data) as! [[String:Any]]
        expect(returned.count == docs.count)
        for item in returned {
            let data = try JSONSerialization.data(withJSONObject:item)
            let (p,disabled) = try ProfileCodec.importing(data,into:base,app:Layout.global)
            expect(disabled == 0)
            let out = try ProfileCodec.object(Portable.export(p,index:p.layers.count - 1))
            expect(NSDictionary(dictionary:out).isEqual(to:item))
        }
        print("Windows v0.4.0 Python model on macOS · \(returned.count) round trips, 35 OD actions")
    }
}
