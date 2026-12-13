import Foundation
import HeadCore
import XCTest

@testable import HeadTransport

/// Manual phone clock in microseconds.
final class ManualClock: @unchecked Sendable {
    private let lock = NSLock()
    private var value: Int64

    init(startMs: Int64 = 1_000) {
        value = startMs * 1000
    }

    var us: Int64 {
        lock.lock()
        defer { lock.unlock() }
        return value
    }

    func advance(ms: Int64) {
        lock.lock()
        value += ms * 1000
        lock.unlock()
    }
}

/// Records what the driver writes.
final class FakeOutput: SessionOutput {
    var texts: [Data] = []
    var binaries: [Data] = []
    var closes: [(code: Int, reason: String)] = []

    func sendText(_ data: Data) { texts.append(data) }
    func sendBinary(_ data: Data) { binaries.append(data) }
    func close(code: Int, reason: String) { closes.append((code, reason)) }

    /// Messages sent so far, decoded. Decoding uses the bridge-side rules of the codec, which
    /// accept every message type, so app-to-bridge messages decode too.
    func envelopes() throws -> [Envelope] {
        try texts.map { try HeadCodec.decode($0) }
    }
}

/// Records the calls of the session. Used from one queue at a time, as in production.
final class RecordingHost: SessionHost, @unchecked Sendable {
    private let lock = NSLock()
    private var _events: [String] = []
    private var _executed: [Envelope] = []
    private var _binaries: [BinaryFrame] = []
    private var _clocks: [ClockSet] = []
    private var _causes: [SafeStateCause] = []
    private var _drivers: [SessionDriver] = []

    /// Drivers received by `sessionOpened`, one per connection. Kept out of `events` so the
    /// exact event lists asserted by older tests do not change.
    var drivers: [SessionDriver] { lock.locked { _drivers } }
    var events: [String] { lock.locked { _events } }
    var executed: [Envelope] { lock.locked { _executed } }
    var binaries: [BinaryFrame] { lock.locked { _binaries } }
    var clocks: [ClockSet] { lock.locked { _clocks } }
    var causes: [SafeStateCause] { lock.locked { _causes } }

    private func record(_ event: String) {
        lock.locked { _events.append(event) }
    }

    func sessionOpened(driver: SessionDriver) {
        lock.locked { _drivers.append(driver) }
    }

    func makeHello() -> Hello {
        Hello(
            role: .eyes,
            appVersion: "0.0.0-test",
            iosVersion: "15.8",
            model: "iPhone 7",
            capabilities: [.cameraFront, .mic, .speaker, .displayEyes],
            profileExpires: nil
        )
    }

    func makeHeartbeat(clockSynced: Bool) -> Heartbeat {
        Heartbeat(
            batteryLevel: 0.8,
            batteryState: .charging,
            thermal: .nominal,
            fps: 0,
            micOpen: false,
            clockSynced: clockSynced,
            video: .off
        )
    }

    func sessionConfigured(_ parameters: SessionParameters) { record("configured") }

    func sessionApplied(clock: ClockSet) {
        lock.locked { _clocks.append(clock) }
        record("clock")
    }

    func sessionEnteredSafeState(_ cause: SafeStateCause) {
        lock.locked { _causes.append(cause) }
        record("safe")
    }

    func sessionLeftSafeState() { record("unsafe") }

    func sessionExecute(_ envelope: Envelope) {
        lock.locked { _executed.append(envelope) }
        record("execute")
    }

    func sessionPeerError(code: Int, message: String) { record("peer-error \(code)") }

    func sessionReceived(binary frame: BinaryFrame) {
        lock.locked { _binaries.append(frame) }
        record("binary")
    }
}

/// Polls until `condition` holds or `timeout` seconds pass.
func waitUntil(timeout: TimeInterval = 5, _ condition: @Sendable () -> Bool) async -> Bool {
    let deadline = Date().addingTimeInterval(timeout)
    while Date() < deadline {
        if condition() { return true }
        try? await Task.sleep(nanoseconds: 10_000_000)
    }
    return condition()
}

extension NSLock {
    /// `NSLock.withLock` needs macOS 13; the package targets macOS 12.
    func locked<T>(_ body: () -> T) -> T {
        lock()
        defer { unlock() }
        return body()
    }
}
