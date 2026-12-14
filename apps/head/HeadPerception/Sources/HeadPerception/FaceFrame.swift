import Foundation
import HeadCore

/// The faces of one frame with its capture time on the phone clock. It becomes a `FacesReport`
/// once the offset of the common clock is known.
public struct FaceFrame: Sendable, Equatable {
    /// Microseconds on the phone clock.
    public var captureUs: Int64
    public var frame: FrameSize
    public var faces: [Face]

    public init(captureUs: Int64, frame: FrameSize, faces: [Face]) {
        self.captureUs = captureUs
        self.frame = frame
        self.faces = faces
    }

    /// The `faces` message body, or nil when the time does not fit (the sum overflows) or the
    /// body would not validate. `offsetUs` comes from `clock.set`: common clock µs = phone
    /// clock µs + offset.
    public func makeReport(offsetUs: Int64) -> FacesReport? {
        let (common, overflow) = captureUs.addingReportingOverflow(offsetUs)
        guard !overflow else { return nil }
        let report = FacesReport(tCapture: max(0, common / 1000), frame: frame, faces: faces)
        do {
            try report.validate()
        } catch {
            return nil
        }
        return report
    }
}

/// Checks a capture time against the phone clock. The detector stamps its output with the
/// capture clock of the session, which is expected to be the phone's monotonic clock; if it is
/// not (in the future, or older than a second), the time of arrival is used instead.
public enum CaptureClock {
    /// Largest lead of a capture time over the clock that is still believed.
    static let toleranceFutureUs: Int64 = 5_000
    /// Oldest capture time that is still believed.
    static let toleranceAgeUs: Int64 = 1_000_000

    public static func sanitized(_ captureUs: Int64, nowUs: Int64) -> (us: Int64, adjusted: Bool) {
        let (age, overflow) = nowUs.subtractingReportingOverflow(captureUs)
        if overflow || age < -toleranceFutureUs || age > toleranceAgeUs {
            return (nowUs, true)
        }
        return (captureUs, false)
    }
}

/// Keeps the newest detector output. If the detector stops reporting (some report only while
/// they see a face), the faces are not current forever: after `maxAgeUs` the list is empty.
public struct FaceFreshness: Sendable {
    public let maxAgeUs: Int64
    private var faces: [RawFace] = []
    private var detectedAtUs: Int64?

    /// The default is four frames at 15 fps.
    public init(maxAgeUs: Int64 = 250_000) {
        self.maxAgeUs = maxAgeUs
    }

    public mutating func update(faces: [RawFace], atUs: Int64) {
        self.faces = faces
        self.detectedAtUs = atUs
    }

    public mutating func clear() {
        faces = []
        detectedAtUs = nil
    }

    /// The faces to use for a frame captured at `frameUs`.
    public func current(atUs frameUs: Int64) -> [RawFace] {
        guard let detectedAtUs, frameUs - detectedAtUs <= maxAgeUs else { return [] }
        return faces
    }
}

/// Measures the real capture rate from the capture times of the frames, for `heartbeat.fps`.
public struct FrameRateMeter: Sendable {
    /// Frames older than this (relative to the newest) leave the measurement.
    public let windowUs: Int64
    /// No frame for this long means the camera is not delivering: 0 fps.
    public let staleUs: Int64
    private var times: [Int64] = []

    public init(windowUs: Int64 = 2_000_000, staleUs: Int64 = 1_000_000) {
        self.windowUs = windowUs
        self.staleUs = staleUs
    }

    public mutating func record(captureUs: Int64) {
        if let last = times.last, captureUs <= last { return }
        times.append(captureUs)
        let window = windowUs
        times.removeAll { captureUs - $0 > window }
    }

    public mutating func reset() {
        times = []
    }

    /// Frames per second over the window, to one decimal; 0 when fewer than two frames are in
    /// the window or the newest is older than `staleUs`.
    public func fps(nowUs: Int64) -> Double {
        guard let first = times.first, let last = times.last, times.count >= 2,
            nowUs - last <= staleUs
        else { return 0 }
        let seconds = Double(last - first) / 1_000_000
        guard seconds > 0 else { return 0 }
        return (Double(times.count - 1) / seconds * 10).rounded() / 10
    }
}
