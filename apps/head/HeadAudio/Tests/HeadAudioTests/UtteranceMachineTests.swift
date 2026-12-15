import Foundation
import HeadCore
import XCTest

@testable import HeadAudio

final class UtteranceMachineTests: XCTestCase {
    /// 16 kHz frames of 20 ms hold 320 samples; the default prebuffer of 120 ms is six frames.
    private let frameSamples = 320

    private func makeMachine(_ configure: (inout UtteranceConfiguration) -> Void = { _ in }) -> UtteranceMachine {
        var configuration = UtteranceConfiguration()
        configure(&configuration)
        return UtteranceMachine(hasSpeaker: true, configuration: configuration)
    }

    private func begin(_ machine: inout UtteranceMachine, utterance: UInt32 = 7, rate: Int = 16_000, nowUs: Int64 = 0) {
        _ = machine.handle(.begin(TtsBegin(utterance: utterance, sampleRate: rate), re: 1), nowUs: nowUs)
    }

    /// Sends `count` frames of 20 ms, `stepUs` apart, starting at `startUs`, with seq from `firstSeq`.
    @discardableResult
    private func send(
        _ machine: inout UtteranceMachine,
        count: Int,
        firstSeq: UInt32 = 0,
        utterance: UInt32 = 7,
        startUs: Int64 = 0,
        stepUs: Int64 = 20_000
    ) -> [UtteranceEffect] {
        var effects: [UtteranceEffect] = []
        for index in 0..<count {
            let frame = Make.ttsFrame(utterance: utterance, seq: firstSeq + UInt32(index))
            effects += machine.handle(.frame(frame), nowUs: startUs + Int64(index) * stepUs)
        }
        return effects
    }

    // MARK: - Begin

    func testBeginPreparesThePlayer() {
        var machine = makeMachine()
        let effects = machine.handle(.begin(TtsBegin(utterance: 7, sampleRate: 24_000), re: 1), nowUs: 0)
        XCTAssertEqual(effects, [.prepare(sampleRate: 24_000)])
        XCTAssertTrue(machine.isActive)
        XCTAssertEqual(machine.activeUtterance, 7)
    }

    func testASecondBeginIsRefused() {
        var machine = makeMachine()
        begin(&machine)
        let effects = machine.handle(.begin(TtsBegin(utterance: 8, sampleRate: 16_000), re: 5), nowUs: 0)
        XCTAssertEqual(effects.errors.map { $0.code }, [UtteranceMachine.busyCode])
        XCTAssertEqual(effects.errors.map { $0.re }, [5])
        XCTAssertEqual(machine.activeUtterance, 7, "the first utterance goes on")
    }

    func testAPhoneWithoutSpeakerRefusesWith3005() {
        var machine = UtteranceMachine(hasSpeaker: false)
        let effects = machine.handle(.begin(TtsBegin(utterance: 7, sampleRate: 16_000), re: 5), nowUs: 0)
        XCTAssertEqual(effects.errors.map { $0.code }, [ErrorCode.capabilityMissing])
        XCTAssertFalse(machine.isActive)
    }

    // MARK: - Playback buffer

    func testAudioIsHeldBackUntilThePrebufferIsFull() {
        var machine = makeMachine()
        begin(&machine)
        let early = send(&machine, count: 5)
        XCTAssertTrue(early.isEmpty, "100 ms is below the 120 ms prebuffer")

        let sixth = machine.handle(.frame(Make.ttsFrame(utterance: 7, seq: 5)), nowUs: 100_000)
        XCTAssertEqual(sixth.scheduled.count, 6)
        XCTAssertEqual(sixth.scheduled.map { $0.count }, Array(repeating: frameSamples, count: 6))
    }

