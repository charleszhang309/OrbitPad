import SwiftUI

struct DesignPage: View {
    @EnvironmentObject private var studio: Studio
    @State private var accentEditor = false
    @State private var practice = false
    @State private var hover: String?
    @State private var dragging: String?

    var body: some View {
        VStack(spacing:14) {
            selector
            HStack(alignment:.top,spacing:14) {
                Surface(15) {
                    VStack(spacing:12) {
                        designToolbar
                        canvas
                        footer
                    }.frame(maxWidth:.infinity,maxHeight:.infinity)
                }
                Surface(16) { Inspector().frame(maxWidth:.infinity,maxHeight:.infinity) }.frame(width:308)
            }
        }
        .sheet(isPresented:$practice,onDismiss:{studio.runtime.isolate(false)}) { Practice(profile:studio.p,app:studio.app,start:studio.index) }
    }
    private var selector: some View {
        let l = studio.l
        return HStack(spacing:12) {
            Menu {
                ForEach(studio.p.apps,id:\.self) { id in
                    Button { studio.select(app:id) } label: {
                        if studio.app == id { Label(studio.p.appName(id),systemImage:"checkmark") }
                        else { Text(studio.p.appName(id)) }
                    }
                }
                Divider()
                Button(l("添加应用…","Add Application…")) { studio.addApplication() }
            } label: {
                HStack { AppIcon(id:studio.app); Text(studio.p.appName(studio.app)).lineLimit(1); Spacer() }.frame(maxWidth:.infinity)
            }
            Image(systemName:"chevron.forward").foregroundStyle(.tertiary).font(.caption)
            Menu {
                ForEach(studio.p.designIndices(studio.app),id:\.self) { i in
                    Button { studio.select(wheel:i) } label: {
                        if i == studio.index { Label(studio.p.title(i),systemImage:"checkmark") }
                        else { Text(studio.p.title(i)) }
                    }
                }
            } label: {
                HStack {
                    Image(systemName:"circle.hexagongrid").foregroundStyle(Color.orbit)
                    Text(studio.p.title(studio.index)).lineLimit(1).help(studio.p.title(studio.index)); Spacer()
                }.frame(maxWidth:.infinity)
            }
            Button { studio.addWheel(copy:false) } label: {
                Label(l("新建圆盘","New Wheel"),systemImage:"plus")
            }.disabled(studio.p.indices(studio.app).count >= 6)
            Menu {
                Button(l("模板商店…","Template gallery…")) { studio.gallery = true }
                Button(l("脱敏分享…","Share sanitized copy…")) { studio.shareWheel(sanitized:true) }
                Button(l("导出圆盘…","Export wheel…")) { studio.shareWheel() }
                Divider()
                Button(l("复制为独立圆盘","Duplicate Wheel")) { studio.addWheel(copy:true) }.disabled(studio.p.indices(studio.app).count >= 6)
                Button(l("管理共享与顺序","Manage Links & Order")) { studio.go(.apps) }
                Button(l("导入配置或圆盘…","Import Profile or Wheel…")) { studio.importConfig() }
            } label: { Image(systemName:"ellipsis.circle") }.menuIndicator(.hidden).fixedSize().accessibilityLabel(l("更多","More"))
        }.controlSize(.large)
    }
    private var designToolbar: some View {
        let l = studio.l
        return HStack(spacing:9) {
            Text(l("实时预览","Preview")).font(.headline)
            if studio.useCount > 1 {
                Button { studio.go(.apps) } label: {
                    Label("\(studio.useCount)",systemImage:"link").font(.callout).foregroundStyle(Color.orbit)
                }.buttonStyle(.borderless).help(studio.p.users(studio.index).map { studio.p.appName($0) }.joined(separator:" · "))
            }
            Spacer()
            Picker(l("扇区","Sectors"),selection:Binding(get:{ studio.p.style(studio.index).count },set:{ value in
                studio.change { $0.wheel_style[studio.wheelID]?.count = value }
            })) {
                ForEach(Layout.counts,id:\.self) { n in Text("\(n) " + l("扇区","sectors")).tag(n) }
            }.labelsHidden().fixedSize()
            GlyphButton("paintpalette",l("圆盘名称与主题色","Name and accent")) { accentEditor.toggle() }
                .popover(isPresented:$accentEditor) {
                    VStack(alignment:.leading,spacing:12) {
                        Text(l("圆盘名称","Wheel name")).font(.headline)
                        TextField(studio.p.title(studio.index),text:Binding(get:{ studio.p.style(studio.index).label },set:{ text in
                            studio.change("title"+studio.wheelID) { $0.wheel_style[studio.wheelID]?.label = String(text.unicodeScalars.prefix(48)) }
                        })).textFieldStyle(.roundedBorder)
                        Text(l("圆盘主题色","Wheel accent")).font(.headline)
                        ColorStrip(color:studio.p.style(studio.index).accent) { hex in
                            studio.change { $0.wheel_style[studio.wheelID]?.accent = hex }
                        }
                        if studio.useCount > 1 { Text(l("修改会同步到所有关联的应用。","Edits apply to every linked app.")).font(.caption).foregroundStyle(.secondary) }
                    }.frame(width:255).padding(18)
                }
        }.frame(height:27)
    }
    private var canvas: some View {
        GeometryReader { geo in
            let side = max(1,min(geo.size.width-24,geo.size.height-24,560))
            let center = CGPoint(x:geo.size.width/2,y:geo.size.height/2)
            let geometry = DiscGeometry(center:center,radius:side/2,origin:center)
            let ids = studio.p.designIndices(studio.app)
            ZStack {
                RoundedRectangle(cornerRadius:13).fill(Color(nsColor:.windowBackgroundColor).opacity(0.8))
                DotField()
                WheelFace(profile:studio.p,index:studio.index,app:studio.app,selected:studio.key,hover:hover,
                          page:ids.firstIndex(of:studio.index) ?? 0,pages:ids.count > 6 ? 0 : ids.count)
                    .frame(width:side,height:side).allowsHitTesting(false)
                if let dragging {
                    Text(studio.p.label(studio.index,dragging)).font(.caption.bold()).padding(8).background(.regularMaterial,in:Capsule())
                        .frame(maxHeight:.infinity,alignment:.bottom).padding(4)
                }
            }
            .contentShape(Rectangle())
            .onContinuousHover { phase in
                if case .active(let point) = phase { hover = key(point,geometry) }
                else { hover = nil }
            }
            .gesture(DragGesture(minimumDistance:0).onChanged { value in
                if hypot(value.translation.width,value.translation.height) >= 5 {
                    dragging = key(value.startLocation,geometry); hover = key(value.location,geometry)
                }
            }.onEnded { value in
                defer { dragging = nil }
                guard let a = key(value.startLocation,geometry), let b = key(value.location,geometry) else { return }
                if a != b && dragging != nil {
                    studio.change { $0.swap(studio.index,a,b) }
                    studio.key = b
                } else if a == b { studio.key = a }
            })
            .accessibilityLabel(studio.l("圆盘预览","Wheel preview"))
        }
    }
    private func key(_ point: CGPoint, _ g: DiscGeometry) -> String? {
        if g.inCenter(point), studio.p.centerSlot(studio.index) {return "5"}
        return g.direction(CGPoint(x:point.x,y:2*g.center.y-point.y),count:studio.p.style(studio.index).count,bounded:true)
    }
    private var footer: some View {
        let l = studio.l
        let ids = studio.p.designIndices(studio.app)
        return HStack(spacing:7) {
            Button { studio.runtime.isolate(true); practice = true } label: { Label(l("练习","Practice"),systemImage:"play.circle") }
            Text(l("点击编辑，拖动交换","Click to edit · Drag to swap")).font(.caption).foregroundStyle(.secondary).lineLimit(1)
            Spacer(minLength:2)
            GlyphButton("chevron.left",l("上一盘","Previous")) { studio.advance(-1) }.disabled(ids.count < 2)
            Text("\((ids.firstIndex(of:studio.index) ?? 0)+1) / \(ids.count)").font(.caption).monospacedDigit()
            GlyphButton("chevron.right",l("下一盘","Next")) { studio.advance(1) }.disabled(ids.count < 2)
        }
    }
}

