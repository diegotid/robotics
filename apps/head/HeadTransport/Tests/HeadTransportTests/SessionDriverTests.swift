import Foundation
import HeadCore
import XCTest

@testable import HeadTransport

final class SessionDriverTests: XCTestCase {
    private let clockSet = ClockSet(offsetUs: 5_000_000, rttMs: 1, errorMs: 0.5)

    private struct Rig {
        let driver: SessionDriver
        let output: FakeOutput
        let host: RecordingHost
        let clock: ManualClock
    }

    private func makeRig() -> Rig {
        let output = FakeOutput()
        let host = RecordingHost()
        let clock = ManualClock()
        let driver = SessionDriver(output: output, host: host, phoneClockUs: { clock.us })
        return Rig(driver: driver, output: output, host: host, clock: clock)
    }

    /// Feeds a message from the bridge as a text frame.
    private func feed(_ rig: Rig, _ seq: UInt32, _ message: Message, re: UInt32? = nil) throws {
        let envelope = Envelope(seq: seq, t: 1000, re: re, message: message)
        rig.driver.receive(text: try HeadCodec.encode(envelope))
    }

    /// Connects, acknowledges the hello (heartbeat 500 ms, timeout 2000 ms) and sends the first
    /// `clock.set`. Returns with the phone clock at the moment of that message.
    private func makeNormalRig() throws -> Rig {
        let rig = makeRig()
        rig.driver.connectionOpened()
        let ack = HelloAck(proto: 1, role: .eyes, heartbeatMs: 500, linkTimeoutMs: 2000)
        try feed(rig, 1, .helloAck(ack))
        try feed(rig, 2, .clockSet(clockSet))
        return rig
    }

    func testConnectionSendsHelloWithoutTimestamp() throws {
        let rig = makeRig()
        rig.driver.connectionOpened()

        let sent = try rig.output.envelopes()
        XCTAssertEqual(sent.count, 1)
        XCTAssertEqual(sent[0].seq, 1)
        XCTAssertNil(sent[0].t)
        guard case .hello(let hello) = sent[0].message else {
            return XCTFail("expected hello")
        }
        XCTAssertEqual(hello.role, .eyes)
        XCTAssertEqual(hello.proto, [1])
        XCTAssertEqual(rig.driver.state, .awaitingHelloAck)
    }

    func testHostReceivesTheDriverOnEachConnection() {
        let rig = makeRig()
        XCTAssertTrue(rig.host.drivers.isEmpty)
        rig.driver.connectionOpened()
        rig.driver.connectionClosed()
        rig.driver.connectionOpened()
        XCTAssertEqual(rig.host.drivers.count, 2)
        XCTAssertTrue(rig.host.drivers.allSatisfy { $0 === rig.driver })
    }

    func testPingIsAnsweredWithPhoneTimestampsAndRe() throws {
        let rig = makeRig()
        rig.driver.connectionOpened()
        try feed(rig, 1, .helloAck(HelloAck(proto: 1, role: .eyes)))

        let received = rig.clock.us
        try feed(rig, 7, .clockPing(ClockPing(t0: 123)))

        let sent = try rig.output.envelopes()
        guard let pong = sent.last, case .clockPong(let body) = pong.message else {
            return XCTFail("expected clock.pong")
        }
        XCTAssertEqual(pong.re, 7)
        XCTAssertEqual(pong.seq, 2)
        XCTAssertEqual(body.t0, 123)
        XCTAssertEqual(body.t1Us, received)
        XCTAssertGreaterThanOrEqual(body.t2Us, body.t1Us)
    }

    func testClockSetStartsHeartbeatImmediatelyAndStampsCommonTime() throws {
        let rig = makeRig()
        rig.driver.connectionOpened()
        try feed(rig, 1, .helloAck(HelloAck(proto: 1, role: .eyes, heartbeatMs: 500, linkTimeoutMs: 2000)))
        XCTAssertNil(rig.driver.commonNowMs)

        try feed(rig, 2, .clockSet(clockSet))

        XCTAssertEqual(rig.host.clocks, [clockSet])
        XCTAssertEqual(rig.driver.state, .normal)
        // phone 1000 ms + offset 5000 ms = common 6000 ms
        XCTAssertEqual(rig.driver.commonNowMs, 6000)

        let sent = try rig.output.envelopes()
        guard let beat = sent.last, case .heartbeat(let body) = beat.message else {
            return XCTFail("expected heartbeat")
        }
        XCTAssertTrue(body.clockSynced)
        XCTAssertEqual(beat.t, 6000)
    }