    func testOnlyTheFirstChunkCarriesTheStartTimeAndItIsAheadOfNow() {
        var machine = makeMachine { $0.outputLatencyUs = 10_000 }
        begin(&machine)
        let effects = send(&machine, count: 6, startUs: 1_000_000)

        // The sixth frame arrives at 1 100 000: start 40 ms later.
        XCTAssertEqual(effects.scheduled.map { $0.startAt }, [1_140_000, nil, nil, nil, nil, nil])
        let started = effects.playouts
        XCTAssertEqual(started.count, 1)
        XCTAssertEqual(started[0].utterance, 7)
        XCTAssertEqual(started[0].startedAtPhoneUs, 1_150_000, "planned start plus output latency")
        XCTAssertNil(started[0].endedAtPhoneUs)
        XCTAssertEqual(started[0].underruns, 0)
        XCTAssertFalse(started[0].cancelled)
    }

    func testTheStartedPlayoutIsSentOnlyOnce() {
        var machine = makeMachine()
        begin(&machine)
        send(&machine, count: 6)
        let later = send(&machine, count: 3, firstSeq: 6, startUs: 120_000)
        XCTAssertEqual(later.playouts.count, 0)
        XCTAssertEqual(later.scheduled.map { $0.startAt }, [nil, nil, nil])
    }

    func testAShortUtteranceStartsWhenTheEndArrives() {
        var machine = makeMachine()
        begin(&machine)
        XCTAssertTrue(send(&machine, count: 2).isEmpty)
        let end = machine.handle(.end(TtsEnd(utterance: 7), re: 2), nowUs: 50_000)
        XCTAssertEqual(end.scheduled.count, 2)
        XCTAssertEqual(end.scheduled.first?.startAt, 90_000)
        XCTAssertEqual(end.playouts.count, 1)
        XCTAssertNil(end.playouts[0].endedAtPhoneUs)
    }

    func testTheEndIsReportedWhenTheLastChunkFinishes() {
        var machine = makeMachine()
        begin(&machine)
        send(&machine, count: 2)
        _ = machine.handle(.end(TtsEnd(utterance: 7), re: 2), nowUs: 50_000)

        XCTAssertTrue(machine.handle(.chunkPlayed(samples: frameSamples), nowUs: 100_000).isEmpty)
        let done = machine.handle(.chunkPlayed(samples: frameSamples), nowUs: 130_000)
        XCTAssertEqual(done.playouts.count, 1)
        XCTAssertEqual(done.playouts[0].endedAtPhoneUs, 130_000)
        XCTAssertEqual(done.playouts[0].startedAtPhoneUs, 90_000)
        XCTAssertEqual(done.playouts[0].underruns, 0)
        XCTAssertFalse(done.playouts[0].cancelled)
        XCTAssertFalse(machine.isActive)
    }

    func testAnUtteranceWithoutAudioReportsAStartAndAnEndAtOnce() {
        var machine = makeMachine()
        begin(&machine)
        let effects = machine.handle(.end(TtsEnd(utterance: 7), re: 2), nowUs: 500_000)
        XCTAssertEqual(
            effects.playouts,
            [PlayoutReport(utterance: 7, startedAtPhoneUs: 500_000, endedAtPhoneUs: 500_000, underruns: 0, cancelled: false)]
        )
        XCTAssertFalse(machine.isActive)
    }

    func testTheMachineIsFreeForTheNextUtteranceAfterTheEnd() {
        var machine = makeMachine()
        begin(&machine)
        _ = machine.handle(.end(TtsEnd(utterance: 7), re: 2), nowUs: 0)
        let effects = machine.handle(.begin(TtsBegin(utterance: 8, sampleRate: 16_000), re: 3), nowUs: 1)
        XCTAssertEqual(effects, [.prepare(sampleRate: 16_000)])
    }

    // MARK: - Underruns

    /// Starts an utterance, gives the player six frames and lets it play all of them.
    private func startedAndDrained(_ machine: inout UtteranceMachine) {
        begin(&machine)
        send(&machine, count: 6)
        _ = machine.handle(.chunkPlayed(samples: frameSamples * 6), nowUs: 300_000)
    }

