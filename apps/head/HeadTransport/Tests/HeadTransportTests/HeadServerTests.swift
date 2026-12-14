import Foundation
import HeadCore
import Network
import XCTest

@testable import HeadTransport

/// A WebSocket client built on Network.framework that plays the bridge side. It talks to the
/// real server over the loopback interface.
final class LoopbackClient: @unchecked Sendable {
    enum Incoming: @unchecked Sendable {
        case text(Data)
        case binary(Data)
        case close(code: UInt16?)
    }

    private let connection: NWConnection
    private let queue = DispatchQueue(label: "head.transport.test.client")
    private let lock = NSLock()
    private var _incoming: [Incoming] = []
    private var _ready = false
    private var _failed = false
    private var _states: [String] = []

    /// Connection states seen so far, for failure messages.
    var stateLog: String { lock.locked { _states.joined(separator: " > ") } }

    init(port: UInt16) {
        let parameters = NWParameters.tcp
        let webSocket = NWProtocolWebSocket.Options()
        parameters.defaultProtocolStack.applicationProtocols.insert(webSocket, at: 0)
        // A URL endpoint gives the client a proper WebSocket request (host and path).
        connection = NWConnection(
            to: .url(URL(string: "ws://127.0.0.1:\(port)/head")!),
            using: parameters
        )
    }

    var incoming: [Incoming] { lock.locked { _incoming } }
    var isReady: Bool { lock.locked { _ready } }
    var hasFailed: Bool { lock.locked { _failed } }

    var texts: [Envelope] {
        incoming.compactMap { item in
            if case .text(let data) = item { return try? HeadCodec.decode(data) }
            return nil
        }
    }

    var closeCodes: [UInt16?] {
        incoming.compactMap { item -> UInt16?? in
            if case .close(let code) = item { return .some(code) }
            return nil
        }
    }

    func start() {
        connection.stateUpdateHandler = { [self] state in
            lock.locked { _states.append("\(state)") }
            switch state {
            case .ready:
                lock.locked { _ready = true }
                receiveNext()
            case .failed, .cancelled:
                lock.locked { _failed = true }
            default:
                break
            }
        }
        connection.start(queue: queue)
    }

    func stop() {
        connection.cancel()
    }

    func send(_ envelope: Envelope) throws {
        let data = try HeadCodec.encode(envelope)
        let metadata = NWProtocolWebSocket.Metadata(opcode: .text)
        let context = NWConnection.ContentContext(identifier: "test", metadata: [metadata])
        connection.send(content: data, contentContext: context, isComplete: true, completion: .idempotent)
    }

    private func receiveNext() {
        connection.receiveMessage { [self] data, context, _, error in
            if error != nil { return }
            let metadata = context?.protocolMetadata(definition: NWProtocolWebSocket.definition)
                as? NWProtocolWebSocket.Metadata
            switch metadata?.opcode {
            case .text:
                if let data { lock.locked { _incoming.append(.text(data)) } }
            case .binary:
                if let data { lock.locked { _incoming.append(.binary(data)) } }
            case .close:
                var code: UInt16?
                switch metadata?.closeCode {
                case .privateCode(let value): code = value
                default: code = nil
                }
                lock.locked { _incoming.append(.close(code: code)) }
                return
            default:
                break
            }
            receiveNext()
        }
    }
}

/// Owns the server and the clients of one test and shuts them down at the end.
final class Harness: @unchecked Sendable {
    let host = RecordingHost()
    private var server: HeadServer?
    private var clients: [LoopbackClient] = []

    func startServer() async throws -> UInt16 {
        let configuration = HeadServer.Configuration(
            role: .eyes,
            appVersion: "0.0.0-test",
            port: nil,
            advertise: false,
            tickMs: 20
        )
        let server = HeadServer(configuration: configuration, host: host)
        server.diagnostics = { print("[server] \($0)") }
        let portBox = PortBox()
        try server.start(onReady: { portBox.set($0) }, onFailure: { _ in })
        self.server = server
        let ready = await waitUntil { portBox.value != nil }
        XCTAssertTrue(ready, "server did not become ready")
        return try XCTUnwrap(portBox.value)
    }

    func connect(port: UInt16) async -> LoopbackClient {
        let client = LoopbackClient(port: port)
        clients.append(client)
        client.start()
        let ready = await waitUntil { client.isReady || client.hasFailed }
        XCTAssertTrue(ready, "client did not connect; states: \(client.stateLog)")
        return client
    }

    func shutdown() {
        clients.forEach { $0.stop() }
        clients = []
        server?.stop()
        server = nil
    }
}

