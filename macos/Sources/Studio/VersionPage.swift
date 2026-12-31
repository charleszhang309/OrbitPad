import SwiftUI

struct AboutPage:View {
    @EnvironmentObject private var studio:Studio
    @State private var version=BuildInfo.current.build
    @State private var notices=false
    private var l:Language {studio.l}
    var body:some View {
        ScrollView {
            VStack(alignment:.leading,spacing:14) {
                UpdateCard(center:studio.updates,l:l,unsaved:studio.dirty || studio.pendingDraft)
                HStack(alignment:.top,spacing:14) {
                    links("chevron.left.forwardslash.chevron.right","GitHub",[
                        (l("源代码","Repository"),Project.repository),
                        (l("问题反馈","Report Issue"),Project.issues),
                        (l("发布记录","Releases"),Project.releases)])
                    links("book.closed",l("使用与支持","Help & Support"),[
                        (l("Mac 使用说明","Mac Guide"),Project.guide),
                        (l("功能状态","Feature Status"),Project.status),
                        ("MIT",Project.license)])
                }
                Text(l("公开预览包使用本地自签名，无 Developer ID 和 Apple 公证。请保留旧版并手动安装。","Public previews are self-signed without Developer ID or Apple notarization. Keep the old app and install manually."))
                    .font(.callout).foregroundStyle(.secondary).fixedSize(horizontal:false,vertical:true)
                history
                HStack {
                    Label("OrbitPad · MIT",systemImage:"checkmark.seal")
                    Spacer()
                    Button(l("许可证与第三方组件","License & Third-Party Notices")) {notices=true}
                        .buttonStyle(.link)
                }.font(.callout).foregroundStyle(.secondary).padding(.horizontal,7)
            }.padding(.horizontal,1).padding(.bottom,6)
        }
        .sheet(isPresented:$notices) {
            VStack(alignment:.leading,spacing:16) {
                PaneHeader(l("许可证与第三方组件","License & Third-Party Notices"),"macOS")
                Text(l("Mac 版使用 Apple 系统框架和 SF Symbols，未打包第三方运行库。应用图标使用 OrbitPad 项目标志。","This build uses Apple frameworks and SF Symbols. It bundles no third-party runtimes. Its icon uses the OrbitPad project mark."))
                ScrollView {
                    if let url=Bundle.main.url(forResource:"LICENSE",withExtension:nil),
                       let text=try? String(contentsOf:url,encoding:.utf8) {
                        Text(text).textSelection(.enabled).font(.system(.callout,design:.monospaced))
                    }
                }
                HStack {
                    Link("MIT License",destination:Project.license)
                    Spacer()
                    Button(l("完成","Done")) {notices=false}.keyboardShortcut(.defaultAction)
                }
            }.padding(24).frame(width:580,height:470)
        }
    }

    private func links(_ icon:String,_ title:String,_ items:[(String,URL)])->some View {
        Surface(16) {
            VStack(alignment:.leading,spacing:12) {
                Label(title,systemImage:icon).font(.headline)
                Divider()
                HStack(spacing:18) {
                    ForEach(items,id:\.1) { item in
                        Link(destination:item.1) {
                            HStack(spacing:4) {
                                Text(item.0)
                                Image(systemName:"arrow.up.right").font(.caption2.weight(.semibold))
                            }
                        }
                    }
                    Spacer(minLength:0)
                }.font(.callout)
            }.frame(maxWidth:.infinity,alignment:.leading)
        }
    }

