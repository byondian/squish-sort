import XCTest

/// Takes the raw screens for the App Store pictures in each of the four languages. The captions,
/// colours and crops are put on afterwards by scripts/store_shots.py.
/// Run by .github/workflows/screenshots.yml only (the everyday checks skip it).
final class StoreShotTests: XCTestCase {
    private let languages: [(code: String, locale: String)] = [
        ("en", "en_GB"), ("ja", "ja_JP"), ("ko", "ko_KR"), ("zh-Hant", "zh_TW"),
    ]

    override func setUp() {
        continueAfterFailure = true
    }

    private func launch(_ shot: String, _ language: (code: String, locale: String)) -> XCUIApplication {
        let app = XCUIApplication()
        app.launchArguments = ["-uiTesting", "-hideTestTaps", "-storeShot", shot,
                               "-AppleLanguages", "(\(language.code))", "-AppleLocale", language.locale]
        app.launch()
        return app
    }

    /// Keeps the screen as "store-<language>-<name>".
    private func keep(_ name: String, _ language: String) {
        let attachment = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        attachment.name = "store-\(language)-\(name)"
        attachment.lifetime = .keepAlways
        add(attachment)
    }

    func testStorePictures() {
        for language in languages {
            let code = language.code

            // Boards: Bubble Bath with a squishy lifted (picture 1), and four more worlds (picture 5).
            for (name, id) in [("board", "bubblebath-14"), ("world1", "junglejam-14"), ("world2", "spacestation-14"),
                               ("world3", "starlight-14"), ("world4", "sweetfactory-14")] {
                let app = launch("level:\(id)", language)
                let jar = app.buttons["jar-0"]
                if jar.waitForExistence(timeout: 20) {
                    Thread.sleep(forTimeInterval: 1.5)
                    if name == "board" {
                        jar.tap()
                        Thread.sleep(forTimeInterval: 0.6)
                    }
                }
                keep(name, code)
                app.terminate()
            }

            // Picture 2: an ultra rare out of its capsule.
            var app = launch("reveal", language)
            let open = app.buttons["open-capsule"]
            if open.waitForExistence(timeout: 20) {
                open.tap()
                Thread.sleep(forTimeInterval: 1.0)
                // The capsule opens on the second tap.
                if open.exists && open.isHittable { open.tap() }
                _ = app.buttons["capsule-next"].waitForExistence(timeout: 12)
                Thread.sleep(forTimeInterval: 1.5)
            }
            keep("reveal", code)
            app.terminate()

            // Picture 3: a squishy being made in the Workshop: poured, given a face, dressed up.
            app = launch("workshop", language)
            func tap(_ id: String) {
                let button = app.buttons[id]
                if button.waitForExistence(timeout: 8) { button.tap() }
            }
            tap("ws-mould-egg")
            tap("ws-next")
            tap("ws-goo-foam")
            let stage = app.descendants(matching: .any)["ws-stage"]
            if stage.waitForExistence(timeout: 5) {
                stage.press(forDuration: 2.4)
                keep("make1", code)
                for _ in 0..<4 where !app.buttons["ws-next"].isEnabled { stage.press(forDuration: 2.0) }
            }
            tap("ws-next")
            tap("ws-bake")
            _ = app.buttons["ws-redo"].waitForExistence(timeout: 8)
            tap("ws-next")
            tap("ws-eyes-big-shine")
            tap("ws-face-mouths")
            tap("ws-mouths-big-smile")
            Thread.sleep(forTimeInterval: 0.8)
            keep("make2", code)
            tap("ws-next")
            tap("ws-part-bear")
            Thread.sleep(forTimeInterval: 0.8)
            keep("make3", code)
            app.terminate()

            // Picture 4: the Collection.
            app = launch("book", language)
            Thread.sleep(forTimeInterval: 3.5)
            keep("book", code)
            app.terminate()

            // Picture 6: Home with the Daily Jar and the Twist of the week, then the Twist's own card.
            app = launch("daily", language)
            _ = app.buttons["home-play"].waitForExistence(timeout: 20)
            Thread.sleep(forTimeInterval: 2.0)
            keep("home", code)
            let twist = app.buttons["home-weekly-twist"]
            if twist.waitForExistence(timeout: 5) {
                twist.tap()
                Thread.sleep(forTimeInterval: 2.0)
            }
            keep("twist", code)
            app.terminate()
        }
    }
}
