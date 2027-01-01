import Foundation

enum Smart {
    static let actions: [String:(String,String)] = [
        "select": ("处理选中文字", "Selection tools"),
        "clip": ("处理剪贴板", "Clipboard tools"),
        "translate": ("翻译选区", "Translate selection"),
        "summary": ("总结选区", "Summarize selection"),
        "polish": ("润色选区", "Polish selection"),
        "explain": ("解释选区", "Explain selection"),
        "ask": ("针对选区提问", "Ask about selection"),
        "review": ("审查代码", "Review code"),
        "debug": ("分析报错", "Analyze error"),
        "comment": ("生成注释", "Add comments"),
        "refactor": ("重构建议", "Suggest refactoring"),
        "points": ("提取要点", "Extract key points"),
        "search": ("搜索选区", "Search selection"),
        "trim": ("去除首尾空格", "Trim whitespace"),
        "spaces": ("合并多余空格", "Collapse spaces"),
        "join": ("合并换行", "Join lines"),
        "blank": ("删除空白行", "Remove blank lines"),
        "upper": ("转换为大写", "Uppercase"),
        "lower": ("转换为小写", "Lowercase"),
        "unique": ("每行去重", "Remove duplicate lines"),
        "sort": ("按行排序", "Sort lines"),
        "stats": ("文本统计", "Text statistics"),
        "encode": ("URL 编码", "URL encode"),
        "decode": ("URL 解码", "URL decode"),
        "json": ("格式化 JSON", "Format JSON"),
        "compact": ("压缩 JSON", "Compact JSON"),
        "domain": ("提取域名", "Extract domain"),
        "basename": ("提取文件名", "Extract filename"),
        "parent": ("提取目录", "Extract directory"),
    ]
    static let system: [String:(String,String)] = [
        "prev": ("移到上一显示器", "Move to previous monitor"),
        "next": ("移到下一显示器", "Move to next monitor"),
        "center": ("窗口居中", "Center window"),
        "title": ("复制窗口标题", "Copy window title"),
        "program": ("复制程序路径", "Copy program path"),
        "location": ("程序所在目录", "Program folder"),
        "home": ("打开用户目录", "Home folder"),
        "downloads": ("打开下载目录", "Downloads folder"),
        "sound": ("声音输出设置", "Sound settings"),
        "network": ("网络设置", "Network settings"),
        "bluetooth": ("蓝牙设置", "Bluetooth settings"),
        "filename": ("复制文件名", "Copy filename"),
        "directory": ("复制所在目录", "Copy parent folder"),
        "terminal": ("在此打开终端", "Open terminal here"),
        "settings": ("系统设置", "System Settings"),
    ]
    static let prompts: [String:(String,String)] = [
        "translate": ("请翻译成简体中文，保留原有格式。", "Translate into English, preserving formatting."),
        "summary": ("请简要总结以下内容。", "Summarize this text."),
        "polish": ("请润色以下内容，保留原意。", "Polish this text without changing its meaning."),
        "explain": ("请用通俗的语言解释以下内容。", "Explain this in plain language."),
        "ask": ("我的问题：", "My question: "),
        "review": ("请审查以下代码，列出问题和修改建议。", "Review this code for issues and suggest fixes."),
        "debug": ("请分析以下错误的原因和排查步骤。", "Explain the error and suggest diagnostic steps."),
        "comment": ("请为以下代码添加注释，保持逻辑不变。", "Comment this code without changing its behavior."),
        "refactor": ("请给出保持行为不变的重构建议。", "Suggest refactoring without changing behavior."),
        "points": ("请提取要点，区分事实和观点。", "Extract key points and separate facts from opinions."),
    ]
    static let selection = Set(prompts.keys).union(["select","search"])
    static let titles = Dictionary(uniqueKeysWithValues:
        actions.map { ("OD:smart_"+$0.key,$0.value) } +
        system.map { ($0.key == "settings" ? "OD:settings" : "OD:sys_"+$0.key,$0.value) })
    static let groups = [
        ("选中文字","Selection",selection.sorted().map {"OD:smart_"+$0}),
        ("剪贴板工具","Clipboard",actions.keys.filter {!selection.contains($0)}.sorted().map {"OD:smart_"+$0}),
        ("系统与文件","System & Files",titles.keys.filter {!$0.hasPrefix("OD:smart_")}.sorted())
    ]
    static let variables = ["selection","clipboard","date","time","datetime","app","window","filename","filepath"]
    static let failed = Problem("无法读取或转换。请检查选区、权限和长度。","Check selection, permissions and text length.")
    static let limit = 32768
    static func bounded(_ value:String) throws -> String {
        guard value.unicodeScalars.count <= limit, !value.utf8.contains(0),
              value.unicodeScalars.contains(where:{!$0.properties.isWhitespace}) else { throw failed }
        return value
    }

