import Foundation
import HeadCore

/// Tuning of the playback buffer. The defaults are a starting point for the bench (piece 7
/// measures them), not measured values.
public struct UtteranceConfiguration: Sendable, Equatable {
    /// Audio to hold back before the first sample plays, to absorb network jitter. A shorter
    /// utterance plays as soon as `tts.end` arrives.
    public var prebufferMs = 120
    /// Audio to hold back after an underrun before playing again.
    public var resumeMs = 120
    /// How far ahead of now the first sample is scheduled, so the start time is known in advance.
    public var startLeadMs = 40
    /// Most audio kept for one utterance (waiting plus scheduled and not played yet). Frames that
    /// would go over it are dropped.
    public var maxBufferedMs = 30_000
    /// An utterance that gets no frame, no `tts.end` and plays nothing for this long is cancelled.
    public var stallTimeoutMs = 10_000
    /// At most one error message for discarded frames per this interval.
    public var errorReportIntervalMs = 1_000
    /// Time between the player rendering a sample and it leaving the speaker, added to the planned
    /// start to give `tts.playout.started_at`. The app sets it from the audio session; it is an
    /// estimate, and piece 7 measures the real value.
    public var outputLatencyUs: Int64 = 0

    public init() {}
}

/// What `tts.playout` carries, with times in the phone clock (microseconds). The host converts
/// them to the common clock with the offset of the last `clock.set`.
public struct PlayoutReport: Sendable, Equatable {
    public var utterance: UInt32
    public var startedAtPhoneUs: Int64
    /// Nil while the utterance is playing.
    public var endedAtPhoneUs: Int64?
    public var underruns: Int
    public var cancelled: Bool

    public init(utterance: UInt32, startedAtPhoneUs: Int64, endedAtPhoneUs: Int64?, underruns: Int, cancelled: Bool) {
        self.utterance = utterance
        self.startedAtPhoneUs = startedAtPhoneUs
        self.endedAtPhoneUs = endedAtPhoneUs
        self.underruns = underruns
        self.cancelled = cancelled
    }
}

/// The measurement points of one utterance, all in the phone clock. Numbers only: no audio, no
/// text. Piece 7 reads these to measure latency.
public struct SpeechTimingReport: Sendable, Equatable {
    public var frames: Int
    /// The first TTS frame reached the app.
    public var firstFrameReceivedUs: Int64
    /// The first audio was handed to the player.
    public var firstScheduledUs: Int64
    /// The time at which the player was told to render the first sample.
    public var plannedStartUs: Int64
    /// The output latency added to the planned start to get the reported `started_at`.
    public var outputLatencyUs: Int64
    public var underruns: Int
    public var lostFrames: Int
    public var droppedFrames: Int
    public var cancelled: Bool

    public init(
        frames: Int,
        firstFrameReceivedUs: Int64,
        firstScheduledUs: Int64,
        plannedStartUs: Int64,
        outputLatencyUs: Int64,
        underruns: Int,
        lostFrames: Int,
        droppedFrames: Int,
        cancelled: Bool
    ) {
        self.frames = frames
        self.firstFrameReceivedUs = firstFrameReceivedUs
        self.firstScheduledUs = firstScheduledUs
        self.plannedStartUs = plannedStartUs
        self.outputLatencyUs = outputLatencyUs
        self.underruns = underruns
        self.lostFrames = lostFrames
        self.droppedFrames = droppedFrames
        self.cancelled = cancelled
    }

    public var receiveToScheduleUs: Int64 { firstScheduledUs - firstFrameReceivedUs }
    public var scheduleToStartUs: Int64 { plannedStartUs - firstScheduledUs }
    /// From the first frame reaching the app to the first sample expected at the speaker.
    public var receiveToAudibleUs: Int64 { plannedStartUs + outputLatencyUs - firstFrameReceivedUs }
}

public enum UtteranceEvent: Sendable, Equatable {
    case begin(TtsBegin, re: UInt32)
    /// A binary frame of kind `0x02`.
    case frame(BinaryFrame)
    case end(TtsEnd, re: UInt32)
    case cancel(TtsCancel, re: UInt32)
    /// The player finished playing `samples` samples that were scheduled earlier.
    case chunkPlayed(samples: Int)
    /// Periodic call, at least every 100 ms while an utterance is active.
    case tick
    /// A system interruption or a change of route or configuration.
    case interrupted
    case safeState
}