    private var history:some View {
        let logs=ChangeLog.bundled
        return Surface {
            VStack(alignment:.leading,spacing:14) {
                HStack {
                    Label(l("更新内容","What’s New"),systemImage:"list.bullet.rectangle").font(.headline)
                    Spacer()
                    Picker(l("版本历史","Version History"),selection:$version) {
                        ForEach(logs) { entry in
                            Text("\(entry.version) \(entry.channel.label) · \(entry.build)").tag(entry.build)
                        }
                    }.labelsHidden().frame(width:205)
                }
                Divider()
                if let log = logs.first(where:{$0.build == version}) {
                    ForEach(log.changes.indices,id:\.self) { i in row(log.changes[i]) }
                } else {
                    Link(l("查看版本记录","View release history"),destination:Project.releases)
                }
            }
        }
    }
    private func row(_ note:[String])->some View {
        let kinds:[String:(String,Color)]=[
            "new":(l("新增功能","New"),Color.orbit),
            "improved":(l("体验优化","Improved"),.blue),
            "fixed":(l("问题修复","Fixed"),.purple),
            "known":(l("已知问题","Known issue"),.orange)]
        let (tag,tint)=kinds[note[0]] ?? ("•",.secondary)
        return HStack(alignment:.firstTextBaseline,spacing:12) {
            Text(tag).font(.caption.weight(.semibold)).foregroundStyle(tint).frame(width:82)
                .padding(.vertical,4).background(tint.opacity(0.1),in:RoundedRectangle(cornerRadius:6))
            Text(l(note[1],note[2])).fixedSize(horizontal:false,vertical:true)
        }
    }
}

struct UpdateCard:View {
    @ObservedObject var center:UpdateCenter
    let l:Language
    let unsaved:Bool
    private var info:BuildInfo {center.current}
    var body:some View {
        VStack(alignment:.leading,spacing:15) {
            HStack(spacing:18) {
                Image(nsImage:NSApp.applicationIconImage).resizable().interpolation(.high).frame(width:88,height:88)
                VStack(alignment:.leading,spacing:8) {
                    HStack(spacing:12) {
                        Text("OrbitPad").font(.system(size:28,weight:.bold,design:.rounded))
                        Text(info.version).font(.system(size:13,weight:.semibold)).foregroundStyle(Color.orbit)
                            .padding(.horizontal,10).padding(.vertical,5).background(Color.orbit.opacity(0.13),in:Capsule())
                    }
                    Text("macOS · \(info.chip.label) (\(info.chip.rawValue))")
                        .font(.system(size:13,weight:.medium)).foregroundStyle(.secondary).textSelection(.enabled)
                    Text(info.channel.title(l)+" · Build "+String(info.build)).font(.callout).foregroundStyle(.secondary)
                }
                Spacer()
                VStack(alignment:.trailing,spacing:9) {
                    Button {center.check()} label:{
                        Label(checkTitle, systemImage:"arrow.triangle.2.circlepath").frame(minWidth:138)
                    }.buttonStyle(.borderedProminent).controlSize(.large).disabled(center.working || center.offline)
                    Text(l("仅检查 macOS","macOS updates only")).font(.caption).foregroundStyle(.secondary)
                }
            }
            Divider()
            HStack(spacing:14) {
                Picker(l("更新渠道","Channel"),selection:$center.channel) {
                    Text(Channel.stable.title(l)).tag(Channel.stable)
                    Text(Channel.preview.title(l)).tag(Channel.preview)
                }.pickerStyle(.segmented).frame(maxWidth:298)
                Spacer()
                Toggle(l("启动时检查更新","Check at launch"),isOn:$center.automatic).toggleStyle(.switch)
            }.disabled(center.offline || center.progress != nil)
            Text(center.offline ? l("此预览副本已停用联网更新。","Online updates are disabled in this review copy.") :
                l("启动检查每个渠道每天最多一次。预览渠道也接收正式版。下载和安装均需手动操作。",
                  "Launch checks run at most once a day per channel. Preview also includes stable releases. Downloads and installation are manual."))
                .font(.caption).foregroundStyle(.secondary).fixedSize(horizontal:false,vertical:true)
            if center.checking {
                HStack {
                    ProgressView().progressViewStyle(.linear)
                    Button(l("取消","Cancel")) {center.cancel()}
                }
            }
            if let problem=center.failure {
                Text(problem.message(l)).foregroundStyle(.orange).fixedSize(horizontal:false,vertical:true)
            }
            if center.checked {
                if let latest=center.latest {
                    catalog(latest)
                } else {
                    Text(l("此渠道暂无适用的 Mac 安装包。","No Mac package matches this channel and chip."))
                }
            }
        }.padding(22)
        .background(LinearGradient(colors:[Color.orbit.opacity(0.13),Color(nsColor:.controlBackgroundColor).opacity(0.82)],
                                   startPoint:.topLeading,endPoint:.bottomTrailing),in:RoundedRectangle(cornerRadius:18))
        .overlay(RoundedRectangle(cornerRadius:18).strokeBorder(Color.orbit.opacity(0.2)))
    }

