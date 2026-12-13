import Foundation
import XCTest

@testable import HeadCore

final class SessionStateMachineTests: XCTestCase {
    private func envelope(_ seq: UInt32, _ message: Message, re: UInt32? = nil) -> Envelope {
        Envelope(seq: seq, t: 1000, re: re, message: message)
    }

    private let clockSet = ClockSet(offsetUs: -5_000_000, rttMs: 1, errorMs: 0.5)

    /// Drives a machine through connect, `hello.ack` (heartbeat 500 ms, timeout 2000 ms) and the
    /// first `clock.set`. The last message arrives at `nowMs` 30.
    private func machineInNormalState() -> SessionStateMachine {
        var machine = SessionStateMachine()
        _ = machine.handle(.connected(nowMs: 0))
        let ack = HelloAck(proto: 1, role: .eyes, heartbeatMs: 500, linkTimeoutMs: 2000)
        _ = machine.handle(.received(envelope(1, .helloAck(ack)), nowMs: 10))
        _ = machine.handle(.received(envelope(2, .clockSet(clockSet)), nowMs: 30))
        return machine
    }

    func testHappyPathFromConnectionToNormalOperation() {
        var machine = SessionStateMachine()
        XCTAssertEqual(machine.state, .disconnected)

        let onConnect = machine.handle(.connected(nowMs: 0))
        XCTAssertEqual(onConnect, [.sendHello])
        XCTAssertEqual(machine.state, .awaitingHelloAck)

        let ack = HelloAck(proto: 1, role: .eyes, heartbeatMs: 500, linkTimeoutMs: 2000)
        let onAck = machine.handle(.received(envelope(1, .helloAck(ack)), nowMs: 10))
        XCTAssertEqual(
            onAck,
            [.configure(SessionParameters(micMaxMs: 15_000, heartbeatMs: 500, linkTimeoutMs: 2000))]
        )
        XCTAssertEqual(machine.state, .clockSync)
        XCTAssertEqual(machine.confirmedRole, .eyes)
        XCTAssertFalse(machine.isClockSynced)

        let onPing = machine.handle(.received(envelope(2, .clockPing(ClockPing(t0: 1000))), nowMs: 20))
        XCTAssertEqual(onPing, [.answerClockPing(t0: 1000, re: 2)])
        XCTAssertEqual(machine.state, .clockSync)

        let onSet = machine.handle(.received(envelope(3, .clockSet(clockSet)), nowMs: 30))
        XCTAssertEqual(onSet, [.applyClock(clockSet), .startHeartbeat(intervalMs: 500)])
        XCTAssertEqual(machine.state, .normal)
        XCTAssertTrue(machine.isClockSynced)
    }

    func testDefaultsApplyWhenHelloAckOmitsParameters() {
        var machine = SessionStateMachine()
        _ = machine.handle(.connected(nowMs: 0))
        _ = machine.handle(.received(envelope(1, .helloAck(HelloAck(proto: 1, role: .mouth))), nowMs: 1))
        XCTAssertEqual(machine.parameters, .defaults)
        XCTAssertEqual(machine.parameters.linkTimeoutMs, 3000)
    }

    func testHeartbeatStartsOnlyOnTheFirstClockSet() {
        var machine = machineInNormalState()
        let again = machine.handle(.received(envelope(4, .clockSet(clockSet)), nowMs: 40))
        XCTAssertEqual(again, [.applyClock(clockSet)])
    }

    func testSilenceForTheLinkTimeoutEntersTheSafeStateOnce() {
        var machine = machineInNormalState()

        let early = machine.handle(.tick(nowMs: 2029))
        XCTAssertEqual(early, [])
        XCTAssertEqual(machine.state, .normal)

        let onTimeout = machine.handle(.tick(nowMs: 2030))
        XCTAssertEqual(onTimeout, [.enterSafeState(.linkTimeout)])
        XCTAssertEqual(machine.state, .safeState(.linkTimeout))
        XCTAssertEqual(SafeStateCause.linkTimeout.expression, .sleepy)

        let later = machine.handle(.tick(nowMs: 5000))
        XCTAssertEqual(later, [])
    }

    func testAnyMessageFromTheBridgeRestartsTheTimeout() {
        var machine = machineInNormalState()
        _ = machine.handle(.received(envelope(4, .clockPing(ClockPing(t0: 1))), nowMs: 1500))
        let afterShortSilence = machine.handle(.tick(nowMs: 3400))
        XCTAssertEqual(afterShortSilence, [])
        let afterLongSilence = machine.handle(.tick(nowMs: 3500))
        XCTAssertEqual(afterLongSilence, [.enterSafeState(.linkTimeout)])
    }

    func testBinaryActivityPostponesTheTimeoutWithoutEndingTheSafeState() {
        var machine = machineInNormalState()
        let onActivity = machine.handle(.activity(nowMs: 2500))
        XCTAssertEqual(onActivity, [])
        let beforeNewDeadline = machine.handle(.tick(nowMs: 4400))
        XCTAssertEqual(beforeNewDeadline, [])
        let afterNewDeadline = machine.handle(.tick(nowMs: 4500))
        XCTAssertEqual(afterNewDeadline, [.enterSafeState(.linkTimeout)])

        var idle = SessionStateMachine()
        XCTAssertEqual(idle.handle(.activity(nowMs: 10)), [])
        XCTAssertEqual(idle.state, .disconnected)
    }

