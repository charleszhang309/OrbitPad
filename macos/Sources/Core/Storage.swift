import Foundation

enum ProfileCodec {
    static let maximum = 8 * 1024 * 1024
    static func encoded(_ p: Profile) throws -> Data {
        try p.validate()
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.prettyPrinted,.sortedKeys,.withoutEscapingSlashes]
        let data = try encoder.encode(p)
        guard data.count <= maximum else { throw Problem.invalid }
        return data
    }
    static func decode(_ data: Data) throws -> Profile {
        guard data.count <= maximum else { throw Problem.invalid }
        do {
            var root = try object(data)
            guard root["format"] as? String == "orbitpad-macos-1",
                  let version = root["schema_version"] as? Int, (1...4).contains(version) else { throw Problem.invalid }
            if version < 4 {
                let defaults = try object(JSONEncoder().encode(PadFields()))
                for (k,v) in defaults where root[k] == nil { root[k] = v }
                root["schema_version"] = 4
            }
            let extensions = ["context_rules","site_matching","prompts","assistant","managed","dials","mouseExtras","keepShortClick","excludedApps","pauseFullscreen","pauseShortcut"]
            let missing = extensions.filter {root[$0] == nil}
            if !missing.isEmpty {
                let defaults=try object(JSONEncoder().encode(PadFields()))
                for key in missing {root[key]=defaults[key]}
            }
            let updated = version < 4 || !missing.isEmpty ? try JSONSerialization.data(withJSONObject:root) : data
            let p = try JSONDecoder().decode(Profile.self,from:updated)
            try p.validate()
            return p
        } catch let error as Problem { throw error }
        catch { throw Problem.invalid }
    }
    static func object(_ data: Data) throws -> [String:Any] {
        guard data.count <= maximum, let o = try JSONSerialization.jsonObject(with:data) as? [String:Any] else { throw Problem.invalid }
        return o
    }
    // Explicit import only. Windows paths, actions, macros and direct mappings remain
    // under an inert source document. A native OD action must be in the Mac catalog.
    static func importing(_ data: Data, into base: Profile, app: String) throws -> (Profile,Int) {
        let root = try object(data)
        if root["format"] as? String == "orbitpad-macos-1" { return (try decode(data),0) }
        var p = base
        var disabled = 0
        if root["format"] as? String == "orbitpad-wheel-1" {
            guard let name = root["name"] as? String, name.visible(max:48), let raw = root["slots"] as? [String:Any],
                  Set("8963214750/*".map(String.init)).isSubset(of: Set(raw.keys)),
                  root["style"] == nil || root["style"] is [String:Any],
                  root["macSymbols"] == nil || root["macSymbols"] is [String:String],
                  root["icons"] == nil || root["icons"] is [String:String] else { throw Problem.invalid }
            let i = try p.addWheel(to:app)
            p.layers[i] = try windowsSlots(raw, disabled:&disabled)
            let id = p.titles[i]
            p.wheel_style[id] = try windowsStyle(root["style"] as? [String:Any] ?? [:], fallback:name, count:8)
            if let symbols=root["macSymbols"] as? [String:String] {p.icons[id]=symbols}
            p.unknown["source_" + id] = try JSONDecoder().decode(JSON.self,from:data)
        } else {
            guard root["format"] == nil, let version = root["schema_version"] as? Int, version == 4,
                  let rows = root["layers"] as? [[String:Any]], let titles = root["titles"] as? [String],
                  rows.count == titles.count + 6, rows.count <= 256,
                  let global = root["global_ring"] as? String,
                  let rules = root["rules"] as? [String:[Any]], let extras = root["extras"] as? [String:[Int]],
                  let styles = root["wheel_style"] as? [String:[String:Any]],
                  root["theme"] == nil || root["theme"] is [String:Any],
                  root["icons"] == nil || root["icons"] is [String:[String:String]]
            else { throw Problem.invalid }
            let ids = ["Codex","编辑","浏览器","VS Code","工作区","自定义"] + titles
            let count = (root["theme"] as? [String:Any])?["count"] as? Int ?? 8
            guard ids.contains(global), Set(ids).count == rows.count else { throw Problem.invalid }
            p.context_rules = []; p.site_matching = false
            p.titles = ids; p.layers = []; p.wheel_style = [:]; p.icons = [:]
            p.custom_actions = [:]; p.macros = [:]; p.global_ring = global
            p.dials=[:]; p.mouseExtras=[]; p.managed=[:]; p.assistant = .defaults; p.prompts = .defaults
            p.rules = [:]; p.app_labels = [:]; p.extras = [Layout.global:extras[Layout.global] ?? []]
            for (i,raw) in rows.enumerated() {
                guard Set("8963214750/*".map(String.init)).isSubset(of:Set(raw.keys)) else { throw Problem.invalid }
                p.layers.append(try windowsSlots(raw, disabled:&disabled))
                p.wheel_style[ids[i]] = try windowsStyle(styles[ids[i]] ?? [:], fallback:ids[i], count:count)
            }
            let known = ["chrome":Apps.chrome,"explorer":Apps.finder,"notepad":Apps.textEdit]
            for (key,row) in rules {
                guard row.count == 2, row[0] is Bool, let i = row[1] as? Int, rows.indices.contains(i) else { throw Problem.invalid }
                if let bundle = known[key] {
                    try p.link(bundle,[i]+(extras[key] ?? []))
                    p.app_labels[bundle] = base.appName(bundle)
                }
            }
            for list in extras.values where !list.allSatisfy(rows.indices.contains) { throw Problem.invalid }
            p.unknown["windows_source"] = try JSONDecoder().decode(JSON.self,from:data)
        }
        _ = try encoded(p)
        return (p,disabled)
    }
    private static func windowsSlots(_ raw: [String:Any], disabled: inout Int) throws -> [String:Slot] {
        var slots: [String:Slot] = [:]
        for (k,row) in raw {
            guard Layout.all.contains(k), let pair = row as? [String], pair.count == 2, pair[1].count <= 2048 else { throw Problem.invalid }
            var token = pair[1]
            if !token.isEmpty {
                if let known=Portable.token(token) {token=known}
                else {token="";disabled+=1}
            }
            slots[k] = Slot(token, name:pair[0])
        }
        return slots
    }
    private static func windowsStyle(_ s: [String:Any], fallback: String, count: Int) throws -> Style {
        guard s["count"] == nil || s["count"] is Int, s["accent"] == nil || s["accent"] is String,
              s["colors"] == nil || s["colors"] is [String:String], s["label"] == nil || s["label"] is String else { throw Problem.invalid }
        return Style(Paint(label:s["label"] as? String ?? fallback, count:s["count"] as? Int ?? count,
                           accent:s["accent"] as? String ?? Layout.accents[0], colors:s["colors"] as? [String:String] ?? [:]))
    }
}

