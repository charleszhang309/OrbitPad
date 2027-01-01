import SwiftUI
import AppKit

extension Color {
    init(hex: String) {
        let value = UInt64(hex.dropFirst(),radix:16) ?? 0x74DECC
        self.init(.sRGB, red:Double((value>>16)&255)/255,
                  green:Double((value>>8)&255)/255, blue:Double(value&255)/255,opacity:1)
    }
    static let orbit = Color(nsColor:NSColor(name:nil) { appearance in
        appearance.bestMatch(from:[.darkAqua,.aqua]) == .darkAqua
            ? NSColor(srgbRed:0.47,green:0.88,blue:0.80,alpha:1)
            : NSColor(srgbRed:0.01,green:0.48,blue:0.43,alpha:1)
    })

}

extension Palette {
    var scheme: ColorScheme? {
        switch self { case .system: return nil; case .light: return .light; case .dark: return .dark }
    }
}

struct DotField: View {
    var body: some View {
        Canvas { context, size in
            for x in stride(from: size.width.truncatingRemainder(dividingBy:18)/2, through:size.width, by:18) {
                for y in stride(from: size.height.truncatingRemainder(dividingBy:18)/2, through:size.height, by:18) {
                    let dot = CGRect(x:x,y:y,width:1.6,height:1.6)
                    context.fill(Path(ellipseIn:dot), with:.color(.secondary.opacity(0.23)))
                }
            }
        }.allowsHitTesting(false).accessibilityHidden(true)
    }
}

private struct DialArt: View {
    let tones: [Color]
    let selected: Int?
    let hover: Int?
    let finish: WheelFinish
    let transparency: Int
    var body: some View {
        Canvas { context,size in
            let r = min(size.width,size.height)/2
            let c = CGPoint(x:size.width/2,y:size.height/2)
            let arc = 360.0/Double(tones.count)
            func point(_ a: Double, _ ratio: CGFloat) -> CGPoint {
                let a = a * .pi/180
                return CGPoint(x:c.x+sin(a)*r*ratio,y:c.y-cos(a)*r*ratio)
            }
            func circle(_ v: CGFloat) -> Path {
                Path(ellipseIn:CGRect(x:c.x-r*v,y:c.y-r*v,width:2*r*v,height:2*r*v))
            }
            func rim(_ v: CGFloat,_ start: Double,_ end: Double,_ color: Color,_ width: CGFloat) {
                var p = Path()
                p.addArc(center:c,radius:r*v,startAngle:.degrees(start-90),endAngle:.degrees(end-90),clockwise:false)
                context.stroke(p,with:.color(color),style:StrokeStyle(lineWidth:width,lineCap:.round))
            }
            let colors = finish.colors
            let base = [colors.top, colors.bottom]
            let border = Color.white.opacity(0.24)
            context.opacity = 1 - Double(transparency)/100
            let background = Gradient(colors:base.map { Color(hex:$0) })
            var surface = circle(0.997)
            surface.addPath(circle(0.407))
            context.fill(surface,with:.linearGradient(background,startPoint:point(0,1),endPoint:point(180,1)),style:FillStyle(eoFill:true))
            context.stroke(circle(0.997),with:.color(border),lineWidth:1)
            rim(0.996,-50,35,.white.opacity(0.4),1)
            context.opacity = 1
            for i in tones.indices {
                let a = Double(i)*arc
                let tone = tones[i]
                let chosen = selected == i
                if chosen || hover == i {
                    let start = Angle.degrees(a-arc*0.475-90), end = Angle.degrees(a+arc*0.475-90)
                    var sector = Path()
                    sector.addArc(center:c,radius:r*0.933,startAngle:start,endAngle:end,clockwise:false)
                    sector.addArc(center:c,radius:r*0.443,startAngle:end,endAngle:start,clockwise:true)
                    sector.closeSubpath()
                    context.fill(sector,with:.color(tone.opacity(chosen ? 0.19 : 0.085)))
                    rim(0.932,a-arc*0.47,a+arc*0.47,tone,chosen ? 2.3 : 1.1)
                }
                var divider = Path()
                divider.move(to:point(a-arc/2,0.46)); divider.addLine(to:point(a-arc/2,0.895))
                context.stroke(divider,with:.color(border.opacity(0.68)),lineWidth:0.8)
                for tick in -4...4 {
                    let angle = a+Double(tick)*arc/10
                    var line = Path()
                    line.move(to:point(angle,tick == 0 ? 0.948 : 0.964))
                    line.addLine(to:point(angle,0.978))
                    let color = chosen ? tone : Color(hex:"#B9CBE2").opacity(tick == 0 ? 0.9 : 0.5)
                    context.stroke(line,with:.color(color),lineWidth:tick == 0 ? 1.6 : 0.9)
                }
            }
            let hub = Gradient(colors:[colors.inner,colors.outer].map { Color(hex:$0) })
            context.fill(circle(0.407),with:.radialGradient(hub,center:c,startRadius:8,endRadius:r*0.41))
            context.stroke(circle(0.437),with:.color(border.opacity(0.82)),lineWidth:0.85)
            context.stroke(circle(0.407),with:.color(border),lineWidth:0.85)
            if let i = selected, tones.indices.contains(i) {
                let a = Double(i)*arc
                rim(0.426,a-arc*0.37,a+arc*0.37,tones[i],2)
                let dot = point(a,0.426)
                context.fill(Path(ellipseIn:CGRect(x:dot.x-3,y:dot.y-3,width:6,height:6)),with:.color(tones[i]))
            }
        }
    }
}

