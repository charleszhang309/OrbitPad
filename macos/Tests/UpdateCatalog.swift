import Foundation

@main struct UpdateCatalogTests {
    static func main() throws {
        let data = try Data(contentsOf:URL(fileURLWithPath:"updates.json"))
        let index = try JSONSerialization.jsonObject(with:data) as! [String:Any]
        let rows = index["releases"] as! [[String:Any]]
        let legacy = rows.first { $0["build"] as? Int == 401 }!
        func pick(_ changes:[String:Any],_ channel:Channel = .preview,_ chip:Chip = .arm64) throws -> MacRelease? {
            let row=legacy.merging(changes,uniquingKeysWith:{_,b in b})
            let blob=try JSONSerialization.data(withJSONObject:["format":"orbitpad-macos-updates-1","releases":[row]])
            return try MacUpdates.latest(blob,chip:chip,channel:channel)
        }
        let current = try pick([:])!
        precondition(current.downloadURL?.lastPathComponent == "OrbitPad-0.4.0-macOS-preview-arm64.dmg")
        for (row,channel,chip) in [(["platform":"windows"],Channel.preview,Chip.arm64),([:],.stable,.arm64),([:],.preview,.x86_64)] {
            let value=try pick(row,channel,chip)
            precondition(value == nil)
        }
        for row:[String:Any] in [["filename":"OrbitPad-windows-x64.zip"],["commit":"../../main"],["sha256":"bad"],["size":-1],["version":"0.4.0-beta"]] {
            do { _=try pick(row);fatalError("unsafe release accepted") } catch {}
        }
        let newer=try pick(["build":420,"version":"0.4.10","channel":"stable","arch":"universal","filename":"OrbitPad-0.4.10-macos-universal.dmg"],.stable,.x86_64)!
        let older=BuildInfo(version:"0.4.9",build:411,channel:.preview,chip:.x86_64)
        precondition(newer.newer(than:older) && !current.newer(than:older))
        precondition(!newer.newer(than:BuildInfo(version:"0.4.9",build:411,channel:.development,chip:.x86_64)))
        let info = NSDictionary(contentsOfFile:"Resources/Info.plist")! as! [String:Any]
        let build=BuildInfo.read(info)
        let notes=try JSONDecoder().decode([ChangeLog].self,from:Data(contentsOf:URL(fileURLWithPath:"Resources/Changes.json")))
        precondition(notes.contains { $0.version == build.version && $0.build == build.build && $0.channel == build.channel })
        precondition(notes.allSatisfy { $0.changes.allSatisfy { $0.count == 3 && !$0[1].isEmpty && !$0[2].isEmpty } })
        print("PASS  macOS catalog, version, architecture, channels, download identity and offline notes")
    }
}
