import Foundation
import HeadCore

/// Everything the renderer needs for one video frame.
public struct FaceFrame: Equatable, Sendable {
    public var leftEye: EyeShape
    public var rightEye: EyeShape
    public var gaze: GazeState
    /// 0 (open) to 1 (closed).
    public var blink: Double
    /// The mouth with the voice level already applied.
    public var mouth: MouthShape
}

/// State of the face of one phone. It holds both the eyes and the mouth; the view of each phone
/// draws only its own part, so the same model serves both roles.
///
/// Not thread safe: call everything from the main thread. Times are seconds on the monotonic
/// clock given to `init` (by default `ProcessInfo.systemUptime`). The protocol's common-clock
/// `at` values must be converted to this clock by the caller.
public final class FaceModel {
    public static let defaultExpressionTransitionMs = 150
    public static let defaultGazeTransitionMs = 80
    public static let defaultBlinkMs = 150

    public let clock: () -> TimeInterval
    /// Blinks now and then by itself while true.
    public var autoBlink: Bool

    public private(set) var expression: HeadCore.Expression

    private var leftEye: Timeline<EyeShape>
    private var rightEye: Timeline<EyeShape>
    private var mouth: Timeline<MouthShape>
    private var gaze: Timeline<GazeState>
    private var requestedGaze = GazeState()

    private struct BlinkEvent {
        var start: TimeInterval
        var duration: TimeInterval
    }
    private var blinks: [BlinkEvent] = []
    private var nextAutoBlink: TimeInterval?
    private let random: () -> Double

    private struct TrackSegment {
        var start: TimeInterval
        var step: TimeInterval
        var levels: [Double]
        var end: TimeInterval { start + step * Double(levels.count) }
    }
    private var tracks: [TrackSegment] = []
    private var speechLevel = 0.0
    private var lastFrameTime: TimeInterval?

    /// - Parameters:
    ///   - random: Returns a number in 0..<1. Injected so tests are deterministic.
    public init(
        expression: HeadCore.Expression = .neutral,
        autoBlink: Bool = true,
        clock: @escaping () -> TimeInterval = { ProcessInfo.processInfo.systemUptime },
        random: @escaping () -> Double = { Double.random(in: 0..<1) }
    ) {
        self.expression = expression
        self.autoBlink = autoBlink
        self.clock = clock
        self.random = random
        leftEye = Timeline(ExpressionLibrary.eye(expression, side: .left))
        rightEye = Timeline(ExpressionLibrary.eye(expression, side: .right))
        mouth = Timeline(ExpressionLibrary.mouth(expression))
        gaze = Timeline(GazeState(yawDeg: ExpressionLibrary.gazeBiasYawDeg(expression)))
    }

    // MARK: Commands

    /// `expression.set`. `startAt` is a time on this model's clock; nil means now.
    public func setExpression(_ new: HeadCore.Expression, transitionMs: Int? = nil, startAt: TimeInterval? = nil) {
        let start = startAt ?? clock()
        let duration = Double(transitionMs ?? Self.defaultExpressionTransitionMs) / 1000
        expression = new
        leftEye.go(to: ExpressionLibrary.eye(new, side: .left), start: start, duration: duration)
        rightEye.go(to: ExpressionLibrary.eye(new, side: .right), start: start, duration: duration)
        mouth.go(to: ExpressionLibrary.mouth(new), start: start, duration: duration)
        // The expression's own gaze bias moves with it.
        retarget(gaze: requestedGaze, start: start, duration: duration)
    }

    /// `gaze.set`.
    public func setGaze(
        yawDeg: Double, pitchDeg: Double, convergeM: Double? = nil,
        transitionMs: Int? = nil, startAt: TimeInterval? = nil
    ) {
        let start = startAt ?? clock()
        let duration = Double(transitionMs ?? Self.defaultGazeTransitionMs) / 1000
        let convergence = convergeM.map { 1 / max(0.2, $0) } ?? 0
        requestedGaze = GazeState(yawDeg: yawDeg, pitchDeg: pitchDeg, convergence: convergence)
        retarget(gaze: requestedGaze, start: start, duration: duration)
    }

    /// `blink`.
    public func blink(durationMs: Int? = nil, startAt: TimeInterval? = nil) {
        let start = startAt ?? clock()
        let duration = Double(durationMs ?? Self.defaultBlinkMs) / 1000
        blinks.append(BlinkEvent(start: start, duration: duration))
    }

