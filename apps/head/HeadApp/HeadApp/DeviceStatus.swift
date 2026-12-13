import Foundation
import HeadCore
import UIKit

/// Battery and thermal state for the heartbeat. UIKit wants the battery read on the main thread
/// and the heartbeat is built on the transport queue, so the main thread refreshes a cached
/// value every few seconds and `snapshot()` reads it from anywhere.
nonisolated final class DeviceStatus: @unchecked Sendable {
    struct Snapshot: Sendable, Equatable {
        var batteryLevel: Double?
        var batteryState: BatteryState
        var thermal: ThermalLevel
    }

    private let lock = NSLock()
    private var battery: (level: Double?, state: BatteryState) = (nil, .unknown)
    private var timer: Timer?

    @MainActor
    func start() {
        UIDevice.current.isBatteryMonitoringEnabled = true
        refresh()
        timer?.invalidate()
        timer = Timer.scheduledTimer(withTimeInterval: 5, repeats: true) { [weak self] _ in
            Task { @MainActor in self?.refresh() }
        }
    }

    @MainActor
    func stop() {
        timer?.invalidate()
        timer = nil
    }

    @MainActor
    private func refresh() {
        let device = UIDevice.current
        let level = device.batteryLevel < 0 ? nil : Double(device.batteryLevel)
        let state: BatteryState
        switch device.batteryState {
        case .unplugged: state = .unplugged
        case .charging: state = .charging
        case .full: state = .full
        default: state = .unknown
        }
        lock.lock()
        battery = (level, state)
        lock.unlock()
    }

    func snapshot() -> Snapshot {
        lock.lock()
        let current = battery
        lock.unlock()
        return Snapshot(batteryLevel: current.level, batteryState: current.state, thermal: Self.thermalLevel())
    }

    private static func thermalLevel() -> ThermalLevel {
        switch ProcessInfo.processInfo.thermalState {
        case .nominal: return .nominal
        case .fair: return .fair
        case .serious: return .serious
        case .critical: return .critical
        @unknown default: return .nominal
        }
    }
}
