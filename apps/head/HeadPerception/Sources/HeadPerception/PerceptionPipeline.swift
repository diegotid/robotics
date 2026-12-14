import Foundation
import HeadCore

/// From detector output to `faces` messages, as one pure pipeline the app drives with two
/// calls: `ingest` for every batch of detector results and `tick` for every captured frame.
///
/// Frames are the clock. The detector may report only while it sees a face, or not at all for a
/// frame, so the decision to send (and the empty list when the last face disappears) is taken
/// once per frame from the newest detector output that is still current.
///
/// Everything here is a plain value: no image, no pixel and no device identifier enters it.
/// It is not thread safe; the owner confines it to one queue.
public struct PerceptionPipeline: Sendable {
    public struct Configuration: Sendable, Equatable {
        public var convention: AngleConvention
        public var freshnessUs: Int64
        public var policy: FaceReportPolicy.Configuration

        public init(
            convention: AngleConvention = .passThrough,
            freshnessUs: Int64 = 250_000,
            policy: FaceReportPolicy.Configuration = .init()
        ) {
            self.convention = convention
            self.freshnessUs = freshnessUs
            self.policy = policy
        }
    }

    public struct TickResult: Sendable, Equatable {
        /// What this frame shows, ready for the debug overlay. Never an image.
        public var faces: [Face]
        /// The message to send, when the policy says so.
        public var report: FaceFrame?
        /// Faces of this frame left out by the sanitizer.
        public var rejected: Int
    }

    public let configuration: Configuration
    private var freshness: FaceFreshness
    private var policy: FaceReportPolicy
    private var meter = FrameRateMeter()
    private var lastFrame = CameraProfile.frameSize

    public init(configuration: Configuration = Configuration()) {
        self.configuration = configuration
        self.freshness = FaceFreshness(maxAgeUs: configuration.freshnessUs)
        self.policy = FaceReportPolicy(configuration: configuration.policy)
    }

    /// A batch of detector results (possibly empty, which means "no face now").
    public mutating func ingest(faces: [RawFace], atUs: Int64) {
        freshness.update(faces: faces, atUs: atUs)
    }

    /// A frame was captured at `captureUs` with the given size.
    public mutating func tick(captureUs: Int64, frame: FrameSize) -> TickResult {
        lastFrame = frame
        meter.record(captureUs: captureUs)
        let sanitized = FaceSanitizer.sanitize(
            freshness.current(atUs: captureUs),
            frame: frame,
            convention: configuration.convention
        )
        let decision = policy.evaluate(sanitized.faces, atUs: captureUs)
        return TickResult(
            faces: sanitized.faces,
            report: decision == .send
                ? FaceFrame(captureUs: captureUs, frame: frame, faces: sanitized.faces)
                : nil,
            rejected: sanitized.rejected
        )
    }

    /// Capture rate for `heartbeat.fps`.
    public func fps(nowUs: Int64) -> Double {
        meter.fps(nowUs: nowUs)
    }

    /// The camera is stopping. Returns the empty list to send when the bridge was last told
    /// about faces, and forgets everything (the next start begins from nothing).
    public mutating func finish(nowUs: Int64) -> FaceFrame? {
        let needsEmptyList = policy.flush()
        freshness.clear()
        meter.reset()
        return needsEmptyList ? FaceFrame(captureUs: nowUs, frame: lastFrame, faces: []) : nil
    }
}
