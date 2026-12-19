import AVFAudio
import Darwin
import Foundation
import HeadAudio
import HeadCore

/// The conversion between the phone clock the app uses (`PhoneClock`, microseconds) and the host
/// time that AVFoundation uses for the audio hardware. Both count from the same monotonic source,
/// `mach_absolute_time`; the conversion goes through the timebase, which `AVAudioTime` knows.
nonisolated enum HostClock {
    static func phoneUs(hostTime: UInt64) -> Int64 {
        Int64(AVAudioTime.seconds(forHostTime: hostTime) * 1_000_000)
    }

    static func hostTime(phoneUs: Int64) -> UInt64 {
        AVAudioTime.hostTime(forSeconds: Double(phoneUs) / 1_000_000)
    }

    /// `PhoneClock` minus the host clock, in microseconds. It must be close to zero (well under a
    /// millisecond). It is logged when the engine starts: if it is not, the planned start of the
    /// voice and the capture times would be off by that much.
    static func skewUs() -> Int64 {
        PhoneClock.nowUs() - phoneUs(hostTime: mach_absolute_time())
    }
}

/// Everything that talks to AVFoundation for audio: the audio session, the engine with voice
/// processing, the microphone tap, the voice player nodes and the local sounds.
///
/// It decides nothing. `AudioController` tells it what to do (from the effects of `AudioMachine`
/// in the HeadAudio package) and it reports back with `Event` values. All AVFoundation calls run
/// on one serial queue, so the engine and the nodes are never touched from two threads.
///
/// Privacy. It writes nothing to disk, keeps no audio beyond the buffer in flight and logs no
/// sample. The microphone tap exists only between `startCapture` and `stopCapture`, and only when
/// the permission has been granted. Port names (which can be a person's headphones) are never
/// logged: only the port type (`Speaker`, `MicrophoneBuiltIn`).
///
/// Engine life cycle. With voice processing the input hardware runs whenever the engine runs, so
/// the controller starts the engine on demand and stops it when it has been idle. The engine is
/// built from nothing on every start, with the profile that fits the microphone permission.
nonisolated final class AudioHardware: @unchecked Sendable {
    nonisolated enum Event: Sendable {
        case captureStarted
        case captureFailed(MicFailure)
        /// 16 kHz mono samples and the phone-clock time (µs) of the first one.
        case micSamples(samples: [Int16], firstSampleUs: Int64)
        /// The player finished `samples` samples. `generation` tells which utterance they belong to.
        case chunkPlayed(samples: Int, generation: Int)
        case system(AudioInterruption)
        /// The engine is running. `outputLatencyUs` is the session's estimate; `summary` is a line
        /// for the log (rates, buffer, route types: no names).
        case engineReady(outputLatencyUs: Int64, summary: String)
        case engineStopped
        /// The system re-negotiated the audio formats just after the engine started, and the engine
        /// was restarted (`tapReinstalled`: the microphone tap was put back with the new format).
        case engineRecovered(tapReinstalled: Bool)
        /// Measured start of the first voice sample against the planned one, both in the phone clock.
        case speechStarted(plannedUs: Int64, actualUs: Int64)
    }

    private static let soundSampleRate = Double(SoundSynth.sampleRate)
    private static let voiceCount = 4

    private let queue = DispatchQueue(label: "es.com.diegorivera.robotics.HeadApp.audio", qos: .userInitiated)
    private let emit: @Sendable (Event) -> Void

    // Queue-confined state.
    private var engine: AVAudioEngine?
    private var profile: AudioProfile?
    private var speechNodes: [Int: (node: AVAudioPlayerNode, format: AVAudioFormat)] = [:]
    private var soundNodes: [AVAudioPlayerNode] = []
    private var soundBank: [String: AVAudioPCMBuffer] = [:]
    private var currentSpeech: (node: AVAudioPlayerNode, format: AVAudioFormat)?
    private var generation = 0
    private var tapInstalled = false
    /// When the engine was last built (host uptime, nanoseconds), for the settling window.
    private var builtAtNs: UInt64 = 0
    /// A configuration change this soon after a start is the system settling the formats of voice
    /// processing (seen about 100 ms after the start on the iPhone 7), not an interruption.
    private static let settlingNs: UInt64 = 2_000_000_000
    private var observers: [NSObjectProtocol] = []
    private var systemObservers: [NSObjectProtocol] = []

    init(emit: @escaping @Sendable (Event) -> Void) {
        self.emit = emit
    }

    deinit {
        for observer in observers + systemObservers { NotificationCenter.default.removeObserver(observer) }
    }

    // MARK: - Permission (callable from any queue)

    static func micPermission() -> MicPermission {
        switch AVAudioSession.sharedInstance().recordPermission {
        case .undetermined: return .notDetermined
        case .granted: return .authorized
        case .denied: return .denied
        @unknown default: return .denied
        }
    }

    /// Shows the system prompt. The answer comes on an arbitrary queue.
    static func requestMicPermission(_ completion: @escaping @Sendable (Bool) -> Void) {
        AVAudioSession.sharedInstance().requestRecordPermission { granted in completion(granted) }
    }

    // MARK: - Microphone

    func startCapture() {
        queue.async { [self] in
            do {
                try ensureEngine(profile: .conversation)
                try installTap()
                emit(.captureStarted)
            } catch {
                removeTap()
                emit(.captureFailed(.sessionFailed))
            }
        }
    }

    func stopCapture() {
        queue.async { [self] in removeTap() }
    }

    // MARK: - Voice

    /// Gets the node for `rate` ready: stopped, with nothing scheduled.
    func prepareSpeech(rate: Int, generation: Int) {
        queue.async { [self] in
            self.generation = generation
            do {
                try ensureEngine(profile: AudioProfile.choose(for: Self.micPermission()))
            } catch {
                emit(.system(.engineConfigurationChanged))
                return
            }
            guard let entry = speechNodes[rate] else { return }
            entry.node.stop()
            entry.node.reset()
            currentSpeech = entry
        }
    }

    /// Hands samples to the player. `startAtPhoneUs` is set on the first chunk: the node starts at
    /// that time. The completion of every chunk is reported with the generation it belongs to.
    func scheduleSpeech(samples: [Int16], startAtPhoneUs: Int64?, generation: Int) {
        queue.async { [self] in
            guard generation == self.generation, let entry = currentSpeech else { return }
            guard
                let buffer = AVAudioPCMBuffer(pcmFormat: entry.format, frameCapacity: AVAudioFrameCount(samples.count)),
                let channel = buffer.floatChannelData?[0]
            else { return }
            buffer.frameLength = AVAudioFrameCount(samples.count)
            for index in 0..<samples.count {
                channel[index] = Float(samples[index]) / 32768
            }
            let count = samples.count
            let emit = self.emit
            entry.node.scheduleBuffer(buffer, at: nil, options: [], completionCallbackType: .dataPlayedBack) { _ in
                emit(.chunkPlayed(samples: count, generation: generation))
            }
            if let startAtPhoneUs {
                entry.node.play(at: AVAudioTime(hostTime: HostClock.hostTime(phoneUs: startAtPhoneUs)))
                measureStart(of: entry.node, plannedUs: startAtPhoneUs)
            } else if !entry.node.isPlaying {
                entry.node.play()
            }
        }
    }

    func stopSpeech(generation: Int) {
        queue.async { [self] in
            self.generation = generation
            currentSpeech?.node.stop()
            currentSpeech = nil
        }
    }

    /// Reads, after the planned start, when the first sample was really rendered, from the node's
    /// own clocks. It is a measurement for the log; nothing depends on it.
    private func measureStart(of node: AVAudioPlayerNode, plannedUs: Int64) {
        let leadSeconds = max(0, Double(plannedUs - PhoneClock.nowUs()) / 1_000_000)
        queue.asyncAfter(deadline: .now() + leadSeconds + 0.25) { [weak self, weak node] in
            guard
                let self, let node, node.isPlaying,
                let nodeTime = node.lastRenderTime, nodeTime.isHostTimeValid,
                let playerTime = node.playerTime(forNodeTime: nodeTime), playerTime.isSampleTimeValid,
                playerTime.sampleRate > 0
            else { return }
            let elapsedSeconds = Double(playerTime.sampleTime) / playerTime.sampleRate
            let startSeconds = AVAudioTime.seconds(forHostTime: nodeTime.hostTime) - elapsedSeconds
            self.emit(.speechStarted(plannedUs: plannedUs, actualUs: Int64(startSeconds * 1_000_000)))
        }
    }

    // MARK: - Local sounds

    /// Plays a preloaded sound on `voice`. A voice that is still playing is cut.
    func playSound(id: String, gain: Double, voice: Int, startAtPhoneUs: Int64?) {
        queue.async { [self] in
            do {
                try ensureEngine(profile: AudioProfile.choose(for: Self.micPermission()))
            } catch {
                return
            }
            guard let buffer = soundBank[id], voice >= 0, voice < soundNodes.count else { return }
            let node = soundNodes[voice]
            node.stop()
            node.volume = Float(min(max(gain, 0), 1))
            node.scheduleBuffer(buffer, at: nil, options: [], completionHandler: nil)
            if let startAtPhoneUs {
                node.play(at: AVAudioTime(hostTime: HostClock.hostTime(phoneUs: startAtPhoneUs)))
            } else {
                node.play()
            }
        }
    }

    // MARK: - Engine life cycle

    /// Stops everything and releases the audio session. The next operation builds it again.
    func reset() {
        queue.async { [self] in teardown() }
    }

    private func ensureEngine(profile wanted: AudioProfile) throws {
        // A running conversation engine serves a playback request too; the opposite is not true.
        if let engine, engine.isRunning, let profile, profile == .conversation || wanted == .playbackOnly {
            return
        }
        try build(profile: wanted)
    }

    private func build(profile wanted: AudioProfile) throws {
        teardown()
        installSystemObserversOnce()

        let session = AVAudioSession.sharedInstance()
        switch wanted {
        case .conversation:
            // Voice processing: echo cancellation, gain control and noise suppression for everything
            // that plays through this engine. `defaultToSpeaker` keeps the voice off the earpiece.
            try session.setCategory(.playAndRecord, mode: .voiceChat, options: [.defaultToSpeaker])
        case .playbackOnly:
            try session.setCategory(.playback, mode: .default, options: [])
        }
        try session.setActive(true)

        let engine = AVAudioEngine()
        if wanted == .conversation {
            // Before the graph is built and before the engine starts, or the formats change under it.
            try engine.inputNode.setVoiceProcessingEnabled(true)
        }
        let mixer = engine.mainMixerNode

        var nodes: [Int: (node: AVAudioPlayerNode, format: AVAudioFormat)] = [:]
        for rate in TtsBegin.allowedSampleRates {
            guard let format = AVAudioFormat(commonFormat: .pcmFormatFloat32, sampleRate: Double(rate), channels: 1, interleaved: false) else {
                throw AudioHardwareError.formatUnavailable
            }
            let node = AVAudioPlayerNode()
            engine.attach(node)
            engine.connect(node, to: mixer, format: format)
            nodes[rate] = (node, format)
        }
        guard let soundFormat = AVAudioFormat(commonFormat: .pcmFormatFloat32, sampleRate: Self.soundSampleRate, channels: 1, interleaved: false) else {
            throw AudioHardwareError.formatUnavailable
        }
        var voices: [AVAudioPlayerNode] = []
        for _ in 0..<Self.voiceCount {
            let node = AVAudioPlayerNode()
            engine.attach(node)
            engine.connect(node, to: mixer, format: soundFormat)
            voices.append(node)
        }
        try loadSoundBank(format: soundFormat)

        engine.prepare()
        try engine.start()

        self.engine = engine
        self.profile = wanted
        self.speechNodes = nodes
        self.soundNodes = voices
        self.currentSpeech = nil
        self.builtAtNs = DispatchTime.now().uptimeNanoseconds
        observeConfigurationChanges(of: engine)

        emit(.engineReady(outputLatencyUs: Int64(session.outputLatency * 1_000_000), summary: Self.summary(of: session, profile: wanted)))
    }

    private func teardown() {
        removeTap()
        for observer in observers { NotificationCenter.default.removeObserver(observer) }
        observers.removeAll()
        let wasRunning = engine != nil
        engine?.stop()
        engine = nil
        profile = nil
        speechNodes = [:]
        soundNodes = []
        currentSpeech = nil
        if wasRunning {
            // Hands the audio back to the system; it fails harmlessly if something still plays.
            try? AVAudioSession.sharedInstance().setActive(false)
            emit(.engineStopped)
        }
    }

    // MARK: - Tap

    private func installTap() throws {
        guard let engine, profile == .conversation else { throw AudioHardwareError.noInput }
        removeTap()
        let input = engine.inputNode
        let format = input.outputFormat(forBus: 0)
        guard
            format.sampleRate > 0, format.channelCount > 0,
            let target = AVAudioFormat(commonFormat: .pcmFormatInt16, sampleRate: Double(AudioConstants.micSampleRate), channels: 1, interleaved: true),
            let converter = AVAudioConverter(from: format, to: target)
        else { throw AudioHardwareError.noInput }

        let state = TapState(converter: converter, target: target, emit: emit)
        input.installTap(onBus: 0, bufferSize: 1024, format: format) { buffer, time in
            state.handle(buffer, time: time)
        }
        tapInstalled = true
    }

    private func removeTap() {
        guard tapInstalled else { return }
        engine?.inputNode.removeTap(onBus: 0)
        tapInstalled = false
    }

    /// Converts what the tap delivers to 16 kHz mono s16 and passes it on with its capture time.
    /// The tap calls it on one thread, one buffer at a time. Nothing is kept.
    private nonisolated final class TapState: @unchecked Sendable {
        private let converter: AVAudioConverter
        private let target: AVAudioFormat
        private let emit: @Sendable (Event) -> Void

        init(converter: AVAudioConverter, target: AVAudioFormat, emit: @escaping @Sendable (Event) -> Void) {
            self.converter = converter
            self.target = target
            self.emit = emit
        }

        func handle(_ buffer: AVAudioPCMBuffer, time: AVAudioTime) {
            let ratio = target.sampleRate / buffer.format.sampleRate
            let capacity = AVAudioFrameCount(Double(buffer.frameLength) * ratio) + 64
            guard let output = AVAudioPCMBuffer(pcmFormat: target, frameCapacity: capacity) else { return }

            var supplied = false
            var failure: NSError?
            let status = converter.convert(to: output, error: &failure) { _, inputStatus in
                if supplied {
                    inputStatus.pointee = .noDataNow
                    return nil
                }
                supplied = true
                inputStatus.pointee = .haveData
                return buffer
            }
            guard status != .error, failure == nil, output.frameLength > 0, let channel = output.int16ChannelData?[0] else { return }

            let samples = Array(UnsafeBufferPointer(start: channel, count: Int(output.frameLength)))
            let firstSampleUs: Int64
            if time.isHostTimeValid {
                firstSampleUs = HostClock.phoneUs(hostTime: time.hostTime)
            } else {
                // Without a host time, the buffer ended about now.
                let durationUs = Int64(Double(buffer.frameLength) / buffer.format.sampleRate * 1_000_000)
                firstSampleUs = PhoneClock.nowUs() - durationUs
            }
            emit(.micSamples(samples: samples, firstSampleUs: firstSampleUs))
        }
    }

    // MARK: - Sounds

    private func loadSoundBank(format: AVAudioFormat) throws {
        guard soundBank.isEmpty else { return }
        for spec in SoundCatalog.builtIn.specs {
            let samples = SoundSynth.render(spec, sampleRate: SoundSynth.sampleRate)
            guard
                let buffer = AVAudioPCMBuffer(pcmFormat: format, frameCapacity: AVAudioFrameCount(samples.count)),
                let channel = buffer.floatChannelData?[0]
            else { throw AudioHardwareError.formatUnavailable }
            buffer.frameLength = AVAudioFrameCount(samples.count)
            for index in 0..<samples.count { channel[index] = samples[index] }
            soundBank[spec.id] = buffer
        }
    }

    // MARK: - System notifications

    private func installSystemObserversOnce() {
        guard systemObservers.isEmpty else { return }
        let center = NotificationCenter.default
        let session = AVAudioSession.sharedInstance()
        let emit = self.emit

        // They live as long as this object; they are cheap and carry no audio.
        systemObservers.append(
            center.addObserver(forName: AVAudioSession.interruptionNotification, object: session, queue: nil) { note in
                guard
                    let raw = note.userInfo?[AVAudioSessionInterruptionTypeKey] as? UInt,
                    let type = AVAudioSession.InterruptionType(rawValue: raw)
                else { return }
                emit(.system(type == .began ? .began : .ended))
            }
        )
        systemObservers.append(
            center.addObserver(forName: AVAudioSession.routeChangeNotification, object: session, queue: nil) { note in
                guard let raw = note.userInfo?[AVAudioSessionRouteChangeReasonKey] as? UInt else { return }
                emit(.system(.routeChanged(RouteChangeReason(rawValue: raw))))
            }
        )
        systemObservers.append(
            center.addObserver(forName: AVAudioSession.mediaServicesWereResetNotification, object: session, queue: nil) { _ in
                emit(.system(.mediaServicesReset))
            }
        )
    }

    private func observeConfigurationChanges(of engine: AVAudioEngine) {
        let token = NotificationCenter.default.addObserver(
            forName: .AVAudioEngineConfigurationChange, object: engine, queue: nil
        ) { [weak self] _ in
            self?.queue.async { self?.handleConfigurationChange() }
        }
        observers.append(token)
    }

    /// The engine stops itself when the hardware format changes. Right after a start that is the
    /// system settling voice processing: restart the engine and put the tap back with the new
    /// format. Later on it is a real change (another route, another sample rate): report it as an
    /// interruption and let the controller drop the engine.
    private func handleConfigurationChange() {
        guard let engine else { return }
        let settling = DispatchTime.now().uptimeNanoseconds - builtAtNs < Self.settlingNs
        guard settling else {
            emit(.system(.engineConfigurationChanged))
            return
        }
        do {
            let hadTap = tapInstalled
            removeTap()
            if !engine.isRunning { try engine.start() }
            if hadTap { try installTap() }
            emit(.engineRecovered(tapReinstalled: hadTap))
        } catch {
            emit(.system(.engineConfigurationChanged))
        }
    }

    // MARK: - Log line

    /// Rates, buffer and the types of the ports in use. Port names and identifiers are not read.
    private static func summary(of session: AVAudioSession, profile: AudioProfile) -> String {
        let outputs = session.currentRoute.outputs.map { $0.portType.rawValue }.joined(separator: ",")
        let inputs = session.currentRoute.inputs.map { $0.portType.rawValue }.joined(separator: ",")
        func ms(_ seconds: TimeInterval) -> String { String(format: "%.1f", seconds * 1000) }
        return "engine started, profile \(profile), rate \(Int(session.sampleRate)) Hz, "
            + "io buffer \(ms(session.ioBufferDuration)) ms, output latency \(ms(session.outputLatency)) ms, "
            + "input latency \(ms(session.inputLatency)) ms, out [\(outputs)], in [\(inputs)], "
            + "clock skew \(HostClock.skewUs()) us"
    }
}

nonisolated enum AudioHardwareError: Error {
    case formatUnavailable
    case noInput
}
