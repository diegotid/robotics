import Foundation

/// A value that can be blended with another one of the same type. Every shape of the face is a
/// bag of numbers, so a transition is a blend and the shape changes progressively, never jumps.
public protocol Interpolatable: Sendable {
    static func lerp(_ a: Self, _ b: Self, _ t: Double) -> Self
}

@inlinable
public func lerp(_ a: Double, _ b: Double, _ t: Double) -> Double {
    a + (b - a) * t
}

public enum Easing {
    /// Slow start, fast middle, slow end. `t` is clamped to 0...1.
    public static func inOutCubic(_ t: Double) -> Double {
        let x = min(1, max(0, t))
        return x < 0.5 ? 4 * x * x * x : 1 - pow(-2 * x + 2, 3) / 2
    }
}

/// A value that moves from its current state to a new target over time.
///
/// Times are seconds on any monotonic clock the owner chooses. A command may start in the
/// future (`start` after now): until then the previous motion keeps running, and the new motion
/// begins exactly where the previous one is at `start`, so there is never a jump.
public struct Timeline<T: Interpolatable>: Sendable {
    struct Segment: Sendable {
        var start: TimeInterval
        var duration: TimeInterval
        var from: T
        var to: T

        func value(at t: TimeInterval) -> T {
            // Exactly the target once finished, so settled shapes compare equal to the library.
            guard duration > 0, t < start + duration else { return to }
            return T.lerp(from, to, Easing.inOutCubic((t - start) / duration))
        }

        var end: TimeInterval { start + duration }
    }

    private var base: T
    private var segments: [Segment] = []

    public init(_ initial: T) {
        base = initial
    }

    /// The value shown at time `t`.
    public func value(at t: TimeInterval) -> T {
        var result = base
        for segment in segments {
            if segment.start > t { break }
            result = segment.value(at: t)
        }
        return result
    }

    /// Start moving to `target` at `start`, taking `duration` seconds (0 means at once).
    /// A pending command that would start at or after `start` is replaced.
    public mutating func go(to target: T, start: TimeInterval, duration: TimeInterval) {
        segments.removeAll { $0.start >= start }
        let from = value(at: start)
        segments.append(Segment(start: start, duration: max(0, duration), from: from, to: target))
    }

    /// True when nothing is moving or waiting to move at time `t`.
    public func isSettled(at t: TimeInterval) -> Bool {
        guard let last = segments.last else { return true }
        return t >= last.end
    }

    /// Drops motions that can no longer be seen. Call it now and then; it never changes `value`.
    public mutating func prune(at t: TimeInterval) {
        while segments.count >= 2, segments[1].start <= t {
            base = segments[0].to
            segments.removeFirst()
        }
        if segments.count == 1, t >= segments[0].end {
            base = segments[0].to
            segments.removeAll()
        }
    }
}
