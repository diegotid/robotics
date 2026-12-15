import Foundation
import HeadCore
import XCTest

@testable import HeadAudio

final class AudioMachineTests: XCTestCase {
    private func eyes() -> AudioMachine { AudioMachine(role: .eyes) }
    private func mouth() -> AudioMachine { AudioMachine(role: .mouth) }

    private func command(_ message: Message, seq: UInt32 = 1) -> AudioEvent {
        .command(Make.envelope(message, seq: seq))
    }

    /// Opens microphone session `session` and starts the capture at `nowUs`.
    private func openMic(_ machine: inout AudioMachine, session: UInt32 = 5, nowUs: Int64 = 1_000_000) {
        _ = machine.handle(command(.micOpen(MicOpen(session: session, maxMs: 15_000)), seq: 10), context: Make.context(nowUs: nowUs))
        _ = machine.handle(.captureStarted, context: Make.context(nowUs: nowUs))
    }

    /// Begins utterance `utterance` and plays six frames so that the player is running.
    private func playVoice(_ machine: inout AudioMachine, utterance: UInt32 = 7) {
        _ = machine.handle(command(.ttsBegin(TtsBegin(utterance: utterance, sampleRate: 16_000)), seq: 20), context: Make.context())
        for index in 0..<6 {
            _ = machine.handle(.binary(Make.ttsFrame(utterance: utterance, seq: UInt32(index))), context: Make.context(nowUs: Int64(index) * 20_000))
        }
    }

    // MARK: - Capabilities and roles

    func testOnlyTheEyesPhoneAdvertisesMicrophoneAndSpeaker() {
        XCTAssertEqual(AudioMachine.capabilities(for: .eyes), [.mic, .speaker])
        XCTAssertEqual(AudioMachine.capabilities(for: .mouth), [])
    }

    func testTheMicrophoneIsClosedAtStartUp() {
        let machine = eyes()
        XCTAssertFalse(machine.micOpen)
        XCTAssertFalse(machine.isBusy)
        XCTAssertFalse(machine.interrupted)
    }

    func testTheMouthPhoneRefusesEveryAudioCommandAndNeverAsksForTheEngine() {
        var machine = mouth()
        let context = Make.context(permission: .authorized)

        let mic = machine.handle(command(.micOpen(MicOpen(session: 1, maxMs: 15_000)), seq: 3), context: context)
        XCTAssertEqual(mic, [.send(.ack(Ack(ok: false, code: ErrorCode.capabilityMissing)), re: 3)])

        let voice = machine.handle(command(.ttsBegin(TtsBegin(utterance: 1, sampleRate: 16_000)), seq: 4), context: context)
        XCTAssertEqual(voice.errors.map { $0.code }, [ErrorCode.capabilityMissing])

        let sound = machine.handle(command(.soundPlay(SoundPlay(id: "chime")), seq: 5), context: context)
        XCTAssertEqual(sound.errors.map { $0.code }, [ErrorCode.capabilityMissing])
        XCTAssertTrue(sound.sounds.isEmpty)

        let close = machine.handle(command(.micClose(MicClose(session: 1)), seq: 6), context: context)
        XCTAssertEqual(close.acks.map { $0.code }, [ErrorCode.noSuchSession])

        XCTAssertFalse(machine.isBusy)
        XCTAssertFalse(machine.micOpen)
        for effects in [mic, voice, sound, close] {
            XCTAssertFalse(effects.contains(.startCapture(session: 1)))
            XCTAssertFalse(effects.contains(.requestMicPermission))
            XCTAssertFalse(effects.contains(.resetEngine))
        }
    }

    // MARK: - Microphone

