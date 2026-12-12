import Foundation

/// The result of one NTP-style exchange.
///
/// Convention (`head-protocol.md`, section 4.2): common clock = phone clock + `offsetUs`.
public struct ClockEstimate: Sendable, Equatable {
    public var offsetUs: Int64
    public var rttUs: Int64

    public init(offsetUs: Int64, rttUs: Int64) {
        self.offsetUs = offsetUs
        self.rttUs = rttUs
    }

    public var rttMs: Double {
        Double(rttUs) / 1000
    }

    /// Worst-case error: the offset is exact only if both legs of the trip took the same time,
    /// so it cannot be wrong by more than half the round trip.
    public var errorMs: Double {
        rttMs / 2
    }

    /// The body of the `clock.set` message that carries this estimate.
    public var clockSet: ClockSet {
        ClockSet(offsetUs: offsetUs, rttMs: rttMs, errorMs: errorMs)
    }
}

/// The four timestamps of a ping and its pong, all in microseconds.
///
/// - `t0Us`: bridge clock when the ping was sent (common clock).
/// - `t1Us`: phone clock when the ping arrived.
/// - `t2Us`: phone clock when the pong was sent.
/// - `t3Us`: bridge clock when the pong arrived (common clock).
public struct ClockSample: Sendable, Equatable {
    public var t0Us: Int64
    public var t1Us: Int64
    public var t2Us: Int64
    public var t3Us: Int64

    public init(t0Us: Int64, t1Us: Int64, t2Us: Int64, t3Us: Int64) {
        self.t0Us = t0Us
        self.t1Us = t1Us
        self.t2Us = t2Us
        self.t3Us = t3Us
    }

    /// Offset and round trip of this exchange, or nil when the timestamps are inconsistent
    /// (negative values, a pong that left before the ping arrived, or a reply that arrived
    /// before the ping was sent).
    ///
    ///     rtt    = (t3 - t0) - (t2 - t1)
    ///     offset = ((t0 - t1) + (t3 - t2)) / 2      (rounded down)
    public var estimate: ClockEstimate? {
        guard t0Us >= 0, t1Us >= 0, t2Us >= 0, t3Us >= 0, t2Us >= t1Us, t3Us >= t0Us else {
            return nil
        }
        let rttUs = (t3Us - t0Us) - (t2Us - t1Us)
        guard rttUs >= 0 else {
            return nil
        }
        // The two differences can approach the limits of Int64 with hostile input: wrap
        // instead of trapping. The result is meaningless in that case but the app survives.
        let sum = (t0Us &- t1Us) &+ (t3Us &- t2Us)
        // Arithmetic shift rounds toward negative infinity, so Swift and Python agree.
        return ClockEstimate(offsetUs: sum >> 1, rttUs: rttUs)
    }
}

/// Keeps the most recent samples and reports the one with the lowest round trip, which has the
/// smallest error bound.
public struct ClockEstimator: Sendable, Equatable {
    public let windowSize: Int
    private var estimates: [ClockEstimate] = []

    public init(windowSize: Int = 8) {
        self.windowSize = max(1, windowSize)
    }

    public var sampleCount: Int {
        estimates.count
    }

    /// The estimate with the lowest round trip among the last `windowSize` valid samples.
    public var best: ClockEstimate? {
        estimates.min { $0.rttUs < $1.rttUs }
    }

    /// Adds a sample. Returns false and ignores it when the timestamps are inconsistent.
    @discardableResult
    public mutating func add(_ sample: ClockSample) -> Bool {
        guard let estimate = sample.estimate else {
            return false
        }
        estimates.append(estimate)
        if estimates.count > windowSize {
            estimates.removeFirst(estimates.count - windowSize)
        }
        return true
    }
}

/// Conversions between the phone clock and the common clock.
public enum CommonClock {
    /// Common-clock microseconds for a phone-clock reading.
    public static func commonUs(phoneUs: Int64, offsetUs: Int64) -> Int64 {
        phoneUs &+ offsetUs
    }

    /// Common-clock milliseconds (rounded down) for a phone-clock reading.
    public static func commonMs(phoneUs: Int64, offsetUs: Int64) -> Int64 {
        let microseconds = commonUs(phoneUs: phoneUs, offsetUs: offsetUs)
        let quotient = microseconds / 1000
        return microseconds % 1000 < 0 ? quotient - 1 : quotient
    }
}
