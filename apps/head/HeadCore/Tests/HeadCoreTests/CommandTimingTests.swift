import Foundation
import XCTest

@testable import HeadCore

final class CommandTimingTests: XCTestCase {
    /// The phone clock reads 50 s, the common clock 20 s: offset -30 s.
    private let nowUs: Int64 = 50_000_000
    private let offsetUs: Int64 = -30_000_000
    private var commonNowMs: Int64 { (nowUs + offsetUs) / 1000 }

    private func decide(_ atMs: Int64?, offset: Int64? = -30_000_000) -> CommandTiming.Decision {
        CommandTiming.decide(atMs: atMs, nowUs: nowUs, offsetUs: offset)
    }

    func testNoTimeMeansNow() {
        XCTAssertEqual(decide(nil), .now)
    }

    func testBeforeTheFirstClockSetTimedCommandsRunOnReception() {
        XCTAssertEqual(decide(commonNowMs + 5000, offset: nil), .now)
        XCTAssertEqual(decide(0, offset: nil), .now)
    }

    func testFutureTimeIsConvertedToThePhoneClock() {
        XCTAssertEqual(decide(commonNowMs + 250), .at(phoneUs: nowUs + 250_000))
    }

    func testPositiveOffsetConvertsTheOtherWay() {
        // Phone 10 s, common 70 s.
        let decision = CommandTiming.decide(atMs: 70_500, nowUs: 10_000_000, offsetUs: 60_000_000)
        XCTAssertEqual(decision, .at(phoneUs: 10_500_000))
    }

    func testRecentPastIsKeptAndStartsInThePast() {
        XCTAssertEqual(decide(commonNowMs - 400), .at(phoneUs: nowUs - 400_000))
        XCTAssertEqual(decide(commonNowMs - 1000), .at(phoneUs: nowUs - 1_000_000))
    }

    func testMoreThanOneSecondInThePastIsDropped() {
        XCTAssertEqual(decide(commonNowMs - 1001), .drop)
        XCTAssertEqual(decide(0), .drop)
    }

    func testUpToTenSecondsAheadIsAccepted() {
        XCTAssertEqual(decide(commonNowMs + 10_000), .at(phoneUs: nowUs + 10_000_000))
    }

    func testMoreThanTenSecondsAheadIsRejected() {
        XCTAssertEqual(decide(commonNowMs + 10_001), .reject)
    }

    func testHostileValuesDoNotTrap() {
        XCTAssertEqual(decide(Int64.max), .reject)
        XCTAssertEqual(decide(Int64.max / 1000 + 1), .reject)
        XCTAssertEqual(CommandTiming.decide(atMs: 10, nowUs: Int64.max, offsetUs: Int64.max), .reject)
        XCTAssertEqual(CommandTiming.decide(atMs: 10, nowUs: Int64.min, offsetUs: Int64.min), .reject)
    }
}
