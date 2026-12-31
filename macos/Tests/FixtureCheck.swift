import Foundation

@main
struct FixtureCheck {
    static func main() throws {
        let root = URL(fileURLWithPath: #filePath).deletingLastPathComponent()
            .appendingPathComponent("fixtures/cross-platform")
        var base = Profile.fresh(language: .en)
        var coverage = Set<String>()
        for name in ["wheel-04","wheel-06","wheel-08","wheel-10","wheel-12","unknown","unsupported"] {
            if name != "wheel-06" { base = Profile.fresh(language: .en) }
            let data = try Data(contentsOf: root.appendingPathComponent(name + ".json"))
            let doc = try ProfileCodec.object(data)
            let slots = doc["slots"] as! [String:[String]]
            let valid = name.hasPrefix("wheel-")
            let (p, disabled) = try ProfileCodec.importing(data, into: base, app: Layout.global)
            let i = base.layers.count
            precondition(p.layers.count == i + 1 && p.layers.prefix(i).elementsEqual(base.layers))
            precondition(disabled == (valid ? 0 : 1))
            let round = try ProfileCodec.object(Portable.export(p, index: i))
            let result = round["slots"] as! [String:[String]]
            precondition((round["style"] as! NSDictionary).isEqual(doc["style"]))
            if name == "wheel-08" { precondition((round["macSymbols"] as? [String:String])?["8"] == "star") }
            for key in Layout.keys(p.style(i).count) {
                let entry = slots[key]!
                if valid { coverage.insert(entry[1]) }
                if !valid && key == "8" {
                    precondition(result[key] == [entry[0],""])
                    var local = p
                    local.layers[i][key] = Slot(entry[1])
                    precondition((try? Portable.export(local, index: i)) == nil)
                } else { precondition(result[key] == entry) }
            }
            base = p
        }
        precondition(coverage == Set(Portable.aliases.values) && coverage.count == 35)
        print("7 fixtures passed, 35 shared IDs")
    }
}
