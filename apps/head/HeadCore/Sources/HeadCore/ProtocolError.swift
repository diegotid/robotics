import Foundation

/// Error and close codes of head protocol v1 (`docs/software/head-protocol.md`, section 7).
public enum ErrorCode {
    // Protocol
    public static let unsupportedVersion = 1001
    public static let malformed = 1002
    public static let unknownType = 1003
    public static let invalidField = 1004
    public static let frameTooLarge = 1005
    // State
    public static let micAlreadyOpen = 2001
    public static let noSuchSession = 2002
    public static let unknownSound = 2003
    public static let binaryOutsideWindow = 2004
    // Device
    public static let cameraUnavailable = 3001
    public static let permissionDenied = 3002
    public static let thermalRefusal = 3003
    public static let audioInterrupted = 3004
    public static let capabilityMissing = 3005
    // WebSocket close codes
    public static let closeNormalHandover = 4000
    public static let closeBusy = 4001
    public static let closeHeartbeatTimeout = 4002
    public static let closeNoCommonVersion = 4003
}

/// A violation of the protocol, carrying the code that the receiver reports to its peer.
public struct ProtocolError: Error, Equatable, Sendable, CustomStringConvertible {
    public let code: Int
    public let message: String

    public init(code: Int, message: String) {
        self.code = code
        self.message = message
    }

    public var description: String {
        "protocol error \(code): \(message)"
    }
}