    static func render(_ template:String, now:Date = Date(), read:(String)throws->String) throws -> String {
        let input = try bounded(template) as NSString
        let regex = try NSRegularExpression(pattern:"\\{("+variables.joined(separator:"|")+")\\}")
        var cache = [String:String](), result = "", cursor = 0, size = 0
        func append(_ part:String) throws {
            size += part.unicodeScalars.count
            guard size <= limit else {throw failed}
            result += part
        }
        func value(_ key:String) throws -> String {
            if let v = cache[key] {return v}
            let text:String
            switch key {
            case "date","time","datetime":
                let f = DateFormatter()
                f.locale = Locale(identifier:"en_US_POSIX")
                f.dateFormat = key == "date" ? "yyyy-MM-dd" : key == "time" ? "HH:mm:ss" : "yyyy-MM-dd HH:mm:ss"
                text = f.string(from:now)
            case "filename": text = (try value("filepath") as NSString).lastPathComponent
            default: text = try read(key)
            }
            cache[key] = try bounded(text)
            return text
        }
        for match in regex.matches(in:template,range:NSRange(location:0,length:input.length)) {
            try append(input.substring(with:NSRange(location:cursor,length:match.range.location-cursor)))
            try append(value(input.substring(with:match.range(at:1))))
            cursor = NSMaxRange(match.range)
        }
        try append(input.substring(from:cursor))
        return try bounded(result)
    }

