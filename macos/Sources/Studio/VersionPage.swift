import SwiftUI

struct AboutPage:View {
    @EnvironmentObject private var studio:Studio
    @State private var version=BuildInfo.current.build
    @State private var notices=false
    private var l:Language {studio.l}
    var body:some View {
        ScrollView {
            VStack(alignment:.leading,spacing:14) {
                UpdateCard(center:studio.updates,l:l)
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
    var body:some View {
        let info=center.current
        return VStack(alignment:.leading,spacing:15) {
            HStack(spacing:18) {
                Image(nsImage:NSApp.applicationIconImage).resizable().interpolation(.high).frame(width:92,height:92)
                VStack(alignment:.leading,spacing:8) {
                    HStack(spacing:12) {
                        Text("OrbitPad").font(.system(size:28,weight:.bold,design:.rounded))
                        Text(info.title).font(.system(size:13,weight:.semibold)).foregroundStyle(Color.orbit)
                            .padding(.horizontal,10).padding(.vertical,5).background(Color.orbit.opacity(0.13),in:Capsule())
                    }
                    Text("macOS · \(info.chip.label)   /   Build \(String(info.build))")
                        .font(.system(size:13,weight:.medium)).foregroundStyle(.secondary).textSelection(.enabled)
                    Text(l("发布渠道","Release channel")+" · "+info.channel.title(l))
                        .font(.callout).foregroundStyle(.secondary)
                }
                Spacer()
                VStack(alignment:.trailing,spacing:9) {
                    Button {Task {await center.check()}} label:{
                        Label(center.checking ? l("正在检查…","Checking…"):l("检查更新","Check for Updates"),
                              systemImage:"arrow.triangle.2.circlepath").frame(minWidth:138)
                    }.buttonStyle(.borderedProminent).controlSize(.large).disabled(center.checking)
                    Text(l("仅检查 macOS","macOS updates only")).font(.caption).foregroundStyle(.secondary)
                }
            }
            if center.checking { ProgressView().progressViewStyle(.linear) }
            if let problem=center.failure { Text(problem.message(l)).foregroundStyle(.orange) }
            if center.checked {
                if let latest=center.latest {
                    HStack {
                        Text(l("当前公开版本","Published version")+" · "+latest.label)
                        Spacer()
                        if latest.newer(than:info) {
                            Link(l("查看 Mac 下载","View Mac Downloads"),destination:Project.guide)
                        } else {
                            Text(info.channel == .development ? l("开发版仅供比较","Development build") : l("没有更高版本","No newer build"))
                        }
                    }.font(.callout)
                    Text(verbatim:l(latest.zh,latest.en)).foregroundStyle(.secondary)
                } else {Text(l("此渠道暂无适用的 Mac 安装包。","No Mac package matches this channel and chip."))}
            }
        }.padding(22)
        .background(LinearGradient(colors:[Color.orbit.opacity(0.13),Color(nsColor:.controlBackgroundColor).opacity(0.82)],
                                   startPoint:.topLeading,endPoint:.bottomTrailing),in:RoundedRectangle(cornerRadius:18))
        .overlay(RoundedRectangle(cornerRadius:18).strokeBorder(Color.orbit.opacity(0.2)))
    }
}
