import Foundation
import HeadCore

/// Which eye, as seen by a person looking at the screen.
public enum EyeSide: Sendable {
    case left
    case right
}

/// One eye. Sizes are fractions of the screen height.
public struct EyeShape: Interpolatable, Equatable {
    public var rx: Double
    public var ry: Double
    /// Fraction of the eye hidden by the lid, measured at the eye centre (0 open, 1 closed).
    public var cover: Double
    /// Lid tilt in degrees. Positive: the inner end is lower (angry). Negative: the outer end
    /// is lower (sad).
    public var slope: Double
    /// Closes the eye by flattening it (0 open, 1 flat). Used by the wink.
    public var shut: Double
    /// Fades the closed "^" arc in (0 none, 1 full). Used by the wink.
    public var arc: Double
    /// Pupil radius as a fraction of `rx`.
    public var pupil: Double
    /// Resting pupil offset toward the nose, fraction of `rx` (mirrored for the other eye).
    public var pupilDX: Double
    /// Resting pupil offset downward, fraction of `ry`.
    public var pupilDY: Double

    public init(
        rx: Double, ry: Double, cover: Double = 0, slope: Double = 0, shut: Double = 0, arc: Double = 0,
        pupil: Double = 0.38, pupilDX: Double = 0, pupilDY: Double = 0.05
    ) {
        self.rx = rx
        self.ry = ry
        self.cover = cover
        self.slope = slope
        self.shut = shut
        self.arc = arc
        self.pupil = pupil
        self.pupilDX = pupilDX
        self.pupilDY = pupilDY
    }

    public static func lerp(_ a: EyeShape, _ b: EyeShape, _ t: Double) -> EyeShape {
        EyeShape(
            rx: HeadFace.lerp(a.rx, b.rx, t),
            ry: HeadFace.lerp(a.ry, b.ry, t),
            cover: HeadFace.lerp(a.cover, b.cover, t),
            slope: HeadFace.lerp(a.slope, b.slope, t),
            shut: HeadFace.lerp(a.shut, b.shut, t),
            arc: HeadFace.lerp(a.arc, b.arc, t),
            pupil: HeadFace.lerp(a.pupil, b.pupil, t),
            pupilDX: HeadFace.lerp(a.pupilDX, b.pupilDX, t),
            pupilDY: HeadFace.lerp(a.pupilDY, b.pupilDY, t)
        )
    }
}

/// The mouth: a band along a centre line whose thickness fades out at both ends. A line with
/// round caps, a smile, a frown, an angry trapezoid and a filled oval are all the same shape
/// with different numbers, so any expression can morph into any other.
public struct MouthShape: Interpolatable, Equatable {
    /// Half width, fraction of the screen width.
    public var w: Double
    /// Half thickness, fraction of the screen height.
    public var t: Double
    /// Smile (positive) or frown (negative): height difference between centre and ends, as a
    /// fraction of the screen height.
    public var curve: Double
    /// How much the ends drop below the flat middle (angry), fraction of the screen height.
    public var drop: Double
    /// Fraction of the half width that stays flat before the ends drop.
    public var flat: Double
    /// 0: line with round caps. 1: a full oval.
    public var round: Double
    /// Lifts the right end (positive) and lowers the left one, for the wink smile.
    public var skew: Double
    /// Vertical offset of the whole mouth from the screen centre, fraction of the height.
    public var lift: Double

    public init(
        w: Double, t: Double, curve: Double = 0, drop: Double = 0, flat: Double = 0.5,
        round: Double = 0, skew: Double = 0, lift: Double = 0
    ) {
        self.w = w
        self.t = t
        self.curve = curve
        self.drop = drop
        self.flat = flat
        self.round = round
        self.skew = skew
        self.lift = lift
    }

    public static func lerp(_ a: MouthShape, _ b: MouthShape, _ t: Double) -> MouthShape {
        MouthShape(
            w: HeadFace.lerp(a.w, b.w, t),
            t: HeadFace.lerp(a.t, b.t, t),
            curve: HeadFace.lerp(a.curve, b.curve, t),
            drop: HeadFace.lerp(a.drop, b.drop, t),
            flat: HeadFace.lerp(a.flat, b.flat, t),
            round: HeadFace.lerp(a.round, b.round, t),
            skew: HeadFace.lerp(a.skew, b.skew, t),
            lift: HeadFace.lerp(a.lift, b.lift, t)
        )
    }

