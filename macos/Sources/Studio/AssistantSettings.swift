import SwiftUI
import UniformTypeIdentifiers

struct AssistantSettingsView:View {
    @EnvironmentObject var studio:Studio
    @ObservedObject var voice:LocalDictation
    @State private var simulator=AssistantLayer()
    @State private var result=""
    @State private var ticket=0
    private var a:AssistantSettings {studio.p.assistant}
    private var l:Language {studio.l}
    private var now:Double {ProcessInfo.processInfo.systemUptime}
    private func field<T>(_ key:WritableKeyPath<AssistantFields,T>)->Binding<T>{
        Binding(get:{a.fields[keyPath:key]},set:{v in studio.change{$0.assistant.fields[keyPath:key]=v}})
    }
    var body:some View {
        Surface {
            VStack(alignment:.leading,spacing:13){
                RowTitle("sparkles",l("AI 助手层","AI Layer"),l("仅 ChatGPT / Codex，需开启键盘。不会占用主键盘数字。","ChatGPT / Codex only. Requires keyboard control. Number row stays free."))
                Toggle(l("启用数字小键盘（所有设备）","Enable numeric keypad on all devices"),isOn:field(\.keypad))
                HStack {
                    Picker(l("触发键","Trigger"),selection:Binding(get:{a.trigger},set:{v in studio.change{$0.assistant.moveTrigger(to:v)}})){
                        ForEach(ChatWheel.order,id:\.self){Text($0).tag($0)}
                    }.frame(width:125)
                    Stepper(l("长按 ","Hold ")+String(a.holdMS)+" ms",value:field(\.holdMS),in:150...1500,step:25)
                    Stepper(l("双击 ","Double ")+String(a.doubleMS)+" ms",value:field(\.doubleMS),in:150...700,step:25)
                }
                Text(l("下方仅模拟。按住触发键临时进入，双击锁定，单击解锁。点击右边的名称可改绑。","Simulation only. Hold to enter, double-tap to lock, tap to unlock. Use the menus to rebind.")).foregroundStyle(.secondary)
                LazyVGrid(columns:Array(repeating:GridItem(.flexible()),count:3),spacing:8){
                    ForEach(ChatWheel.order,id:\.self){key in cell(key)}
                }
                HStack {
                    Text(result).foregroundStyle(Color.orbit)
                    Spacer()
                    Button(l("重置练习","Reset Practice")){reset()}
                    Button(a.appPath.isEmpty ? l("指定应用…","Select App…"):URL(fileURLWithPath:a.appPath).lastPathComponent){
                        let panel=NSOpenPanel()
                        panel.allowedContentTypes=[.applicationBundle]
                        if panel.runModal() == .OK,let path=panel.url?.path {field(\.appPath).wrappedValue=path}
                    }
                }
                Divider()
                RowTitle("mic",l("按住听写","Hold to Dictate"),voice.status)
                HStack {
                    Picker(l("鼠标","Mouse"),selection:field(\.voiceButton)){
                        Text(l("关闭","Off")).tag(0)
                        ForEach([Trigger.forward,.back,.middle],id:\.self){b in
                            Text(b.title(l)).tag(b.rawValue).disabled(b==studio.p.mouse_button && studio.p.mouse_mods==0)
                        }
                    }.frame(width:150)
                    ShortcutButton(label:(try? Chord(a.voiceHotkey).display) ?? l("录入快捷键","Record Shortcut")){field(\.voiceHotkey).wrappedValue=$0}.frame(width:165)
                    Button(l("清空","Clear")){field(\.voiceHotkey).wrappedValue=""}
                    Spacer()
                    Button(l("请求权限","Allow Access")){voice.requestPermissions()}
                    Button(l("刷新","Refresh")){voice.refreshPermissions()}
                }
                Text(l("鼠标听写沿用鼠标长按时间。看到听写提示后说话，松开转写，Esc 取消。仅设备内识别，在当前输入框的光标处插入，不发送。鼠标与键盘开关分别生效。","Mouse dictation uses the mouse hold duration. Speak when listening starts. Release to transcribe. Esc cancels. On-device only, insert at cursor, no sending. Mouse and keyboard switches apply independently.")).font(.callout).foregroundStyle(.secondary)
            }
        }.onAppear{voice.refreshPermissions()}.onDisappear{reset()}.onChange(of:a){_,_ in reset()}
    }
    private func cell(_ k:String)->some View {
        let trigger=k==a.trigger
        let token=trigger ? a.shortPress:a.bindings[k] ?? ""
        return HStack {
            Text(k).font(.headline).frame(width:36,height:34)
                .background(Color.orbit.opacity(simulator.pressed.contains(k) || trigger && simulator.locked ? 0.55:0.13),in:RoundedRectangle(cornerRadius:8))
                .gesture(DragGesture(minimumDistance:0).onChanged{_ in
                    if !simulator.pressed.contains(k){let effects=simulator.down(k,now,a);show(effects)}
                }.onEnded{_ in let effects=simulator.up(k,now,a);show(effects)})
            Menu {
                Button(l("不执行","None")){bind("",k)}
                if !trigger {Button(l("按住听写","Dictate")){bind("OP:voice",k)}}
                Button(l("启动应用","Launch App")){bind("OP:launch",k)}
                Menu(l("滚轮调节器","Scroll Adjusters")) {
                    ForEach(studio.p.dialTokens,id:\.self) { token in Button(studio.p.name(token)){bind(token,k)} }
                }
                ForEach(studio.p.prompts.items,id:\.id){item in Button(item.displayName(l)){bind(item.token,k)}}
                Menu("ChatGPT / Codex"){ForEach(ChatCommand.list.filter{!$0.disabled}){c in Button(c.name(l)){bind(c.token,k)}}}
                ForEach(studio.p.macros.keys.sorted(),id:\.self){id in Button(studio.p.name("OM:"+id)){bind("OM:"+id,k)}}
            } label:{Text((trigger ? l("短按 · ","Tap · "):"")+studio.p.name(token)).lineLimit(1)}
        }
    }
    private func bind(_ token:String,_ key:String){
        studio.change{p in if key==a.trigger {p.assistant.shortPress=token} else {p.assistant.bindings[key]=token}}
    }
    private func reset(){ticket+=1;simulator.clear();result=""}
    private func show(_ effects:[AssistantLayer.Effect]){
        ticket+=1
        for effect in effects {
            switch effect {
            case .held:result=l("临时进入","Held")
            case .leave:result=l("已退出","Released")
            case .lock(let on):result=on ? l("已锁定","Locked"):l("已解锁","Unlocked")
            case .run(let token):result=studio.p.name(token)
            case .voiceStart:result=l("模拟听写","Simulated dictation")
            case .voiceFinish:result=l("模拟结束","Simulation ended")
            }
        }
        if let deadline=simulator.nextDeadline(a){
            let id=ticket
            DispatchQueue.main.asyncAfter(deadline:.now()+max(0.001,deadline-now)){
                guard ticket==id else{return}
                let effects=simulator.advance(now,a)
                show(effects)
            }
        }
    }
}
