import Foundation

@main
enum SessionTests {
    static func main() throws {
        precondition(SessionPolicy.needsWelcome(saved:false,draft:false,previous:false))
        for state in [(true,false,false),(false,true,false),(false,false,true)] {
            precondition(!SessionPolicy.needsWelcome(saved:state.0,draft:state.1,previous:state.2))
        }
        var original = Profile.fresh(language:.zh)
        original.confirm = .release
        var raw = try ProfileCodec.object(ProfileCodec.encoded(original))
        for key in ["excludedApps","pauseFullscreen","pauseShortcut","mouseExtras","keepShortClick","dials"] {
            raw.removeValue(forKey:key)
        }
        var p = try ProfileCodec.decode(JSONSerialization.data(withJSONObject:raw))
        precondition(p == original && p.mouse_hold_ms == 400 && p.mouse_button == .forward)
        try p.setWelcomeWheel(-1,for:Apps.chrome,original:original)
        precondition(p.rules[Apps.chrome] == nil && original.rules[Apps.chrome] != nil)
        try p.setWelcomeWheel(3,for:Apps.chrome,original:original)
        precondition(p.indices(Apps.chrome) == [3,1,0])
        var policy = SessionPolicy()
        precondition(policy.reason(p,bundle:Apps.chrome,fullscreen:true) == nil)
        p.excludedApps = [Apps.chrome]
        p.pauseFullscreen = true
        p.pauseShortcut = "Ctrl+Opt+Shift+Space"
        try p.validate()
        precondition(policy.reason(p,bundle:Apps.chrome,fullscreen:false) == .excluded)
        precondition(policy.reason(p,bundle:Apps.safari,fullscreen:true) == .fullscreen)
        policy.manual = true
        precondition(policy.reason(p,bundle:Apps.safari,fullscreen:false) == .manual)
        policy.inactive = true
        precondition(policy.reason(p,bundle:"",fullscreen:false) == .inactive)
        policy.inactive = false
        precondition(policy.reason(p,bundle:"",fullscreen:false) == .manual)
        policy.manual = false
        precondition(policy.reason(p,bundle:Apps.safari,fullscreen:false) == nil)
        policy.practice = true
        precondition(policy.reason(p,bundle:"",fullscreen:false) == .practice)
        var conflict = p
        conflict.pauseShortcut = "Ctrl+Opt+Space"
        precondition((try? conflict.validate()) == nil)
        let fm = FileManager.default
        let dir = fm.temporaryDirectory.appendingPathComponent(UUID().uuidString)
        defer { try? fm.removeItem(at:dir) }
        var store = ProfileStore(directory:dir)
        try store.save(p)
        try store.save(p)
        let empty = try store.snapshots()
        precondition(empty.isEmpty)
        for i in 1...13 {
            p.scale = 100 + i
            try store.save(p)
        }
        let items = try store.snapshots()
        precondition(items.map { $0.profile.scale } == Array((103...112).reversed()))
        let saved = try ProfileStore.read(store.location)
        var draft = Draft(p)
        try draft.replace(items[0].profile)
        precondition(draft.value.scale == 112 && draft.base.scale == 113)
        draft.undo()
        precondition(!draft.dirty)
        draft.redo()
        precondition(draft.dirty)
        let unchanged = try ProfileStore.read(store.location)
        precondition(unchanged == saved)
        // Invalid timestamps are not managed history, even with a valid payload.
        let unmanaged = store.history.appendingPathComponent("9223372036854775807_"+UUID().uuidString+".json")
        try saved.write(to:unmanaged)
        let displaced = dir.appendingPathComponent("prior")
        try fm.moveItem(at:store.history,to:displaced)
        try Data().write(to:store.history)
        precondition((try? draft.apply(to:&store)) == nil)
        let after = try ProfileStore.read(store.location)
        precondition(after == saved && draft.dirty)
        try fm.removeItem(at:store.history)
        try fm.moveItem(at:displaced,to:store.history)
        let preserved = try store.snapshots()
        precondition(preserved.map(\.id) == items.map(\.id))
        try Data("{}".utf8).write(to:items[0].id)
        let valid = try store.snapshots()
        precondition(valid.count == 9 && valid.first?.profile.scale == 111)
        try draft.apply(to:&store)
        let applied = try store.load()
        precondition(applied.scale == 112 && fm.fileExists(atPath:unmanaged.path))
        var damaged = Draft(original)
        damaged.change { $0.scale = 118 }
        try damaged.replace(p,recovery:true)
        precondition(damaged.restored)
        damaged.undo()
        precondition(!damaged.restored && damaged.dirty)
        damaged.redo()
        precondition(damaged.restored)
        damaged.undo()
        damaged.change { $0.scale = 109 }
        precondition(!damaged.restored && damaged.future.isEmpty)
        var same = Draft(original)
        try same.replace(original,recovery:true)
        precondition(same.dirty && same.restored)
        same.undo()
        precondition(!same.restored && !same.dirty)
        same.redo()
        precondition(same.restored)
        let corrupt = Data("{}".utf8)
        try corrupt.write(to:store.location)
        precondition((try? store.load()) == nil)
        try same.apply(to:&store)
        let recovered = try store.load()
        let backups = try fm.contentsOfDirectory(at:store.backups,includingPropertiesForKeys:nil)
        let preservedBytes = try Data(contentsOf:backups[0])
        precondition(recovered == original && !same.restored && preservedBytes == corrupt)
        print("PASS welcome, migration, pause, exclusions, history, rollback, undo and redo")
    }
}
