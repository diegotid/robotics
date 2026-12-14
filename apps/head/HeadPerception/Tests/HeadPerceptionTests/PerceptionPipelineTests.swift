import Foundation
import HeadCore
import XCTest

@testable import HeadPerception

final class PerceptionPipelineTests: XCTestCase {
    private let frame = FrameSize(w: 640, h: 480)
    private let step: Int64 = 66_667  // one frame at 15 fps

    private func raw(_ id: Int = 1, x: Double = 0.4, yaw: Double? = nil) -> RawFace {
        RawFace(trackId: id, x: x, y: 0.3, w: 0.2, h: 0.3, yawDeg: yaw)
    }

    // MARK: - Reporting

    func testAFaceInTheFrameIsReportedWithItsCaptureTime() throws {
        var pipeline = PerceptionPipeline()
        pipeline.ingest(faces: [raw()], atUs: 1_000_000)
        let result = pipeline.tick(captureUs: 1_000_000, frame: frame)
        XCTAssertEqual(result.faces.map(\.trackId), [1])
        let report = try XCTUnwrap(result.report)
        XCTAssertEqual(report.captureUs, 1_000_000)
        XCTAssertEqual(report.frame, frame)
        XCTAssertEqual(report.faces, result.faces)
        XCTAssertEqual(result.rejected, 0)
    }

    func testNoFaceMeansNoReportAndAnEmptyOverlay() {
        var pipeline = PerceptionPipeline()
        for i in 0..<10 {
            let result = pipeline.tick(captureUs: Int64(i) * step, frame: frame)
            XCTAssertTrue(result.faces.isEmpty)
            XCTAssertNil(result.report)
        }
    }

    func testWhileTheFaceStaysTheReportRepeatsOnlyEvery500Ms() {
        var pipeline = PerceptionPipeline()
        var reports = 0
        for i in 0...16 {
            let t = Int64(i) * step
            pipeline.ingest(faces: [raw()], atUs: t)
            if pipeline.tick(captureUs: t, frame: frame).report != nil { reports += 1 }
        }
        // Frame 0, then the first frame at or after 500 ms (8), then after 1033 ms (16).
        XCTAssertEqual(reports, 3)
    }

    func testAMovingFaceIsReportedWhenItMoves() {
        var pipeline = PerceptionPipeline()
        var reports = 0
        for i in 0..<10 {
            let t = Int64(i) * step
            pipeline.ingest(faces: [raw(x: 0.1 + 0.02 * Double(i))], atUs: t)
            if pipeline.tick(captureUs: t, frame: frame).report != nil { reports += 1 }
        }
        // Each frame moves the box by 0.02, over the 0.01 tolerance.
        XCTAssertEqual(reports, 10)
    }

    // MARK: - Disappearing

    func testWhenTheDetectorReportsNoFaceOneEmptyListGoesOut() throws {
        var pipeline = PerceptionPipeline()
        pipeline.ingest(faces: [raw()], atUs: 0)
        XCTAssertNotNil(pipeline.tick(captureUs: 0, frame: frame).report)

        pipeline.ingest(faces: [], atUs: step)
        let gone = pipeline.tick(captureUs: step, frame: frame)
        XCTAssertTrue(gone.faces.isEmpty)
        XCTAssertEqual(try XCTUnwrap(gone.report).faces, [])

        for i in 2..<12 {
            pipeline.ingest(faces: [], atUs: Int64(i) * step)
            XCTAssertNil(pipeline.tick(captureUs: Int64(i) * step, frame: frame).report)
        }
    }

    func testADetectorThatGoesSilentCountsAsNoFaceAfterTheFreshnessWindow() throws {
        var pipeline = PerceptionPipeline()
        pipeline.ingest(faces: [raw()], atUs: 0)
        XCTAssertNotNil(pipeline.tick(captureUs: 0, frame: frame).report)

        // No more detector output. Within 250 ms the face still counts.
        let inside = pipeline.tick(captureUs: 200_000, frame: frame)
        XCTAssertEqual(inside.faces.count, 1)
        XCTAssertNil(inside.report)

        // Past 250 ms it is gone: one empty list, then nothing.
        let outside = pipeline.tick(captureUs: 300_000, frame: frame)
        XCTAssertTrue(outside.faces.isEmpty)
        XCTAssertEqual(try XCTUnwrap(outside.report).faces, [])
        XCTAssertNil(pipeline.tick(captureUs: 366_667, frame: frame).report)
    }

