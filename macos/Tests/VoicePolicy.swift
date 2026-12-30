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

        let counts: [Int?] = [nil, -1, 0, 1]
        let selections: [NSRange?] = [nil, NSRange(location: NSNotFound, length: 0),
            NSRange(location: 0, length: 0), NSRange(location: 1, length: 0),
            NSRange(location: 0, length: 1)]
        var permitted = 0
        for bits in 0..<64 {
            for count in counts {
                for caret in selections {
                    let decision = ComposerPolicy.decide(
                        bundleID: bits & 1 == 0 ? "com.example.notes" : "com.openai.codex",
                        currentWindow: bits & 2 != 0, focused: bits & 4 != 0,
                        identified: bits & 8 != 0, enabled: bits & 16 != 0,
                        writable: bits & 32 != 0, count: count, caret: caret)
                    if decision == .allowed { permitted += 1 }
                    let safe = bits == 63 && count == 0 && caret == NSRange(location: 0, length: 0)
                    expect((decision == .allowed) == safe, "editor metadata \(bits)")
                }
            }
        }
        expect(permitted == 1, "only one safe combination")
        let existing = ComposerPolicy.decide(bundleID: "com.openai.codex", currentWindow: true,
            focused: true, identified: true, enabled: true, writable: false, count: 1, caret: nil)
        expect(existing == .existingDraft, "warn even when the draft is read-only")
        expect(ComposerPolicy.identifiesEditor(identifier: "prompt-textarea", placeholder: nil), "editor ID")
        expect(ComposerPolicy.identifiesEditor(identifier: nil, placeholder: "询问 ChatGPT"), "Chinese editor")
        expect(ComposerPolicy.identifiesEditor(identifier: nil, placeholder: "Ask Codex"), "English editor")
        expect(!ComposerPolicy.identifiesEditor(identifier: nil, placeholder: nil), "no identity")
        expect(!ComposerPolicy.identifiesEditor(identifier: "search", placeholder: "Search ChatGPT"), "search")
        expect(!ComposerPolicy.identifiesEditor(identifier: "prompt-textarea-copy", placeholder: "Ask"), "partial identity")
        expect(ComposerPolicy.validPayload("测试\r\n\tMessage\n确认"), "multiline prompt")
        expect(!ComposerPolicy.validPayload(" \t\n "), "blank prompt")
        expect(!ComposerPolicy.validPayload("abc\u{0}def"), "invalid control character")
        expect(!ComposerPolicy.validPayload(String(repeating: "文", count: 22_000)), "UTF-8 byte limit")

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
