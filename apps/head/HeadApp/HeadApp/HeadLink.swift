import Foundation
import HeadCore
import HeadFace
import HeadTransport

/// Starts and stops the network side of the head: one `HeadServer` for the role of this phone,
/// with a `HeadSessionHost` that draws on the face model and a `PerceptionController` for the
/// camera. Main thread only.
final class HeadLink {
    private let model: FaceModel
    private let debugFaces: DebugFacesModel
    private let status = DeviceStatus()
    private let onBridgeConnected: @Sendable () -> Void
    private let onStatus: @Sendable (String) -> Void
    private var server: HeadServer?
    private var perception: PerceptionController?
    private var overlayEnabled = false

    /// - Parameters:
    ///   - debugFaces: Where the faces of the last frame and the camera status are shown. It
    ///     holds metadata only.
    ///   - onBridgeConnected: A bridge completed `hello.ack`. It runs on the transport queue.
    ///   - onStatus: One-line state for the setup panel. It runs on any queue.
    init(
        model: FaceModel,
        debugFaces: DebugFacesModel,
        onBridgeConnected: @escaping @Sendable () -> Void,
        onStatus: @escaping @Sendable (String) -> Void
    ) {
        self.model = model
        self.debugFaces = debugFaces
        self.onBridgeConnected = onBridgeConnected
        self.onStatus = onStatus
    }

    /// Listens as `role`. Calling it again replaces the server (for a role change at the bench).
    func start(role: Role) {
        stop()
        status.start()

        let transport = TransportExecutor()
        let debugFaces = self.debugFaces
        let perception = PerceptionController(
            role: role,
            transport: transport,
            publishFaces: { faces in
                Task { @MainActor in debugFaces.faces = faces }
            },
            publishStatus: { text in
                Task { @MainActor in debugFaces.cameraStatus = text }
            }
        )
        perception.setOverlayEnabled(overlayEnabled)
        self.perception = perception

        let host = HeadSessionHost(
            role: role,
            model: model,
            status: status,
            mediaStatus: { perception.mediaStatus() },
            responders: [perception],
            perception: perception,
            onBridgeConnected: onBridgeConnected
        )
        let server = HeadServer(
            configuration: .init(role: role, appVersion: DeviceInfo.appVersion),
            host: host,
            phoneClockUs: PhoneClock.nowUs
        )
        transport.attach(server)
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
        // The camera first: it must not outlive the link.
        perception?.shutdown()
        perception = nil
        server?.stop()
        server = nil
        status.stop()
    }

    /// Turns the boxes of the debug overlay on or off. The camera is not touched: only the bridge
    /// turns it on.
    func setOverlay(enabled: Bool) {
        overlayEnabled = enabled
        perception?.setOverlayEnabled(enabled)
    }
}
