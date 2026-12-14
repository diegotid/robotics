import Foundation
import HeadCore
import XCTest

@testable import HeadPerception

final class FrameRateMeterTests: XCTestCase {
    func testASteady15FpsReads15() {
        var meter = FrameRateMeter()
        var last: Int64 = 0
        for i in 0...30 {
            last = Int64(i) * 66_667
            meter.record(captureUs: last)
        }
        XCTAssertEqual(meter.fps(nowUs: last), 15, accuracy: 0.2)
    }

    func testASlowerRateReadsItsOwnValue() {
        var meter = FrameRateMeter()
        var last: Int64 = 0
        for i in 0...10 {
            last = Int64(i) * 200_000
            meter.record(captureUs: last)
        }
        XCTAssertEqual(meter.fps(nowUs: last), 5, accuracy: 0.1)
    }

    func testNoFrameOrOneFrameIsZero() {
        var meter = FrameRateMeter()
        XCTAssertEqual(meter.fps(nowUs: 0), 0)
        meter.record(captureUs: 1_000_000)
        XCTAssertEqual(meter.fps(nowUs: 1_000_000), 0)
    }

    func testWithoutNewFramesTheRateFallsToZeroAfterASecond() {
        var meter = FrameRateMeter()
        for i in 0...10 { meter.record(captureUs: Int64(i) * 66_667) }
        let last: Int64 = 10 * 66_667
        XCTAssertGreaterThan(meter.fps(nowUs: last + 1_000_000), 0)
        XCTAssertEqual(meter.fps(nowUs: last + 1_000_001), 0)
    }

    func testRepeatedOrBackwardsTimesAreIgnored() {
        var meter = FrameRateMeter()
        meter.record(captureUs: 1_000_000)
        meter.record(captureUs: 1_000_000)
        meter.record(captureUs: 500_000)
        XCTAssertEqual(meter.fps(nowUs: 1_000_000), 0)  // still a single frame
        meter.record(captureUs: 1_500_000)
        XCTAssertEqual(meter.fps(nowUs: 1_500_000), 2, accuracy: 0.01)  // 1 interval of 0.5 s
    }

    func testResetForgetsTheFrames() {
        var meter = FrameRateMeter()
        for i in 0...10 { meter.record(captureUs: Int64(i) * 66_667) }
        meter.reset()
        XCTAssertEqual(meter.fps(nowUs: 10 * 66_667), 0)
    }
}

final class FaceFreshnessTests: XCTestCase {
    private func raw(_ id: Int) -> RawFace {
        RawFace(trackId: id, x: 0.1, y: 0.1, w: 0.2, h: 0.2)
    }

    func testNothingReportedMeansNoFaces() {
        let freshness = FaceFreshness()
        XCTAssertTrue(freshness.current(atUs: 1_000_000).isEmpty)
    }

    func testTheNewestOutputIsCurrentForFourFrames() {
        var freshness = FaceFreshness()
        freshness.update(faces: [raw(1)], atUs: 1_000_000)
        XCTAssertEqual(freshness.current(atUs: 1_000_000).map(\.trackId), [1])
        XCTAssertEqual(freshness.current(atUs: 1_250_000).map(\.trackId), [1])
        XCTAssertTrue(freshness.current(atUs: 1_250_001).isEmpty)
    }

    func testOutputFromTheFutureOfTheFrameStillCounts() {
        var freshness = FaceFreshness()
        freshness.update(faces: [raw(1)], atUs: 1_070_000)
        XCTAssertEqual(freshness.current(atUs: 1_000_000).map(\.trackId), [1])
    }

    func testAnEmptyReportMeansNoFaceRightAway() {
        var freshness = FaceFreshness()
        freshness.update(faces: [raw(1)], atUs: 1_000_000)
        freshness.update(faces: [], atUs: 1_066_667)
        XCTAssertTrue(freshness.current(atUs: 1_066_667).isEmpty)
    }

    func testClearForgetsEverything() {
        var freshness = FaceFreshness()
        freshness.update(faces: [raw(1)], atUs: 1_000_000)
        freshness.clear()
        XCTAssertTrue(freshness.current(atUs: 1_000_000).isEmpty)
    }
}

final class CaptureClockTests: XCTestCase {
    func testAPlausibleTimeIsKept() {
        let result = CaptureClock.sanitized(1_000_000, nowUs: 1_030_000)
        XCTAssertEqual(result.us, 1_000_000)
        XCTAssertFalse(result.adjusted)
    }

