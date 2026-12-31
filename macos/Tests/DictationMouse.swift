import Foundation

@main
enum DictationMouseTests {
    static func main() {
        for button in [2, 3, 4] {
            var press = DictationMousePress()
            let other = button == 3 ? 4 : 3
            press.start(button)
            precondition(press.ownsDrag(button))
            precondition(press.release(other) == .pass)
            precondition(press.release(button) == .finish)
            precondition(press.release(button) == .pass)

            press.start(button)
            press.cancel() // Esc
            press.cancel() // repeated reset while switching apps
            precondition(press.active == nil && press.ownsDrag(button))
            precondition(!press.ownsDrag(other))
            press.newDown(other)
            press.start(other)
            precondition(press.release(button) == .consume)
            precondition(!press.ownsDrag(button))
            precondition(press.release(other) == .finish)

            press.start(button)
            press.cancel() // disconnect without a release
            press.newDown(button) // next click belongs to another app
            precondition(!press.ownsDrag(button))
            precondition(press.release(button) == .pass)
            press.start(button)
            press.cancel()
            precondition(press.release(button) == .consume)
            precondition(press.release(button) == .pass)
        }
        print("PASS: 36 mouse press, cancellation and release checks")
    }
}
