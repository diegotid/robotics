import Foundation

/// The 26 message types of protocol v1 (`type` field of the envelope).
public enum MessageType: String, Sendable, CaseIterable {
    case ack
    case blink
    case clockPing = "clock.ping"
    case clockPong = "clock.pong"
    case clockSet = "clock.set"
    case error
    case expressionSet = "expression.set"
    case faces
    case gazeSet = "gaze.set"
    case heartbeat
    case hello
    case helloAck = "hello.ack"
    case log
    case logDump = "log.dump"
    case logRequest = "log.request"
    case micClose = "mic.close"
    case micClosed = "mic.closed"
    case micOpen = "mic.open"
    case mouthTrack = "mouth.track"
    case safeState = "safe_state"
    case soundPlay = "sound.play"
    case ttsBegin = "tts.begin"
    case ttsCancel = "tts.cancel"
    case ttsEnd = "tts.end"
    case ttsPlayout = "tts.playout"
    case videoConfig = "video.config"

    /// Types that `head_bridge` sends and the app receives (`x-direction.bridge` in the schema).
    /// `error` travels in both directions and is listed in `appToBridge` too.
    public static let bridgeToApp: Set<MessageType> = [
        .helloAck, .safeState, .error, .clockPing, .clockSet, .expressionSet, .gazeSet, .blink,
        .mouthTrack, .micOpen, .micClose, .soundPlay, .ttsBegin, .ttsEnd, .ttsCancel,
        .videoConfig, .logRequest,
    ]

    /// Types that the app sends and the bridge receives (`x-direction.app` in the schema).
    public static let appToBridge: Set<MessageType> = [
        .hello, .heartbeat, .ack, .error, .clockPong, .micClosed, .ttsPlayout, .faces, .log,
        .logDump,
    ]
}

/// A decoded message body, tagged by type.
public enum Message: Sendable, Equatable {
    case ack(Ack)
    case blink(Blink)
    case clockPing(ClockPing)
    case clockPong(ClockPong)
    case clockSet(ClockSet)
    case error(ErrorBody)
    case expressionSet(ExpressionSet)
    case faces(FacesReport)
    case gazeSet(GazeSet)
    case heartbeat(Heartbeat)
    case hello(Hello)
    case helloAck(HelloAck)
    case log(LogEntry)
    case logDump(LogDump)
    case logRequest(LogRequest)
    case micClose(MicClose)
    case micClosed(MicClosed)
    case micOpen(MicOpen)
    case mouthTrack(MouthTrack)
    case safeState(SafeState)
    case soundPlay(SoundPlay)
    case ttsBegin(TtsBegin)
    case ttsCancel(TtsCancel)
    case ttsEnd(TtsEnd)
    case ttsPlayout(TtsPlayout)
    case videoConfig(VideoConfig)

    public var type: MessageType {
        switch self {
        case .ack: return .ack
        case .blink: return .blink
        case .clockPing: return .clockPing
        case .clockPong: return .clockPong
        case .clockSet: return .clockSet
        case .error: return .error
        case .expressionSet: return .expressionSet
        case .faces: return .faces
        case .gazeSet: return .gazeSet
        case .heartbeat: return .heartbeat
        case .hello: return .hello
        case .helloAck: return .helloAck
        case .log: return .log
        case .logDump: return .logDump
        case .logRequest: return .logRequest
        case .micClose: return .micClose
        case .micClosed: return .micClosed
        case .micOpen: return .micOpen
        case .mouthTrack: return .mouthTrack
        case .safeState: return .safeState
        case .soundPlay: return .soundPlay
        case .ttsBegin: return .ttsBegin
        case .ttsCancel: return .ttsCancel
        case .ttsEnd: return .ttsEnd
        case .ttsPlayout: return .ttsPlayout
        case .videoConfig: return .videoConfig
        }
    }

    public var body: any MessageBody {
        switch self {
        case .ack(let b): return b
        case .blink(let b): return b
        case .clockPing(let b): return b
        case .clockPong(let b): return b
        case .clockSet(let b): return b
        case .error(let b): return b
        case .expressionSet(let b): return b
        case .faces(let b): return b
        case .gazeSet(let b): return b
        case .heartbeat(let b): return b
        case .hello(let b): return b
        case .helloAck(let b): return b
        case .log(let b): return b
        case .logDump(let b): return b
        case .logRequest(let b): return b
        case .micClose(let b): return b
        case .micClosed(let b): return b
        case .micOpen(let b): return b
        case .mouthTrack(let b): return b
        case .safeState(let b): return b
        case .soundPlay(let b): return b
        case .ttsBegin(let b): return b
        case .ttsCancel(let b): return b
        case .ttsEnd(let b): return b
        case .ttsPlayout(let b): return b
        case .videoConfig(let b): return b
        }
    }

    /// Checks the body against the schema constraints.
    public func validate() throws {
        try body.validate()
    }

    /// True when the type must carry `re` (the schema requires it for these three).
    public var requiresRe: Bool {
        switch self {
        case .ack, .clockPong, .logDump: return true
        default: return false
        }
    }
}
