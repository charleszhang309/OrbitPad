import SwiftUI
import UniformTypeIdentifiers

struct ImportSheet:View {
    @EnvironmentObject private var studio:Studio
    @Environment(\.dismiss) private var dismiss
    let incoming:IncomingWheel
    @State private var mode = 0
    @State private var failure = ""
    private var l:Language {studio.l}
    var body:some View {
        let name = incoming.snapshot.style.label
        let target = studio.p.appName(studio.app)
        let unique = studio.p.uniqueTitle(name)
        return VStack(alignment:.leading,spacing:14) {
            HStack {
                Text(l("导入预览","Import preview")).font(.title2.bold())
                Spacer()
                AppIcon(id:studio.app)
                Text(target).lineLimit(1).help(target)
            }
            WheelReview(wheel:incoming.snapshot,disabled:incoming.disabled,target:studio.p,app:studio.app)
            if !failure.isEmpty { Text(failure).foregroundStyle(.orange) }
            if name != unique {Text(l("重名时新盘将命名为 ","New wheel will be named ")+unique).lineLimit(1).help(unique)}
            if mode == 1 || mode == 2 {
                Text(l("当前盘","Selected")+" · "+studio.p.title(studio.index)+" · "+studio.p.users(studio.index).map {studio.p.appName($0)}.joined(separator:", "))
                    .lineLimit(2).foregroundStyle(.orange)
            }
            Divider()
            HStack {
                Picker("",selection:$mode) {
                    Text(l("导入为新圆盘","Add as new")).tag(0)
                    Text(l("合并到当前盘空位","Fill empty slots")).tag(1)
                    Text(l("替换当前圆盘","Replace selected")).tag(2)
                    Text(l("跳过同名圆盘","Skip duplicate")).tag(3)
                }.labelsHidden().frame(width:185)
                Spacer()
                Button(l("取消","Cancel")) {dismiss()}.keyboardShortcut(.cancelAction)
                Button(l("导入到草稿","Import in draft")) {
                    do {
                        try studio.stageImport(incoming.snapshot,mode:mode)
                        dismiss()
                    } catch {failure = (error as? Problem)?.message(l) ?? error.localizedDescription}
                }.buttonStyle(.borderedProminent)
            }.controlSize(.large)
        }.padding(20).frame(width:750,height:590).tint(Color.orbit)
    }
}

extension Studio {
    func shareWheel(sanitized:Bool = false) {
        do {
            let panel = NSSavePanel()
            panel.allowedContentTypes = [.json]
            panel.nameFieldStringValue = "OrbitPad-Wheel.json"
            let opt = NSButton(checkboxWithTitle:l("附带扩展数据（可能含私人信息）","Include extensions (may contain private data)"),target:nil,action:nil)
            opt.state = .off
            opt.sizeToFit()
            let data:Data
            if sanitized {
                let (copy,omitted) = try Portable.shareCopy(p,index:index)
                let positions = omitted.isEmpty ? l("无","None") : omitted.joined(separator:", ")
                guard confirm(l("分享脱敏副本？","Share sanitized copy?"),l("继续","Continue"),
                              info:l("仅保留可见共享动作、标准标签和配色。排除位置 ","Only visible shared actions, standard labels and colors remain. Omitted slots ")+positions) else {return}
                data = copy
            } else {
                data = try Portable.export(p,index:index)
                if p.style(index).extensions != nil {panel.accessoryView = opt}
            }
            guard panel.runModal() == .OK,let url = panel.url else {return}
            guard url.resolvingSymlinksInPath() != diskLocation.resolvingSymlinksInPath() else {throw Problem.conflict}
            let output = !sanitized && opt.state == .on ? try Portable.export(p,index:index,includeExtensions:true) : data
            try output.write(to:url,options:.atomic)
        } catch {report(error)}
    }
}
