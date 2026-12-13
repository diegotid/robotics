import Foundation

/// The in-memory log of the app: a ring of the last `capacity` lines (1000 by default,
/// `head-protocol.md` section 4.6). Nothing is written to disk.
///
/// It answers `log.request` with a `log.dump` and hands out the lines that deserve a live `log`
/// message. It is thread safe, so any queue may append.
///
/// What goes in is the caller's choice. The ring cannot tell personal data from other text, so
/// callers must never log audio, images, transcripts or device identifiers (protocol invariants
/// 4 and 5). The ring only enforces the schema's length limits.
///
/// Shortcuts and limits:
/// - Lines keep the phone clock (µs). They are converted to the common clock when dumped, with
///   the offset of that moment, so a line logged before the first `clock.set` still gets a `t`
///   once the clock is synchronized, and `t` is `nil` only while it is not.
/// - `dropped` in a dump counts the lines the ring overwrote since it was created, not the lines
///   that `max_lines` or `min_level` left out (decision D15 in the conformance notes).
public final class LogRing: @unchecked Sendable {
    public static let defaultCapacity = 1000
    /// `max_lines` when the request does not say.
    public static let defaultDumpLines = 200
    /// Same limits as `LogEntry.validate()`: counted in Unicode code points.
    public static let maxSubsystemLength = 32
    public static let maxMessageLength = 1024

    public struct Record: Sendable, Equatable {
        /// 0 for the first line ever appended; it never repeats.
        public let index: UInt64
        /// Phone clock, microseconds.
        public let phoneUs: Int64
        public let level: LogLevel
        public let subsystem: String
        public let message: String
    }

    private let lock = NSLock()
    private let capacity: Int
    private var storage: [Record] = []
    /// Slot to overwrite next, once `storage` is full.
    private var nextSlot = 0
    private var total: UInt64 = 0
    /// Lines with an `index` below this were already offered to `takeLive`.
    private var liveCursor: UInt64 = 0

    public init(capacity: Int = LogRing.defaultCapacity) {
        self.capacity = max(1, capacity)
        storage.reserveCapacity(self.capacity)
    }

    /// Lines held now (at most `capacity`).
    public var count: Int {
        lock.lock()
        defer { lock.unlock() }
        return storage.count
    }

    /// Lines overwritten since the ring was created.
    public var dropped: Int {
        lock.lock()
        defer { lock.unlock() }
        return Int(total - UInt64(storage.count))
    }

    /// Adds a line. `subsystem` and `message` are cut to the protocol limits.
    public func append(_ level: LogLevel, subsystem: String, message: String, phoneUs: Int64) {
        let subsystem = Self.truncated(subsystem, to: Self.maxSubsystemLength)
        let message = Self.truncated(message, to: Self.maxMessageLength)
        lock.lock()
        defer { lock.unlock() }
        let record = Record(index: total, phoneUs: phoneUs, level: level, subsystem: subsystem, message: message)
        total += 1
        if storage.count < capacity {
            storage.append(record)
        } else {
            storage[nextSlot] = record
            nextSlot = (nextSlot + 1) % capacity
        }
    }

    /// The answer to `log.request`: the newest `max_lines` lines at or above `min_level`, oldest
    /// first.
    /// - Parameter offsetUs: Common clock = phone clock + offset, from the last `clock.set`; nil
    ///   before the first one.
    public func dump(_ request: LogRequest, offsetUs: Int64?) -> LogDump {
        let minSeverity = (request.minLevel ?? .info).severity
        let limit = min(max(request.maxLines ?? Self.defaultDumpLines, 1), Self.defaultCapacity)
        let (all, dropped) = snapshot()
        let selected = all.filter { $0.level.severity >= minSeverity }.suffix(limit)
        let lines = selected.map {
            LogLine(t: Self.commonMs(phoneUs: $0.phoneUs, offsetUs: offsetUs), level: $0.level, subsystem: $0.subsystem, message: $0.message)
        }
        return LogDump(lines: lines, dropped: dropped)
    }

    /// Lines appended since the last call (or since `skipLive()`) at or above `minLevel`, for a
    /// live `log` message. At most `limit` are returned, the newest ones; `skipped` counts the
    /// older matches that were left out (they stay in the ring for `log.request`).
    public func takeLive(minLevel: LogLevel = .warn, limit: Int = 10) -> (entries: [LogEntry], skipped: Int) {
        let (all, _) = snapshot()
        lock.lock()
        let cursor = liveCursor
        liveCursor = total
        lock.unlock()
        let matches = all.filter { $0.index >= cursor && $0.level.severity >= minLevel.severity }
        let kept = matches.suffix(max(0, limit))
        let entries = kept.map { LogEntry(level: $0.level, subsystem: $0.subsystem, message: $0.message) }
        return (entries, matches.count - kept.count)
    }

    /// Forget what happened before now for `takeLive`: a new connection does not replay history
    /// (the bridge can ask for it with `log.request`).
    public func skipLive() {
        lock.lock()
        liveCursor = total
        lock.unlock()
    }

    // MARK: - Helpers

    /// Oldest first, with the number of overwritten lines.
    private func snapshot() -> ([Record], Int) {
        lock.lock()
        defer { lock.unlock() }
        let ordered: [Record]
        if storage.count < capacity {
            ordered = storage
        } else {
            ordered = Array(storage[nextSlot...]) + Array(storage[..<nextSlot])
        }
        return (ordered, Int(total - UInt64(storage.count)))
    }

    static func truncated(_ text: String, to limit: Int) -> String {
        let scalars = text.unicodeScalars
        guard scalars.count > limit else { return text }
        return String(String.UnicodeScalarView(scalars.prefix(limit)))
    }

    static func commonMs(phoneUs: Int64, offsetUs: Int64?) -> Int64? {
        guard let offsetUs else { return nil }
        let (sum, overflow) = phoneUs.addingReportingOverflow(offsetUs)
        return overflow ? nil : max(0, sum / 1000)
    }
}
