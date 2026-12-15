import Foundation
import HeadCore
import XCTest

@testable import HeadAudio

final class MicrophoneMachineTests: XCTestCase {
    private func makeMachine() -> MicrophoneMachine {
        MicrophoneMachine(hasMicrophone: true)
    }

    /// Opens a session and starts the capture at `startMs`.
    private func openSession(
        _ machine: inout MicrophoneMachine,
        session: UInt32 = 5,
        maxMs: Int = 15_000,
        re: UInt32 = 10,
        startMs: Int64 = 1_000
    ) {
        _ = machine.handle(.open(MicOpen(session: session, maxMs: maxMs), re: re, permission: .authorized))
        _ = machine.handle(.captureStarted(nowMs: startMs))
    }

    // MARK: - Start-up

    func testTheMicrophoneIsClosedAtStartUp() {
        let machine = makeMachine()
        XCTAssertEqual(machine.phase, .closed)
        XCTAssertFalse(machine.isOpen)
        XCTAssertFalse(machine.isActive)
        XCTAssertNil(machine.openSession)
        XCTAssertFalse(machine.acceptsFrames(session: 0, nowMs: 0))
    }

    // MARK: - Open and close

    func testOpenStartsTheCaptureAndTheAckComesWhenItRuns() {
        var machine = makeMachine()
        let started = machine.handle(.open(MicOpen(session: 5, maxMs: 15_000), re: 10, permission: .authorized))
        XCTAssertEqual(started, [.startCapture(session: 5)])
        XCTAssertFalse(machine.isOpen, "not open until the capture runs")

        let ack = machine.handle(.captureStarted(nowMs: 1_000))
        XCTAssertEqual(ack, [.reply(Ack(ok: true), re: 10)])
        XCTAssertTrue(machine.isOpen)
        XCTAssertEqual(machine.openSession, 5)
    }

    func testASecondOpenIsRefusedWith2001InEveryPhase() {
        var machine = makeMachine()
        let refusal: [MicEffect] = [.reply(Ack(ok: false, code: ErrorCode.micAlreadyOpen), re: 11)]

        _ = machine.handle(.open(MicOpen(session: 5, maxMs: 15_000), re: 10, permission: .authorized))
        XCTAssertEqual(machine.handle(.open(MicOpen(session: 6, maxMs: 2_000), re: 11, permission: .authorized)), refusal)

        _ = machine.handle(.captureStarted(nowMs: 0))
        XCTAssertEqual(machine.handle(.open(MicOpen(session: 6, maxMs: 2_000), re: 11, permission: .authorized)), refusal)
        XCTAssertEqual(machine.handle(.open(MicOpen(session: 5, maxMs: 2_000), re: 11, permission: .authorized)), refusal)
        XCTAssertEqual(machine.openSession, 5, "the first session is untouched")

        var waiting = self.makeMachine()
        _ = waiting.handle(.open(MicOpen(session: 1, maxMs: 15_000), re: 1, permission: .notDetermined))
        XCTAssertEqual(waiting.handle(.open(MicOpen(session: 2, maxMs: 2_000), re: 11, permission: .authorized)), refusal)
    }

    func testCloseOfTheOpenSession() {
        var machine = makeMachine()
        openSession(&machine)
        let effects = machine.handle(.close(MicClose(session: 5), re: 12))
        XCTAssertEqual(
            effects,
            [.stopCapture, .reply(Ack(ok: true), re: 12), .closed(session: 5, reason: .requested)]
        )
        XCTAssertEqual(machine.phase, .closed)
        XCTAssertFalse(machine.acceptsFrames(session: 5, nowMs: 1_001))
    }

    func testCloseOfAnUnknownSessionIsRefusedWith2002() {
        var machine = makeMachine()
        let refusal: [MicEffect] = [.reply(Ack(ok: false, code: ErrorCode.noSuchSession), re: 12)]
        XCTAssertEqual(machine.handle(.close(MicClose(session: 5), re: 12)), refusal)

        openSession(&machine, session: 5)
        XCTAssertEqual(machine.handle(.close(MicClose(session: 99), re: 12)), refusal)
        XCTAssertTrue(machine.isOpen, "the wrong session id does not close the right one")
    }