    func testAGapInTheAudioCountsAsAnUnderrunWhenMoreAudioArrives() {
        var machine = makeMachine()
        startedAndDrained(&machine)

        // One frame arrives later: it is held back until 120 ms are waiting.
        let late = machine.handle(.frame(Make.ttsFrame(utterance: 7, seq: 6)), nowUs: 400_000)
        XCTAssertTrue(late.scheduled.isEmpty)
        let more = send(&machine, count: 4, firstSeq: 7, startUs: 420_000)
        XCTAssertTrue(more.scheduled.isEmpty, "100 ms is still below the resume threshold")
        let resumed = machine.handle(.frame(Make.ttsFrame(utterance: 7, seq: 11)), nowUs: 500_000)
        XCTAssertEqual(resumed.scheduled.count, 6)
        XCTAssertEqual(resumed.scheduled.map { $0.startAt }, [nil, nil, nil, nil, nil, nil])

        _ = machine.handle(.end(TtsEnd(utterance: 7), re: 2), nowUs: 510_000)
        let done = machine.handle(.chunkPlayed(samples: frameSamples * 6), nowUs: 700_000)
        XCTAssertEqual(done.playouts.first?.underruns, 1)
        XCTAssertEqual(done.timings.first?.underruns, 1)
    }

    func testRunningDryAndThenEndingIsNotAnUnderrun() {
        var machine = makeMachine()
        startedAndDrained(&machine)
        let end = machine.handle(.end(TtsEnd(utterance: 7), re: 2), nowUs: 310_000)
        XCTAssertEqual(end.playouts.count, 1)
        XCTAssertEqual(end.playouts[0].underruns, 0)
        XCTAssertEqual(end.playouts[0].endedAtPhoneUs, 310_000)
        XCTAssertFalse(machine.isActive)
    }

    func testTheEndFlushesAudioHeldBackAfterAnUnderrun() {
        var machine = makeMachine()
        startedAndDrained(&machine)
        _ = machine.handle(.frame(Make.ttsFrame(utterance: 7, seq: 6)), nowUs: 400_000)
        let end = machine.handle(.end(TtsEnd(utterance: 7), re: 2), nowUs: 410_000)
        XCTAssertEqual(end.scheduled.count, 1, "the end overrides the resume threshold")
        let done = machine.handle(.chunkPlayed(samples: frameSamples), nowUs: 450_000)
        XCTAssertEqual(done.playouts.first?.underruns, 1)
    }

    func testTwoGapsCountTwice() {
        var machine = makeMachine { $0.resumeMs = 20 }
        startedAndDrained(&machine)
        // First gap.
        _ = machine.handle(.frame(Make.ttsFrame(utterance: 7, seq: 6)), nowUs: 400_000)
        _ = machine.handle(.chunkPlayed(samples: frameSamples), nowUs: 430_000)
        // Second gap.
        _ = machine.handle(.frame(Make.ttsFrame(utterance: 7, seq: 7)), nowUs: 500_000)
        _ = machine.handle(.end(TtsEnd(utterance: 7), re: 2), nowUs: 510_000)
        let done = machine.handle(.chunkPlayed(samples: frameSamples), nowUs: 540_000)
        XCTAssertEqual(done.playouts.first?.underruns, 2)
    }

    // MARK: - Cancel

    func testCancelStopsThePlayerAndAcknowledges() {
        var machine = makeMachine { $0.outputLatencyUs = 0 }
        begin(&machine)
        send(&machine, count: 6, startUs: 0)
        let effects = machine.handle(.cancel(TtsCancel(utterance: 7), re: 9), nowUs: 400_000)

        XCTAssertEqual(effects.first, .stopPlayback)
        XCTAssertEqual(effects.acks.map { $0.ok }, [true])
        XCTAssertEqual(effects.acks.map { $0.re }, [9])
        let playout = effects.playouts[0]
        XCTAssertTrue(playout.cancelled)
        XCTAssertEqual(playout.startedAtPhoneUs, 140_000)
        XCTAssertEqual(playout.endedAtPhoneUs, 400_000)
        XCTAssertFalse(machine.isActive)
    }

