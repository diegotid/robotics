import Foundation

/// One text message of the protocol: envelope fields plus a typed body.
///
/// Decoding follows the error classification in `apps/head/conformance/README.md`:
/// 1002 for envelope defects, 1001 for another major version, 1003 for an unknown type and
/// 1004 for a defective body.
public struct Envelope: Sendable, Equatable {
    /// Sender's sequence number, 1 to 4294967295.
    public var seq: UInt32
    /// Send time in common-clock milliseconds. The app sends nil until its first clock sync.
    public var t: Int64?
    /// Sequence number of the message being answered.
    public var re: UInt32?
    public var message: Message

    public init(seq: UInt32, t: Int64?, re: UInt32? = nil, message: Message) {
        self.seq = seq
        self.t = t
        self.re = re
        self.message = message
    }
}

extension Envelope: Codable {
    private enum CodingKeys: String, CodingKey {
        case v, type, seq, t, re, body
    }

    public init(from decoder: Decoder) throws {
        func malformed(_ message: String) -> ProtocolError {
            ProtocolError(code: ErrorCode.malformed, message: message)
        }

        let c: KeyedDecodingContainer<CodingKeys>
        do {
            c = try decoder.container(keyedBy: CodingKeys.self)
        } catch {
            throw malformed("message is not a JSON object")
        }

        // The version comes first: another major version may change every other field.
        let version: Int64
        do {
            version = try c.decode(Int64.self, forKey: .v)
        } catch {
            throw malformed("v is missing or not an integer")
        }
        guard version == Int64(HeadCodec.version) else {
            throw ProtocolError(
                code: ErrorCode.unsupportedVersion,
                message: "unsupported protocol version \(version)"
            )
        }

        let typeName: String
        do {
            typeName = try c.decode(String.self, forKey: .type)
        } catch {
            throw malformed("type is missing or not a string")
        }

        let seqValue: Int64
        do {
            seqValue = try c.decode(Int64.self, forKey: .seq)
        } catch {
            throw malformed("seq is missing or not an integer")
        }
        guard seqValue >= 1 && seqValue <= Int64(UInt32.max) else {
            throw malformed("seq out of range")
        }

        let tValue: Int64?
        do {
            tValue = try c.decodeNullableField(Int64.self, forKey: .t)
        } catch {
            throw malformed("t is missing or not an integer or null")
        }
        if let tValue, tValue < 0 {
            throw malformed("t must not be negative")
        }

        var reValue: UInt32?
        if c.contains(.re) {
            let raw: Int64
            do {
                raw = try c.decode(Int64.self, forKey: .re)
            } catch {
                throw malformed("re is not an integer")
            }
            guard raw >= 1 && raw <= Int64(UInt32.max) else {
                throw malformed("re out of range")
            }
            reValue = UInt32(raw)
        }

        guard c.contains(.body) else {
            throw malformed("body is missing")
        }
        do {
            _ = try c.nestedContainer(keyedBy: AnyCodingKey.self, forKey: .body)
        } catch {
            throw malformed("body is not an object")
        }

        guard let type = MessageType(rawValue: typeName) else {
            throw ProtocolError(code: ErrorCode.unknownType, message: "unknown message type \(typeName)")
        }

        let decoded = try Envelope.decodeBody(type, from: c)
        if decoded.requiresRe && reValue == nil {
            throw fieldError("re is required for \(type.rawValue)")
        }

        self.init(seq: UInt32(seqValue), t: tValue, re: reValue, message: decoded)
    }

    public func encode(to encoder: Encoder) throws {
        var c = encoder.container(keyedBy: CodingKeys.self)
        try c.encode(HeadCodec.version, forKey: .v)
        try c.encode(message.type.rawValue, forKey: .type)
        try c.encode(seq, forKey: .seq)
        try c.encodeNullable(t, forKey: .t)
        try c.encodeIfPresent(re, forKey: .re)
        try c.encode(AnyBody(base: message.body), forKey: .body)
    }

    private struct AnyBody: Encodable {
        let base: any MessageBody

        func encode(to encoder: Encoder) throws {
            try base.encode(to: encoder)
        }
    }