    func testHeartbeatRepeatsAtTheAgreedInterval() throws {
        let rig = try makeNormalRig()
        func beats() throws -> Int {
            try rig.output.envelopes().filter { $0.message.type == .heartbeat }.count
        }
        XCTAssertEqual(try beats(), 1)

        rig.clock.advance(ms: 400)
        rig.driver.tick()
        XCTAssertEqual(try beats(), 1)

        rig.clock.advance(ms: 100)
        rig.driver.tick()
        XCTAssertEqual(try beats(), 2)

        rig.clock.advance(ms: 500)
        rig.driver.tick()
        XCTAssertEqual(try beats(), 3)
    }

    func testSequenceNumbersIncreaseWithoutGaps() throws {
        let rig = try makeNormalRig()
        rig.clock.advance(ms: 500)
        rig.driver.tick()
        let seqs = try rig.output.envelopes().map { $0.seq }
        XCTAssertEqual(seqs, [1, 2, 3])
    }

    func testLinkTimeoutEntersSafeStateButHeartbeatContinues() throws {
        let rig = try makeNormalRig()
        rig.clock.advance(ms: 1999)
        rig.driver.tick()
        XCTAssertEqual(rig.host.causes, [])

        rig.clock.advance(ms: 1)
        rig.driver.tick()
        XCTAssertEqual(rig.host.causes, [.linkTimeout])

        let before = try rig.output.envelopes().filter { $0.message.type == .heartbeat }.count
        rig.clock.advance(ms: 500)
        rig.driver.tick()
        let after = try rig.output.envelopes().filter { $0.message.type == .heartbeat }.count
        XCTAssertGreaterThan(after, before)
    }

    func testBinaryFramesKeepTheLinkAlive() throws {
        let rig = try makeNormalRig()
        let frame = BinaryFrame(
            header: BinaryHeader(kind: .ttsPCM, stream: 1, seq: 0, tUs: 0),
            payload: Data(count: 960)  // 30 ms at 16 kHz
        )
        for _ in 0..<5 {
            rig.clock.advance(ms: 1500)
            rig.driver.receive(binary: try frame.encoded())
            rig.driver.tick()
        }
        XCTAssertEqual(rig.host.causes, [])
        XCTAssertEqual(rig.host.binaries.count, 5)
    }

    func testMalformedTextGetsAnErrorAndStillCountsAsActivity() throws {
        let rig = try makeNormalRig()
        rig.clock.advance(ms: 1500)
        rig.driver.receive(text: Data("not json".utf8))
        rig.clock.advance(ms: 1500)
        rig.driver.tick()
        XCTAssertEqual(rig.host.causes, [])

        let errors = try rig.output.envelopes().compactMap { envelope -> Int? in
            if case .error(let body) = envelope.message { return body.code }
            return nil
        }
        XCTAssertEqual(errors, [ErrorCode.malformed])
    }

