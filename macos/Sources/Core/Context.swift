import Foundation

enum SiteHost {
    static let browsers = [Apps.safari, Apps.chrome, "com.microsoft.edgemac"]

    static func domain(_ raw: String) -> String? {
        var name = raw.lowercased().precomposedStringWithCanonicalMapping
        if name.last == "." { name.removeLast() }
        guard name.utf8.count <= 253, name.contains("."),
              name.allSatisfy({ $0.isLetter || $0.isNumber || ".-".contains($0) }) else { return nil }
        if !name.utf8.allSatisfy({ $0 < 128 }) {
            var parts = URLComponents()
            parts.host = name
            guard let ascii = parts.url?.host, URLComponents(string:"https://" + ascii)?.host == name else { return nil }
            name = ascii
        }
        guard name.utf8.count <= 253, name.split(separator:".",omittingEmptySubsequences:false).allSatisfy({
            (1...63).contains($0.count) && $0.first != "-" && $0.last != "-" &&
            $0.allSatisfy { $0.isASCII && ($0.isLetter || $0.isNumber || $0 == "-") }
        }) else { return nil }
        return name
    }

    // Strip the path before any normalization. Never cache the source address.
    static func parse(_ address: String) -> String? {
        guard address.utf8.count <= 8192, !address.contains("\\"),
              !address.unicodeScalars.contains(where:CharacterSet.controlCharacters.contains) else { return nil }
        let prefix = address.prefix(8).lowercased()
        let origin = address.dropFirst(prefix.hasPrefix("https://") ? 8 : prefix.hasPrefix("http://") ? 7 : 0)
            .prefix { !"/?#".contains($0) }.split(separator:":",omittingEmptySubsequences:false)
        guard origin.count == 1 || (origin.count == 2 && origin[1].count <= 5 &&
            origin[1].allSatisfy({ $0.isNumber }) && (UInt16(origin[1]) ?? 0) > 0) else { return nil }
        return domain(String(origin[0]))
    }

    static func matches(_ expected: String, _ actual: String) -> Bool {
        expected == actual || (expected == "www.bilibili.com" && actual == "bilibili.com")
    }
}

enum ContextMode: String, Codable, CaseIterable {
    case contains, title, `class`, host, domain
    var site: Bool { self == .host || self == .domain }
    func label(_ l: Language) -> String {
        switch self {
        case .contains: return l("标题包含","Title contains")
        case .title: return l("标题完全匹配","Exact title")
        case .class: return l("窗口类型","Window type")
        case .host: return l("精确域名","Exact domain")
        case .domain: return l("域名及子域名","Domain and subdomains")
        }
    }
}

struct ContextRule: Codable, Equatable {
    var app: String
    var mode: ContextMode
    var value: String
    var ring: String
    var enabled = true

    static func clean(_ text: String) -> String {
        text.filter { $0.unicodeScalars.first?.properties.generalCategory != .format }
            .trimmingCharacters(in:.whitespacesAndNewlines)
    }
    func normalized() throws -> Self {
        var row = self
        row.app = app.trimmingCharacters(in:.whitespacesAndNewlines)
        row.value = Self.clean(value)
        if mode.site {
            guard row.app.isEmpty || SiteHost.browsers.contains(row.app),
                  let host = SiteHost.domain(row.value) else {
                throw Problem("请只填写域名，例如 github.com。","Enter a bare domain such as github.com.")
            }
            row.value = host
        } else {
            guard row.app.isBundleID, row.value.visible(max:256),
                  row.value.rangeOfCharacter(from:.controlCharacters) == nil else {
                throw Problem("请填写应用 Bundle ID 和 1–256 个字符的单行条件。","Enter a bundle ID and a single line of 1–256 characters.")
            }
        }
        return row
    }
    func covers(_ host: String) -> Bool {
        mode.site && (value == host || (mode == .domain && host.hasSuffix("." + value)))
    }
}

extension Record where Fields == PadFields {
    func validateContext() throws {
        guard self.context_rules.count <= 128 else {
            throw Problem("窗口和网站规则合计最多 128 条。","Up to 128 window and site rules combined.")
        }
        var seen = Set<[String]>()
        for row in self.context_rules {
            guard try row.normalized() == row, self.titles.contains(row.ring) else { throw Problem.invalid }
            guard seen.insert([row.app,row.mode.rawValue,row.value.lowercased()]).inserted else {
                throw Problem("已有相同条件，请编辑原规则。","This condition exists. Edit the original rule.")
            }
        }
        for style in self.wheel_style.values {
            if let host = style.web_preset, WebWheel(rawValue:host) == nil { throw Problem.invalid }
        }
    }

    func candidates(_ bundle: String) -> [ContextRule] {
        guard self.global_follow, !bundle.isEmpty, !self.excludedApps.contains(bundle) else { return [] }
        return self.context_rules.filter {
            $0.enabled && ($0.app.isEmpty || $0.app == bundle) &&
            (!$0.mode.site || (self.site_matching && SiteHost.browsers.contains(bundle)))
        }
    }

    func matching(_ bundle: String, title: String, kind: String, host: String) -> ContextRule? {
        let rows = candidates(bundle)
        var alias: ContextRule?
        for row in rows where row.mode.site {
            if row.covers(host) { return row }
            if alias == nil, self.wheel_style[row.ring]?.web_preset == row.value,
               SiteHost.matches(row.value,host) { alias = row }
        }
        if let alias { return alias }
        let text = ContextRule.clean(title).lowercased()
        return rows.first { row in
            switch row.mode {
            case .contains: return text.contains(row.value.lowercased())
            case .title: return text == row.value.lowercased()
            case .class: return kind.lowercased() == row.value.lowercased()
            default: return false
            }
        }
    }

    func startWheel(group: String, fixed: String, match: ContextRule?, last: Int?) -> ([Int],Int) {
        var list = indices(group)
        if let id = fixed.isEmpty ? match?.ring : fixed, let i = self.titles.firstIndex(of:id) {
            if !list.contains(i) { list = [i] + list.prefix(5) }
            return (list,i)
        }
        if group != Layout.global, let last, list.contains(last) { return (list,last) }
        return (list,list[0])
    }

    func designIndices(_ app: String) -> [Int] {
        var list = indices(app)
        for row in self.context_rules where row.app == app ||
            (row.app.isEmpty && SiteHost.browsers.contains(app)) || app == Layout.global {
            if let i = self.titles.firstIndex(of:row.ring), !list.contains(i) { list.append(i) }
        }
        return list
    }
}

struct PreviewState {
    struct Result {
        let app: String
        let name: String
        let title: String
        let kind: String
        let host: String
    }
    private(set) var ticket = 0
    private(set) var remaining = 0
    private(set) var result: Result?
    private(set) var failed = false
    static let lifetime = 60
    mutating func clear() {
        ticket &+= 1
        remaining = 0
        result = nil
        failed = false
    }
    mutating func start() {
        clear()
        remaining = 3
    }
    mutating func tick(_ id: Int) -> Bool {
        guard id == ticket, remaining > 0 else { return false }
        remaining -= 1
        return remaining == 0
    }
    mutating func finish(_ id: Int, _ sample: Result?) {
        guard id == ticket else { return }
        result = sample
        failed = sample == nil
    }
    mutating func expire(_ id: Int) {
        if id == ticket { clear() }
    }
}