    func testCloseWhileStartingCancelsTheOpen() {
        var machine = makeMachine()
        _ = machine.handle(.open(MicOpen(session: 5, maxMs: 15_000), re: 10, permission: .authorized))
        let effects = machine.handle(.close(MicClose(session: 5), re: 12))
        XCTAssertEqual(
            effects,
            [
                .stopCapture,
                .reply(Ack(ok: false, code: ErrorCode.noSuchSession), re: 10),
                .reply(Ack(ok: true), re: 12),
            ]
        )
        XCTAssertEqual(machine.phase, .closed)
        // The capture that was starting reports back late: nothing happens.
        XCTAssertEqual(machine.handle(.captureStarted(nowMs: 5)), [])
    }

    // MARK: - Limits

    func testTheSessionClosesByItselfAtMaxMs() {
        var machine = makeMachine()
        openSession(&machine, maxMs: 5_000, startMs: 1_000)

        XCTAssertTrue(machine.acceptsFrames(session: 5, nowMs: 5_999))
        XCTAssertEqual(machine.handle(.tick(nowMs: 5_999)), [])
        XCTAssertTrue(machine.isOpen)

        XCTAssertFalse(machine.acceptsFrames(session: 5, nowMs: 6_000), "no frame leaves at or after the deadline")
        XCTAssertEqual(machine.handle(.tick(nowMs: 6_000)), [.stopCapture, .closed(session: 5, reason: .timeout)])
        XCTAssertFalse(machine.isOpen)
    }

    func testTheDefaultLimitOf15SecondsCapsALongerRequest() {
        var machine = makeMachine()
        openSession(&machine, maxMs: 30_000, startMs: 0)
        XCTAssertEqual(machine.handle(.tick(nowMs: 14_999)), [])
        XCTAssertEqual(machine.handle(.tick(nowMs: 15_000)), [.stopCapture, .closed(session: 5, reason: .timeout)])
    }

    func testMicMaxMsFromHelloAckIsTheCap() {
        var machine = makeMachine()
        machine.configure(micMaxMs: 20_000)
        XCTAssertEqual(machine.micMaxMs, 20_000)
        openSession(&machine, maxMs: 30_000, startMs: 0)
        XCTAssertEqual(machine.handle(.tick(nowMs: 19_999)), [])
        XCTAssertFalse(machine.handle(.tick(nowMs: 20_000)).isEmpty)
    }

    func testAShorterRequestWinsOverTheCap() {
        var machine = makeMachine()
        machine.configure(micMaxMs: 20_000)
        openSession(&machine, maxMs: 2_000, startMs: 0)
        XCTAssertFalse(machine.handle(.tick(nowMs: 2_000)).isEmpty)
    }

    func testTheCapIsKeptInsideTheProtocolRange() {
        var machine = makeMachine()
        machine.configure(micMaxMs: 10)
        XCTAssertEqual(machine.micMaxMs, 1_000)
        machine.configure(micMaxMs: 999_999)
        XCTAssertEqual(machine.micMaxMs, 30_000)
    }

    func testTheTimerStartsWhenTheCaptureRunsNotWhenTheOpenArrives() {
        var machine = makeMachine()
        _ = machine.handle(.open(MicOpen(session: 5, maxMs: 2_000), re: 10, permission: .notDetermined))
        // The person takes 20 s to answer the prompt.
        _ = machine.handle(.permissionResult(granted: true))
        _ = machine.handle(.captureStarted(nowMs: 20_000))
        XCTAssertTrue(machine.acceptsFrames(session: 5, nowMs: 21_999))
        XCTAssertFalse(machine.acceptsFrames(session: 5, nowMs: 22_000))
    }

    func testFramesOfAnotherSessionAreNotAccepted() {
        var machine = makeMachine()
        openSession(&machine, session: 5)
        XCTAssertFalse(machine.acceptsFrames(session: 4, nowMs: 1_001))
    }

    // MARK: - Permission

    func testDeniedOrRestrictedPermissionIsRefusedWith3002() {
        for permission in [MicPermission.denied, .restricted] {
            var machine = makeMachine()
            let effects = machine.handle(.open(MicOpen(session: 5, maxMs: 15_000), re: 10, permission: permission))
            XCTAssertEqual(effects, [.reply(Ack(ok: false, code: ErrorCode.permissionDenied), re: 10)])
            XCTAssertEqual(machine.phase, .closed)
        }
    }

