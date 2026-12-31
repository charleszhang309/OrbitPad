import Foundation

/// Only the focused editor can receive content. This decision never needs a string from a draft.
enum ComposerPolicy {
    static let bundle = "com.openai.codex"
    static func insertionPoint(role: String?, secure: Bool, focused: Bool, enabled: Bool,
                               writable: Bool, selection: NSRange?) -> Int? {
        guard role == "AXTextArea" || role == "AXTextField" || role == "AXComboBox",
              !secure, focused, enabled, writable, let range = selection,
              range.location >= 0, range.length >= 0,
              range.length < NSNotFound - range.location else { return nil }
        return range.location + range.length
    }

    static func singleEvent(_ text:String)->Bool {
        validPayload(text) && text.utf16.count<=2048 &&
        text.rangeOfCharacter(from:CharacterSet.controlCharacters.union(.newlines)) == nil
    }

    static func validPayload(_ text: String) -> Bool {
        guard text.utf8.count <= 65_536,
              !text.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else { return false }
        return text.unicodeScalars.allSatisfy {
            $0 == "\n" || $0 == "\r" || $0 == "\t" || !CharacterSet.controlCharacters.contains($0)
        }
    }
}

/// A result must be final, belong to this press, and arrive after release.
struct VoiceSession {
    enum Phase: Equatable { case idle, listening, transcribing }
    private(set) var id = UUID()
    private(set) var phase: Phase = .idle
    private(set) var heardInput = false
    mutating func start() -> UUID? {
        guard phase == .idle else { return nil }
        id = UUID()
        phase = .listening
        heardInput = false
        return id
    }
    mutating func acknowledgeAudio(_ session: UUID) -> Bool {
        guard id == session, phase == .listening, !heardInput else { return false }
        heardInput = true
        return true
    }
    mutating func release() -> Bool {
        guard phase == .listening, heardInput else { return false }
        phase = .transcribing
        return true
    }
    func acceptsFinal(_ session: UUID) -> Bool { session == id && phase == .transcribing }
    mutating func clear() { self = VoiceSession() }
}
