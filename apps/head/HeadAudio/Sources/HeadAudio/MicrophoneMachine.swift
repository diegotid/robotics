import Foundation
import HeadCore

/// State of the microphone permission as the system reports it. The app maps
/// `AVAudioSession.RecordPermission` to this; the machines never touch the system.
public enum MicPermission: Sendable, Equatable {
    case notDetermined
    case authorized
    case denied
    case restricted
}

/// Why the microphone could not start or stopped by itself while open.
public enum MicFailure: Error, Sendable, Equatable {
    /// The audio session or the engine could not start, or stopped. Code `3004`.
    case sessionFailed
    /// The person did not allow the microphone. Code `3002`.
    case permissionDenied

    public var code: Int {
        switch self {
        case .sessionFailed: return ErrorCode.audioInterrupted
        case .permissionDenied: return ErrorCode.permissionDenied
        }
    }

    public var message: String {
        switch self {
        case .sessionFailed: return "audio session could not run"
        case .permissionDenied: return "microphone permission denied"
        }
    }
}

public enum MicEvent: Sendable, Equatable {
    /// A `mic.open` arrived. `re` is its `seq` and `permission` the state of the permission now.
    case open(MicOpen, re: UInt32, permission: MicPermission)
    case close(MicClose, re: UInt32)
    /// The person answered the system prompt.
    case permissionResult(granted: Bool)
    /// The capture is running. The `max_ms` timer starts here, not when `mic.open` arrived.
    case captureStarted(nowMs: Int64)
    case captureFailed(MicFailure)
    case tick(nowMs: Int64)
    /// A system interruption or a change of route or configuration.
    case interrupted
    case safeState(SafeStateCause)
}

public enum MicEffect: Sendable, Equatable {
    /// Answer a `mic.open` or `mic.close` with an `ack` (`re` is the `seq` of that command).
    case reply(Ack, re: UInt32)
    /// Show the system permission prompt. The only place where it can come from.
    case requestPermission
    case startCapture(session: UInt32)
    /// Stop the capture and drop the framer. Also valid when nothing is running.
    case stopCapture
    /// Send `mic.closed`. When the link is already down the send simply fails.
    case closed(session: UInt32, reason: MicCloseReason)
}

/// One microphone session at a time, closed at start-up, closed by itself on `max_ms`, on the safe
/// state, on the loss of the link and on a system interruption.
///
/// Pure events and effects, like `SessionStateMachine`: no clock, no I/O.
public struct MicrophoneMachine: Sendable {
    public enum Phase: Sendable, Equatable {
        case closed
        case awaitingPermission(session: UInt32, maxMs: Int, re: UInt32)
        case starting(session: UInt32, maxMs: Int, re: UInt32)
        case open(session: UInt32, deadlineMs: Int64)
    }

    public let hasMicrophone: Bool
    public private(set) var phase: Phase = .closed
    /// `mic_max_ms` of `hello.ack`. The effective limit of a session is the smaller of this and the
    /// `max_ms` of its `mic.open`.
    public private(set) var micMaxMs: Int = SessionParameters.defaults.micMaxMs

    /// - Parameter hasMicrophone: False on the mouth phone, whose microphone is disabled by design.
    public init(hasMicrophone: Bool) {
        self.hasMicrophone = hasMicrophone
    }

    public mutating func configure(micMaxMs: Int) {
        self.micMaxMs = min(max(micMaxMs, 1000), 30_000)
    }

    /// True only while a session is open and frames may flow. It is what `heartbeat.mic_open`
    /// reports.
    public var isOpen: Bool {
        if case .open = phase { return true }
        return false
    }

    /// True from `mic.open` until the session ends, including the wait for the permission prompt.
    public var isActive: Bool { phase != .closed }

    public var openSession: UInt32? {
        if case .open(let session, _) = phase { return session }
        return nil
    }

    /// The last check before a frame leaves the phone: the session is open, it is the right one and
    /// its deadline has not passed. It protects against a late timer, so no frame ever leaves after
    /// `max_ms`.
    public func acceptsFrames(session: UInt32, nowMs: Int64) -> Bool {
        if case .open(let open, let deadlineMs) = phase {
            return open == session && nowMs < deadlineMs
        }
        return false
    }

