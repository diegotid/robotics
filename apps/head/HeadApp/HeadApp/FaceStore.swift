import Combine
import Foundation
import SwiftUI
import HeadCore
import HeadFace

/// Owns the face model of this phone, its role and the local demo that stands in for the bridge
/// until the transport is wired to `FaceModel` (apply the `expression.set`, `gaze.set`, `blink`
/// and `mouth.track` bodies with `model.apply(_:)`, converting `at` to `model.clock()` time).
final class FaceStore: ObservableObject {
    let model = FaceModel(expression: .neutral)

    /// Which half of the face this phone draws. Stored on the phone; not an identifier.
    @Published var role: Role {
        didSet { defaults.set(role.rawValue, forKey: Keys.role) }
    }
    /// Manual fallback for the lower phone if iOS does not turn the interface by itself.
    @Published var rotate180: Bool {
        didSet { defaults.set(rotate180, forKey: Keys.rotate180) }
    }
    @Published var demo: Bool {
        didSet {
            defaults.set(demo, forKey: Keys.demo)
            demo ? startDemo() : stopDemo()
        }
    }
    @Published var autoBlink: Bool {
        didSet { model.autoBlink = autoBlink }
    }

    private enum Keys {
        static let role = "face.role"
        static let rotate180 = "face.rotate180"
        static let demo = "face.demo"
    }

    private let defaults = UserDefaults.standard
    private var demoTimer: Timer?
    private var demoStep = 0

    init() {
        let storedRole = UserDefaults.standard.string(forKey: Keys.role).flatMap(Role.init(rawValue:))
        role = storedRole ?? FaceStore.defaultRole()
        rotate180 = UserDefaults.standard.bool(forKey: Keys.rotate180)
        demo = UserDefaults.standard.object(forKey: Keys.demo) as? Bool ?? true
        autoBlink = true
        if demo { startDemo() }
    }

    /// The iPhone 6s is the lower phone (mouth); anything else starts as the eyes. The model
    /// string is read locally to pick a default and is never sent anywhere.
    private static func defaultRole() -> Role {
        var info = utsname()
        uname(&info)
        let machine = withUnsafeBytes(of: &info.machine) { raw in
            String(decoding: raw.prefix(while: { $0 != 0 }), as: UTF8.self)
        }
        return machine == "iPhone8,1" ? .mouth : .eyes
    }

    // MARK: Manual control (setup panel)

    func show(_ expression: HeadCore.Expression) {
        model.setExpression(expression, transitionMs: 400)
    }

    // MARK: Demo

    private static let demoSequence: [HeadCore.Expression] = [
        .happy, .surprise, .happy, .sad, .listening, .wink, .angry, .sleepy, .neutral,
    ]
    private static let demoGazes: [(Double, Double)] = [
        (0, 0), (30, 10), (-30, 0), (0, -15), (20, 15), (-20, -10),
    ]

    private func startDemo() {
        demoTimer?.invalidate()
        demoStep = 0
        runDemoStep()
        demoTimer = Timer.scheduledTimer(withTimeInterval: 2.5, repeats: true) { [weak self] _ in
            self?.runDemoStep()
        }
    }

    private func stopDemo() {
        demoTimer?.invalidate()
        demoTimer = nil
        model.clearMouthTrack()
        model.setGaze(yawDeg: 0, pitchDeg: 0, transitionMs: 300)
    }

    private func runDemoStep() {
        let expression = Self.demoSequence[demoStep % Self.demoSequence.count]
        let gaze = Self.demoGazes[demoStep % Self.demoGazes.count]
        model.setExpression(expression, transitionMs: 450)
        if role == .eyes {
            model.setGaze(yawDeg: gaze.0, pitchDeg: gaze.1, convergeM: demoStep % 4 == 3 ? 0.4 : nil, transitionMs: 350)
        }
        // Every third step the mouth "speaks" with a synthetic level track.
        if role == .mouth, demoStep % 3 == 0 {
            let levels = (0..<50).map { i in
                0.55 + 0.45 * sin(Double(i) * 0.9) * sin(Double(i) * 0.23 + 1)
            }
            model.addMouthTrack(levels: levels, stepMs: 40, startAt: model.clock() + 0.3)
        }
        demoStep += 1
    }
}
