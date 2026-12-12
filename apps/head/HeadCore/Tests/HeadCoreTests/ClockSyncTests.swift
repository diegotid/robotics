import Foundation
import XCTest

@testable import HeadCore

final class ClockSyncTests: XCTestCase {
    /// The phone clock runs 5 s ahead of the bridge clock, so the offset to find is -5_000_000 µs.
    private let phoneAheadUs: Int64 = 5_000_000

    /// Builds the four timestamps of an exchange with the given one-way delays (µs) and a
    /// 100 µs processing time on the phone.
    private func sample(outbound: Int64, inbound: Int64, t0: Int64 = 1_000_000) -> ClockSample {
        let t1 = t0 + outbound + phoneAheadUs
        let t2 = t1 + 100
        let t3 = t2 - phoneAheadUs + inbound
        return ClockSample(t0Us: t0, t1Us: t1, t2Us: t2, t3Us: t3)
    }

    func testSymmetricDelaysGiveTheExactOffsetAndRoundTrip() throws {
        let estimate = try XCTUnwrap(sample(outbound: 500, inbound: 500).estimate)
        XCTAssertEqual(estimate.offsetUs, -phoneAheadUs)
        XCTAssertEqual(estimate.rttUs, 1000)
        XCTAssertEqual(estimate.rttMs, 1.0, accuracy: 1e-9)
        XCTAssertEqual(estimate.errorMs, 0.5, accuracy: 1e-9)
    }

    func testExampleFromTheSpecificationArithmetic() {
        let s = ClockSample(t0Us: 1_000_000, t1Us: 6_000_500, t2Us: 6_000_600, t3Us: 1_001_100)
        XCTAssertEqual(s.estimate, ClockEstimate(offsetUs: -5_000_000, rttUs: 1000))
    }

    func testAsymmetricDelaysStayWithinHalfTheRoundTrip() throws {
        let estimate = try XCTUnwrap(sample(outbound: 2000, inbound: 500).estimate)
        XCTAssertEqual(estimate.rttUs, 2500)
        let error = abs(estimate.offsetUs - (-phoneAheadUs))
        XCTAssertEqual(error, 750)
        XCTAssertLessThanOrEqual(Double(error) / 1000, estimate.errorMs)
    }

    func testInconsistentTimestampsAreRejected() {
        // The pong arrived before the ping was sent.
        XCTAssertNil(ClockSample(t0Us: 100, t1Us: 0, t2Us: 0, t3Us: 50).estimate)
        // The pong left before the ping arrived.
        XCTAssertNil(ClockSample(t0Us: 0, t1Us: 500, t2Us: 400, t3Us: 1000).estimate)
        // Phone processing time longer than the whole round trip.
        XCTAssertNil(ClockSample(t0Us: 0, t1Us: 0, t2Us: 2000, t3Us: 1000).estimate)
        // Negative timestamp.
        XCTAssertNil(ClockSample(t0Us: -1, t1Us: 0, t2Us: 0, t3Us: 10).estimate)
    }

    func testOffsetRoundsTowardNegativeInfinity() {
        let s = ClockSample(t0Us: 0, t1Us: 2, t2Us: 2, t3Us: 1)
        // ((0 - 2) + (1 - 2)) / 2 = -1.5, rounded down to -2.
        XCTAssertEqual(s.estimate?.offsetUs, -2)
    }

    func testHostileValuesDoNotTrap() {
        let s = ClockSample(t0Us: 0, t1Us: Int64.max, t2Us: Int64.max, t3Us: Int64.max)
        _ = s.estimate  // Must not crash. The value itself is meaningless.
    }

    func testEstimatorPicksTheLowestRoundTrip() {
        var estimator = ClockEstimator()
        for (index, delay) in [450 as Int64, 200, 600].enumerated() {
            XCTAssertTrue(estimator.add(sample(outbound: delay, inbound: delay, t0: Int64(index) * 1_000_000)))
        }
        XCTAssertEqual(estimator.best?.rttUs, 400)
        XCTAssertEqual(estimator.sampleCount, 3)
    }

    func testEstimatorForgetsSamplesBeyondTheWindow() {
        var estimator = ClockEstimator(windowSize: 2)
        estimator.add(sample(outbound: 50, inbound: 50))  // best, but will fall out of the window
        estimator.add(sample(outbound: 300, inbound: 300))
        estimator.add(sample(outbound: 400, inbound: 400))
        XCTAssertEqual(estimator.sampleCount, 2)
        XCTAssertEqual(estimator.best?.rttUs, 600)
    }

    func testEstimatorIgnoresInconsistentSamples() {
        var estimator = ClockEstimator()
        XCTAssertFalse(estimator.add(ClockSample(t0Us: 100, t1Us: 0, t2Us: 0, t3Us: 50)))
        XCTAssertNil(estimator.best)
    }

    func testEstimateBuildsTheClockSetBody() throws {
        let estimate = try XCTUnwrap(sample(outbound: 500, inbound: 500).estimate)
        XCTAssertEqual(estimate.clockSet, ClockSet(offsetUs: -5_000_000, rttMs: 1.0, errorMs: 0.5))
    }

    func testPhoneTimeConvertsToTheCommonClock() {
        XCTAssertEqual(CommonClock.commonUs(phoneUs: 6_000_600, offsetUs: -5_000_000), 1_000_600)
        XCTAssertEqual(CommonClock.commonMs(phoneUs: 6_000_600, offsetUs: -5_000_000), 1000)
        XCTAssertEqual(CommonClock.commonMs(phoneUs: 0, offsetUs: -1), -1)
    }
}
