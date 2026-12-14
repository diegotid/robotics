import Foundation
import HeadCore
import XCTest

@testable import HeadPerception

final class FaceReportPolicyTests: XCTestCase {
    private func face(_ id: Int = 1, x: Double = 0.4, yaw: Double? = nil, roll: Double? = nil) -> Face {
        Face(trackId: id, box: FaceBox(x: x, y: 0.3, w: 0.2, h: 0.3), yawDeg: yaw, rollDeg: roll)
    }

    // MARK: - When to send

    func testTheFirstFaceIsSentAtOnce() {
        var policy = FaceReportPolicy()
        XCTAssertEqual(policy.evaluate([face()], atUs: 1_000_000), .send)
    }

    func testAnEmptyListBeforeAnyFaceIsNotSent() {
        var policy = FaceReportPolicy()
        XCTAssertEqual(policy.evaluate([], atUs: 0), .skip)
        XCTAssertEqual(policy.evaluate([], atUs: 5_000_000), .skip)
    }

    func testAnUnchangedListWaitsForTheKeepAlive() {
        var policy = FaceReportPolicy()
        let faces = [face()]
        XCTAssertEqual(policy.evaluate(faces, atUs: 1_000_000), .send)
        XCTAssertEqual(policy.evaluate(faces, atUs: 1_066_667), .skip)
        XCTAssertEqual(policy.evaluate(faces, atUs: 1_499_999), .skip)
        XCTAssertEqual(policy.evaluate(faces, atUs: 1_500_000), .send)
        XCTAssertEqual(policy.evaluate(faces, atUs: 1_999_999), .skip)
        XCTAssertEqual(policy.evaluate(faces, atUs: 2_000_000), .send)
    }

    func testABoxChangeBeyondTheToleranceIsSentAndASmallOneIsNot() {
        var policy = FaceReportPolicy()
        XCTAssertEqual(policy.evaluate([face(x: 0.40)], atUs: 0), .send)
        XCTAssertEqual(policy.evaluate([face(x: 0.405)], atUs: 100_000), .skip)
        XCTAssertEqual(policy.evaluate([face(x: 0.42)], atUs: 133_000), .send)
        // The drift is measured against the last list sent (0.42), not against the last frame.
        XCTAssertEqual(policy.evaluate([face(x: 0.425)], atUs: 166_000), .skip)
        XCTAssertEqual(policy.evaluate([face(x: 0.435)], atUs: 199_000), .send)
    }

    func testAngleChangesCountOnlyBeyondTheTolerance() {
        var policy = FaceReportPolicy()
        XCTAssertEqual(policy.evaluate([face(yaw: 10, roll: 179)], atUs: 0), .send)
        XCTAssertEqual(policy.evaluate([face(yaw: 12, roll: -179)], atUs: 66_000), .skip)  // roll wraps: 2 degrees
        XCTAssertEqual(policy.evaluate([face(yaw: 20, roll: 179)], atUs: 133_000), .send)
        XCTAssertEqual(policy.evaluate([face(yaw: nil, roll: 179)], atUs: 200_000), .send)  // a value that disappears
    }

    func testANewOrLostTrackIsAChange() {
        var policy = FaceReportPolicy()
        XCTAssertEqual(policy.evaluate([face(1)], atUs: 0), .send)
        XCTAssertEqual(policy.evaluate([face(1), face(2, x: 0.7)], atUs: 66_000), .send)
        XCTAssertEqual(policy.evaluate([face(2, x: 0.7)], atUs: 133_000), .send)
        XCTAssertEqual(policy.evaluate([face(3, x: 0.7)], atUs: 200_000), .send)  // same box, other id
    }

    // MARK: - Empty list

    func testTheLastFaceGoneSendsOneEmptyListAndThenNothing() {
        var policy = FaceReportPolicy()
        XCTAssertEqual(policy.evaluate([face()], atUs: 0), .send)
        XCTAssertEqual(policy.evaluate([], atUs: 100_000), .send)
        XCTAssertEqual(policy.evaluate([], atUs: 166_000), .skip)
        XCTAssertEqual(policy.evaluate([], atUs: 2_000_000), .skip)
        XCTAssertEqual(policy.evaluate([], atUs: 60_000_000), .skip)
    }