    /// `mouth.track`. `startAt` is the time of the first level on this model's clock.
    public func addMouthTrack(levels: [Double], stepMs: Int? = nil, startAt: TimeInterval) {
        guard !levels.isEmpty else { return }
        let step = Double(stepMs ?? 40) / 1000
        tracks.append(TrackSegment(start: startAt, step: step, levels: levels))
    }

    /// Stops the mouth following the voice (utterance cancelled, safe state).
    public func clearMouthTrack() {
        tracks.removeAll()
    }

    // MARK: Protocol messages

    public func apply(_ body: ExpressionSet, startAt: TimeInterval? = nil) {
        setExpression(body.name, transitionMs: body.transitionMs, startAt: startAt)
    }

    public func apply(_ body: GazeSet, startAt: TimeInterval? = nil) {
        setGaze(
            yawDeg: body.yawDeg, pitchDeg: body.pitchDeg, convergeM: body.convergeM,
            transitionMs: body.transitionMs, startAt: startAt
        )
    }

    public func apply(_ body: Blink, startAt: TimeInterval? = nil) {
        blink(durationMs: body.durationMs, startAt: startAt)
    }

    public func apply(_ body: MouthTrack, startAt: TimeInterval) {
        addMouthTrack(levels: body.levels, stepMs: body.stepMs, startAt: startAt)
    }

    // MARK: Frame

    /// The face at time `t`. Call it once per video frame with increasing times.
    public func frame(at t: TimeInterval) -> FaceFrame {
        scheduleAutoBlink(at: t)
        updateSpeech(at: t)
        prune(at: t)

        let blinkValue = blinks
            .map { event -> Double in
                let p = (t - event.start) / max(0.001, event.duration)
                return p > 0 && p < 1 ? sin(Double.pi * p) : 0
            }
            .max() ?? 0

        return FaceFrame(
            leftEye: leftEye.value(at: t),
            rightEye: rightEye.value(at: t),
            gaze: gaze.value(at: t),
            blink: blinkValue,
            mouth: mouth.value(at: t).speaking(level: speechLevel)
        )
    }

    /// True when the face is still and nothing is scheduled: the renderer may slow down.
    public func isIdle(at t: TimeInterval) -> Bool {
        leftEye.isSettled(at: t) && rightEye.isSettled(at: t) && mouth.isSettled(at: t)
            && gaze.isSettled(at: t) && blinks.isEmpty && tracks.isEmpty && speechLevel < 0.001
            && !autoBlink
    }

    // MARK: Private

    private func retarget(gaze requested: GazeState, start: TimeInterval, duration: TimeInterval) {
        var target = requested
        target.yawDeg += ExpressionLibrary.gazeBiasYawDeg(expression)
        gaze.go(to: target, start: start, duration: duration)
    }

    private func scheduleAutoBlink(at t: TimeInterval) {
        guard autoBlink else {
            nextAutoBlink = nil
            return
        }
        guard let next = nextAutoBlink else {
            nextAutoBlink = t + 2.5 + 3.5 * random()
            return
        }
        if t >= next {
            blink(startAt: t)
            nextAutoBlink = t + 2.5 + 3.5 * random()
        }
    }

    private func targetSpeechLevel(at t: TimeInterval) -> Double {
        var level = 0.0
        for track in tracks where t >= track.start && t < track.end {
            let position = (t - track.start) / track.step
            let i = Int(position)
            let fraction = position - Double(i)
            let a = track.levels[min(i, track.levels.count - 1)]
            let b = track.levels[min(i + 1, track.levels.count - 1)]
            level = min(1, max(0, a + (b - a) * fraction))
        }
        return level
    }

    /// Fast attack, slower release, so the mouth does not flutter between 40 ms levels.
    private func updateSpeech(at t: TimeInterval) {
        let target = targetSpeechLevel(at: t)
        let dt = lastFrameTime.map { min(0.1, max(0, t - $0)) } ?? 0
        lastFrameTime = t
        let tau = target > speechLevel ? 0.03 : 0.10
        speechLevel += (target - speechLevel) * (1 - exp(-dt / tau))
        if tracks.isEmpty, speechLevel < 0.001 { speechLevel = 0 }
    }

    private func prune(at t: TimeInterval) {
        leftEye.prune(at: t)
        rightEye.prune(at: t)
        mouth.prune(at: t)
        gaze.prune(at: t)
        blinks.removeAll { t >= $0.start + $0.duration }
        tracks.removeAll { t >= $0.end }
    }
}
