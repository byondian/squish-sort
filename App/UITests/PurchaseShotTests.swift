import XCTest

/// The App Review pictures for the in-app purchases: the coin shop (coin packs, starter pack,
/// piggy bank) and Settings (Remove Ads). Run by .github/workflows/iap-review-shots.yml only.
final class PurchaseShotTests: XCTestCase {
    override func setUp() { continueAfterFailure = true }

    private func keep(_ name: String) {
        let attachment = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        attachment.name = "iap-\(name)"
        attachment.lifetime = .keepAlways
        add(attachment)
    }

    func testPurchasePictures() {
        let app = XCUIApplication()
        app.launchArguments = ["-uiTesting", "-storeShot", "shop", "-AppleLanguages", "(en)", "-AppleLocale", "en_GB"]
        app.launch()
        let jump = app.buttons["Coins"]
        XCTAssertTrue(jump.waitForExistence(timeout: 20), "shop jump row")
        jump.tap()
        _ = app.buttons["shop-starter"].waitForExistence(timeout: 15)
        Thread.sleep(forTimeInterval: 2.0)
        keep("shop")
        app.terminate()

        let settings = XCUIApplication()
        settings.launchArguments = ["-uiTesting", "-storeShot", "settings", "-AppleLanguages", "(en)", "-AppleLocale", "en_GB"]
        settings.launch()
        _ = settings.staticTexts["Remove Ads"].waitForExistence(timeout: 20)
        Thread.sleep(forTimeInterval: 2.0)
        keep("settings")
        settings.terminate()
    }
}
