import Foundation
import CryptoKit

@main
enum GalleryChecks {
    static func main() async throws {
        let temp = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
        defer {try? FileManager.default.removeItem(at:temp)}
        var store = ProfileStore(directory:temp)
        let base = Profile.fresh(language:.en), app = Apps.chrome
        var legacy = try ProfileCodec.object(ProfileCodec.encoded(base))
        legacy["schema_version"] = 3
        legacy.removeValue(forKey:"managed")
        let migrated = try ProfileCodec.decode(JSONSerialization.data(withJSONObject:legacy))
        precondition(migrated == base)
        let entries = WheelTemplate.bundled(.en)
        precondition(entries.count == 14)
        for item in entries { _ = try base.staging(item,app:app) }
        var first = try base.staging(entries[0],app:app)
        let i = first.layers.count-1
        first.layers[i]["8"] = Slot("OD:save",name:"Edited")
        try first.link(Apps.safari,[i])
        first.unknown["keyboard_rings"] = .object([app:.array([.string(first.titles[i])])])
        while first.indices(app).count < 6 { _ = try first.addWheel(to:app) }
        precondition((try? first.staging(entries[1],app:app)) == nil)
        precondition((try? first.staging(entries[0],app:app,replacing:i)) == nil)
        var newer = entries[0]
        newer.stamp.version = 2
        let next = try first.staging(newer,app:app,replacing:i)
        let j = next.layers.count-1
        precondition(next.indices(app) == first.indices(app).map {$0 == i ? j : $0})
        precondition(next.indices(Apps.safari) == [i] && next.unknown == first.unknown)
        precondition(next.slot(i,"8").name == "Edited" && next.slot(j,"8").token == "OD:copy")
        let detached = try next.detaching(j,app:app)
        precondition(detached.indices(app).count == 5 && detached.layers == next.layers)
        precondition((try? next.detaching(i,app:Apps.safari)) == nil)
        let publicData = try Portable.export(next,index:j)
        precondition(!String(decoding:publicData,as:UTF8.self).contains("gallery"))
        var draft = Draft(first)
        try draft.replace(next)
        draft.undo()
        precondition(draft.value == first)
        draft.redo()
        try draft.apply(to:&store)
        var restart = ProfileStore(directory:temp)
        let restored = try restart.load()
        precondition(restored == next)
        var filter = GalleryFilter(category:.updates,query:"editing",selection:newer.id)
        precondition(filter.rows([newer],first,app).first?.id == newer.id)
        let bad = try? await WheelTemplate.online(.en) { _ in throw URLError(.notConnectedToInternet) }
        precondition(bad == nil)
        let fake = PackIndex.Entry(id:"office",name:"Test",version:1,sha256:String(repeating:"0",count:64))
        precondition((try? PluginPack.read(Data("{}".utf8),entry:fake)) == nil)
        precondition((try? PackIndex.read(Data(count:150001))) == nil)
        if CommandLine.arguments.count > 1 {
            let dir = URL(fileURLWithPath:CommandLine.arguments[1])
            func read(_ file:String) throws -> Data {try Data(contentsOf:dir.appendingPathComponent(file))}
            filter = GalleryFilter(category:.office,query:"Exc",selection:"office:Excel")
            let online = try await WheelTemplate.online(.en,fetch:read)
            let matches = filter.rows(entries+online,base,app)
            precondition(matches.count == 1 && matches[0].id == filter.selection && online.count == 12)
            for item in online {
                if item.stamp.name == "Access" {
                    precondition(!item.wheel.hasAssignedActions && !item.available && item.disabled.count == 12)
                    precondition((try? base.staging(item,app:app)) == nil)
                }
                else {_ = try base.staging(item,app:app)}
            }
            var raw = try ProfileCodec.object(read("kine-office.json"))
            var rows = raw["profiles"] as! [[String:Any]]
            var keys = rows[0]["keys"] as! [String:[String]]
            keys["*"] = ["Hidden","Ctrl+F13"]
            rows[0]["keys"] = keys
            raw["profiles"] = rows
            let bytes = try JSONSerialization.data(withJSONObject:raw)
            let hash = SHA256.hash(data:bytes).map {String(format:"%02x",$0)}.joined()
            let item = PackIndex.Entry(id:"office",name:"Microsoft Office",version:1,sha256:hash)
            precondition((try? PluginPack.read(bytes,entry:item)) == nil)
        }
        print("Gallery: migration, catalog, filters, integrity, links, undo, save and restart passed")
        try portable(base,temp)
    }

