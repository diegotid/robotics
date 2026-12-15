//
//  ContentView.swift
//  HeadApp
//
//  Full-screen face of this phone. Press and hold for 1.5 s to open the setup panel.
//

import SwiftUI
import UIKit
import HeadAudio
import HeadCore
import HeadFace

struct ContentView: View {
    @StateObject private var store = FaceStore()
    @State private var showSetup = false

    var body: some View {
        FaceView(model: store.model, role: store.role, rotate180: store.rotate180)
            .overlay {
                // Debug only: boxes of the faces the camera found, drawn from memory.
                if store.showFaceBoxes {
                    FaceDebugOverlay(model: store.debugFaces)
                        .rotationEffect(.degrees(store.rotate180 ? 180 : 0))
                }
            }
            .contentShape(Rectangle())
            .onLongPressGesture(minimumDuration: 1.5) { showSetup = true }
            .sheet(isPresented: $showSetup) { SetupPanel(store: store, debug: store.debugFaces) }
            .statusBar(hidden: true)
            .onAppear { UIApplication.shared.isIdleTimerDisabled = true }
    }
}

// PreviewProvider. The fixed layout is the landscape size of the iPhone 7 and 6s (667 x 375).
struct ContentView_Previews: PreviewProvider {
    private static let size = PreviewLayout.fixed(width: 667, height: 375)

    // Still frames only: no TimelineView loop, no auto blink, no demo timer. Animated previews
    // hang the canvas. Watch the transitions on the simulator or on a phone.
    private static func still(_ expression: HeadCore.Expression, _ role: Role) -> some View {
        FaceView(model: FaceModel(expression: expression, autoBlink: false), role: role, animated: false)
            .previewLayout(size)
    }

    static var previews: some View {
        still(.happy, .eyes).previewDisplayName("Eyes · happy")
        still(.angry, .eyes).previewDisplayName("Eyes · angry")
        still(.happy, .mouth).previewDisplayName("Mouth · happy")
        still(.surprise, .mouth).previewDisplayName("Mouth · surprise")
    }
}

/// Bench controls. The head will run without anyone touching this screen.
struct SetupPanel: View {
    @ObservedObject var store: FaceStore
    @ObservedObject var debug: DebugFacesModel
    @Environment(\.dismiss) private var dismiss

    var body: some View {
        NavigationView {
            Form {
                Section("This phone") {
                    Picker("Role", selection: $store.role) {
                        Text("Eyes (upper, iPhone 7)").tag(Role.eyes)
                        Text("Mouth (lower, iPhone 6s)").tag(Role.mouth)
                    }
                    Toggle("Rotate picture 180°", isOn: $store.rotate180)
                    Toggle("Blink by itself", isOn: $store.autoBlink)
                    Toggle("Demo loop (stops when a bridge connects)", isOn: $store.demo)
                }
                Section("Bridge link") {
                    Text(store.linkStatus)
                }
                Section(
                    header: Text("Audio"),
                    footer: Text(
                        "Local sounds need no bridge. The microphone is closed until the bridge opens a "
                            + "session; nothing is recorded or kept on the phone."
                    )
                ) {
                    Text(store.audioStatus)
                    if store.role == .eyes {
                        ForEach(SoundCatalog.builtIn.ids, id: \.self) { sound in
                            Button("Play \(sound)") { store.playTestSound(sound) }
                        }
                    }
                }
                Section(
                    footer: Text(
                        "Draws boxes, track numbers and angles over the screen while the camera runs. "
                            + "No image is shown or saved. Only the bridge turns the camera on "
                            + "(video.config with faces)."
                    )
                ) {
                    Toggle("Show detected face boxes", isOn: $store.showFaceBoxes)
                    Text(debug.cameraStatus)
                }
                Section("Expression") {
                    ForEach(HeadCore.Expression.allCases, id: \.self) { expression in
                        Button(expression.rawValue) {
                            store.demo = false
                            store.show(expression)
                        }
                    }
                }
            }
            .navigationTitle("Head setup")
            .toolbar {
                ToolbarItem(placement: .confirmationAction) {
                    Button("Done") { dismiss() }
                }
            }
        }
        .navigationViewStyle(.stack)
    }
}
