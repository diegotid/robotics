import Foundation

/// Minimum, mean and maximum of a series of durations, without keeping the series.
public struct RunningStats: Sendable, Equatable {
    public private(set) var count = 0
    public private(set) var minUs: Int64 = 0
    public private(set) var maxUs: Int64 = 0
    private var sumUs: Int64 = 0

    public init() {}

    public mutating func add(_ us: Int64) {
        if count == 0 {
            minUs = us
            maxUs = us
        } else {
            minUs = min(minUs, us)
            maxUs = max(maxUs, us)
        }
        sumUs += us
        count += 1
    }

    public var meanUs: Int64? {
        count == 0 ? nil : sumUs / Int64(count)
    }
}

/// The measurement points of one microphone session: how long a frame waited between being
/// captured and being handed to the transport. Numbers only.
public struct MicTimingReport: Sendable, Equatable {
    public var frames: Int
    public var captureToSend: RunningStats
    public var discontinuities: Int
    /// Estimated uncertainty of the common clock (`clock.set` `error_ms`), nil before the first
    /// `clock.set`.
    public var clockErrorMs: Double?

    public init(frames: Int, captureToSend: RunningStats, discontinuities: Int, clockErrorMs: Double?) {
        self.frames = frames
        self.captureToSend = captureToSend
        self.discontinuities = discontinuities
        self.clockErrorMs = clockErrorMs
    }
}

/// One-line summaries of the measurement points, for the log. They contain counts and durations
/// only: no audio, no text and no identifiers (not even the session or utterance number).
public enum TimingLog {
    public static func line(_ report: SpeechTimingReport, clockErrorMs: Double?) -> String {
        "tts: \(report.frames) frames, receive to schedule \(ms(report.receiveToScheduleUs)) ms, "
            + "schedule to start \(ms(report.scheduleToStartUs)) ms, "
            + "receive to audible (est.) \(ms(report.receiveToAudibleUs)) ms, "
            + "output latency \(ms(report.outputLatencyUs)) ms, underruns \(report.underruns), "
            + "lost \(report.lostFrames), dropped \(report.droppedFrames), "
            + "cancelled \(report.cancelled), clock error \(clock(clockErrorMs))"
    }

    public static func line(_ report: MicTimingReport) -> String {
        let stats = report.captureToSend
        guard let mean = stats.meanUs else {
            return "mic: no frames, discontinuities \(report.discontinuities), clock error \(clock(report.clockErrorMs))"
        }
        return "mic: \(report.frames) frames, capture to send min \(ms(stats.minUs)) mean \(ms(mean)) "
            + "max \(ms(stats.maxUs)) ms, discontinuities \(report.discontinuities), "
            + "clock error \(clock(report.clockErrorMs))"
    }

    private static func ms(_ us: Int64) -> String {
        String(format: "%.1f", Double(us) / 1000)
    }

    private static func clock(_ errorMs: Double?) -> String {
        guard let errorMs else { return "unknown" }
        return String(format: "%.1f ms", errorMs)
    }
}
