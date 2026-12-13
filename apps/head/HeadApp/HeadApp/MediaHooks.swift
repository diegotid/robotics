import Foundation
import HeadCore

/// What the heartbeat says about the camera and the microphone. Both are off until pieces 5
/// (camera, video) and 6 (microphone, speaker) exist, so the default is the idle state.
nonisolated struct MediaStatus: Sendable, Equatable {
    /// Capture rate; 0 when the camera is off.
    var fps: Double = 0
    var micOpen = false
    var video: VideoMode = .off

    static let idle = MediaStatus()
}

/// A part of the app that must stop by itself in the safe state: the microphone, the active
/// utterance, the camera. Pieces 5 and 6 implement it and are passed to `HeadSessionHost`.
///
/// `closeForSafeState` runs on the transport queue, before the face changes, for the safe state
/// command, the link timeout and a closed connection. It must be quick and must not block. An
/// implementation that had a microphone session open sends `mic.closed` with reason
/// `safe_state` (command) or `link_lost` (timeout or closed connection) through the driver it
/// got from `sessionOpened`; when the connection is already closed the send simply fails.
nonisolated protocol SafeStateResponder: AnyObject, Sendable {
    func closeForSafeState(_ cause: SafeStateCause)
}
