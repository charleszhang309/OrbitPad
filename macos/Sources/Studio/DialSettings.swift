import SwiftUI

struct DialSettings: View {
    @EnvironmentObject private var studio: Studio
    @State private var editor: Edit?
    private var l: Language { studio.l }

    private struct Edit: Identifiable {
        var id: String
        var value: UserDial
    }

    var body: some View {
        Surface {
            VStack(alignment:.leading,spacing:14) {
                HStack {
                    RowTitle("dial.medium",l("滚轮调节器","Scroll Adjusters"),
                             l("在动作库中分配到圆盘，也可在 AI 助手层绑定数字键。","Assign in Action Library or bind a keypad key in AI Layer."))
                    Spacer()
                    Text("\(studio.p.dials.count)/12").foregroundStyle(.secondary).monospacedDigit()
                    Button(l("新建调节器","New Adjuster")) {
                        editor = Edit(id:UUID().uuidString,value:UserDial(name:"",up:"",down:""))
                    }.disabled(studio.p.dials.count >= UserDial.limit)
                }
                Text(l("内置音量和缩放。仅接收离散滚轮事件，触控板、连续滚动和惯性滚动保留原行为。停滚 3 秒、点击或 Esc 退出。","Volume and zoom included. Only discrete wheel events adjust. Trackpad, continuous and momentum scrolls pass through. Click, press Esc or stop scrolling for 3 seconds to exit."))
                    .font(.callout).foregroundStyle(.secondary).fixedSize(horizontal:false,vertical:true)
                ForEach(studio.p.dials.keys.sorted(),id:\.self) { id in
                    if let dial = studio.p.dials[id] {
                        Divider()
                        HStack {
                            RowTitle("dial.medium",dial.name,dial.summary(l))
                            Spacer()
                            Button(l("编辑","Edit")) { editor = Edit(id:id,value:dial) }
                            GlyphButton("trash",l("删除","Delete")) {
                                if studio.confirm(l("删除调节器？","Delete adjuster?"),l("删除","Delete")) {
                                    studio.change { try $0.removeDial(id) }
                                }
                            }
                        }
                    }
                }
            }
        }.sheet(item:$editor) { item in
            DialEditor(id:item.id, value:item.value)
        }
    }
}

extension UserDial {
    func summary(_ l: Language) -> String {
        func label(_ action: String) -> String {
            if action == Self.volume {return l("音量","Volume")}
            if action == Self.zoom {return l("缩放","Zoom")}
            return (try? Chord(action).display) ?? l("禁用","Off")
        }
        return "↑  " + label(up) + "      ↓  " + label(down)
    }
}

private struct DialEditor: View {
    @EnvironmentObject private var studio: Studio
    @Environment(\.dismiss) private var dismiss
    let id: String
    @State var value: UserDial
    @State private var error = ""
    private var l: Language { studio.l }

    var body: some View {
        VStack(alignment:.leading,spacing:18) {
            RowTitle("dial.medium",l("自定义调节器","Custom Adjuster"))
            TextField(l("名称","Name"),text:$value.name).textFieldStyle(.roundedBorder)
            direction(l("上滚","Scroll up"),$value.up)
            direction(l("下滚","Scroll down"),$value.down)
            Text(l("每格重复一次，避免使用删除或关闭窗口等快捷键。","Each step repeats the action. Avoid destructive shortcuts."))
                .font(.callout).foregroundStyle(.secondary)
            if !error.isEmpty {Text(error).foregroundStyle(.orange)}
            HStack {
                Spacer()
                Button(l("取消","Cancel")) { dismiss() }.keyboardShortcut(.cancelAction)
                Button(l("加入草稿","Update Draft")) {
                    var candidate = studio.p
                    candidate.dials[id] = value
                    do {
                        try candidate.validateDials()
                        if studio.change("", { $0.dials[id] = value }) { dismiss() }
                    } catch let issue { error = (issue as? Problem)?.message(l) ?? issue.localizedDescription }
                }.buttonStyle(.borderedProminent)
            }
        }.padding(24).frame(width:530)
    }

    private func direction(_ title:String,_ action:Binding<String>) -> some View {
        HStack {
            Text(title).frame(width:85,alignment:.leading)
            Text((try? Chord(action.wrappedValue).display) ?? (action.wrappedValue.isEmpty ? l("禁用","Off") : l("音量","Volume")))
                .monospaced().frame(minWidth:76)
            ShortcutButton(label:l("录入快捷键","Record Shortcut")) { action.wrappedValue = $0 }
            Button(l("音量","Volume")) { action.wrappedValue = UserDial.volume }
            Button(l("禁用","Off")) { action.wrappedValue = "" }
        }
    }
}
