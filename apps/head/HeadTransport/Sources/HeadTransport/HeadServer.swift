import Foundation
import HeadCore
import Network

/// WebSocket server of the head app, with the Bonjour advertisement of `head-protocol.md`,
/// section 2, and the one-connection rule of section 6.
///
/// Everything runs on one serial queue. The host is called on that queue.
///
/// Known limitation: Network.framework does not expose the request path to a server, so the
/// app cannot refuse a path other than `/head`. The bridge always connects to `/head`; any
/// other path would also be accepted. `docs/software/head-protocol.md` should be read with
/// this in mind.
public final class HeadServer: @unchecked Sendable {
    public struct Configuration: Sendable {
        /// Bonjour service type.
        public static let serviceType = "_robohead._tcp"

        public var role: Role
        /// `app` key of the TXT record.
        public var appVersion: String
        /// Bonjour instance name; nil lets the system use the device name.
        public var serviceName: String?
        /// TCP port; nil lets the system choose one (read it from `onReady`).
        public var port: UInt16?
        /// Turn off for tests that must not publish on the local network.
        public var advertise: Bool
        /// Period of `SessionDriver.tick()`. Must stay at or below 100 ms.
        public var tickMs: Int

        public init(
            role: Role,
            appVersion: String,
            serviceName: String? = nil,
            port: UInt16? = nil,
            advertise: Bool = true,
            tickMs: Int = 50
        ) {
            self.role = role
            self.appVersion = appVersion
            self.serviceName = serviceName
            self.port = port
            self.advertise = advertise
            self.tickMs = min(tickMs, 100)
        }
    }

    /// TXT record keys: `role`, `proto` (supported majors, comma separated) and `app`.
    public static func txtRecord(role: Role, protocols: [Int], appVersion: String) -> [String: String] {
        [
            "role": role.rawValue,
            "proto": protocols.map(String.init).joined(separator: ","),
            "app": appVersion,
        ]
    }

    private let configuration: Configuration
    private let host: SessionHost
    private let phoneClockUs: @Sendable () -> Int64
    private let queue = DispatchQueue(label: "head.transport.server")

    /// Optional trace of listener and connection states, for tests and debugging. Set it
    /// before `start`. It runs on the server queue and must not block.
    public var diagnostics: (@Sendable (String) -> Void)?

    // Touched only on `queue`.
    private var listener: NWListener?
    private var active: Connection?

    /// - Parameter phoneClockUs: Monotonic phone clock in microseconds. The default is
    ///   `DispatchTime.now().uptimeNanoseconds / 1000`.
    public init(
        configuration: Configuration,
        host: SessionHost,
        phoneClockUs: @escaping @Sendable () -> Int64 = {
            Int64(DispatchTime.now().uptimeNanoseconds / 1000)
        }
    ) {
        self.configuration = configuration
        self.host = host
        self.phoneClockUs = phoneClockUs
    }

    /// Starts listening. `onReady` receives the TCP port once the listener is ready.
    /// `onFailure` runs if the listener fails (for example when the port is taken).
    public func start(
        onReady: @escaping @Sendable (UInt16) -> Void,
        onFailure: @escaping @Sendable (Error) -> Void = { _ in }
    ) throws {
        let parameters = NWParameters.tcp
        let webSocket = NWProtocolWebSocket.Options()
        webSocket.autoReplyPing = true
        webSocket.maximumMessageSize = BinaryFrame.maxFrameBytes
        // Accept every handshake explicitly; no subprotocol is negotiated.
        webSocket.setClientRequestHandler(queue) { _, _ in
            NWProtocolWebSocket.Response(status: .accept, subprotocol: nil)
        }
        parameters.defaultProtocolStack.applicationProtocols.insert(webSocket, at: 0)

        let listener: NWListener
        if let port = configuration.port {
            guard let nwPort = NWEndpoint.Port(rawValue: port) else {
                throw ProtocolError(code: ErrorCode.invalidField, message: "invalid port")
            }
            listener = try NWListener(using: parameters, on: nwPort)
        } else {
            listener = try NWListener(using: parameters)
        }

        if configuration.advertise {
            let txt = NWTXTRecord(
                HeadServer.txtRecord(role: configuration.role, protocols: [1], appVersion: configuration.appVersion)
            )
            listener.service = NWListener.Service(
                name: configuration.serviceName,
                type: Configuration.serviceType,
                domain: nil,
                txtRecord: txt
            )
        }

        let trace = diagnostics
        listener.stateUpdateHandler = { state in
            trace?("listener \(state)")
            switch state {
            case .ready:
                if let port = listener.port?.rawValue {
                    onReady(port)
                }
            case .failed(let error):
                onFailure(error)
            default:
                break
            }
        }
        listener.newConnectionHandler = { [self] connection in
            trace?("new connection")
            accept(connection)
        }

        queue.sync { self.listener = listener }
        listener.start(queue: queue)
    }

    public func stop() {
        queue.async { [self] in
            listener?.cancel()
            listener = nil
            active?.finish(closeCode: nil)
        }
    }

    /// Runs `work` later on the server queue, in the order of the calls. That queue is the only
    /// place where the `SessionDriver` of the host may be used, so a part of the app that lives on
    /// another queue (the camera, which sends `faces`) hands its work over with this method.
    public func perform(_ work: @escaping @Sendable () -> Void) {
        queue.async(execute: work)
    }