    func testCancelBeforeAnythingPlayedReportsAStartAndAnEndAtTheSameTime() {
        var machine = makeMachine()
        begin(&machine)
        send(&machine, count: 2)
        let effects = machine.handle(.cancel(TtsCancel(utterance: 7), re: 9), nowUs: 200_000)
        let playout = effects.playouts[0]
        XCTAssertEqual(playout.startedAtPhoneUs, 200_000)
        XCTAssertEqual(playout.endedAtPhoneUs, 200_000)
        XCTAssertTrue(playout.cancelled)
        XCTAssertTrue(effects.timings.isEmpty, "nothing played, nothing to time")
    }

    func testTheEndIsNeverBeforeTheStart() {
        // The reported start is the planned start plus the output latency, in the future.
        var machine = makeMachine { $0.outputLatencyUs = 30_000 }
        begin(&machine)
        send(&machine, count: 6, startUs: 0)  // the player starts at 140 ms, audible at 170 ms
        let effects = machine.handle(.cancel(TtsCancel(utterance: 7), re: 9), nowUs: 110_000)
        XCTAssertEqual(effects.playouts[0].startedAtPhoneUs, 170_000)
        XCTAssertEqual(effects.playouts[0].endedAtPhoneUs, 170_000)
    }

    func testCancelOfAnUnknownUtteranceIsRefusedWith2002() {
        var machine = makeMachine()
        begin(&machine)
        let effects = machine.handle(.cancel(TtsCancel(utterance: 99), re: 9), nowUs: 0)
        XCTAssertEqual(effects.acks.map { $0.ok }, [false])
        XCTAssertEqual(effects.acks.map { $0.code }, [ErrorCode.noSuchSession])
        XCTAssertTrue(machine.isActive)
    }

    func testCancelWithNothingActiveIsRefusedWith2002() {
        var machine = makeMachine()
        let effects = machine.handle(.cancel(TtsCancel(utterance: 7), re: 9), nowUs: 0)
        XCTAssertEqual(effects.acks.map { $0.code }, [ErrorCode.noSuchSession])
    }

    func testCancellingTheLastUtteranceAgainIsAcknowledged() {
        var machine = makeMachine()
        begin(&machine)
        _ = machine.handle(.cancel(TtsCancel(utterance: 7), re: 9), nowUs: 0)
        let again = machine.handle(.cancel(TtsCancel(utterance: 7), re: 10), nowUs: 1)
        XCTAssertEqual(again.acks.map { $0.ok }, [true])
        XCTAssertEqual(again, [.send(.ack(Ack(ok: true)), re: 10)])
    }

    func testFramesAndEndOfACancelledUtteranceAreDroppedQuietly() {
        var machine = makeMachine()
        begin(&machine)
        send(&machine, count: 2)
        _ = machine.handle(.cancel(TtsCancel(utterance: 7), re: 9), nowUs: 100_000)

        let late = send(&machine, count: 3, firstSeq: 2, startUs: 110_000)
        XCTAssertTrue(late.isEmpty, "no error for what the bridge could not know yet")
        XCTAssertEqual(machine.lateFrames, 3)
        XCTAssertTrue(machine.handle(.end(TtsEnd(utterance: 7), re: 3), nowUs: 200_000).isEmpty)
    }

    // MARK: - Frames outside the window

    func testAFrameWithoutAnActiveUtteranceIsReported2004() {
        var machine = makeMachine()
        let effects = machine.handle(.frame(Make.ttsFrame(utterance: 7, seq: 0)), nowUs: 0)
        XCTAssertEqual(effects.errors.map { $0.code }, [ErrorCode.binaryOutsideWindow])
        XCTAssertEqual(effects.errors.map { $0.re }, [nil])
    }

