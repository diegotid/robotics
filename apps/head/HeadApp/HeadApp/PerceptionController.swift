import AVFoundation
import Foundation
import HeadCore
import HeadPerception
import HeadTransport

/// Camera and face detection of one phone, driven by `video.config` and the safe state.
///
/// The camera is off at start-up. `PerceptionStateMachine` (HeadPerception, tested with
/// `swift test`) decides what each `video.config` means; this class carries out its effects:
/// the permission prompt, `FrontCameraCapture` and the messages to the bridge. Only the eyes
/// phone has a camera. The mouth phone builds this object too, so it answers `video.config`
/// the same way, but it never touches AVFoundation: its answer to a request for the camera is
/// error `3005`.
///
/// What leaves the phone are `faces` messages (boxes, anonymous track identifiers, angles) and
/// the frame rate in the heartbeat. No image is stored, sent or logged.
///
/// Threads. All logic runs on the transport queue (`TransportExecutor`), where the driver may be
/// used: the camera queue only hands over plain events. `overlayEnabled` is the one value that
/// the main thread sets, behind a lock.
nonisolated final class PerceptionController: SafeStateResponder, @unchecked Sendable {
    /// `UserDefaults` key that records, with the iOS version, that this phone confirmed face
    /// detection in the metadata output (it can only be known with a camera input, that is, after
    /// the first activation; the permission prompt cannot be triggered by `hello`).
    private static let verifiedKey = "perception.facesISP.verifiedOn"

    private let role: Role
    private let hasFrontCamera: Bool
    private let transport: TransportExecutor
    private let clockUs: @Sendable () -> Int64
    private let publishFaces: @Sendable ([Face]) -> Void
    private let publishStatus: @Sendable (String) -> Void
    private var capture: FrontCameraCapture?

    // Transport queue only.
    private var machine: PerceptionStateMachine
    private var pipeline = PerceptionPipeline(configuration: .init(convention: .frontISP))
    private weak var driver: SessionDriver?
    private var offsetUs: Int64?
    private var faceCount = 0
    private var lastStatus = ""
    private var warnedAboutClock = false
    private var lastRejectionLogUs: Int64 = 0

    // Any thread.
    private let lock = NSLock()
    private var overlayEnabled = false

    /// - Parameters:
    ///   - transport: Runs work on the transport queue.
    ///   - publishFaces: The faces of the current frame, for the debug overlay. Called on the
    ///     transport queue, only while the overlay is on, and with an empty list when the camera
    ///     stops. Never an image.
    ///   - publishStatus: One line for the setup panel. Called on the transport queue.
    init(
        role: Role,
        transport: TransportExecutor,
        clockUs: @escaping @Sendable () -> Int64 = PhoneClock.nowUs,
        publishFaces: @escaping @Sendable ([Face]) -> Void = { _ in },
        publishStatus: @escaping @Sendable (String) -> Void = { _ in }
    ) {
        self.role = role
        self.transport = transport
        self.clockUs = clockUs
        self.publishFaces = publishFaces
        self.publishStatus = publishStatus
        // Looking for the device does not ask for the permission and does not open the camera.
        // The mouth phone does not even look.
        let hasCamera = role == .eyes && Self.frontCameraExists()
        self.hasFrontCamera = hasCamera
        self.machine = PerceptionStateMachine(role: role, hasFrontCamera: hasCamera)
        if hasCamera {
            capture = FrontCameraCapture(clockUs: clockUs) { [weak self] event in
                guard let self else { return }
                self.transport.perform { self.handle(event) }
            }
        }
    }

    // MARK: - What `hello` says

    /// Capabilities to add to `hello`: the camera if the device has one, and `faces.isp` once this
    /// phone confirmed it (see `verifiedKey`). `faces.vision` is not offered: that detector is
    /// not implemented.
    var capabilities: [Capability] {
        guard hasFrontCamera else { return [] }
        var result: [Capability] = [.cameraFront]
        if UserDefaults.standard.string(forKey: Self.verifiedKey) == DeviceInfo.iosVersion {
            result.append(.facesISP)
        }
        return result
    }

    // MARK: - Main thread

    /// Draws or stops drawing the boxes on the debug overlay.
    func setOverlayEnabled(_ enabled: Bool) {
        lock.lock()
        overlayEnabled = enabled
        lock.unlock()
        if !enabled { publishFaces([]) }
    }

    private var isOverlayEnabled: Bool {
        lock.lock()
        defer { lock.unlock() }
        return overlayEnabled
    }

    /// The app is shutting this head down (role change): release the camera at once. The safe
    /// state that follows the closing of the connection does the rest.
    func shutdown() {
        capture?.stop()
        publishFaces([])
    }

    // MARK: - Transport queue: session

    func sessionOpened(driver: SessionDriver) {
        self.driver = driver
    }

    /// The offset of the last `clock.set`, or nil when there is none.
    func setClockOffset(_ offsetUs: Int64?) {
        self.offsetUs = offsetUs
    }

    func handle(videoConfig body: VideoConfig, envelope: Envelope) {
        // The permission is read only for the eyes phone; the mouth phone is refused before.
        let permission: CameraPermission = role == .eyes ? Self.currentPermission() : .denied
        AppLog.info("camera", "video.config mode \(body.mode.rawValue), faces \(body.faces == true)")
        apply(machine.handle(.videoConfig(body, re: envelope.seq, permission: permission)))
    }

    /// Safe state command, link timeout or closed connection: the camera stops.
    func closeForSafeState(_ cause: SafeStateCause) {
        apply(machine.handle(.safeState))
    }

    /// For the heartbeat: the real capture rate. `video` stays off because no image is sent.
    func mediaStatus() -> MediaStatus {
        let fps = machine.isRunning ? pipeline.fps(nowUs: clockUs()) : 0
        refreshStatus(fps: fps)
        return MediaStatus(fps: fps, micOpen: false, video: .off)
    }

    // MARK: - Effects

    private func apply(_ effects: [PerceptionEffect]) {
        for effect in effects {
            switch effect {
            case .reply(let ack, let re):
                if !ack.ok { AppLog.info("camera", "video.config refused with code \(ack.code ?? 0)") }
                driver?.send(.ack(ack), re: re)

            case .requestPermission:
                AppLog.info("camera", "asking for the camera permission")
                AVCaptureDevice.requestAccess(for: .video) { [weak self] granted in
                    guard let self else { return }
                    self.transport.perform {
                        AppLog.info("camera", "camera permission \(granted ? "granted" : "denied")")
                        self.apply(self.machine.handle(.permissionResult(granted: granted)))
                    }
                }

            case .startCamera:
                beginCapture()

            case .stopCamera:
                endCapture()

            case .reportError(let code, let message):
                AppLog.warn("camera", "\(message) (error \(code))")
                driver?.send(.error(ErrorBody(code: code, message: message)))
            }
        }
        refreshStatus(fps: machine.isRunning ? pipeline.fps(nowUs: clockUs()) : 0)
    }

    private func beginCapture() {
        pipeline = PerceptionPipeline(configuration: .init(convention: .frontISP))
        faceCount = 0
        warnedAboutClock = false
        guard let capture else {
            apply(machine.handle(.cameraFailed(.unavailable)))
            return
        }
        capture.start { [weak self] result in
            guard let self else { return }
            self.transport.perform {
                switch result {
                case .success:
                    UserDefaults.standard.set(DeviceInfo.iosVersion, forKey: Self.verifiedKey)
                    AppLog.info("camera", "running")
                    self.apply(self.machine.handle(.cameraStarted))
                case .failure(let failure):
                    AppLog.warn("camera", "did not start: \(failure.message)")
                    self.apply(self.machine.handle(.cameraFailed(failure)))
                }
            }
        }
    }

    private func endCapture() {
        capture?.stop()
        // The bridge was told about faces: tell it that they are gone (the link may be closed,
        // and then the send simply fails).
        if let last = pipeline.finish(nowUs: clockUs()), let offsetUs, let body = last.makeReport(offsetUs: offsetUs) {
            driver?.send(.faces(body))
        }
        faceCount = 0
        publishFaces([])
        AppLog.info("camera", "stopped")
    }

    // MARK: - Events from the camera queue

    private func handle(_ event: FrontCameraCapture.Event) {
        switch event {
        case .failed(let failure):
            apply(machine.handle(.cameraFailed(failure)))

        case .faces(let faces, let atUs):
            // Frames that arrive after a stop are stale.
            guard machine.isRunning else { return }
            pipeline.ingest(faces: faces, atUs: atUs)

        case .frame(let captureUs, let width, let height):
            guard machine.isRunning else { return }
            process(captureUs: captureUs, frame: FrameSize(w: width, h: height))
        }
    }

    private func process(captureUs: Int64, frame: FrameSize) {
        let result = pipeline.tick(captureUs: captureUs, frame: frame)
        faceCount = result.faces.count
        if isOverlayEnabled { publishFaces(result.faces) }
        if result.rejected > 0 { logRejected(result.rejected, atUs: captureUs) }

        guard let faceFrame = result.report else { return }
        guard let offsetUs else {
            if !warnedAboutClock {
                warnedAboutClock = true
                AppLog.warn("camera", "faces not sent: the clock is not synchronized yet")
            }
            return
        }
        guard let body = faceFrame.makeReport(offsetUs: offsetUs) else {
            AppLog.warn("camera", "faces dropped: the report did not fit the protocol")
            return
        }
        driver?.send(.faces(body))
    }

    /// At most one line every ten seconds: the detector can reject a face on every frame.
    private func logRejected(_ count: Int, atUs nowUs: Int64) {
        guard nowUs - lastRejectionLogUs >= 10_000_000 else { return }
        lastRejectionLogUs = nowUs
        AppLog.warn("camera", "\(count) detected face(s) left out: invalid box or too many faces")
    }

    // MARK: - Status line

    private func refreshStatus(fps: Double) {
        let text: String
        switch machine.phase {
        case .off:
            text = role == .eyes ? (hasFrontCamera ? "Camera off" : "No camera on this phone") : "Camera disabled on this phone"
        case .awaitingPermission:
            text = "Camera: waiting for the permission prompt"
        case .starting:
            text = "Camera starting"
        case .running:
            text = "Camera running, \(fps) fps, \(faceCount) face\(faceCount == 1 ? "" : "s")"
        }
        guard text != lastStatus else { return }
        lastStatus = text
        publishStatus(text)
    }

    // MARK: - System

    private static func frontCameraExists() -> Bool {
        AVCaptureDevice.default(.builtInWideAngleCamera, for: .video, position: .front) != nil
    }

    private static func currentPermission() -> CameraPermission {
        switch AVCaptureDevice.authorizationStatus(for: .video) {
        case .notDetermined: return .notDetermined
        case .authorized: return .authorized
        case .denied: return .denied
        case .restricted: return .restricted
        @unknown default: return .denied
        }
    }
}
