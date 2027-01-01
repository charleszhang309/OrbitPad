import AppKit

@MainActor private final class Board:PreviewBoard {
    var changeCount = 1
    var busy = 0, clears = 0
    var fail = false, backup = true
    var value = "before"
    var types:[NSPasteboard.PasteboardType]? {
        if busy > 0 {busy -= 1; return nil}
        return [.string]
    }
    func string(forType type:NSPasteboard.PasteboardType) -> String? {backup ? value : nil}
    func clearContents() -> Int {clears += 1; changeCount += 1; value = ""; return changeCount}
    func writeObjects(_ objects:[NSPasteboardWriting]) -> Bool {
        guard !fail, let text = (objects.first as? NSPasteboardItem)?.string(forType:.string) else {return false}
        value = text
        return true
    }
    func setString(_ string:String,forType type:NSPasteboard.PasteboardType) -> Bool {value = string; return true}
}

@main enum ClipboardChecks {
    @MainActor static func main() throws {
        let board = Board()
        board.busy = 4
        precondition((try? PreviewClipboard.copy("new",to:board)) == nil && board.clears == 0)
        board.backup = false
        precondition((try? PreviewClipboard.copy("new",to:board)) == nil && board.clears == 0)
        board.backup = true
        board.fail = true
        precondition((try? PreviewClipboard.copy("new",to:board)) == nil && board.value == "before")
        board.fail = false
        board.busy = 2
        try PreviewClipboard.copy("new",to:board)
        precondition(board.value == "new")
        let privateBoard = NSPasteboard.withUniqueName()
        defer {privateBoard.releaseGlobally()}
        try PreviewClipboard.copy("🚀\ntext",to:privateBoard)
        precondition(privateBoard.string(forType:.string) == "🚀\ntext")
        print("SmartClipboard passed · simulated failures and private AppKit pasteboard")
    }
}
