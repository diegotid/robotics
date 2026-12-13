import Foundation
import HeadCore

/// Where the driver writes. The network layer implements it.
public protocol SessionOutput: AnyObject {
    func sendText(_ data: Data)
    func sendBinary(_ data: Data)
    /// Close the WebSocket with `code` (4000 to 4999 for protocol close codes).
    func close(code: Int, reason: String)
}

/// What the app does when the session asks for it. Every method runs on the serial queue of the
/// transport; implementations that touch UIKit or AVFoundation hop to their own queue.
public protocol SessionHost: AnyObject, Sendable {
    /// A bridge connected and the driver of this session is ready, before `makeHello`. Keep it
    /// (weakly) to reply to commands; use it only on the transport queue. A new connection
    /// gets a new driver. The default does nothing.
    func sessionOpened(driver: SessionDriver)
    /// Describes the phone for `hello`. Never put device identifiers in it.
    func makeHello() -> Hello
    /// Snapshot for the periodic heartbeat. `clockSynced` is set by the session.
    func makeHeartbeat(clockSynced: Bool) -> Heartbeat
    func sessionConfigured(_ parameters: SessionParameters)
    func sessionApplied(clock: ClockSet)
    /// Close the microphone, cancel the utterance, stop the camera, video off, show the cause's
    /// expression. Local sounds keep working.
    func sessionEnteredSafeState(_ cause: SafeStateCause)
    func sessionLeftSafeState()
    /// Run a command. Reply with `SessionDriver.send(.ack(...), re: envelope.seq)`.
    func sessionExecute(_ envelope: Envelope)
    func sessionPeerError(code: Int, message: String)
    /// A valid binary frame from the bridge (TTS audio).
    func sessionReceived(binary frame: BinaryFrame)
}

extension SessionHost {
    public func sessionOpened(driver: SessionDriver) {}
}

/// Executes the effects of `SessionStateMachine` against a socket and a host.
///
/// The driver owns no timer and no thread: the owner calls `tick()` at least every 100 ms and
/// calls every other method from one serial queue. The phone clock is injected, so tests run
/// without waiting.
public final class SessionDriver {
    private var machine: SessionStateMachine
    private weak var output: SessionOutput?
    private let host: SessionHost
    private let phoneClockUs: @Sendable () -> Int64

    private var sequence = SequenceCounter()
    private var offsetUs: Int64?
    private var heartbeatIntervalMs: Int64?
    private var lastHeartbeatMs: Int64 = 0
    private var open = false

    /// Messages that `send` could not encode. It stays 0 unless the host builds an invalid body.
    public private(set) var encodingFailures = 0

    /// - Parameter phoneClockUs: Monotonic phone clock in microseconds. It is the clock that
    ///   `clock.pong` reports and that `clock.set` converts to the common clock.
    public init(
        output: SessionOutput,
        host: SessionHost,
        phoneClockUs: @escaping @Sendable () -> Int64,
        supportedProtocols: [Int] = [1]
    ) {
        self.output = output
        self.host = host
        self.phoneClockUs = phoneClockUs
        self.machine = SessionStateMachine(supportedProtocols: supportedProtocols)
    }

    public var state: SessionState { machine.state }
    public var parameters: SessionParameters { machine.parameters }

    /// Common-clock milliseconds now, or nil before the first `clock.set`.
    public var commonNowMs: Int64? {
        guard let offsetUs else { return nil }
        return max(0, (phoneClockUs() + offsetUs) / 1000)
    }

    // MARK: - Connection life cycle

    /// The socket is ready. Sends `hello`.
    public func connectionOpened() {
        sequence = SequenceCounter()
        offsetUs = nil
        heartbeatIntervalMs = nil
        lastHeartbeatMs = 0
        open = true
        host.sessionOpened(driver: self)
        run(.connected(nowMs: nowMs()))
    }

    /// The socket closed or failed. Enters the safe state with the link-lost cause.
    public func connectionClosed() {
        guard open else { return }
        open = false
        run(.disconnected)
        offsetUs = nil
        heartbeatIntervalMs = nil
    }

    // MARK: - Incoming

