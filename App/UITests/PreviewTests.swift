import XCTest

/// Plays the scenes of the App Store preview video while the simulator's screen is being recorded:
/// the snake pulled about in the Squish Room, a quick sort, an ultra rare out of its capsule and Home.
/// Each scene prints "PREVIEW-MARK <name> <start|end> <time>" so the recording can be cut afterwards.
/// Run by .github/workflows/preview.yml only (the everyday checks skip it).
final class PreviewTests: XCTestCase {
    override func setUp() {
        continueAfterFailure = true
    }

    private func launch(_ shot: String) -> XCUIApplication {
        let app = XCUIApplication()
        app.launchArguments = ["-uiTesting", "-hideTestTaps", "-storeShot", shot, "-AppleLanguages", "(en)", "-AppleLocale", "en_GB"]
        app.launch()
        return app
    }

    private func mark(_ name: String, _ edge: String) {
        print("PREVIEW-MARK \(name) \(edge) \(Date().timeIntervalSince1970)")
    }

    func testPreviewScenes() {
        // 1. The snake: pulled out long, swung across, then let go.
        var app = launch("room")
        Thread.sleep(forTimeInterval: 3.0)
        let window = app.windows.firstMatch
        func at(_ x: Double, _ y: Double) -> XCUICoordinate { window.coordinate(withNormalizedOffset: CGVector(dx: x, dy: y)) }
        mark("snake", "start")
        at(0.42, 0.42).press(forDuration: 0.2, thenDragTo: at(0.18, 0.24), withVelocity: .slow, thenHoldForDuration: 0.3)
        Thread.sleep(forTimeInterval: 0.9)
        at(0.5, 0.45).press(forDuration: 0.2, thenDragTo: at(0.84, 0.26), withVelocity: .default, thenHoldForDuration: 0.3)
        Thread.sleep(forTimeInterval: 0.9)
        at(0.5, 0.45).press(forDuration: 0.2, thenDragTo: at(0.5, 0.16), withVelocity: .fast, thenHoldForDuration: 0.2)
        Thread.sleep(forTimeInterval: 1.6)
        mark("snake", "end")
        app.terminate()

        // 2. A quick sort: Toy Shop's showpiece board, where every move finishes a jar.
        app = launch("level:toyshop-05")
        if app.buttons["jar-0"].waitForExistence(timeout: 20) {
            Thread.sleep(forTimeInterval: 1.5)
            mark("sort", "start")
            for move in [[6, 0], [2, 6], [1, 2], [7, 1], [3, 7], [8, 3], [4, 8]] {
                app.buttons["jar-\(move[0])"].tap()
                app.buttons["jar-\(move[1])"].tap()
                Thread.sleep(forTimeInterval: 0.35)
            }
            _ = app.buttons["win-next"].waitForExistence(timeout: 10)
            Thread.sleep(forTimeInterval: 2.5)
            mark("sort", "end")
        }
        app.terminate()

        // 3. An ultra rare out of its capsule.
        app = launch("reveal")
        let open = app.buttons["open-capsule"]
        if open.waitForExistence(timeout: 20) {
            Thread.sleep(forTimeInterval: 0.8)
            mark("reveal", "start")
            open.tap()
            Thread.sleep(forTimeInterval: 1.0)
            if open.exists && open.isHittable { open.tap() }
            _ = app.buttons["capsule-next"].waitForExistence(timeout: 12)
            Thread.sleep(forTimeInterval: 3.0)
            mark("reveal", "end")
        }
        app.terminate()

        // 4. Home, with the logo and the Buddy, to end on.
        app = launch("gifts")
        _ = app.buttons["home-play"].waitForExistence(timeout: 20)
        mark("home", "start")
        Thread.sleep(forTimeInterval: 4.5)
        mark("home", "end")
        app.terminate()
    }
}