public enum UtteranceEffect: Sendable, Equatable {
    /// Send a message. `re` is the `seq` of the command being answered, nil when unsolicited.
    case send(Message, re: UInt32?)
    /// Get the player ready for this sample rate (reset it and pick its node).
    case prepare(sampleRate: Int)
    /// Give audio to the player. `startAtPhoneUs` is set only on the first chunk: play at that
    /// phone-clock time. Chunks without it play right after the previous one.
    case schedule(samples: [Int16], startAtPhoneUs: Int64?)
    /// Stop at once and throw away everything scheduled.
    case stopPlayback
    /// Send `tts.playout` (the host converts the times).
    case playout(PlayoutReport)
    /// Latency measurement points for the log.
    case timing(SpeechTimingReport)
    /// Something the app should log. Never audio.
    case notice(String)
}

/// One utterance at a time: `tts.begin`, frames of kind `0x02`, `tts.end` or `tts.cancel`, with a
/// playback buffer that holds audio back until there is enough, counts underruns and reports when
/// playback really starts and ends.
///
/// Pure events and effects: the machine reads no clock (every call gets `nowUs`, the phone clock
/// in microseconds) and plays nothing. The app schedules the audio it is told to and reports back
/// with `chunkPlayed` when the player has finished a chunk.
///
/// An underrun is a gap in what is heard: the player ran out of audio and more arrived later. If
/// the player runs dry and then `tts.end` arrives, the stream was complete and nothing is counted.
public struct UtteranceMachine: Sendable {
    /// The code for `tts.begin` while an utterance is active. The protocol gives none for this
    /// case; `2001` (already open) is the nearest one. Decision D23 in the conformance notes.
    public static let busyCode = ErrorCode.micAlreadyOpen

    public let hasSpeaker: Bool
    public var configuration: UtteranceConfiguration

    /// Frames of the last closed utterance that arrived afterwards. They are not an error: the
    /// bridge cannot know about a cancel or an interruption before it reads it.
    public private(set) var lateFrames = 0

    private struct Active {
        var utterance: UInt32
        var sampleRate: Int
        var expectedSeq: UInt32 = 0
        var ended = false
        /// Frames held back, not yet given to the player.
        var queue: [[Int16]] = []
        var queuedSamples = 0
        /// Given to the player and not reported played yet.
        var scheduledSamples = 0
        var started = false
        /// The player ran dry and no end arrived yet.
        var starved = false
        /// An underrun was counted: audio is held back until `resumeMs` is waiting.
        var rebuffering = false
        var underruns = 0
        var startedAtUs: Int64 = 0
        var lastProgressUs: Int64
        // Measurement points.
        var frames = 0
        var lostFrames = 0
        var droppedFrames = 0
        var firstFrameUs: Int64?
        var firstScheduledUs: Int64 = 0
        var plannedStartUs: Int64 = 0
    }

    private var active: Active?
    private var lastClosed: UInt32?
    private var lastErrorUs: Int64?

    public init(hasSpeaker: Bool, configuration: UtteranceConfiguration = UtteranceConfiguration()) {
        self.hasSpeaker = hasSpeaker
        self.configuration = configuration
    }

    public var isActive: Bool { active != nil }
    public var activeUtterance: UInt32? { active?.utterance }

    public mutating func handle(_ event: UtteranceEvent, nowUs: Int64) -> [UtteranceEffect] {
        switch event {
        case .begin(let body, let re):
            return handleBegin(body, re: re, nowUs: nowUs)
        case .frame(let frame):
            return handleFrame(frame, nowUs: nowUs)
        case .end(let body, let re):
            return handleEnd(body, re: re, nowUs: nowUs)
        case .cancel(let body, let re):
            return handleCancel(body, re: re, nowUs: nowUs)
        case .chunkPlayed(let samples):
            return handleChunkPlayed(samples, nowUs: nowUs)
        case .tick:
            return handleTick(nowUs: nowUs)
        case .interrupted, .safeState:
            guard let current = active else { return [] }
            var effects: [UtteranceEffect] = [.stopPlayback]
            effects += close(current, nowUs: nowUs, cancelled: true)
            return effects
        }
    }

    // MARK: - Commands

