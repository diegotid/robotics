import Foundation
import XCTest

@testable import HeadCore

final class EnvelopeTests: XCTestCase {
    func testNilTimeIsEncodedAsExplicitNull() throws {
        let envelope = Envelope(seq: 1, t: nil, message: .blink(Blink()))
        let text = try HeadCodec.encodeString(envelope)
        XCTAssertEqual(text, #"{"body":{},"seq":1,"t":null,"type":"blink","v":1}"#)
    }

    func testReplyFieldIsEncodedOnlyWhenPresent() throws {
        let envelope = Envelope(seq: 10, t: 1_234_567_890, re: 9, message: .ack(Ack(ok: true)))
        let text = try HeadCodec.encodeString(envelope)
        XCTAssertEqual(text, #"{"body":{"ok":true},"re":9,"seq":10,"t":1234567890,"type":"ack","v":1}"#)
    }

    func testRequiredNullableFieldsAreEncodedAsNull() throws {
        let heartbeat = Heartbeat(
            batteryLevel: nil, batteryState: .unknown, thermal: .nominal,
            fps: 0, micOpen: false, clockSynced: false, video: .off
        )
        let text = try HeadCodec.encodeString(Envelope(seq: 2, t: nil, message: .heartbeat(heartbeat)))
        XCTAssertTrue(text.contains(#""battery_level":null"#), text)

        let playout = TtsPlayout(utterance: 1, startedAt: 5, endedAt: nil, underruns: 0, cancelled: false)
        let playoutText = try HeadCodec.encodeString(Envelope(seq: 3, t: 5, message: .ttsPlayout(playout)))
        XCTAssertTrue(playoutText.contains(#""ended_at":null"#), playoutText)
    }

    func testEncodingRefusesAnOutOfRangeBody() {
        let envelope = Envelope(seq: 1, t: 0, message: .gazeSet(GazeSet(yawDeg: 60, pitchDeg: 0)))
        XCTAssertThrowsError(try HeadCodec.encode(envelope)) { error in
            XCTAssertEqual((error as? ProtocolError)?.code, ErrorCode.invalidField)
        }
    }

    func testEncodingRefusesAMissingRe() {
        let envelope = Envelope(seq: 1, t: 0, message: .ack(Ack(ok: true)))
        XCTAssertThrowsError(try HeadCodec.encode(envelope)) { error in
            XCTAssertEqual((error as? ProtocolError)?.code, ErrorCode.invalidField)
        }
    }

    func testTextFrameLargerThan64KiBIsRejectedWith1005() {
        let data = Data(repeating: 0x20, count: HeadCodec.maxTextFrameBytes + 1)
        XCTAssertThrowsError(try HeadCodec.decode(data)) { error in
            XCTAssertEqual((error as? ProtocolError)?.code, ErrorCode.frameTooLarge)
        }
    }

    func testDecodedMessageKeepsItsFields() throws {
        let text = #"{"v":1,"type":"gaze.set","seq":7,"t":100,"body":{"yaw_deg":12.5,"pitch_deg":-4,"converge_m":1.5}}"#
        let envelope = try HeadCodec.decode(text)
        XCTAssertEqual(envelope.seq, 7)
        XCTAssertEqual(envelope.t, 100)
        XCTAssertNil(envelope.re)
        XCTAssertEqual(
            envelope.message,
            .gazeSet(GazeSet(yawDeg: 12.5, pitchDeg: -4, convergeM: 1.5))
        )
    }

    func testSequenceCounterStartsAtOneAndWrapsToOne() {
        var counter = SequenceCounter()
        XCTAssertEqual(counter.next(), 1)
        XCTAssertEqual(counter.next(), 2)

        var nearEnd = SequenceCounter(startingAfter: UInt32.max - 1)
        XCTAssertEqual(nearEnd.next(), UInt32.max)
        XCTAssertEqual(nearEnd.next(), 1)
    }

    func testIsoDateValidation() {
        XCTAssertTrue(isValidISODate("2027-11-30"))
        XCTAssertTrue(isValidISODate("2028-02-29"))
        XCTAssertFalse(isValidISODate("2027-02-29"))
        XCTAssertFalse(isValidISODate("2027-13-01"))
        XCTAssertFalse(isValidISODate("2027-1-01"))
        XCTAssertFalse(isValidISODate("20271130"))
        XCTAssertFalse(isValidISODate("2027-04-31"))
    }
}
