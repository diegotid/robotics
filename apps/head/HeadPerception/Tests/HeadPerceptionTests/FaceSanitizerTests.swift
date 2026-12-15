import Foundation
import HeadCore
import XCTest

@testable import HeadPerception

final class FaceSanitizerTests: XCTestCase {
    private let frame = FrameSize(w: 640, h: 480)

    private func raw(
        _ id: Int, _ x: Double, _ y: Double, _ w: Double, _ h: Double,
        yaw: Double? = nil, roll: Double? = nil, confidence: Double? = nil
    ) -> RawFace {
        RawFace(trackId: id, x: x, y: y, w: w, h: h, yawDeg: yaw, rollDeg: roll, confidence: confidence)
    }

    private func sanitize(_ faces: [RawFace], _ convention: AngleConvention = .passThrough) -> SanitizedFaces {
        FaceSanitizer.sanitize(faces, frame: frame, convention: convention)
    }

    private func assertBox(
        _ box: FaceBox, _ x: Double, _ y: Double, _ w: Double, _ h: Double,
        file: StaticString = #filePath, line: UInt = #line
    ) {
        XCTAssertEqual(box.x, x, accuracy: 1e-9, file: file, line: line)
        XCTAssertEqual(box.y, y, accuracy: 1e-9, file: file, line: line)
        XCTAssertEqual(box.w, w, accuracy: 1e-9, file: file, line: line)
        XCTAssertEqual(box.h, h, accuracy: 1e-9, file: file, line: line)
    }

    // MARK: - Boxes

    func testANormalizedBoxIsKept() {
        let result = sanitize([raw(1, 0.25, 0.25, 0.5, 0.5)])
        XCTAssertEqual(result.rejected, 0)
        assertBox(result.faces[0].box, 0.25, 0.25, 0.5, 0.5)
    }

    func testABoxInPixelsIsDividedByTheFrame() {
        let result = sanitize([raw(2, 160, 120, 320, 240)])
        assertBox(result.faces[0].box, 0.25, 0.25, 0.5, 0.5)
    }

    func testABoxOverTheEdgeIsClampedToTheImage() {
        let result = sanitize([raw(1, 0.8, -0.1, 0.4, 0.5)])
        assertBox(result.faces[0].box, 0.8, 0, 0.2, 0.4)
    }

    func testBoxesWithNoAreaOrNoNumberAreRejected() {
        let result = sanitize([
            raw(1, 0.1, 0.1, 0, 0.2),
            raw(2, 1.2, 0.1, 0.1, 0.1),
            raw(3, .nan, 0.1, 0.1, 0.1),
            raw(4, 0.1, 0.1, .infinity, 0.1),
            raw(5, 0.1, 0.1, 0.2, -0.2),
        ])
        XCTAssertTrue(result.faces.isEmpty)
        XCTAssertEqual(result.rejected, 5)
    }

    func testAPixelBoxWithAnEmptyFrameIsRejected() {
        let result = FaceSanitizer.sanitize([raw(1, 10, 10, 100, 100)], frame: FrameSize(w: 0, h: 0))
        XCTAssertTrue(result.faces.isEmpty)
        XCTAssertEqual(result.rejected, 1)
    }

    // MARK: - Identifiers and limits

    func testNegativeAndDuplicateIdsAreRejected() {
        let result = sanitize([
            raw(-1, 0.1, 0.1, 0.2, 0.2),
            raw(3, 0.1, 0.1, 0.2, 0.2),
            raw(3, 0.5, 0.5, 0.2, 0.2),
        ])
        XCTAssertEqual(result.faces.map(\.trackId), [3])
        XCTAssertEqual(result.rejected, 2)
        // The first of two faces with the same id is the one kept.
        assertBox(result.faces[0].box, 0.1, 0.1, 0.2, 0.2)
    }

    func testFacesAreSortedByTrackId() {
        let result = sanitize([
            raw(5, 0.1, 0.1, 0.1, 0.1),
            raw(1, 0.3, 0.1, 0.1, 0.1),
            raw(3, 0.5, 0.1, 0.1, 0.1),
        ])
        XCTAssertEqual(result.faces.map(\.trackId), [1, 3, 5])
    }