    func testThePromptIsAskedOnlyWhenTheStateIsNotDetermined() {
        var machine = makeMachine()
        let asked = machine.handle(.open(MicOpen(session: 5, maxMs: 15_000), re: 10, permission: .notDetermined))
        XCTAssertEqual(asked, [.requestPermission])
        XCTAssertTrue(machine.isActive)
        XCTAssertFalse(machine.isOpen)

        XCTAssertEqual(machine.handle(.permissionResult(granted: true)), [.startCapture(session: 5)])
        XCTAssertEqual(machine.handle(.captureStarted(nowMs: 0)), [.reply(Ack(ok: true), re: 10)])
    }

    func testAnsweringNoToThePromptRefusesTheOpen() {
        var machine = makeMachine()
        _ = machine.handle(.open(MicOpen(session: 5, maxMs: 15_000), re: 10, permission: .notDetermined))
        XCTAssertEqual(
            machine.handle(.permissionResult(granted: false)),
            [.reply(Ack(ok: false, code: ErrorCode.permissionDenied), re: 10)]
        )
        XCTAssertEqual(machine.phase, .closed)
        XCTAssertEqual(machine.handle(.permissionResult(granted: true)), [], "a late answer does nothing")
    }

    // MARK: - Failures and interruptions

    func testAFailureToStartRefusesTheOpenWith3004() {
        var machine = makeMachine()
        _ = machine.handle(.open(MicOpen(session: 5, maxMs: 15_000), re: 10, permission: .authorized))
        XCTAssertEqual(
            machine.handle(.captureFailed(.sessionFailed)),
            [.reply(Ack(ok: false, code: ErrorCode.audioInterrupted), re: 10), .stopCapture]
        )
        XCTAssertEqual(machine.phase, .closed)
    }

    func testAFailureWhileOpenClosesWithInterrupted() {
        var machine = makeMachine()
        openSession(&machine)
        XCTAssertEqual(
            machine.handle(.captureFailed(.sessionFailed)),
            [.stopCapture, .closed(session: 5, reason: .interrupted)]
        )
    }

    func testAnInterruptionClosesTheOpenSession() {
        var machine = makeMachine()
        openSession(&machine)
        XCTAssertEqual(machine.handle(.interrupted), [.stopCapture, .closed(session: 5, reason: .interrupted)])
        XCTAssertFalse(machine.isOpen)
        XCTAssertEqual(machine.handle(.interrupted), [], "nothing left to close")
    }

    func testAnInterruptionWhileStartingRefusesTheOpenWith3004() {
        var machine = makeMachine()
        _ = machine.handle(.open(MicOpen(session: 5, maxMs: 15_000), re: 10, permission: .authorized))
        XCTAssertEqual(
            machine.handle(.interrupted),
            [.reply(Ack(ok: false, code: ErrorCode.audioInterrupted), re: 10), .stopCapture]
        )
    }

    // MARK: - Safe state

    func testTheSafeStateClosesTheMicrophoneWithTheRightReason() {
        let cases: [(SafeStateCause, MicCloseReason)] = [
            (.bridgeCommand(reason: "test"), .safeState),
            (.linkTimeout, .linkLost),
            (.linkLost, .linkLost),
        ]
        for (cause, reason) in cases {
            var machine = makeMachine()
            openSession(&machine)
            XCTAssertEqual(
                machine.handle(.safeState(cause)),
                [.stopCapture, .closed(session: 5, reason: reason)],
                "\(cause)"
            )
            XCTAssertFalse(machine.isOpen)
        }
    }

    func testTheSafeStateWhileClosedDoesNothing() {
        var machine = makeMachine()
        XCTAssertEqual(machine.handle(.safeState(.linkLost)), [])
    }

    // MARK: - No microphone

    func testAPhoneWithoutMicrophoneRefusesWith3005() {
        var machine = MicrophoneMachine(hasMicrophone: false)
        XCTAssertEqual(
            machine.handle(.open(MicOpen(session: 1, maxMs: 15_000), re: 3, permission: .authorized)),
            [.reply(Ack(ok: false, code: ErrorCode.capabilityMissing), re: 3)]
        )
        XCTAssertEqual(machine.phase, .closed)
    }
}