    public func receive(text data: Data) {
        guard open else { return }
        let receivedUs = phoneClockUs()
        let nowMs = receivedUs / 1000
        do {
            let envelope = try HeadCodec.decode(data)
            run(.received(envelope, nowMs: nowMs), receivedUs: receivedUs)
        } catch let error as ProtocolError {
            // Something arrived, so the link is alive even if the message is unusable.
            run(.activity(nowMs: nowMs))
            sendError(error)
        } catch {
            run(.activity(nowMs: nowMs))
            sendError(ProtocolError(code: ErrorCode.malformed, message: "malformed message"))
        }
    }

    public func receive(binary data: Data) {
        guard open else { return }
        run(.activity(nowMs: nowMs()))
        do {
            let frame = try BinaryFrame.decode(data)
            guard frame.header.kind == .ttsPCM else {
                sendError(
                    ProtocolError(
                        code: ErrorCode.unknownType,
                        message: "binary kind \(frame.header.kind.rawValue) is not accepted from the bridge"
                    )
                )
                return
            }
            host.sessionReceived(binary: frame)
        } catch let error as ProtocolError {
            sendError(error)
        } catch {
            sendError(ProtocolError(code: ErrorCode.invalidField, message: "malformed binary frame"))
        }
    }

    /// Call at least every 100 ms while connected.
    public func tick() {
        guard open else { return }
        let now = nowMs()
        run(.tick(nowMs: now))
        if let interval = heartbeatIntervalMs, now - lastHeartbeatMs >= interval {
            sendHeartbeat(nowMs: now)
        }
    }

    // MARK: - Outgoing

    /// Sends a message with the next `seq`. `t` is filled in once the clock is synchronized.
    /// Returns false when the socket is closed or the body does not validate.
    @discardableResult
    public func send(_ message: Message, re: UInt32? = nil) -> Bool {
        guard open, let output else { return false }
        let envelope = Envelope(seq: sequence.next(), t: commonNowMs, re: re, message: message)
        do {
            output.sendText(try HeadCodec.encode(envelope))
            return true
        } catch {
            encodingFailures += 1
            return false
        }
    }

    /// Sends a binary frame (microphone audio, snapshots).
    @discardableResult
    public func send(binary frame: BinaryFrame) -> Bool {
        guard open, let output else { return false }
        do {
            output.sendBinary(try frame.encoded())
            return true
        } catch {
            encodingFailures += 1
            return false
        }
    }

    // MARK: - Effects

    private func nowMs() -> Int64 {
        phoneClockUs() / 1000
    }

    private func run(_ event: SessionEvent, receivedUs: Int64? = nil) {
        for effect in machine.handle(event) {
            apply(effect, receivedUs: receivedUs)
        }
    }

    private func apply(_ effect: SessionEffect, receivedUs: Int64?) {
        switch effect {
        case .sendHello:
            send(.hello(host.makeHello()))

        case .configure(let parameters):
            host.sessionConfigured(parameters)

        case .answerClockPing(let t0, let re):
            let t1 = max(0, receivedUs ?? phoneClockUs())
            let t2 = max(t1, phoneClockUs())
            send(.clockPong(ClockPong(t0: t0, t1Us: t1, t2Us: t2)), re: re)

        case .applyClock(let set):
            offsetUs = set.offsetUs
            host.sessionApplied(clock: set)

        case .startHeartbeat(let intervalMs):
            heartbeatIntervalMs = Int64(intervalMs)
            sendHeartbeat(nowMs: nowMs())

        case .stopHeartbeat:
            heartbeatIntervalMs = nil

        case .enterSafeState(let cause):
            host.sessionEnteredSafeState(cause)

        case .leaveSafeState:
            host.sessionLeftSafeState()

        case .send(let message, let re):
            send(message, re: re)

        case .execute(let envelope):
            host.sessionExecute(envelope)

        case .peerError(let code, let message):
            host.sessionPeerError(code: code, message: message)

        case .close(let code, let reason):
            output?.close(code: code, reason: reason)
        }
    }

    private func sendHeartbeat(nowMs: Int64) {
        lastHeartbeatMs = nowMs
        send(.heartbeat(host.makeHeartbeat(clockSynced: machine.isClockSynced)))
    }

    private func sendError(_ error: ProtocolError) {
        // `error.message` is limited to 256 code points by the schema.
        let message = String(String.UnicodeScalarView(error.message.unicodeScalars.prefix(256)))
        send(.error(ErrorBody(code: error.code, message: message)))
    }
}
