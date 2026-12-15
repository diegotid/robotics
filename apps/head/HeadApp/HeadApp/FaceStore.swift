import Combine
import Foundation
import SwiftUI
import HeadCore
import HeadFace

/// Owns the face model of this phone, its role, the link to the bridge (`HeadLink`) and the
/// local demo for the bench. The demo stops by itself when a bridge connects, because both
/// would fight over the same face.
final class FaceStore: ObservableObject {
    /// Its clock is `PhoneClock`, the one the transport uses, so the host converts `at` to the
    /// model's time with the offset of `clock.set` alone.
    let model = FaceModel(expression: .neutral, clock: { PhoneClock.nowSeconds() })

    /// Which half of the face this phone draws. Stored on the phone; not an identifier.
    @Published var role: Role {
        didSet {
            defaults.set(role.rawValue, forKey: Keys.role)
            if role != oldValue { link?.start(role: role) }
        }
    }
    /// One line for the setup panel: where the server listens, or why it failed.
    @Published var linkStatus = "Not started"
    /// One line about the audio engine (idle or running). Nothing here says anything about what
    /// was heard: the microphone is closed until the bridge opens it.
    @Published var audioStatus = "Audio idle"
    /// Manual fallback for the lower phone if iOS does not turn the interface by itself.
    @Published var rotate180: Bool {
        didSet { defaults.set(rotate180, forKey: Keys.rotate180) }
    }
    @Published var demo: Bool {
        didSet {
            if persistDemo { defaults.set(demo, forKey: Keys.demo) }
            demo ? startDemo() : stopDemo()
        }
    }
    @Published var autoBlink: Bool {
        didSet { model.autoBlink = autoBlink }
    }
    /// Debug switch: draw the detected face boxes over the screen. It is not stored, so the
    /// robot never starts with it on. It does not turn the camera on: only the bridge does.
    @Published var showFaceBoxes = false {
        didSet {
            link?.setOverlay(enabled: showFaceBoxes)
            if !showFaceBoxes { debugFaces.faces = [] }
        }
    }
    /// The faces of the last frame (metadata only, in memory) and the camera status line.
    let debugFaces = DebugFacesModel()

    private enum Keys {
        static let role = "face.role"
        static let rotate180 = "face.rotate180"
        static let demo = "face.demo"
    }

    private let defaults = UserDefaults.standard
    private var demoTimer: Timer?
    private var demoStep = 0
    private var persistDemo = true
    private var link: HeadLink?

    init() {
        let storedRole = UserDefaults.standard.string(forKey: Keys.role).flatMap(Role.init(rawValue:))
        role = storedRole ?? FaceStore.defaultRole()
        rotate180 = UserDefaults.standard.bool(forKey: Keys.rotate180)
        demo = UserDefaults.standard.object(forKey: Keys.demo) as? Bool ?? true
        autoBlink = true
        if demo { startDemo() }

        link = HeadLink(
            model: model,
            debugFaces: debugFaces,
            onBridgeConnected: { [weak self] in
                Task { @MainActor in self?.bridgeConnected() }
            },
            onStatus: { [weak self] text in
                Task { @MainActor in self?.linkStatus = text }
            },
            onAudioStatus: { [weak self] text in
                Task { @MainActor in self?.audioStatus = text }
            }
        )
        link?.start(role: role)
    }

    /// Bench control: plays a local sound without the bridge (it must work with the link down).
    func playTestSound(_ id: String) {
        link?.playTestSound(id: id)
    }

    /// The iPhone 6s is the lower phone (mouth); anything else starts as the eyes. The model
    /// identifier is read locally to pick a default and is never sent anywhere.
    private static func defaultRole() -> Role {
        DeviceInfo.machineIdentifier() == "iPhone8,1" ? .mouth : .eyes
    }

    /// A bridge took over the face: stop the demo without changing the stored preference.
    private func bridgeConnected() {
        guard demo else { return }
        persistDemo = false
        demo = false
        persistDemo = true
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
