import SwiftUI

struct PluginPage:View {
    @EnvironmentObject private var studio:Studio
    @State private var search=""
    @State private var filter=0
    @State private var catalog=[PackIndex.Entry]()
    @State private var packs=[String:PluginPack]()
    @State private var busy=false
    @State private var notice=""
    private var l:Language {studio.l}
    private let base="https://raw.githubusercontent.com/charleszhang309/kine-bridge-plugins/main/"
    private let local=[("Safari",Apps.safari,1),("Chrome",Apps.chrome,1),("Finder",Apps.finder,2),("TextEdit",Apps.textEdit,3)]
    private func matches(_ name:String)->Bool {search.isEmpty || name.localizedCaseInsensitiveContains(search)}
    var body:some View {
        VStack(spacing:12){
            HStack {
                TextField(l("搜索插件与应用","Search plugins and apps"),text:$search).textFieldStyle(.roundedBorder)
                Picker("",selection:$filter){
                    Text(l("全部","All")).tag(0);Text("macOS").tag(1);Text("GitHub").tag(2)
                }.pickerStyle(.segmented).frame(width:230)
                Button(l("本地导入…","Import…")){studio.importConfig()}
                Button(l("刷新目录","Refresh")){load(nil)}.disabled(busy)
            }
            if busy {ProgressView().progressViewStyle(.linear)}
            if !notice.isEmpty {Text(notice).font(.callout).foregroundStyle(.secondary)}
            ScrollView {
                VStack(alignment:.leading,spacing:12){
                    if filter != 2 {
                        if matches("ChatGPT / Codex") {
                            Surface { HStack {RowTitle("sparkles","ChatGPT / Codex",l("macOS · 四盘与提示词","macOS · Four wheels and prompts"));Spacer();ChatPresetButton()} }
                        }
                        ForEach(local.indices,id:\.self){n in
                            let item=local[n]
                            if matches(item.0) {localRow(item.0,item.1,item.2)}
                        }
                        if matches("Visual Studio Code · Lightroom Classic"){
                            Text(l("VS Code 与 Lightroom Classic 尚无已核验预设。Adobe SDK 和 Wooting SDK 暂停。","VS Code and Lightroom Classic presets pending. Adobe and Wooting SDKs on hold.")).font(.callout)
                        }
                    }
                    if filter != 1 {
                        Text("GitHub  ·  kine-bridge-plugins").font(.headline)
                        if catalog.isEmpty {Text(l("点击刷新获取目录。只下载 JSON，应用版本范围未声明。","Refresh to fetch the JSON catalog. Target app versions unspecified.")).foregroundStyle(.secondary)}
                        ForEach(catalog){item in
                            if matches(item.name) || packs[item.id]?.profiles.contains(where:{matches($0.title)})==true {
                                remoteRow(item)
                            }
                        }
                    }
                }.padding(1)
            }
        }
    }
    private func localRow(_ name:String,_ app:String,_ i:Int)->some View {
        let p=Profile.fresh(language:l)
        var wheel=WheelSnapshot(p,i)
        wheel.style.label=name+" · "+p.title(i)
        return Surface {
            DisclosureGroup {
                VStack(alignment:.leading){
                    ForEach(p.keys(i),id:\.self){k in
                        let token=p.slot(i,k).token
                        HStack {Text(p.name(token));Spacer();Text(p.hint(token,app:app)).foregroundStyle(.secondary)}
                    }
                    controls(wheel,app,name,"native."+app,"1")
                }.padding(10)
            } label:{RowTitle("circle.hexagongrid",name,"macOS · v1 · "+l("内置快捷键","Built-in shortcuts"))}
        }
    }
    private func remoteRow(_ item:PackIndex.Entry)->some View {
        Surface {
            VStack(alignment:.leading,spacing:12){
                HStack {
                    RowTitle("shippingbox",item.name+" · v"+String(item.version),"Windows · "+l("未声明应用版本","App versions unspecified"))
                    Spacer()
                    Button(l("下载预览","Download Preview")){load(item)}.disabled(busy)
                }
                if let pack=packs[item.id] {
                    ForEach(pack.profiles,id:\.title){row in
                        let mapping=pack.adaptation(row)
                        DisclosureGroup(row.title+" · "+(mapping==nil ? "Windows":l("macOS 部分映射","Partial Mac mapping"))){
                            VStack(alignment:.leading) {
                                ForEach(ChatWheel.order+["0","/","*"],id:\.self){k in
                                    let pair=row.keys[k] ?? []
                                    let token=mapping?.1.slots[k]?.token ?? ""
                                    HStack {
                                        Text(k+"   "+pair.joined(separator:"    "))
                                        Spacer()
                                        Text(token.isEmpty ? l("不可用","Unavailable"):studio.p.hint(token,app:mapping?.0 ?? ""))
                                    }
                                }
                                if let (app,wheel)=mapping {
                                    Text(l("仅安装已映射动作。0、/、* 仅保留数据。请在空白文档测试。","Mapped actions only. 0, / and * are data only. Test in a blank document.")).font(.caption)
                                    controls(wheel,app,row.title,"store."+app,String(item.version))
                                }
                            }.padding(8)
                        }
                    }
                }
            }
        }
    }
    private func controls(_ wheel:WheelSnapshot,_ app:String,_ name:String,_ id:String,_ version:String)->some View {
        let installed=studio.p.managed[id] != nil
        return HStack {
            if NSWorkspace.shared.urlForApplication(withBundleIdentifier:app)==nil {Text(l("未安装目标应用","App missing")).foregroundStyle(.secondary)}
            Spacer()
            if installed {
                Button(l("卸载","Uninstall")){
                    if studio.confirm(l("解除此预设？","Unlink preset?"),l("卸载","Uninstall")) {studio.change{try $0.uninstall(id)}}
                }
                Button(l("恢复默认","Reset")) {
                    if studio.confirm(l("保留旧盘并恢复预设？","Keep old wheel and restore preset?"),l("恢复","Restore")){
                        studio.change{_ = try $0.install(wheel,id:id,app:app,appName:name,revision:version,reset:true)}
                    }
                }
            }
            Button(installed ? l("更新","Update"):l("安装为草稿","Stage Install")){
                studio.change{_ = try $0.install(wheel,id:id,app:app,appName:name,revision:version)}
            }
        }
    }
    private func load(_ entry:PackIndex.Entry?){
        busy=true;notice=""
        Task { @MainActor in
            defer {busy=false}
            do {
                let file=entry.map{"kine-"+$0.id+".json"} ?? "index.json"
                guard let url=URL(string:base+file) else {throw Problem.invalid}
                let data=try await GitHubTransport.shared.fetch(url,maximum:150000)
                if let entry {packs[entry.id]=try PluginPack.read(data,entry:entry)}
                else {catalog=try PackIndex.read(data).packs;packs.removeAll()}
            }catch{notice=l("获取或校验失败，请刷新重试。","Fetch or verification failed. Refresh to retry.")}
        }
    }
}
