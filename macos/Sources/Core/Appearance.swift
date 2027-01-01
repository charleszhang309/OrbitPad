import Foundation

enum WheelFinish: String, Codable, CaseIterable {
    case midnight, graphite, plum, lagoon
    func title(_ l: Language) -> String {
        switch self {
        case .midnight: return l("午夜蓝","Midnight")
        case .graphite: return l("石墨灰","Graphite")
        case .plum: return l("暮紫","Plum")
        case .lagoon: return l("深海绿","Lagoon")
        }
    }
    var colors: (top:String,bottom:String,inner:String,outer:String) {
        switch self {
        case .midnight: return ("#343E54","#111622","#161C2A","#293346")
        case .graphite: return ("#47494D","#17181C","#1E1F24","#383A3E")
        case .plum: return ("#563956","#231729","#281D31","#48324F")
        case .lagoon: return ("#245058","#0C1C24","#122C32","#23444B")
        }
    }
}

extension Record where Fields == PadFields {
    func motionEnabled(systemReduced:Bool) -> Bool {
        self.animations && !self.reduceMotion && !systemReduced
    }
    mutating func resetFinish() {
        self.finish = .midnight
        self.transparency = 5
        self.reduceMotion = false
    }
    mutating func importAppearance(_ root:[String:Any]) throws {
        let theme = root["theme"] as? [String:Any] ?? [:]
        func field<T:Decodable>(_ key:String,_ fallback:T) throws -> T {
            guard let raw = theme[key] else { return fallback }
            let bytes = try JSONSerialization.data(withJSONObject:raw,options:.fragmentsAllowed)
            guard let value = try? JSONDecoder().decode(T.self,from:bytes) else { throw Problem.invalid }
            return value
        }
        self.finish = try field("finish",WheelFinish.midnight)
        self.transparency = try field("transparency",root["compact"] as? Bool == true ? 5 : 0)
        self.reduceMotion = try field("reduce_motion",false)
        self.wheelOpacity = try field("opacity",100)
        self.scale = try field("scale",100)
        if let value = root["animations"] {
            guard case .bool(let enabled) = try JSONDecoder().decode(JSON.self,from:JSONSerialization.data(withJSONObject:value,options:.fragmentsAllowed)) else { throw Problem.invalid }
            self.animations = enabled
        }
    }
}