// The studio and transient panel share the same point-based vector drawing.
struct WheelFace: View {
    let profile: Profile
    let index: Int
    let app: String
    let selected: String?
    var hover: String? = nil
    var hint: String = ""
    var page: Int = 0
    var pages: Int = 1
    var child = false
    private func labelWeight(selected:Bool) -> Font.Weight {
        if profile.transparency >= 75 { return selected ? .medium : .regular }
        return selected ? .semibold : .medium
    }

    // Gradually add contrast as the surface fades, without a hard edge at 50%.
    private var outline: Double {
        let t = max(0, Double(profile.transparency - 45) / 55)
        return t * t * (3 - 2 * t)
    }

    var body: some View {
        let keys = profile.keys(index)
        let style = profile.style(index)
        let tones = keys.map { Color(hex:style.colors[$0] ?? style.accent) }
        let selectedIndex = selected.flatMap { keys.firstIndex(of:$0) }
        let tone = selectedIndex.map { tones[$0] } ?? Color(hex:style.accent)
        let fg = Color(hex:"#F1F5FF")
        GeometryReader { geo in
            let r = min(geo.size.width,geo.size.height)/2
            let f = r/200
            ZStack {
                DialArt(tones:tones,selected:selectedIndex,hover:hover.flatMap { keys.firstIndex(of:$0) },finish:profile.finish,transparency:profile.transparency)
                    .shadow(color:.black.opacity(0.30),radius:8,y:4)
                ForEach(keys.indices,id:\.self) { i in
                    let key = keys[i]
                    let token = profile.slot(index,key).token
                    let a = Double(i)*2*Double.pi/Double(keys.count)
                    let chosen = selected == key || hover == key
                    let distance = r * (keys.count > 8 ? 0.711 : 0.695)
                    let tint = chosen || style.colors[key] != nil ? tones[i] : fg.opacity(token.isEmpty ? 0.4 : 0.82)
                    let symbol = profile.icons[profile.titles[index]]?[key] ?? profile.icon(token)
                    VStack(spacing:4*f) {
                        if profile.icons[profile.titles[index]]?[key] == nil,
                           let encoded = style.pngIcons?[key], let data = Data(base64Encoded:encoded),
                           let image = NSImage(data:data) {
                            Image(nsImage:image).resizable().scaledToFit().frame(height:22*f)
                        } else {
                            Image(systemName:symbol)
                            .font(.system(size:(keys.count > 8 ? 17 : 19)*f,weight:.medium))
                            .frame(height:22*f).foregroundStyle(tint)
                        }
                        Text(profile.label(index,key)).font(.system(size:(keys.count > 8 ? 12 : 13.6)*f,weight:labelWeight(selected:chosen)))
                            .foregroundStyle(chosen ? tones[i] : fg.opacity(token.isEmpty ? 0.52 : 1))
                            .lineLimit(1).minimumScaleFactor(0.68)
                    }
                    .wheelOutline(outline)
                    .frame(width:r * (keys.count <= 8 ? 0.48 : keys.count == 10 ? 0.374 : 0.317))
                    .position(x:r+sin(a)*distance,y:r-cos(a)*distance)
                }
                VStack(spacing:5*f) {
                    let center = !child && profile.centerSlot(index) && !profile.slot(index,"5").token.isEmpty
                    let idle = center ? profile.label(index,"5") : profile.appName(app)
                    Text(child ? "↩  " + profile.title(index) : profile.title(index))
                        .font(.system(size:12*f,weight:.medium)).foregroundStyle(fg.opacity(0.75))
                    Text(selected.map { profile.label(index,$0) } ?? idle)
                        .font(.system(size:18*f,weight:profile.transparency >= 75 ? .semibold : .bold)).foregroundStyle(tone)
                    let desc = selected.map { profile.hint(profile.slot(index,$0).token,app:app) } ?? ""
                    Text(selected == nil && center ? profile.language("点击圆心 · 松手取消","Click center · Release cancels") : (desc.isEmpty ? hint : desc))
                        .font(.system(size:12*f,weight:.medium)).foregroundStyle(fg.opacity(0.86))
                        .frame(height:15*f)
                    HStack(spacing:4*f) {
                        ForEach(0..<pages,id:\.self) { n in
                            Capsule().fill(tone.opacity(page == n ? 0.92 : 0.25)).frame(width:(page == n ? 13 : 4)*f,height:4*f)
                        }
                    }.padding(.top,4*f)
                }.wheelOutline(outline).lineLimit(1).minimumScaleFactor(0.60).frame(width:r*0.68).position(x:r,y:r)
            }
        }
        .aspectRatio(1,contentMode:.fit)
        .compositingGroup().opacity(Double(profile.wheelOpacity)/100)
    }
}