struct ProfileStore {
    let directory: URL
    var location: URL { directory.appendingPathComponent("pad.json") }
    var backups: URL { directory.appendingPathComponent("backups", isDirectory:true) }
    private(set) var stamp: Data?
    static var local: ProfileStore {
        let root = FileManager.default.urls(for:.applicationSupportDirectory,in:.userDomainMask)[0]
        let id = Bundle.main.bundleIdentifier ?? ""
        if id.hasSuffix(".Review"), CommandLine.arguments.contains("--review-pages") {
            return ProfileStore(directory:FileManager.default.temporaryDirectory.appendingPathComponent("OrbitPadReview-" + String(getpid())))
        }
        let name = id.hasSuffix(".Review") ? "Review" : id.hasSuffix(".Preview500") ? "Preview500" : "macOS"
        return ProfileStore(directory:root.appendingPathComponent("OrbitPad/" + name,isDirectory:true))
    }
    init(directory: URL) { self.directory = directory }
    static func read(_ url: URL) throws -> Data {
        let info = try url.resourceValues(forKeys:[.fileSizeKey,.isRegularFileKey,.isSymbolicLinkKey])
        guard info.isRegularFile == true, info.isSymbolicLink != true, let size = info.fileSize,
              size <= ProfileCodec.maximum else { throw Problem.invalid }
        let data = try Data(contentsOf:url)
        guard data.count <= ProfileCodec.maximum else { throw Problem.invalid }
        return data
    }
    private func disk() throws -> Data? {
        if FileManager.default.fileExists(atPath:location.path) { return try Self.read(location) }
        return nil
    }
    mutating func load(personal: Bool = false) throws -> Profile {
        let data = try disk()
        stamp = data
        if let data { return try ProfileCodec.decode(data) }
        var p = Profile.fresh()
        if personal {
            p.language = .zh
            p.confirm = .release
            try save(p)
        }
        return p
    }
    private func write(_ data: Data, to url: URL) throws {
        // Set permissions before the commit. No fallible operations after rename.
        let staged = url.deletingLastPathComponent().appendingPathComponent("." + UUID().uuidString)
        let fm = FileManager.default
        guard fm.createFile(atPath:staged.path,contents:nil,attributes:[.posixPermissions:0o600]) else { throw Problem.invalid }
        defer { try? fm.removeItem(at:staged) }
        try data.write(to:staged)
        guard rename(staged.path,url.path) == 0 else { throw POSIXError(POSIXErrorCode(rawValue:errno) ?? .EIO) }
    }
    func snapshot(_ p:Profile) throws {
        try FileManager.default.createDirectory(at:backups,withIntermediateDirectories:true,attributes:[.posixPermissions:0o700])
        try write(ProfileCodec.encoded(p),to:backups.appendingPathComponent("before-import-"+UUID().uuidString+".json"))
    }
    var history: URL { directory.appendingPathComponent("Snapshots",isDirectory:true) }

