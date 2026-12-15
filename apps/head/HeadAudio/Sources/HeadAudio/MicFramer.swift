import Foundation
import HeadCore

/// Cuts the captured microphone audio into protocol frames: kind `0x01`, 20 ms, 640 bytes, with a
/// per-session `seq` that starts at 0 and `t_us` in the common clock.
///
/// The app target converts whatever the engine delivers to 16 kHz mono `Int16` and pushes it
/// here with the common-clock time of the first sample. One framer per microphone session: a new
/// session starts a new framer, so `seq` starts at 0 again.
///
/// Nothing is kept beyond the partial frame (at most 319 samples, 19.9 ms) and it is dropped when
/// the framer is discarded. The tail of a session that is shorter than 20 ms is never sent.
public struct MicFramer: Sendable {
    /// A gap or overlap larger than this between consecutive buffers restarts the timeline.
    public static let discontinuityThresholdUs: Int64 = 10_000

    public let session: UInt32

    private var pending: [Int16] = []
    /// Common-clock microseconds of `pending[0]`.
    private var pendingStartUs: Int64 = 0
    private var nextSeq: UInt32 = 0

    /// How many times the timestamps of the buffers did not follow on from each other. The partial
    /// frame that was waiting is dropped each time.
    public private(set) var discontinuities = 0

    public init(session: UInt32) {
        self.session = session
    }

    /// Frames produced so far (also the `seq` of the next one).
    public var framesProduced: UInt32 { nextSeq }
    /// Samples waiting for the rest of a frame.
    public var pendingSamples: Int { pending.count }

    /// - Parameters:
    ///   - samples: 16 kHz mono s16 samples, in capture order.
    ///   - firstSampleUs: Common-clock microseconds at which `samples[0]` was captured.
    /// - Returns: The frames that are complete now, usually zero or one per call.
    public mutating func push(samples: [Int16], firstSampleUs: Int64) -> [BinaryFrame] {
        guard !samples.isEmpty else { return [] }

        if pending.isEmpty {
            pendingStartUs = firstSampleUs
        } else {
            // 16 kHz: one sample lasts 62.5 microseconds.
            let expectedUs = pendingStartUs + Int64(pending.count) * 125 / 2
            if abs(firstSampleUs - expectedUs) > Self.discontinuityThresholdUs {
                pending.removeAll(keepingCapacity: true)
                pendingStartUs = firstSampleUs
                discontinuities += 1
            }
        }
        pending.append(contentsOf: samples)

        var frames: [BinaryFrame] = []
        let size = AudioConstants.micFrameSamples
        while pending.count >= size {
            let payload = PCM.bytes(from: Array(pending.prefix(size)))
            let header = BinaryHeader(
                kind: .microphonePCM,
                stream: session,
                seq: nextSeq,
                tUs: UInt64(max(0, pendingStartUs))
            )
            frames.append(BinaryFrame(header: header, payload: payload))
            nextSeq &+= 1
            pending.removeFirst(size)
            pendingStartUs += AudioConstants.micFrameDurationUs
        }
        return frames
    }
}
