import Foundation
import HeadCore
import XCTest

@testable import HeadAudio

/// Builders shared by the tests. Everything here is synthetic: silence-like constant samples.
enum Make {
    static func envelope(_ message: Message, seq: UInt32 = 1) -> Envelope {
        Envelope(seq: seq, t: nil, message: message)
    }

    static func context(
        nowUs: Int64 = 0,
        permission: MicPermission = .authorized,
        offsetUs: Int64? = nil
    ) -> AudioContext {
        AudioContext(nowUs: nowUs, micPermission: permission, offsetUs: offsetUs)
    }

    /// A TTS frame of `ms` milliseconds at `rate` Hz with constant samples.
    static func ttsFrame(
        utterance: UInt32,
        seq: UInt32,
        ms: Int = 20,
        rate: Int = 16_000,
        value: Int16 = 100
    ) -> BinaryFrame {
        let samples = Array(repeating: value, count: ms * rate / 1000)
        return ttsFrame(utterance: utterance, seq: seq, samples: samples)
    }

    static func ttsFrame(utterance: UInt32, seq: UInt32, samples: [Int16]) -> BinaryFrame {
        BinaryFrame(
            header: BinaryHeader(kind: .ttsPCM, stream: utterance, seq: seq, tUs: 0),
            payload: PCM.bytes(from: samples)
        )
    }

    static func micOpen(session: UInt32, maxMs: Int = 15_000) -> MicOpen {
        MicOpen(session: session, maxMs: maxMs)
    }
}

extension Array where Element == AudioEffect {
    /// The `ack` messages sent, as (ok, code, re).
    var acks: [(ok: Bool, code: Int?, re: UInt32?)] {
        compactMap { effect in
            if case .send(.ack(let ack), let re) = effect { return (ack.ok, ack.code, re) }
            return nil
        }
    }

    /// The `error` messages sent, as (code, re).
    var errors: [(code: Int, re: UInt32?)] {
        compactMap { effect in
            if case .send(.error(let body), let re) = effect { return (body.code, re) }
            return nil
        }
    }

    var micClosedReasons: [MicCloseReason] {
        compactMap { effect in
            if case .send(.micClosed(let body), _) = effect { return body.reason }
            return nil
        }
    }

    var playouts: [PlayoutReport] {
        compactMap { effect in
            if case .playout(let report) = effect { return report }
            return nil
        }
    }

    var scheduled: [(count: Int, startAt: Int64?)] {
        compactMap { effect in
            if case .scheduleSpeech(let samples, let startAt) = effect { return (samples.count, startAt) }
            return nil
        }
    }

    var sounds: [SoundRequest] {
        compactMap { effect in
            if case .playSound(let request) = effect { return request }
            return nil
        }
    }
}

extension Array where Element == UtteranceEffect {
    var acks: [(ok: Bool, code: Int?, re: UInt32?)] {
        compactMap { effect in
            if case .send(.ack(let ack), let re) = effect { return (ack.ok, ack.code, re) }
            return nil
        }
    }

    var errors: [(code: Int, re: UInt32?)] {
        compactMap { effect in
            if case .send(.error(let body), let re) = effect { return (body.code, re) }
            return nil
        }
    }

    var playouts: [PlayoutReport] {
        compactMap { effect in
            if case .playout(let report) = effect { return report }
            return nil
        }
    }

    var scheduled: [(count: Int, startAt: Int64?)] {
        compactMap { effect in
            if case .schedule(let samples, let startAt) = effect { return (samples.count, startAt) }
            return nil
        }
    }

    var timings: [SpeechTimingReport] {
        compactMap { effect in
            if case .timing(let report) = effect { return report }
            return nil
        }
    }
}