    func testAFaceThatReturnsAfterAnEmptyListIsSent() {
        var policy = FaceReportPolicy()
        _ = policy.evaluate([face()], atUs: 0)
        _ = policy.evaluate([], atUs: 100_000)
        XCTAssertEqual(policy.evaluate([face()], atUs: 200_000), .send)
    }

    // MARK: - Rate limit

    func testNeverMoreThanFifteenPerSecondEvenAt30FpsWithEveryFrameChanged() {
        var policy = FaceReportPolicy()
        var sends: [Int64] = []
        for i in 0..<90 {
            let t = Int64(i) * 33_333
            // Each frame moves the box by 0.015, more than the tolerance, so every frame is a change.
            let faces = [face(x: 0.05 + 0.015 * Double(i % 50))]
            if policy.evaluate(faces, atUs: t) == .send { sends.append(t) }
        }
        XCTAssertGreaterThanOrEqual(sends.count, 40)
        for start in sends {
            let inWindow = sends.filter { $0 >= start && $0 < start + 1_000_000 }
            XCTAssertLessThanOrEqual(inWindow.count, 15, "window starting at \(start)")
        }
    }

    func testAChangeHeldBackByTheLimitIsSentAsSoonAsItAllows() {
        var policy = FaceReportPolicy(configuration: .init(maxReportsPerSecond: 2))
        XCTAssertEqual(policy.evaluate([face(x: 0.10)], atUs: 0), .send)
        XCTAssertEqual(policy.evaluate([face(x: 0.20)], atUs: 100_000), .send)
        XCTAssertEqual(policy.evaluate([face(x: 0.30)], atUs: 200_000), .skip)
        XCTAssertEqual(policy.evaluate([face(x: 0.30)], atUs: 999_999), .skip)
        XCTAssertEqual(policy.evaluate([face(x: 0.30)], atUs: 1_000_000), .send)
    }

    func testTheEmptyListIsAlsoHeldBackNotLost() {
        var policy = FaceReportPolicy(configuration: .init(maxReportsPerSecond: 1))
        XCTAssertEqual(policy.evaluate([face()], atUs: 0), .send)
        XCTAssertEqual(policy.evaluate([], atUs: 100_000), .skip)
        XCTAssertEqual(policy.evaluate([], atUs: 1_000_000), .send)
        XCTAssertEqual(policy.evaluate([], atUs: 1_100_000), .skip)
    }

    // MARK: - Flush and reset

    func testFlushSaysWhetherTheBridgeWasLastToldAboutFaces() {
        var policy = FaceReportPolicy()
        XCTAssertFalse(policy.flush())  // nothing sent

        _ = policy.evaluate([face()], atUs: 0)
        XCTAssertTrue(policy.flush())
        XCTAssertFalse(policy.flush())  // it started over

        _ = policy.evaluate([face()], atUs: 0)
        _ = policy.evaluate([], atUs: 100_000)  // the empty list went out
        XCTAssertFalse(policy.flush())
    }

    func testAfterAResetTheSameFaceIsSentAgain() {
        var policy = FaceReportPolicy()
        XCTAssertEqual(policy.evaluate([face()], atUs: 0), .send)
        XCTAssertEqual(policy.evaluate([face()], atUs: 100_000), .skip)
        policy.reset()
        XCTAssertEqual(policy.evaluate([face()], atUs: 100_001), .send)
    }

    func testATimeThatGoesBackwardsSendsNothingEarly() {
        var policy = FaceReportPolicy()
        XCTAssertEqual(policy.evaluate([face()], atUs: 2_000_000), .send)
        XCTAssertEqual(policy.evaluate([face()], atUs: 1_000_000), .skip)
        XCTAssertEqual(policy.evaluate([face()], atUs: 2_499_999), .skip)
        XCTAssertEqual(policy.evaluate([face()], atUs: 2_500_000), .send)
    }
}
