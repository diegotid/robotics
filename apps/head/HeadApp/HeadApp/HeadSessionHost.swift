import Foundation
import HeadCore
import HeadFace
import HeadTransport
import os

/// The app side of `SessionHost`: what the phone does when the bridge talks to it.
///
/// Today it draws: `expression.set`, `gaze.set`, `blink` and `mouth.track` go to `FaceModel`,
/// with `at` and `start_at` converted from the common clock to the face's clock. Microphone,
/// speaker, camera and video are not implemented yet (pieces 4 to 6), so `hello` does not
/// advertise them and their commands are refused with the codes of the protocol.
///
/// Threads. The transport calls this class on its serial queue. `FaceModel` is main-thread only,
/// so every model call hops to the main queue; the hop keeps order because the source is serial.
/// `driver` and `offsetUs` are touched only on the transport queue.
nonisolated final class HeadSessionHost: SessionHost, @unchecked Sendable {
    /// The transition into the safe-state expression. The protocol gives none.
    static let safeStateTransitionMs = 300

    private let role: Role
    private let model: FaceModel
    private let status: DeviceStatus
    private let appVersion: String
    private let phoneClockUs: @Sendable () -> Int64
    private let onBridgeConnected: @Sendable () -> Void

    // Transport queue only.
    private weak var driver: SessionDriver?
    private var offsetUs: Int64?

    /// - Parameter model: Must use `PhoneClock` as its clock, so `at` converts to its time with
    ///   the offset alone.
    init(
        role: Role,
        model: FaceModel,
        status: DeviceStatus,
        appVersion: String = DeviceInfo.appVersion,
        phoneClockUs: @escaping @Sendable () -> Int64 = PhoneClock.nowUs,
        onBridgeConnected: @escaping @Sendable () -> Void = {}
    ) {
        self.role = role
        self.model = model
        self.status = status
        self.appVersion = appVersion
        self.phoneClockUs = phoneClockUs
        self.onBridgeConnected = onBridgeConnected
    }

    // MARK: - Session

    func sessionOpened(driver: SessionDriver) {
        self.driver = driver
    }

    func makeHello() -> Hello {
        Hello(
            role: role,
            appVersion: appVersion,
            iosVersion: DeviceInfo.iosVersion,
            model: DeviceInfo.modelName,
            // Only what works today. The camera, microphone and speaker of the eyes phone are
            // added with their pieces.
            capabilities: role == .eyes ? [.displayEyes] : [.displayMouth],
            profileExpires: ProvisioningProfile.embeddedExpiry
        )
    }

    func makeHeartbeat(clockSynced: Bool) -> Heartbeat {
        let snapshot = status.snapshot()
        return Heartbeat(
            batteryLevel: snapshot.batteryLevel,
            batteryState: snapshot.batteryState,
            thermal: snapshot.thermal,
            fps: 0,
            micOpen: false,
            clockSynced: clockSynced,
            video: .off
        )
    }

    func sessionConfigured(_ parameters: SessionParameters) {
        // A new `hello.ack` is a new session: the old offset belongs to the previous bridge.
        offsetUs = nil
        onBridgeConnected()
    }

    func sessionApplied(clock: ClockSet) {
        offsetUs = clock.offsetUs
    }

    /// Microphone, utterance and camera are not running, so only the face has anything to do:
    /// stop the mouth following a voice and show `sleepy` (link failure) or `neutral` (command).
    /// A pending `expression.set` for later is replaced, because it would start at or after now.
    func sessionEnteredSafeState(_ cause: SafeStateCause) {
        if case .linkLost = cause { offsetUs = nil }
        let expression = cause.expression
        onMain { model in
            model.clearMouthTrack()
            model.setExpression(expression, transitionMs: Self.safeStateTransitionMs)
        }
    }

    func sessionLeftSafeState() {
        // The command that follows draws what it asks for; nothing to restore.
    }

    func sessionPeerError(code: Int, message: String) {
        Log.session.warning("bridge reported error \(code): \(message)")
    }

    func sessionReceived(binary frame: BinaryFrame) {
        // No utterance can be open (`tts.begin` is refused), so every frame is outside its window.
    }

    // MARK: - Commands

    func sessionExecute(_ envelope: Envelope) {
        switch envelope.message {
        case .expressionSet(let body):
            schedule(at: body.at, for: envelope) { model, start in model.apply(body, startAt: start) }

        case .gazeSet(let body):
            // The mouth phone ignores gaze and blink (section 4.3).
            guard role == .eyes else { return }
            schedule(at: body.at, for: envelope) { model, start in model.apply(body, startAt: start) }

        case .blink(let body):
            guard role == .eyes else { return }
            schedule(at: body.at, for: envelope) { model, start in model.apply(body, startAt: start) }

        case .mouthTrack(let body):
            // The eyes phone ignores the mouth track.
            guard role == .mouth else { return }
            schedule(at: body.startAt, for: envelope) { model, start in
                model.apply(body, startAt: start ?? model.clock())
            }

        // Not implemented yet: refuse as the protocol says, so the bridge does not wait.
        case .micOpen:
            reply(.ack(Ack(ok: false, code: ErrorCode.capabilityMissing)), to: envelope)
        case .micClose, .ttsCancel:
            reply(.ack(Ack(ok: false, code: ErrorCode.noSuchSession)), to: envelope)
        case .ttsBegin:
            reply(.error(ErrorBody(code: ErrorCode.capabilityMissing, message: "no speaker on this app yet")), to: envelope)
        case .ttsEnd:
            break
        case .soundPlay:
            reply(.error(ErrorBody(code: ErrorCode.unknownSound, message: "no sounds are preloaded")), to: envelope)
        case .videoConfig(let body):
            // Video is already off, so asking for off is fine.
            let ok = body.mode == .off
            reply(.ack(ok ? Ack(ok: true) : Ack(ok: false, code: ErrorCode.capabilityMissing)), to: envelope)
        case .logRequest:
            // No ring buffer yet: an empty dump answers the request.
            reply(.logDump(LogDump(lines: [], dropped: 0)), to: envelope)

        default:
            break  // The state machine already refused or consumed everything else.
        }
    }

    // MARK: - Helpers

    /// Converts `at` with the clock rules of section 4.3 and runs `apply` on the main queue.
    /// `start` is the face's clock (`PhoneClock` seconds); nil means now.
    private func schedule(
        at atMs: Int64?,
        for envelope: Envelope,
        _ apply: @escaping @Sendable (FaceModel, TimeInterval?) -> Void
    ) {
        switch CommandTiming.decide(atMs: atMs, nowUs: phoneClockUs(), offsetUs: offsetUs) {
        case .now:
            onMain { apply($0, nil) }
        case .at(let phoneUs):
            let start = Double(phoneUs) / 1_000_000
            onMain { apply($0, start) }
        case .drop:
            break
        case .reject:
            reply(.error(ErrorBody(code: ErrorCode.invalidField, message: "time is more than 10 s ahead")), to: envelope)
        }
    }

    private func onMain(_ work: @escaping @Sendable (FaceModel) -> Void) {
        DispatchQueue.main.async { [self] in work(model) }
    }

    private func reply(_ message: Message, to envelope: Envelope) {
        driver?.send(message, re: envelope.seq)
    }
}

/// Logging without personal data or identifiers.
nonisolated enum Log {
    static let session = Logger(subsystem: "es.com.diegorivera.robotics.HeadApp", category: "session")
}
