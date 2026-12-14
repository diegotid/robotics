import Foundation
import HeadCore
import XCTest

@testable import HeadPerception

final class OverlayLayoutTests: XCTestCase {
    func testTheBoxIsScaledToTheScreen() {
        let rect = FaceOverlayLayout.rect(
            for: FaceBox(x: 0.25, y: 0.5, w: 0.5, h: 0.25),
            width: 667,
            height: 375
        )
        XCTAssertEqual(rect.x, 166.75, accuracy: 1e-9)
        XCTAssertEqual(rect.y, 187.5, accuracy: 1e-9)
        XCTAssertEqual(rect.width, 333.5, accuracy: 1e-9)
        XCTAssertEqual(rect.height, 93.75, accuracy: 1e-9)
    }

    func testTheWholeImageFillsTheWholeScreen() {
        let rect = FaceOverlayLayout.rect(for: FaceBox(x: 0, y: 0, w: 1, h: 1), width: 667, height: 375)
        XCTAssertEqual(rect, FaceOverlayLayout.Rect(x: 0, y: 0, width: 667, height: 375))
    }

    func testTheLabelShowsIdAndAngles() {
        let face = Face(
            trackId: 3,
            box: FaceBox(x: 0, y: 0, w: 0.1, h: 0.1),
            yawDeg: 44.6,
            rollDeg: -30.2
        )
        XCTAssertEqual(FaceOverlayLayout.label(for: face), "#3 yaw 45 roll -30")
    }

    func testAMissingAngleShowsADash() {
        let face = Face(trackId: 0, box: FaceBox(x: 0, y: 0, w: 0.1, h: 0.1))
        XCTAssertEqual(FaceOverlayLayout.label(for: face), "#0 yaw - roll -")
    }
}
