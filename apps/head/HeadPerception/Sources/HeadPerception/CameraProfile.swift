import Foundation
import HeadCore

/// The fixed capture settings of the eyes phone (`iphone-head-sensors.md`, profile P): 4:3,
/// 640 x 480 at 15 fps, upright landscape for the robot, no mirroring, no stabilization.
public enum CameraProfile {
    public static let width = 640
    public static let height = 480
    public static let framesPerSecond = 15
    /// Frame size reported in `faces` when the real buffer size is not known.
    public static let frameSize = FrameSize(w: width, h: height)
}

/// Sign and offset conversions between what the detector reports and the convention of the
/// protocol (`yaw_deg` and `roll_deg` of a face). The detector documents neither sign, so the
/// defaults pass the values through and the debug overlay prints them: turn the head and flip
/// the sign here if it is the wrong way round (D18 in `apps/head/conformance/README.md`).
public struct AngleConvention: Sendable, Equatable {
    /// +1 or -1.
    public var yawSign: Double
    /// +1 or -1.
    public var rollSign: Double
    /// Added to roll after the sign, in degrees (for example 90 if the detector measures roll
    /// against the sensor's own orientation instead of the upright image).
    public var rollOffsetDeg: Double

    public init(yawSign: Double = 1, rollSign: Double = 1, rollOffsetDeg: Double = 0) {
        self.yawSign = yawSign
        self.rollSign = rollSign
        self.rollOffsetDeg = rollOffsetDeg
    }

    public static let passThrough = AngleConvention()

    /// The ISP face detector of the iPhone 7 front camera, measured on 15 December 2026: `yaw`
    /// is only a magnitude (positive to both sides, so it is kept as is); `roll` is positive toward the person's left shoulder, the opposite of the
    /// protocol, so it is inverted. Protocol: yaw positive to the person's left, roll positive
    /// toward the person's right shoulder (REP 103 applied to the head).
    public static let frontISP = AngleConvention(yawSign: 1, rollSign: -1)
}