    func testAFrameOfAnotherUtteranceIsReported2004AndNotPlayed() {
        var machine = makeMachine()
        begin(&machine)
        let effects = send(&machine, count: 6, utterance: 99)
        XCTAssertEqual(effects.errors.map { $0.code }, [ErrorCode.binaryOutsideWindow])
        XCTAssertTrue(effects.scheduled.isEmpty)
    }

    func testAFrameAfterTheEndIsReported2004() {
        var machine = makeMachine()
        begin(&machine)
        send(&machine, count: 6)
        _ = machine.handle(.end(TtsEnd(utterance: 7), re: 2), nowUs: 150_000)
        let effects = machine.handle(.frame(Make.ttsFrame(utterance: 7, seq: 6)), nowUs: 160_000)
        XCTAssertEqual(effects.errors.map { $0.code }, [ErrorCode.binaryOutsideWindow])
    }

    func testErrorsForDiscardedFramesAreRateLimited() {
        var machine = makeMachine()
        // 50 frames in 100 ms outside any window: one error, not fifty.
        let effects = send(&machine, count: 50, stepUs: 2_000)
        XCTAssertEqual(effects.errors.count, 1)

        let after = machine.handle(.frame(Make.ttsFrame(utterance: 7, seq: 0)), nowUs: 1_200_000)
        XCTAssertEqual(after.errors.count, 1, "a new error after the interval")
    }

    func testTheEndOfAnUnknownUtteranceIsAnError2002() {
        var machine = makeMachine()
        let effects = machine.handle(.end(TtsEnd(utterance: 5), re: 4), nowUs: 0)
        XCTAssertEqual(effects.errors.map { $0.code }, [ErrorCode.noSuchSession])
        XCTAssertEqual(effects.errors.map { $0.re }, [4])
    }

    // MARK: - Bad frames

    func testFramesThatBreakTheFormatAreDiscardedWith1004() {
        var machine = makeMachine { $0.errorReportIntervalMs = 0 }
        begin(&machine)

        let odd = Make.ttsFrame(utterance: 7, seq: 0)
        let oddFrame = BinaryFrame(header: odd.header, payload: odd.payload.dropLast())
        XCTAssertEqual(machine.handle(.frame(oddFrame), nowUs: 0).errors.map { $0.code }, [ErrorCode.invalidField])

        let tooShort = Make.ttsFrame(utterance: 7, seq: 0, ms: 10)
        XCTAssertEqual(machine.handle(.frame(tooShort), nowUs: 1).errors.map { $0.code }, [ErrorCode.invalidField])

        let tooLong = Make.ttsFrame(utterance: 7, seq: 0, ms: 300)
        XCTAssertEqual(machine.handle(.frame(tooLong), nowUs: 2).errors.map { $0.code }, [ErrorCode.invalidField])

        // None of them counted: the next valid frame still has seq 0 and is accepted.
        let good = machine.handle(.frame(Make.ttsFrame(utterance: 7, seq: 0)), nowUs: 3)
        XCTAssertTrue(good.errors.isEmpty)
    }

    func testARepeatedSeqIsDroppedAndAGapIsCounted() {
        var machine = makeMachine { $0.prebufferMs = 20 }
        begin(&machine)
        XCTAssertEqual(machine.handle(.frame(Make.ttsFrame(utterance: 7, seq: 0)), nowUs: 0).scheduled.count, 1)
        // The same seq again: dropped.
        XCTAssertTrue(machine.handle(.frame(Make.ttsFrame(utterance: 7, seq: 0)), nowUs: 10_000).scheduled.isEmpty)
        // seq 1 and 2 were lost: the frame with seq 3 is played and the loss is counted.
        XCTAssertEqual(machine.handle(.frame(Make.ttsFrame(utterance: 7, seq: 3)), nowUs: 20_000).scheduled.count, 1)

        _ = machine.handle(.end(TtsEnd(utterance: 7), re: 2), nowUs: 30_000)
        let done = machine.handle(.chunkPlayed(samples: frameSamples * 2), nowUs: 100_000)
        let timing = done.timings.first
        XCTAssertEqual(timing?.lostFrames, 2)
        XCTAssertEqual(timing?.droppedFrames, 1)
        XCTAssertEqual(timing?.frames, 2)
    }