    private var checkTitle:String {
        if center.checking {return l("正在检查…","Checking…")}
        if !center.checked && center.failure != nil {return l("重试检查","Retry Check")}
        return l("检查更新","Check for Updates")
    }

    private func catalog(_ item:MacRelease)->some View {
        VStack(alignment:.leading,spacing:10) {
            HStack {
                Text(l("最新可用版本","Latest available")+" · "+item.version+" "+item.channel.title(l)+" · Build "+String(item.build))
                    .font(.headline).textSelection(.enabled)
                Spacer()
                if !item.newer(than:info) {
                    Text(info.channel == .development ? l("开发版仅供比较","Development build") : l("没有更高版本","No newer build"))
                        .font(.callout).foregroundStyle(.secondary)
                }
            }
            Text(verbatim:l(item.zh,item.en)).fixedSize(horizontal:false,vertical:true)
            if item.newer(than:info) {
                Text(verbatim:item.filename+" · "+ByteCountFormatter.string(fromByteCount:Int64(item.size),countStyle:.file))
                    .font(.callout).textSelection(.enabled)
                DisclosureGroup(l("下载来源与校验值","Download source and checksum")) {
                    VStack(alignment:.leading,spacing:5) {
                        Text(verbatim:"GitHub · charleszhang309/OrbitPad · "+item.commit)
                        Text(verbatim:"SHA-256 · "+item.sha256)
                    }.font(.caption.monospaced()).textSelection(.enabled)
                        .frame(maxWidth:.infinity,alignment:.leading)
                }.font(.callout)
                if unsaved {
                    Text(l("备份仅包含已保存的配置。请先保存或导出尚未应用的修改。",
                           "Only saved settings are backed up. Save or export pending edits before updating."))
                        .foregroundStyle(.orange).fixedSize(horizontal:false,vertical:true)
                }
                downloadControls
                Text(l("仅核对 GitHub 文件和摘要，尚无独立更新签名。请保留旧版，退出后手动安装。若系统阻止打开，请停止安装。",
                       "The GitHub file and checksum are checked. There is no independent update signature. Keep the old app and quit before installing manually. Stop if macOS blocks it."))
                    .font(.caption).foregroundStyle(.secondary).fixedSize(horizontal:false,vertical:true)
            }
        }.padding(.top,3)
    }

    @ViewBuilder private var downloadControls:some View {
        if let value=center.progress {
            HStack {
                ProgressView(value:value).progressViewStyle(.linear)
                Text(value >= 1 ? l("校验与备份中…","Verifying and backing up…") : value.formatted(.percent.precision(.fractionLength(0))))
                    .monospacedDigit()
                Button(l("取消","Cancel")) {center.cancel()}
            }
        } else if center.ready {
            HStack {
                Label(center.backedUp ? l("校验通过，已备份配置","Verified and settings backed up") :
                    l("校验通过，无已保存配置","Verified. No saved settings."),systemImage:"checkmark.circle")
                Spacer()
                Button(l("在访达中显示","Show in Finder")) {center.download()}.buttonStyle(.borderedProminent)
            }
            Text(l("需要恢复时，换回保留的旧版，再从全局设置恢复 before-update 备份。",
                   "To roll back, return to the previous app and restore the before-update backup in General settings."))
                .font(.caption).foregroundStyle(.secondary).fixedSize(horizontal:false,vertical:true)
        } else {
            Button {center.download()} label:{
                Label(center.failure == nil ? l("下载并校验","Download & Verify") : l("重新下载","Retry Download"),
                      systemImage:"arrow.down.circle")
            }.buttonStyle(.borderedProminent)
        }
    }
}
