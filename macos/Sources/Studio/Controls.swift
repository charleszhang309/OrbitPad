import SwiftUI
import UniformTypeIdentifiers

struct Surface<Content: View>: View {
    var inset: CGFloat = 18
    let content: Content
    init(_ inset: CGFloat = 18, @ViewBuilder content: () -> Content) {
        self.inset = inset; self.content = content()
    }
    var body: some View {
        content.padding(inset).background(Color(nsColor:.controlBackgroundColor).opacity(0.80),in:RoundedRectangle(cornerRadius:16))
            .overlay(RoundedRectangle(cornerRadius:16).strokeBorder(.quaternary,lineWidth:0.85))
    }
}

struct RowTitle: View {
    var icon: String
    var title: String
    var caption: String
    init(_ icon: String,_ title: String,_ caption: String = "") { self.icon = icon; self.title = title; self.caption = caption }
    var body: some View {
        HStack(spacing:12) {
            Image(systemName:icon).font(.system(size:17,weight:.medium)).foregroundStyle(Color.orbit)
                .frame(width:36,height:36).background(Color.orbit.opacity(0.12),in:RoundedRectangle(cornerRadius:10))
            VStack(alignment:.leading,spacing:4) {
                Text(title).font(.headline)
                if !caption.isEmpty { Text(caption).font(.callout).foregroundStyle(.secondary).fixedSize(horizontal:false,vertical:true) }
            }
        }
    }
}
struct PaneHeader: View {
    let title: String
    var detail: String = ""
    init(_ title: String, _ detail: String = "") { self.title = title; self.detail = detail }
    var body: some View {
        HStack {
            Text(title).font(.system(size:15,weight:.semibold))
            Spacer(minLength:4)
            if !detail.isEmpty {
                Text(detail).font(.system(size:11,weight:.medium)).foregroundStyle(Color.orbit)
                    .padding(.horizontal,8).padding(.vertical,4).background(Color.orbit.opacity(0.1),in:Capsule())
            }
        }
    }
}
struct GlyphButton: View {
    let icon: String
    let title: String
    let action: () -> Void
    init(_ icon: String, _ title: String, action: @escaping () -> Void) { self.icon = icon; self.title = title; self.action = action }
    var body: some View {
        Button(action:action) { Image(systemName:icon).font(.system(size:14,weight:.medium)).frame(width:23,height:24).contentShape(Rectangle()) }
            .buttonStyle(.borderless).help(title).accessibilityLabel(title)
    }
}

struct ChoiceRow: View {
    let title: String
    let symbol: String
    let selected: Bool
    var detail = ""
    let action: () -> Void
    @State private var hot = false
    var body: some View {
        Button(action:action) {
            HStack(spacing:10) {
                Image(systemName:symbol).frame(width:18)
                Text(title).font(.system(size:13,weight:selected ? .semibold : .regular)).lineLimit(1)
                Spacer(minLength:0)
                if !detail.isEmpty { Text(detail).font(.caption).foregroundStyle(.secondary) }
            }
            .foregroundStyle(selected ? Color.orbit : Color.primary)
            .padding(.horizontal,10).frame(height:34)
            .background(selected ? Color.orbit.opacity(0.14) : Color.secondary.opacity(hot ? 0.08 : 0),in:RoundedRectangle(cornerRadius:9))
            .contentShape(Rectangle())
        }.buttonStyle(.plain).onHover { hot = $0 }
    }
}

struct AppIcon: View {
    var id: String
    var size: CGFloat = 20
    @State private var image: NSImage?
    var body: some View {
        Group {
            if let image { Image(nsImage:image).resizable().interpolation(.high) }
            else { Image(systemName:id == Layout.global ? "globe" : "app").resizable().aspectRatio(contentMode:.fit).foregroundStyle(Color.orbit) }
        }.frame(width:size,height:size).task(id:id) {
            image = id == Layout.global ? nil : NSWorkspace.shared.urlForApplication(withBundleIdentifier:id).map { NSWorkspace.shared.icon(forFile:$0.path) }
        }
    }
}

struct Masters: View {
    @EnvironmentObject var studio: Studio
    let mouse: Bool
    var body: some View {
        let l = studio.l
        Toggle(isOn:Binding(get:{ mouse ? studio.p.mouse_enabled : studio.p.keyboard_enabled },
                             set:{ studio.master(mouse,on:$0) })) {
            Label(mouse ? l("鼠标","Mouse") : l("键盘","Keyboard"),systemImage:mouse ? "computermouse" : "keyboard")
                .labelStyle(.titleAndIcon).frame(maxWidth:.infinity,alignment:.leading)
        }.toggleStyle(.switch).controlSize(.small)
            .disabled(studio.recovery)
            .help(l("立即保存这个开关，保留其他草稿","Applies immediately without saving other edits"))
    }
}

