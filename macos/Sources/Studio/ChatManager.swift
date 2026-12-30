import SwiftUI

extension ChatCommand {
    func details(_ l:Language) -> String {
        if disabled {return l("未确认此 Mac 上有等效操作。位置已保留，可在圆盘设计中清空或改绑。",
                              "No reliable Mac equivalent. This slot can be cleared or reassigned in Wheel Designer.")}
        if id=="skill" {return l("仅在已确认的空白对话输入框插入 $。菜单是否出现取决于当前视图。",
                                 "Inserts $ only in a verified empty composer. Menu support varies by view.")}
        if id=="capture" {return l("打开 macOS 截屏工具后，请自行选择截取范围。","Choose the area yourself in the macOS Screenshot tool.")}
        if verified {return l("快捷键已在测试机确认。其他版本或自定义键位可能不同。",
                              "Shortcut confirmed on the test Mac. App versions and custom mappings may differ.")}
        return l("仅执行名称和快捷键都匹配的可用菜单项。菜单不符时此动作不可用。",
                 "Requires an enabled menu item matching both the name and shortcut. Otherwise this action stops.")
    }
}

struct ChatPresetButton:View {
    @State private var show=false
    var body:some View {
        Button {show=true} label:{ Label("ChatGPT / Codex",systemImage:"bubble.left.and.bubble.right") }
            .sheet(isPresented:$show) {ChatManager()}
    }
}

struct ChatManager:View {
    @EnvironmentObject private var studio:Studio
    @Environment(\.dismiss) private var dismiss
    @State private var selected=Set(ChatWheel.allCases)
    @State private var focus=ChatWheel.main
    @State private var key="2"
    @State private var preferred:ChatWheel?
    @State private var detected=""
    @State private var notice=""
    @State private var prompts=false
    private var l:Language {studio.l}
    private var p:Profile {studio.p}
    private var existing:Set<ChatWheel> {Set(ChatWheel.allCases.filter{p.managedIndex($0.id) != nil})}
    private var token:String { focus.wheel(l).slots[key]?.token ?? "" }
    private var actionInfo:String {
        if let c=ChatCommand.get(token) {return c.details(l)}
        return l("仅填入空白的对话输入框。保留已有草稿，需手动发送。",
                 "Inserts into an empty composer only. Keeps existing drafts. Send manually.")
    }

