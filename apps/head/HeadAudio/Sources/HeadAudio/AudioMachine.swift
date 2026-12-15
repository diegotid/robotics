import Foundation
import HeadCore

/// What the machine needs to know about the moment of each call.
public struct AudioContext: Sendable, Equatable {
    /// The phone clock now, in microseconds.
    public var nowUs: Int64
    /// The state of the microphone permission now. Only `mic.open` reads it.
    public var micPermission: MicPermission
    /// Offset of the last `clock.set` (common clock = phone clock + offset), nil before the first.
    public var offsetUs: Int64?

    public init(nowUs: Int64, micPermission: MicPermission, offsetUs: Int64?) {
        self.nowUs = nowUs
        self.micPermission = micPermission
        self.offsetUs = offsetUs
    }

    public var nowMs: Int64 { nowUs / 1000 }
}

public enum AudioEvent: Sendable, Equatable {
    /// `mic.open`, `mic.close`, `tts.begin`, `tts.end`, `tts.cancel` or `sound.play`. Other
    /// messages are ignored.
    case command(Envelope)
    /// A binary frame of kind `0x02`.
    case binary(BinaryFrame)
    /// `hello.ack` arrived: the microphone limit.
    case configure(SessionParameters)
    case micPermissionResult(granted: Bool)
    /// The capture started or failed. The app reports it after a `startCapture` effect.
    case captureStarted
    case captureFailed(MicFailure)
    /// The player finished `samples` samples scheduled earlier.
    case chunkPlayed(samples: Int)
    case interruption(AudioInterruption)
    /// `safe_state`, link timeout or closed connection.
    case safeState(SafeStateCause)
    /// Call every 50 to 100 ms while `isBusy`.
    case tick
}

/// A local sound to play now or at a phone-clock time. `startAtPhoneUs` can be slightly in the
/// past (up to 1 s, the protocol's tolerance): play at once then.
public struct SoundRequest: Sendable, Equatable {
    public var id: String
    public var gain: Double
    public var startAtPhoneUs: Int64?

    public init(id: String, gain: Double, startAtPhoneUs: Int64?) {
        self.id = id
        self.gain = gain
        self.startAtPhoneUs = startAtPhoneUs
    }
}

public enum AudioEffect: Sendable, Equatable {
    /// Send a message. `re` is the `seq` of the command being answered, nil when unsolicited.
    case send(Message, re: UInt32?)
    case requestMicPermission
    case startCapture(session: UInt32)
    /// Stop capturing, drop the framer and stop sending frames.
    case stopCapture
    case prepareSpeech(sampleRate: Int)
    case scheduleSpeech(samples: [Int16], startAtPhoneUs: Int64?)
    /// Stop the voice player at once and throw away what it holds.
    case stopSpeech
    /// Send `tts.playout` (the host converts the phone times to the common clock).
    case playout(PlayoutReport)
    case speechTiming(SpeechTimingReport)
    case playSound(SoundRequest)
    /// Stop the engine and forget the graph: the system took the audio or changed the route. The
    /// next command builds everything again.
    case resetEngine
    case notice(LogLevel, String)
}

/// Everything the audio of the eyes phone decides, as pure events and effects: the microphone,
/// the voice, the local sounds, the system interruptions and the safe state. The app target only
/// carries the effects out with AVFoundation.
///
/// Privacy rules enforced here: the microphone is closed at start-up, there is one session at a
/// time, it closes by itself on `max_ms`, on the safe state and on link loss, and nothing reopens
/// it after an interruption. Local sounds are not touched by the safe state.
///
/// The mouth phone (`role == .mouth`) has its microphone and speaker disabled by design: every
/// audio command is refused with `3005` and no effect asks for the engine.
public struct AudioMachine: Sendable {
    public let role: Role
    public let sounds: SoundCatalog
    public private(set) var microphone: MicrophoneMachine
    public private(set) var speech: UtteranceMachine
    /// True between the start and the end of a system interruption.
    public private(set) var interrupted = false

    public init(
        role: Role,
        sounds: SoundCatalog = .builtIn,
        configuration: UtteranceConfiguration = UtteranceConfiguration()
    ) {
        self.role = role
        self.sounds = sounds
        let hasAudio = role == .eyes
        self.microphone = MicrophoneMachine(hasMicrophone: hasAudio)
        self.speech = UtteranceMachine(hasSpeaker: hasAudio, configuration: configuration)
    }

    /// What `hello` adds for audio: the eyes phone has a microphone and a speaker, the mouth phone
    /// neither.
    public static func capabilities(for role: Role) -> [Capability] {
        role == .eyes ? [.mic, .speaker] : []
    }

    public var hasAudio: Bool { role == .eyes }

    /// What `heartbeat.mic_open` reports.
    public var micOpen: Bool { microphone.isOpen }

    /// Something needs the engine (and a timer): a microphone session or an utterance.
    public var isBusy: Bool { microphone.isActive || speech.isActive }

    public mutating func setOutputLatency(us: Int64) {
        speech.configuration.outputLatencyUs = us
    }

