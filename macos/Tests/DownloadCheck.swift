import Foundation

// Offline only. Synthetic bytes and settings live in one disposable test directory.
@main
struct DownloadCheck {
    static func main() throws {
        let fm = FileManager.default
        let root = fm.temporaryDirectory.appendingPathComponent("OrbitPad-DownloadCheck-"+UUID().uuidString)
        try UpdatePolicy.directory(root)
        defer { try? fm.removeItem(at:root) }
        var checks = 0
        func expect(_ ok: Bool) {
            precondition(ok, "download check \(checks + 1)")
            checks += 1
        }
        func reject(_ action: () throws -> Void) {
            do { try action(); preconditionFailure("accepted invalid case \(checks + 1)") }
            catch { checks += 1 }
        }

        let now = Date(timeIntervalSince1970:2_000_000_000)
        expect(UpdatePolicy.due(last:nil, now:now))
        expect(!UpdatePolicy.due(last:now.addingTimeInterval(-86_399), now:now))
        expect(UpdatePolicy.due(last:now.addingTimeInterval(-86_400), now:now))
        expect(UpdatePolicy.due(last:now.addingTimeInterval(90), now:now))

        let current = BuildInfo(version:"0.4.1", build:402, channel:.preview, chip:.arm64)
        let commit = String(repeating:"a", count:40)
        let item = MacRelease(platform:"macos", version:"0.4.2", build:404, channel:.preview, arch:.arm64,
            commit:commit, filename:"OrbitPad-0.4.2-macos-arm64.dmg", size:3,
            sha256:"ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad", zh:"", en:"")
        let url = try UpdatePolicy.source(item,current:current,channel:.preview)
        expect(url.absoluteString == Project.source + commit + "/macos/downloads/" + item.filename)
        reject { _ = try UpdatePolicy.source(item,current:current,channel:.stable) }
        for build in [BuildInfo(version:"0.4.2",build:404,channel:.preview,chip:.arm64),
                      BuildInfo(version:"0.4.3",build:402,channel:.stable,chip:.arm64),
                      BuildInfo(version:"0.4.1",build:402,channel:.stable,chip:.x86_64)] {
            reject { _ = try UpdatePolicy.source(item, current:build, channel:.preview) }
        }
        func accepts(_ location:URL, _ status:Int = 200, _ headers:[String:String] = ["Content-Length":"3"]) -> Bool {
            let http = HTTPURLResponse(url:location,statusCode:status,httpVersion:"HTTP/1.1",headerFields:headers)
            return UpdatePolicy.valid(http,url:url,size:item.size)
        }
        expect(accepts(url))
        expect(!accepts(url,302))
        expect(!accepts(url,206))
        expect(!accepts(url,200,["Content-Length":"4"]))
        expect(!accepts(url,200,["Content-Encoding":"gzip"]))
        expect(!accepts(url,200,["Content-Range":"bytes 0-2/3"]))
        expect(!accepts(URL(string:url.absoluteString+"?other")!))
        expect(!accepts(URL(string:"https://example.invalid/"+item.filename)!))
        expect(!accepts(Project.feed))

        let file = root.appendingPathComponent(item.filename)
        try Data("abc".utf8).write(to:file)
        try UpdatePolicy.verify(file,item:item)
        let link = root.appendingPathComponent("link.dmg")
        try fm.createSymbolicLink(at:link,withDestinationURL:file)
        reject { try UpdatePolicy.verify(link,item:item) }
        for payload in ["abd","ab","abcd"] {
            try Data(payload.utf8).write(to:file)
            reject { try UpdatePolicy.verify(file,item:item) }
        }

        let store = ProfileStore(directory:root)
        expect(try !UpdatePolicy.preserve(store,build:404))
        let original = Data(#"{"futureField":"preserved"}"#.utf8)
        try original.write(to:store.location)
        expect(try UpdatePolicy.preserve(store,build:404))
        expect(try UpdatePolicy.preserve(store,build:404))
        let backups = try fm.contentsOfDirectory(at:store.backups,includingPropertiesForKeys:nil)
        expect(backups.count == 1 && backups[0].lastPathComponent.hasPrefix("before-update-404-"))
        expect(try Data(contentsOf:backups[0]) == original)
        try Data("modified".utf8).write(to:backups[0])
        reject { _ = try UpdatePolicy.preserve(store,build:404) }
        expect(try Data(contentsOf:store.location) == original)
        print("PASS  \(checks) offline update checks and known SHA-256 fixture")
    }
}