    var body:some View {
        VStack(alignment:.leading,spacing:15) {
            HStack {
                AppIcon(id:ChatCommand.bundle,size:44)
                VStack(alignment:.leading,spacing:4) {
                    Text("ChatGPT / Codex").font(.title2.bold())
                    Text(detected.isEmpty ? l("未检测到 ChatGPT","ChatGPT not found") : l("已检测到 ChatGPT ","Found ChatGPT ")+detected)
                        .font(.callout).foregroundStyle(.secondary)
                }
                Spacer()
                Button(l("重新检测","Detect")) {detect()}
                Button(l("提示词管理","Prompts")) {prompts=true}
            }
            Text(l("两个视图共用应用规则。用滚轮切换圆盘，点击圆心执行中间动作，移回圆心松手取消。",
                   "Both views share one rule. Scroll to switch wheels. Click the center for its action or release there to cancel."))
                .foregroundStyle(.secondary).fixedSize(horizontal:false,vertical:true)
            Divider()
            HStack(alignment:.top,spacing:20) {
                VStack(alignment:.leading,spacing:10) {
                    Text(l("选择预设","Choose presets")).font(.headline)
                    ForEach(ChatWheel.allCases) { wheel in
                        HStack(spacing:6) {
                            Toggle("",isOn:Binding(get:{selected.contains(wheel)},set:{ value in
                                if value {selected.insert(wheel)} else {selected.remove(wheel); if preferred == wheel {preferred=nil}}
                                focus=wheel
                            })).labelsHidden().toggleStyle(.checkbox)
                            ChoiceRow(title:wheel.title(l),symbol:wheel.symbol,selected:focus==wheel,
                                      detail:existing.contains(wheel) ? l("已添加","Added") : l("内置","Built-in")) {focus=wheel}
                        }
                    }
                    Divider()
                    Text(l("默认圆盘","Default wheel")).font(.headline)
                    Picker("",selection:$preferred) {
                        Text(l("保留原顺序","Keep current order")).tag(ChatWheel?.none)
                        ForEach(ChatWheel.allCases.filter{selected.contains($0)}) { wheel in
                            Text(wheel.title(l)).tag(Optional(wheel))
                        }
                    }.labelsHidden()
                }.frame(width:225)
                Divider()
                VStack(alignment:.leading,spacing:10) {
                    Text(focus.title(l)+"   ·   "+l("预设预览","Preset preview")).font(.headline)
                    LazyVGrid(columns:Array(repeating:GridItem(.flexible(),spacing:7),count:3),spacing:7) {
                        ForEach(ChatWheel.order,id:\.self) { k in tile(k) }
                    }
                    HStack {
                        Text(p.name(token)).fontWeight(.semibold)
                        Spacer()
                        Text(p.hint(token,app:ChatCommand.bundle)).foregroundStyle(.secondary).font(.callout)
                    }.padding(.top,3)
                    Text(actionInfo).font(.callout).foregroundStyle(.secondary).fixedSize(horizontal:false,vertical:true)
                }
            }.frame(height:375,alignment:.top)
            Divider()
            Text(notice.isEmpty ? l("更新保留自定义修改。操作先写入草稿，保存并应用后生效。",
                                   "Updates keep your edits. Changes are staged until Save & Apply.") : notice)
                .font(.callout).foregroundStyle(notice.isEmpty ? Color.secondary : Color.orange).lineLimit(2)
            HStack {
                Button(l("卸载所选","Remove Selected")) {apply(remove:true)}
                    .disabled(existing.isDisjoint(with:selected))
                Button(l("恢复预设","Reset Presets")) {apply(reset:true)}
                    .disabled(existing.isDisjoint(with:selected))
                Spacer()
                Button(l("关闭","Close")) {dismiss()}.keyboardShortcut(.cancelAction)
                Button(l("添加或更新所选","Add or Update")) {apply()}
                    .buttonStyle(.borderedProminent).disabled(selected.isEmpty || detected.isEmpty)
            }
        }.padding(24).frame(width:794)
        .onAppear {detect()}
        .sheet(isPresented:$prompts){PromptManager()}
    }
    private func tile(_ k:String)->some View {
        let t=focus.wheel(l).slots[k]?.token ?? ""
        let disabled=ChatCommand.get(t)?.disabled == true
        return Button {key=k} label:{
            VStack(spacing:5) {
                Image(systemName:p.icon(t)).font(.system(size:19,weight:.medium))
                Text(p.name(t)).font(.callout.weight(.medium)).lineLimit(1).minimumScaleFactor(0.78)
            }.foregroundStyle(disabled ? Color.secondary : key==k ? Color.orbit : Color.primary)
                .frame(maxWidth:.infinity,minHeight:70)
                .background(key==k ? Color.orbit.opacity(0.14) : Color.secondary.opacity(0.075),in:RoundedRectangle(cornerRadius:10))
                .overlay(alignment:.topTrailing) {
                    if disabled {Image(systemName:"nosign").font(.caption).foregroundStyle(.secondary).padding(6)}
                }
        }.buttonStyle(.plain).help(p.hint(t,app:ChatCommand.bundle))
    }
    private func detect() {
        guard let url=NSWorkspace.shared.urlForApplication(withBundleIdentifier:ChatCommand.bundle),
              let bundle=Bundle(url:url),bundle.bundleIdentifier==ChatCommand.bundle else {detected="";return}
        detected=bundle.object(forInfoDictionaryKey:"CFBundleShortVersionString") as? String ?? "✓"
    }
    private func apply(remove:Bool=false,reset:Bool=false) {
        let group=remove || reset ? selected.intersection(existing) : selected
        if reset || remove {
            let title=remove ? l("解除所选预设与应用的关联？","Unlink selected presets?") : l("恢复所选预设？","Reset selected presets?")
            guard studio.confirm(title,l("继续","Continue"),info:l("自定义过的圆盘仍保留在圆盘库。","Edited wheels stay in the library.")) else {return}
        }
        let ok=studio.change("",{ draft in
            if remove {
                for entry in group {try draft.uninstall(entry.id)}
                try draft.validate()
            } else {try draft.installChat(group,preferred:preferred,reset:reset)}
        })
        guard ok else {notice=studio.error;studio.error="";return}
        studio.select(app:studio.p.rules[ChatCommand.bundle] == nil ? Layout.global:ChatCommand.bundle)
        if !remove {
            if let i=studio.p.managedIndex((preferred ?? focus).id) {studio.select(wheel:i)}
            studio.go(.design)
        }
        dismiss()
    }
}
