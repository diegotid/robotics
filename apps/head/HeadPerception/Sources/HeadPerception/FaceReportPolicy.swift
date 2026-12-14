import Foundation
import HeadCore

/// Decides when a `faces` message goes out (`head-protocol.md`, section 4.5):
///
/// - at most 15 per second (a sliding window of one second, so a burst of frames cannot exceed
///   it even if the camera delivers more than 15 fps);
/// - only when the list changed, or every 500 ms while faces are present;
/// - an empty list once when the last face disappears, and nothing while it stays empty.
///
/// "Changed" compares with the last list that was sent, not with the previous frame. A change
/// that the rate limit holds back is sent as soon as the limit allows, and a slow drift is
/// noticed once it passes the tolerance. The tolerances are decision D17 of the conformance notes.
///
/// Faces must come from `FaceSanitizer` (sorted by `track_id`).
public struct FaceReportPolicy: Sendable {
    public struct Configuration: Sendable, Equatable {
        public var maxReportsPerSecond: Int
        /// Resend interval while faces are present and nothing changed.
        public var keepAliveMs: Int64
        /// Smallest change of a box coordinate (normalized units) that counts as a change.
        public var boxTolerance: Double
        /// Smallest change of yaw or roll, in degrees, that counts as a change.
        public var angleToleranceDeg: Double

        public init(
            maxReportsPerSecond: Int = 15,
            keepAliveMs: Int64 = 500,
            boxTolerance: Double = 0.01,
            angleToleranceDeg: Double = 5
        ) {
            self.maxReportsPerSecond = maxReportsPerSecond
            self.keepAliveMs = keepAliveMs
            self.boxTolerance = boxTolerance
            self.angleToleranceDeg = angleToleranceDeg
        }
    }

    public enum Decision: Sendable, Equatable {
        case send
        case skip
    }

    public let configuration: Configuration

    /// The last list sent; nil when nothing was sent since the start or the last reset.
    private var lastSent: [Face]?
    private var lastSentUs: Int64 = 0
    private var lastEvaluationUs: Int64 = 0
    private var sentTimesUs: [Int64] = []

    public init(configuration: Configuration = Configuration()) {
        self.configuration = configuration
    }

    /// - Parameters:
    ///   - faces: What the current frame shows.
    ///   - nowUs: Time of the frame in microseconds on any monotonic clock. A time that goes
    ///     backwards is treated as no time passing.
    public mutating func evaluate(_ faces: [Face], atUs nowUs: Int64) -> Decision {
        let now = max(nowUs, lastEvaluationUs)
        lastEvaluationUs = now
        sentTimesUs.removeAll { now - $0 >= 1_000_000 }

        let wanted: Bool
        if let last = lastSent {
            if last.isEmpty {
                wanted = !faces.isEmpty
            } else if faces.isEmpty {
                wanted = true
            } else {
                let due = now - lastSentUs >= configuration.keepAliveMs * 1000
                wanted = due || Self.changed(last, faces, configuration)
            }
        } else {
            // Nothing sent yet: an empty list would say nothing new.
            wanted = !faces.isEmpty
        }

        guard wanted, sentTimesUs.count < configuration.maxReportsPerSecond else { return .skip }
        sentTimesUs.append(now)
        lastSent = faces
        lastSentUs = now
        return .send
    }

    /// The camera is stopping. Returns true when the bridge was last told about faces, so an
    /// empty list should go out now (the faces are gone because nothing can see them). The
    /// policy starts over either way.
    public mutating func flush() -> Bool {
        let hadFaces = !(lastSent?.isEmpty ?? true)
        reset()
        return hadFaces
    }

    public mutating func reset() {
        lastSent = nil
        lastSentUs = 0
        lastEvaluationUs = 0
        sentTimesUs = []
    }

    // MARK: - Comparison

    static func changed(_ old: [Face], _ new: [Face], _ configuration: Configuration) -> Bool {
        guard old.count == new.count else { return true }
        for (a, b) in zip(old, new) {
            if a.trackId != b.trackId { return true }
            let box = configuration.boxTolerance
            if abs(a.box.x - b.box.x) > box || abs(a.box.y - b.box.y) > box
                || abs(a.box.w - b.box.w) > box || abs(a.box.h - b.box.h) > box
            {
                return true
            }
            let angle = configuration.angleToleranceDeg
            if angleDiffers(a.yawDeg, b.yawDeg, angle, wraps: false)
                || angleDiffers(a.rollDeg, b.rollDeg, angle, wraps: true)
            {
                return true
            }
        }
        return false
    }

    private static func angleDiffers(_ a: Double?, _ b: Double?, _ tolerance: Double, wraps: Bool) -> Bool {
        switch (a, b) {
        case (nil, nil):
            return false
        case (let a?, let b?):
            var difference = abs(a - b)
            if wraps { difference = min(difference, 360 - difference) }
            return difference > tolerance
        default:
            return true
        }
    }
}