    // MARK: - Connections (queue-confined)

    private func accept(_ nwConnection: NWConnection) {
        if active != nil {
            reject(nwConnection)
            return
        }
        let connection = Connection(
            nwConnection: nwConnection,
            host: host,
            phoneClockUs: phoneClockUs,
            tickMs: configuration.tickMs,
            queue: queue,
            trace: diagnostics,
            onEnded: { [self] ended in
                if active === ended { active = nil }
            }
        )
        active = connection
        connection.start()
    }

    /// A second bridge: complete the WebSocket handshake, say 4001 and hang up.
    private func reject(_ nwConnection: NWConnection) {
        nwConnection.stateUpdateHandler = { [queue] state in
            switch state {
            case .ready:
                Connection.sendClose(on: nwConnection, code: ErrorCode.closeBusy, queue: queue)
                nwConnection.stateUpdateHandler = nil
            case .failed, .cancelled:
                nwConnection.stateUpdateHandler = nil
            default:
                break
            }
        }
        nwConnection.start(queue: queue)
    }
}

// MARK: - Connection

/// One accepted bridge. Confined to the server queue.
final class Connection: SessionOutput, @unchecked Sendable {
    private let nwConnection: NWConnection
    private let queue: DispatchQueue
    private let tickMs: Int
    private let trace: (@Sendable (String) -> Void)?
    private let onEnded: @Sendable (Connection) -> Void
    private var driver: SessionDriver?
    private var timer: DispatchSourceTimer?
    private var ended = false

    init(
        nwConnection: NWConnection,
        host: SessionHost,
        phoneClockUs: @escaping @Sendable () -> Int64,
        tickMs: Int,
        queue: DispatchQueue,
        trace: (@Sendable (String) -> Void)?,
        onEnded: @escaping @Sendable (Connection) -> Void
    ) {
        self.trace = trace
        self.nwConnection = nwConnection
        self.queue = queue
        self.tickMs = tickMs
        self.onEnded = onEnded
        self.driver = SessionDriver(output: self, host: host, phoneClockUs: phoneClockUs)
    }

    func start() {
        nwConnection.stateUpdateHandler = { [self] state in
            trace?("connection \(state)")
            switch state {
            case .ready:
                driver?.connectionOpened()
                startTimer()
                receiveNext()
            case .failed, .cancelled:
                finish(closeCode: nil)
            default:
                break
            }
        }
        nwConnection.start(queue: queue)
    }

    /// Ends the connection once. With a close code, sends a close frame first.
    func finish(closeCode: Int?) {
        guard !ended else { return }
        ended = true
        timer?.cancel()
        timer = nil
        driver?.connectionClosed()
        driver = nil
        nwConnection.stateUpdateHandler = nil
        if let closeCode {
            Connection.sendClose(on: nwConnection, code: closeCode, queue: queue)
        } else {
            nwConnection.cancel()
        }
        onEnded(self)
    }

    private func startTimer() {
        let timer = DispatchSource.makeTimerSource(queue: queue)
        timer.schedule(deadline: .now() + .milliseconds(tickMs), repeating: .milliseconds(tickMs))
        timer.setEventHandler { [self] in
            driver?.tick()
        }
        timer.resume()
        self.timer = timer
    }

    private func receiveNext() {
        nwConnection.receiveMessage { [self] data, context, _, error in
            if error != nil {
                finish(closeCode: nil)
                return
            }
            let metadata = context?.protocolMetadata(definition: NWProtocolWebSocket.definition)
                as? NWProtocolWebSocket.Metadata
            switch metadata?.opcode {
            case .text:
                if let data { driver?.receive(text: data) }
            case .binary:
                driver?.receive(binary: data ?? Data())
            case .close:
                finish(closeCode: nil)
                return
            default:
                break  // ping and pong are answered by the stack
            }
            if !ended { receiveNext() }
        }
    }

    // MARK: SessionOutput

    func sendText(_ data: Data) {
        send(data, opcode: .text)
    }

    func sendBinary(_ data: Data) {
        send(data, opcode: .binary)
    }

    func close(code: Int, reason: String) {
        // The WebSocket API of Network.framework cannot carry a close reason.
        finish(closeCode: code)
    }

    private func send(_ data: Data, opcode: NWProtocolWebSocket.Opcode) {
        guard !ended else { return }
        let metadata = NWProtocolWebSocket.Metadata(opcode: opcode)
        let context = NWConnection.ContentContext(identifier: "head", metadata: [metadata])
        nwConnection.send(content: data, contentContext: context, isComplete: true, completion: .idempotent)
    }

    /// Sends a close frame, then drops the TCP connection shortly after so the peer can read it.
    static func sendClose(on nwConnection: NWConnection, code: Int, queue: DispatchQueue) {
        let metadata = NWProtocolWebSocket.Metadata(opcode: .close)
        if (4000...4999).contains(code) {
            metadata.closeCode = .privateCode(UInt16(code))
        } else {
            metadata.closeCode = .protocolCode(.normalClosure)
        }
        let context = NWConnection.ContentContext(identifier: "close", metadata: [metadata])
        nwConnection.send(
            content: nil,
            contentContext: context,
            isComplete: true,
            completion: .contentProcessed { _ in
                queue.asyncAfter(deadline: .now() + .milliseconds(150)) {
                    nwConnection.cancel()
                }
            }
        )
    }
}