    private static func decodeBody(
        _ type: MessageType,
        from c: KeyedDecodingContainer<CodingKeys>
    ) throws -> Message {
        func body<B: MessageBody>(_ bodyType: B.Type) throws -> B {
            do {
                let value = try c.decode(bodyType, forKey: .body)
                try value.validate()
                return value
            } catch let error as ProtocolError {
                throw error
            } catch {
                throw fieldError("invalid body for \(type.rawValue): \(describe(error))")
            }
        }

        switch type {
        case .ack: return .ack(try body(Ack.self))
        case .blink: return .blink(try body(Blink.self))
        case .clockPing: return .clockPing(try body(ClockPing.self))
        case .clockPong: return .clockPong(try body(ClockPong.self))
        case .clockSet: return .clockSet(try body(ClockSet.self))
        case .error: return .error(try body(ErrorBody.self))
        case .expressionSet: return .expressionSet(try body(ExpressionSet.self))
        case .faces: return .faces(try body(FacesReport.self))
        case .gazeSet: return .gazeSet(try body(GazeSet.self))
        case .heartbeat: return .heartbeat(try body(Heartbeat.self))
        case .hello: return .hello(try body(Hello.self))
        case .helloAck: return .helloAck(try body(HelloAck.self))
        case .log: return .log(try body(LogEntry.self))
        case .logDump: return .logDump(try body(LogDump.self))
        case .logRequest: return .logRequest(try body(LogRequest.self))
        case .micClose: return .micClose(try body(MicClose.self))
        case .micClosed: return .micClosed(try body(MicClosed.self))
        case .micOpen: return .micOpen(try body(MicOpen.self))
        case .mouthTrack: return .mouthTrack(try body(MouthTrack.self))
        case .safeState: return .safeState(try body(SafeState.self))
        case .soundPlay: return .soundPlay(try body(SoundPlay.self))
        case .ttsBegin: return .ttsBegin(try body(TtsBegin.self))
        case .ttsCancel: return .ttsCancel(try body(TtsCancel.self))
        case .ttsEnd: return .ttsEnd(try body(TtsEnd.self))
        case .ttsPlayout: return .ttsPlayout(try body(TtsPlayout.self))
        case .videoConfig: return .videoConfig(try body(VideoConfig.self))
        }
    }
}

private func describe(_ error: Error) -> String {
    guard let decodingError = error as? DecodingError else {
        return String(describing: error)
    }
    switch decodingError {
    case .keyNotFound(let key, _):
        return "missing field \(key.stringValue)"
    case .typeMismatch(_, let context), .valueNotFound(_, let context), .dataCorrupted(let context):
        let path = context.codingPath.map { $0.stringValue }.joined(separator: ".")
        return path.isEmpty ? "invalid value" : "invalid value at \(path)"
    @unknown default:
        return "invalid value"
    }
}

/// Counter for the `seq` field of outgoing messages: starts at 1 on each connection, increases
/// by 1 and wraps from 4294967295 back to 1.
public struct SequenceCounter: Sendable, Equatable {
    private var last: UInt32

    public init(startingAfter last: UInt32 = 0) {
        self.last = last
    }

    public mutating func next() -> UInt32 {
        last = (last == UInt32.max) ? 1 : last + 1
        return last
    }
}

/// Encoder and decoder of text frames.
public enum HeadCodec {
    /// Protocol major version implemented here.
    public static let version = 1
    /// Text frames larger than this are rejected with error 1005.
    public static let maxTextFrameBytes = 64 * 1024

    public static func decode(_ data: Data) throws -> Envelope {
        guard data.count <= maxTextFrameBytes else {
            throw ProtocolError(code: ErrorCode.frameTooLarge, message: "text frame larger than 64 KiB")
        }
        do {
            return try JSONDecoder().decode(Envelope.self, from: data)
        } catch let error as ProtocolError {
            throw error
        } catch {
            throw ProtocolError(code: ErrorCode.malformed, message: "malformed JSON")
        }
    }

    public static func decode(_ text: String) throws -> Envelope {
        try decode(Data(text.utf8))
    }

    /// Encodes with sorted keys so that the output is deterministic. Refuses invalid bodies.
    public static func encode(_ envelope: Envelope) throws -> Data {
        try envelope.message.validate()
        try require(envelope.seq >= 1, "seq must be at least 1")
        if envelope.message.requiresRe && envelope.re == nil {
            throw fieldError("re is required for \(envelope.message.type.rawValue)")
        }
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.sortedKeys, .withoutEscapingSlashes]
        let data = try encoder.encode(envelope)
        guard data.count <= maxTextFrameBytes else {
            throw ProtocolError(code: ErrorCode.frameTooLarge, message: "text frame larger than 64 KiB")
        }
        return data
    }

    public static func encodeString(_ envelope: Envelope) throws -> String {
        let data = try encode(envelope)
        return String(decoding: data, as: UTF8.self)
    }
}
