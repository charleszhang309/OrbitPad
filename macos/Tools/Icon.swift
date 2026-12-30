import AppKit

// Point-based rendition of development/build_kine_icon.py, including native 1x and 2x sizes.
let output = URL(fileURLWithPath:CommandLine.arguments[1])
for logical in [16,32,128,256,512] {
    for scale in [1,2] {
        let n = logical*scale
        let rep = NSBitmapImageRep(bitmapDataPlanes:nil,pixelsWide:n,pixelsHigh:n,bitsPerSample:8,samplesPerPixel:4,hasAlpha:true,
                                   isPlanar:false,colorSpaceName:.deviceRGB,bytesPerRow:0,bitsPerPixel:0)!
        NSGraphicsContext.saveGraphicsState()
        NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep:rep)
        let factor = CGFloat(n)/1024
        NSGraphicsContext.current?.cgContext.scaleBy(x:factor,y:factor)
        let box = NSBezierPath(roundedRect:NSRect(x:88,y:88,width:848,height:848),xRadius:194,yRadius:194)
        NSGradient(starting:NSColor(srgbRed:0.13,green:0.20,blue:0.29,alpha:1),
                   ending:NSColor(srgbRed:0.04,green:0.08,blue:0.13,alpha:1))!.draw(in:box,angle:-90)
        box.lineWidth = 7
        NSColor(srgbRed:0.23,green:0.32,blue:0.41,alpha:1).setStroke(); box.stroke()
        let fill = NSGradient(starting:NSColor(srgbRed:0.52,green:0.91,blue:0.81,alpha:1),
                              ending:NSColor(srgbRed:0.36,green:0.77,blue:1,alpha:1))!
        for (i,h) in [336.0,584.0,432.0,256.0].enumerated() {
            let shape = NSBezierPath(roundedRect:NSRect(x:215+CGFloat(i)*164,y:512-h/2,width:102,height:h),xRadius:51,yRadius:51)
            fill.draw(in:shape,angle:-90)
        }
        NSGraphicsContext.restoreGraphicsState()
        let file = "icon_\(logical)x\(logical)" + (scale == 2 ? "@2x" : "") + ".png"
        try rep.representation(using:.png,properties:[:])!.write(to:output.appendingPathComponent(file))
    }
}
