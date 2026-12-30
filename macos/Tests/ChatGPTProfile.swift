// Usage: xcrun swift macos/Tests/ChatGPTProfile.swift <backup> <installed pad.json>
// Compare the persisted upgrade without sending events or changing either file.
import Foundation

typealias Document = [String:Any]
func require(_ result: Bool, _ context: String) {
    if !result { print("FAIL  " + context); exit(1) }
}
func document(_ path: String) throws -> Document {
    let bytes = try Data(contentsOf:URL(fileURLWithPath:path))
    guard let obj = try JSONSerialization.jsonObject(with:bytes) as? Document else {
        throw CocoaError(.fileReadCorruptFile)
    }
    return obj
}
require(CommandLine.arguments.count == 3,"Expected two profile paths")
let before = try document(CommandLine.arguments[1])
var after = try document(CommandLine.arguments[2])
let bundle = "com.openai.codex", wheel = "chatgpt.mac"
var titles = after["titles"] as? [String] ?? []
var layers = after["layers"] as? [[String:[String]]] ?? []
require(titles.popLast() == wheel && layers.count == titles.count + 1,"Appended wheel")
let slots = layers.removeLast()
let keys = ["8":"Cmd+N","9":"Ctrl+Tab","6":"Shift+Cmd+P","3":"Ctrl+Shift+M",
            "2":"Ctrl+Cmd+M","1":"Opt+Shift+Cmd+O","4":"Cmd+B","7":"Ctrl+Shift+Tab"]
require(Set(slots.keys) == Set(keys.keys),"Exactly eight directions")
for (key, chord) in keys {
    let slot = slots[key] ?? []
    require(slot.count == 2 && !slot[0].isEmpty && slot[1] == "MK:" + chord,"Direction " + key)
}
after["titles"] = titles
after["layers"] = layers
func take(_ field: String,_ key: String) -> Any? {
    var data = after[field] as? Document ?? [:]
    let removed = data.removeValue(forKey:key)
    after[field] = data
    return removed
}
let rule = take("rules",bundle) as? [Any] ?? []
require(rule.count == 2 && rule[0] as? Bool == false && rule[1] as? Int == titles.count,"Default wheel")
require(take("app_labels",bundle) as? String == "ChatGPT","App label")
require((take("extras",bundle) as? [Int]) == [],"No extra wheels")
let icons = take("icons",wheel) as? [String:String] ?? [:]
require(Set(icons.keys) == Set(keys.keys),"Matching icon set")
let style = take("wheel_style",wheel) as? Document
require(style?["count"] as? Int == 8 && style?["label"] as? String == "ChatGPT","Wheel style")
require(NSDictionary(dictionary:after).isEqual(to:before),"Existing rules, wheels, gestures and settings preserved")
print("PASS  ChatGPT default, eight keyboard-only actions, icons and labels. All pre-existing profile data unchanged.")
