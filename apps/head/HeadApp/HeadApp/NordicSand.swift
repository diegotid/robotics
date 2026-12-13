import SwiftUI

/// Colours of the "Nordic Sand" colourway (`renders/colorways/robot_1_nordic_sand.png`).
/// The ink was sampled from the eyes and the mouth of that render.
enum NordicSand {
    /// Warm coral of the eyes and the mouth (#EF9E7E).
    static let ink = Color(red: 239 / 255, green: 158 / 255, blue: 126 / 255)
    /// Eyeballs and the closed "^" eye of the wink: always white (#FFFFFF).
    static let eyeball = Color.white
    /// Pupils: the dark warm brown of the render's phone body, slightly deeper (#2B1F1A).
    static let pupil = Color(red: 43 / 255, green: 31 / 255, blue: 26 / 255)
    /// Eye highlight: pale sand, like the white band of the render (#FBEFE6).
    static let highlight = Color(red: 251 / 255, green: 239 / 255, blue: 230 / 255)
    /// Screen background: the near-black of the phone glass in the render (#0E0D0C).
    static let screen = Color(red: 14 / 255, green: 13 / 255, blue: 12 / 255)
}
