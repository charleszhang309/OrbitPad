import SwiftUI

@main
struct ContextChecks {
    @MainActor static func main() async throws {
        try probeChecks()
        var checks = 0
        func check(_ value: Bool, _ line: Int = #line) {
            precondition(value,"Context check at line \(line)")
            checks += 1
        }
        let old = Profile.fresh(language:.zh)
        var json = try ProfileCodec.object(ProfileCodec.encoded(old))
        json["context_rules"] = nil; json["site_matching"] = nil
        var p = try ProfileCodec.decode(JSONSerialization.data(withJSONObject:json))
        check(p == old)
        let bundle = Apps.chrome
        let window = ContextRule(app:bundle,mode:.contains,value:"project",ring:"files")
        let exact = ContextRule(app:bundle,mode:.title,value:"Project A",ring:"edit")
        let kind = ContextRule(app:bundle,mode:.class,value:"AXDialog",ring:"text")
        p.context_rules = [window,exact,kind]
        func hit(_ host: String = "", _ title: String = "PROJECT A", _ type: String = "") -> String? {
            p.matching(bundle,title:title,kind:type,host:host)?.ring
        }
        check(hit() == "files")
        p.context_rules.swapAt(0,1)
        check(hit() == "edit")
        p.context_rules[0].enabled = false
        check(hit() == "files")
        p.context_rules.remove(at:1)
        check(hit("","","axdialog") == "text")
        check(hit() == nil)
        p.context_rules = [window]
        let first = p.titles.count
        for wheel in WebWheel.allCases { try p.installWeb(wheel) }
        check(!p.site_matching && hit("github.com") == "files")
        check(old.rules == p.rules && old.extras == p.extras && old.titles == Array(p.titles.prefix(first)))
        check(old.layers == Array(p.layers.prefix(first)) && old.mouseExtras == p.mouseExtras)
        check(WebWheel.catalog.count == 27)
        for (n,wheel) in WebWheel.allCases.enumerated() {
            let i = first+n
            check(p.style(i).accent == ["#66DDB6","#BAABFF","#FF91B4"][n])
            check(p.keys(i).joined() == "89632147" && p.centerSlot(i))
            check(p.designIndices(bundle).contains(i) && !p.indices(bundle).contains(i))
            let codes = [[31,32,40,3,46,27,1,24,44],[44,17,30,16,44,11,33,3,47],[126,49,124,3,125,46,123,2,49]][n]
            let bits = [[10,8,8,8,3,8,10,8,8],[0,0,8,0,2,0,8,8,0],Array(repeating:0,count:9)][n]
            for (j,key) in WebWheel.keys.enumerated() {
                let token = p.slot(i,key).token
                let entry = WebWheel.catalog[token]
                check(entry?.wheel == wheel && entry?.action.code == codes[j] && entry?.action.bits == bits[j])
                check(Portable.token(token) == nil && (try? p.plan(for:token)) == nil)
            }
            check((try? Portable.export(p,index:i)) == nil)
        }
        let before = p
        check((try? p.installWeb(.github)) == nil && p == before)
        p.site_matching = true
        check(hit("github.com") == p.titles[first+1])
        check(hit("chatgpt.com") == p.titles[first])
        check(hit("github.com.example.org") == "files")
        check(hit("github.com.evil") == "files")
        check(hit("bilibili.com") == p.titles[first+2] && hit("www.bilibili.com") == p.titles[first+2])
        check(SiteHost.matches("www.bilibili.com","bilibili.com") && !SiteHost.matches("github.com","www.github.com"))
        p.context_rules.append(.init(app:"",mode:.host,value:"bilibili.com",ring:"edit"))
        check(hit("bilibili.com") == "edit")
        p.context_rules.append(.init(app:"",mode:.domain,value:"github.com",ring:"common"))
        check(hit("docs.github.com") == "common" && hit("notgithub.com") == "files")
        check(hit("github.com") == p.titles[first+1])
        p.context_rules.swapAt(2,5)
        check(hit("github.com") == "common")
        p.context_rules[2].enabled = false
        check(hit("github.com") == p.titles[first+1])
        check(hit("") == "files")
        let result = p.matching(bundle,title:"project",kind:"",host:"chatgpt.com")
        check(p.startWheel(group:bundle,fixed:"browser",match:result,last:nil).1 == 1)
        check(p.startWheel(group:bundle,fixed:"",match:result,last:3).1 == first)
        check(p.startWheel(group:bundle,fixed:"",match:nil,last:nil).1 == 1)
        check(p.startWheel(group:p.group(bundle:"other.app",hasWindow:true),fixed:"",match:nil,last:nil).1 == 0)
        p.global_follow = false
        check(hit("github.com") == nil)
        p.global_follow = true; p.excludedApps = [bundle]
        check(hit("github.com") == nil)
        p.excludedApps = []
        check(SiteHost.domain("GitHub.COM.") == "github.com")
        for bad in ["https://github.com","github.com/x","a@b.co","github.com:80","a..com","-a.com","a.com?x","a.com#x"] {
            check(SiteHost.domain(bad) == nil)
        }
        let data = try ProfileCodec.encoded(p)
        check(try ProfileCodec.decode(data) == p)
        let text = String(decoding:data,as:UTF8.self)
        check(!text.contains("x=1") && !text.contains("Project A"))
        var draft = Draft(old)
        try draft.replace(p)
        check(!draft.value.site_matching)
        draft.undo()
        check(draft.value == old)
        var invalid = p
        invalid.context_rules.append(window)
        check((try? invalid.validate()) == nil)
        invalid.context_rules = (0..<128).map { ContextRule(app:bundle,mode:.contains,value:"t\($0)",ring:"common") }
        try invalid.validate()
        invalid.context_rules.append(window)
        check((try? invalid.validate()) == nil)
        invalid = p
        invalid.layers[first]["8"] = Slot("OS:github.com:Ctrl+Q")
        check((try? invalid.validate()) == nil)
        var preview = PreviewState()
        preview.start()
        let id = preview.ticket
        check(!preview.tick(id) && preview.remaining == 2)
        preview.clear()
        check(!preview.tick(id))
        let sample = PreviewState.Result(app:bundle,name:"Browser",title:"Private",kind:"AXWindow",host:"example.com")
        preview.finish(id,sample)
        check(preview.result == nil)
        preview.start()
        let next = preview.ticket
        check(!preview.tick(next) && !preview.tick(next) && preview.tick(next))
        preview.finish(next,sample)
        check(preview.result?.title == "Private" && PreviewState.lifetime == 60)
        preview.expire(next)
        check(preview.result == nil)
        preview.start(); preview.finish(preview.ticket,nil)
        check(preview.failed && preview.result == nil)
        let dir = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
        defer { try? FileManager.default.removeItem(at:dir) }
        var store = ProfileStore(directory:dir)
        _ = try store.load()
        try store.save(p)
        check(try store.load() == p)
        print("\(checks) context assertions passed plus probe checks")
        if CommandLine.arguments.contains("--screens") { try await screens() }
    }

