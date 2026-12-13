import Foundation

/// Parameters negotiated in `hello.ack`, with the protocol defaults for absent fields.
public struct SessionParameters: Sendable, Equatable {
    public var micMaxMs: Int
    public var heartbeatMs: Int
    public var linkTimeoutMs: Int

    public init(micMaxMs: Int, heartbeatMs: Int, linkTimeoutMs: Int) {
        self.micMaxMs = micMaxMs
        self.heartbeatMs = heartbeatMs
        self.linkTimeoutMs = linkTimeoutMs
    }

    public static let defaults = SessionParameters(micMaxMs: 15_000, heartbeatMs: 1_000, linkTimeoutMs: 3_000)

    public init(ack: HelloAck) {
        let base = SessionParameters.defaults
        self.init(
            micMaxMs: ack.micMaxMs ?? base.micMaxMs,
            heartbeatMs: ack.heartbeatMs ?? base.heartbeatMs,
            linkTimeoutMs: ack.linkTimeoutMs ?? base.linkTimeoutMs
        )
    }
}

/// Why the app is in its safe state. The safe state itself is the same in every case:
/// microphone closed, active utterance cancelled, camera stopped, video off. Only the
/// expression differs.
public enum SafeStateCause: Sendable, Equatable {
    /// The bridge sent `safe_state`.
    case bridgeCommand(reason: String)
    /// Nothing arrived from the bridge for `link_timeout_ms`.
    case linkTimeout
    /// The connection closed.
    case linkLost

    /// `neutral` after a command, `sleepy` when the link failed.
    public var expression: Expression {
        switch self {
        case .bridgeCommand: return .neutral
        case .linkTimeout, .linkLost: return .sleepy
        }
    }
}

public enum SessionState: Sendable, Equatable {
    /// No bridge connected. The app keeps accepting connections.
    case disconnected
    /// Connected, `hello` sent, waiting for `hello.ack`.
    case awaitingHelloAck
    /// `hello.ack` received, waiting for the first `clock.set`.
    case clockSync
    /// Clock synchronized, heartbeat running.
    case normal
    /// Safe state. It ends when the next command arrives.
    case safeState(SafeStateCause)
}

public enum SessionEvent: Sendable, Equatable {
    /// The transport accepted a bridge. `nowMs` is any monotonic phone clock in milliseconds;
    /// only differences between `nowMs` values matter.
    case connected(nowMs: Int64)
    case disconnected
    case received(Envelope, nowMs: Int64)
    /// Call at least every 100 ms while connected so that the link timeout is detected.
    case tick(nowMs: Int64)
    /// Something arrived from the bridge that is not a text message (a binary frame, or a
    /// text frame that could not be decoded). It keeps the link alive: a long TTS utterance
    /// is only binary frames and must not trigger the link timeout.
    case activity(nowMs: Int64)
}

/// What the app layer has to do. The machine performs no I/O and reads no clock.
public enum SessionEffect: Sendable, Equatable {
    /// Build and send `hello` (the app knows its role, model and capabilities).
    case sendHello
    /// Apply the negotiated parameters (microphone limit, heartbeat period).
    case configure(SessionParameters)
    /// Answer a ping with a pong that carries the phone timestamps `t1_us` and `t2_us`.
    /// The pong must set `re` to `re`.
    case answerClockPing(t0: Int64, re: UInt32)
    /// Store the offset and from now on convert capture times to the common clock.
    case applyClock(ClockSet)
    case startHeartbeat(intervalMs: Int)
    case stopHeartbeat
    /// Close the microphone, cancel the utterance, stop the camera, set video off and show
    /// `cause.expression`. Local sounds keep working.
    case enterSafeState(SafeStateCause)
    /// A command ended the safe state; the following `execute` runs normally.
    case leaveSafeState
    /// Send a reply. `re` is the `seq` of the message being answered.
    case send(Message, re: UInt32?)
    /// Run a command from the bridge. The envelope carries `seq` for the reply (`ack`).
    case execute(Envelope)
    /// The bridge reported an error. Log it; never answer an `error` with an `error`.
    case peerError(code: Int, message: String)
    /// Close the WebSocket with this code.
    case close(code: Int, reason: String)
}

/// Session logic of the app side of the link: `hello`, `hello.ack`, clock sync, normal
/// operation and the safe state (`head-protocol.md`, section 6).
///
/// Interpretation decisions are listed in `apps/head/conformance/README.md`.
public struct SessionStateMachine: Sendable {
    public let supportedProtocols: [Int]
    public private(set) var parameters: SessionParameters = .defaults
    /// Role confirmed by `hello.ack`.
    public private(set) var confirmedRole: Role?