    public mutating func handle(_ event: MicEvent) -> [MicEffect] {
        switch event {
        case .open(let body, let re, let permission):
            return handleOpen(body, re: re, permission: permission)

        case .close(let body, let re):
            return handleClose(body, re: re)

        case .permissionResult(let granted):
            guard case .awaitingPermission(let session, let maxMs, let re) = phase else { return [] }
            if granted {
                phase = .starting(session: session, maxMs: maxMs, re: re)
                return [.startCapture(session: session)]
            }
            phase = .closed
            return [.reply(Ack(ok: false, code: ErrorCode.permissionDenied), re: re)]

        case .captureStarted(let nowMs):
            guard case .starting(let session, let maxMs, let re) = phase else { return [] }
            phase = .open(session: session, deadlineMs: nowMs + Int64(maxMs))
            return [.reply(Ack(ok: true), re: re)]

        case .captureFailed(let failure):
            switch phase {
            case .closed:
                return []
            case .awaitingPermission(_, _, let re), .starting(_, _, let re):
                phase = .closed
                return [.reply(Ack(ok: false, code: failure.code), re: re), .stopCapture]
            case .open(let session, _):
                phase = .closed
                return [.stopCapture, .closed(session: session, reason: .interrupted)]
            }

        case .tick(let nowMs):
            guard case .open(let session, let deadlineMs) = phase, nowMs >= deadlineMs else { return [] }
            phase = .closed
            return [.stopCapture, .closed(session: session, reason: .timeout)]

        case .interrupted:
            return end(reason: .interrupted)

        case .safeState(let cause):
            switch cause {
            case .bridgeCommand: return end(reason: .safeState)
            case .linkTimeout, .linkLost: return end(reason: .linkLost)
            }
        }
    }

    // MARK: - Helpers

    private mutating func handleOpen(_ body: MicOpen, re: UInt32, permission: MicPermission) -> [MicEffect] {
        guard hasMicrophone else {
            return [.reply(Ack(ok: false, code: ErrorCode.capabilityMissing), re: re)]
        }
        guard phase == .closed else {
            return [.reply(Ack(ok: false, code: ErrorCode.micAlreadyOpen), re: re)]
        }
        let maxMs = min(body.maxMs, micMaxMs)
        switch permission {
        case .denied, .restricted:
            return [.reply(Ack(ok: false, code: ErrorCode.permissionDenied), re: re)]
        case .authorized:
            phase = .starting(session: body.session, maxMs: maxMs, re: re)
            return [.startCapture(session: body.session)]
        case .notDetermined:
            phase = .awaitingPermission(session: body.session, maxMs: maxMs, re: re)
            return [.requestPermission]
        }
    }

    private mutating func handleClose(_ body: MicClose, re: UInt32) -> [MicEffect] {
        let noSuchSession: [MicEffect] = [.reply(Ack(ok: false, code: ErrorCode.noSuchSession), re: re)]
        switch phase {
        case .closed:
            return noSuchSession

        case .awaitingPermission(let session, _, let openRe), .starting(let session, _, let openRe):
            guard session == body.session else { return noSuchSession }
            // Closed before it opened: the `mic.open` was never granted, so it is answered with
            // `2002` and no `mic.closed` follows.
            phase = .closed
            return [
                .stopCapture,
                .reply(Ack(ok: false, code: ErrorCode.noSuchSession), re: openRe),
                .reply(Ack(ok: true), re: re),
            ]

        case .open(let session, _):
            guard session == body.session else { return noSuchSession }
            phase = .closed
            return [.stopCapture, .reply(Ack(ok: true), re: re), .closed(session: session, reason: .requested)]
        }
    }

    /// Ends whatever is running or pending for a reason that is not a request of the bridge.
    private mutating func end(reason: MicCloseReason) -> [MicEffect] {
        switch phase {
        case .closed:
            return []
        case .awaitingPermission(_, _, let re), .starting(_, _, let re):
            phase = .closed
            return [.reply(Ack(ok: false, code: ErrorCode.audioInterrupted), re: re), .stopCapture]
        case .open(let session, _):
            phase = .closed
            return [.stopCapture, .closed(session: session, reason: reason)]
        }
    }
}
