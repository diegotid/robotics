import Foundation

/// What to do with the `at` (or `start_at`) of a timed command, following
/// `head-protocol.md`, section 4.3.
///
/// Pure arithmetic on two clocks: the phone clock (microseconds, the one the app reads) and the
/// common clock (milliseconds in the protocol). They are related by the `offset_us` of the last
/// `clock.set`: common = phone + offset.
public enum CommandTiming {
    /// A command whose time is further in the past than this is dropped silently.
    public static let maxPastUs: Int64 = 1_000_000
    /// A command whose time is further ahead than this is rejected with error `1004`.
    public static let maxFutureUs: Int64 = 10_000_000

    public enum Decision: Sendable, Equatable {
        /// Run on reception: no time given, or the clock is not synchronized yet.
        case now
        /// Run at this time on the phone clock, in microseconds. It may be slightly in the past.
        case at(phoneUs: Int64)
        /// More than 1000 ms in the past: ignore without an answer.
        case drop
        /// More than 10 s ahead (or not representable): answer `error 1004`.
        case reject
    }

    /// - Parameters:
    ///   - atMs: `at` or `start_at` of the command, in common-clock milliseconds; nil for "now".
    ///   - nowUs: The phone clock now, in microseconds.
    ///   - offsetUs: Offset of the last `clock.set`; nil before the first one. Until then timed
    ///     commands run on reception (section 4.2).
    public static func decide(atMs: Int64?, nowUs: Int64, offsetUs: Int64?) -> Decision {
        guard let atMs, let offsetUs else { return .now }
        let (atUs, overflow) = atMs.multipliedReportingOverflow(by: 1000)
        guard !overflow else { return .reject }
        let (commonNowUs, nowOverflow) = nowUs.addingReportingOverflow(offsetUs)
        let (delta, deltaOverflow) = atUs.subtractingReportingOverflow(commonNowUs)
        guard !nowOverflow, !deltaOverflow else { return .reject }
        if delta < -maxPastUs { return .drop }
        if delta > maxFutureUs { return .reject }
        // Wrapping add: |delta| is at most 10 s, so it only wraps for a phone clock within 10 s
        // of Int64.max, which a real clock never reaches.
        return .at(phoneUs: nowUs &+ delta)
    }
}
