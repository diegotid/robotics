import Foundation
import HeadCore
import HeadFace
import HeadTransport

/// The app side of `SessionHost`: what the phone does when the bridge talks to it.
///
/// Today it draws: `expression.set`, `gaze.set`, `blink` and `mouth.track` go to `FaceModel`,
/// with `at` and `start_at` converted from the common clock to the face's clock. The camera and
/// face detection (piece 5) are in `PerceptionController`: `video.config` goes to it and `hello`
/// advertises what it reports. The microphone, the voice and the local sounds (piece 6) are in
/// `AudioController`: the audio commands and the TTS binary frames go to it, and `hello`
/// advertises `mic` and `speaker` on the eyes phone only. Without an `AudioController` the audio
/// commands are refused with the codes of the protocol.
///
/// Heartbeat, safe state and log (piece 4). The heartbeat reads battery and thermal state from
/// `DeviceStatus` and the camera and microphone from `mediaStatus` (the real capture rate of
/// the camera and whether a microphone session is open). In the safe state the host first calls
/// every `SafeStateResponder` (the camera stops there; the microphone and the utterance too),
/// then stops the mouth track and shows the cause's expression. Local sounds are not touched.
/// Every notable event goes to `AppLog`;
/// `log.request` is answered from its ring, and lines at `warn` or above are also sent live as
/// `log`, at most `liveLogLimit` per heartbeat. That shortcut avoids a second timer: the
/// heartbeat already runs on the transport queue, the only place where the driver may be used.
///
/// Threads. The transport calls this class on its serial queue. `FaceModel` is main-thread only,
/// so every model call hops to the main queue; the hop keeps order because the source is serial.
/// `driver` and `offsetUs` are touched only on the transport queue.
nonisolated final class HeadSessionHost: SessionHost, @unchecked Sendable {
    /// The transition into the safe-state expression. The protocol gives none.
    static let safeStateTransitionMs = 300
    /// Most live `log` messages per heartbeat; the rest wait in the ring for `log.request`.
    static let liveLogLimit = 10

    private let role: Role
    private let model: FaceModel
    private let status: DeviceStatus
    private let appVersion: String
    private let phoneClockUs: @Sendable () -> Int64
    private let onBridgeConnected: @Sendable () -> Void
    private let ring: LogRing
    private let mediaStatus: @Sendable () -> MediaStatus
    private let responders: [SafeStateResponder]
    private let perception: PerceptionController?
    private let audio: AudioController?

    // Transport queue only.
    private weak var driver: SessionDriver?
    private var offsetUs: Int64?

    /// - Parameters:
    ///   - model: Must use `PhoneClock` as its clock, so `at` converts to its time with the
    ///     offset alone.
    ///   - perception: The camera and face detection. It answers `video.config` and adds its
    ///     capabilities to `hello`. Pass it also in `responders` (it stops the camera in the safe
    ///     state) and through `mediaStatus` (the capture rate of the heartbeat).
    ///   - audio: The microphone, the voice and the local sounds. It answers the audio commands and
    ///     adds `mic` and `speaker` to `hello` on the eyes phone. Pass it also in `responders` (it
    ///     closes the microphone and cancels the utterance in the safe state) and through
    ///     `mediaStatus` (the `mic_open` of the heartbeat).
    init(
        role: Role,
        model: FaceModel,
        status: DeviceStatus,
        appVersion: String = DeviceInfo.appVersion,
        phoneClockUs: @escaping @Sendable () -> Int64 = PhoneClock.nowUs,
        ring: LogRing = AppLog.ring,
        mediaStatus: @escaping @Sendable () -> MediaStatus = { .idle },
        responders: [SafeStateResponder] = [],
        perception: PerceptionController? = nil,
        audio: AudioController? = nil,
        onBridgeConnected: @escaping @Sendable () -> Void = {}
    ) {
        self.role = role
        self.model = model
        self.status = status
        self.appVersion = appVersion
        self.phoneClockUs = phoneClockUs
        self.onBridgeConnected = onBridgeConnected
        self.ring = ring
        self.mediaStatus = mediaStatus
        self.responders = responders
        self.perception = perception
        self.audio = audio
    }

    // MARK: - Session

    func sessionOpened(driver: SessionDriver) {
        self.driver = driver
        perception?.sessionOpened(driver: driver)
        audio?.sessionOpened(driver: driver)
        // A new connection does not replay old lines live; `log.request` can ask for them.
        ring.skipLive()
        AppLog.info("session", "bridge connected, role \(role.rawValue)")
    }

    func makeHello() -> Hello {
        // Only what works today. The camera is declared only if the phone has one, and
        // `faces.isp` only once this phone confirmed it. `mic` and `speaker` only on the eyes
        // phone: the lower phone has its microphone and speaker disabled by design.
        var capabilities: [Capability] = role == .eyes ? [.displayEyes] : [.displayMouth]
        capabilities += perception?.capabilities ?? []
        capabilities += audio?.capabilities ?? []
        return Hello(
            role: role,
            appVersion: appVersion,
            iosVersion: DeviceInfo.iosVersion,
            model: DeviceInfo.modelName,
            capabilities: capabilities,
            profileExpires: ProvisioningProfile.embeddedExpiry
        )
    }

    func makeHeartbeat(clockSynced: Bool) -> Heartbeat {
        forwardLiveLogs()
        let snapshot = status.snapshot()
        let media = mediaStatus()
        return Heartbeat(
            batteryLevel: snapshot.batteryLevel,
            batteryState: snapshot.batteryState,
            thermal: snapshot.thermal,
            fps: media.fps,
            micOpen: media.micOpen,
            clockSynced: clockSynced,
            video: media.video
        )
    }

    func sessionConfigured(_ parameters: SessionParameters) {
        // A new `hello.ack` is a new session: the old offset belongs to the previous bridge.
        offsetUs = nil
        perception?.setClockOffset(nil)
        audio?.setClock(offsetUs: nil, errorMs: nil)
        audio?.configure(parameters)
        AppLog.info("session", "hello.ack: heartbeat \(parameters.heartbeatMs) ms, link timeout \(parameters.linkTimeoutMs) ms, mic limit \(parameters.micMaxMs) ms")
        onBridgeConnected()
    }

    func sessionApplied(clock: ClockSet) {
        offsetUs = clock.offsetUs
        perception?.setClockOffset(clock.offsetUs)
        audio?.setClock(offsetUs: clock.offsetUs, errorMs: clock.errorMs)
        AppLog.debug("clock", "clock.set rtt \(clock.rttMs) ms, error \(clock.errorMs) ms")
    }

    /// The camera, the microphone and the utterance stop (through their responders), then the
    /// face: stop the mouth following a voice and show `sleepy` (link failure) or `neutral`
    /// (command). Local sounds keep working. A pending `expression.set` for later is replaced,
    /// because it would start at or after now.
    func sessionEnteredSafeState(_ cause: SafeStateCause) {
        if case .linkLost = cause {
            offsetUs = nil
            perception?.setClockOffset(nil)
            // The audio controller keeps its own copy of the offset until the next `hello.ack`:
            // the final `tts.playout` of a cancelled utterance still converts its times with it.
        }
        switch cause {
        case .bridgeCommand(let reason): AppLog.info("safe", "safe_state command: \(reason)")
        case .linkTimeout: AppLog.warn("safe", "link timeout, showing sleepy")
        case .linkLost: AppLog.warn("safe", "connection closed, showing sleepy")
        }
        // Camera, microphone and utterance first (the responders); then the face.
        for responder in responders { responder.closeForSafeState(cause) }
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
        AppLog.warn("session", "bridge reported error \(code): \(message)")
    }

    func sessionReceived(binary frame: BinaryFrame) {
        // The audio controller checks the window of the frame. Without one (no audio on this
        // host) no utterance can be open, so every frame is outside its window and is dropped.
        audio?.handle(binary: frame)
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

        // The mouth phone has no sound. When the bridge cancels the voice there, the lips stop
        // following it (the protocol has no other message for that) and the command is answered.
        case .ttsCancel where role == .mouth:
            onMain { $0.clearMouthTrack() }
            reply(.ack(Ack(ok: true)), to: envelope)

        // Audio: the microphone, the voice and the local sounds. The controller answers with the
        // codes of the protocol (the mouth phone's controller refuses everything with 3005).
        case .micOpen, .micClose, .ttsBegin, .ttsEnd, .ttsCancel, .soundPlay:
            if let audio {
                audio.handle(command: envelope)
            } else {
                refuseAudio(envelope)
            }

        case .videoConfig(let body):
            if let perception {
                // The camera for faces (`faces: true`), and the refusal of snapshot and webrtc,
                // which would send images: the answer comes from there, possibly after the
                // permission prompt.
                perception.handle(videoConfig: body, envelope: envelope)
            } else {
                // No camera code in this host: video is off, so asking for off is fine.
                let ok = body.mode == .off && body.faces != true
                if !ok { AppLog.info("refused", "video.config \(body.mode.rawValue): no camera") }
                reply(.ack(ok ? Ack(ok: true) : Ack(ok: false, code: ErrorCode.capabilityMissing)), to: envelope)
            }
        case .logRequest(let body):
            // Lines carry phone-clock times; the offset of the last `clock.set` turns them into
            // common-clock ones (nil, so `t` is null, before the first).
            reply(.logDump(ring.dump(body, offsetUs: offsetUs)), to: envelope)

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
            AppLog.debug("timing", "dropped \(envelope.message.type.rawValue): more than 1 s late")
        case .reject:
            AppLog.warn("timing", "rejected \(envelope.message.type.rawValue): time more than 10 s ahead")
            reply(.error(ErrorBody(code: ErrorCode.invalidField, message: "time is more than 10 s ahead")), to: envelope)
        }
    }

    /// What a host without an `AudioController` answers to an audio command.
    private func refuseAudio(_ envelope: Envelope) {
        switch envelope.message {
        case .micOpen:
            AppLog.info("refused", "mic.open: no audio on this host")
            reply(.ack(Ack(ok: false, code: ErrorCode.capabilityMissing)), to: envelope)
        case .micClose, .ttsCancel:
            reply(.ack(Ack(ok: false, code: ErrorCode.noSuchSession)), to: envelope)
        case .ttsBegin:
            AppLog.info("refused", "tts.begin: no audio on this host")
            reply(.error(ErrorBody(code: ErrorCode.capabilityMissing, message: "no speaker on this host")), to: envelope)
        case .soundPlay:
            AppLog.info("refused", "sound.play: no audio on this host")
            reply(.error(ErrorBody(code: ErrorCode.capabilityMissing, message: "no speaker on this host")), to: envelope)
        default:
            break
        }
    }

    private func onMain(_ work: @escaping @Sendable (FaceModel) -> Void) {
        DispatchQueue.main.async { [self] in work(model) }
    }

    private func reply(_ message: Message, to envelope: Envelope) {
        driver?.send(message, re: envelope.seq)
    }

    /// Sends the newest lines at `warn` or above as `log` messages. Transport queue only.
    private func forwardLiveLogs() {
        guard let driver else { return }
        let live = ring.takeLive(minLevel: .warn, limit: Self.liveLogLimit)
        for entry in live.entries { driver.send(.log(entry)) }
        if live.skipped > 0 {
            let note = "\(live.skipped) older warnings not sent live; use log.request"
            driver.send(.log(LogEntry(level: .warn, subsystem: "log", message: note)))
        }
    }
}
