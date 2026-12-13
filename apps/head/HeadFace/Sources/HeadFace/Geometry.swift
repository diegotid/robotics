import Foundation

public struct Point: Equatable, Sendable {
    public var x: Double
    public var y: Double

    public init(x: Double, y: Double) {
        self.x = x
        self.y = y
    }
}

/// Turns shapes into points. Everything is in screen points, y down, relative to the centre of
/// the eye or of the mouth. The app only has to fill polygons and stroke the arc.
public enum FaceGeometry {
    // MARK: Layout

    /// Distance of each eye from the screen centre, fraction of the width.
    public static let eyeOffsetX = 0.24

    /// Screen position of the centre of each eyeball. The gaze moves the pupils (see `pupil`);
    /// the eyeballs only follow it a little, which gives the head some depth. Yaw positive
    /// (robot's left) is to the right on the screen, where the robot's left is for a person
    /// facing it. Pitch positive (up) is up. Verify the sign of yaw on the real head.
    public static func eyeCenters(gaze: GazeState, width: Double, height: Double) -> (left: Point, right: Point) {
        let shiftX = max(-1, min(1, gaze.yawDeg / 45)) * 0.015 * width
        let shiftY = -max(-1, min(1, gaze.pitchDeg / 30)) * 0.02 * height
        let cy = height / 2 + shiftY
        let left = Point(x: width / 2 - eyeOffsetX * width + shiftX, y: cy)
        let right = Point(x: width / 2 + eyeOffsetX * width + shiftX, y: cy)
        return (left, right)
    }

    /// Pupil and highlight of one eye, relative to the centre of the eyeball. The app clips them
    /// to `eyePolygon` so the lid hides what it covers.
    public struct Pupil: Equatable, Sendable {
        public var center: Point
        public var radius: Double
        public var highlightCenter: Point
        public var highlightRadius: Double
    }

    public static func pupil(_ shape: EyeShape, side: EyeSide, gaze: GazeState, height: Double) -> Pupil {
        let rx = shape.rx * height
        let ry = shape.ry * height
        let radius = shape.pupil * rx
        // Toward the nose: +x for the left eye, -x for the right one.
        let inward = side == .left ? 1.0 : -1.0
        let yaw = max(-1, min(1, gaze.yawDeg / 45))
        let pitch = max(-1, min(1, gaze.pitchDeg / 30))
        let travelX = max(0, rx - radius) * 0.6
        let travelY = max(0, ry - radius) * 0.6
        let converge = min(gaze.convergence, 5) / 5
        // Keep a margin so the pupil stays inside the eyeball at the combined limits.
        let limitX = max(0, rx - radius) * 0.85
        let limitY = max(0, ry - radius) * 0.85
        let x = max(-limitX, min(limitX, shape.pupilDX * rx * inward + yaw * travelX + converge * travelX * 0.7 * inward))
        let y = max(-limitY, min(limitY, shape.pupilDY * ry - pitch * travelY))
        let highlightRadius = 0.28 * radius
        return Pupil(
            center: Point(x: x, y: y),
            radius: radius,
            highlightCenter: Point(x: x - 0.32 * radius, y: y - 0.32 * radius),
            highlightRadius: highlightRadius
        )
    }

    /// Screen position of the middle of the mouth.
    public static func mouthCenter(_ shape: MouthShape, width: Double, height: Double) -> Point {
        Point(x: width / 2, y: height / 2 + shape.lift * height)
    }

    // MARK: Eyes

    /// Opening of the eye, 0 (open) to 1 (closed by a blink).
    public static func eyePolygon(
        _ shape: EyeShape, side: EyeSide, blink: Double, height: Double, samples: Int = 64
    ) -> [Point] {
        let b = min(1, max(0, blink))
        let rx = shape.rx * height
        let ry = shape.ry * height * (1 - min(1, max(0, shape.shut))) * (1 - 0.96 * b)
        guard ry > 1, rx > 1 else { return [] }

        let n = max(8, samples)
        var ellipse: [Point] = []
        ellipse.reserveCapacity(n)
        for k in 0..<n {
            let a = 2 * Double.pi * Double(k) / Double(n)
            ellipse.append(Point(x: rx * cos(a), y: ry * sin(a)))
        }
        let lid = lidLine(shape, side: side, ry: ry)
        return clipBelowLine(ellipse, y0: lid.y0, k: lid.k)
    }

    /// The lid is the line y = y0 + k * x; the eye is what lies below it. The inner end is
    /// toward +x for the left eye and toward -x for the right one.
    static func lidLine(_ shape: EyeShape, side: EyeSide, ry: Double) -> (y0: Double, k: Double) {
        let y0 = -ry + min(1, max(0, shape.cover)) * 2 * ry
        let direction = side == .left ? 1.0 : -1.0
        return (y0, tan(shape.slope * Double.pi / 180) * direction)
    }