    func testPingsDoNotEndTheSafeStateButACommandDoes() {
        var machine = machineInNormalState()
        _ = machine.handle(.tick(nowMs: 2030))
        XCTAssertEqual(machine.state, .safeState(.linkTimeout))

        let onPing = machine.handle(.received(envelope(5, .clockPing(ClockPing(t0: 2))), nowMs: 2100))
        XCTAssertEqual(onPing, [.answerClockPing(t0: 2, re: 5)])
        XCTAssertEqual(machine.state, .safeState(.linkTimeout))

        let blink = envelope(6, .blink(Blink()))
        let onCommand = machine.handle(.received(blink, nowMs: 2200))
        XCTAssertEqual(onCommand, [.leaveSafeState, .execute(blink)])
        XCTAssertEqual(machine.state, .normal)
    }

    func testSafeStateCommandIsAcknowledgedAndIgnoresTeardownMessages() {
        var machine = machineInNormalState()
        let command = envelope(7, .safeState(SafeState(reason: "operator_request")))
        let onSafe = machine.handle(.received(command, nowMs: 100))
        XCTAssertEqual(
            onSafe,
            [
                .enterSafeState(.bridgeCommand(reason: "operator_request")),
                .send(.ack(Ack(ok: true)), re: 7),
            ]
        )
        XCTAssertEqual(machine.state, .safeState(.bridgeCommand(reason: "operator_request")))
        XCTAssertEqual(SafeStateCause.bridgeCommand(reason: "x").expression, .neutral)

        let close = envelope(8, .micClose(MicClose(session: 1)))
        let onClose = machine.handle(.received(close, nowMs: 110))
        XCTAssertEqual(onClose, [.execute(close)])
        XCTAssertEqual(machine.state, .safeState(.bridgeCommand(reason: "operator_request")))

        let expression = envelope(9, .expressionSet(ExpressionSet(name: .happy)))
        let onExpression = machine.handle(.received(expression, nowMs: 120))
        XCTAssertEqual(onExpression, [.leaveSafeState, .execute(expression)])
        XCTAssertEqual(machine.state, .normal)
    }

    func testNoCommonProtocolVersionClosesTheConnection() {
        var machine = SessionStateMachine(supportedProtocols: [1])
        _ = machine.handle(.connected(nowMs: 0))
        let ack = HelloAck(proto: 2, role: .eyes)
        let effects = machine.handle(.received(envelope(1, .helloAck(ack)), nowMs: 1))
        guard case .close(let code, _)? = effects.first else {
            return XCTFail("expected a close effect, got \(effects)")
        }
        XCTAssertEqual(code, ErrorCode.closeNoCommonVersion)
        XCTAssertEqual(machine.state, .awaitingHelloAck)
    }

    func testCommandsBeforeHelloAckAreIgnored() {
        var machine = SessionStateMachine()
        _ = machine.handle(.connected(nowMs: 0))
        let effects = machine.handle(.received(envelope(1, .blink(Blink())), nowMs: 1))
        XCTAssertEqual(effects, [])
        XCTAssertEqual(machine.state, .awaitingHelloAck)
    }

    func testMessagesThatTravelTheOtherWayAreAnsweredWithAnError() {
        var machine = machineInNormalState()
        let hello = Hello(
            role: .eyes, appVersion: "0", iosVersion: "15", model: "iPhone 7",
            capabilities: [], profileExpires: nil
        )
        let effects = machine.handle(.received(envelope(9, .hello(hello)), nowMs: 100))
        guard case .send(let message, let re)? = effects.first else {
            return XCTFail("expected a send effect, got \(effects)")
        }
        XCTAssertEqual(re, 9)
        guard case .error(let body) = message else {
            return XCTFail("expected an error message, got \(message)")
        }
        XCTAssertEqual(body.code, ErrorCode.unknownType)
    }

    func testAnErrorFromTheBridgeIsReportedButNeverAnswered() {
        var machine = machineInNormalState()
        let error = envelope(9, .error(ErrorBody(code: 1004, message: "bad field")))
        let effects = machine.handle(.received(error, nowMs: 100))
        XCTAssertEqual(effects, [.peerError(code: 1004, message: "bad field")])
    }

    func testDisconnectStopsTheHeartbeatAndEntersTheSafeState() {
        var machine = machineInNormalState()
        let effects = machine.handle(.disconnected)
        XCTAssertEqual(effects, [.stopHeartbeat, .enterSafeState(.linkLost)])
        XCTAssertEqual(machine.state, .disconnected)
        XCTAssertFalse(machine.isClockSynced)
        let secondDisconnect = machine.handle(.disconnected)
        XCTAssertEqual(secondDisconnect, [])
        let tickWhileDisconnected = machine.handle(.tick(nowMs: 99_999))
        XCTAssertEqual(tickWhileDisconnected, [])
    }

    func testReconnectionStartsAFreshSession() {
        var machine = machineInNormalState()
        _ = machine.handle(.disconnected)
        let effects = machine.handle(.connected(nowMs: 10_000))
        XCTAssertEqual(effects, [.sendHello])
        XCTAssertEqual(machine.state, .awaitingHelloAck)
        XCTAssertEqual(machine.parameters, .defaults)
        XCTAssertNil(machine.confirmedRole)
    }
}