    @MainActor static func screens() async throws {
        guard Bundle.main.bundleIdentifier?.hasSuffix(".Review") == true,
              CommandLine.arguments.contains("--review-pages") else { throw Problem.invalid }
        _ = NSApplication.shared
        let runtime = Runtime()
        let studio = Studio(runtime,personal:false)
        for lang in [Language.zh,.en] {
            studio.draftForReview(lang)
            guard studio.change("", { p in
                for wheel in WebWheel.allCases { try p.installWeb(wheel) }
                p.site_matching = true
                p.context_rules.append(.init(app:Apps.textEdit,mode:.contains,value:"OrbitPad",ring:"edit"))
            }) else { throw Problem.invalid }
            let rect = NSRect(x:-15000,y:-15000,width:890,height:620)
            let w = NSWindow(contentRect:rect,styleMask:.borderless,backing:.buffered,defer:false)
            w.isReleasedWhenClosed = false
            w.appearance = NSAppearance(named:lang == .zh ? .aqua : .darkAqua)
            let host = NSHostingView(rootView:AppsPage(context:true).environmentObject(studio)
                .padding(20).background(Color(nsColor:.windowBackgroundColor)).tint(Color.orbit))
            host.sizingOptions = []
            w.contentView = host; w.setContentSize(rect.size); w.orderBack(nil)
            try await Task.sleep(for:.milliseconds(400))
            host.layoutSubtreeIfNeeded()
            guard let rep = host.bitmapImageRepForCachingDisplay(in:host.bounds) else { throw Problem.invalid }
            host.cacheDisplay(in:host.bounds,to:rep)
            guard let png = rep.representation(using:.png,properties:[:]) else { throw Problem.invalid }
            try png.write(to:URL(fileURLWithPath:"docs/images/macos-context.\(lang.rawValue).png"))
            w.orderOut(nil)
        }
    }
}