private extension View {
    func wheelOutline(_ strength:Double) -> some View {
        compositingGroup()
            .shadow(color:.black.opacity(0.78 * strength),radius:0.6,x:-0.45)
            .shadow(color:.black.opacity(0.78 * strength),radius:0.6,x:0.45)
            .shadow(color:.black.opacity(0.55 * strength),radius:1.1,y:0.35)
    }
}

@MainActor
final class WheelPanel: NSPanel {
    private var face: NSHostingView<WheelFace>?
    override var canBecomeKey: Bool { false }
    override var canBecomeMain: Bool { false }
    init() {
        super.init(contentRect:.zero,styleMask:[.borderless,.nonactivatingPanel],backing:.buffered,defer:false)
        isReleasedWhenClosed = false
        isOpaque = false; backgroundColor = .clear; hasShadow = false
        ignoresMouseEvents = true; hidesOnDeactivate = false; isFloatingPanel = true
        level = .popUpMenu
        collectionBehavior = [.canJoinAllSpaces,.fullScreenAuxiliary,.ignoresCycle,.stationary]
        animationBehavior = .none
        isExcludedFromWindowsMenu = true
    }
    func draw(_ wheel: WheelFace, geometry: DiscGeometry) {
        if let face { face.rootView = wheel }
        else {
            let hosted = NSHostingView(rootView:wheel)
            hosted.sizingOptions = []
            contentView = hosted; face = hosted
        }
        let r = geometry.radius
        let frame = NSRect(x:geometry.center.x-r,y:geometry.center.y-r,width:2*r,height:2*r)
        if self.frame != frame { setFrame(frame,display:true) }
        if !isVisible || closing {
            closing = false
            transition?.cancel()
            alphaValue = motion ? 0 : 1
            orderFrontRegardless()
            if motion { fade(to:1,duration:0.090) }
        }
    }

    private var transition: Task<Void,Never>?
    private var closing = false
    private var motion: Bool {
        face?.rootView.profile.motionEnabled(systemReduced:NSWorkspace.shared.accessibilityDisplayShouldReduceMotion) == true
    }
    func dismissWheel(cancelled:Bool) {
        transition?.cancel()
        closing = cancelled && motion && alphaValue > 0
        if closing { fade(to:0,duration:0.085) }
        else { orderOut(nil) }
    }
    // Reopening cancels the old task before it can hide the newly presented panel.
    private func fade(to end:CGFloat,duration:TimeInterval) {
        let start = alphaValue, began = ProcessInfo.processInfo.systemUptime
        transition = Task { @MainActor [weak self] in
            while !Task.isCancelled, let self {
                let t = min(1,(ProcessInfo.processInfo.systemUptime-began)/duration)
                self.alphaValue = end + (start-end)*(1-t)*(1-t)
                if t >= 1 {
                    if self.closing { self.orderOut(nil); self.closing = false }
                    return
                }
                try? await Task.sleep(nanoseconds:8_000_000)
            }
        }
    }
}