    /// Pupil and highlight as polygons, already cut by the lid and squashed by the blink, so the
    /// app only fills them (no clipping layers). Relative to the centre of the eyeball.
    public static func pupilPolygons(
        _ shape: EyeShape, side: EyeSide, gaze: GazeState, blink: Double, height: Double, samples: Int = 40
    ) -> (pupil: [Point], highlight: [Point]) {
        let open = (1 - min(1, max(0, shape.shut))) * (1 - 0.96 * min(1, max(0, blink)))
        let ry = shape.ry * height * open
        guard ry > 1 else { return ([], []) }
        let p = pupil(shape, side: side, gaze: gaze, height: height)
        let lid = lidLine(shape, side: side, ry: ry)

        func disc(_ center: Point, _ radius: Double) -> [Point] {
            let n = max(8, samples)
            let points = (0..<n).map { k -> Point in
                let a = 2 * Double.pi * Double(k) / Double(n)
                return Point(x: center.x + radius * cos(a), y: (center.y + radius * sin(a)) * open)
            }
            return clipBelowLine(points, y0: lid.y0, k: lid.k)
        }
        return (disc(p.center, p.radius), disc(p.highlightCenter, p.highlightRadius))
    }

    /// Opacity of the filled eye while it turns into the "^" arc (wink).
    public static func eyeFillOpacity(_ shape: EyeShape) -> Double {
        1 - smoothstep(0.4, 1, shape.arc)
    }

    /// Opacity of the "^" arc.
    public static func arcOpacity(_ shape: EyeShape) -> Double {
        smoothstep(0.3, 1, shape.arc)
    }

    /// Centre line of the "^" arc of a closed eye, left to right.
    public static func arcPoints(height: Double, samples: Int = 25) -> [Point] {
        let halfWidth = 0.24 * height
        let rise = 0.12 * height
        let n = max(3, samples)
        return (0..<n).map { k in
            let u = -1 + 2 * Double(k) / Double(n - 1)
            return Point(x: u * halfWidth, y: rise * 0.5 - rise * (1 - u * u))
        }
    }

    public static func arcLineWidth(height: Double) -> Double { 0.05 * height }

    // MARK: Mouth

    /// Closed outline of the mouth around its centre.
    public static func mouthOutline(_ shape: MouthShape, width: Double, height: Double, samples: Int = 48) -> [Point] {
        let halfWidth = max(1, shape.w * width)
        let halfThick = max(0, shape.t * height)
        let circular = min(1, halfThick / halfWidth)
        let roundness = min(1, max(0, shape.round))
        let cap = max(0.0001, circular + (1 - circular) * roundness)
        let flat = min(0.99, max(0, shape.flat))

        let n = max(8, samples)
        // x runs from -1 to 1 with more samples near the ends, where the outline bends most.
        var centre: [(x: Double, y: Double, h: Double)] = []
        centre.reserveCapacity(n + 1)
        for k in 0...n {
            let x = -cos(Double.pi * Double(k) / Double(n))
            let ax = abs(x)
            let e = (ax - (1 - cap)) / cap
            let profile = e <= 0 ? 1.0 : sqrt(max(0, 1 - e * e))
            let ramp = max(0, (ax - flat) / (1 - flat))
            let y = (-shape.curve * (x * x - 0.5) + shape.drop * (ramp - 0.3) - shape.skew * x * 0.5) * height
            centre.append((x * halfWidth, y, halfThick * profile))
        }

        var top: [Point] = []
        var bottom: [Point] = []
        for i in 0...n {
            let a = centre[max(0, i - 1)]
            let b = centre[min(n, i + 1)]
            let tx = b.x - a.x
            let ty = b.y - a.y
            let length = max(0.000001, (tx * tx + ty * ty).squareRoot())
            let nx = -ty / length
            let ny = tx / length
            let c = centre[i]
            top.append(Point(x: c.x + nx * c.h, y: c.y + ny * c.h))
            bottom.append(Point(x: c.x - nx * c.h, y: c.y - ny * c.h))
        }
        return top + bottom.reversed()
    }

    // MARK: Helpers

    static func smoothstep(_ a: Double, _ b: Double, _ x: Double) -> Double {
        let t = min(1, max(0, (x - a) / (b - a)))
        return t * t * (3 - 2 * t)
    }

    /// Sutherland–Hodgman against one half plane: keeps the points with y >= y0 + k * x.
    static func clipBelowLine(_ points: [Point], y0: Double, k: Double) -> [Point] {
        func f(_ p: Point) -> Double { p.y - (y0 + k * p.x) }
        var out: [Point] = []
        let n = points.count
        for i in 0..<n {
            let a = points[i]
            let b = points[(i + 1) % n]
            let fa = f(a)
            let fb = f(b)
            if fa >= 0 { out.append(a) }
            if (fa >= 0) != (fb >= 0) {
                let t = fa / (fa - fb)
                out.append(Point(x: a.x + (b.x - a.x) * t, y: a.y + (b.y - a.y) * t))
            }
        }
        return out
    }
}