    func testMicOpenFollowsTheProtocolSequence() {
        var machine = eyes()
        let open = machine.handle(command(.micOpen(MicOpen(session: 5, maxMs: 15_000)), seq: 10), context: Make.context())
        XCTAssertEqual(open, [.startCapture(session: 5)])
        XCTAssertFalse(machine.micOpen)
        XCTAssertTrue(machine.isBusy)

        let started = machine.handle(.captureStarted, context: Make.context(nowUs: 1_000_000))
        XCTAssertEqual(started, [.send(.ack(Ack(ok: true)), re: 10)])
        XCTAssertTrue(machine.micOpen, "this is what heartbeat.mic_open reports")
    }

    func testTheFirstUseAsksForThePermissionOnlyOnMicOpen() {
        var machine = eyes()
        let asked = machine.handle(
            command(.micOpen(MicOpen(session: 5, maxMs: 15_000)), seq: 10),
            context: Make.context(permission: .notDetermined)
        )
        XCTAssertEqual(asked, [.requestMicPermission])
        XCTAssertEqual(machine.handle(.micPermissionResult(granted: true), context: Make.context()), [.startCapture(session: 5)])
    }

    func testASecondMicOpenIsRefusedWith2001() {
        var machine = eyes()
        openMic(&machine)
        let second = machine.handle(command(.micOpen(MicOpen(session: 6, maxMs: 15_000)), seq: 11), context: Make.context())
        XCTAssertEqual(second, [.send(.ack(Ack(ok: false, code: ErrorCode.micAlreadyOpen)), re: 11)])
        XCTAssertTrue(machine.micOpen)
    }

    func testTheSessionClosesOnTheTimerWithTheLimitOfHelloAck() {
        var machine = eyes()
        _ = machine.handle(.configure(SessionParameters(micMaxMs: 5_000, heartbeatMs: 1_000, linkTimeoutMs: 3_000)), context: Make.context())
        openMic(&machine, nowUs: 1_000_000)  // the capture runs from 1 000 ms on

        XCTAssertTrue(machine.handle(.tick, context: Make.context(nowUs: 5_999_000)).isEmpty)
        let closed = machine.handle(.tick, context: Make.context(nowUs: 6_000_000))
        XCTAssertEqual(closed.micClosedReasons, [.timeout])
        XCTAssertTrue(closed.contains(.stopCapture))
        XCTAssertFalse(machine.micOpen)
    }

    func testMicCloseClosesTheSession() {
        var machine = eyes()
        openMic(&machine)
        let effects = machine.handle(command(.micClose(MicClose(session: 5)), seq: 12), context: Make.context())
        XCTAssertEqual(effects.micClosedReasons, [.requested])
        XCTAssertEqual(effects.acks.map { $0.ok }, [true])
        XCTAssertFalse(machine.micOpen)
    }

    func testCaptureFailureWhileOpenClosesAndReports3004() {
        var machine = eyes()
        openMic(&machine)
        let effects = machine.handle(.captureFailed(.sessionFailed), context: Make.context())
        XCTAssertEqual(effects.micClosedReasons, [.interrupted])
        XCTAssertEqual(effects.errors.map { $0.code }, [ErrorCode.audioInterrupted])
        XCTAssertEqual(effects.last, .resetEngine)
    }

    // MARK: - Local sounds

    func testAnUnknownSoundIsAnError2003() {
        var machine = eyes()
        let effects = machine.handle(command(.soundPlay(SoundPlay(id: "nope")), seq: 8), context: Make.context())
        XCTAssertEqual(effects, [.send(.error(ErrorBody(code: ErrorCode.unknownSound, message: "unknown sound id")), re: 8)])
    }

    func testAKnownSoundPlaysNowWithFullGainByDefault() {
        var machine = eyes()
        let effects = machine.handle(command(.soundPlay(SoundPlay(id: "chime"))), context: Make.context())
        XCTAssertEqual(effects, [.playSound(SoundRequest(id: "chime", gain: 1, startAtPhoneUs: nil))])
    }

    func testGainIsPassedOn() {
        var machine = eyes()
        let effects = machine.handle(command(.soundPlay(SoundPlay(id: "blip", gain: 0.25))), context: Make.context())
        XCTAssertEqual(effects.sounds.map { $0.gain }, [0.25])
    }