    func testMoreThanTenFacesKeepsTheLargestSortedById() {
        // The face with id i has a side of 0.05 + 0.01 i, so the larger ids are the larger faces.
        let faces = (0..<12).map { id -> RawFace in
            let side = 0.05 + 0.01 * Double(id)
            return raw(id, 0.1, 0.1, side, side)
        }
        let result = sanitize(faces)
        XCTAssertEqual(result.faces.map(\.trackId), Array(2..<12))
        XCTAssertEqual(result.rejected, 2)
    }

    // MARK: - Angles

    func testYawPassesThroughAndIsClamped() {
        XCTAssertEqual(sanitize([raw(1, 0.1, 0.1, 0.2, 0.2, yaw: 45)]).faces[0].yawDeg, 45)
        XCTAssertEqual(sanitize([raw(1, 0.1, 0.1, 0.2, 0.2, yaw: 120)]).faces[0].yawDeg, 90)
        XCTAssertNil(sanitize([raw(1, 0.1, 0.1, 0.2, 0.2)]).faces[0].yawDeg)
        XCTAssertNil(sanitize([raw(1, 0.1, 0.1, 0.2, 0.2, yaw: .nan)]).faces[0].yawDeg)
    }

    func testTheYawSignIsFlippedByTheConvention() {
        let convention = AngleConvention(yawSign: -1)
        XCTAssertEqual(sanitize([raw(1, 0.1, 0.1, 0.2, 0.2, yaw: 30)], convention).faces[0].yawDeg, -30)
        XCTAssertEqual(sanitize([raw(1, 0.1, 0.1, 0.2, 0.2, yaw: 120)], convention).faces[0].yawDeg, -90)
    }

    func testRollIsBroughtIntoMinus180To180() {
        func roll(_ value: Double, _ convention: AngleConvention = .passThrough) -> Double? {
            sanitize([raw(1, 0.1, 0.1, 0.2, 0.2, roll: value)], convention).faces[0].rollDeg
        }
        XCTAssertEqual(roll(30), 30)
        XCTAssertEqual(roll(190), -170)
        XCTAssertEqual(roll(-190), 170)
        XCTAssertEqual(roll(180), 180)
        XCTAssertEqual(roll(-180), 180)
        XCTAssertEqual(roll(360), 0)
    }

    func testRollSignAndOffsetFollowTheConvention() {
        func roll(_ value: Double, _ convention: AngleConvention) -> Double? {
            sanitize([raw(1, 0.1, 0.1, 0.2, 0.2, roll: value)], convention).faces[0].rollDeg
        }
        XCTAssertEqual(roll(30, AngleConvention(rollSign: -1)), -30)
        XCTAssertEqual(roll(100, AngleConvention(rollOffsetDeg: 90)), -170)
    }

    func testTheFrontISPConventionKeepsYawAndInvertsRoll() {
        // Measured on the iPhone 7: yaw is a magnitude only (kept), roll is positive toward the
        // person's left shoulder (the protocol says right).
        let faces = sanitize([raw(1, 0.1, 0.1, 0.2, 0.2, yaw: 45, roll: -30)], .frontISP).faces
        XCTAssertEqual(faces[0].yawDeg, 45)
        XCTAssertEqual(faces[0].rollDeg, 30)
    }

    func testConfidenceIsClampedOrAbsent() {
        func confidence(_ value: Double?) -> Double? {
            sanitize([raw(1, 0.1, 0.1, 0.2, 0.2, confidence: value)]).faces[0].confidence
        }
        XCTAssertNil(confidence(nil))
        XCTAssertNil(confidence(.nan))
        XCTAssertEqual(confidence(0.7), 0.7)
        XCTAssertEqual(confidence(1.5), 1)
        XCTAssertEqual(confidence(-0.2), 0)
    }

    // MARK: - Protocol validity

    func testWhatComesOutAlwaysValidatesAsAFacesMessage() throws {
        var input = (0..<14).map { raw($0, Double($0) * 0.07 - 0.1, -0.2, 0.3, 1.4, yaw: Double($0) * 20, roll: Double($0) * 90) }
        input.append(raw(3, 0.2, 0.2, 0.1, 0.1))  // duplicate id
        input.append(raw(-4, 0.2, 0.2, 0.1, 0.1))  // negative id
        input.append(raw(99, 300, 200, 4000, 3000))  // pixels, larger than the frame
        let result = sanitize(input)
        XCTAssertLessThanOrEqual(result.faces.count, 10)
        let report = FacesReport(tCapture: 0, frame: frame, faces: result.faces)
        XCTAssertNoThrow(try report.validate())
    }
}
