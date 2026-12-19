import Foundation
import HeadAudio
import HeadCore
import HeadTransport

/// The microphone, the voice and the local sounds of one phone.
///
/// `AudioMachine` (HeadAudio, tested with `swift test`) decides what each command, system event
/// and timer tick means; this class carries out its effects with `AudioHardware` (AVFoundation)
/// and sends the messages. Only the eyes phone has audio. The mouth phone builds this object too,
/// so it answers the audio commands in the same way, but it never creates an `AudioHardware`: its
/// answer to every audio command is `3005` and the audio session is never touched.
///
/// Start-up. Nothing runs: no audio session, no engine, no timer, no tap. The microphone is
/// closed and `mic_open` is false until the bridge opens a session.
///
/// Threads. All logic runs on the transport queue (`TransportExecutor`), where the driver may be
/// used. `AudioHardware` has its own queue and reports back through `hardwareEvent`. The only
/// entry point from another thread is `playLocalSound`.
///
/// Privacy. No audio, text or identifier is logged or stored. The log lines carry counts and
/// durations only (`TimingLog`).
nonisolated final class AudioController: SafeStateResponder, @unchecked Sendable {
    /// How often the timer runs while something needs it.
    private static let tickMs = 50

    private let role: Role
    private let transport: TransportExecutor
    private let clockUs: @Sendable () -> Int64
    private let publishStatus: @Sendable (String) -> Void
    private var hardware: AudioHardware?

    // Transport queue only.
    private var machine: AudioMachine
    private weak var driver: SessionDriver?
    private var offsetUs: Int64?
    private var clockErrorMs: Double?
    private var enginePolicy: EnginePolicy
    private var engineRunning = false
    /// The idle stop was asked for and the hardware has not reported it yet. Without it the next
    /// tick (50 ms later) asks again and the log shows the line twice.
    private var stopRequested = false
    private var speechGeneration = 0
    private var timer: DispatchSourceTimer?
    private var lastStatus = ""
    private var warnedAboutClock = false

    // The microphone session in progress.
    private var framer: MicFramer?
    private var micStats = RunningStats()
    private var micFrames = 0

    // Local sounds: when every voice becomes free (phone clock, microseconds).
    private let allocator = VoiceAllocator(voices: 4)
    private var voiceBusyUntilUs: [Int64] = Array(repeating: 0, count: 4)

    /// - Parameters:
    ///   - engineIdleStopMs: How long the engine stays up after the last thing that needed it.
    ///     With voice processing the microphone hardware runs while the engine does, so the default
    ///     is short. Nil keeps it up (to measure the echo canceller warm; piece 7).
    ///   - publishStatus: One line for the setup panel. Called on the transport queue.
    init(
        role: Role,
        transport: TransportExecutor,
        clockUs: @escaping @Sendable () -> Int64 = PhoneClock.nowUs,
        engineIdleStopMs: Int? = 5_000,
        publishStatus: @escaping @Sendable (String) -> Void = { _ in }
    ) {
        self.role = role
        self.transport = transport
        self.clockUs = clockUs
        self.publishStatus = publishStatus
        self.machine = AudioMachine(role: role)
        self.enginePolicy = EnginePolicy(idleStopMs: engineIdleStopMs)
        if role == .eyes {
            hardware = AudioHardware { [weak self] event in
                guard let self else { return }
                self.transport.perform { self.hardwareEvent(event) }
            }
        }
        publishStatus(role == .eyes ? "Audio idle" : "No audio on this phone")
    }

    // MARK: - What `hello` says

    /// `mic` and `speaker` on the eyes phone; nothing on the mouth phone.
    var capabilities: [Capability] {
        AudioMachine.capabilities(for: role)
    }

    // MARK: - Transport queue: session

    func sessionOpened(driver: SessionDriver) {
        self.driver = driver
    }

    func configure(_ parameters: SessionParameters) {
        _ = machine.handle(.configure(parameters), context: makeContext(readPermission: false))
    }

    /// The last `clock.set`, or nil when the clock is no longer valid.
    func setClock(offsetUs: Int64?, errorMs: Double?) {
        self.offsetUs = offsetUs
        self.clockErrorMs = errorMs
        if offsetUs != nil { warnedAboutClock = false }
    }

    /// For the heartbeat: whether a microphone session is open.
    var micOpen: Bool { machine.micOpen }

    /// `mic.open`, `mic.close`, `tts.begin`, `tts.end`, `tts.cancel` and `sound.play`.
    func handle(command envelope: Envelope) {
        run(.command(envelope))
    }

    /// A binary frame of kind `0x02`.
    func handle(binary frame: BinaryFrame) {
        run(.binary(frame))
    }

    /// Safe state command, link timeout or closed connection: the microphone closes (with
    /// `mic.closed` if a session was open) and the utterance is cancelled. Local sounds go on.
    func closeForSafeState(_ cause: SafeStateCause) {
        run(.safeState(cause))
    }

    // MARK: - Any thread

    /// Plays one of the preloaded sounds now, without the bridge. It is what the setup panel uses
    /// and what a local reflex would use: it works with the link down.
    func playLocalSound(id: String) {
        transport.perform { [self] in
            guard role == .eyes, SoundCatalog.builtIn.contains(id), !machine.interrupted else { return }
            play(SoundRequest(id: id, gain: 1, startAtPhoneUs: nil))
            updateTimer()
        }
    }

    /// The app is shutting this head down (role change): release the audio at once. Runs on any
    /// thread; the state machine is on the transport queue and is dropped with this object.
    func shutdown() {
        transport.perform { [self] in
            closeTimer()
            hardware?.stopCapture()
            hardware?.reset()
        }
    }

    // MARK: - Machine

    /// `micPermission` is read only for the commands that need it (`mic.open`), not on every tick.
    private func makeContext(readPermission: Bool) -> AudioContext {
        AudioContext(
            nowUs: clockUs(),
            // The mouth phone never reads the audio session.
            micPermission: (readPermission && role == .eyes) ? AudioHardware.micPermission() : .denied,
            offsetUs: offsetUs
        )
    }

    private func run(_ event: AudioEvent) {
        var isCommand = false
        if case .command = event { isCommand = true }
        let context = makeContext(readPermission: isCommand)
        let effects = machine.handle(event, context: context)
        execute(effects, context: context)
        updateTimer()
    }

    private func execute(_ effects: [AudioEffect], context: AudioContext) {
        for effect in effects {
            switch effect {
            case .send(let message, let re):
                driver?.send(message, re: re)

            case .requestMicPermission:
                AppLog.info("audio", "asking for the microphone permission")
                AudioHardware.requestMicPermission { [weak self] granted in
                    guard let self else { return }
                    self.transport.perform {
                        AppLog.info("audio", "microphone permission \(granted ? "granted" : "denied")")
                        self.run(.micPermissionResult(granted: granted))
                    }
                }

            case .startCapture(let session):
                framer = MicFramer(session: session)
                micStats = RunningStats()
                micFrames = 0
                warnedAboutClock = false
                AppLog.info("audio", "microphone session opening")
                hardware?.startCapture()

            case .stopCapture:
                finishMicSession()
                hardware?.stopCapture()

            case .prepareSpeech(let rate):
                speechGeneration &+= 1
                hardware?.prepareSpeech(rate: rate, generation: speechGeneration)

            case .scheduleSpeech(let samples, let startAtPhoneUs):
                hardware?.scheduleSpeech(samples: samples, startAtPhoneUs: startAtPhoneUs, generation: speechGeneration)

            case .stopSpeech:
                speechGeneration &+= 1
                hardware?.stopSpeech(generation: speechGeneration)

            case .playout(let report):
                sendPlayout(report)

            case .speechTiming(let report):
                AppLog.info("audio", TimingLog.line(report, clockErrorMs: clockErrorMs))

            case .playSound(let request):
                play(request)

            case .resetEngine:
                finishMicSession()
                voiceBusyUntilUs = Array(repeating: 0, count: voiceBusyUntilUs.count)
                hardware?.reset()

            case .notice(let level, let text):
                AppLog.write(level, "audio", text)
            }
        }
    }

    // MARK: - Hardware events (transport queue)

    private func hardwareEvent(_ event: AudioHardware.Event) {
        switch event {
        case .captureStarted:
            AppLog.info("audio", "microphone capturing")
            run(.captureStarted)

        case .captureFailed(let failure):
            AppLog.warn("audio", "microphone did not start: \(failure.message)")
            run(.captureFailed(failure))

        case .micSamples(let samples, let firstSampleUs):
            micSamples(samples, firstSampleUs: firstSampleUs)

        case .chunkPlayed(let samples, let generation):
            // Chunks of an utterance that was cancelled report too, late: they are not news.
            guard generation == speechGeneration else { return }
            run(.chunkPlayed(samples: samples))

        case .system(let kind):
            AppLog.info("audio", "system audio event: \(Self.describe(kind))")
            run(.interruption(kind))

        case .engineReady(let outputLatencyUs, let summary):
            engineRunning = true
            stopRequested = false
            machine.setOutputLatency(us: outputLatencyUs)
            AppLog.info("audio", summary)
            refreshStatus(summary: "Audio running")
            updateTimer()

        case .engineRecovered(let tapReinstalled):
            AppLog.info("audio", "engine formats settled after the start, engine restarted, microphone tap reinstalled: \(tapReinstalled)")

        case .engineStopped:
            engineRunning = false
            stopRequested = false
            AppLog.info("audio", "engine stopped")
            refreshStatus(summary: "Audio idle")
            updateTimer()

        case .speechStarted(let plannedUs, let actualUs):
            let deltaMs = Double(actualUs - plannedUs) / 1000
            AppLog.info("audio", String(format: "tts first sample rendered %+.1f ms from the planned start", deltaMs))
        }
    }

    // MARK: - Microphone frames

    /// Cuts the captured audio into protocol frames and sends them, while the session is open and
    /// before its deadline. The check is repeated for every buffer, so a late timer cannot let
    /// audio out after `max_ms`.
    private func micSamples(_ samples: [Int16], firstSampleUs: Int64) {
        guard let session = machine.microphone.openSession, framer != nil else { return }
        let nowUs = clockUs()
        guard machine.microphone.acceptsFrames(session: session, nowMs: nowUs / 1000) else { return }
        guard let offsetUs else {
            if !warnedAboutClock {
                warnedAboutClock = true
                AppLog.warn("audio", "microphone frames not sent: the clock is not synchronized yet")
            }
            return
        }
        guard let frames = framer?.push(samples: samples, firstSampleUs: firstSampleUs) else { return }
        for frame in frames {
            // The framer works in the phone clock; the wire carries the common clock.
            let phoneUs = Int64(frame.header.tUs)
            var header = frame.header
            header.tUs = UInt64(max(0, phoneUs + offsetUs))
            if driver?.send(binary: BinaryFrame(header: header, payload: frame.payload)) == true {
                micFrames += 1
                // From the capture of the frame's last sample to the hand-over to the transport.
                micStats.add(nowUs - (phoneUs + AudioConstants.micFrameDurationUs))
            }
        }
    }

    private func finishMicSession() {
        guard let framer else { return }
        if micFrames > 0 || framer.discontinuities > 0 {
            let report = MicTimingReport(
                frames: micFrames,
                captureToSend: micStats,
                discontinuities: framer.discontinuities,
                clockErrorMs: clockErrorMs
            )
            AppLog.info("audio", TimingLog.line(report))
        }
        self.framer = nil
        micFrames = 0
        micStats = RunningStats()
    }

    // MARK: - Playout and sounds

    private func sendPlayout(_ report: PlayoutReport) {
        guard let offsetUs else {
            AppLog.warn("audio", "tts.playout not sent: the clock is not synchronized")
            return
        }
        func common(_ phoneUs: Int64) -> Int64 { max(0, (phoneUs + offsetUs) / 1000) }
        let body = TtsPlayout(
            utterance: report.utterance,
            startedAt: common(report.startedAtPhoneUs),
            endedAt: report.endedAtPhoneUs.map(common),
            underruns: report.underruns,
            cancelled: report.cancelled
        )
        driver?.send(.ttsPlayout(body))
    }

    private func play(_ request: SoundRequest) {
        guard let hardware, let spec = SoundCatalog.builtIn.spec(for: request.id) else { return }
        let nowUs = clockUs()
        // A time up to one second in the past is allowed by the protocol: play at once then.
        let startUs = max(request.startAtPhoneUs ?? nowUs, nowUs)
        let voice = allocator.choose(busyUntilUs: voiceBusyUntilUs, startUs: startUs)
        voiceBusyUntilUs[voice] = startUs + Int64(spec.durationMs) * 1000
        hardware.playSound(
            id: request.id,
            gain: request.gain,
            voice: voice,
            startAtPhoneUs: request.startAtPhoneUs.map { max($0, nowUs) }
        )
    }

    // MARK: - Timer and engine idle

    private func soundsBusy(at nowUs: Int64) -> Bool {
        voiceBusyUntilUs.contains { $0 > nowUs }
    }

    /// The timer runs only while something needs it: a microphone session, an utterance, a sound
    /// or an engine that may stop.
    private func updateTimer() {
        let needed = machine.isBusy || engineRunning || soundsBusy(at: clockUs())
        if needed, timer == nil {
            let source = DispatchSource.makeTimerSource(queue: DispatchQueue(label: "es.com.diegorivera.robotics.HeadApp.audio.tick", qos: .userInitiated))
            source.schedule(deadline: .now() + .milliseconds(Self.tickMs), repeating: .milliseconds(Self.tickMs))
            source.setEventHandler { [weak self] in
                guard let self else { return }
                self.transport.perform { self.tick() }
            }
            timer = source
            source.resume()
        } else if !needed {
            closeTimer()
        }
    }

    private func closeTimer() {
        timer?.cancel()
        timer = nil
    }

    private func tick() {
        guard timer != nil else { return }
        let nowUs = clockUs()
        run(.tick)
        let busy = machine.isBusy || soundsBusy(at: nowUs)
        if !stopRequested, enginePolicy.shouldStop(running: engineRunning, busy: busy, nowMs: nowUs / 1000) {
            stopRequested = true
            AppLog.info("audio", "engine idle, stopping it")
            hardware?.reset()
        }
    }

    // MARK: - Status line

    private func refreshStatus(summary: String) {
        guard summary != lastStatus else { return }
        lastStatus = summary
        publishStatus(summary)
    }

    private static func describe(_ kind: AudioInterruption) -> String {
        switch kind {
        case .began: return "interruption began"
        case .ended: return "interruption ended"
        case .routeChanged(let reason): return "route changed (\(reason))"
        case .engineConfigurationChanged: return "engine configuration changed"
        case .mediaServicesReset: return "media services reset"
        }
    }
}
