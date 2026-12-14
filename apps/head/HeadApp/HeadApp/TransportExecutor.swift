import Foundation
import HeadTransport

/// Lets a part of the app that lives on its own queue (the camera) run work on the queue of the
/// `HeadServer`, the only queue where the `SessionDriver` may be used. It exists because the
/// host is created before the server: the host and the camera code get this object first and
/// `HeadLink` attaches the server to it afterwards.
nonisolated final class TransportExecutor: @unchecked Sendable {
    private let lock = NSLock()
    private weak var server: HeadServer?

    func attach(_ server: HeadServer?) {
        lock.lock()
        self.server = server
        lock.unlock()
    }

    /// Runs `work` on the server queue, in call order. Does nothing once the server is gone.
    func perform(_ work: @escaping @Sendable () -> Void) {
        lock.lock()
        let server = self.server
        lock.unlock()
        server?.perform(work)
    }
}
