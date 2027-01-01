import Foundation
@main enum BoundaryChecks {
    static func main() throws {
        let output = try Smart.render("{selection}{app}") {$0 == "app" ? "A" : String(repeating:"x",count:32767)}
        precondition(output.unicodeScalars.count == 32768)
        let stamp = try Smart.render("{datetime} {date} {time}", now:Date(timeIntervalSince1970:0)) {_ in preconditionFailure()}
        precondition(stamp.prefix(19) == stamp.suffix(19))
        let source = #"{"schema_version":4,"prompts":{"1":["test","{app}"]},"dynamic_prompts":["1"]}"#
        let incoming = try PromptLibrary.importing(Data(source.utf8))
        precondition(incoming["1"]?.dynamic == true)
        let bad = source.replacingOccurrences(of:#"["1"]"#,with:#"["99"]"#)
        precondition((try? PromptLibrary.importing(Data(bad.utf8))) == nil)
        let base = Profile.fresh(language:.en)
        var doc = try ProfileCodec.object(Portable.export(base.staging(WheelTemplate.bundled(.en)[0],app:Apps.chrome),index:base.layers.count))
        var slots = doc["slots"] as! [String:[String]]
        for (key,id) in ["8":"OD:smart_select","*":"OD:sys_terminal","6":"OD:future"] { slots[key] = ["Label",id] }
        doc["slots"] = slots
        let parsed = try Portable.parse(doc)
        precondition(parsed.disabled.count == 3 && parsed.disabled.keys.allSatisfy {parsed.snapshot.slots[$0] == Slot("",name:"Label")})
        print("SmartBoundary passed")
    }
}
