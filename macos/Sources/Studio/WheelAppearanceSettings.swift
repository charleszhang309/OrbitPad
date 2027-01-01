import SwiftUI

struct WheelAppearanceSettings: View {
    @EnvironmentObject private var studio: Studio
    @Environment(\.accessibilityReduceMotion) private var systemReduced
    @State private var drag = UUID()
    private var l:Language { studio.l }
    private var p:Profile { studio.p }

    var body: some View {
        HStack(alignment:.top,spacing:14) {
            Surface {
                VStack(alignment:.leading,spacing:13) {
                    HStack {
                        Text(l("圆盘外观","Wheel appearance")).font(.headline)
                        Spacer()
                        Button(l("恢复主题默认","Reset theme"),systemImage:"arrow.counterclockwise") {
                            studio.change { $0.resetFinish() }
                        }.buttonStyle(.borderless)
                    }
                    Divider()
                    Picker(l("圆盘主题","Wheel theme"),selection:studio.field(\.finish)) {
                        ForEach(WheelFinish.allCases,id:\.self) { finish in
                            Text(finish.title(l)).tag(finish)
                        }
                    }
                    percent(l("背景透明度","Background transparency"),\.transparency,0...100)
                    Text(l("只淡化盘面，文字和图标保持清晰。","Fades the surface while keeping labels and icons clear."))
                        .font(.caption).foregroundStyle(.secondary)
                    percent(l("整体不透明度","Overall opacity"),\.wheelOpacity,65...100,step:5)
                    percent(l("浮层大小","Wheel size"),\.scale,75...150,step:5)
                    Divider()
                    Toggle(l("开合动画","Wheel animations"),isOn:studio.field(\.animations))
                    Toggle(l("减少动态效果","Reduce motion"),isOn:studio.field(\.reduceMotion))
                    if systemReduced {
                        Text(l("系统已开启减少动态效果。","Reduce Motion is on in macOS.")).font(.caption)
                    }
                    Divider()
                    Picker(l("界面模式","App appearance"),selection:studio.field(\.palette)) {
                        Text(l("系统","System")).tag(Palette.system)
                        Text(l("浅色","Light")).tag(Palette.light)
                        Text(l("深色","Dark")).tag(Palette.dark)
                    }.pickerStyle(.segmented)
                }.toggleStyle(.switch)
            }.frame(maxWidth:.infinity)
            Surface {
                VStack(alignment:.leading,spacing:14) {
                    Text(l("实时预览","Live preview")).font(.headline)
                    Text(p.title(studio.index)).foregroundStyle(.secondary).lineLimit(1)
                    ZStack {
                        LinearGradient(colors:[Color(hex:"#344466"),Color(hex:"#698799"),Color(hex:"#C58C7B")],startPoint:.topLeading,endPoint:.bottomTrailing)
                        DotField()
                        WheelFace(profile:p,index:studio.index,app:studio.app,selected:studio.key)
                            .padding(12)
                    }.aspectRatio(1,contentMode:.fit).clipShape(RoundedRectangle(cornerRadius:12))
                    Text(l("当前圆盘强调色","Wheel accent")).font(.headline)
                    ColorStrip(color:p.style(studio.index).accent) { hex in
                        studio.change { $0.wheel_style[studio.wheelID]?.accent = hex }
                    }
                }
            }.frame(maxWidth:.infinity)
        }
    }

    private func percent(_ title:String,_ key:WritableKeyPath<PadFields,Int>,_ range:ClosedRange<Double>,step:Double = 1) -> some View {
        let value = Binding<Double>(get:{ Double(studio.p.fields[keyPath:key]) },set:{ number in
            studio.change(drag.uuidString) { $0.fields[keyPath:key] = Int(number.rounded()) }
        })
        return VStack(spacing:3) {
            HStack {
                Text(title)
                Spacer()
                Text("\(p.fields[keyPath:key])%").monospacedDigit().foregroundStyle(Color.orbit)
            }
            Slider(value:value,in:range,step:step,onEditingChanged:{ editing in
                if !editing { drag = UUID() }
            }).accessibilityLabel(title)
        }
    }
}
