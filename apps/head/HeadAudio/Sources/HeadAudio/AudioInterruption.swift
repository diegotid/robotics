import Foundation

/// Why `AVAudioSession` reported a route change. The raw values are those of
/// `AVAudioSession.RouteChangeReason`; the app passes `reasonRawValue` and this package never
/// imports AVFoundation.
public enum RouteChangeReason: Sendable, Equatable {
    case unknown
    case newDeviceAvailable
    case oldDeviceUnavailable
    case categoryChange
    case override
    case wakeFromSleep
    case noSuitableRouteForCategory
    case routeConfigurationChange

    public init(rawValue: UInt) {
        switch rawValue {
        case 1: self = .newDeviceAvailable
        case 2: self = .oldDeviceUnavailable
        case 3: self = .categoryChange
        case 4: self = .override
        case 6: self = .wakeFromSleep
        case 7: self = .noSuitableRouteForCategory
        case 8: self = .routeConfigurationChange
        default: self = .unknown
        }
    }

    /// Whether this change ends the audio that is running.
    ///
    /// A device that appears or disappears (a headset on the Lightning port, say) or a missing
    /// route changes where the microphone listens and the speaker plays, and the echo canceller
    /// was tuned for the old route: the audio ends and the bridge opens it again. The rest are
    /// either caused by the app itself (`categoryChange`, `override`) or do not move the audio
    /// (`routeConfigurationChange`, `wakeFromSleep`).
    public var endsAudio: Bool {
        switch self {
        case .newDeviceAvailable, .oldDeviceUnavailable, .noSuitableRouteForCategory:
            return true
        case .unknown, .categoryChange, .override, .wakeFromSleep, .routeConfigurationChange:
            return false
        }
    }
}

/// What the system tells the app about the audio session and the engine.
public enum AudioInterruption: Sendable, Equatable {
    /// `AVAudioSession.interruptionNotification` with type `began`: a call, an alarm, Siri or another
    /// app took the audio. Until `ended`, new audio commands are refused with `3004`.
    case began
    /// The interruption is over. Nothing starts again by itself: the bridge opens the microphone
    /// again if it still wants it.
    case ended
    case routeChanged(RouteChangeReason)
    /// `AVAudioEngineConfigurationChange`: the hardware format changed and the engine stopped.
    case engineConfigurationChanged
    /// The audio server of the system restarted; every audio object is invalid.
    case mediaServicesReset
}
