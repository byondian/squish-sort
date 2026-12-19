import XCTest

/// Looks for the best screens for the App Store pictures: many candidates, in English only.
/// Run by .github/workflows/store-scout.yml only (the everyday checks skip it).
final class StoreScoutTests: XCTestCase {
    override func setUp() {
        continueAfterFailure = true
    }

    private func launch(_ shot: String) -> XCUIApplication {
        let app = XCUIApplication()
        app.launchArguments = ["-uiTesting", "-storeShot", shot, "-AppleLanguages", "(en)", "-AppleLocale", "en_GB"]
        app.launch()
        return app
    }

    private func keep(_ name: String) {
        let attachment = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        attachment.name = "scout-\(name)"
        attachment.lifetime = .keepAlways
        add(attachment)
    }

    func testCandidates() {
        // A board from each world, at rest and with a squishy lifted.
        for id in ["toyshop-12", "sweetfactory-14", "starlight-14", "bubblebath-14", "junglejam-14", "spacestation-14", "morphlab-14"] {
            let app = launch("level:\(id)")
            let jar = app.buttons["jar-0"]
            if jar.waitForExistence(timeout: 20) {
                Thread.sleep(forTimeInterval: 1.5)
                keep("level-\(id)-rest")
                jar.tap()
                Thread.sleep(forTimeInterval: 0.6)
                keep("level-\(id)-lifted")
            }
            app.terminate()
        }

        // Home with the Daily Jar and the Twist of the week, then the Twist's own card.
        var app = launch("daily")
        _ = app.buttons["home-play"].waitForExistence(timeout: 20)
        Thread.sleep(forTimeInterval: 2.0)
        keep("home-daily")
        let twist = app.buttons["home-weekly-twist"]
        if twist.waitForExistence(timeout: 5) {
            twist.tap()
            Thread.sleep(forTimeInterval: 2.0)
            keep("twist-card")
        }
        app.terminate()

        // The map and the Collection.
        app = launch("map")
        _ = app.buttons["map-current"].waitForExistence(timeout: 20)
        Thread.sleep(forTimeInterval: 2.0)
        keep("map")
        app.swipeUp()
        Thread.sleep(forTimeInterval: 1.5)
        keep("map-further")
        app.terminate()

        app = launch("book")
        Thread.sleep(forTimeInterval: 3.5)
        keep("book")
        app.terminate()

        // The Squish Room with two squishies out, in each mood.
        app = launch("room:star-narwhal")
        Thread.sleep(forTimeInterval: 3.0)
        keep("room-one")
        let window = app.windows.firstMatch
        // The tray at the bottom: bring a second squishy in.
        window.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.93)).tap()
        Thread.sleep(forTimeInterval: 2.0)
        keep("room-two")
        for (n, x) in [(1, 0.5), (2, 0.8)] {
            window.coordinate(withNormalizedOffset: CGVector(dx: x, dy: 0.845)).tap()
            Thread.sleep(forTimeInterval: 1.5)
            keep("room-mood-\(n)")
        }
        // Squeeze the one in front.
        let squishy = window.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.45))
        squishy.press(forDuration: 0.25, thenDragTo: window.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.56)),
                      withVelocity: .slow, thenHoldForDuration: 0.3)
        keep("room-squeezed")
        app.terminate()

        // The Workshop: a squishy being made, step by step.
        app = launch("workshop")
        func tap(_ id: String) {
            let button = app.buttons[id]
            if button.waitForExistence(timeout: 8) { button.tap() }
        }
        Thread.sleep(forTimeInterval: 2.0)
        keep("workshop-1-moulds")
        tap("ws-mould-egg")
        tap("ws-next")
        tap("ws-goo-foam")
        let stage = app.descendants(matching: .any)["ws-stage"]
        if stage.waitForExistence(timeout: 5) {
            stage.press(forDuration: 1.2)
            keep("workshop-2-pouring")
            for _ in 0..<4 where !app.buttons["ws-next"].isEnabled { stage.press(forDuration: 2.0) }
        }
        tap("ws-next")
        tap("ws-bake")
        _ = app.buttons["ws-redo"].waitForExistence(timeout: 8)
        keep("workshop-3-baked")
        tap("ws-next")
        tap("ws-eyes-big-shine")
        tap("ws-face-mouths")
        tap("ws-mouths-big-smile")
        Thread.sleep(forTimeInterval: 0.8)
        keep("workshop-4-face")
        tap("ws-next")
        tap("ws-part-bear")
        Thread.sleep(forTimeInterval: 0.8)
        keep("workshop-5-dressed")
        tap("ws-next")
        Thread.sleep(forTimeInterval: 0.8)
        keep("workshop-6-life")
        app.terminate()

        // The capsule: shut, then the ultra rare out of it.
        app = launch("reveal")
        let open = app.buttons["open-capsule"]
        if open.waitForExistence(timeout: 20) {
            Thread.sleep(forTimeInterval: 1.0)
            keep("capsule-shut")
            open.tap()
            Thread.sleep(forTimeInterval: 1.0)
            if open.exists && open.isHittable { open.tap() }
            _ = app.buttons["capsule-next"].waitForExistence(timeout: 12)
            Thread.sleep(forTimeInterval: 1.5)
            keep("capsule-open")
        }
        app.terminate()
    }
}
