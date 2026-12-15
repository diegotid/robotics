import Foundation
import HeadCore
import XCTest

@testable import HeadAudio

final class MicFramerTests: XCTestCase {
    /// Common-clock time of sample `index` of a stream that starts at `base`.
    private func time(_ base: Int64, _ index: Int) -> Int64 {
        base + Int64(index) * 125 / 2
    }

    func testOneFrameFromExactly320Samples() throws {
        var framer = MicFramer(session: 7)
        let frames = framer.push(samples: Array(repeating: 1, count: 320), firstSampleUs: 5_000_000)

        XCTAssertEqual(frames.count, 1)
        let frame = try XCTUnwrap(frames.first)
        XCTAssertEqual(frame.header.kind, .microphonePCM)
        XCTAssertEqual(frame.header.stream, 7)
        XCTAssertEqual(frame.header.seq, 0)
        XCTAssertEqual(frame.header.tUs, 5_000_000)
        XCTAssertEqual(frame.payload.count, 640)
        XCTAssertEqual(try frame.encoded().count, 17 + 640)
        XCTAssertNoThrow(try frame.validatePayload())
        XCTAssertEqual(framer.pendingSamples, 0)
    }

    func testSeqAndTimestampsAdvanceByTwentyMilliseconds() {
        var framer = MicFramer(session: 1)
        let frames = framer.push(samples: Array(repeating: 0, count: 960), firstSampleUs: 1_000_000)

        XCTAssertEqual(frames.map(\.header.seq), [0, 1, 2])
        XCTAssertEqual(frames.map(\.header.tUs), [1_000_000, 1_020_000, 1_040_000])
        XCTAssertEqual(framer.framesProduced, 3)
    }

    func testAnyChunkSizeGivesTheSameFrames() {
        // 1000 samples in chunks of 7: three full frames and 40 samples waiting.
        var framer = MicFramer(session: 2)
        var frames: [BinaryFrame] = []
        var index = 0
        while index < 1000 {
            let count = min(7, 1000 - index)
            let samples = (index..<(index + count)).map { Int16($0 % 1000) }
            frames += framer.push(samples: samples, firstSampleUs: time(2_000_000, index))
            index += count
        }
        XCTAssertEqual(frames.count, 3)
        XCTAssertEqual(framer.pendingSamples, 40)
        XCTAssertEqual(framer.discontinuities, 0)
        XCTAssertEqual(frames.map(\.header.seq), [0, 1, 2])
        XCTAssertEqual(frames.map(\.header.tUs), [2_000_000, 2_020_000, 2_040_000])

        // The samples come out in order: the second frame starts with sample 320.
        XCTAssertEqual(PCM.samples(from: frames[1].payload).first, 320)
        XCTAssertEqual(PCM.samples(from: frames[2].payload).last, 959)
    }

    func testPayloadIsLittleEndianSigned16() {
        var framer = MicFramer(session: 1)
        var samples = Array(repeating: Int16(0), count: 320)
        samples[0] = 0x1234
        samples[1] = -2
        let frame = framer.push(samples: samples, firstSampleUs: 0)[0]
        XCTAssertEqual([UInt8](frame.payload.prefix(4)), [0x34, 0x12, 0xFE, 0xFF])
        XCTAssertEqual(PCM.samples(from: frame.payload).prefix(2).map { $0 }, [0x1234, -2])
    }

    func testTheEncodedFrameDecodesBack() throws {
        var framer = MicFramer(session: 9)
        let frame = framer.push(samples: Array(repeating: 5, count: 320), firstSampleUs: 123)[0]
        let decoded = try BinaryFrame.decode(frame.encoded())
        XCTAssertEqual(decoded, frame)
    }

    func testAGapRestartsTheTimelineAndDropsThePartialFrame() {
        var framer = MicFramer(session: 1)
        XCTAssertTrue(framer.push(samples: Array(repeating: 1, count: 100), firstSampleUs: 0).isEmpty)
        // The next buffer starts one second later, not 6.25 ms later.
        XCTAssertTrue(framer.push(samples: Array(repeating: 2, count: 100), firstSampleUs: 1_000_000).isEmpty)
        XCTAssertEqual(framer.discontinuities, 1)
        XCTAssertEqual(framer.pendingSamples, 100)

        let frames = framer.push(samples: Array(repeating: 3, count: 220), firstSampleUs: time(1_000_000, 100))
        XCTAssertEqual(frames.count, 1)
        XCTAssertEqual(frames[0].header.tUs, 1_000_000)
        // The first 100 samples of the frame are the ones after the gap, not the dropped ones.
        XCTAssertEqual(PCM.samples(from: frames[0].payload).first, 2)
    }

    func testSmallJitterIsNotADiscontinuity() {
        var framer = MicFramer(session: 1)
        _ = framer.push(samples: Array(repeating: 1, count: 100), firstSampleUs: 0)
        // Expected 6 250 us; 5 ms of jitter is below the 10 ms threshold.
        _ = framer.push(samples: Array(repeating: 1, count: 100), firstSampleUs: 11_250)
        XCTAssertEqual(framer.discontinuities, 0)
        XCTAssertEqual(framer.pendingSamples, 200)
    }

    func testNegativeTimeIsClampedToZero() {
        var framer = MicFramer(session: 1)
        let frames = framer.push(samples: Array(repeating: 0, count: 320), firstSampleUs: -500)
        XCTAssertEqual(frames[0].header.tUs, 0)
    }

    func testEmptyPushDoesNothing() {
        var framer = MicFramer(session: 1)
        XCTAssertTrue(framer.push(samples: [], firstSampleUs: 0).isEmpty)
        XCTAssertEqual(framer.framesProduced, 0)
    }

    func testANewSessionStartsAtSeqZero() {
        var first = MicFramer(session: 1)
        _ = first.push(samples: Array(repeating: 0, count: 640), firstSampleUs: 0)
        var second = MicFramer(session: 2)
        let frames = second.push(samples: Array(repeating: 0, count: 320), firstSampleUs: 0)
        XCTAssertEqual(frames[0].header.seq, 0)
        XCTAssertEqual(frames[0].header.stream, 2)
    }
}
