import Foundation
import Darwin

enum Project {
    static let github = "https://github.com/charleszhang309/OrbitPad"
    static let source = "https://raw.githubusercontent.com/charleszhang309/OrbitPad/"
    static let feed = URL(string:source+"refs/heads/macos/port/macos/updates.json")!
    static let repository = URL(string:github)!
    static let issues = URL(string:github+"/issues/new")!
    static let releases = URL(string:github+"/releases")!
    static let guide = URL(string:github+"/blob/macos/port/macos/README.md")!
    static let status = URL(string:github+"/blob/macos/port/macos/docs/STATUS.md")!
    static let license = URL(string:github+"/blob/main/LICENSE")!
}

enum Channel: String, Codable, CaseIterable {
    case stable, preview, development
    var label: String { rawValue.capitalized }
    func title(_ l:Language) -> String {
        switch self {
        case .stable: return l("正式版","Stable")
        case .preview: return l("预览版","Preview")
        case .development: return l("开发版","Development")
        }
    }
}

enum Chip: String, Codable {
    case arm64, x86_64, universal
    static var host: Chip {
        #if arch(arm64)
        return .arm64
        #else
        var translated: Int32 = 0
        var size = MemoryLayout<Int32>.size
        if sysctlbyname("sysctl.proc_translated", &translated, &size, nil, 0) == 0, translated == 1 { return .arm64 }
        return .x86_64
        #endif
    }
    var label: String {
        switch self {
        case .arm64: return "Apple Silicon"
        case .x86_64: return "Intel"
        case .universal: return "Universal"
        }
    }
}

struct BuildInfo: Equatable {
    let version: String
    let build: Int
    let channel: Channel
    let chip: Chip
    static let current = read(Bundle.main.infoDictionary ?? [:])
    static func read(_ d:[String:Any], chip:Chip = .host) -> BuildInfo {
        let version = d["CFBundleShortVersionString"] as? String ?? ""
        let build = Int(d["CFBundleVersion"] as? String ?? "") ?? 0
        let channel = Channel(rawValue:d["OrbitPadChannel"] as? String ?? "") ?? .development
        guard versionParts(version) != nil, build > 0 else {
            return BuildInfo(version:"—",build:0,channel:.development,chip:chip)
        }
        return BuildInfo(version:version,build:build,channel:channel,chip:chip)
    }
    static func versionParts(_ s:String) -> [Int]? {
        let parts=s.split(separator:".",omittingEmptySubsequences:false)
        guard parts.count == 3, parts.allSatisfy({ (1...5).contains($0.count) &&
            $0.allSatisfy({ $0.isASCII && $0.isNumber }) && ($0.count == 1 || $0.first != "0") }) else { return nil }
        return parts.compactMap { Int($0) }
    }
    var title:String { "\(version) \(channel.label)" }
}

struct ChangeLog: Decodable, Identifiable {
    let version:String
    let build:Int
    let channel:Channel
    let changes:[[String]]
    var id:Int { build }
    static let bundled:[ChangeLog] = {
        guard let file=Bundle.main.url(forResource:"Changes",withExtension:"json"),
              let data=try? Data(contentsOf:file),
              let logs=try? JSONDecoder().decode([ChangeLog].self,from:data) else { return [] }
        return logs.filter { $0.changes.allSatisfy { $0.count == 3 } }.sorted { $0.build > $1.build }
    }()
}

struct MacRelease: Decodable, Equatable {
    let platform:String
    let version:String
    let build:Int
    let channel:Channel
    let arch:Chip
    let commit:String
    let filename:String
    let size:Int
    let sha256:String
    let zh:String
    let en:String
    var label:String { "\(version) \(channel.label) · Build \(build)" }

    // A manifest describes an existing immutable file. It cannot supply a URL or launch command.
    var downloadURL:URL? {
        func hex(_ s:String,_ size:Int)->Bool { s.utf8.count == size && s.allSatisfy { "0123456789abcdef".contains($0) } }
        guard platform == "macos", BuildInfo.versionParts(version) != nil, build > 0, channel != .development,
              (1...125_829_120).contains(size), hex(sha256,64), hex(commit,40),
              zh.utf8.count <= 4096, en.utf8.count <= 4096 else { return nil }
        let standard = "OrbitPad-\(version)-macos-\(arch.rawValue).dmg"
        let legacy = channel == .preview && filename == "OrbitPad-\(version)-macOS-preview-\(arch.rawValue).dmg"
        guard filename == standard || legacy else { return nil }
        return URL(string:Project.source+commit+"/macos/downloads/"+filename)
    }
    func newer(than current:BuildInfo) -> Bool {
        guard let v=BuildInfo.versionParts(version),let c=BuildInfo.versionParts(current.version),
              current.channel != .development, build > current.build else { return false }
        return v == c || c.lexicographicallyPrecedes(v)
    }
}

enum MacUpdates {
    static let invalid = Problem("Mac 更新清单无效，未下载任何文件。","Invalid Mac update catalog. Nothing was downloaded.")
    static func latest(_ data:Data,chip:Chip,channel:Channel) throws -> MacRelease? {
        struct Index:Decodable { let format:String; let releases:[MacRelease] }
        guard data.count <= 262144, let feed=try? JSONDecoder().decode(Index.self,from:data),
              feed.format == "orbitpad-macos-updates-1",feed.releases.count <= 512 else { throw invalid }
        let compatible = feed.releases.filter {
            $0.platform == "macos" && ($0.arch == chip || $0.arch == .universal) &&
            ($0.channel == .stable || ($0.channel == .preview && channel == .preview))
        }
        guard compatible.allSatisfy({ $0.downloadURL != nil }) else { throw invalid }
        return compatible.max { a,b in
            if a.version != b.version { return BuildInfo.versionParts(a.version)!.lexicographicallyPrecedes(BuildInfo.versionParts(b.version)!) }
            if a.build != b.build { return a.build < b.build }
            if a.channel != b.channel { return a.channel != .stable }
            return a.arch == .universal && b.arch != .universal
        }
    }
}
