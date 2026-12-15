import Foundation

/// How the audio session is set up for this run of the engine.
public enum AudioProfile: Sendable, Equatable {
    /// `playAndRecord`, mode `voiceChat`, `defaultToSpeaker`, voice processing on the input node:
    /// echo cancellation for everything that plays through the engine. Needs the microphone
    /// permission.
    case conversation
    /// `playback` only, no input node, no voice processing. Voice and local sounds work; the
    /// microphone is refused. Used until the person has allowed the microphone, so that a sound
    /// never triggers the permission prompt.
    case playbackOnly

    public static func choose(for permission: MicPermission) -> AudioProfile {
        permission == .authorized ? .conversation : .playbackOnly
    }
}

/// Decides when the engine may stop. With voice processing the input hardware runs whenever the
/// engine runs, so the engine runs only while something needs it: a microphone session, an
/// utterance or a sound. After the last one it stays warm for `idleStopMs` (so a quick reply does
/// not pay the start-up again) and stops.
public struct EnginePolicy: Sendable, Equatable {
    /// Idle time before the engine stops. Nil keeps it running (to measure the echo canceller with
    /// a warm engine; the microphone hardware then stays on).
    public var idleStopMs: Int?

    private var idleSinceMs: Int64?

    public init(idleStopMs: Int? = 5_000) {
        self.idleStopMs = idleStopMs
    }

    /// Call on every tick. Returns true when the engine should stop now.
    public mutating func shouldStop(running: Bool, busy: Bool, nowMs: Int64) -> Bool {
        guard running, !busy else {
            idleSinceMs = nil
            return false
        }
        if idleSinceMs == nil { idleSinceMs = nowMs }
        guard let idleStopMs, let since = idleSinceMs else { return false }
        return nowMs - since >= Int64(idleStopMs)
    }
}
