import Foundation
import HeadCore

/// State of the camera permission, as the system reports it. The app maps
/// `AVAuthorizationStatus` to this; the machine never touches the system.
public enum CameraPermission: Sendable, Equatable {
    case notDetermined
    case authorized
    case denied
    case restricted
}

/// What a `video.config` asks of the camera on this phone.
public enum CameraRequest: Sendable, Equatable {
    /// Camera and face detection off.
    case stop
    /// Camera on for face detection only. No image leaves the phone.
    case facesOnly
    /// `snapshot` or `webrtc`: images would leave the phone. Not implemented, always refused.
    case unsupported(VideoMode)

    public init(_ config: VideoConfig) {
        switch config.mode {
        case .off:
            self = config.faces == true ? .facesOnly : .stop
        case .snapshot, .webrtc:
            self = .unsupported(config.mode)
        }
    }
}

/// Why the camera could not start or stopped by itself.
public enum CameraFailure: Error, Sendable, Equatable {
    /// No camera, the session could not be set up, or it was interrupted. Code `3001`.
    case unavailable
    /// The person did not allow the camera. Code `3002`.
    case permissionDenied
    /// The camera works but the device offers no face detection in the metadata output.
    /// Code `3005`.
    case noFaceDetection

    public var code: Int {
        switch self {
        case .unavailable: return ErrorCode.cameraUnavailable
        case .permissionDenied: return ErrorCode.permissionDenied
        case .noFaceDetection: return ErrorCode.capabilityMissing
        }
    }

    public var message: String {
        switch self {
        case .unavailable: return "camera unavailable"
        case .permissionDenied: return "camera permission denied"
        case .noFaceDetection: return "face detection is not offered by this camera"
        }
    }
}

public enum PerceptionEvent: Sendable, Equatable {
    /// A `video.config` arrived. `re` is its `seq` and `permission` the state of the camera
    /// permission at that moment.
    case videoConfig(VideoConfig, re: UInt32, permission: CameraPermission)
    /// The person answered the system prompt.
    case permissionResult(granted: Bool)
    /// The capture session is running.
    case cameraStarted
    /// The session could not start, or stopped by itself while running.
    case cameraFailed(CameraFailure)
    /// `safe_state`, link timeout, closed connection or the app shutting the head down.
    case safeState
}

public enum PerceptionEffect: Sendable, Equatable {
    /// Answer a `video.config` with an `ack` (`re` is its `seq`).
    case reply(Ack, re: UInt32)
    /// Show the system permission prompt. The only place where the prompt can come from.
    case requestPermission
    case startCamera
    /// Stop the session and release the camera. Also valid when nothing is running.
    case stopCamera
    /// An unsolicited `error` message (a failure while the camera was running).
    case reportError(code: Int, message: String)
}

/// Camera life cycle of the eyes phone as pure events and effects, like `SessionStateMachine`.
///
/// The camera starts off and only a `video.config` with `faces: true` turns it on. Every way out
/// (`video.config` off, safe state, a failure) ends in `.off` with a `stopCamera`. The permission
/// prompt is requested only from here, and only when a request needs the camera, the role is
/// `eyes` and the phone has a front camera.
public struct PerceptionStateMachine: Sendable {
    public enum Phase: Sendable, Equatable {
        case off
        case awaitingPermission
        case starting
        case running
    }

    public let role: Role
    public let hasFrontCamera: Bool
    public private(set) var phase: Phase = .off

    /// `seq` of the `video.config` messages waiting for the camera to start.
    private var pending: [UInt32] = []

    public init(role: Role, hasFrontCamera: Bool) {
        self.role = role
        self.hasFrontCamera = hasFrontCamera
    }

    /// True while frames may be used. Frames that arrive after a stop are stale.
    public var isRunning: Bool { phase == .running }

    public mutating func handle(_ event: PerceptionEvent) -> [PerceptionEffect] {
        switch event {
        case .videoConfig(let config, let re, let permission):
            return handleVideoConfig(CameraRequest(config), re: re, permission: permission)

        case .permissionResult(let granted):
            guard phase == .awaitingPermission else { return [] }
            if granted {
                phase = .starting
                return [.startCamera]
            }
            phase = .off
            return failPending(.permissionDenied)

        case .cameraStarted:
            guard phase == .starting else { return [] }
            phase = .running
            let replies = pending.map { PerceptionEffect.reply(Ack(ok: true), re: $0) }
            pending = []
            return replies

        case .cameraFailed(let failure):
            switch phase {
            case .off:
                return []
            case .awaitingPermission, .starting:
                phase = .off
                return failPending(failure) + [.stopCamera]
            case .running:
                phase = .off
                return [.stopCamera, .reportError(code: failure.code, message: failure.message)]
            }

        case .safeState:
            let wasOff = phase == .off
            phase = .off
            let replies = failPending(.unavailable)
            return wasOff ? replies : replies + [.stopCamera]
        }
    }

    // MARK: - Helpers

    private mutating func handleVideoConfig(
        _ request: CameraRequest,
        re: UInt32,
        permission: CameraPermission
    ) -> [PerceptionEffect] {
        switch request {
        case .unsupported:
            // Images would leave the phone; the phone does not do that. Whatever runs keeps running.
            return [refusal(ErrorCode.capabilityMissing, re)]

        case .stop:
            var effects = failPending(.unavailable)
            if phase != .off {
                phase = .off
                effects.append(.stopCamera)
            }
            effects.append(.reply(Ack(ok: true), re: re))
            return effects

        case .facesOnly:
            // The mouth phone has no camera by design, even if its hardware has one.
            guard role == .eyes else { return [refusal(ErrorCode.capabilityMissing, re)] }
            switch phase {
            case .running:
                return [.reply(Ack(ok: true), re: re)]
            case .awaitingPermission, .starting:
                pending.append(re)
                return []
            case .off:
                // The permission is looked at only after the camera is known to exist, so a
                // phone without camera never shows a prompt.
                guard hasFrontCamera else { return [refusal(ErrorCode.cameraUnavailable, re)] }
                switch permission {
                case .denied, .restricted:
                    return [refusal(ErrorCode.permissionDenied, re)]
                case .authorized:
                    phase = .starting
                    pending = [re]
                    return [.startCamera]
                case .notDetermined:
                    phase = .awaitingPermission
                    pending = [re]
                    return [.requestPermission]
                }
            }
        }
    }

    private func refusal(_ code: Int, _ re: UInt32) -> PerceptionEffect {
        .reply(Ack(ok: false, code: code), re: re)
    }

    /// Answers every waiting `video.config` with a refusal and forgets them.
    private mutating func failPending(_ failure: CameraFailure) -> [PerceptionEffect] {
        let replies = pending.map { refusal(failure.code, $0) }
        pending = []
        return replies
    }
}
