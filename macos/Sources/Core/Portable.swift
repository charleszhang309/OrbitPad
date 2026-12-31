import Foundation

/// Data shared with Windows v0.4.0. Only identifiers present in both catalogs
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
    private static func publicName(_ value: String, limit: Int) throws -> String {
        let text = value.trimmingCharacters(in:.whitespaces)
        guard !text.contains("/"), !text.contains("\\") else {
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

    static func export(_ p: Profile, index: Int) throws -> Data {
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
            "slots":slots, "style":paint, "icons":[String:String]()
        ]
        if !symbols.isEmpty { document["macSymbols"] = symbols }
        let data = try JSONSerialization.data(withJSONObject:document,options:[.prettyPrinted,.sortedKeys,.withoutEscapingSlashes])
        guard data.count <= 1_024 * 1_024 else { throw Problem.invalid }
        return data
    }
}