    func testEveryBuiltInSoundIsKnown() {
        var machine = eyes()
        for id in SoundCatalog.builtIn.ids {
            let effects = machine.handle(command(.soundPlay(SoundPlay(id: id))), context: Make.context())
            XCTAssertEqual(effects.sounds.map { $0.id }, [id])
        }
    }

    func testATimedSoundIsConvertedToThePhoneClock() {
        var machine = eyes()
        // Common clock = phone clock + 5 s. Now is 10 s on the phone, 15 000 ms common.
        let context = Make.context(nowUs: 10_000_000, offsetUs: 5_000_000)
        let effects = machine.handle(command(.soundPlay(SoundPlay(id: "tick", at: 15_500))), context: context)
        XCTAssertEqual(effects.sounds.map { $0.startAtPhoneUs }, [10_500_000])
    }

    func testATimedSoundBeforeTheFirstClockSetPlaysOnReception() {
        var machine = eyes()
        let context = Make.context(nowUs: 10_000_000, offsetUs: nil)
        let effects = machine.handle(command(.soundPlay(SoundPlay(id: "tick", at: 15_500))), context: context)
        XCTAssertEqual(effects.sounds.map { $0.startAtPhoneUs }, [nil])
    }

    func testASoundMoreThanOneSecondLateIsDroppedAndOneTooFarAheadIsRejected() {
        var machine = eyes()
        let context = Make.context(nowUs: 10_000_000, offsetUs: 5_000_000)

        let late = machine.handle(command(.soundPlay(SoundPlay(id: "tick", at: 13_000))), context: context)
        XCTAssertTrue(late.isEmpty)

        let far = machine.handle(command(.soundPlay(SoundPlay(id: "tick", at: 26_000)), seq: 9), context: context)
        XCTAssertEqual(far.errors.map { $0.code }, [ErrorCode.invalidField])
        XCTAssertEqual(far.errors.map { $0.re }, [9])
        XCTAssertTrue(far.sounds.isEmpty)
    }

    // MARK: - Voice through the machine

    func testTheVoiceFlowsThroughTheMachine() {
        var machine = eyes()
        let begin = machine.handle(command(.ttsBegin(TtsBegin(utterance: 7, sampleRate: 24_000)), seq: 20), context: Make.context())
        XCTAssertEqual(begin, [.prepareSpeech(sampleRate: 24_000)])
        XCTAssertTrue(machine.isBusy)

        var scheduled: [AudioEffect] = []
        for index in 0..<6 {
            let frame = Make.ttsFrame(utterance: 7, seq: UInt32(index), rate: 24_000)
            scheduled += machine.handle(.binary(frame), context: Make.context(nowUs: Int64(index) * 20_000))
        }
        XCTAssertEqual(scheduled.scheduled.count, 6)
        XCTAssertEqual(scheduled.playouts.count, 1)
        XCTAssertNil(scheduled.playouts[0].endedAtPhoneUs)

        let cancel = machine.handle(command(.ttsCancel(TtsCancel(utterance: 7)), seq: 21), context: Make.context(nowUs: 500_000))
        XCTAssertTrue(cancel.contains(.stopSpeech))
        XCTAssertEqual(cancel.acks.map { $0.ok }, [true])
        XCTAssertTrue(cancel.playouts[0].cancelled)
        XCTAssertFalse(machine.isBusy)
    }

    // MARK: - Interruptions

