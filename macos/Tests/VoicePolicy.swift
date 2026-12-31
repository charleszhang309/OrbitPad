import Foundation

// Standalone. No GUI, system permissions, application data, microphone, or network.
@main
enum VoicePolicyTests {
    static func main() {
        var checks = 0
        func expect(_ condition: Bool, _ name: String) {
            precondition(condition, name)
            checks += 1
        }

        for role in ["AXTextArea", "AXTextField", "AXComboBox", "AXButton"] {
            for flags in 0..<16 {
                for range: NSRange? in [nil, NSRange(location: NSNotFound, length: 0),
                    NSRange(location: NSNotFound-1, length: 2), NSRange(location: 0, length: 0),
                    NSRange(location: 1, length: 0), NSRange(location: 0, length: 2)] {
                    let point = ComposerPolicy.insertionPoint(role: role, secure: flags & 1 != 0,
                        focused: flags & 2 != 0, enabled: flags & 4 != 0, writable: flags & 8 != 0,
                        selection: range)
                    if flags == 14, role != "AXButton", let range, range.location <= 1 {
                        let draft = NSMutableString(string: "xy")
                        if let point { draft.insert("文", at: point) }
                        expect(draft as String == ["文xy", "x文y", "xy文"][NSMaxRange(range)], "preserve draft")
                    } else { expect(point == nil, "reject invalid field or range") }
                }
            }
        }
        expect(ComposerPolicy.validPayload("测试\r\n\tMessage\n确认"), "multiline prompt")
        expect(!ComposerPolicy.validPayload(" \t\n "), "blank prompt")
        expect(!ComposerPolicy.validPayload("abc\u{0}def"), "invalid control character")
        expect(!ComposerPolicy.validPayload(String(repeating: "文", count: 22_000)), "UTF-8 byte limit")

        expect(ComposerPolicy.singleEvent("请分析当前问题，先不要修改。"),"safe single line")
        for forbidden in ["\n","\r","\t","\u{2028}","\u{2029}","\u{0}","\u{1b}"] {
            expect(!ComposerPolicy.singleEvent("a"+forbidden+"b"),"no control event")
        }
        expect(!ComposerPolicy.singleEvent(String(repeating:"🌐",count:1025)),"bound UTF16 units")
        var voice = VoiceSession()
        expect(!voice.release(), "stray release")
        let cancelled = voice.start()!
        expect(!voice.release(), "released before capture")
        voice.clear()
        expect(!voice.acknowledgeAudio(cancelled), "old audio after cancellation")
        let active = voice.start()!
        expect(!voice.acknowledgeAudio(cancelled), "old audio while listening again")
        expect(voice.start() == nil, "repeated press")
        expect(voice.acknowledgeAudio(active), "first current buffer")
        expect(!voice.acknowledgeAudio(active), "do not extend deadline on repeated buffers")
        expect(!voice.acceptsFinal(active), "no insertion while held")
        expect(voice.release(), "release after first buffer")
        expect(!voice.release(), "repeated release")
        expect(voice.start() == nil, "press while transcribing")
        expect(!voice.acceptsFinal(cancelled), "stale recognition result")
        expect(voice.acceptsFinal(active), "only released session can insert")
        voice.clear()
        expect(!voice.acceptsFinal(active), "duplicate callback after completion")
        let interrupted = voice.start()!
        expect(voice.acknowledgeAudio(interrupted) && voice.release(), "next press")
        voice.clear()
        expect(!voice.acceptsFinal(interrupted), "cancelled during transcription")
        print("VoicePolicy passed \(checks) checks")
    }
}