struct ColorStrip: View {
    @EnvironmentObject var studio: Studio
    var color: String
    let change: (String) -> Void
    var body: some View {
        HStack(spacing:9) {
            ForEach(Layout.accents,id:\.self) { value in
                Button { change(value) } label: {
                    Circle().fill(Color(hex:value)).frame(width:19,height:19)
                        .overlay { if color == value { Image(systemName:"checkmark").font(.system(size:10,weight:.bold)).foregroundStyle(.black.opacity(0.78)) } }
                }.buttonStyle(.plain).help(value).accessibilityLabel(value)
            }
            ColorPicker(studio.l("自定颜色","Custom color"),selection:Binding(get:{ Color(hex:color) },set:{ value in
                if let c = NSColor(value).usingColorSpace(.sRGB) {
                    change(String(format:"#%02X%02X%02X",Int((c.redComponent*255).rounded()),Int((c.greenComponent*255).rounded()),Int((c.blueComponent*255).rounded())))
                }
            }),supportsOpacity:false).labelsHidden()
        }
    }
}

struct ShortcutButton: View {
    @EnvironmentObject var studio: Studio
    var label: String
    let captured: (String) -> Void
    @State private var recording = false
    @State private var monitor: Any?
    @State private var invalid = false
    var body: some View {
        let l = studio.l
        Button {
            if recording { end() } else {
                recording = true
                monitor = NSEvent.addLocalMonitorForEvents(matching:.keyDown) { event in
                    guard NSApp.isActive, recording else { return event }
                    if event.keyCode == 53 { end(); return nil }
                    let flags = CGEventFlags(rawValue:UInt64(event.modifierFlags.rawValue)).orbitBits
                    do {
                        let chord = try Chord(code:Int(event.keyCode),bits:flags)
                        end(); captured(chord.value)
                    } catch { invalid = true; NSSound.beep() }
                    return nil
                }
            }
        } label: {
            Label(recording ? (invalid ? l("换个组合键 · Esc 取消","Try again · Esc") : l("请按组合键 · Esc 取消","Press keys · Esc")) : label,systemImage:"command")
                .frame(maxWidth:.infinity)
        }
        .onDisappear { end() }
        .onReceive(NotificationCenter.default.publisher(for:NSApplication.didResignActiveNotification)) { _ in end() }
    }
    private func end() {
        if let monitor { NSEvent.removeMonitor(monitor) }
        monitor = nil; recording = false; invalid = false
    }
}

struct ReviewSheet: View {
    @EnvironmentObject var studio: Studio
    @EnvironmentObject var runtime: Runtime
    let review: Review
    @Environment(\.dismiss) private var dismiss
    var body: some View {
        let l = studio.l
        VStack(alignment:.leading,spacing:16) {
            PaneHeader(review.title,l("执行预览","Preview"))
            if !review.plan.app.isEmpty { Text(review.plan.app).foregroundStyle(.secondary) }
            ScrollView {
                VStack(spacing:9) {
                    ForEach(review.plan.steps.indices,id:\.self) { i in
                        let step = review.plan.steps[i]
                        HStack {
                            Text(String(format:"%02d",i+1)).foregroundStyle(.secondary).monospacedDigit()
                            Label(step.type.name(l),systemImage:step.type.icon).frame(width:130,alignment:.leading)
                            Text(step.summary(l,bundle:review.plan.app)).frame(maxWidth:.infinity,alignment:.leading).textSelection(.enabled)
                        }.padding(9).background(.quaternary.opacity(0.5),in:RoundedRectangle(cornerRadius:8))
                    }
                }
            }.frame(height:min(320,CGFloat(review.plan.steps.count)*58+36))
            Text(review.plan.prompt?.dynamic == true ? l("4 秒内切到目标窗口。仅本地预览，不会插入。","Switch to the target within 4 seconds. Local preview only.") : l("开始后有 4 秒切换到空白测试窗口。只会向首个确认的窗口发送真实输入。按 Esc 或切换窗口停止。",
                   "Switch to a blank test window within 4 seconds. Real input will go to the first confirmed window. Press Esc or switch windows to stop."))
                .fixedSize(horizontal:false,vertical:true).foregroundStyle(.secondary)
            if !runtime.access.ready { Text(Problem.permission.message(l)).foregroundStyle(.orange) }
            HStack {
                Spacer()
                Button(l("取消","Cancel")) { dismiss() }.keyboardShortcut(.cancelAction)
                Button(l("开始测试","Start Test")) {
                    dismiss()
                    DispatchQueue.main.asyncAfter(deadline:.now()+0.15) { runtime.test(review.plan) }
                }.buttonStyle(.borderedProminent).disabled(!runtime.access.ready || studio.recovery || runtime.testing)
            }
        }.padding(24).frame(width:520)
    }
}
