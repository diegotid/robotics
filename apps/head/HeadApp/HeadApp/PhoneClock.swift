import Foundation

/// The one monotonic clock of the app. The transport reads it for `clock.pong` and `clock.set`
/// (microseconds), and `FaceModel` uses it for its timelines (seconds). With a single clock, a
/// command's `at` converts to the face's time with just the `offset_us` of the last `clock.set`.
nonisolated enum PhoneClock {
    static func nowUs() -> Int64 {
        Int64(DispatchTime.now().uptimeNanoseconds / 1000)
    }

    static func nowSeconds() -> TimeInterval {
        Double(nowUs()) / 1_000_000
    }
}