    private var connected = false
    private var helloAcked = false
    private var clockSynced = false
    private var safeCause: SafeStateCause?
    private var lastReceivedMs: Int64 = 0
    private var linkTimedOut = false

    public init(supportedProtocols: [Int] = [1]) {
        self.supportedProtocols = supportedProtocols
    }

    public var state: SessionState {
        if !connected { return .disconnected }
        if let cause = safeCause { return .safeState(cause) }
        if !helloAcked { return .awaitingHelloAck }
        if !clockSynced { return .clockSync }
        return .normal
    }

    /// True once the first `clock.set` arrived. Timed commands (`at`) may be scheduled only
    /// then; before it they run on reception.
    public var isClockSynced: Bool {
        connected && clockSynced
    }

    public mutating func handle(_ event: SessionEvent) -> [SessionEffect] {
        switch event {
        case .connected(let nowMs):
            connected = true
            helloAcked = false
            clockSynced = false
            safeCause = nil
            linkTimedOut = false
            lastReceivedMs = nowMs
            parameters = .defaults
            confirmedRole = nil
            return [.sendHello]

        case .disconnected:
            guard connected else { return [] }
            connected = false
            helloAcked = false
            clockSynced = false
            safeCause = nil
            linkTimedOut = false
            return [.stopHeartbeat, .enterSafeState(.linkLost)]

        case .tick(let nowMs):
            guard connected, !linkTimedOut else { return [] }
            guard nowMs - lastReceivedMs >= Int64(parameters.linkTimeoutMs) else { return [] }
            linkTimedOut = true
            safeCause = .linkTimeout
            return [.enterSafeState(.linkTimeout)]

        case .activity(let nowMs):
            guard connected else { return [] }
            lastReceivedMs = nowMs
            linkTimedOut = false
            return []

        case .received(let envelope, let nowMs):
            guard connected else { return [] }
            lastReceivedMs = nowMs
            linkTimedOut = false
            return handleMessage(envelope)
        }
    }

    // MARK: - Messages

    private mutating func handleMessage(_ envelope: Envelope) -> [SessionEffect] {
        switch envelope.message {
        case .helloAck(let ack):
            guard !helloAcked else { return [] }
            guard supportedProtocols.contains(ack.proto) else {
                return [.close(code: ErrorCode.closeNoCommonVersion, reason: "no common protocol version")]
            }
            helloAcked = true
            confirmedRole = ack.role
            parameters = SessionParameters(ack: ack)
            return [.configure(parameters)]

        case .error(let body):
            return [.peerError(code: body.code, message: body.message)]

        case .clockPing(let ping):
            guard helloAcked else { return [] }
            return [.answerClockPing(t0: ping.t0, re: envelope.seq)]

        case .clockSet(let set):
            guard helloAcked else { return [] }
            var effects: [SessionEffect] = [.applyClock(set)]
            if !clockSynced {
                clockSynced = true
                effects.append(.startHeartbeat(intervalMs: parameters.heartbeatMs))
            }
            return effects

        case .safeState(let body):
            guard helloAcked else { return [] }
            let cause = SafeStateCause.bridgeCommand(reason: body.reason)
            safeCause = cause
            return [
                .enterSafeState(cause),
                .send(.ack(Ack(ok: true)), re: envelope.seq),
            ]

        case .expressionSet, .gazeSet, .blink, .mouthTrack, .micOpen, .soundPlay, .ttsBegin, .videoConfig:
            // Commands: they end the safe state.
            guard helloAcked else { return [] }
            var effects: [SessionEffect] = []
            if safeCause != nil {
                safeCause = nil
                effects.append(.leaveSafeState)
            }
            effects.append(.execute(envelope))
            return effects

        case .micClose, .ttsEnd, .ttsCancel, .logRequest:
            // Teardown and inspection messages are harmless in the safe state: they do not end it.
            guard helloAcked else { return [] }
            return [.execute(envelope)]

        case .hello, .heartbeat, .ack, .clockPong, .micClosed, .ttsPlayout, .faces, .log, .logDump:
            // These travel from the app to the bridge, never the other way.
            let body = ErrorBody(
                code: ErrorCode.unknownType,
                message: "unexpected message type for this direction"
            )
            return [.send(.error(body), re: envelope.seq)]
        }
    }
}
