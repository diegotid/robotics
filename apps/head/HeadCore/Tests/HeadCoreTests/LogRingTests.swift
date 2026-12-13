import Foundation
import XCTest

@testable import HeadCore

final class LogRingTests: XCTestCase {
    private func fill(_ ring: LogRing, _ count: Int, level: LogLevel = .info, from start: Int = 0) {
        for i in start..<(start + count) {
            ring.append(level, subsystem: "test", message: "line \(i)", phoneUs: Int64(i) * 1000)
        }
    }

    private func messages(_ dump: LogDump) -> [String] { dump.lines.map(\.message) }

    func testDumpReturnsLinesOldestFirst() {
        let ring = LogRing(capacity: 10)
        fill(ring, 3)
        let dump = ring.dump(LogRequest(), offsetUs: nil)
        XCTAssertEqual(messages(dump), ["line 0", "line 1", "line 2"])
        XCTAssertEqual(dump.dropped, 0)
    }

    func testFullRingKeepsTheNewestLinesAndCountsTheDropped() {
        let ring = LogRing(capacity: 5)
        fill(ring, 8)
        let dump = ring.dump(LogRequest(maxLines: 100), offsetUs: nil)
        XCTAssertEqual(messages(dump), ["line 3", "line 4", "line 5", "line 6", "line 7"])
        XCTAssertEqual(dump.dropped, 3)
        XCTAssertEqual(ring.count, 5)
        XCTAssertEqual(ring.dropped, 3)
    }

    func testOrderSurvivesSeveralWraps() {
        let ring = LogRing(capacity: 4)
        fill(ring, 11)
        XCTAssertEqual(messages(ring.dump(LogRequest(), offsetUs: nil)), ["line 7", "line 8", "line 9", "line 10"])
    }

    func testProtocolCapacityIsOneThousandLines() {
        let ring = LogRing()
        fill(ring, 1200)
        let dump = ring.dump(LogRequest(maxLines: 1000), offsetUs: nil)
        XCTAssertEqual(dump.lines.count, 1000)
        XCTAssertEqual(dump.lines.first?.message, "line 200")
        XCTAssertEqual(dump.dropped, 200)
        XCTAssertNoThrow(try dump.validate())
    }

    func testDefaultRequestIs200LinesAtInfo() {
        let ring = LogRing()
        fill(ring, 300)
        ring.append(.debug, subsystem: "test", message: "noise", phoneUs: 0)
        let dump = ring.dump(LogRequest(), offsetUs: nil)
        XCTAssertEqual(dump.lines.count, 200)
        XCTAssertFalse(messages(dump).contains("noise"))
        XCTAssertEqual(dump.lines.last?.message, "line 299")
    }

    func testMinLevelFilters() {
        let ring = LogRing()
        ring.append(.debug, subsystem: "a", message: "d", phoneUs: 0)
        ring.append(.info, subsystem: "a", message: "i", phoneUs: 0)
        ring.append(.warn, subsystem: "a", message: "w", phoneUs: 0)
        ring.append(.error, subsystem: "a", message: "e", phoneUs: 0)
        XCTAssertEqual(messages(ring.dump(LogRequest(minLevel: .debug), offsetUs: nil)), ["d", "i", "w", "e"])
        XCTAssertEqual(messages(ring.dump(LogRequest(minLevel: .warn), offsetUs: nil)), ["w", "e"])
    }

    func testFilteredOutLinesAreNotCountedAsDropped() {
        let ring = LogRing(capacity: 10)
        fill(ring, 5, level: .debug)
        XCTAssertEqual(ring.dump(LogRequest(), offsetUs: nil).dropped, 0)
    }

    func testMaxLinesTakesTheNewest() {
        let ring = LogRing()
        fill(ring, 10)
        XCTAssertEqual(messages(ring.dump(LogRequest(maxLines: 2), offsetUs: nil)), ["line 8", "line 9"])
    }

