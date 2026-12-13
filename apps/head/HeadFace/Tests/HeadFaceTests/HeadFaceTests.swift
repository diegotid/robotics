import XCTest
import HeadCore
@testable import HeadFace

/// A manual clock and a fixed random source make every test deterministic.
private final class TestClock {
    var now: TimeInterval = 100
}

private func makeModel(
    _ expression: HeadCore.Expression = .neutral, autoBlink: Bool = false, clock: TestClock = TestClock()
) -> (FaceModel, TestClock) {
    let model = FaceModel(
        expression: expression, autoBlink: autoBlink,
        clock: { clock.now }, random: { 0.5 }
    )
    return (model, clock)
}

final class TimelineTests: XCTestCase {
    func testStartsAtInitialValue() {
        let timeline = Timeline(GazeState(yawDeg: 10))
        XCTAssertEqual(timeline.value(at: 0).yawDeg, 10)
        XCTAssertTrue(timeline.isSettled(at: 0))
    }

    func testMovesProgressivelyAndEndsOnTarget() {
        var timeline = Timeline(GazeState(yawDeg: 0))
        timeline.go(to: GazeState(yawDeg: 40), start: 10, duration: 1)
        XCTAssertEqual(timeline.value(at: 9.9).yawDeg, 0)
        let quarter = timeline.value(at: 10.25).yawDeg
        let half = timeline.value(at: 10.5).yawDeg
        let threeQuarters = timeline.value(at: 10.75).yawDeg
        XCTAssertGreaterThan(quarter, 0)
        XCTAssertLessThan(quarter, half)
        XCTAssertLessThan(half, threeQuarters)
        XCTAssertLessThan(threeQuarters, 40)
        XCTAssertEqual(half, 20, accuracy: 0.0001)
        XCTAssertEqual(timeline.value(at: 11).yawDeg, 40)
        XCTAssertEqual(timeline.value(at: 99).yawDeg, 40)
    }

    func testZeroDurationJumpsAtStart() {
        var timeline = Timeline(GazeState(yawDeg: 0))
        timeline.go(to: GazeState(yawDeg: 30), start: 5, duration: 0)
        XCTAssertEqual(timeline.value(at: 4.99).yawDeg, 0)
        XCTAssertEqual(timeline.value(at: 5).yawDeg, 30)
    }

    func testInterruptedMotionContinuesFromCurrentValue() {
        var timeline = Timeline(GazeState(yawDeg: 0))
        timeline.go(to: GazeState(yawDeg: 40), start: 0, duration: 1)
        let before = timeline.value(at: 0.5).yawDeg
        timeline.go(to: GazeState(yawDeg: -40), start: 0.5, duration: 1)
        XCTAssertEqual(timeline.value(at: 0.5).yawDeg, before, accuracy: 0.0001)
        XCTAssertEqual(timeline.value(at: 2).yawDeg, -40, accuracy: 0.0001)
    }

    func testFutureCommandKeepsPreviousMotionUntilItStarts() {
        var timeline = Timeline(GazeState(yawDeg: 0))
        timeline.go(to: GazeState(yawDeg: 10), start: 0, duration: 1)
        timeline.go(to: GazeState(yawDeg: 50), start: 3, duration: 1)
        XCTAssertEqual(timeline.value(at: 2).yawDeg, 10, accuracy: 0.0001)
        XCTAssertEqual(timeline.value(at: 3).yawDeg, 10, accuracy: 0.0001)
        XCTAssertEqual(timeline.value(at: 4).yawDeg, 50, accuracy: 0.0001)
        XCTAssertFalse(timeline.isSettled(at: 3.5))
        XCTAssertTrue(timeline.isSettled(at: 4))
    }

    func testPruneDoesNotChangeValues() {
        var timeline = Timeline(GazeState(yawDeg: 0))
        timeline.go(to: GazeState(yawDeg: 10), start: 0, duration: 1)
        timeline.go(to: GazeState(yawDeg: 20), start: 2, duration: 1)
        for t in stride(from: 0.0, through: 4.0, by: 0.25) {
            let expected = timeline.value(at: t).yawDeg
            var copy = timeline
            copy.prune(at: t)
            XCTAssertEqual(copy.value(at: t).yawDeg, expected, accuracy: 0.0001, "t=\(t)")
        }
    }
}

