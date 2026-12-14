import Foundation
import HeadCore
import XCTest

@testable import HeadPerception

final class PerceptionStateMachineTests: XCTestCase {
    private func machine(role: Role = .eyes, camera: Bool = true) -> PerceptionStateMachine {
        PerceptionStateMachine(role: role, hasFrontCamera: camera)
    }

    /// `video.config` with `mode: off, faces: true`.
    private func activate(_ re: UInt32 = 1, _ permission: CameraPermission) -> PerceptionEvent {
        .videoConfig(VideoConfig(mode: .off, faces: true), re: re, permission: permission)
    }

    private func deactivate(_ re: UInt32 = 1) -> PerceptionEvent {
        .videoConfig(VideoConfig(mode: .off), re: re, permission: .authorized)
    }

    private func ok(_ re: UInt32) -> PerceptionEffect {
        .reply(Ack(ok: true), re: re)
    }

    private func refused(_ code: Int, _ re: UInt32) -> PerceptionEffect {
        .reply(Ack(ok: false, code: code), re: re)
    }

    // MARK: - Start

    func testTheCameraStartsOff() {
        let m = machine()
        XCTAssertEqual(m.phase, .off)
        XCTAssertFalse(m.isRunning)
    }

    func testAuthorizedActivationStartsTheCameraAndAnswersWhenItRuns() {
        var m = machine()
        XCTAssertEqual(m.handle(activate(7, .authorized)), [.startCamera])
        XCTAssertEqual(m.phase, .starting)
        XCTAssertFalse(m.isRunning)
        XCTAssertEqual(m.handle(.cameraStarted), [ok(7)])
        XCTAssertEqual(m.phase, .running)
        XCTAssertTrue(m.isRunning)
    }

    func testThePromptIsRequestedOnlyWhenTheStatusIsUndetermined() {
        var m = machine()
        XCTAssertEqual(m.handle(activate(4, .notDetermined)), [.requestPermission])
        XCTAssertEqual(m.phase, .awaitingPermission)
        XCTAssertEqual(m.handle(.permissionResult(granted: true)), [.startCamera])
        XCTAssertEqual(m.phase, .starting)
        XCTAssertEqual(m.handle(.cameraStarted), [ok(4)])
    }

    func testDenyingThePromptAnswers3002() {
        var m = machine()
        _ = m.handle(activate(4, .notDetermined))
        XCTAssertEqual(m.handle(.permissionResult(granted: false)), [refused(3002, 4)])
        XCTAssertEqual(m.phase, .off)
    }

    func testADeniedOrRestrictedPermissionAnswers3002AtOnceWithoutPromptOrCamera() {
        for permission in [CameraPermission.denied, .restricted] {
            var m = machine()
            XCTAssertEqual(m.handle(activate(9, permission)), [refused(3002, 9)])
            XCTAssertEqual(m.phase, .off)
        }
    }

    func testAPhoneWithoutCameraAnswers3001AndNeverAsksForPermission() {
        for permission in [CameraPermission.notDetermined, .authorized, .denied] {
            var m = machine(camera: false)
            XCTAssertEqual(m.handle(activate(2, permission)), [refused(3001, 2)])
            XCTAssertEqual(m.phase, .off)
        }
    }

    func testTheMouthPhoneNeverUsesTheCamera() {
        for permission in [CameraPermission.notDetermined, .authorized, .denied, .restricted] {
            var m = machine(role: .mouth)
            XCTAssertEqual(m.handle(activate(5, permission)), [refused(3005, 5)])
            XCTAssertEqual(m.phase, .off)
        }
        // Even if its hardware reports a camera.
        var withCamera = machine(role: .mouth, camera: true)
        XCTAssertEqual(withCamera.handle(activate(6, .authorized)), [refused(3005, 6)])
    }

    func testImageModesAreRefusedAndWhateverRunsKeepsRunning() {
        var m = machine()
        _ = m.handle(activate(1, .authorized))
        _ = m.handle(.cameraStarted)
        let snapshot = PerceptionEvent.videoConfig(VideoConfig(mode: .snapshot), re: 8, permission: .authorized)
        XCTAssertEqual(m.handle(snapshot), [refused(3005, 8)])
        let webrtc = PerceptionEvent.videoConfig(
            VideoConfig(mode: .webrtc, faces: true), re: 9, permission: .authorized)
        XCTAssertEqual(m.handle(webrtc), [refused(3005, 9)])
        XCTAssertEqual(m.phase, .running)
    }

    func testAnImageModeFromOffStartsNothing() {
        var m = machine()
        let snapshot = PerceptionEvent.videoConfig(VideoConfig(mode: .snapshot), re: 3, permission: .authorized)
        XCTAssertEqual(m.handle(snapshot), [refused(3005, 3)])
        XCTAssertEqual(m.phase, .off)
    }

    func testActivatingTwiceWhileStartingAnswersBothWhenItRuns() {
        var m = machine()
        XCTAssertEqual(m.handle(activate(1, .authorized)), [.startCamera])
        XCTAssertEqual(m.handle(activate(2, .authorized)), [])
        XCTAssertEqual(m.handle(.cameraStarted), [ok(1), ok(2)])
    }

    func testActivatingWhileRunningJustAnswersOk() {
        var m = machine()
        _ = m.handle(activate(1, .authorized))
        _ = m.handle(.cameraStarted)
        XCTAssertEqual(m.handle(activate(3, .authorized)), [ok(3)])
        XCTAssertEqual(m.phase, .running)
    }