    func testUnknownTypeAndWrongDirectionGetError1003() throws {
        let rig = try makeNormalRig()
        rig.driver.receive(text: Data(#"{"v":1,"type":"nope","seq":5,"t":null,"body":{}}"#.utf8))
        try feed(rig, 6, .heartbeat(rig.host.makeHeartbeat(clockSynced: true)))

        let sent = try rig.output.envelopes()
        let errors = sent.compactMap { envelope -> (Int, UInt32?)? in
            if case .error(let body) = envelope.message { return (body.code, envelope.re) }
            return nil
        }
        XCTAssertEqual(errors.count, 2)
        XCTAssertEqual(errors[0].0, ErrorCode.unknownType)
        XCTAssertEqual(errors[1].0, ErrorCode.unknownType)
        XCTAssertEqual(errors[1].1, 6)
    }

    func testBinaryDefectsAndWrongKind() throws {
        let rig = try makeNormalRig()
        rig.driver.receive(binary: Data(count: 5))  // shorter than the header
        let wrongKind = BinaryFrame(
            header: BinaryHeader(kind: .microphonePCM, stream: 1, seq: 0, tUs: 0),
            payload: Data(count: 640)
        )
        rig.driver.receive(binary: try wrongKind.encoded())

        let codes = try rig.output.envelopes().compactMap { envelope -> Int? in
            if case .error(let body) = envelope.message { return body.code }
            return nil
        }
        XCTAssertEqual(codes, [ErrorCode.invalidField, ErrorCode.unknownType])
        XCTAssertEqual(rig.host.binaries.count, 0)
    }

    func testSafeStateCommandIsAcknowledgedAndEndedByTheNextCommand() throws {
        let rig = try makeNormalRig()
        try feed(rig, 3, .safeState(SafeState(reason: "test")))

        XCTAssertEqual(rig.host.causes, [.bridgeCommand(reason: "test")])
        let sent = try rig.output.envelopes()
        guard let ack = sent.last, case .ack(let body) = ack.message else {
            return XCTFail("expected ack")
        }
        XCTAssertTrue(body.ok)
        XCTAssertEqual(ack.re, 3)

        try feed(rig, 4, .expressionSet(ExpressionSet(name: .happy)))
        XCTAssertEqual(Array(rig.host.events.suffix(2)), ["unsafe", "execute"])
        XCTAssertEqual(rig.host.executed.count, 1)
        XCTAssertEqual(rig.driver.state, .normal)
    }

    func testHostRepliesWithTheSequenceOfTheCommand() throws {
        let rig = try makeNormalRig()
        try feed(rig, 9, .blink(Blink()))
        guard let command = rig.host.executed.first else {
            return XCTFail("command not executed")
        }
        rig.driver.send(.ack(Ack(ok: true)), re: command.seq)

        guard let reply = try rig.output.envelopes().last, case .ack = reply.message else {
            return XCTFail("expected ack")
        }
        XCTAssertEqual(reply.re, 9)
    }

    func testClosedConnectionEntersSafeStateAndStopsSending() throws {
        let rig = try makeNormalRig()
        let sentBefore = rig.output.texts.count

        rig.driver.connectionClosed()
        XCTAssertEqual(rig.host.causes, [.linkLost])
        XCTAssertEqual(rig.driver.state, .disconnected)

        XCTAssertFalse(rig.driver.send(.ack(Ack(ok: true)), re: 1))
        rig.clock.advance(ms: 5000)
        rig.driver.tick()
        rig.driver.connectionClosed()  // second call is harmless
        XCTAssertEqual(rig.output.texts.count, sentBefore)
        XCTAssertEqual(rig.host.causes, [.linkLost])
    }

    func testReconnectingStartsANewSession() throws {
        let rig = try makeNormalRig()
        rig.driver.connectionClosed()
        rig.driver.connectionOpened()

        let sent = try rig.output.envelopes()
        guard let hello = sent.last, case .hello = hello.message else {
            return XCTFail("expected hello")
        }
        XCTAssertEqual(hello.seq, 1)
        XCTAssertNil(hello.t)
        XCTAssertNil(rig.driver.commonNowMs)
    }

    func testNoCommonProtocolVersionClosesWith4003() throws {
        let rig = makeRig()
        rig.driver.connectionOpened()
        try feed(rig, 1, .helloAck(HelloAck(proto: 2, role: .eyes)))
        XCTAssertEqual(rig.output.closes.map { $0.code }, [ErrorCode.closeNoCommonVersion])
    }

    func testTxtRecordKeys() {
        let txt = HeadServer.txtRecord(role: .mouth, protocols: [1], appVersion: "1.2.3")
        XCTAssertEqual(txt, ["role": "mouth", "proto": "1", "app": "1.2.3"])
    }
}
