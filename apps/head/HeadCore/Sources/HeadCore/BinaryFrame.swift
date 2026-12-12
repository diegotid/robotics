import Foundation

/// Kind byte of a binary frame (`head-protocol.md`, section 5).
public enum BinaryKind: UInt8, Sendable, CaseIterable {
    /// Microphone PCM, app to bridge. `stream` is the microphone session.
    case microphonePCM = 0x01
    /// TTS PCM, bridge to app. `stream` is the utterance.
    case ttsPCM = 0x02
    /// One JPEG snapshot, app to bridge. `stream` is 0.
    case jpegSnapshot = 0x03
}

/// Fixed 17-byte little-endian header of a binary frame.
public struct BinaryHeader: Sendable, Equatable {
    public static let size = 17

    public var kind: BinaryKind
    public var stream: UInt32
    /// Per-stream counter, starting at 0.
    public var seq: UInt32
    /// Common-clock microseconds of the first sample (audio) or of capture (image).
    public var tUs: UInt64

    public init(kind: BinaryKind, stream: UInt32, seq: UInt32, tUs: UInt64) {
        self.kind = kind
        self.stream = stream
        self.seq = seq
        self.tUs = tUs
    }

    /// Layout: kind u8 at 0, stream u32 at 1, seq u32 at 5, t_us u64 at 9.
    public func encoded() -> Data {
        var bytes = [UInt8]()
        bytes.reserveCapacity(BinaryHeader.size)
        bytes.append(kind.rawValue)
        appendLittleEndian(stream, to: &bytes)
        appendLittleEndian(seq, to: &bytes)
        appendLittleEndian(tUs, to: &bytes)
        return Data(bytes)
    }

    public static func decode(_ data: Data) throws -> BinaryHeader {
        guard data.count >= size else {
            throw fieldError("binary frame shorter than the 17-byte header")
        }
        let bytes = [UInt8](data.prefix(size))
        guard let kind = BinaryKind(rawValue: bytes[0]) else {
            throw fieldError("unknown binary frame kind \(bytes[0])")
        }
        return BinaryHeader(
            kind: kind,
            stream: readLittleEndian(UInt32.self, from: bytes, at: 1),
            seq: readLittleEndian(UInt32.self, from: bytes, at: 5),
            tUs: readLittleEndian(UInt64.self, from: bytes, at: 9)
        )
    }
}

/// A complete binary frame: header plus payload.
public struct BinaryFrame: Sendable, Equatable {
    /// Whole frame, header included, at most 256 KiB.
    public static let maxFrameBytes = 256 * 1024
    /// 20 ms of 16 kHz mono s16le.
    public static let microphonePayloadBytes = 640

    public var header: BinaryHeader
    public var payload: Data

    public init(header: BinaryHeader, payload: Data) {
        self.header = header
        self.payload = payload
    }

    public func encoded() throws -> Data {
        guard BinaryHeader.size + payload.count <= BinaryFrame.maxFrameBytes else {
            throw ProtocolError(code: ErrorCode.frameTooLarge, message: "binary frame larger than 256 KiB")
        }
        var data = header.encoded()
        data.append(payload)
        return data
    }

    public static func decode(_ data: Data) throws -> BinaryFrame {
        guard data.count <= maxFrameBytes else {
            throw ProtocolError(code: ErrorCode.frameTooLarge, message: "binary frame larger than 256 KiB")
        }
        let header = try BinaryHeader.decode(data)
        let payload = Data(data.dropFirst(BinaryHeader.size))
        return BinaryFrame(header: header, payload: payload)
    }

    /// Checks the payload against its kind.
    ///
    /// - Parameter ttsSampleRate: Sample rate announced in `tts.begin`; needed to check the
    ///   duration of a TTS frame (20 to 200 ms). When nil, only the sample alignment is checked.
    public func validatePayload(ttsSampleRate: Int? = nil) throws {
        switch header.kind {
        case .microphonePCM:
            try require(
                payload.count == BinaryFrame.microphonePayloadBytes,
                "microphone frame must carry exactly 640 bytes"
            )
        case .ttsPCM:
            try require(payload.count % 2 == 0, "TTS payload must be whole 16-bit samples")
            if let rate = ttsSampleRate {
                let samples = payload.count / 2
                try require(
                    samples * 1000 >= 20 * rate && samples * 1000 <= 200 * rate,
                    "TTS frame must last 20 to 200 ms"
                )
            }
        case .jpegSnapshot:
            try require(!payload.isEmpty, "JPEG payload must not be empty")
        }
    }
}

private func appendLittleEndian<T: FixedWidthInteger>(_ value: T, to bytes: inout [UInt8]) {
    for index in 0..<(T.bitWidth / 8) {
        bytes.append(UInt8(truncatingIfNeeded: value >> (8 * index)))
    }
}

private func readLittleEndian<T: FixedWidthInteger>(_ type: T.Type, from bytes: [UInt8], at offset: Int) -> T {
    var value: T = 0
    for index in 0..<(T.bitWidth / 8) {
        value |= T(truncatingIfNeeded: bytes[offset + index]) << (8 * index)
    }
    return value
}
