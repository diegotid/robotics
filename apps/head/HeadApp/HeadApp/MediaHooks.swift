import Foundation
import HeadCore

/// What the heartbeat says about the camera and the microphone. Both are off until the bridge
/// turns them on, so the default is the idle state. The camera part comes from
/// `PerceptionController` (piece 5) and `micOpen` from `AudioController` (piece 6): `HeadLink`
/// merges them.
nonisolated struct MediaStatus: Sendable, Equatable {
    /// Capture rate; 0 when the camera is off.
    var fps: Double = 0
    var micOpen = false
    var video: VideoMode = .off

    static let idle = MediaStatus()
}

/// A part of the app that must stop by itself in the safe state: the microphone, the active
/// utterance, the camera. `PerceptionController` (piece 5) and `AudioController` (piece 6)
/// implement it and are passed to `HeadSessionHost`.
///
/// `closeForSafeState` runs on the transport queue, before the face changes, for the safe state
/// command, the link timeout and a closed connection. It must be quick and must not block. An
/// implementation that had a microphone session open sends `mic.closed` with reason
/// `safe_state` (command) or `link_lost` (timeout or closed connection) through the driver it
/// got from `sessionOpened`; when the connection is already closed the send simply fails.
nonisolated protocol SafeStateResponder: AnyObject, Sendable {
    func closeForSafeState(_ cause: SafeStateCause)
}