    func testTimestampsFollowTheClockOffset() {
        let ring = LogRing()
        ring.append(.info, subsystem: "a", message: "m", phoneUs: 5_000_000)
        XCTAssertNil(ring.dump(LogRequest(), offsetUs: nil).lines[0].t)
        XCTAssertEqual(ring.dump(LogRequest(), offsetUs: 60_000_000).lines[0].t, 65_000)
        // A negative offset that would go below zero is clamped.
        XCTAssertEqual(ring.dump(LogRequest(), offsetUs: -9_000_000).lines[0].t, 0)
        // Overflow does not trap.
        ring.append(.info, subsystem: "a", message: "big", phoneUs: Int64.max)
        XCTAssertNil(ring.dump(LogRequest(), offsetUs: 1).lines[1].t)
    }

    func testLongTextIsCutToTheProtocolLimits() {
        let ring = LogRing()
        ring.append(.info, subsystem: String(repeating: "s", count: 50), message: String(repeating: "é", count: 2000), phoneUs: 0)
        let dump = ring.dump(LogRequest(), offsetUs: nil)
        XCTAssertEqual(dump.lines[0].subsystem.unicodeScalars.count, 32)
        XCTAssertEqual(dump.lines[0].message.unicodeScalars.count, 1024)
        XCTAssertNoThrow(try dump.validate())
    }

    func testDumpAlwaysEncodesAsAValidMessage() throws {
        let ring = LogRing()
        fill(ring, 3)
        let dump = ring.dump(LogRequest(), offsetUs: 1_000)
        let envelope = Envelope(seq: 1, t: nil, re: 7, message: .logDump(dump))
        let decoded = try HeadCodec.decode(try HeadCodec.encode(envelope))
        XCTAssertEqual(decoded.message, .logDump(dump))
    }

    // MARK: Live lines

    func testTakeLiveReturnsWarningsOnceAndNotTheRest() {
        let ring = LogRing()
        ring.append(.info, subsystem: "a", message: "i", phoneUs: 0)
        ring.append(.warn, subsystem: "a", message: "w", phoneUs: 0)
        let first = ring.takeLive()
        XCTAssertEqual(first.entries.map(\.message), ["w"])
        XCTAssertEqual(first.skipped, 0)
        XCTAssertTrue(ring.takeLive().entries.isEmpty)
        ring.append(.error, subsystem: "a", message: "e", phoneUs: 0)
        XCTAssertEqual(ring.takeLive().entries.map(\.message), ["e"])
    }

    func testTakeLiveLimitsABurstAndCountsTheSkipped() {
        let ring = LogRing()
        fill(ring, 25, level: .error)
        let taken = ring.takeLive(limit: 10)
        XCTAssertEqual(taken.entries.count, 10)
        XCTAssertEqual(taken.entries.first?.message, "line 15")
        XCTAssertEqual(taken.skipped, 15)
        // The skipped lines are still there for log.request.
        XCTAssertEqual(ring.dump(LogRequest(maxLines: 1000), offsetUs: nil).lines.count, 25)
    }

    func testSkipLiveDoesNotReplayHistory() {
        let ring = LogRing()
        fill(ring, 3, level: .error)
        ring.skipLive()
        XCTAssertTrue(ring.takeLive().entries.isEmpty)
    }

    func testTakeLiveSurvivesWrappingPastTheCursor() {
        let ring = LogRing(capacity: 4)
        fill(ring, 10, level: .warn)
        let taken = ring.takeLive(limit: 10)
        XCTAssertEqual(taken.entries.map(\.message), ["line 6", "line 7", "line 8", "line 9"])
    }

    // MARK: Threads

    func testConcurrentAppendsDoNotLoseOrCorrupt() {
        let ring = LogRing(capacity: 1000)
        DispatchQueue.concurrentPerform(iterations: 8) { worker in
            for i in 0..<500 {
                ring.append(.info, subsystem: "w\(worker)", message: "m\(i)", phoneUs: 0)
            }
        }
        XCTAssertEqual(ring.count, 1000)
        XCTAssertEqual(ring.dropped, 3000)
        XCTAssertEqual(ring.dump(LogRequest(maxLines: 1000), offsetUs: nil).lines.count, 1000)
    }
}
