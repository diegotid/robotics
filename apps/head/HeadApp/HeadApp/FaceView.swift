import SwiftUI
import HeadCore
import HeadFace

/// Draws the part of the face that belongs to this phone: the eyes (`eyes`) or the mouth
/// (`mouth`). All shape logic lives in `HeadFace`; this view only fills the points it returns.
///
/// The lower phone is mounted rotated 180°. With both landscape orientations enabled, iOS turns
/// the interface by itself; `rotate180` is a manual fallback if it does not (no mirroring).
struct FaceView: View {
    let model: FaceModel
    let role: Role
    var rotate180 = false
    /// False draws one still frame (previews); true redraws every frame.
    var animated = true

    var body: some View {
        TimelineView(.animation(paused: !animated)) { timeline in
            // SwiftUI redraws a Canvas only if its closure changed. The closure must use the
            // timeline date, otherwise it looks identical on every tick and the face freezes.
            let tick = timeline.date.timeIntervalSinceReferenceDate
            Canvas { context, size in
                _ = tick
                let frame = model.frame(at: model.clock())
                switch role {
                case .eyes: drawEyes(&context, size: size, frame: frame)
                case .mouth: drawMouth(&context, size: size, frame: frame)
                }
            }
        }
        .background(NordicSand.screen)
        .rotationEffect(.degrees(rotate180 ? 180 : 0))
        .ignoresSafeArea()
    }

    // MARK: Eyes

    private func drawEyes(_ context: inout GraphicsContext, size: CGSize, frame: FaceFrame) {
        let width = Double(size.width)
        let height = Double(size.height)
        let centers = FaceGeometry.eyeCenters(gaze: frame.gaze, width: width, height: height)
        drawEye(&context, shape: frame.leftEye, side: .left, center: centers.left, gaze: frame.gaze, blink: frame.blink, height: height)
        drawEye(&context, shape: frame.rightEye, side: .right, center: centers.right, gaze: frame.gaze, blink: frame.blink, height: height)
    }

    private func drawEye(
        _ context: inout GraphicsContext, shape: EyeShape, side: EyeSide,
        center: HeadFace.Point, gaze: GazeState, blink: Double, height: Double
    ) {
        let fillOpacity = FaceGeometry.eyeFillOpacity(shape)
        let polygon = FaceGeometry.eyePolygon(shape, side: side, blink: blink, height: height)
        if fillOpacity > 0.01, polygon.count >= 3 {
            let eyeball = path(polygon, around: center)
            let pupil = FaceGeometry.pupil(shape, side: side, gaze: gaze, height: height)
            context.drawLayer { layer in
                layer.opacity = fillOpacity
                layer.fill(eyeball, with: .color(NordicSand.eyeball))
                layer.clip(to: eyeball)  // the lid hides what it covers of the pupil
                layer.fill(circle(pupil.center, pupil.radius, around: center), with: .color(NordicSand.pupil))
                layer.fill(
                    circle(pupil.highlightCenter, pupil.highlightRadius, around: center),
                    with: .color(NordicSand.highlight)
                )
            }
        }
        let arcOpacity = FaceGeometry.arcOpacity(shape)
        if arcOpacity > 0.01 {
            let points = FaceGeometry.arcPoints(height: height)
            var arc = Path()
            for (index, point) in points.enumerated() {
                let p = CGPoint(x: center.x + point.x, y: center.y + point.y)
                if index == 0 { arc.move(to: p) } else { arc.addLine(to: p) }
            }
            context.stroke(
                arc,
                with: .color(NordicSand.eyeball.opacity(arcOpacity)),
                style: StrokeStyle(
                    lineWidth: CGFloat(FaceGeometry.arcLineWidth(height: height)),
                    lineCap: .round, lineJoin: .round
                )
            )
        }
    }

    // MARK: Mouth

    private func drawMouth(_ context: inout GraphicsContext, size: CGSize, frame: FaceFrame) {
        let width = Double(size.width)
        let height = Double(size.height)
        let center = FaceGeometry.mouthCenter(frame.mouth, width: width, height: height)
        let outline = FaceGeometry.mouthOutline(frame.mouth, width: width, height: height)
        guard outline.count >= 3 else { return }
        context.fill(path(outline, around: center), with: .color(NordicSand.ink))
    }

    // MARK: Helpers

    private func circle(_ at: HeadFace.Point, _ radius: Double, around center: HeadFace.Point) -> Path {
        Path(ellipseIn: CGRect(
            x: center.x + at.x - radius, y: center.y + at.y - radius,
            width: 2 * radius, height: 2 * radius
        ))
    }

    private func path(_ points: [HeadFace.Point], around center: HeadFace.Point) -> Path {
        var path = Path()
        for (index, point) in points.enumerated() {
            let p = CGPoint(x: center.x + point.x, y: center.y + point.y)
            if index == 0 { path.move(to: p) } else { path.addLine(to: p) }
        }
        path.closeSubpath()
        return path
    }
}