final class FaceModelTests: XCTestCase {
    func testExpressionTransitionIsProgressive() {
        let (model, clock) = makeModel(.happy)
        clock.now = 200
        model.setExpression(.angry, transitionMs: 400)
        let start = model.frame(at: 200)
        let middle = model.frame(at: 200.2)
        let end = model.frame(at: 200.4)
        XCTAssertEqual(start.leftEye, ExpressionLibrary.eye(.happy, side: .left))
        XCTAssertEqual(end.leftEye, ExpressionLibrary.eye(.angry, side: .left))
        XCTAssertGreaterThan(middle.leftEye.slope, 0)
        XCTAssertLessThan(middle.leftEye.slope, ExpressionLibrary.eye(.angry, side: .left).slope)
        XCTAssertGreaterThan(middle.mouth.drop, start.mouth.drop)
        XCTAssertLessThan(middle.mouth.drop, end.mouth.drop)
        XCTAssertLessThan(middle.mouth.curve, start.mouth.curve)
    }

    func testDefaultTransitionIs150ms() {
        let (model, clock) = makeModel(.neutral)
        clock.now = 10
        model.setExpression(.surprise)
        XCTAssertLessThan(model.frame(at: 10.07).leftEye.rx, ExpressionLibrary.eye(.surprise, side: .left).rx)
        XCTAssertEqual(model.frame(at: 10.15).leftEye.rx, ExpressionLibrary.eye(.surprise, side: .left).rx)
    }

    func testWinkClosesOnlyTheScreenLeftEye() {
        let (model, _) = makeModel(.happy)
        model.setExpression(.wink, transitionMs: 0, startAt: 0)
        let frame = model.frame(at: 1)
        XCTAssertEqual(frame.leftEye.arc, 1)
        XCTAssertEqual(frame.leftEye.shut, 1)
        XCTAssertEqual(frame.rightEye.arc, 0)
        XCTAssertTrue(FaceGeometry.eyePolygon(frame.leftEye, side: .left, blink: 0, height: 375).isEmpty)
        XCTAssertFalse(FaceGeometry.eyePolygon(frame.rightEye, side: .right, blink: 0, height: 375).isEmpty)
    }

    func testEveryExpressionBuildsDrawableShapes() {
        for expression in HeadCore.Expression.allCases {
            for side in [EyeSide.left, .right] {
                let eye = ExpressionLibrary.eye(expression, side: side)
                let polygon = FaceGeometry.eyePolygon(eye, side: side, blink: 0, height: 375)
                if eye.shut < 1 { XCTAssertGreaterThan(polygon.count, 8, "\(expression)") }
            }
            let outline = FaceGeometry.mouthOutline(ExpressionLibrary.mouth(expression), width: 667, height: 375)
            XCTAssertGreaterThan(outline.count, 20, "\(expression)")
            XCTAssertTrue(outline.allSatisfy { $0.x.isFinite && $0.y.isFinite }, "\(expression)")
        }
    }

    func testBlinkCloseAndReopen() {
        let (model, _) = makeModel(.happy)
        model.blink(durationMs: 200, startAt: 10)
        XCTAssertEqual(model.frame(at: 9.9).blink, 0)
        XCTAssertEqual(model.frame(at: 10.1).blink, 1, accuracy: 0.0001)
        XCTAssertEqual(model.frame(at: 10.25).blink, 0)
    }

    func testAutoBlinkFiresByItself() {
        let clock = TestClock()
        let model = FaceModel(expression: .happy, autoBlink: true, clock: { clock.now }, random: { 0 })
        _ = model.frame(at: 0)  // schedules the first blink at 2.5 s
        XCTAssertEqual(model.frame(at: 2.4).blink, 0)
        _ = model.frame(at: 2.5)
        XCTAssertGreaterThan(model.frame(at: 2.575).blink, 0.9)
        XCTAssertEqual(model.frame(at: 2.8).blink, 0)
    }

    func testGazeMapsToEyePositions() {
        let (model, _) = makeModel(.happy)
        model.setGaze(yawDeg: 45, pitchDeg: 30, transitionMs: 0, startAt: 0)
        let gaze = model.frame(at: 1).gaze
        let looking = FaceGeometry.eyeCenters(gaze: gaze, width: 667, height: 375)
        let ahead = FaceGeometry.eyeCenters(gaze: GazeState(), width: 667, height: 375)
        XCTAssertGreaterThan(looking.left.x, ahead.left.x)
        XCTAssertGreaterThan(looking.right.x, ahead.right.x)
        XCTAssertLessThan(looking.left.y, ahead.left.y)  // up is smaller y
    }