final class HeadServerTests: XCTestCase {
    func testHandshakeClockSyncAndHeartbeatOverARealWebSocket() async throws {
        let harness = Harness()
        defer { harness.shutdown() }
        let host = harness.host
        let port = try await harness.startServer()
        let client = await harness.connect(port: port)

        // The server speaks first: hello.
        let gotHello = await waitUntil { client.texts.contains { $0.message.type == .hello } }
        XCTAssertTrue(gotHello)

        try client.send(
            Envelope(
                seq: 1,
                t: 0,
                message: .helloAck(HelloAck(proto: 1, role: .eyes, heartbeatMs: 500, linkTimeoutMs: 2000))
            )
        )
        try client.send(Envelope(seq: 2, t: 10, message: .clockPing(ClockPing(t0: 10))))

        let gotPong = await waitUntil { client.texts.contains { $0.message.type == .clockPong } }
        XCTAssertTrue(gotPong)
        let pong = try XCTUnwrap(client.texts.first { $0.message.type == .clockPong })
        XCTAssertEqual(pong.re, 2)

        try client.send(
            Envelope(seq: 3, t: 20, message: .clockSet(ClockSet(offsetUs: 1_000_000, rttMs: 1, errorMs: 0.5)))
        )
        let gotBeat = await waitUntil {
            client.texts.contains { envelope in
                if case .heartbeat(let body) = envelope.message { return body.clockSynced }
                return false
            }
        }
        XCTAssertTrue(gotBeat)
        XCTAssertEqual(host.clocks.count, 1)
    }

    func testSecondConnectionIsClosedWith4001AndTheFirstKeepsWorking() async throws {
        let harness = Harness()
        defer { harness.shutdown() }
        let port = try await harness.startServer()
        let first = await harness.connect(port: port)
        let gotHello = await waitUntil { first.texts.contains { $0.message.type == .hello } }
        XCTAssertTrue(gotHello)

        let second = await harness.connect(port: port)
        let closed = await waitUntil { !second.closeCodes.isEmpty }
        XCTAssertTrue(closed, "second connection was not closed")
        XCTAssertEqual(second.closeCodes.first ?? nil, 4001)
        XCTAssertFalse(second.texts.contains { $0.message.type == .hello }, "a rejected bridge gets no hello")

        // The first connection still gets answers.
        try first.send(Envelope(seq: 1, t: 0, message: .helloAck(HelloAck(proto: 1, role: .eyes))))
        try first.send(Envelope(seq: 2, t: 0, message: .clockPing(ClockPing(t0: 1))))
        let gotPong = await waitUntil { first.texts.contains { $0.message.type == .clockPong } }
        XCTAssertTrue(gotPong)
    }

    func testANewBridgeIsAcceptedAfterTheFirstOneLeaves() async throws {
        let harness = Harness()
        defer { harness.shutdown() }
        let host = harness.host
        let port = try await harness.startServer()
        let first = await harness.connect(port: port)
        let gotHello = await waitUntil { first.texts.contains { $0.message.type == .hello } }
        XCTAssertTrue(gotHello)

        first.stop()
        let safe = await waitUntil { host.causes.contains(.linkLost) }
        XCTAssertTrue(safe, "the host must enter the safe state when the bridge leaves")

        let second = await harness.connect(port: port)
        let gotSecondHello = await waitUntil { second.texts.contains { $0.message.type == .hello } }
        XCTAssertTrue(gotSecondHello)
    }

    func testSilentBridgeTriggersTheLinkTimeout() async throws {
        let harness = Harness()
        defer { harness.shutdown() }
        let host = harness.host
        let port = try await harness.startServer()
        let client = await harness.connect(port: port)
        _ = await waitUntil { client.texts.contains { $0.message.type == .hello } }
        try client.send(
            Envelope(
                seq: 1,
                t: 0,
                message: .helloAck(HelloAck(proto: 1, role: .eyes, linkTimeoutMs: 1000))
            )
        )
        // Nothing else: the default timeout is replaced by 1000 ms.
        let timedOut = await waitUntil(timeout: 4) { host.causes.contains(.linkTimeout) }
        XCTAssertTrue(timedOut)
    }
}

/// Collects values written from another queue.
final class OrderBox: @unchecked Sendable {
    private let lock = NSLock()
    private var _values: [Int] = []

    var values: [Int] { lock.locked { _values } }

    func append(_ value: Int) {
        lock.locked { _values.append(value) }
    }
}

final class HeadServerPerformTests: XCTestCase {
    func testPerformRunsTheWorkInOrderEvenBeforeTheServerStarts() async {
        let server = HeadServer(
            configuration: HeadServer.Configuration(role: .eyes, appVersion: "0.0.0-test", advertise: false),
            host: RecordingHost()
        )
        let box = OrderBox()
        server.perform { box.append(1) }
        server.perform { box.append(2) }
        server.perform { box.append(3) }
        let done = await waitUntil { box.values.count == 3 }
        XCTAssertTrue(done)
        XCTAssertEqual(box.values, [1, 2, 3])
    }
}

/// Carries the port from the listener callback to the test.
final class PortBox: @unchecked Sendable {
    private let lock = NSLock()
    private var _value: UInt16?

    var value: UInt16? { lock.locked { _value } }

    func set(_ port: UInt16) {
        lock.locked { _value = port }
    }
}
