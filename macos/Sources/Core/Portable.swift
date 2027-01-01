import Foundation
import ImageIO

/// Data shared with Windows v0.6.0. Only identifiers present in both catalogs
/// opt in. A newly added local command never becomes public automatically.
enum Portable {
    static let aliases: [String:String] = [
        "edit.copy":"OD:copy", "edit.paste":"OD:paste", "edit.cut":"OD:cut",
        "edit.undo":"OD:undo", "edit.redo":"OD:redo", "edit.select_all":"OD:select",
        "edit.find":"OD:find", "edit.save":"OD:save", "edit.print":"OD:print",
        "edit.paste_plain":"OD:plain", "edit.line_start":"OD:line_home", "edit.line_end":"OD:line_end",
        "edit.bold":"OD:bold", "edit.italic":"OD:italic", "edit.underline":"OD:underline",
        "window.minimize":"OD:minimize",
        "browser.new_tab":"OD:tab", "browser.next_tab":"OD:tab_next", "browser.previous_tab":"OD:tab_prev",
        "browser.address_bar":"OD:address", "browser.refresh":"OD:refresh", "browser.reopen_tab":"OD:reopen",
        "browser.back":"OD:back", "browser.forward":"OD:forward", "browser.bookmark":"OD:bookmark",
        "browser.zoom_in":"OD:zoom_in", "browser.zoom_out":"OD:zoom_out",
        "browser.history":"OD:history", "browser.downloads":"OD:downloads",
        "files.parent":"OD:up", "files.properties":"OD:properties", "files.new_folder":"OD:folder",
        "wheel.previous":"OD:prev_ring", "wheel.next":"OD:next_ring", "wheel.edit":"OD:edit"
    ]
    private static let shared = Set(aliases.values)

    static func token(_ raw: String) -> String? {
        let id = aliases[raw] ?? raw
        return shared.contains(id) && Catalog.byID[id] != nil ? id : nil
    }

    // Python name_of measures Unicode code points and uses str.isprintable().
    // Refuse path separators even in display labels. Never echo rejected content.
    private static func publicName(_ value: String, limit: Int, outgoing: Bool = true) throws -> String {
        let text = value.trimmingCharacters(in:CharacterSet(charactersIn:" "))
        guard !outgoing || !text.contains("/"), !text.contains("\\") else {
            throw Problem("公开圆盘名称和扇区标签不能包含路径或斜杠。请先在副本中改名。",
                          "Public wheel names and labels cannot include paths or slashes. Rename them in a copy.")
        }
        guard (1...limit).contains(text.unicodeScalars.count), text.unicodeScalars.allSatisfy({ scalar in
            switch scalar.properties.generalCategory {
            case .control,.format,.privateUse,.surrogate,.unassigned,.lineSeparator,.paragraphSeparator: return false
            case .spaceSeparator: return scalar == " "
            default: return true
            }
        }) else {
            throw Problem("共享盘名称需为 1–48 个可见字符，每个扇区标签限 1–12 个。请先在副本中改名。",
                          "Use 1–48 printable characters for the wheel name and 1–12 per sector. Rename them in a copy.")
        }
        return text
    }

    private static func label(for id: String, language: Language) -> String {
        guard let action = Catalog.byID[id] else { return language("未分配","Unassigned") }
        // The English labels in the Mac catalog include an application prefix.
        if language == .en && id == "OD:history" { return "History" }
        if language == .en && id == "OD:downloads" { return "Downloads" }
        return action.title(language)
    }