    func testTheEdgesOfTheToleranceAreKept() {
        XCTAssertFalse(CaptureClock.sanitized(1_005_000, nowUs: 1_000_000).adjusted)  // 5 ms ahead
        XCTAssertFalse(CaptureClock.sanitized(1_000_000, nowUs: 2_000_000).adjusted)  // 1 s old
    }

    func testATimeInTheFutureOrTooOldIsReplacedByNow() {
        let ahead = CaptureClock.sanitized(1_005_001, nowUs: 1_000_000)
        XCTAssertEqual(ahead.us, 1_000_000)
        XCTAssertTrue(ahead.adjusted)

        let old = CaptureClock.sanitized(999_999, nowUs: 2_000_000)
        XCTAssertEqual(old.us, 2_000_000)
        XCTAssertTrue(old.adjusted)
    }

    func testOverflowIsHandled() {
        let result = CaptureClock.sanitized(Int64.min, nowUs: Int64.max)
        XCTAssertEqual(result.us, Int64.max)
        XCTAssertTrue(result.adjusted)
    }
}

final class FaceFrameTests: XCTestCase {
    private let frame = FrameSize(w: 640, h: 480)
    private let face = Face(trackId: 1, box: FaceBox(x: 0.2, y: 0.2, w: 0.3, h: 0.3))

    func testTheCaptureTimeMovesToTheCommonClock() throws {
        // Phone clock 50 s, common clock 20 s: offset -30 s.
        let faceFrame = FaceFrame(captureUs: 50_000_000, frame: frame, faces: [face])
        let report = try XCTUnwrap(faceFrame.makeReport(offsetUs: -30_000_000))
        XCTAssertEqual(report.tCapture, 20_000)
        XCTAssertEqual(report.frame, frame)
        XCTAssertEqual(report.faces, [face])
    }

    func testANegativeCommonTimeBecomesZero() throws {
        let faceFrame = FaceFrame(captureUs: 1_000, frame: frame, faces: [])
        let report = try XCTUnwrap(faceFrame.makeReport(offsetUs: -5_000))
        XCTAssertEqual(report.tCapture, 0)
    }

    func testAnEmptyListIsAValidReport() throws {
        let faceFrame = FaceFrame(captureUs: 2_000_000, frame: frame, faces: [])
        let report = try XCTUnwrap(faceFrame.makeReport(offsetUs: 0))
        XCTAssertTrue(report.faces.isEmpty)
        XCTAssertNoThrow(try report.validate())
    }

    func testAnOverflowingTimeGivesNoReport() {
        let faceFrame = FaceFrame(captureUs: Int64.max, frame: frame, faces: [face])
        XCTAssertNil(faceFrame.makeReport(offsetUs: 1))
    }

    func testAnInvalidBodyGivesNoReport() {
        let outside = Face(trackId: 1, box: FaceBox(x: 1.2, y: 0.2, w: 0.3, h: 0.3))
        XCTAssertNil(FaceFrame(captureUs: 1, frame: frame, faces: [outside]).makeReport(offsetUs: 0))
        let negative = Face(trackId: -1, box: FaceBox(x: 0.2, y: 0.2, w: 0.3, h: 0.3))
        XCTAssertNil(FaceFrame(captureUs: 1, frame: frame, faces: [negative]).makeReport(offsetUs: 0))
    }

    func testTheReportSurvivesTheCodec() throws {
        let faceFrame = FaceFrame(captureUs: 50_000_000, frame: frame, faces: [face])
        let report = try XCTUnwrap(faceFrame.makeReport(offsetUs: -30_000_000))
        let envelope = Envelope(seq: 1, t: 20_000, re: nil, message: .faces(report))
        let data = try HeadCodec.encode(envelope)
        XCTAssertEqual(try HeadCodec.decode(data).message, .faces(report))
    }
}

final class CameraProfileTests: XCTestCase {
    func testTheProfileIs640x480At15Fps() {
        XCTAssertEqual(CameraProfile.width, 640)
        XCTAssertEqual(CameraProfile.height, 480)
        XCTAssertEqual(CameraProfile.framesPerSecond, 15)
        XCTAssertEqual(CameraProfile.frameSize, FrameSize(w: 640, h: 480))
    }
}
