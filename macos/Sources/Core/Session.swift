import Foundation

enum PauseReason: Equatable {
    case manual, excluded, fullscreen, inactive, practice, recovery
    func title(_ l:Language) -> String {
        switch self {
        case .manual: return l("已暂停","Paused")
        case .excluded: return l("应用已排除","App excluded")
        case .fullscreen: return l("全屏暂停","Fullscreen pause")
        case .inactive: return l("会话暂停","Session inactive")
        case .practice: return l("练习中","Practicing")
        case .recovery: return l("恢复中","Recovery")
        }
    }
}

struct SessionPolicy {
    var manual = false
    var inactive = false
    var recovery = false
    var practice = false
    func reason(_ profile:Profile, bundle:String, fullscreen:Bool) -> PauseReason? {
        if recovery { return .recovery }
        if inactive { return .inactive }
        if practice { return .practice }
        if manual { return .manual }
        if profile.excludedApps.contains(bundle) { return .excluded }
        if profile.pauseFullscreen && fullscreen { return .fullscreen }
        return nil
    }
    static func needsWelcome(saved:Bool, draft:Bool, previous:Bool) -> Bool {
        !saved && !draft && !previous
    }
}

extension Record where Fields == PadFields {
    mutating func setWelcomeWheel(_ index:Int,for app:String,original:Profile) throws {
        if index == -1 && app != Layout.global { removeApp(app); return }
        let wheels = original.indices(app)
        guard wheels.contains(index) else { throw Problem.invalid }
        if app != Layout.global {
            self.app_labels[app] = original.app_labels[app]
            self.rules[app] = original.rules[app]
        }
        try link(app,[index] + wheels.filter { $0 != index })
    }
}