    struct Snapshot: Identifiable {
        let id: URL
        let micros: Int64
        var date: Date { Date(timeIntervalSince1970:Double(micros)/1e6) }
        let profile: Profile
    }
    func snapshots() throws -> [Snapshot] {
        guard FileManager.default.fileExists(atPath:history.path) else { return [] }
        let folder = try history.resourceValues(forKeys:[.isSymbolicLinkKey,.isDirectoryKey])
        guard folder.isDirectory == true, folder.isSymbolicLink != true else { throw Problem.invalid }
        let files = try FileManager.default.contentsOfDirectory(at:history,includingPropertiesForKeys:nil)
        return files.sorted { $0.lastPathComponent > $1.lastPathComponent }.compactMap { file in
            let parts = file.deletingPathExtension().lastPathComponent.split(separator:"_",maxSplits:1)
            guard file.pathExtension == "json", parts.count == 2,
                  parts[0].utf8.count == 16, parts[0].utf8.allSatisfy({ (48...57).contains($0) }),
                  let micros = Int64(parts[0]),
                  UUID(uuidString:String(parts[1])) != nil,
                  let profile = try? ProfileCodec.decode(Self.read(file)) else { return nil }
            return Snapshot(id:file,micros:micros,profile:profile)
        }
    }

    mutating func save(_ profile: Profile) throws {
        let data = try ProfileCodec.encoded(profile)
        let fm = FileManager.default
        guard try disk() == stamp else { throw Problem.conflict }
        try fm.createDirectory(at:directory, withIntermediateDirectories:true, attributes:[.posixPermissions:0o700])
        guard stamp != data else { return }
        var created: URL?
        var expired: [URL] = []
        if let old = stamp {
            if (try? ProfileCodec.decode(old)) != nil {
                try fm.createDirectory(at:history,withIntermediateDirectories:true,attributes:[.posixPermissions:0o700])
                let prior = try snapshots()
                expired = prior.dropFirst(9).map(\.id)
                let micros = max(Int64(Date().timeIntervalSince1970 * 1e6),(prior.first?.micros ?? 0)+1)
                let file = history.appendingPathComponent("\(micros)_\(UUID().uuidString).json")
                try write(old,to:file)
                created = file
            } else {
                // Explicit recovery only. Preserve corrupt bytes outside normal history.
                try fm.createDirectory(at:backups,withIntermediateDirectories:true,attributes:[.posixPermissions:0o700])
                try write(old,to:backups.appendingPathComponent("damaged-"+UUID().uuidString+".bin"))
            }
        }
        do {
            guard try disk() == stamp else { throw Problem.conflict }
            try write(data,to:location)
        } catch {
            if let created { try? fm.removeItem(at:created) }
            throw error
        }
        stamp = data
        for old in expired { try? fm.removeItem(at:old) }
    }
    func export(_ profile: Profile, to url: URL) throws {
        guard url.resolvingSymlinksInPath().standardizedFileURL != location.resolvingSymlinksInPath().standardizedFileURL else { throw Problem.conflict }
        try write(ProfileCodec.encoded(profile),to:url)
    }
}

struct Draft {
    private(set) var base: Profile
    private(set) var value: Profile
    // Recovery authorization follows undo/redo. Editing the temporary fallback
    // must never authorize replacing the unreadable profile on disk.
    struct Revision {
        var profile: Profile
        let restored: Bool
    }
    private(set) var restored = false
    private(set) var past: [Revision] = []
    private(set) var future: [Revision] = []
    private var revision: Revision { Revision(profile:value,restored:restored) }
    private var editing = ""
    init(_ profile: Profile) { base = profile; value = profile }
    var dirty: Bool { restored || base != value }
    mutating func change(group: String = "", recovery: Bool = false, _ transform: (inout Profile) throws -> Void) rethrows {
        var next = value
        try transform(&next)
        guard next != value || (recovery && !restored) else { return }
        if group.isEmpty || group != editing {
            past.append(revision)
            if past.count > 40 { past.removeFirst() }
        }
        if recovery { restored = true }
        editing = group
        future.removeAll()
        value = next
    }
    mutating func undo() {
        guard let previous = past.popLast() else { return }
        editing = ""
        future.append(revision)
        value = previous.profile
        restored = previous.restored
    }
    mutating func redo() {
        guard let next = future.popLast() else { return }
        editing = ""
        past.append(revision)
        value = next.profile
        restored = next.restored
    }
    mutating func apply(to store: inout ProfileStore) throws {
        try store.save(value)
        self = Draft(value)
    }
    mutating func master(mouse: Bool, on: Bool, store: inout ProfileStore) throws {
        func set(_ p: inout Profile) { if mouse { p.mouse_enabled = on } else { p.keyboard_enabled = on } }
        var saved = base
        set(&saved)
        try store.save(saved)
        base = saved
        set(&value)
        for i in past.indices { set(&past[i].profile) }
        for i in future.indices { set(&future[i].profile) }
    }
    mutating func replace(_ imported: Profile, recovery: Bool = false) throws {
        try imported.validate()
        let mouse = base.mouse_enabled, keyboard = base.keyboard_enabled
        change(recovery:recovery) {
            let optIn = $0.site_matching
            $0 = imported
            $0.site_matching = optIn && imported.site_matching
            $0.mouse_enabled = mouse
            $0.keyboard_enabled = keyboard
        }
    }
}
