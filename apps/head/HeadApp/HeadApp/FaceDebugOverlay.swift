import Combine
import Foundation
import HeadCore
import HeadPerception
import SwiftUI

/// What the debug overlay shows: the faces of the last frame and one line about the camera.
/// Metadata only, held in memory, replaced on every frame. It is never written anywhere and no
/// image ever reaches it.
final class DebugFacesModel: ObservableObject {
    @Published var faces: [Face] = []
    @Published var cameraStatus = "Camera off"
}

/// Draws the boxes of the detected faces over the screen of the eyes phone, with the track id and
/// the angles, to check by eye that the detector, its orientation and the angle signs are right.
/// The image is not mirrored, as in the data the bridge receives: when you move to your right,
/// the box moves to the left on this screen.
struct FaceDebugOverlay: View {
    @ObservedObject var model: DebugFacesModel

    var body: some View {
        GeometryReader { geometry in
            ZStack(alignment: .topLeading) {
                ForEach(model.faces, id: \.trackId) { face in
                    box(for: face, in: geometry.size)
                }
            }
            .frame(width: geometry.size.width, height: geometry.size.height, alignment: .topLeading)
        }
        .allowsHitTesting(false)
    }

    private func box(for face: Face, in size: CGSize) -> some View {
        let rect = FaceOverlayLayout.rect(for: face.box, width: Double(size.width), height: Double(size.height))
        return Rectangle()
            .stroke(Color.green, lineWidth: 3)
            .frame(width: CGFloat(rect.width), height: CGFloat(rect.height))
            .overlay(alignment: .topLeading) {
                Text(FaceOverlayLayout.label(for: face))
                    .font(.system(size: 14, weight: .semibold, design: .monospaced))
                    .foregroundColor(.green)
                    .padding(.horizontal, 4)
                    .background(Color.black.opacity(0.6))
                    .offset(y: -22)
            }
            .offset(x: CGFloat(rect.x), y: CGFloat(rect.y))
    }
}
