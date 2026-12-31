import AppKit

/// No device remapping. The optional keypad listener exists only in ChatGPT;
/// voice-only shortcuts use a Carbon registration plus temporary Escape handling.
@MainActor
final class AssistantInput {
    enum Input: Equatable { case keyboard, mouse(Int), layer }
    let voice=LocalDictation()
    var feedback:((String)->Void)?
    var canBegin:(()->Bool)?
    var execute:((String,Target)->Void)?
    var lost:(()->Void)?
    private let tap=EventTap()
    private let shortcut=Launcher()
    private let focus=FocusWatch()
    private var layer=AssistantLayer()
    private var pinned:Target?
    private var source:Input?
    private var mouseHold = DictationMousePress()
    private var mousePress = UUID()
    private var holdMS = 400
    private var settings=AssistantSettings.defaults
    private var keypad=false
    private var consumedCodes=Set<Int64>()
    private var button:Int?
    private var ticket=0
    private var lastEvent=0.0
    private var guardTimer:Timer?
    private var l:Language {voice.language}
    private var now:Double { ProcessInfo.processInfo.systemUptime }
    var busy:Bool {voice.isActive || layer.active}
    init(){
        tap.filter={ [weak self] in self?.key($0,$1) ?? false }
        tap.disabled={ [weak self] in self?.reset();self?.lost?() }
        shortcut.invoke={ [weak self] in _=self?.begin(.keyboard) }
        shortcut.released={ [weak self] in self?.finish(.keyboard) }
        voice.onEnd={ [weak self] in self?.source=nil;self?.prune() }
        voice.feedback={ [weak self] message in self?.feedback?(message) }
    }
    func configure(_ profile:Profile,usable:Bool) {
        stop()
        settings=profile.assistant
        holdMS=profile.mouse_hold_ms
        voice.language=profile.language
        guard usable, NSWorkspace.shared.frontmostApplication?.bundleIdentifier == ChatCommand.bundle else {return}
        if profile.mouse_enabled {button=Trigger(rawValue:settings.voiceButton)?.button}
        guard profile.keyboard_enabled else {return}
        if settings.keypad {
            keypad=tap.start([.keyDown,.keyUp])
            if !keypad {feedback?(Problem.permission.message(l))}
        }
        if let chord=try? Chord(settings.voiceHotkey), !shortcut.start(chord,id:2) {
            feedback?(l("听写快捷键已被占用，请更换。","Dictation shortcut is in use. Choose another."))
        }
    }
    private func holdTarget() -> Bool {
        if let t=pinned {return t.isCurrent()}
        guard let t=Target.capture(), t.bundle==ChatCommand.bundle,t.hasWindow,t.actionable else {return false}
        pinned=t;lastEvent=now
        focus.follow(t) { [weak self] in
            if self?.pinned?.isCurrent() != true {self?.reset()}
        }
        let timer=Timer(timeInterval:0.35,repeats:true){[weak self] _ in
            MainActor.assumeIsolated {self?.watch()}
        }
        guardTimer=timer
        RunLoop.main.add(timer,forMode:.common)
        return true
    }
    private func watch() {
        guard let pinned, pinned.isCurrent() else {reset();return}
        if now-lastEvent>60 && !layer.pressed.isEmpty {reset();return}
        if source == .keyboard,voice.state == .listening,
           let chord=try? Chord(settings.voiceHotkey),
           !CGEventSource.keyState(.combinedSessionState,key:CGKeyCode(chord.code)) {reset();return}
        // Loss of a device can omit the final up event. Never treat it as a release.
        // A session tap consumes the down event before combinedSessionState
        // sees it. Only the physical state follows the held side button.
        if let number = mouseHold.active, let button = CGMouseButton(rawValue: UInt32(number)),
           !CGEventSource.buttonState(.hidSystemState, button: button) {
            // HID can see release just before the queued mouse-up reaches us.
            // Allow that real event to finish the press. Never invent a release.
            let press = mousePress
            DispatchQueue.main.asyncAfter(deadline: .now() + .milliseconds(40)) { [weak self] in
                guard let self, self.mousePress == press, self.mouseHold.active == number,
                      !CGEventSource.buttonState(.hidSystemState, button: button) else { return }
                self.reset()
            }
        }
        for (code,key) in AssistantLayer.padCodes where layer.pressed.contains(key) {
            if !CGEventSource.keyState(.combinedSessionState,key:CGKeyCode(code)) {reset();return}
        }
    }
    func mouse(_ type:CGEventType,_ number:Int,modifiers:Int) -> Bool {
        if type == .otherMouseUp {
            switch mouseHold.release(number) {
            case .pass: return false
            case .consume: return true
            case .finish: finish(.mouse(number)); return true
            }
        }
        if type == .otherMouseDragged { return mouseHold.ownsDrag(number) }
        guard type == .otherMouseDown else { return false }
        if mouseHold.active == number { reset() }
        mouseHold.newDown(number)
        guard number == button, modifiers == 0, mouseHold.active == nil,
              !CGEventSource.buttonState(.combinedSessionState,button:.left),begin(.mouse(number)) else {return false}
        mousePress = UUID()
        mouseHold.start(number)
        return true
    }
    private func begin(_ input:Input) -> Bool {
        guard !voice.isActive,voice.state == .idle,canBegin?()==true,holdTarget(),let pinned else {return false}
        guard keypad || tap.start([.keyDown]) else {reset();feedback?(Problem.permission.message(l));return false}
        source=input
        if case .mouse(let number) = input {
            voice.start(target: pinned, mouseButton: number, holdMS: holdMS)
        } else {
            voice.start(target: pinned)
        }
        return true
    }
    private func finish(_ input:Input) {
        guard source==input else {return}
        voice.finish()
        if voice.isActive && pinned?.isCurrent() != true {reset()}
    }
    private func key(_ type:CGEventType,_ event:CGEvent) -> Bool {
        let code=event.getIntegerValueField(.keyboardEventKeycode)
        if code==53 && type == .keyDown && busy { reset();return true }
        guard keypad, let key=AssistantLayer.padCodes[code] else {return false}
        let t=now
        if type == .keyUp {
            let owned=consumedCodes.remove(code) != nil
            guard layer.pressed.contains(key) else {return owned}
            lastEvent=t
            process(layer.up(key,t,settings))
            return true
        }
        guard type == .keyDown else {return false}
        if event.getIntegerValueField(.keyboardEventAutorepeat) != 0 {return consumedCodes.contains(code)}
        consumedCodes.remove(code)
        guard event.flags.orbitBits==0,canBegin?()==true,!voice.isActive,
              key==settings.trigger || layer.locked || layer.pressed.contains(settings.trigger),
              holdTarget() else {return false}
        lastEvent=t
        let effects=layer.down(key,t,settings)
        let consumed=layer.pressed.contains(key)
        if consumed {consumedCodes.insert(code)}
        process(effects)
        return consumed
    }
    private func process(_ effects:[AssistantLayer.Effect]) {
        guard let target=pinned,target.isCurrent() else {reset();return}
        for effect in effects {
            switch effect {
            case .held:feedback?(l("AI 助手 · 按住","AI Assistant · Hold"))
            case .lock(let flag):feedback?(flag ? l("AI 助手已锁定 · Esc 退出","AI locked · Esc to exit") : l("已解锁","Unlocked"))
            case .leave:break
            case .run(let token):
                if canBegin?()==true,!voice.isActive {execute?(token,target)}
            case .voiceStart:_=begin(.layer)
            case .voiceFinish:finish(.layer)
            }
        }
        ticket &+= 1
        if let time=layer.nextDeadline(settings) {
            let id=ticket
            DispatchQueue.main.asyncAfter(deadline:.now()+max(0.001,time-now)) { [weak self] in
                guard let self,self.ticket==id else {return}
                self.process(self.layer.advance(self.now,self.settings))
            }
        }
        prune()
    }
    private func prune() {
        guard !busy else {return}
        guardTimer?.invalidate();guardTimer=nil
        focus.stop();pinned=nil
        if !keypad {tap.stop()}
    }
    func reset() {
        layer.clear();ticket &+= 1
        mouseHold.cancel();source=nil
        voice.cancel()
        prune()
    }
    func stop() {
        keypad=false;button=nil;consumedCodes.removeAll()
        shortcut.stop();tap.stop()
        reset()
    }
}