    static func export(_ p: Profile, index: Int, includeExtensions: Bool = false) throws -> Data {
        guard p.titles.indices.contains(index), p.layers.indices.contains(index) else { throw Problem.missing }
        let wheel = p.titles[index], style = p.style(index), symbols = p.icons[wheel] ?? [:]
        guard Layout.counts.contains(style.count), style.accent.isHex,
              style.colors.allSatisfy({ Layout.all.contains($0.key) && $0.value.isHex }),
              symbols.allSatisfy({ Layout.all.contains($0.key) && $0.value.isSymbol }),
              Set(p.layers[index].keys).isSubset(of:Layout.all) else { throw Problem.invalid }

        // Include even hidden slots. Shrinking a wheel must not bypass the local-action check.
        // Windows requires the twelve legacy positions, plus a–d for the larger layouts.
        var slots = [String:[String]]()
        for key in Layout.all.sorted() {
            let slot = p.slot(index,key)
            guard let action = slot.token.isEmpty ? "" : token(slot.token) else {
                throw Problem("位置 \(key) 有本地或不兼容动作。共享盘不能包含调节器、宏、提示词、路径、快捷键、子盘或插件。请在副本中更换该动作。",
                              "Slot \(key) has a local or unsupported action. Replace adjusters, macros, prompts, paths, shortcuts, child wheels and plug-ins in a copy before sharing.")
            }
            let name = slot.name.isEmpty ? label(for:action,language:p.language) : slot.name
            slots[key] = [try publicName(name,limit:12),action]
        }

        // Construct the public document from scratch. Neither backup data, unknown
        // extension fields nor an archived source profile may cross this boundary.
        let paint: [String:Any] = ["count":style.count,"accent":style.accent,"colors":style.colors]
        var document: [String:Any] = [
            "format":"orbitpad-wheel-1", "name":try publicName(p.title(index),limit:48),
            "slots":slots, "style":paint, "icons":style.pngIcons ?? [:]
        ]
        try validateExtras(style)
        if includeExtensions, let extra = style.extensions {
            document["extensions"] = try JSONSerialization.jsonObject(with:JSONEncoder().encode(extra))
        }
        if !symbols.isEmpty { document["macSymbols"] = symbols }
        let data = try JSONSerialization.data(withJSONObject:document,options:[.prettyPrinted,.sortedKeys,.withoutEscapingSlashes])
        guard data.count <= 1_024 * 1_024 else { throw Problem.invalid }
        return data
    }
}

extension Record where Fields == PadFields {
    func uniqueTitle(_ proposed:String, excluding:Int? = nil) -> String {
        let used = Set(self.titles.indices.filter { $0 != excluding }.map { title($0) }).union(self.titles)
        var n = 1, name = proposed
        while used.contains(name) {
            n += 1
            let suffix = " \(n)"
            name = String(proposed.unicodeScalars.prefix(48-suffix.count)).trimmingCharacters(in:.whitespaces) + suffix
        }
        return name
    }
}

// Match Python json.dumps(ensure_ascii=True) including spaces after commas and colons.
private extension JSON {
    var wireSize:Int {
        switch self {
        case .null: return 4
        case .bool(let b): return b ? 4 : 5
        case .number(let n): return NSDecimalNumber(decimal:n).stringValue.utf8.count
        case .string(let s):
            return s.utf16.reduce(2) { size,c in
                switch c {
                case 8,9,10,12,13,34,92: return size+2
                case 32...126: return size+1
                default: return size+6
                }
            }
        case .array(let a): return a.reduce(a.isEmpty ? 2 : 0) { $0 + $1.wireSize + 2 }
        case .object(let o): return o.reduce(o.isEmpty ? 2 : 0) { $0 + JSON.string($1.key).wireSize + $1.value.wireSize + 4 }
        }
    }
}

struct IncomingWheel:Identifiable {
    let id = UUID()
    let snapshot:WheelSnapshot
    let disabled:[String:String]
}