    static func portable(_ base:Profile,_ temp:URL) throws {
        let output = CommandLine.arguments.count > 2 ? URL(fileURLWithPath:CommandLine.arguments[2]) : temp.appendingPathComponent("fixtures")
        try FileManager.default.createDirectory(at:output,withIntermediateDirectories:true)
        let ids = Portable.aliases.values.sorted()
        var n = 0
        let long = String(repeating:"测",count:46)+"🚀A"
        let png = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII="
        for (count,order) in zip(Layout.counts,["8624","893217","89632147","8a9632b147","8a96c32b14d7"]) {
            var p = base
            p.layers[0] = [:]
            precondition(Layout.keys(count).joined() == order)
            for k in Layout.keys(count)+["5"] {
                p.layers[0][k] = Slot(ids[n % ids.count],name:"测试 Key \(n)")
                n += 1
            }
            p.icons["common"] = ["8":"star.fill"]
            p.wheel_style["common"] = Style(Paint(label:long,count:count,accent:"#386655",colors:["8":"#ABCDEF"],
                                                pngIcons:["6":png],extensions:["org.example":.string("双端 🚀")]))
            let data = try Portable.export(p,index:0,includeExtensions:true)
            let (q,disabled) = try ProfileCodec.importing(data,into:base,app:Layout.global)
            let i = q.layers.count-1
            var store = ProfileStore(directory:temp.appendingPathComponent("wheel-\(count)"))
            try store.save(q)
            var restart = ProfileStore(directory:store.directory)
            let loaded = try restart.load()
            let roundTrip = try Portable.export(loaded,index:i,includeExtensions:true)
            precondition(roundTrip == data && disabled == 0)
            try roundTrip.write(to:output.appendingPathComponent("wheel-\(count).json"))
            let normal = try Portable.export(loaded,index:i)
            precondition(!String(decoding:normal,as:UTF8.self).contains("extensions"))
            if count != 4 {continue}
            var copy = q
            for suffix in [" 2"," 3"] {
                copy = try ProfileCodec.importing(data,into:copy,app:Layout.global).0
                precondition(copy.title(copy.layers.count-1) == String(repeating:"测",count:46)+suffix)
            }
            var doc = try ProfileCodec.object(data)
            var slots = doc["slots"] as! [String:[String]]
            slots["8"] = ["强制刷新","OD:reload"]
            slots["*"] = ["Future","OD:future"]
            slots["/"] = ["Windows","Ctrl+Shift+R"]
            slots["6"] = ["Win","OD:maximize"]
            doc["slots"] = slots
            let special = try JSONSerialization.data(withJSONObject:doc,options:[.prettyPrinted,.sortedKeys])
            try special.write(to:output.appendingPathComponent("incoming-windows.json"))
            let (blocked,total) = try ProfileCodec.importing(special,into:base,app:Layout.global)
            precondition(total == 4 && blocked.slot(i,"8") == Slot("",name:"强制刷新"))
            var specialStore = ProfileStore(directory:temp.appendingPathComponent("disabled"))
            try specialStore.save(blocked)
            var reopened = ProfileStore(directory:specialStore.directory)
            try Portable.export(reopened.load(),index:i,includeExtensions:true).write(to:output.appendingPathComponent("returned-disabled.json"))
            for token in ["OD:dial_volume","OM:x","OP:P1","OX:x","OR:x","OW:x","OS:x","LR:P","MK:Cmd+C","Ctrl+F13","Ctrl+C>Ctrl+V","/bin/test","OD:bad!"] {
                slots["*"] = ["Hidden",token]
                doc["slots"] = slots
                precondition((try? Portable.parse(doc)) == nil)
            }
            doc = try ProfileCodec.object(data)
            for (k,v) in [("slots",[:] as Any),("style",["count":4.5]),("macSymbols",["8":"../x"]),("icons",["8":"AAAA"]),
                          ("extensions",["bad":"x"]),("extensions",["org.example":String(repeating:"汉",count:2800)])] as [(String,Any)] {
                var invalid = doc
                invalid[k] = v
                precondition((try? Portable.parse(invalid)) == nil)
            }
            var dirty = Draft(base)
            dirty.change { $0.layers[0]["8"] = Slot("OD:save") }
            let before = dirty.value
            do {try dirty.change { $0 = try ProfileCodec.importing(Data(data.dropLast()),into:$0,app:Layout.global).0 };preconditionFailure()} catch {}
            precondition(dirty.value == before)
            p.layers[0]["*"] = Slot("OD:save",name:"PRIVATE")
            p.layers[0]["6"] = Slot("OM:PRIVATE")
            let (anonymous,omitted) = try Portable.shareCopy(p,index:0)
            let text = String(decoding:anonymous,as:UTF8.self)
            precondition(Set(omitted) == ["*","6"] && !["PRIVATE","macSymbols","extensions","测试",png].contains(where:text.contains))
            p.layers[0] = ["*":Slot("OD:copy")]
            precondition((try? Portable.shareCopy(p,index:0)) == nil)
        }
        precondition(n >= 35 && Set(ids).count == 35)
        print("Portable: 35 actions, five layouts, disabled slots, PNG, extensions, privacy, rollback and reload passed")
    }
}
