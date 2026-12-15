import Foundation
import HeadCore
import XCTest

@testable import HeadAudio

final class SoundCatalogTests: XCTestCase {
    func testEveryIdMatchesTheProtocolPattern() {
        for id in SoundCatalog.builtIn.ids {
            XCTAssertTrue((1...32).contains(id.unicodeScalars.count), id)
            for scalar in id.unicodeScalars {
                let ok = (scalar.value >= 0x61 && scalar.value <= 0x7A)
                    || (scalar.value >= 0x30 && scalar.value <= 0x39)
                    || scalar == "_"
                XCTAssertTrue(ok, "\(id) has a character outside [a-z0-9_]")
            }
            // The protocol would reject the message otherwise.
            XCTAssertNoThrow(try SoundPlay(id: id).validate(), id)
        }
    }

    func testIdsAreUniqueAndLookupWorks() {
        let ids = SoundCatalog.builtIn.ids
        XCTAssertEqual(Set(ids).count, ids.count)
        XCTAssertTrue(SoundCatalog.builtIn.contains("chime"))
        XCTAssertFalse(SoundCatalog.builtIn.contains("CHIME"))
        XCTAssertFalse(SoundCatalog.builtIn.contains(""))
        XCTAssertNotNil(SoundCatalog.builtIn.spec(for: "blip"))
        XCTAssertNil(SoundCatalog.builtIn.spec(for: "missing"))
    }

    func testRenderedSoundsHaveTheRightLengthAndSoftEdges() {
        for spec in SoundCatalog.builtIn.specs {
            let samples = SoundSynth.render(spec)
            XCTAssertEqual(samples.count, spec.durationMs * SoundSynth.sampleRate / 1000, spec.id)
            XCTAssertEqual(samples.first, 0, spec.id)
            XCTAssertEqual(samples.last, 0, spec.id)
            let peak = samples.map { abs($0) }.max() ?? 0
            XCTAssertLessThanOrEqual(Double(peak), spec.peak + 1e-6, "\(spec.id) must stay under its peak")
            XCTAssertGreaterThan(Double(peak), spec.peak * 0.5, "\(spec.id) must not be silent")
        }
    }

    func testRenderingIsDeterministic() {
        let spec = SoundCatalog.builtIn.specs[0]
        XCTAssertEqual(SoundSynth.render(spec), SoundSynth.render(spec))
    }

    func testEveryNoteStartsAndEndsAtZero() {
        // Two notes: the join is silent, so there is no click between them.
        let spec = SoundSpec(id: "two", notes: [.init(frequencyHz: 440, durationMs: 50), .init(frequencyHz: 880, durationMs: 50)])
        let samples = SoundSynth.render(spec, sampleRate: 48_000)
        XCTAssertEqual(samples.count, 4_800)
        XCTAssertEqual(samples[2_399], 0)
        XCTAssertEqual(samples[2_400], 0)
    }
}

final class VoiceAllocatorTests: XCTestCase {
    func testAFreeVoiceIsPreferred() {
        let allocator = VoiceAllocator(voices: 3)
        XCTAssertEqual(allocator.choose(busyUntilUs: [500, 0, 0], startUs: 100), 1)
    }

    func testWhenAllAreBusyTheOneThatFreesFirstIsCut() {
        let allocator = VoiceAllocator(voices: 3)
        XCTAssertEqual(allocator.choose(busyUntilUs: [900, 300, 600], startUs: 100), 1)
    }

    func testAVoiceNeverUsedIsFree() {
        let allocator = VoiceAllocator(voices: 3)
        XCTAssertEqual(allocator.choose(busyUntilUs: [900, 800], startUs: 100), 2)
        XCTAssertEqual(allocator.choose(busyUntilUs: [], startUs: 100), 0)
    }

    func testAtLeastOneVoice() {
        XCTAssertEqual(VoiceAllocator(voices: 0).voices, 1)
    }
}

final class EnginePolicyTests: XCTestCase {
    func testTheProfileDependsOnThePermission() {
        XCTAssertEqual(AudioProfile.choose(for: .authorized), .conversation)
        for permission in [MicPermission.notDetermined, .denied, .restricted] {
            XCTAssertEqual(AudioProfile.choose(for: permission), .playbackOnly)
        }
    }

