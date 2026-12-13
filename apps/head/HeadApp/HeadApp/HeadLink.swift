import Foundation
import HeadCore
import HeadFace
import HeadTransport

/// Starts and stops the network side of the head: one `HeadServer` for the role of this phone,
/// with a `HeadSessionHost` that draws on the face model. Main thread only.
final class HeadLink {
    private let model: FaceModel
    private let status = DeviceStatus()
    private let onBridgeConnected: @Sendable () -> Void
    private let onStatus: @Sendable (String) -> Void
    private var server: HeadServer?

    /// - Parameters:
    ///   - onBridgeConnected: A bridge completed `hello.ack`. It runs on the transport queue.
    ///   - onStatus: One-line state for the setup panel. It runs on any queue.
    init(
        model: FaceModel,
        onBridgeConnected: @escaping @Sendable () -> Void,
        onStatus: @escaping @Sendable (String) -> Void
    ) {
        self.model = model
        self.onBridgeConnected = onBridgeConnected
        self.onStatus = onStatus
    }

    /// Listens as `role`. Calling it again replaces the server (for a role change at the bench).
    func start(role: Role) {
        stop()
        status.start()
        let host = HeadSessionHost(
            role: role,
            model: model,
            status: status,
            onBridgeConnected: onBridgeConnected
        )
        let server = HeadServer(
            configuration: .init(role: role, appVersion: DeviceInfo.appVersion),
            host: host,
            phoneClockUs: PhoneClock.nowUs
        )
        let onStatus = self.onStatus
        do {
            try server.start(
                onReady: { port in onStatus("Listening as \(role.rawValue) on port \(port)") },
                onFailure: { error in onStatus("Server failed: \(error.localizedDescription)") }
            )
            self.server = server
            onStatus("Starting as \(role.rawValue)")
        } catch {
            onStatus("Server did not start: \(error.localizedDescription)")
        }
    }

    func stop() {
        server?.stop()
        server = nil
        status.stop()
    }
}
