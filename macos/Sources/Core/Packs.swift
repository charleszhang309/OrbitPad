import Foundation
import CryptoKit

struct PackIndex:Decodable {
    struct Entry:Decodable,Identifiable {
        let id:String,name:String,version:Int,sha256:String
    }
    let schema:Int,packs:[Entry]
    static func read(_ data:Data)throws ->Self {
        guard data.count <= 150000 else {throw Problem.invalid}
        let doc=try JSONDecoder().decode(Self.self,from:data)
        guard doc.schema==1,doc.packs.count<=60,Set(doc.packs.map(\.id)).count==doc.packs.count else {throw Problem.invalid}
        for item in doc.packs {
            guard (1...36).contains(item.id.count),item.id.allSatisfy({"abcdefghijklmnopqrstuvwxyz0123456789-".contains($0)}),
                  item.name.visible(max:48),item.name.unicodeScalars.count <= 48,item.version>0,item.sha256.count==64,
                  item.sha256.allSatisfy({"0123456789abcdef".contains($0)}) else {throw Problem.invalid}
        }
        return doc
    }
}
struct PluginRow:Decodable {
    let title:String,apps:[String],keys:[String:[String]]
}
struct PluginPack:Decodable {
    let name:String,id:String,version:Int,color:String,profiles:[PluginRow]
    static func read(_ data:Data,entry:PackIndex.Entry)throws->Self {
        guard data.count<=150000,SHA256.hash(data:data).map({String(format:"%02x",$0)}).joined()==entry.sha256 else {
            throw Problem("文件过大或 SHA-256 校验失败。","File too large or SHA-256 mismatch.")
        }
        let raw = try ProfileCodec.object(data)
        guard Set(raw.keys) == ["name","id","version","color","profiles"],
              let rows = raw["profiles"] as? [[String:Any]],
              rows.allSatisfy({Set($0.keys) == ["title","apps","keys"]}) else {throw Problem.invalid}
        let pack=try JSONDecoder().decode(Self.self,from:data)
        guard pack.id==entry.id,pack.name==entry.name,pack.version==entry.version,pack.color.isHex,
              (1...24).contains(pack.profiles.count),Set(pack.profiles.map(\.title)).count==pack.profiles.count else {throw Problem.invalid}
        for row in pack.profiles {
            guard row.title.visible(max:20),row.title.unicodeScalars.count <= 20,(1...12).contains(row.apps.count),row.apps.allSatisfy({$0.visible(max:128) && $0 == $0.trimmingCharacters(in:.whitespaces).lowercased()
                      && !$0.hasSuffix(".exe") && $0.rangeOfCharacter(from:CharacterSet(charactersIn:#"\/:*?"<>|"#)) == nil}),
                  Set(row.keys.keys)==Set("8963214750/*".map(String.init)),
                  row.keys.values.allSatisfy({$0.count==2 && $0[0].visible(max:12) && $0[0].unicodeScalars.count <= 12 && $0[1].utf8.count <= 50 && Portable.windowsChord($0[1])}) else {throw Problem.invalid}
        }
        return pack
    }
    // Only translate exact semantic pairs for known profiles. No remote string
    // becomes a shortcut, process name, path, script, prompt or URL.
    func adaptation(_ row:PluginRow)->(String,WheelSnapshot)? {
        let apps=["Word":("winword","com.microsoft.Word"),"PowerPoint":("powerpnt","com.microsoft.Powerpoint"),"Excel":("excel","com.microsoft.Excel")]
        guard id=="office",let (exe,bundle)=apps[row.title],row.apps==[exe] else{return nil}
        let allowed=["复制|Ctrl+C":"OD:copy","粘贴|Ctrl+V":"OD:paste","撤销|Ctrl+Z":"OD:undo","全选|Ctrl+A":"OD:select","查找|Ctrl+F":"OD:find","加粗|Ctrl+B":"MK:Cmd+B","斜体|Ctrl+I":"MK:Cmd+I","下划线|Ctrl+U":"MK:Cmd+U"]
        var slots=[String:Slot]()
        for (k,v) in row.keys {
            let token=allowed[v.joined(separator:"|")] ?? ""
            slots[k]=Slot(token,name:token.hasPrefix("MK:") ? v[0]:"")
        }
        guard Layout.keys(8).contains(where:{slots[$0]?.token.isEmpty==false}) else{return nil}
        return (bundle,WheelSnapshot(slots:slots,style:Style(Paint(label:row.title,accent:color)),icons:[:]))
    }
}
