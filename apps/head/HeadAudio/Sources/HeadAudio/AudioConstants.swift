import Foundation

/// Fixed numbers of the audio protocol (`head-protocol.md`, sections 4.4 and 5).
public enum AudioConstants {
    /// Microphone sample rate sent to the bridge.
    public static let micSampleRate = 16_000
    /// Duration of one microphone frame.
    public static let micFrameMs = 20
    /// Samples in one microphone frame (20 ms at 16 kHz).
    public static let micFrameSamples = 320
    /// Payload bytes of one microphone frame (s16le mono).
    public static let micFrameBytes = 640
    /// Duration of one microphone frame in microseconds.
    public static let micFrameDurationUs: Int64 = 20_000
}

/// Little-endian signed 16-bit PCM helpers.
public enum PCM {
    /// Encodes samples as s16le bytes.
    public static func bytes(from samples: [Int16]) -> Data {
        var bytes = [UInt8]()
        bytes.reserveCapacity(samples.count * 2)
        for sample in samples {
            let unsigned = UInt16(bitPattern: sample)
            bytes.append(UInt8(unsigned & 0x00FF))
            bytes.append(UInt8(unsigned >> 8))
        }
        return Data(bytes)
    }

    /// Decodes s16le bytes. A trailing odd byte is ignored (the callers check alignment first).
    public static func samples(from data: Data) -> [Int16] {
        let bytes = [UInt8](data)
        var samples = [Int16]()
        samples.reserveCapacity(bytes.count / 2)
        var index = 0
        while index + 1 < bytes.count {
            let unsigned = UInt16(bytes[index]) | (UInt16(bytes[index + 1]) << 8)
            samples.append(Int16(bitPattern: unsigned))
            index += 2
        }
        return samples
    }

    /// Duration of `count` samples at `sampleRate`, in milliseconds (rounded down).
    public static func milliseconds(samples count: Int, sampleRate: Int) -> Int {
        guard sampleRate > 0 else { return 0 }
        return count * 1000 / sampleRate
    }
}
