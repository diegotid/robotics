import Foundation

/// Role of a phone in the head. Devices are identified by role, never by a device identifier.
public enum Role: String, Codable, Sendable, CaseIterable {
    case eyes
    case mouth
}

/// Capability strings advertised in `hello`.
public enum Capability: String, Codable, Sendable, CaseIterable {
    case cameraFront = "camera.front"
    case facesISP = "faces.isp"
    case facesVision = "faces.vision"
    case mic
    case speaker
    case videoSnapshot = "video.snapshot"
    case videoWebRTC = "video.webrtc"
    case displayEyes = "display.eyes"
    case displayMouth = "display.mouth"
}

public enum BatteryState: String, Codable, Sendable, CaseIterable {
    case unknown
    case unplugged
    case charging
    case full
}

/// Mirrors `ProcessInfo.ThermalState` without depending on it.
public enum ThermalLevel: String, Codable, Sendable, CaseIterable {
    case nominal
    case fair
    case serious
    case critical
}

public enum VideoMode: String, Codable, Sendable, CaseIterable {
    case off
    case snapshot
    case webrtc
}

public enum Expression: String, Codable, Sendable, CaseIterable {
    case happy
    case sad
    case surprise
    case sleepy
    case wink
    case listening
    case angry
    case neutral
}

public enum MicCloseReason: String, Codable, Sendable, CaseIterable {
    case requested
    case timeout
    case interrupted
    case safeState = "safe_state"
    case linkLost = "link_lost"
}

public enum LogLevel: String, Codable, Sendable, CaseIterable {
    case debug
    case info
    case warn
    case error

    /// Higher is more severe. Used to filter log lines by minimum level.
    public var severity: Int {
        switch self {
        case .debug: return 0
        case .info: return 1
        case .warn: return 2
        case .error: return 3
        }
    }
}
