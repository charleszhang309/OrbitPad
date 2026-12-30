import Foundation

/// Only the focused editor can receive content. This decision never needs a string from a draft.
enum ComposerPolicy {
    static let bundle = "com.openai.codex"
    enum Decision: Equatable { case allowed, existingDraft, uncertain }
    static func decide(bundleID: String, currentWindow: Bool, focused: Bool,
                       identified: Bool, enabled: Bool, writable: Bool,
                       count: Int?, caret: NSRange?) -> Decision {
        guard bundleID == bundle, currentWindow, focused, identified, enabled else { return .uncertain }
        guard let count, count >= 0 else { return .uncertain }
        if count != 0 { return .existingDraft }
        guard writable, caret == NSRange(location: 0, length: 0) else { return .uncertain }
        return .allowed
    }

    // Positive, exact metadata only. Never inspect the field value, enclosing document or names
    // of neighbouring controls. A changed or unrecognised composer safely loses this feature.
    static func identifiesEditor(identifier: String?, placeholder: String?) -> Bool {
        let ids = ["prompt-textarea", "chatgpt-composer", "codex-composer", "composer-text-input"]
        if let identifier, ids.contains(identifier) { return true }
        guard let placeholder else { return false }
        let allowed = ["Ask anything", "Ask ChatGPT", "Message ChatGPT", "Ask Codex",
                       "有问题，尽管问", "询问 ChatGPT", "给 ChatGPT 发送消息", "询问 Codex"]
        return allowed.contains(placeholder)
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
