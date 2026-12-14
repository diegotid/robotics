import Foundation
import HeadCore

/// One face as the detector reports it, before the checks of `FaceSanitizer`. The app fills it
/// from the detector's metadata and nothing else: no pixels, no image.
public struct RawFace: Sendable, Equatable {
    /// The detector's tracking identifier. It is anonymous: it says "the same face as in the
    /// last frame", never who the person is.
    public var trackId: Int
    /// Box in the upright landscape image of the robot, origin at the top-left. Either
    /// normalized (0 to 1) or in pixels of the frame; `FaceSanitizer` tells them apart.
    public var x: Double
    public var y: Double
    public var w: Double
    public var h: Double
    /// Degrees as the detector reports them, nil when the detector gives no value.
    public var yawDeg: Double?
    public var rollDeg: Double?
    public var confidence: Double?

    public init(
        trackId: Int,
        x: Double,
        y: Double,
        w: Double,
        h: Double,
        yawDeg: Double? = nil,
        rollDeg: Double? = nil,
        confidence: Double? = nil
    ) {
        self.trackId = trackId
        self.x = x
        self.y = y
        self.w = w
        self.h = h
        self.yawDeg = yawDeg
        self.rollDeg = rollDeg
        self.confidence = confidence
    }
}

public struct SanitizedFaces: Sendable, Equatable {
    /// Faces that satisfy the schema of `faces`, sorted by `track_id`.
    public var faces: [Face]
    /// Faces left out: invalid, duplicated or beyond the limit of ten.
    public var rejected: Int

    public init(faces: [Face], rejected: Int) {
        self.faces = faces
        self.rejected = rejected
    }
}

/// Turns raw detector output into faces that satisfy `head-protocol.md` (section 4.5), so the
/// message never fails its own validation:
///
/// - box in 0 to 1 with the origin at the top-left; a box in pixels is divided by the frame size
///   (a normalized box is never wider than 1, a pixel box of a detectable face always is);
/// - box clamped to the image, a box with no area left is dropped;
/// - `track_id` at least 0 and unique; at most 10 faces (the largest stay);
/// - angles converted with `AngleConvention` and brought into range;
/// - sorted by `track_id`, so two lists with the same faces compare equal.
public enum FaceSanitizer {
    public static let maxFaces = 10

    /// A box wider or taller than this cannot be normalized, so it is in pixels.
    static let pixelThreshold = 1.5

    public static func sanitize(
        _ raw: [RawFace],
        frame: FrameSize,
        convention: AngleConvention = .passThrough
    ) -> SanitizedFaces {
        var seen = Set<Int>()
        var accepted: [Face] = []
        var rejected = 0

        for item in raw {
            guard item.trackId >= 0,
                !seen.contains(item.trackId),
                let box = normalizedBox(of: item, frame: frame)
            else {
                rejected += 1
                continue
            }
            seen.insert(item.trackId)
            accepted.append(
                Face(
                    trackId: item.trackId,
                    box: box,
                    yawDeg: yaw(item.yawDeg, convention),
                    rollDeg: roll(item.rollDeg, convention),
                    confidence: confidence(item.confidence)
                )
            )
        }

        if accepted.count > maxFaces {
            rejected += accepted.count - maxFaces
            accepted.sort { lhs, rhs in
                let a = lhs.box.w * lhs.box.h
                let b = rhs.box.w * rhs.box.h
                return a != b ? a > b : lhs.trackId < rhs.trackId
            }
            accepted = Array(accepted.prefix(maxFaces))
        }
        accepted.sort { $0.trackId < $1.trackId }
        return SanitizedFaces(faces: accepted, rejected: rejected)
    }

    // MARK: - Parts

    static func normalizedBox(of face: RawFace, frame: FrameSize) -> FaceBox? {
        guard face.x.isFinite, face.y.isFinite, face.w.isFinite, face.h.isFinite else { return nil }
        var x = face.x
        var y = face.y
        var w = face.w
        var h = face.h
        if max(w, h) > pixelThreshold {
            guard frame.w > 0, frame.h > 0 else { return nil }
            x /= Double(frame.w)
            w /= Double(frame.w)
            y /= Double(frame.h)
            h /= Double(frame.h)
        }
        let x0 = clamp(x, 0, 1)
        let y0 = clamp(y, 0, 1)
        let x1 = clamp(x + w, 0, 1)
        let y1 = clamp(y + h, 0, 1)
        guard x1 > x0, y1 > y0 else { return nil }
        return FaceBox(x: x0, y: y0, w: x1 - x0, h: y1 - y0)
    }

    static func yaw(_ value: Double?, _ convention: AngleConvention) -> Double? {
        guard let value, value.isFinite else { return nil }
        return clamp(value * convention.yawSign, -90, 90)
    }

    /// Brings the roll into (-180, 180].
    static func roll(_ value: Double?, _ convention: AngleConvention) -> Double? {
        guard let value, value.isFinite else { return nil }
        var degrees = (value * convention.rollSign + convention.rollOffsetDeg)
            .truncatingRemainder(dividingBy: 360)
        if degrees > 180 {
            degrees -= 360
        } else if degrees <= -180 {
            degrees += 360
        }
        return degrees
    }

    static func confidence(_ value: Double?) -> Double? {
        guard let value, value.isFinite else { return nil }
        return clamp(value, 0, 1)
    }

    private static func clamp(_ value: Double, _ lower: Double, _ upper: Double) -> Double {
        min(max(value, lower), upper)
    }
}