extension Portable {
    static func validateExtras(_ style:Style) throws {
        if let stamp = style.gallery {
            guard stamp.version > 0,stamp.name.visible(max:48),
                  ![.all,.installed,.updates].contains(stamp.group) else {throw Problem.invalid}
        }
        if let e = style.extensions {
            guard e.keys.allSatisfy({ $0.wholeMatch(of: #/[A-Za-z0-9_-]+(?:\.[A-Za-z0-9_-]+)+/#) != nil }),
                  JSON.object(e).wireSize <= 16384 else {
                throw Problem("扩展需使用命名空间，编码后最多 16 KiB。","Extensions require namespaced keys and at most 16 KiB encoded.")
            }
        }
        for (key,value) in style.pngIcons ?? [:] {
            guard Layout.all.contains(key), value.utf8.count <= 40000, let data = Data(base64Encoded:value),
                  data.starts(with:[137,80,78,71,13,10,26,10]),
                  let src = CGImageSourceCreateWithData(data as CFData,nil),
                  let props = CGImageSourceCopyPropertiesAtIndex(src,0,nil) as? [CFString:Any],
                  let w = props[kCGImagePropertyPixelWidth] as? Int, let h = props[kCGImagePropertyPixelHeight] as? Int,
                  (1...64).contains(w), (1...64).contains(h),
                  CGImageSourceCreateImageAtIndex(src,0,[kCGImageSourceShouldCacheImmediately:true] as CFDictionary) != nil,
                  CGImageSourceGetStatusAtIndex(src,0) == .statusComplete else { throw Problem.invalid }
        }
    }

    static func windowsChord(_ raw:String) -> Bool {
        if raw.isEmpty { return true }
        let parts = raw.lowercased().components(separatedBy:"+").map { $0.trimmingCharacters(in:.whitespaces) }
        let mods = Set(parts.dropLast())
        guard let key = parts.last, mods.count == parts.count-1, mods.isSubset(of:["ctrl","alt","shift"]),
              !(mods == ["ctrl","alt"] && key == "space"), !(mods == ["alt"] && ["tab","f4"].contains(key)) else {return false}
        if ["home","end","left","right","up","down","pageup","pagedown"].contains(key) ||
            (1...12).contains(where:{key == "f\($0)"}) {return true}
        return !mods.isEmpty && (["space","tab"].contains(key) ||
            key.count == 1 && "abcdefghijklmnopqrstuvwxyz0123456789/-=,.[]".contains(key))
    }

    static func parse(_ root:[String:Any]) throws -> IncomingWheel {
        guard root["format"] as? String == "orbitpad-wheel-1", let name = root["name"] as? String,
              let slots = root["slots"] as? [String:[String]],
              Set("8963214750/*".map(String.init)).isSubset(of:slots.keys), Set(slots.keys).isSubset(of:Layout.all),
              let paint = (root["style"] ?? [:]) as? [String:Any],
              Set(paint.keys).isSubset(of:["count","accent","colors","label","template"]),
              (paint["template"] ?? "") is String, (paint["label"] ?? "") is String,
              let count = (paint["count"] ?? 8) as? NSNumber, String(cString:count.objCType) == "q" || String(cString:count.objCType) == "i",
              Layout.counts.contains(count.intValue),
              let accent = (paint["accent"] ?? Layout.accents[0]) as? String, accent.isHex,
              let colors = (paint["colors"] ?? [:]) as? [String:String], colors.allSatisfy({Layout.all.contains($0.key) && $0.value.isHex}),
              let png = (root["icons"] ?? [:]) as? [String:String],
              let symbols = (root["macSymbols"] ?? [:]) as? [String:String],
              symbols.allSatisfy({Layout.all.contains($0.key) && $0.value.isSymbol}) else { throw Problem.invalid }
        var style = Style(Paint(label:try publicName(name,limit:48,outgoing:false),count:count.intValue,accent:accent,colors:colors))
        if !png.isEmpty { style.pngIcons = png }
        if let extra = root["extensions"] {
            guard let dict = extra as? [String:Any] else {throw Problem.invalid}
            style.extensions = try JSONDecoder().decode([String:JSON].self,from:JSONSerialization.data(withJSONObject:dict))
        }
        try validateExtras(style)
        var result = [String:Slot](), disabled = [String:String]()
        for (key,pair) in slots {
            guard pair.count == 2 else {throw Problem.invalid}
            let raw = pair[1], label = try publicName(pair[0],limit:12,outgoing:false)
            if !raw.isEmpty && token(raw) == nil {
                guard !raw.hasPrefix("OD:dial_"), raw.utf8.count <= 128,
                      raw.wholeMatch(of: #/OD:[A-Za-z0-9_.-]{1,64}/#) != nil ||
                      raw.wholeMatch(of: #/[a-z_]+\.[a-z_]+/#) != nil || windowsChord(raw) else {throw Problem.unsupported}
                disabled[key] = raw
            }
            result[key] = Slot(token(raw) ?? "",name:label)
        }
        return IncomingWheel(snapshot:WheelSnapshot(slots:result,style:style,icons:symbols),disabled:disabled)
    }

    static func shareCopy(_ p:Profile,index:Int) throws -> (Data,[String]) {
        guard p.layers.indices.contains(index) else {throw Problem.missing}
        var clean = Profile.fresh(language:p.language), omitted = [String]()
        let style = p.style(index), visible = Set(p.keys(index)+["5"])
        clean.wheel_style[clean.titles[0]] = Style(Paint(label:"OrbitPad",count:style.count,accent:style.accent,
                                                       colors:style.colors.filter { visible.contains($0.key) }))
        clean.layers[0] = [:]
        for key in Layout.all.sorted() {
            let raw = p.slot(index,key).token
            if raw.isEmpty {continue}
            guard visible.contains(key), let id = token(raw) else { omitted.append(key); continue }
            clean.layers[0][key] = Slot(id)
        }
        guard !clean.layers[0].isEmpty else {
            throw Problem("当前圆盘没有可分享的共享动作。","No visible shared actions on this wheel.")
        }
        return (try export(clean,index:0),omitted)
    }
}