    func testAnInterruptionEndsMicrophoneAndVoiceAndReportsOnce() {
        var machine = eyes()
        openMic(&machine)
        playVoice(&machine)

        let effects = machine.handle(.interruption(.began), context: Make.context(nowUs: 600_000))
        XCTAssertEqual(effects.micClosedReasons, [.interrupted])
        XCTAssertTrue(effects.contains(.stopCapture))
        XCTAssertTrue(effects.contains(.stopSpeech))
        XCTAssertEqual(effects.playouts.count, 1)
        XCTAssertTrue(effects.playouts[0].cancelled)
        XCTAssertEqual(effects.errors.map { $0.code }, [ErrorCode.audioInterrupted], "one 3004 for the whole interruption")
        XCTAssertEqual(effects.errors.map { $0.re }, [nil])
        XCTAssertEqual(effects.last, .resetEngine)
        XCTAssertTrue(machine.interrupted)
        XCTAssertFalse(machine.micOpen)
        XCTAssertFalse(machine.isBusy)
    }

    func testAnInterruptionWhileIdleOnlyResetsTheEngine() {
        var machine = eyes()
        let effects = machine.handle(.interruption(.began), context: Make.context())
        XCTAssertEqual(effects, [.resetEngine])
        XCTAssertTrue(machine.interrupted)
    }

    func testDuringAnInterruptionNewAudioCommandsAreRefusedWith3004() {
        var machine = eyes()
        _ = machine.handle(.interruption(.began), context: Make.context())

        let mic = machine.handle(command(.micOpen(MicOpen(session: 1, maxMs: 15_000)), seq: 3), context: Make.context())
        XCTAssertEqual(mic, [.send(.ack(Ack(ok: false, code: ErrorCode.audioInterrupted)), re: 3)])

        let voice = machine.handle(command(.ttsBegin(TtsBegin(utterance: 1, sampleRate: 16_000)), seq: 4), context: Make.context())
        XCTAssertEqual(voice.errors.map { $0.code }, [ErrorCode.audioInterrupted])

        let sound = machine.handle(command(.soundPlay(SoundPlay(id: "chime")), seq: 5), context: Make.context())
        XCTAssertEqual(sound.errors.map { $0.code }, [ErrorCode.audioInterrupted])
        XCTAssertFalse(machine.isBusy)
    }

    func testNothingReopensByItselfWhenTheInterruptionEnds() {
        var machine = eyes()
        openMic(&machine)
        _ = machine.handle(.interruption(.began), context: Make.context())

        let ended = machine.handle(.interruption(.ended), context: Make.context())
        XCTAssertFalse(machine.interrupted)
        XCTAssertFalse(ended.contains(.startCapture(session: 5)))
        XCTAssertFalse(machine.micOpen, "the microphone stays closed until the bridge asks again")
        XCTAssertFalse(machine.isBusy)

        // The bridge can open it again.
        let again = machine.handle(command(.micOpen(MicOpen(session: 6, maxMs: 15_000)), seq: 30), context: Make.context())
        XCTAssertEqual(again, [.startCapture(session: 6)])
    }

    func testRouteChangesThatMoveTheAudioEndIt() {
        for reason in [RouteChangeReason.oldDeviceUnavailable, .newDeviceAvailable, .noSuitableRouteForCategory] {
            var machine = eyes()
            openMic(&machine)
            let effects = machine.handle(.interruption(.routeChanged(reason)), context: Make.context())
            XCTAssertEqual(effects.micClosedReasons, [.interrupted], "\(reason)")
            XCTAssertEqual(effects.errors.map { $0.code }, [ErrorCode.audioInterrupted], "\(reason)")
            XCTAssertFalse(machine.interrupted, "a route change is not a lasting interruption")
        }
    }

    func testRouteChangesCausedByTheAppAreIgnored() {
        for reason in [RouteChangeReason.categoryChange, .override, .wakeFromSleep, .routeConfigurationChange, .unknown] {
            var machine = eyes()
            openMic(&machine)
            XCTAssertTrue(machine.handle(.interruption(.routeChanged(reason)), context: Make.context()).isEmpty, "\(reason)")
            XCTAssertTrue(machine.micOpen)
        }
    }