    func testTheEngineStopsAfterTheIdleTime() {
        var policy = EnginePolicy(idleStopMs: 5_000)
        XCTAssertFalse(policy.shouldStop(running: true, busy: true, nowMs: 0))
        XCTAssertFalse(policy.shouldStop(running: true, busy: false, nowMs: 1_000), "idle starts here")
        XCTAssertFalse(policy.shouldStop(running: true, busy: false, nowMs: 5_999))
        XCTAssertTrue(policy.shouldStop(running: true, busy: false, nowMs: 6_000))
    }

    func testBeingBusyAgainRestartsTheIdleTime() {
        var policy = EnginePolicy(idleStopMs: 5_000)
        _ = policy.shouldStop(running: true, busy: false, nowMs: 0)
        _ = policy.shouldStop(running: true, busy: true, nowMs: 4_000)
        XCTAssertFalse(policy.shouldStop(running: true, busy: false, nowMs: 4_500))
        XCTAssertFalse(policy.shouldStop(running: true, busy: false, nowMs: 9_000))
        XCTAssertTrue(policy.shouldStop(running: true, busy: false, nowMs: 9_500))
    }

    func testAStoppedEngineNeverNeedsStopping() {
        var policy = EnginePolicy(idleStopMs: 0)
        XCTAssertFalse(policy.shouldStop(running: false, busy: false, nowMs: 100))
    }

    func testNilKeepsTheEngineWarm() {
        var policy = EnginePolicy(idleStopMs: nil)
        XCTAssertFalse(policy.shouldStop(running: true, busy: false, nowMs: 0))
        XCTAssertFalse(policy.shouldStop(running: true, busy: false, nowMs: 10_000_000))
    }
}

final class TimingTests: XCTestCase {
    func testRunningStats() {
        var stats = RunningStats()
        XCTAssertNil(stats.meanUs)
        stats.add(10_000)
        stats.add(30_000)
        stats.add(20_000)
        XCTAssertEqual(stats.count, 3)
        XCTAssertEqual(stats.minUs, 10_000)
        XCTAssertEqual(stats.maxUs, 30_000)
        XCTAssertEqual(stats.meanUs, 20_000)
    }

    func testTheSpeechLineHasOnlyNumbersAndWords() {
        let report = SpeechTimingReport(
            frames: 12,
            firstFrameReceivedUs: 1_000_000,
            firstScheduledUs: 1_100_000,
            plannedStartUs: 1_140_000,
            outputLatencyUs: 10_000,
            underruns: 1,
            lostFrames: 0,
            droppedFrames: 2,
            cancelled: false
        )
        let line = TimingLog.line(report, clockErrorMs: 4.0)
        XCTAssertTrue(line.contains("12 frames"), line)
        XCTAssertTrue(line.contains("receive to schedule 100.0 ms"), line)
        XCTAssertTrue(line.contains("schedule to start 40.0 ms"), line)
        XCTAssertTrue(line.contains("receive to audible (est.) 150.0 ms"), line)
        XCTAssertTrue(line.contains("underruns 1"), line)
        XCTAssertTrue(line.contains("clock error 4.0 ms"), line)
        XCTAssertTrue(TimingLog.line(report, clockErrorMs: nil).contains("clock error unknown"))
    }

    func testTheMicLine() {
        var stats = RunningStats()
        stats.add(12_000)
        stats.add(30_000)
        let line = TimingLog.line(MicTimingReport(frames: 2, captureToSend: stats, discontinuities: 0, clockErrorMs: nil))
        XCTAssertTrue(line.contains("2 frames"), line)
        XCTAssertTrue(line.contains("min 12.0"), line)
        XCTAssertTrue(line.contains("max 30.0"), line)
        XCTAssertTrue(TimingLog.line(MicTimingReport(frames: 0, captureToSend: RunningStats(), discontinuities: 0, clockErrorMs: nil)).contains("no frames"))
    }
}

final class PCMTests: XCTestCase {
    func testRoundTrip() {
        let samples: [Int16] = [0, 1, -1, 32_767, -32_768, 0x1234]
        XCTAssertEqual(PCM.samples(from: PCM.bytes(from: samples)), samples)
    }

    func testAnOddTrailingByteIsIgnored() {
        XCTAssertEqual(PCM.samples(from: Data([0x01, 0x00, 0x7F])), [1])
    }

    func testMilliseconds() {
        XCTAssertEqual(PCM.milliseconds(samples: 320, sampleRate: 16_000), 20)
        XCTAssertEqual(PCM.milliseconds(samples: 441, sampleRate: 22_050), 20)
        XCTAssertEqual(PCM.milliseconds(samples: 100, sampleRate: 0), 0)
    }
}
