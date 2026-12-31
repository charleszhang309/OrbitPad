import Foundation

struct AssistantFields: Codable, Equatable {
    var keypad=false
    var trigger="2"
    var holdMS=350
    var doubleMS=300
    var shortPress="OP:model"
    var bindings=["1":"OP:capture","3":"OP:launch","4":"OP:P1","5":"OP:voice","6":"OP:P2","7":"OP:prev","8":"OP:P3","9":"OP:next"]
    var appPath=""
    var voiceButton=0
    var voiceHotkey=""
}
typealias AssistantSettings=Record<AssistantFields>
extension Record where Fields==AssistantFields {
    static var defaults:Self { Self(AssistantFields()) }
    static var digits:[String] {ChatWheel.order}
    mutating func moveTrigger(to key:String) {
        guard Self.digits.contains(key),key != self.trigger else {return}
        let previous=self.trigger, action=self.bindings.removeValue(forKey:key)
        self.bindings[previous]=action
        self.trigger=key
    }
    func validVoiceBinding(in p:Profile) throws {
        if self.voiceButton != 0 {
            guard let button=Trigger(rawValue:self.voiceButton),[.forward,.back,.middle].contains(button),
                  !(p.mouse_button==button && p.mouse_mods==0) else {
                throw Problem("听写键和圆盘呼出键需要分开。","Choose different buttons for dictation and the wheel.")
            }
        }
        if !self.voiceHotkey.isEmpty {
            let chord=try Chord(self.voiceHotkey)
            guard chord.bits & 13 != 0, ![36,48,49,53,76].contains(chord.code) else {throw Problem.shortcut}
        }
        if !self.appPath.isEmpty { try Step(.app,self.appPath).validate() }
    }
}
extension Record where Fields==PadFields {
    func hasAIReference(_ token:String)->Bool {
        self.assistant.shortPress == token || self.assistant.bindings.values.contains(token)
    }
    func checkAssistant() throws {
        let a=self.assistant
        guard AssistantSettings.digits.contains(a.trigger),
              Set(a.bindings.keys)==Set(AssistantSettings.digits).subtracting([a.trigger]),
              (150...1500).contains(a.holdMS), (150...700).contains(a.doubleMS), a.shortPress != "OP:voice" else {throw Problem.invalid}
        try a.validVoiceBinding(in:self)
        for token in [a.shortPress]+Array(a.bindings.values) {
            if dial(token) != nil || token.isEmpty || ["OP:voice","OP:launch"].contains(token) || ChatCommand.get(token) != nil {continue}
            _=try plan(for:token)
        }
    }
}

// Dedicated keypad key codes only. The screen simulator feeds the same state machine.
// A first tap has to expire before dispatch, so a double tap never fires the short action.
struct AssistantLayer {
    enum Effect:Equatable {
        case run(String), lock(Bool), held, leave, voiceStart, voiceFinish
    }
    static let padCodes:[Int64:String]=[83:"1",84:"2",85:"3",86:"4",87:"5",88:"6",89:"7",91:"8",92:"9"]
    private(set) var locked=false
    private(set) var held=false
    private(set) var pressed=Set<String>()
    private var began:TimeInterval?
    private var pending:TimeInterval?
    private var voiceKey:String?
    var active:Bool {locked || held || began != nil || pending != nil || !pressed.isEmpty}
    func nextDeadline(_ s:AssistantSettings)->TimeInterval? {
        pending ?? (held ? nil : began.map { $0 + Double(s.holdMS)/1000 })
    }
    mutating func clear(){self=AssistantLayer()}
    mutating func advance(_ now:TimeInterval,_ s:AssistantSettings)->[Effect] {
        if let pending, now >= pending {
            self.pending=nil
            return s.shortPress.isEmpty ? []:[.run(s.shortPress)]
        }
        if let began,!held,now-began+1e-6 >= Double(s.holdMS)/1000 {
            held=true;return [.held]
        }
        return []
    }
    mutating func down(_ key:String,_ now:TimeInterval,_ s:AssistantSettings)->[Effect] {
        var effects=advance(now,s)
        guard !pressed.contains(key) else {return effects}
        if key==s.trigger {
            pressed.insert(key)
            if locked { locked=false;pending=nil;effects.append(.lock(false)) }
            else if pending != nil { locked=true;pending=nil;effects.append(.lock(true)) }
            else { began=now }
        } else if locked || began != nil {
            guard let action=s.bindings[key] else {return effects}
            pressed.insert(key)
            if !held && !locked {held=true;effects.append(.held)}
            if action=="OP:voice" {if voiceKey==nil { voiceKey=key;effects.append(.voiceStart) }}
            else if !action.isEmpty { effects.append(.run(action)) }
        }
        return effects
    }
    mutating func up(_ key:String,_ now:TimeInterval,_ s:AssistantSettings)->[Effect] {
        guard pressed.remove(key) != nil else {return []}
        var result=advance(now,s)
        if voiceKey==key {voiceKey=nil;result.append(.voiceFinish)}
        if key==s.trigger, began != nil {
            began=nil
            if voiceKey != nil {voiceKey=nil;result.append(.voiceFinish)}
            if held {held=false;result.append(.leave)}
            else {pending=now+Double(s.doubleMS)/1000}
        }
        return result
    }
}

/// A consumed mouse-down owns its drag and up even if the voice session ends
/// first. A fresh down on that button supersedes any lost release.
struct DictationMousePress {
    enum Release { case pass, consume, finish }
    private(set) var active: Int?
    private var cancelled = Set<Int>()

    mutating func start(_ button: Int) {
        cancelled.remove(button)
        active = button
    }

    mutating func cancel() {
        if let active { cancelled.insert(active) }
        active = nil
    }

    mutating func newDown(_ button: Int) {
        cancelled.remove(button)
    }

    func ownsDrag(_ button: Int) -> Bool {
        active == button || cancelled.contains(button)
    }

    mutating func release(_ button: Int) -> Release {
        guard active == button else {
            return cancelled.remove(button) == nil ? .pass : .consume
        }
        active = nil
        return .finish
    }
}