    func testGazeMovesThePupilsInsideTheEye() {
        let eye = ExpressionLibrary.eye(.happy, side: .left)
        let ahead = FaceGeometry.pupil(eye, side: .left, gaze: GazeState(), height: 375)
        let right = FaceGeometry.pupil(eye, side: .left, gaze: GazeState(yawDeg: 45), height: 375)
        let up = FaceGeometry.pupil(eye, side: .left, gaze: GazeState(pitchDeg: 30), height: 375)
        XCTAssertGreaterThan(right.center.x, ahead.center.x)
        XCTAssertLessThan(up.center.y, ahead.center.y)
        // The pupil never leaves the eyeball, even at the limits.
        let extreme = FaceGeometry.pupil(eye, side: .left, gaze: GazeState(yawDeg: 45, pitchDeg: 30, convergence: 5), height: 375)
        XCTAssertLessThan(abs(extreme.center.x) + extreme.radius, eye.rx * 375)
        XCTAssertLessThan(abs(extreme.center.y) + extreme.radius, eye.ry * 375)
    }

    func testConvergencePullsPupilsTowardTheNose() {
        let eye = ExpressionLibrary.eye(.happy, side: .left)
        let far = FaceGeometry.pupil(eye, side: .left, gaze: GazeState(), height: 375)
        let nearLeft = FaceGeometry.pupil(eye, side: .left, gaze: GazeState(convergence: 5), height: 375)
        let rightEye = ExpressionLibrary.eye(.happy, side: .right)
        let farRight = FaceGeometry.pupil(rightEye, side: .right, gaze: GazeState(), height: 375)
        let nearRight = FaceGeometry.pupil(rightEye, side: .right, gaze: GazeState(convergence: 5), height: 375)
        XCTAssertGreaterThan(nearLeft.center.x, far.center.x)  // left eye: nose is +x
        XCTAssertLessThan(nearRight.center.x, farRight.center.x)
    }

    func testLidCutsThePupilAndBlinkSquashesIt() {
        let sleepy = ExpressionLibrary.eye(.sleepy, side: .left)
        let lid = FaceGeometry.lidLine(sleepy, side: .left, ry: sleepy.ry * 375)
        let parts = FaceGeometry.pupilPolygons(sleepy, side: .left, gaze: GazeState(), blink: 0, height: 375)
        XCTAssertGreaterThan(parts.pupil.count, 3)
        XCTAssertTrue(parts.pupil.allSatisfy { $0.y >= lid.y0 + lid.k * $0.x - 0.001 })
        XCTAssertTrue(parts.pupil.allSatisfy { $0.x.isFinite && $0.y.isFinite })

        let happy = ExpressionLibrary.eye(.happy, side: .left)
        let open = FaceGeometry.pupilPolygons(happy, side: .left, gaze: GazeState(), blink: 0, height: 375)
        let shut = FaceGeometry.pupilPolygons(happy, side: .left, gaze: GazeState(), blink: 1, height: 375)
        func span(_ points: [Point]) -> Double { (points.map(\.y).max() ?? 0) - (points.map(\.y).min() ?? 0) }
        XCTAssertLessThan(span(shut.pupil), span(open.pupil) * 0.1)
    }

    func testSadPupilsLookDownTowardTheNose() {
        let sad = FaceGeometry.pupil(ExpressionLibrary.eye(.sad, side: .left), side: .left, gaze: GazeState(), height: 375)
        let happy = FaceGeometry.pupil(ExpressionLibrary.eye(.happy, side: .left), side: .left, gaze: GazeState(), height: 375)
        XCTAssertGreaterThan(sad.center.y, happy.center.y)
        XCTAssertGreaterThan(sad.center.x, happy.center.x)
    }

    func testMouthTrackOpensAndCloses() {
        let (model, _) = makeModel(.sleepy)
        model.addMouthTrack(levels: Array(repeating: 1.0, count: 25), stepMs: 40, startAt: 10)  // 1 s
        let closed = model.frame(at: 9.9)
        var t = 10.0
        var open = closed
        while t < 10.5 {
            open = model.frame(at: t)
            t += 1.0 / 60
        }
        XCTAssertGreaterThan(open.mouth.t, closed.mouth.t * 2)
        XCTAssertGreaterThan(open.mouth.round, 0.9)
        t = 11.0
        var after = open
        while t < 12.0 {
            after = model.frame(at: t)
            t += 1.0 / 60
        }
        XCTAssertEqual(after.mouth, ExpressionLibrary.mouth(.sleepy))
    }

