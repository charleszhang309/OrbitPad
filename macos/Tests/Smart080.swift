import Foundation

@main enum SmartChecks {
    static func main() throws {
        var calls = [String]()
        let result = try Smart.render("{selection}{selection} {filename} {filepath} {other}") {
            calls.append($0)
            return $0 == "selection" ? "{clipboard}" : "/a/b.txt"
        }
        precondition(result == "{clipboard}{clipboard} b.txt /a/b.txt {other}" && calls == ["selection","filepath"])
        precondition((try? Smart.render("{selection}") { _ in throw Problem.target }) == nil)
        let limit = String(repeating:"🚀",count:32768)
        precondition((try? Smart.bounded(limit)) != nil)
        for bad in ["","  ","a\0b",limit+"a"] { precondition((try? Smart.bounded(bad)) == nil) }
        precondition((try? Smart.render("{clipboard}{clipboard}") { _ in limit }) == nil)
        let raw = #"{"a":1.234567890123456789,"a":[1e999,"a\\\"b",{},[]]}"#
        let pretty = try Smart.transform("json",raw,.en)
        precondition(pretty.contains("\n  \"a\": ") && (try? Smart.transform("compact",pretty,.en)) == raw)
        for bad in ["[NaN]","[1,]","{","[01]","[true false]","{}{}","{\"a\":}",String(repeating:"[",count:200)+String(repeating:"]",count:200)] {
            precondition((try? Smart.transform("json",bad,.zh)) == nil)
        }
        for (key,input,output) in [("join"," a \n\nb\na","a b a"),("spaces","a  \tb","a b"),("blank"," a \n\nb"," a \nb"),("unique","b\na\nb","b\na"),("sort","b\na","a\nb"),("domain","https://EXAMPLE.com/a","example.com"),("decode","%2F+","/+"),("basename",#"C:\demo\a.txt"#,"a.txt"),("stats","🚀\nb","Characters 3   Lines 2   Words 2")] {
            precondition((try? Smart.transform(key,input,.en)) == output)
        }
        for bad in ["%ff","%a","%XY"] { precondition((try? Smart.transform("decode",bad,.en)) == nil) }
        var state = SmartPreviewState(source:"abc")
        precondition(!state.apply("upper",current:"draft",language:.en,confirm:{false}) && state.active == "select")
        precondition(!state.apply("json",current:"draft",language:.en,confirm:{true}) && !state.valid)
        precondition(!state.apply("select",current:"draft",language:.en,confirm:{false}) && !state.valid)
        precondition(state.apply("upper",current:"draft",language:.en,confirm:{true}) && state.baseline == "ABC")
        precondition(state.apply("summary",current:"ABC",language:.en,confirm:{false}) && state.baseline.hasSuffix("\n\nabc"))
        var profile = Profile.fresh(language:.en)
        precondition(profile.prompts["1"]?.dynamic != true && Portable.aliases.count == 35)
        profile.prompts.items[0].dynamic = true
        let saved = try ProfileCodec.decode(ProfileCodec.encoded(profile))
        precondition(saved.prompts["1"]?.dynamic == true)
        try saved.plan(for:"OP:P1").validateTarget(Apps.chrome)
        precondition(Smart.actions.count == 29)
        for id in Smart.titles.keys {
            precondition(Portable.token(id) == nil && (try? Step(.builtin,id).validate()) == nil)
        }
        let entries = WheelTemplate.bundled(.en).filter {$0.stamp.group == .context}
        precondition(entries.count == 5)
        for item in entries { _ = try profile.staging(item,app:Apps.chrome) }
        print("Smart080 passed")
    }
}
