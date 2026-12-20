import XCTest

/// Opens the scenes of the App Store preview video one after another while the simulator's screen is
/// being recorded. With "-previewDemo" the app plays each scene by itself (the snake pulled about in
/// the Squish Room, a quick sort, an ultra rare out of its capsule, then Home) and notes when each one
/// began in /tmp/preview-marks.txt, so the recording can be cut afterwards.
/// Run by .github/workflows/preview.yml only (the everyday checks skip it).
final class PreviewTests: XCTestCase {
    override func setUp() {
        continueAfterFailure = true
    }

    /// Opens the app on a staged screen and leaves it alone for as long as the scene takes.
    private func play(_ shot: String, seconds: TimeInterval) {
        let app = XCUIApplication()
        app.launchArguments = ["-uiTesting", "-hideTestTaps", "-previewDemo", "-storeShot", shot,
                               "-AppleLanguages", "(en)", "-AppleLocale", "en_GB"]
        app.launch()
        Thread.sleep(forTimeInterval: seconds)
        app.terminate()
    }

    func testPreviewScenes() {
        play("room", seconds: 12)
        play("level:toyshop-05", seconds: 16)
        play("reveal", seconds: 12)
        play("gifts", seconds: 8)
    }
}