    func testAFullBufferDropsFramesInsteadOfGrowing() {
        var machine = makeMachine {
            $0.prebufferMs = 40
            $0.maxBufferedMs = 100
        }
        begin(&machine)
        // Five frames of 20 ms fit in 100 ms; the sixth does not.
        let effects = send(&machine, count: 6)
        XCTAssertEqual(effects.scheduled.count, 5)
        XCTAssertEqual(effects.errors.map { $0.code }, [ErrorCode.invalidField])
    }

    // MARK: - Stall

    func testAnUtteranceThatNeverEndsIsCancelledByTheWatchdog() {
        var machine = makeMachine()
        begin(&machine, nowUs: 0)
        XCTAssertTrue(machine.handle(.tick, nowUs: 9_999_000).isEmpty)
        let effects = machine.handle(.tick, nowUs: 10_001_000)
        XCTAssertTrue(effects.contains(.stopPlayback))
        XCTAssertEqual(effects.playouts.count, 1)
        XCTAssertTrue(effects.playouts[0].cancelled)
        XCTAssertFalse(machine.isActive)
    }

    func testPlayingKeepsTheWatchdogAtBay() {
        var machine = makeMachine()
        begin(&machine, nowUs: 0)
        send(&machine, count: 6, startUs: 0)
        // The player reports progress every 8 s, so there is never a 10 s silence.
        for step in 1...3 {
            _ = machine.handle(.chunkPlayed(samples: 0), nowUs: Int64(step) * 8_000_000)
            XCTAssertTrue(machine.handle(.tick, nowUs: Int64(step) * 8_000_000 + 1_000).isEmpty)
        }
        XCTAssertTrue(machine.isActive)
    }

    // MARK: - Interruption and safe state

    func testSafeStateAndInterruptionCancelTheUtterance() {
        for event in [UtteranceEvent.safeState, .interrupted] {
            var machine = makeMachine()
            begin(&machine)
            send(&machine, count: 6)
            let effects = machine.handle(event, nowUs: 300_000)
            XCTAssertEqual(effects.first, .stopPlayback)
            XCTAssertEqual(effects.playouts.count, 1)
            XCTAssertTrue(effects.playouts[0].cancelled)
            XCTAssertFalse(machine.isActive)
        }
    }

    func testSafeStateWithNothingActiveDoesNothing() {
        var machine = makeMachine()
        XCTAssertTrue(machine.handle(.safeState, nowUs: 0).isEmpty)
        XCTAssertTrue(machine.handle(.interrupted, nowUs: 0).isEmpty)
    }

    // MARK: - Measurement points

    func testTheTimingReportHasTheThreePointsOfTheLatencyChain() throws {
        var machine = makeMachine { $0.outputLatencyUs = 10_000 }
        begin(&machine)
        // The first frame reaches the app at 1.000 s; the sixth, which fills the buffer, at 1.100 s.
        send(&machine, count: 6, startUs: 1_000_000)
        _ = machine.handle(.end(TtsEnd(utterance: 7), re: 2), nowUs: 1_110_000)
        let done = machine.handle(.chunkPlayed(samples: frameSamples * 6), nowUs: 1_300_000)

        let timing = try XCTUnwrap(done.timings.first)
        XCTAssertEqual(timing.firstFrameReceivedUs, 1_000_000)
        XCTAssertEqual(timing.firstScheduledUs, 1_100_000)
        XCTAssertEqual(timing.plannedStartUs, 1_140_000)
        XCTAssertEqual(timing.receiveToScheduleUs, 100_000)
        XCTAssertEqual(timing.scheduleToStartUs, 40_000)
        XCTAssertEqual(timing.receiveToAudibleUs, 150_000)
        XCTAssertEqual(timing.frames, 6)
        XCTAssertFalse(timing.cancelled)
    }
}