    static func recommend(_ source:String) -> [String] {
        let v = source.trimmingCharacters(in:.whitespacesAndNewlines)
        if (v.hasPrefix("[") || v.hasPrefix("{")), (try? json(v,true)) != nil {return ["json","compact"]}
        if (try? transform("domain",v,.en)) != nil {return ["domain","decode"]}
        if !v.contains("\n"), v.hasPrefix("/") || v.range(of:#"^(?:[a-zA-Z]:[\\/]|\\\\)"#,options:.regularExpression) != nil {return ["basename","parent"]}
        if v.range(of:#"(?m)^[ \t]*(?:def |class |import |function |const |#include |SELECT )"#,options:.regularExpression) != nil {return ["review","explain"]}
        if v.contains("\n") {return ["unique","sort"]}
        return v.utf8.allSatisfy({$0 < 128}) ? ["translate","explain"] : ["summary","polish"]
    }

    static func encoded(_ v:String) throws -> String {
        guard let s = v.addingPercentEncoding(withAllowedCharacters:CharacterSet(charactersIn:"abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-._~")) else {throw failed}
        return s
    }

    static func transform(_ key:String,_ input:String,_ l:Language) throws -> String {
        let v = try bounded(input)
        if let p = prompts[key] {return try bounded(l(p.0,p.1)+"\n\n"+v)}
        func trim(_ s:String) -> String { s.trimmingCharacters(in:.whitespacesAndNewlines) }
        func lines() -> [String] {
            var a = v.replacingOccurrences(of:"\r\n",with:"\n").components(separatedBy:CharacterSet.newlines.union(CharacterSet(charactersIn:"\u{1c}\u{1d}\u{1e}")))
            if a.last == "" {a.removeLast()}
            return a
        }
        let out:String
        switch key {
        case "select","clip","search": return v
        case "trim": out = trim(v)
        case "upper": out = v.uppercased()
        case "lower": out = v.lowercased()
        case "spaces": out = v.replacingOccurrences(of:"[ \t]+",with:" ",options:.regularExpression)
        case "join": out = lines().map(trim).filter {!$0.isEmpty}.joined(separator:" ")
        case "blank": out = lines().filter {!trim($0).isEmpty}.joined(separator:"\n")
        case "unique":
            var seen = Set<Data>()
            out = lines().filter {seen.insert(Data($0.utf8)).inserted}.joined(separator:"\n")
        case "sort": out = lines().sorted {$0.utf8.lexicographicallyPrecedes($1.utf8)}.joined(separator:"\n")
        case "stats":
            let c = v.unicodeScalars.count, n = lines().count, w = v.unicodeScalars.split(whereSeparator:{$0.properties.isWhitespace}).count
            out = l("字符 \(c)   行 \(n)   空白分词 \(w)","Characters \(c)   Lines \(n)   Words \(w)")
        case "encode": out = try encoded(v)
        case "decode":
            guard let decoded = v.removingPercentEncoding else {throw failed}
            out = decoded
        case "domain":
            guard let u = URLComponents(string:trim(v)), ["http","https"].contains(u.scheme?.lowercased() ?? ""),
                  let host = u.host else {throw failed}
            out = host.lowercased()
        case "basename","parent":
            let path = trim(v).trimmingCharacters(in:CharacterSet(charactersIn:"\""))
            let windows = !path.hasPrefix("/") && path.contains("\\")
            let p = (windows ? path.replacingOccurrences(of:"\\",with:"/") : path) as NSString
            if key == "basename" {out = p.lastPathComponent}
            else {
                var dir = p.deletingLastPathComponent
                if windows && dir.hasSuffix(":") {dir += "/"}
                out = dir.isEmpty ? "." : windows ? dir.replacingOccurrences(of:"/",with:"\\") : dir
            }
        case "json","compact": out = try json(v,key == "compact")
        default: throw failed
        }
        return try bounded(out)
    }

    // Validate the token stream without decoding numbers, object keys or string escapes.
    private static func json(_ text:String,_ compact:Bool) throws -> String {
        let lexer = try NSRegularExpression(pattern:#""(?:[^"\\\x00-\x1F]++|\\(?:["\\/bfnrt]|u[0-9A-Fa-f]{4}))*+"|-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[Ee][+-]?[0-9]+)?|true|false|null|[{}\[\],:]|[ \t\r\n]++"#)
        enum State {case value, firstItem, firstKey, key, colon, separator}
        let s = text as NSString
        var state = State.value, stack = [String](), cursor = 0, result = "", size = 0
        for match in lexer.matches(in:text,range:NSRange(location:0,length:s.length)) {
            guard cursor == match.range.location else {throw failed}
            cursor = NSMaxRange(match.range)
            let token = s.substring(with:match.range)
            if token.first?.isWhitespace == true {continue}
            let closing = token == "}" || token == "]"
            let empty = state == .firstItem || state == .firstKey
            let depth = stack.count - (closing ? 1 : 0)
            guard depth >= 0 else {throw failed}
            let newline = closing ? !empty : (empty || state == .key || (state == .value && stack.last == "]"))
            let space = state == .value && stack.last == "}"
            if closing {
                guard (empty || state == .separator), stack.popLast() == token else {throw failed}
                state = .separator
            } else {
                switch state {
                case .firstKey,.key:
                    guard token.hasPrefix("\"") else {throw failed}
                    state = .colon
                case .colon:
                    guard token == ":" else {throw failed}
                    state = .value
                case .separator:
                    guard !stack.isEmpty, token == "," else {throw failed}
                    state = stack.last == "}" ? .key : .value
                case .value,.firstItem:
                    guard token != ",", token != ":" else {throw failed}
                    if token == "{" || token == "[" {
                        stack.append(token == "{" ? "}" : "]")
                        state = token == "{" ? .firstKey : .firstItem
                    } else {state = .separator}
                }
            }
            let prefix = compact ? "" : newline ? "\n"+String(repeating:" ",count:depth*2) : space ? " " : ""
            size += prefix.utf8.count + token.unicodeScalars.count
            guard size <= limit else {throw failed}
            result += prefix + token
        }
        guard cursor == s.length, stack.isEmpty, state == .separator else {throw failed}
        return result
    }
}

struct SmartPreviewState {
    let source:String
    private(set) var baseline:String
    private(set) var active = "select"
    private(set) var valid = true
    init(source:String) {self.source = source; baseline = source}
    mutating func apply(_ key:String,current:String,language:Language,confirm:()->Bool) -> Bool {
        guard let next = try? Smart.transform(key,source,language) else {valid = false; return false}
        guard next.utf8.elementsEqual(current.utf8) || current.utf8.elementsEqual(baseline.utf8) || confirm() else {return false}
        active = key
        baseline = next
        valid = true
        return true
    }
}