struct Inspector: View {
    @EnvironmentObject private var studio: Studio
    @State private var icons = false
    var body: some View {
        let l = studio.l
        let slot = studio.slot
        let ordinal = (studio.p.keys(studio.index).firstIndex(of:studio.key) ?? 0) + 1
        VStack(spacing:12) {
            PaneHeader(l("动作设置","Action"),studio.key=="5" ? l("圆心 · 点击","Center · Click") : l("扇区 ","Sector ") + String(format:"%02d",ordinal))
            ScrollView {
                VStack(alignment:.leading,spacing:13) {
                    Text(l("显示名称","Display name")).foregroundStyle(.secondary)
                    HStack {
                        Button { icons.toggle() } label: {
                            Image(systemName:studio.p.icons[studio.wheelID]?[studio.key] ?? studio.p.icon(slot.token)).frame(width:20)
                        }.popover(isPresented:$icons) { IconGrid { icons = false } }.help(l("选择图标","Choose icon"))
                        TextField(studio.p.name(slot.token),text:Binding(get:{ studio.slot.name },set:{ value in
                            studio.change("label" + studio.wheelID + studio.key) {
                                $0.layers[studio.index][studio.key,default:Slot()].name = String(value.unicodeScalars.prefix(12))
                            }
                        })).textFieldStyle(.roundedBorder)
                    }.controlSize(.large)
                    Text(l("执行动作","Run action")).foregroundStyle(.secondary)
                    actionMenu
                    HStack {
                        ShortcutButton(label:l("录入快捷键","Record Shortcut")) { value in studio.assign("MK:"+value) }
                        GlyphButton("square.grid.2x2",l("动作库","Library")) { studio.go(.library) }
                    }
                    if !slot.token.isEmpty, (try? studio.p.plan(for:slot.token)) != nil {
                        Button { studio.reviewAction(slot.token) } label: { Label(l("预览与测试","Preview & Test"),systemImage:"eye") }
                            .buttonStyle(.borderless)
                    }
                    Divider()
                    Text(l("扇区颜色","Sector color")).foregroundStyle(.secondary)
                    ColorStrip(color:studio.p.style(studio.index).colors[studio.key] ?? studio.p.style(studio.index).accent) { hex in
                        studio.change { $0.wheel_style[studio.wheelID]?.colors[studio.key] = hex }
                    }
                    HStack {
                        Button(l("重置外观","Reset Style")) {
                            studio.change {
                                $0.wheel_style[studio.wheelID]?.colors[studio.key] = nil
                                $0.icons[studio.wheelID]?[studio.key] = nil
                                $0.layers[studio.index][studio.key]?.name = ""
                            }
                        }
                        Spacer()
                        Button(l("清空动作","Clear Action")) { studio.assign("") }.disabled(slot.token.isEmpty && slot.name.isEmpty)
                    }.buttonStyle(.borderless)
                    Divider()
                    Text(l("常用动作","Favorites")).foregroundStyle(.secondary)
                    LazyVGrid(columns:Array(repeating:GridItem(.flexible()),count:3),spacing:8) {
                        ForEach(["copy","paste","undo","save","select","find"],id:\.self) { code in
                            let t = "OD:"+code
                            Button { studio.assign(t) } label: {
                                Label(studio.p.name(t),systemImage:studio.p.icon(t)).frame(maxWidth:.infinity).lineLimit(1).minimumScaleFactor(0.8)
                            }.controlSize(.small)
                        }
                    }
                    if studio.p.keyboard_enabled && studio.p.indices(studio.app).contains(studio.index) { Divider(); keyboardLayout }
                }.padding(.trailing,2).padding(.bottom,4)
            }
        }
    }
    private var actionMenu: some View {
        let l = studio.l
        let p = studio.p
        return Menu {
            Menu(l("网站动作","Site actions")) {
                ForEach(WebWheel.allCases,id:\.self) { wheel in
                    Menu(wheel.name(l)) {
                        ForEach(WebWheel.keys,id:\.self) { key in
                            let token = wheel.token(key)
                            Button { studio.assign(token) } label: { Label(p.name(token),systemImage:p.icon(token)) }
                        }
                    }
                }
            }
            Menu("ChatGPT / Codex") {
                ForEach(ChatCommand.list) { c in
                    Button { studio.assign(c.token) } label: { Label(c.name(l),systemImage:c.icon) }.disabled(c.disabled)
                }
            }
            if !p.prompts.items.isEmpty {
                Menu(l("提示词","Prompts")) {
                    ForEach(p.prompts.items,id:\.id) { item in
                        Button {studio.assign(item.token)} label:{Label(item.displayName(l),systemImage:item.icon)}
                    }
                }
            }
            ForEach(Smart.groups.indices,id:\.self) { i in
                let group = Smart.groups[i]
                Menu(l(group.0,group.1)) {
                    ForEach(group.2,id:\.self) { id in
                        Button { studio.assign(id) } label: { Label(p.name(id),systemImage:p.icon(id)) }
                    }
                }
            }
            ForEach(Catalog.groups.indices,id:\.self) { i in
                let group = Catalog.groups[i]
                Menu(l(group.0,group.1)) {
                    ForEach(group.2) { item in
                        Button { studio.assign(item.id) } label: { Label(item.title(l),systemImage:item.icon) }
                    }
                }
            }
            if !p.custom_actions.isEmpty {
                Menu(l("自定义动作","Custom Actions")) {
                    ForEach(p.custom_actions.keys.sorted(),id:\.self) { id in
                        Button(p.name("OX:"+id)) { studio.assign("OX:"+id) }
                    }
                }
            }
            if !p.macros.isEmpty {
                Menu(l("自定义宏","Macros")) {
                    ForEach(p.macros.keys.sorted(),id:\.self) { id in Button(p.name("OM:"+id)) { studio.assign("OM:"+id) } }
                }
            }
            Divider()
            ForEach(["OR:","OW:"],id:\.self) { prefix in
                Menu(prefix == "OR:" ? l("子圆盘","Child Wheel") : l("切换到圆盘","Switch Wheel")) {
                    ForEach(p.titles.indices.filter { $0 != studio.index },id:\.self) { i in
                        Button(p.title(i)) { studio.assign(prefix+p.titles[i]) }
                    }
                }
            }
        } label: {
            HStack {
                Image(systemName:p.icon(studio.slot.token))
                Text(p.name(studio.slot.token)).lineLimit(1)
                Spacer()
                if !studio.slot.token.hasPrefix("MK:") { Text(p.hint(studio.slot.token,app:studio.app)).foregroundStyle(.secondary) }
            }.frame(maxWidth:.infinity)
        }.controlSize(.large)
    }
    private var keyboardLayout: some View {
        let l = studio.l
        return DisclosureGroup(l("键盘布局","Keyboard Layout"),isExpanded:$studio.layout) {
            LazyVGrid(columns:Array(repeating:GridItem(.flexible()),count:3),spacing:7) {
                ForEach("789456123".map(String.init),id:\.self) { k in
                    let present = studio.p.editableKeys(studio.index).contains(k)
                    Button { studio.key = k } label: {
                        VStack { Text(k).font(.headline); Text(present ? studio.p.label(studio.index,k) : "—").lineLimit(1).font(.caption) }
                            .frame(maxWidth:.infinity)
                    }.disabled(!present)
                }
            }.padding(.top,5)
            Text(l("方向键选择，回车确认。","Arrows select, Return confirms.")).font(.caption).foregroundStyle(.secondary)
        }
    }
}

struct IconGrid: View {
    @EnvironmentObject private var studio: Studio
    var close: () -> Void
    var body: some View {
        let icons = Array(Set(Catalog.all.map(\.icon)+["star","heart","bolt","link","command","keyboard","terminal","pencil","globe","doc.text","square.stack.3d.up","bubble.left","tray","pin","sparkles"])).sorted()
        VStack {
            LazyVGrid(columns:Array(repeating:GridItem(.fixed(35)),count:7)) {
                ForEach(icons,id:\.self) { symbol in
                    Button { set(symbol) } label: { Image(systemName:symbol).frame(width:24,height:24) }.buttonStyle(.borderless).help(symbol)
                }
            }
            Button(studio.l("跟随动作","Use Action Icon")) { set(nil) }
        }.padding(14).frame(width:335)
    }
    private func set(_ value: String?) {
        studio.change {
            $0.wheel_style[studio.wheelID]?.pngIcons?[studio.key] = nil
            $0.icons[studio.wheelID,default:[:]][studio.key] = value
        }
        close()
    }
}
