import Foundation
import XCTest

@testable import HeadCore

final class BinaryFrameTests: XCTestCase {
    private let sampleHeader = BinaryHeader(
        kind: .microphonePCM,
        stream: 0x0102_0304,
        seq: 5,
        tUs: 0x1122_3344_5566_7788
    )

    func testHeaderIsSeventeenBytesLittleEndian() {
        let bytes = [UInt8](sampleHeader.encoded())
        XCTAssertEqual(
            bytes,
            [
                0x01,  // kind
                0x04, 0x03, 0x02, 0x01,  // stream
                0x05, 0x00, 0x00, 0x00,  // seq
                0x88, 0x77, 0x66, 0x55, 0x44, 0x33, 0x22, 0x11,  // t_us
            ]
        )
        XCTAssertEqual(bytes.count, BinaryHeader.size)
    }

    func testHeaderRoundTrip() throws {
        let decoded = try BinaryHeader.decode(sampleHeader.encoded())
        XCTAssertEqual(decoded, sampleHeader)
    }

    func testFrameRoundTripWithPayload() throws {
        let payload = Data((0..<640).map { UInt8($0 % 251) })
        let frame = BinaryFrame(header: sampleHeader, payload: payload)
        let decoded = try BinaryFrame.decode(try frame.encoded())
        XCTAssertEqual(decoded, frame)
        XCTAssertNoThrow(try decoded.validatePayload())
    }

    func testDecodingWorksOnADataSliceWithANonZeroStartIndex() throws {
        let frame = BinaryFrame(header: sampleHeader, payload: Data([1, 2, 3]))
        let encoded = try frame.encoded()
        let padded = Data([0xFF, 0xFF]) + encoded
        let slice = padded.dropFirst(2)
        XCTAssertNotEqual(slice.startIndex, 0)
        XCTAssertEqual(try BinaryFrame.decode(slice), frame)
    }

    func testAllKindsAreAccepted() throws {
        for kind in BinaryKind.allCases {
            let header = BinaryHeader(kind: kind, stream: 0, seq: 0, tUs: 0)
            XCTAssertEqual(try BinaryHeader.decode(header.encoded()).kind, kind)
        }
    }

    func testShortHeaderIsRejected() {
        let data = Data(sampleHeader.encoded().prefix(16))
        XCTAssertThrowsError(try BinaryHeader.decode(data)) { error in
            XCTAssertEqual((error as? ProtocolError)?.code, ErrorCode.invalidField)
        }
    }

    func testUnknownKindIsRejected() {
        var bytes = [UInt8](sampleHeader.encoded())
        bytes[0] = 0x09
        XCTAssertThrowsError(try BinaryHeader.decode(Data(bytes))) { error in
            XCTAssertEqual((error as? ProtocolError)?.code, ErrorCode.invalidField)
        }
    }

    func testFrameLargerThan256KiBIsRejectedWith1005() {
        let data = sampleHeader.encoded() + Data(count: BinaryFrame.maxFrameBytes)
        XCTAssertThrowsError(try BinaryFrame.decode(data)) { error in
            XCTAssertEqual((error as? ProtocolError)?.code, ErrorCode.frameTooLarge)
        }
        let frame = BinaryFrame(header: sampleHeader, payload: Data(count: BinaryFrame.maxFrameBytes))
        XCTAssertThrowsError(try frame.encoded()) { error in
            XCTAssertEqual((error as? ProtocolError)?.code, ErrorCode.frameTooLarge)
        }
    }

    func testFrameOfExactlyTheMaximumSizeIsAccepted() throws {
        let payload = Data(count: BinaryFrame.maxFrameBytes - BinaryHeader.size)
        let frame = BinaryFrame(header: sampleHeader, payload: payload)
        XCTAssertEqual(try BinaryFrame.decode(try frame.encoded()).payload.count, payload.count)
    }

    func testMicrophonePayloadMustBe640Bytes() {
        let good = BinaryFrame(header: sampleHeader, payload: Data(count: 640))
        XCTAssertNoThrow(try good.validatePayload())
        let bad = BinaryFrame(header: sampleHeader, payload: Data(count: 639))
        XCTAssertThrowsError(try bad.validatePayload())
    }

    func testTtsPayloadDurationMustBeBetween20And200Milliseconds() {
        let header = BinaryHeader(kind: .ttsPCM, stream: 7, seq: 0, tUs: 0)
        // At 16 kHz: 640 bytes = 20 ms, 6400 bytes = 200 ms.
        XCTAssertNoThrow(try BinaryFrame(header: header, payload: Data(count: 640)).validatePayload(ttsSampleRate: 16000))
        XCTAssertNoThrow(try BinaryFrame(header: header, payload: Data(count: 6400)).validatePayload(ttsSampleRate: 16000))
        XCTAssertThrowsError(try BinaryFrame(header: header, payload: Data(count: 320)).validatePayload(ttsSampleRate: 16000))
        XCTAssertThrowsError(try BinaryFrame(header: header, payload: Data(count: 6402)).validatePayload(ttsSampleRate: 16000))
        // At 22.05 kHz: 441 samples = 882 bytes = 20 ms.
        XCTAssertNoThrow(try BinaryFrame(header: header, payload: Data(count: 882)).validatePayload(ttsSampleRate: 22050))
        // Odd byte count: not whole samples.
        XCTAssertThrowsError(try BinaryFrame(header: header, payload: Data(count: 641)).validatePayload())
    }

    func testJpegPayloadMustNotBeEmpty() {
        let header = BinaryHeader(kind: .jpegSnapshot, stream: 0, seq: 0, tUs: 0)
        XCTAssertThrowsError(try BinaryFrame(header: header, payload: Data()).validatePayload())
        XCTAssertNoThrow(try BinaryFrame(header: header, payload: Data([0xFF, 0xD8])).validatePayload())
    }
}
