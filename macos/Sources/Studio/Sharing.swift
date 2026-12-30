import AppKit
import UniformTypeIdentifiers

extension Studio {
    func shareWheel(){
        do {
            let data=try Portable.export(p,index:index)
            let panel=NSSavePanel()
            panel.allowedContentTypes=[.json]
            panel.nameFieldStringValue="OrbitPad-Wheel.json"
            guard panel.runModal() == .OK,let url=panel.url else{return}
            guard url.resolvingSymlinksInPath() != diskLocation.resolvingSymlinksInPath() else {throw Problem.conflict}
            try data.write(to:url,options:.atomic)
        }catch{report(error)}
    }

    func previewWheel(_ data:Data) throws -> Profile? {
        let (source,disabled)=try ProfileCodec.importing(data,into:.fresh(),app:Layout.global)
        let i=source.layers.count-1
        let incoming=WheelSnapshot(source,i)
        let conflict=p.layers.indices.contains{p.title($0)==source.title(i)}
        let raw=try ProfileCodec.object(data)["slots"] as? [String:[String]] ?? [:]
        let direct=raw.values.filter{$0.count==2 && $0[1].hasPrefix("OD:") && Portable.token($0[1]) != nil}.count
        let converted=incoming.slots.values.filter{!$0.token.isEmpty}.count-direct
        let blocked=raw.values.filter{$0.count==2 && $0[1].hasPrefix("OD:") && Portable.token($0[1])==nil}.count
        let alert=NSAlert()
        alert.messageText=source.title(i)+" → "+p.appName(app)
        let missing=app != Layout.global && NSWorkspace.shared.urlForApplication(withBundleIdentifier:app)==nil
        alert.informativeText=[
            l("直接使用 \(direct) · 已转换 \(converted) · 需改绑 \(disabled-blocked) · 不支持 \(blocked)",
              "Direct \(direct) · Converted \(converted) · Rebind \(disabled-blocked) · Unsupported \(blocked)"),
            conflict ? l("已存在同名圆盘","Duplicate wheel name"):"",
            missing ? l("目标应用未安装","Target app not installed"):"",
            l("当前圆盘为「\(p.title(index))」。合并仅填补空位。保存前可撤销。","Selected wheel “\(p.title(index))”. Merge fills empty slots only. Undo before saving.")
        ].filter{!$0.isEmpty}.joined(separator:"\n")
        let menu=NSPopUpButton(frame:NSRect(x:0,y:0,width:280,height:30))
        menu.addItems(withTitles:[l("导入为新圆盘","Add as new"),l("合并到当前圆盘","Merge into selected"),l("替换当前圆盘","Replace selected"),l("跳过同名圆盘","Skip duplicate")])
        alert.accessoryView=menu
        alert.addButton(withTitle:l("载入草稿","Stage Import"))
        alert.addButton(withTitle:l("取消","Cancel"))
        guard alert.runModal() == .alertFirstButtonReturn else{return nil}
        var draft=p
        let mode=menu.indexOfSelectedItem
        if mode==3 && conflict {return nil}
        let destination:Int
        if mode==0 || mode==3 {destination=try draft.addWheel(to:app)}
        else {destination=index}
        var result=incoming
        if mode==1 {
            result=WheelSnapshot(p,index)
            for (key,slot) in incoming.slots where (result.slots[key]?.token ?? "").isEmpty && !slot.token.isEmpty {
                result.slots[key]=slot;result.icons[key]=incoming.icons[key];result.style.colors[key]=incoming.style.colors[key]
            }
        } else if conflict && destination != index {
            result.style.label=String(source.title(i).prefix(34))+" · "+String(destination+1)
        }
        draft.putWheel(result,at:destination)
        draft.unknown["source_"+UUID().uuidString]=try JSONDecoder().decode(JSON.self,from:data)
        _=try ProfileCodec.encoded(draft)
        return draft
    }
}
