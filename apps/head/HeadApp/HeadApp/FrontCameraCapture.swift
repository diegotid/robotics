import AVFoundation
import CoreMedia
import CoreVideo
import Foundation
import HeadPerception

/// The front camera of the eyes phone as a source of face metadata and frame times.
///
/// Settings (`iphone-head-sensors.md`, "Fixed camera settings"): 640 x 480 at 15 fps, upright
/// landscape for the robot, no mirroring in the data, no stabilization.
///
/// Privacy. The session has two outputs. The face metadata output (the camera's image signal
/// processor finds the faces) gives boxes, identifiers and angles. A video data output exists only
/// so the session delivers frames at the real capture rate: its delegate reads the time and the
/// size of each frame and nothing else. No pixel is read, copied, encoded, kept in memory or
/// written anywhere, and late frames are dropped by the system. What leaves this class are plain
/// values (`Event`).
///
/// Nothing exists while the camera is off: the `AVCaptureSession` is created by `start` and
/// released by `stop`. Everything runs on one serial queue, and `onEvent` is called on it, so the
/// receiver hands the event over to its own queue.
nonisolated final class FrontCameraCapture: NSObject, @unchecked Sendable,
    AVCaptureVideoDataOutputSampleBufferDelegate, AVCaptureMetadataOutputObjectsDelegate
{
    enum Event: Sendable {
        /// A batch of detector results, possibly empty ("no face now").
        case faces([RawFace], atUs: Int64)
        /// A frame was captured: its time on the phone clock and its size in pixels.
        case frame(captureUs: Int64, width: Int, height: Int)
        /// The session failed or was interrupted while running.
        case failed(CameraFailure)
    }

    /// The orientation of the capture, derived from the mounting in `iphone-head-sensors.md`: the
    /// eyes phone is the upper one, landscape, with its Home button at the robot's right (-Y), so
    /// seen by the person in front of the robot the Home button is on the left. That is
    /// `landscapeLeft` in the naming of `AVCaptureVideoOrientation` (the side of the Home
    /// button). It cannot be verified without the phone: check it with the debug overlay.
    static let orientation = AVCaptureVideoOrientation.landscapeLeft

    private let queue = DispatchQueue(label: "head.camera")
    private let clockUs: @Sendable () -> Int64
    private let onEvent: @Sendable (Event) -> Void

    // Touched only on `queue`.
    private var session: AVCaptureSession?
    private var videoOutput: AVCaptureVideoDataOutput?
    private var observers: [NSObjectProtocol] = []
    private var reportedClockMismatch = false

    init(
        clockUs: @escaping @Sendable () -> Int64,
        onEvent: @escaping @Sendable (Event) -> Void
    ) {
        self.clockUs = clockUs
        self.onEvent = onEvent
        super.init()
    }

    // MARK: - Start and stop

    /// Builds the session and starts it. `completion` runs on the camera queue: success means the
    /// session is running with face detection; the failure says which protocol code applies.
    func start(completion: @escaping @Sendable (Result<Void, CameraFailure>) -> Void) {
        queue.async { [self] in
            teardown()  // never two sessions
            do {
                try configureAndRun()
                completion(.success(()))
            } catch let failure as CameraFailure {
                teardown()
                completion(.failure(failure))
            } catch {
                teardown()
                completion(.failure(.unavailable))
            }
        }
    }

    /// Stops the session and releases the camera. Safe to call at any time and repeatedly.
    func stop() {
        queue.async { [self] in
            teardown()
        }
    }

    private func configureAndRun() throws {
        guard let device = AVCaptureDevice.default(.builtInWideAngleCamera, for: .video, position: .front) else {
            throw CameraFailure.unavailable
        }
        let input: AVCaptureDeviceInput
        do {
            input = try AVCaptureDeviceInput(device: device)
        } catch {
            throw CameraFailure.unavailable
        }

        let session = AVCaptureSession()
        session.beginConfiguration()
        func fail(_ failure: CameraFailure) -> CameraFailure {
            session.commitConfiguration()
            return failure
        }

        guard session.canSetSessionPreset(.vga640x480) else { throw fail(.unavailable) }
        session.sessionPreset = .vga640x480
        guard session.canAddInput(input) else { throw fail(.unavailable) }
        session.addInput(input)

        let video = AVCaptureVideoDataOutput()
        video.alwaysDiscardsLateVideoFrames = true
        video.setSampleBufferDelegate(self, queue: queue)
        guard session.canAddOutput(video) else { throw fail(.unavailable) }
        session.addOutput(video)

        let metadata = AVCaptureMetadataOutput()
        guard session.canAddOutput(metadata) else { throw fail(.unavailable) }
        session.addOutput(metadata)
        // The available types depend on the camera input, so they are known only from here on.
        guard metadata.availableMetadataObjectTypes.contains(.face) else { throw fail(.noFaceDetection) }
        metadata.metadataObjectTypes = [.face]
        metadata.setMetadataObjectsDelegate(self, queue: queue)

        if let connection = video.connection(with: .video) {
            Self.configure(connection)
        }
        session.commitConfiguration()

        Self.lockFrameRate(of: device)
        observe(session)
        self.session = session
        self.videoOutput = video
        reportedClockMismatch = false

        let format = device.activeFormat
        let dimensions = CMVideoFormatDescriptionGetDimensions(format.formatDescription)
        AppLog.info(
            "camera",
            "starting \(dimensions.width)x\(dimensions.height), field of view \(format.videoFieldOfView) degrees"
        )
        session.startRunning()
        guard session.isRunning else { throw CameraFailure.unavailable }
    }

    /// Orientation upright for the robot, no mirroring, no stabilization.
    private static func configure(_ connection: AVCaptureConnection) {
        if connection.isVideoOrientationSupported {
            connection.videoOrientation = orientation
        }
        if connection.isVideoMirroringSupported {
            connection.automaticallyAdjustsVideoMirroring = false
            connection.isVideoMirrored = false
        }
        if connection.isVideoStabilizationSupported {
            connection.preferredVideoStabilizationMode = .off
        }
    }

    /// 15 fps, if the active format allows it. The real rate is measured and sent in the
    /// heartbeat, so a rate that did not take is visible.
    private static func lockFrameRate(of device: AVCaptureDevice) {
        let fps = Double(CameraProfile.framesPerSecond)
        let supported = device.activeFormat.videoSupportedFrameRateRanges.contains {
            $0.minFrameRate <= fps && fps <= $0.maxFrameRate
        }
        guard supported else {
            AppLog.warn("camera", "15 fps is not in the active format; keeping its default rate")
            return
        }
        let duration = CMTime(value: 1, timescale: CMTimeScale(CameraProfile.framesPerSecond))
        do {
            try device.lockForConfiguration()
            device.activeVideoMinFrameDuration = duration
            device.activeVideoMaxFrameDuration = duration
            device.unlockForConfiguration()
        } catch {
            AppLog.warn("camera", "could not fix the frame rate: \(error.localizedDescription)")
        }
    }

    private func observe(_ session: AVCaptureSession) {
        let center = NotificationCenter.default
        let onEvent = self.onEvent
        observers = [
            center.addObserver(forName: .AVCaptureSessionRuntimeError, object: session, queue: nil) { _ in
                AppLog.warn("camera", "capture session runtime error")
                onEvent(.failed(.unavailable))
            },
            center.addObserver(forName: .AVCaptureSessionWasInterrupted, object: session, queue: nil) { _ in
                AppLog.warn("camera", "capture session interrupted")
                onEvent(.failed(.unavailable))
            },
        ]
    }

    private func teardown() {
        for observer in observers {
            NotificationCenter.default.removeObserver(observer)
        }
        observers = []
        guard let session else { return }
        if session.isRunning { session.stopRunning() }
        videoOutput?.setSampleBufferDelegate(nil, queue: nil)
        for output in session.outputs {
            (output as? AVCaptureMetadataOutput)?.setMetadataObjectsDelegate(nil, queue: nil)
        }
        session.beginConfiguration()
        for input in session.inputs { session.removeInput(input) }
        for output in session.outputs { session.removeOutput(output) }
        session.commitConfiguration()
        self.session = nil
        self.videoOutput = nil
    }

    // MARK: - Frames (times and sizes only)

    func captureOutput(
        _ output: AVCaptureOutput,
        didOutput sampleBuffer: CMSampleBuffer,
        from connection: AVCaptureConnection
    ) {
        let captureUs = captureTime(of: CMSampleBufferGetPresentationTimeStamp(sampleBuffer))
        // The size is read from the buffer header; the pixels are never touched.
        var width = CameraProfile.width
        var height = CameraProfile.height
        if let buffer = CMSampleBufferGetImageBuffer(sampleBuffer) {
            width = CVPixelBufferGetWidth(buffer)
            height = CVPixelBufferGetHeight(buffer)
        }
        onEvent(.frame(captureUs: captureUs, width: width, height: height))
    }

    // MARK: - Faces (metadata from the image signal processor)

    func metadataOutput(
        _ output: AVCaptureMetadataOutput,
        didOutput metadataObjects: [AVMetadataObject],
        from connection: AVCaptureConnection
    ) {
        guard let videoOutput else { return }
        var atUs = clockUs()
        var faces: [RawFace] = []
        for object in metadataObjects {
            guard let face = object as? AVMetadataFaceObject else { continue }
            // The detector's bounds are normalized in the sensor's natural orientation. The video
            // output knows the orientation and mirroring set on its connection. If it answers in
            // pixels instead of 0 to 1, FaceSanitizer divides by the frame size.
            let rect = videoOutput.outputRectConverted(fromMetadataOutputRect: face.bounds)
            faces.append(
                RawFace(
                    trackId: face.faceID,
                    x: Double(rect.origin.x),
                    y: Double(rect.origin.y),
                    w: Double(rect.size.width),
                    h: Double(rect.size.height),
                    yawDeg: face.hasYawAngle ? Double(face.yawAngle) : nil,
                    rollDeg: face.hasRollAngle ? Double(face.rollAngle) : nil,
                    confidence: nil  // the image signal processor gives none
                )
            )
            if face.time.isNumeric {
                atUs = captureTime(of: face.time)
            }
        }
        onEvent(.faces(faces, atUs: atUs))
    }

    /// A capture time on the phone clock. The session stamps frames with its clock, expected to
    /// be the host clock (the same one as `PhoneClock`); a time that does not fit is replaced by
    /// the time of arrival, and said once in the log.
    private func captureTime(of time: CMTime) -> Int64 {
        let now = clockUs()
        guard time.isNumeric else { return now }
        let seconds = CMTimeGetSeconds(time)
        guard seconds.isFinite, abs(seconds) < 9.0e12 else { return now }
        let checked = CaptureClock.sanitized(Int64(seconds * 1_000_000), nowUs: now)
        if checked.adjusted && !reportedClockMismatch {
            reportedClockMismatch = true
            AppLog.warn("camera", "capture times do not match the phone clock; using the arrival time")
        }
        return checked.us
    }
}