    /// The same mouth opened by the voice. `level` is 0 (closed) to 1 (wide open). Below about
    /// 0.1 the expression shows unchanged; above it the shape grows into a taller oval.
    public func speaking(level: Double) -> MouthShape {
        let l = min(1, max(0, level))
        let mix = min(1, l * 2.5)
        let open = MouthShape(w: 0.085, t: 0.04 + 0.21 * l, round: 1, lift: lift)
        return MouthShape.lerp(self, open, mix)
    }
}

/// Where the eyes look. Angles follow `gaze.set` (`head_link`: yaw positive to the left, pitch
/// positive up).
public struct GazeState: Interpolatable, Equatable {
    public var yawDeg: Double
    public var pitchDeg: Double
    /// 1 / distance in metres of the point being looked at; 0 means far away (parallel eyes).
    public var convergence: Double

    public init(yawDeg: Double = 0, pitchDeg: Double = 0, convergence: Double = 0) {
        self.yawDeg = yawDeg
        self.pitchDeg = pitchDeg
        self.convergence = convergence
    }

    public static func lerp(_ a: GazeState, _ b: GazeState, _ t: Double) -> GazeState {
        GazeState(
            yawDeg: HeadFace.lerp(a.yawDeg, b.yawDeg, t),
            pitchDeg: HeadFace.lerp(a.pitchDeg, b.pitchDeg, t),
            convergence: HeadFace.lerp(a.convergence, b.convergence, t)
        )
    }
}

/// The look of each expression. Design: the "Cómic" row of the reference sheet (round eyes with
/// pupil and highlight, flat mouth shapes). Numbers were tuned on a preview, not measured.
public enum ExpressionLibrary {
    public static func eye(_ expression: HeadCore.Expression, side: EyeSide) -> EyeShape {
        switch expression {
        case .neutral: return EyeShape(rx: 0.30, ry: 0.30, pupilDY: 0.06)
        case .happy: return EyeShape(rx: 0.31, ry: 0.31)
        case .sad: return EyeShape(rx: 0.30, ry: 0.30, cover: 0.34, slope: -24, pupil: 0.36, pupilDX: 0.12, pupilDY: 0.30)
        case .surprise: return EyeShape(rx: 0.35, ry: 0.35, pupil: 0.30, pupilDY: 0)
        case .sleepy: return EyeShape(rx: 0.30, ry: 0.30, cover: 0.52, pupilDY: 0.25)
        case .listening: return EyeShape(rx: 0.33, ry: 0.33, pupilDY: 0)
        case .angry: return EyeShape(rx: 0.30, ry: 0.30, cover: 0.30, slope: 28, pupil: 0.30, pupilDX: 0.10, pupilDY: 0.20)
        case .wink:
            // The screen-left eye (the robot's right) is the one that winks.
            return side == .left
                ? EyeShape(rx: 0.30, ry: 0.30, shut: 1, arc: 1)
                : EyeShape(rx: 0.31, ry: 0.31)
        }
    }

    public static func mouth(_ expression: HeadCore.Expression) -> MouthShape {
        switch expression {
        case .neutral: return MouthShape(w: 0.16, t: 0.032, curve: 0.04, lift: 0.02)
        case .happy: return MouthShape(w: 0.21, t: 0.15, curve: 0.10, round: 0.6)  // open smile
        case .sad: return MouthShape(w: 0.19, t: 0.050, curve: -0.22, lift: 0.05)
        case .surprise: return MouthShape(w: 0.065, t: 0.250, round: 1)
        case .sleepy: return MouthShape(w: 0.060, t: 0.032, lift: 0.03)
        case .wink: return MouthShape(w: 0.19, t: 0.050, curve: 0.20, skew: 0.14)
        case .listening: return MouthShape(w: 0.022, t: 0.070, round: 1, lift: 0.02)
        case .angry: return MouthShape(w: 0.17, t: 0.034, drop: 0.13, flat: 0.45, lift: 0.02)
        }
    }

    /// Small extra gaze bias of an expression, in degrees of yaw. `listening` leans toward +Y
    /// (the robot's left), as in `multi-screen-head.md`.
    public static func gazeBiasYawDeg(_ expression: HeadCore.Expression) -> Double {
        expression == .listening ? 4 : 0
    }
}