    private mutating func handleBegin(_ body: TtsBegin, re: UInt32, nowUs: Int64) -> [UtteranceEffect] {
        guard hasSpeaker else {
            let error = ErrorBody(code: ErrorCode.capabilityMissing, message: "no speaker on this phone")
            return [.send(.error(error), re: re)]
        }
        guard active == nil else {
            let error = ErrorBody(code: Self.busyCode, message: "an utterance is already active")
            return [.send(.error(error), re: re)]
        }
        active = Active(utterance: body.utterance, sampleRate: body.sampleRate, lastProgressUs: nowUs)
        return [.prepare(sampleRate: body.sampleRate)]
    }

    private mutating func handleEnd(_ body: TtsEnd, re: UInt32, nowUs: Int64) -> [UtteranceEffect] {
        guard var current = active, current.utterance == body.utterance else {
            if body.utterance == lastClosed { return [] }
            let error = ErrorBody(code: ErrorCode.noSuchSession, message: "no such utterance")
            return [.send(.error(error), re: re)]
        }
        guard !current.ended else { return [] }
        current.ended = true
        current.lastProgressUs = nowUs

        var effects = pump(&current, nowUs: nowUs)
        if !current.started {
            // No audio ever arrived: report a start and an end at once, so nobody waits.
            let report = PlayoutReport(
                utterance: current.utterance,
                startedAtPhoneUs: nowUs,
                endedAtPhoneUs: nowUs,
                underruns: 0,
                cancelled: false
            )
            active = nil
            lastClosed = current.utterance
            effects.append(.playout(report))
            return effects
        }
        if current.scheduledSamples == 0 && current.queue.isEmpty {
            // Everything was played already (the player ran dry before the end arrived).
            effects += close(current, nowUs: nowUs, cancelled: false)
            return effects
        }
        active = current
        return effects
    }

    private mutating func handleCancel(_ body: TtsCancel, re: UInt32, nowUs: Int64) -> [UtteranceEffect] {
        guard let current = active, current.utterance == body.utterance else {
            // Cancelling what already ended or was cancelled leaves the phone in the state the
            // bridge asked for, so it is acknowledged.
            if body.utterance == lastClosed { return [.send(.ack(Ack(ok: true)), re: re)] }
            return [.send(.ack(Ack(ok: false, code: ErrorCode.noSuchSession)), re: re)]
        }
        var effects: [UtteranceEffect] = [.stopPlayback, .send(.ack(Ack(ok: true)), re: re)]
        effects += close(current, nowUs: nowUs, cancelled: true)
        return effects
    }

    // MARK: - Audio

    private mutating func handleFrame(_ frame: BinaryFrame, nowUs: Int64) -> [UtteranceEffect] {
        guard frame.header.kind == .ttsPCM else { return [] }
        let id = frame.header.stream
        guard var current = active, current.utterance == id, !current.ended else {
            if id == lastClosed {
                lateFrames += 1
                return []
            }
            return rateLimitedError(
                code: ErrorCode.binaryOutsideWindow,
                message: "TTS frame outside its utterance window",
                nowUs: nowUs
            )
        }

        do {
            try frame.validatePayload(ttsSampleRate: current.sampleRate)
        } catch {
            current.droppedFrames += 1
            active = current
            let code = (error as? ProtocolError)?.code ?? ErrorCode.invalidField
            return rateLimitedError(code: code, message: "invalid TTS frame", nowUs: nowUs)
        }

        let seq = frame.header.seq
        if seq < current.expectedSeq {
            // Repeated or out of order: the transport is ordered, so this is the bridge's doing.
            current.droppedFrames += 1
            active = current
            return []
        }
        if seq > current.expectedSeq {
            current.lostFrames += Int(seq - current.expectedSeq)
        }
        current.expectedSeq = seq &+ 1

        let samples = PCM.samples(from: frame.payload)
        let bufferedMs = PCM.milliseconds(
            samples: current.queuedSamples + current.scheduledSamples + samples.count,
            sampleRate: current.sampleRate
        )
        guard bufferedMs <= configuration.maxBufferedMs else {
            current.droppedFrames += 1
            active = current
            return rateLimitedError(code: ErrorCode.invalidField, message: "playback buffer full", nowUs: nowUs)
        }

        if current.starved {
            // Audio arrived after the player had run dry: that was a gap in what was heard.
            current.underruns += 1
            current.starved = false
            current.rebuffering = true
        }
        if current.firstFrameUs == nil { current.firstFrameUs = nowUs }
        current.frames += 1
        current.lastProgressUs = nowUs
        current.queue.append(samples)
        current.queuedSamples += samples.count

        let effects = pump(&current, nowUs: nowUs)
        active = current
        return effects
    }