    func testEngineConfigurationChangeAndMediaServicesResetEndTheAudio() {
        for kind in [AudioInterruption.engineConfigurationChanged, .mediaServicesReset] {
            var machine = eyes()
            playVoice(&machine)
            let effects = machine.handle(.interruption(kind), context: Make.context(nowUs: 400_000))
            XCTAssertTrue(effects.contains(.stopSpeech), "\(kind)")
            XCTAssertEqual(effects.errors.map { $0.code }, [ErrorCode.audioInterrupted], "\(kind)")
            XCTAssertEqual(effects.last, .resetEngine)
        }
    }

    func testRouteChangeReasonRawValuesMatchAVAudioSession() {
        XCTAssertEqual(RouteChangeReason(rawValue: 0), .unknown)
        XCTAssertEqual(RouteChangeReason(rawValue: 1), .newDeviceAvailable)
        XCTAssertEqual(RouteChangeReason(rawValue: 2), .oldDeviceUnavailable)
        XCTAssertEqual(RouteChangeReason(rawValue: 3), .categoryChange)
        XCTAssertEqual(RouteChangeReason(rawValue: 4), .override)
        XCTAssertEqual(RouteChangeReason(rawValue: 6), .wakeFromSleep)
        XCTAssertEqual(RouteChangeReason(rawValue: 7), .noSuitableRouteForCategory)
        XCTAssertEqual(RouteChangeReason(rawValue: 8), .routeConfigurationChange)
        XCTAssertEqual(RouteChangeReason(rawValue: 99), .unknown)
    }

    // MARK: - Safe state

    func testSafeStateClosesTheMicrophoneAndCancelsTheVoice() {
        var machine = eyes()
        openMic(&machine)
        playVoice(&machine)

        let effects = machine.handle(.safeState(.bridgeCommand(reason: "test")), context: Make.context(nowUs: 600_000))
        XCTAssertEqual(effects.micClosedReasons, [.safeState])
        XCTAssertTrue(effects.contains(.stopCapture))
        XCTAssertTrue(effects.contains(.stopSpeech))
        XCTAssertTrue(effects.playouts[0].cancelled)
        XCTAssertFalse(machine.micOpen)
        XCTAssertFalse(machine.isBusy)
        XCTAssertFalse(machine.interrupted, "the safe state is not an interruption")
    }

    func testLinkLossClosesTheMicrophoneWithLinkLost() {
        for cause in [SafeStateCause.linkTimeout, .linkLost] {
            var machine = eyes()
            openMic(&machine)
            let effects = machine.handle(.safeState(cause), context: Make.context())
            XCTAssertEqual(effects.micClosedReasons, [.linkLost], "\(cause)")
        }
    }

    func testLocalSoundsStillPlayAfterTheSafeStateAndTheLossOfTheLink() {
        var machine = eyes()
        _ = machine.handle(.safeState(.linkLost), context: Make.context())
        let effects = machine.handle(command(.soundPlay(SoundPlay(id: "sorry"))), context: Make.context())
        XCTAssertEqual(effects.sounds.map { $0.id }, ["sorry"])
    }

    func testTheSafeStateDoesNotAskForTheEngineToBeReset() {
        // Sounds already playing are not cut; the engine stops by itself when it is idle.
        var machine = eyes()
        openMic(&machine)
        let effects = machine.handle(.safeState(.linkTimeout), context: Make.context())
        XCTAssertFalse(effects.contains(.resetEngine))
    }

    // MARK: - Busy

    func testBusyFollowsTheMicrophoneAndTheVoice() {
        var machine = eyes()
        XCTAssertFalse(machine.isBusy)
        openMic(&machine)
        XCTAssertTrue(machine.isBusy)
        _ = machine.handle(command(.micClose(MicClose(session: 5))), context: Make.context())
        XCTAssertFalse(machine.isBusy)
        playVoice(&machine)
        XCTAssertTrue(machine.isBusy)
    }

    func testOtherMessagesAreIgnored() {
        var machine = eyes()
        let effects = machine.handle(command(.blink(Blink())), context: Make.context())
        XCTAssertTrue(effects.isEmpty)
    }
}