    func testClearMouthTrackReleasesTheMouth() {
        let (model, _) = makeModel(.happy)
        model.addMouthTrack(levels: Array(repeating: 1.0, count: 250), stepMs: 40, startAt: 0)
        var t = 0.0
        while t < 0.5 {
            _ = model.frame(at: t)
            t += 1.0 / 60
        }
        model.clearMouthTrack()
        while t < 1.5 {
            _ = model.frame(at: t)
            t += 1.0 / 60
        }
        XCTAssertEqual(model.frame(at: t).mouth, ExpressionLibrary.mouth(.happy))
    }

    func testProtocolBodiesAreApplied() throws {
        let (model, clock) = makeModel(.neutral)
        clock.now = 50
        model.apply(ExpressionSet(name: .sad, transitionMs: 0))
        XCTAssertEqual(model.expression, .sad)
        XCTAssertEqual(model.frame(at: 50).leftEye, ExpressionLibrary.eye(.sad, side: .left))
        model.apply(GazeSet(yawDeg: -45, pitchDeg: 0, convergeM: 0.5, transitionMs: 0))
        let gaze = model.frame(at: 50).gaze
        XCTAssertEqual(gaze.yawDeg, -45)
        XCTAssertEqual(gaze.convergence, 2, accuracy: 0.0001)
    }

    func testListeningLeansTowardPositiveY() {
        let (model, _) = makeModel(.listening)
        XCTAssertGreaterThan(model.frame(at: 0).gaze.yawDeg, 0)
    }
}

final class GeometryTests: XCTestCase {
    func testMouthOutlineIsSymmetricForASymmetricShape() {
        let outline = FaceGeometry.mouthOutline(MouthShape(w: 0.2, t: 0.05, curve: 0.26), width: 667, height: 375)
        let minX = outline.map(\.x).min() ?? 0
        let maxX = outline.map(\.x).max() ?? 0
        XCTAssertEqual(minX, -maxX, accuracy: 0.5)
    }

    func testOvalMouthHasTheRequestedSize() {
        let outline = FaceGeometry.mouthOutline(MouthShape(w: 0.065, t: 0.25, round: 1), width: 667, height: 375)
        let height = (outline.map(\.y).max() ?? 0) - (outline.map(\.y).min() ?? 0)
        let width = (outline.map(\.x).max() ?? 0) - (outline.map(\.x).min() ?? 0)
        XCTAssertEqual(height, 2 * 0.25 * 375, accuracy: 2)
        XCTAssertEqual(width, 2 * 0.065 * 667, accuracy: 1)
    }

    func testAngryLidCutsTheInnerTopCorner() {
        let angry = ExpressionLibrary.eye(.angry, side: .left)
        let polygon = FaceGeometry.eyePolygon(angry, side: .left, blink: 0, height: 375)
        // Left eye: the inner end is +x. It must sit lower (larger y) than the outer end.
        let inner = polygon.filter { $0.x > 0 }.map(\.y).min() ?? 0
        let outer = polygon.filter { $0.x < 0 }.map(\.y).min() ?? 0
        XCTAssertGreaterThan(inner, outer)
    }

    func testFullBlinkLeavesAThinSliverOrNothing() {
        let eye = ExpressionLibrary.eye(.happy, side: .left)
        let open = FaceGeometry.eyePolygon(eye, side: .left, blink: 0, height: 375)
        let closed = FaceGeometry.eyePolygon(eye, side: .left, blink: 1, height: 375)
        let openHeight = (open.map(\.y).max() ?? 0) - (open.map(\.y).min() ?? 0)
        let closedHeight = (closed.map(\.y).max() ?? 0) - (closed.map(\.y).min() ?? 0)
        XCTAssertLessThan(closedHeight, openHeight * 0.1)
    }

    func testEyesDoNotLeaveTheScreenAtTheGazeLimits() {
        let surprise = ExpressionLibrary.eye(.surprise, side: .left)
        let width = 667.0
        let height = 375.0
        let centers = FaceGeometry.eyeCenters(
            gaze: GazeState(yawDeg: -45, pitchDeg: 30, convergence: 5), width: width, height: height
        )
        let radius = surprise.rx * height
        XCTAssertGreaterThan(centers.left.x - radius, 0)
        XCTAssertGreaterThan(centers.left.y - radius, 0)
        let right = FaceGeometry.eyeCenters(gaze: GazeState(yawDeg: 45, pitchDeg: -30), width: width, height: height)
        XCTAssertLessThan(right.right.x + radius, width)
        XCTAssertLessThan(right.right.y + radius, height)
    }
}