    public mutating func handle(_ event: AudioEvent, context: AudioContext) -> [AudioEffect] {
        switch event {
        case .command(let envelope):
            return handleCommand(envelope, context: context)

        case .binary(let frame):
            return mapSpeech(speech.handle(.frame(frame), nowUs: context.nowUs))

        case .configure(let parameters):
            microphone.configure(micMaxMs: parameters.micMaxMs)
            return []

        case .micPermissionResult(let granted):
            return mapMic(microphone.handle(.permissionResult(granted: granted)))

        case .captureStarted:
            return mapMic(microphone.handle(.captureStarted(nowMs: context.nowMs)))

        case .captureFailed(let failure):
            let wasOpen = microphone.isOpen
            var effects = mapMic(microphone.handle(.captureFailed(failure)))
            if wasOpen {
                effects.append(.send(.error(ErrorBody(code: failure.code, message: failure.message)), re: nil))
                effects.append(.resetEngine)
            }
            return effects

        case .chunkPlayed(let samples):
            return mapSpeech(speech.handle(.chunkPlayed(samples: samples), nowUs: context.nowUs))

        case .interruption(let kind):
            return handleInterruption(kind, context: context)

        case .safeState(let cause):
            // The microphone closes and the utterance is cancelled. Local sounds are not touched.
            var effects = mapMic(microphone.handle(.safeState(cause)))
            effects += mapSpeech(speech.handle(.safeState, nowUs: context.nowUs))
            return effects

        case .tick:
            var effects = mapMic(microphone.handle(.tick(nowMs: context.nowMs)))
            effects += mapSpeech(speech.handle(.tick, nowUs: context.nowUs))
            return effects
        }
    }

    // MARK: - Commands

    private mutating func handleCommand(_ envelope: Envelope, context: AudioContext) -> [AudioEffect] {
        let re = envelope.seq
        switch envelope.message {
        case .micOpen(let body):
            if hasAudio && interrupted {
                return [.send(.ack(Ack(ok: false, code: ErrorCode.audioInterrupted)), re: re)]
            }
            return mapMic(microphone.handle(.open(body, re: re, permission: context.micPermission)))

        case .micClose(let body):
            return mapMic(microphone.handle(.close(body, re: re)))

        case .ttsBegin(let body):
            if hasAudio && interrupted {
                return [.send(.error(interruptedError()), re: re)]
            }
            return mapSpeech(speech.handle(.begin(body, re: re), nowUs: context.nowUs))

        case .ttsEnd(let body):
            return mapSpeech(speech.handle(.end(body, re: re), nowUs: context.nowUs))

        case .ttsCancel(let body):
            return mapSpeech(speech.handle(.cancel(body, re: re), nowUs: context.nowUs))

        case .soundPlay(let body):
            return playSound(body, re: re, context: context)

        default:
            return []
        }
    }

    private func playSound(_ body: SoundPlay, re: UInt32, context: AudioContext) -> [AudioEffect] {
        guard hasAudio else {
            let error = ErrorBody(code: ErrorCode.capabilityMissing, message: "no speaker on this phone")
            return [.send(.error(error), re: re)]
        }
        guard sounds.contains(body.id) else {
            return [.send(.error(ErrorBody(code: ErrorCode.unknownSound, message: "unknown sound id")), re: re)]
        }
        if interrupted {
            return [.send(.error(interruptedError()), re: re)]
        }
        let gain = body.gain ?? 1
        switch CommandTiming.decide(atMs: body.at, nowUs: context.nowUs, offsetUs: context.offsetUs) {
        case .now:
            return [.playSound(SoundRequest(id: body.id, gain: gain, startAtPhoneUs: nil))]
        case .at(let phoneUs):
            return [.playSound(SoundRequest(id: body.id, gain: gain, startAtPhoneUs: phoneUs))]
        case .drop:
            return []
        case .reject:
            let error = ErrorBody(code: ErrorCode.invalidField, message: "time is more than 10 s ahead")
            return [.send(.error(error), re: re)]
        }
    }

    // MARK: - Interruptions

    private mutating func handleInterruption(_ kind: AudioInterruption, context: AudioContext) -> [AudioEffect] {
        switch kind {
        case .began:
            interrupted = true
            return interruptEffects(context: context)

        case .ended:
            interrupted = false
            return [.notice(.info, "audio interruption ended; the microphone stays closed until the next mic.open")]

        case .routeChanged(let reason):
            guard reason.endsAudio else { return [] }
            return interruptEffects(context: context)

        case .engineConfigurationChanged, .mediaServicesReset:
            return interruptEffects(context: context)
        }
    }

    /// Ends the microphone session and the utterance, tells the bridge once with `3004`, and
    /// asks the app to drop the engine. Nothing reopens by itself.
    private mutating func interruptEffects(context: AudioContext) -> [AudioEffect] {
        let affected = microphone.isActive || speech.isActive
        var effects = mapMic(microphone.handle(.interrupted))
        effects += mapSpeech(speech.handle(.interrupted, nowUs: context.nowUs))
        if affected {
            effects.append(.send(.error(interruptedError()), re: nil))
        }
        effects.append(.resetEngine)
        return effects
    }

    private func interruptedError() -> ErrorBody {
        ErrorBody(code: ErrorCode.audioInterrupted, message: "audio session interrupted")
    }

    // MARK: - Mapping

    private func mapMic(_ effects: [MicEffect]) -> [AudioEffect] {
        effects.map { effect -> AudioEffect in
            switch effect {
            case .reply(let ack, let re): return .send(.ack(ack), re: re)
            case .requestPermission: return .requestMicPermission
            case .startCapture(let session): return .startCapture(session: session)
            case .stopCapture: return .stopCapture
            case .closed(let session, let reason):
                return .send(.micClosed(MicClosed(session: session, reason: reason)), re: nil)
            }
        }
    }

    private func mapSpeech(_ effects: [UtteranceEffect]) -> [AudioEffect] {
        effects.map { effect -> AudioEffect in
            switch effect {
            case .send(let message, let re): return .send(message, re: re)
            case .prepare(let rate): return .prepareSpeech(sampleRate: rate)
            case .schedule(let samples, let startAt): return .scheduleSpeech(samples: samples, startAtPhoneUs: startAt)
            case .stopPlayback: return .stopSpeech
            case .playout(let report): return .playout(report)
            case .timing(let report): return .speechTiming(report)
            case .notice(let text): return .notice(.warn, text)
            }
        }
    }
}