    // MARK: - Cleaning and convention

    func testFacesTheSanitizerRejectsAreCountedAndNeverReported() {
        var pipeline = PerceptionPipeline()
        pipeline.ingest(
            faces: [RawFace(trackId: 1, x: .nan, y: 0.1, w: 0.1, h: 0.1), raw(2)],
            atUs: 0
        )
        let result = pipeline.tick(captureUs: 0, frame: frame)
        XCTAssertEqual(result.rejected, 1)
        XCTAssertEqual(result.faces.map(\.trackId), [2])
        XCTAssertEqual(result.report?.faces.map(\.trackId), [2])
    }

    func testTheAngleConventionIsApplied() {
        let configuration = PerceptionPipeline.Configuration(convention: AngleConvention(yawSign: -1))
        var pipeline = PerceptionPipeline(configuration: configuration)
        pipeline.ingest(faces: [raw(yaw: 20)], atUs: 0)
        XCTAssertEqual(pipeline.tick(captureUs: 0, frame: frame).faces[0].yawDeg, -20)
    }

    func testEveryReportMakesAValidFacesMessage() throws {
        var pipeline = PerceptionPipeline()
        pipeline.ingest(faces: [raw(1), raw(2, x: 0.7, yaw: 30)], atUs: 5_000_000)
        let result = pipeline.tick(captureUs: 5_000_000, frame: frame)
        let report = try XCTUnwrap(result.report?.makeReport(offsetUs: -3_000_000))
        XCTAssertEqual(report.tCapture, 2_000)
        XCTAssertEqual(report.faces.count, 2)
        XCTAssertNoThrow(try report.validate())
    }

    // MARK: - Rate and stop

    func testTheCaptureRateComesFromTheFrames() {
        var pipeline = PerceptionPipeline()
        var last: Int64 = 0
        for i in 0...20 {
            last = Int64(i) * step
            _ = pipeline.tick(captureUs: last, frame: frame)
        }
        XCTAssertEqual(pipeline.fps(nowUs: last), 15, accuracy: 0.3)
        XCTAssertEqual(pipeline.fps(nowUs: last + 2_000_000), 0)
    }

    func testStoppingWithFacesInViewSendsOneEmptyListAndStartsOver() throws {
        var pipeline = PerceptionPipeline()
        pipeline.ingest(faces: [raw()], atUs: 0)
        _ = pipeline.tick(captureUs: 0, frame: frame)

        let last = try XCTUnwrap(pipeline.finish(nowUs: 100_000))
        XCTAssertEqual(last.faces, [])
        XCTAssertEqual(last.captureUs, 100_000)
        XCTAssertEqual(last.frame, frame)

        XCTAssertNil(pipeline.finish(nowUs: 200_000))  // nothing left to say
        XCTAssertEqual(pipeline.fps(nowUs: 200_000), 0)

        // The next start reports the same face again.
        pipeline.ingest(faces: [raw()], atUs: 1_000_000)
        XCTAssertNotNil(pipeline.tick(captureUs: 1_000_000, frame: frame).report)
    }

    func testStoppingWithoutFacesSendsNothing() {
        var pipeline = PerceptionPipeline()
        _ = pipeline.tick(captureUs: 0, frame: frame)
        XCTAssertNil(pipeline.finish(nowUs: 100_000))
    }

    func testStoppingAfterTheEmptyListWasSentSendsNothing() {
        var pipeline = PerceptionPipeline()
        pipeline.ingest(faces: [raw()], atUs: 0)
        _ = pipeline.tick(captureUs: 0, frame: frame)
        pipeline.ingest(faces: [], atUs: step)
        _ = pipeline.tick(captureUs: step, frame: frame)
        XCTAssertNil(pipeline.finish(nowUs: 200_000))
    }
}
