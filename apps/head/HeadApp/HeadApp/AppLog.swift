import Foundation
import HeadCore
import os

/// The app's log: every line goes to the in-memory ring (`LogRing`, 1000 lines, answered by
/// `log.request`) and to the system log for Xcode's console.
///
/// Never log audio, images, transcripts, device names or identifiers. Strings are written as
/// public in the system log, so they must be safe to read.
nonisolated enum AppLog {
    static let ring = LogRing()
    private static let logger = Logger(subsystem: "es.com.diegorivera.robotics.HeadApp", category: "app")

    static func debug(_ subsystem: String, _ message: String) { write(.debug, subsystem, message) }
    static func info(_ subsystem: String, _ message: String) { write(.info, subsystem, message) }
    static func warn(_ subsystem: String, _ message: String) { write(.warn, subsystem, message) }
    static func error(_ subsystem: String, _ message: String) { write(.error, subsystem, message) }

    static func write(_ level: LogLevel, _ subsystem: String, _ message: String) {
        ring.append(level, subsystem: subsystem, message: message, phoneUs: PhoneClock.nowUs())
        switch level {
        case .debug: logger.debug("\(subsystem, privacy: .public): \(message, privacy: .public)")
        case .info: logger.info("\(subsystem, privacy: .public): \(message, privacy: .public)")
        case .warn: logger.warning("\(subsystem, privacy: .public): \(message, privacy: .public)")
        case .error: logger.error("\(subsystem, privacy: .public): \(message, privacy: .public)")
        }
    }
}