    private mutating func handleChunkPlayed(_ samples: Int, nowUs: Int64) -> [UtteranceEffect] {
        guard var current = active else { return [] }
        current.scheduledSamples = max(0, current.scheduledSamples - samples)
        current.lastProgressUs = nowUs
        guard current.scheduledSamples == 0, current.queue.isEmpty else {
            active = current
            return []
        }
        if current.ended {
            return close(current, nowUs: nowUs, cancelled: false)
        }
        if current.started && !current.rebuffering {
            current.starved = true
        }
        active = current
        return []
    }

    private mutating func handleTick(nowUs: Int64) -> [UtteranceEffect] {
        guard let current = active else { return [] }
        guard nowUs - current.lastProgressUs > Int64(configuration.stallTimeoutMs) * 1000 else { return [] }
        var effects: [UtteranceEffect] = [
            .stopPlayback,
            .notice("utterance stalled for \(configuration.stallTimeoutMs) ms, cancelled"),
        ]
        effects += close(current, nowUs: nowUs, cancelled: true)
        return effects
    }

    // MARK: - Buffer

    /// Hands queued audio to the player when the rules allow it.
    private func pump(_ current: inout Active, nowUs: Int64) -> [UtteranceEffect] {
        guard !current.queue.isEmpty else { return [] }
        let queuedMs = PCM.milliseconds(samples: current.queuedSamples, sampleRate: current.sampleRate)

        if !current.started {
            guard queuedMs >= configuration.prebufferMs || current.ended else { return [] }
            let startUs = nowUs + Int64(configuration.startLeadMs) * 1000
            current.started = true
            current.firstScheduledUs = nowUs
            current.plannedStartUs = startUs
            current.startedAtUs = startUs + configuration.outputLatencyUs
            let report = PlayoutReport(
                utterance: current.utterance,
                startedAtPhoneUs: current.startedAtUs,
                endedAtPhoneUs: nil,
                underruns: 0,
                cancelled: false
            )
            var effects = flush(&current, firstStartAtUs: startUs)
            effects.append(.playout(report))
            return effects
        }

        if current.rebuffering {
            guard queuedMs >= configuration.resumeMs || current.ended else { return [] }
            current.rebuffering = false
        }
        return flush(&current, firstStartAtUs: nil)
    }

    private func flush(_ current: inout Active, firstStartAtUs: Int64?) -> [UtteranceEffect] {
        var effects: [UtteranceEffect] = []
        for (index, samples) in current.queue.enumerated() {
            effects.append(.schedule(samples: samples, startAtPhoneUs: index == 0 ? firstStartAtUs : nil))
            current.scheduledSamples += samples.count
        }
        current.queue.removeAll()
        current.queuedSamples = 0
        return effects
    }

    /// Ends the utterance: the final `tts.playout` and the measurement points.
    private mutating func close(_ current: Active, nowUs: Int64, cancelled: Bool) -> [UtteranceEffect] {
        active = nil
        lastClosed = current.utterance

        let startedAtUs = current.started ? current.startedAtUs : nowUs
        // The reported start can be slightly in the future (output latency); never end before it.
        let report = PlayoutReport(
            utterance: current.utterance,
            startedAtPhoneUs: startedAtUs,
            endedAtPhoneUs: max(nowUs, startedAtUs),
            underruns: current.underruns,
            cancelled: cancelled
        )
        var effects: [UtteranceEffect] = [.playout(report)]
        if current.started, let firstFrameUs = current.firstFrameUs {
            effects.append(
                .timing(
                    SpeechTimingReport(
                        frames: current.frames,
                        firstFrameReceivedUs: firstFrameUs,
                        firstScheduledUs: current.firstScheduledUs,
                        plannedStartUs: current.plannedStartUs,
                        outputLatencyUs: configuration.outputLatencyUs,
                        underruns: current.underruns,
                        lostFrames: current.lostFrames,
                        droppedFrames: current.droppedFrames,
                        cancelled: cancelled
                    )
                )
            )
        }
        return effects
    }

    /// An error message for discarded frames, at most once per interval so a flood of frames does
    /// not become a flood of errors.
    private mutating func rateLimitedError(code: Int, message: String, nowUs: Int64) -> [UtteranceEffect] {
        if let last = lastErrorUs, nowUs - last < Int64(configuration.errorReportIntervalMs) * 1000 {
            return []
        }
        lastErrorUs = nowUs
        return [.send(.error(ErrorBody(code: code, message: message)), re: nil)]
    }
}
