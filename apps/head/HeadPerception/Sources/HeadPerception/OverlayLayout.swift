import Foundation
import HeadCore

/// Where to draw a face box on the debug overlay. Only boxes and numbers are drawn, never an
/// image, and nothing is stored: the overlay shows the last list of faces held in memory.
public enum FaceOverlayLayout {
    /// A rectangle in points, origin at the top-left of the screen.
    public struct Rect: Sendable, Equatable {
        public var x: Double
        public var y: Double
        public var width: Double
        public var height: Double

        public init(x: Double, y: Double, width: Double, height: Double) {
            self.x = x
            self.y = y
            self.width = width
            self.height = height
        }
    }

    /// The box of a face scaled to a screen of `width` x `height` points. The image is not
    /// mirrored, so a person who moves to their right appears to move to the left on the screen,
    /// as in the data the bridge receives.
    public static func rect(for box: FaceBox, width: Double, height: Double) -> Rect {
        Rect(x: box.x * width, y: box.y * height, width: box.w * width, height: box.h * height)
    }

    /// A short label such as `#3 yaw 45 roll -30`; a value the detector did not give shows `-`.
    public static func label(for face: Face) -> String {
        "#\(face.trackId) yaw \(degrees(face.yawDeg)) roll \(degrees(face.rollDeg))"
    }

    private static func degrees(_ value: Double?) -> String {
        guard let value, value.isFinite else { return "-" }
        return String(Int(value.rounded()))
    }
}
