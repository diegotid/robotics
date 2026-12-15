import Foundation

/// A local sound described as a few sine notes with soft edges. The sounds are generated when the
/// app starts, so the repository carries no audio files and nothing needs a license or a
/// recording.
public struct SoundSpec: Sendable, Equatable {
    public struct Note: Sendable, Equatable {
        public var frequencyHz: Double
        public var durationMs: Int

        public init(frequencyHz: Double, durationMs: Int) {
            self.frequencyHz = frequencyHz
            self.durationMs = durationMs
        }
    }

    /// `^[a-z0-9_]{1,32}$`, the `id` of `sound.play`.
    public var id: String
    public var notes: [Note]
    /// Peak amplitude, 0 to 1. Kept well below 1 so that the sounds never clip and the person sets
    /// the loudness with the phone's volume and the `gain` of `sound.play`.
    public var peak: Double
    /// Raised-cosine fade at the start and at the end of every note, so notes do not click.
    public var rampMs: Int

    public init(id: String, notes: [Note], peak: Double = 0.5, rampMs: Int = 8) {
        self.id = id
        self.notes = notes
        self.peak = peak
        self.rampMs = rampMs
    }

    public var durationMs: Int { notes.reduce(0) { $0 + $1.durationMs } }
}

/// The sounds that `sound.play` can name. An id that is not here is answered with error `2003`.
public struct SoundCatalog: Sendable, Equatable {
    public let specs: [SoundSpec]

    public init(specs: [SoundSpec]) {
        self.specs = specs
    }

    public var ids: [String] { specs.map(\.id) }

    public func contains(_ id: String) -> Bool {
        specs.contains { $0.id == id }
    }

    public func spec(for id: String) -> SoundSpec? {
        specs.first { $0.id == id }
    }

    /// The preloaded set. To add a sound, add a spec here (id in `^[a-z0-9_]{1,32}$`); the tests
    /// check the id, the length and the soft edges of every entry.
    public static let builtIn = SoundCatalog(specs: [
        // Two rising notes: "I am here" / greeting.
        SoundSpec(id: "chime", notes: [.init(frequencyHz: 880, durationMs: 140), .init(frequencyHz: 1318.5, durationMs: 240)]),
        // One short soft note: "I heard something".
        SoundSpec(id: "blip", notes: [.init(frequencyHz: 660, durationMs: 90)]),
        // Rising pair: "understood".
        SoundSpec(id: "confirm", notes: [.init(frequencyHz: 523.25, durationMs: 80), .init(frequencyHz: 784, durationMs: 120)]),
        // Falling pair: "sorry" / not understood.
        SoundSpec(id: "sorry", notes: [.init(frequencyHz: 392, durationMs: 120), .init(frequencyHz: 293.7, durationMs: 180)]),
        // A very short tick, for tests of latency and for button feedback.
        SoundSpec(id: "tick", notes: [.init(frequencyHz: 1000, durationMs: 24)], peak: 0.4, rampMs: 6),
    ])
}

public enum SoundSynth {
    /// The sample rate the app renders the local sounds at.
    public static let sampleRate = 48_000

    /// Renders the sound as mono floats in -peak...peak. Deterministic.
    public static func render(_ spec: SoundSpec, sampleRate: Int = SoundSynth.sampleRate) -> [Float] {
        var output: [Float] = []
        let rampSamples = max(1, spec.rampMs * sampleRate / 1000)
        for note in spec.notes {
            let count = max(0, note.durationMs * sampleRate / 1000)
            let ramp = min(rampSamples, max(1, count / 2))
            output.reserveCapacity(output.count + count)
            for index in 0..<count {
                let fromEnd = count - 1 - index
                var envelope = 1.0
                if index < ramp {
                    let s = sin(Double.pi / 2 * Double(index) / Double(ramp))
                    envelope = s * s
                } else if fromEnd < ramp {
                    let s = sin(Double.pi / 2 * Double(fromEnd) / Double(ramp))
                    envelope = s * s
                }
                let phase = 2 * Double.pi * note.frequencyHz * Double(index) / Double(sampleRate)
                output.append(Float(spec.peak * envelope * sin(phase)))
            }
        }
        return output
    }
}

/// Picks which voice of a small pool plays the next local sound, so sounds can overlap and a new
/// one never waits for the previous one to finish.
public struct VoiceAllocator: Sendable, Equatable {
    public let voices: Int

    public init(voices: Int) {
        self.voices = max(1, voices)
    }

    /// - Parameters:
    ///   - busyUntilUs: For every voice, the phone-clock time at which it becomes free.
    ///   - startUs: The time the new sound will start.
    /// - Returns: The first voice that is free by `startUs`; when none is, the one that frees first
    ///   (its sound is cut).
    public func choose(busyUntilUs: [Int64], startUs: Int64) -> Int {
        let known = Array(busyUntilUs.prefix(voices))
        if let free = known.firstIndex(where: { $0 <= startUs }) { return free }
        if known.count < voices { return known.count }
        var best = 0
        for index in known.indices where known[index] < known[best] {
            best = index
        }
        return best
    }
}