    // MARK: - Stop

    func testVideoConfigOffStopsARunningCamera() {
        var m = machine()
        _ = m.handle(activate(1, .authorized))
        _ = m.handle(.cameraStarted)
        XCTAssertEqual(m.handle(deactivate(2)), [.stopCamera, ok(2)])
        XCTAssertEqual(m.phase, .off)
        XCTAssertFalse(m.isRunning)
    }

    func testFacesFalseAlsoStops() {
        var m = machine()
        _ = m.handle(activate(1, .authorized))
        _ = m.handle(.cameraStarted)
        let event = PerceptionEvent.videoConfig(VideoConfig(mode: .off, faces: false), re: 2, permission: .authorized)
        XCTAssertEqual(m.handle(event), [.stopCamera, ok(2)])
    }

    func testStoppingWhenOffOnlyAnswers() {
        var m = machine()
        XCTAssertEqual(m.handle(deactivate(2)), [ok(2)])
    }

    func testStoppingWhileAskingForPermissionCancelsAndIgnoresTheLateAnswer() {
        var m = machine()
        _ = m.handle(activate(1, .notDetermined))
        XCTAssertEqual(m.handle(deactivate(2)), [refused(3001, 1), .stopCamera, ok(2)])
        XCTAssertEqual(m.phase, .off)
        XCTAssertEqual(m.handle(.permissionResult(granted: true)), [])
        XCTAssertEqual(m.phase, .off)
    }

    // MARK: - Safe state

    func testSafeStateStopsARunningCamera() {
        var m = machine()
        _ = m.handle(activate(1, .authorized))
        _ = m.handle(.cameraStarted)
        XCTAssertEqual(m.handle(.safeState), [.stopCamera])
        XCTAssertEqual(m.phase, .off)
    }

    func testSafeStateWithTheCameraOffDoesNothing() {
        var m = machine()
        XCTAssertEqual(m.handle(.safeState), [])
    }

    func testSafeStateWhileStartingRefusesTheWaitingRequestAndIgnoresTheLateStart() {
        var m = machine()
        _ = m.handle(activate(1, .authorized))
        XCTAssertEqual(m.handle(.safeState), [refused(3001, 1), .stopCamera])
        XCTAssertEqual(m.handle(.cameraStarted), [])
        XCTAssertEqual(m.phase, .off)
    }

    // MARK: - Failures

    func testAFailureWhileStartingAnswersWithItsCode() {
        var m = machine()
        _ = m.handle(activate(1, .authorized))
        XCTAssertEqual(m.handle(.cameraFailed(.unavailable)), [refused(3001, 1), .stopCamera])
        XCTAssertEqual(m.phase, .off)

        var n = machine()
        _ = n.handle(activate(2, .authorized))
        XCTAssertEqual(n.handle(.cameraFailed(.noFaceDetection)), [refused(3005, 2), .stopCamera])
    }

    func testAFailureWhileRunningReportsAnErrorAndStops() {
        var m = machine()
        _ = m.handle(activate(1, .authorized))
        _ = m.handle(.cameraStarted)
        XCTAssertEqual(
            m.handle(.cameraFailed(.unavailable)),
            [.stopCamera, .reportError(code: 3001, message: "camera unavailable")]
        )
        XCTAssertEqual(m.phase, .off)
    }

    func testTheCameraCanBeActivatedAgainAfterAFailure() {
        var m = machine()
        _ = m.handle(activate(1, .authorized))
        _ = m.handle(.cameraFailed(.unavailable))
        XCTAssertEqual(m.handle(activate(2, .authorized)), [.startCamera])
        XCTAssertEqual(m.handle(.cameraStarted), [ok(2)])
    }

    func testEventsThatDoNotApplyAreIgnored() {
        var m = machine()
        XCTAssertEqual(m.handle(.cameraStarted), [])
        XCTAssertEqual(m.handle(.cameraFailed(.unavailable)), [])
        XCTAssertEqual(m.handle(.permissionResult(granted: true)), [])
        XCTAssertEqual(m.phase, .off)

        _ = m.handle(activate(1, .authorized))
        _ = m.handle(.cameraStarted)
        XCTAssertEqual(m.handle(.permissionResult(granted: true)), [])
        XCTAssertEqual(m.handle(.cameraStarted), [])
        XCTAssertEqual(m.phase, .running)
    }

    // MARK: - Mapping

    func testCameraRequestFollowsModeAndFaces() {
        XCTAssertEqual(CameraRequest(VideoConfig(mode: .off)), .stop)
        XCTAssertEqual(CameraRequest(VideoConfig(mode: .off, faces: false)), .stop)
        XCTAssertEqual(CameraRequest(VideoConfig(mode: .off, faces: true)), .facesOnly)
        XCTAssertEqual(CameraRequest(VideoConfig(mode: .snapshot)), .unsupported(.snapshot))
        XCTAssertEqual(CameraRequest(VideoConfig(mode: .webrtc, faces: true)), .unsupported(.webrtc))
    }

    func testFailureCodesAreTheProtocolDeviceCodes() {
        XCTAssertEqual(CameraFailure.unavailable.code, 3001)
        XCTAssertEqual(CameraFailure.permissionDenied.code, 3002)
        XCTAssertEqual(CameraFailure.noFaceDetection.code, 3005)
    }
}
