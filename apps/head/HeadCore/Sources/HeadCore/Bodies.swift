import Foundation

/// The body of one protocol message. `validate()` enforces the constraints of
/// `head-protocol.schema.json` that the Swift type system does not express (ranges, lengths,
/// uniqueness). Decoding calls it automatically and encoding refuses invalid bodies.
public protocol MessageBody: Codable, Sendable {
    func validate() throws
}

// MARK: - Session

public struct Hello: MessageBody, Equatable {
    public var role: Role
    public var proto: [Int]
    public var appVersion: String
    public var iosVersion: String
    /// Marketing name such as `iPhone 7`. Never a device identifier.
    public var model: String
    public var capabilities: [Capability]
    /// ISO 8601 date (`YYYY-MM-DD`) of the embedded provisioning profile, or nil.
    public var profileExpires: String?

    public init(
        role: Role,
        proto: [Int] = [1],
        appVersion: String,
        iosVersion: String,
        model: String,
        capabilities: [Capability],
        profileExpires: String?
    ) {
        self.role = role
        self.proto = proto
        self.appVersion = appVersion
        self.iosVersion = iosVersion
        self.model = model
        self.capabilities = capabilities
        self.profileExpires = profileExpires
    }

    private enum CodingKeys: String, CodingKey {
        case role, proto
        case appVersion = "app_version"
        case iosVersion = "ios_version"
        case model, capabilities
        case profileExpires = "profile_expires"
    }

    public init(from decoder: Decoder) throws {
        let c = try decoder.container(keyedBy: CodingKeys.self)
        role = try c.decode(Role.self, forKey: .role)
        proto = try c.decode([Int].self, forKey: .proto)
        appVersion = try c.decode(String.self, forKey: .appVersion)
        iosVersion = try c.decode(String.self, forKey: .iosVersion)
        model = try c.decode(String.self, forKey: .model)
        capabilities = try c.decode([Capability].self, forKey: .capabilities)
        profileExpires = try c.decodeNullableField(String.self, forKey: .profileExpires)
    }

    public func encode(to encoder: Encoder) throws {
        var c = encoder.container(keyedBy: CodingKeys.self)
        try c.encode(role, forKey: .role)
        try c.encode(proto, forKey: .proto)
        try c.encode(appVersion, forKey: .appVersion)
        try c.encode(iosVersion, forKey: .iosVersion)
        try c.encode(model, forKey: .model)
        try c.encode(capabilities, forKey: .capabilities)
        try c.encodeNullable(profileExpires, forKey: .profileExpires)
    }

    public func validate() throws {
        try require(!proto.isEmpty, "proto must not be empty")
        for major in proto {
            try requireRange(major, 1, 999, "proto")
        }
        try requireMaxLength(appVersion, 32, "app_version")
        try requireMaxLength(iosVersion, 16, "ios_version")
        try requireMaxLength(model, 32, "model")
        try require(Set(capabilities).count == capabilities.count, "capabilities must be unique")
        if let profileExpires {
            try require(isValidISODate(profileExpires), "profile_expires must be YYYY-MM-DD")
        }
    }
}

public struct HelloAck: MessageBody, Equatable {
    public var proto: Int
    public var role: Role
    public var micMaxMs: Int?
    public var heartbeatMs: Int?
    public var linkTimeoutMs: Int?

    public init(
        proto: Int,
        role: Role,
        micMaxMs: Int? = nil,
        heartbeatMs: Int? = nil,
        linkTimeoutMs: Int? = nil
    ) {
        self.proto = proto
        self.role = role
        self.micMaxMs = micMaxMs
        self.heartbeatMs = heartbeatMs
        self.linkTimeoutMs = linkTimeoutMs
    }

    private enum CodingKeys: String, CodingKey {
        case proto, role
        case micMaxMs = "mic_max_ms"
        case heartbeatMs = "heartbeat_ms"
        case linkTimeoutMs = "link_timeout_ms"
    }

    public func validate() throws {
        try requireRange(proto, 1, 999, "proto")
        try requireRange(micMaxMs, 1000, 30000, "mic_max_ms")
        try requireRange(heartbeatMs, 500, 5000, "heartbeat_ms")
        try requireRange(linkTimeoutMs, 1000, 10000, "link_timeout_ms")
    }
}

public struct Heartbeat: MessageBody, Equatable {
    /// 0 to 1, or nil when unknown.
    public var batteryLevel: Double?
    public var batteryState: BatteryState
    public var thermal: ThermalLevel
    /// Capture rate in frames per second; 0 when the camera is off.
    public var fps: Double
    public var micOpen: Bool
    public var clockSynced: Bool
    public var video: VideoMode

    public init(
        batteryLevel: Double?,
        batteryState: BatteryState,
        thermal: ThermalLevel,
        fps: Double,
        micOpen: Bool,
        clockSynced: Bool,
        video: VideoMode
    ) {
        self.batteryLevel = batteryLevel
        self.batteryState = batteryState
        self.thermal = thermal
        self.fps = fps
        self.micOpen = micOpen
        self.clockSynced = clockSynced
        self.video = video
    }

    private enum CodingKeys: String, CodingKey {
        case batteryLevel = "battery_level"
        case batteryState = "battery_state"
        case thermal, fps
        case micOpen = "mic_open"
        case clockSynced = "clock_synced"
        case video
    }

    public init(from decoder: Decoder) throws {
        let c = try decoder.container(keyedBy: CodingKeys.self)
        batteryLevel = try c.decodeNullableField(Double.self, forKey: .batteryLevel)
        batteryState = try c.decode(BatteryState.self, forKey: .batteryState)
        thermal = try c.decode(ThermalLevel.self, forKey: .thermal)
        fps = try c.decode(Double.self, forKey: .fps)
        micOpen = try c.decode(Bool.self, forKey: .micOpen)
        clockSynced = try c.decode(Bool.self, forKey: .clockSynced)
        video = try c.decode(VideoMode.self, forKey: .video)
    }

    public func encode(to encoder: Encoder) throws {
        var c = encoder.container(keyedBy: CodingKeys.self)
        try c.encodeNullable(batteryLevel, forKey: .batteryLevel)
        try c.encode(batteryState, forKey: .batteryState)
        try c.encode(thermal, forKey: .thermal)
        try c.encode(fps, forKey: .fps)
        try c.encode(micOpen, forKey: .micOpen)
        try c.encode(clockSynced, forKey: .clockSynced)
        try c.encode(video, forKey: .video)
    }

    public func validate() throws {
        try requireRange(batteryLevel, 0, 1, "battery_level")
        try requireAtLeast(fps, 0, "fps")
    }
}

public struct SafeState: MessageBody, Equatable {
    public var reason: String

    public init(reason: String) {
        self.reason = reason
    }

    public func validate() throws {
        try requireMaxLength(reason, 128, "reason")
    }
}

public struct Ack: MessageBody, Equatable {
    public var ok: Bool
    /// Only present when `ok` is false.
    public var code: Int?

    public init(ok: Bool, code: Int? = nil) {
        self.ok = ok
        self.code = code
    }

    public func validate() throws {
        try requireRange(code, 1000, 4999, "code")
    }
}

public struct ErrorBody: MessageBody, Equatable {
    public var code: Int
    public var message: String

    public init(code: Int, message: String) {
        self.code = code
        self.message = message
    }

    public func validate() throws {
        try requireRange(code, 1000, 4999, "code")
        try requireMaxLength(message, 256, "message")
    }
}

// MARK: - Clock

public struct ClockPing: MessageBody, Equatable {
    /// Bridge time in common-clock milliseconds.
    public var t0: Int64

    public init(t0: Int64) {
        self.t0 = t0
    }

    public func validate() throws {
        try requireAtLeast(t0, 0, "t0")
    }
}

public struct ClockPong: MessageBody, Equatable {
    public var t0: Int64
    /// Phone clock in microseconds when the ping arrived.
    public var t1Us: Int64
    /// Phone clock in microseconds when the pong was sent.
    public var t2Us: Int64

    public init(t0: Int64, t1Us: Int64, t2Us: Int64) {
        self.t0 = t0
        self.t1Us = t1Us
        self.t2Us = t2Us
    }

    private enum CodingKeys: String, CodingKey {
        case t0
        case t1Us = "t1_us"
        case t2Us = "t2_us"
    }

    public func validate() throws {
        try requireAtLeast(t0, 0, "t0")
        try requireAtLeast(t1Us, 0, "t1_us")
        try requireAtLeast(t2Us, 0, "t2_us")
    }
}

public struct ClockSet: MessageBody, Equatable {
    /// Common clock microseconds = phone clock microseconds + `offsetUs`.
    public var offsetUs: Int64
    public var rttMs: Double
    public var errorMs: Double

    public init(offsetUs: Int64, rttMs: Double, errorMs: Double) {
        self.offsetUs = offsetUs
        self.rttMs = rttMs
        self.errorMs = errorMs
    }

    private enum CodingKeys: String, CodingKey {
        case offsetUs = "offset_us"
        case rttMs = "rtt_ms"
        case errorMs = "error_ms"
    }

    public func validate() throws {
        try requireAtLeast(rttMs, 0, "rtt_ms")
        try requireAtLeast(errorMs, 0, "error_ms")
    }
}

// MARK: - Face (bridge to app)

public struct ExpressionSet: MessageBody, Equatable {
    public var name: Expression
    /// Common-clock milliseconds; nil means as soon as possible.
    public var at: Int64?
    /// Default 150 when nil.
    public var transitionMs: Int?

    public init(name: Expression, at: Int64? = nil, transitionMs: Int? = nil) {
        self.name = name
        self.at = at
        self.transitionMs = transitionMs
    }

    private enum CodingKeys: String, CodingKey {
        case name, at
        case transitionMs = "transition_ms"
    }

    public func validate() throws {
        try requireAtLeast(at, 0, "at")
        try requireRange(transitionMs, 0, 1000, "transition_ms")
    }
}

public struct GazeSet: MessageBody, Equatable {
    public var yawDeg: Double
    public var pitchDeg: Double
    public var convergeM: Double?
    public var at: Int64?
    /// Default 80 when nil.
    public var transitionMs: Int?

    public init(
        yawDeg: Double,
        pitchDeg: Double,
        convergeM: Double? = nil,
        at: Int64? = nil,
        transitionMs: Int? = nil
    ) {
        self.yawDeg = yawDeg
        self.pitchDeg = pitchDeg
        self.convergeM = convergeM
        self.at = at
        self.transitionMs = transitionMs
    }

    private enum CodingKeys: String, CodingKey {
        case yawDeg = "yaw_deg"
        case pitchDeg = "pitch_deg"
        case convergeM = "converge_m"
        case at
        case transitionMs = "transition_ms"
    }

    public func validate() throws {
        try requireRange(yawDeg, -45, 45, "yaw_deg")
        try requireRange(pitchDeg, -30, 30, "pitch_deg")
        try requireRange(convergeM, 0.2, 5, "converge_m")
        try requireAtLeast(at, 0, "at")
        try requireRange(transitionMs, 0, 1000, "transition_ms")
    }
}

public struct Blink: MessageBody, Equatable {
    public var at: Int64?
    /// Default 150 when nil.
    public var durationMs: Int?

    public init(at: Int64? = nil, durationMs: Int? = nil) {
        self.at = at
        self.durationMs = durationMs
    }

    private enum CodingKeys: String, CodingKey {
        case at
        case durationMs = "duration_ms"
    }

    public func validate() throws {
        try requireAtLeast(at, 0, "at")
        try requireRange(durationMs, 80, 400, "duration_ms")
    }
}

public struct MouthTrack: MessageBody, Equatable {
    public var utterance: UInt32
    public var startAt: Int64
    /// Default 40 when nil.
    public var stepMs: Int?
    public var levels: [Double]

    public init(utterance: UInt32, startAt: Int64, stepMs: Int? = nil, levels: [Double]) {
        self.utterance = utterance
        self.startAt = startAt
        self.stepMs = stepMs
        self.levels = levels
    }

    private enum CodingKeys: String, CodingKey {
        case utterance
        case startAt = "start_at"
        case stepMs = "step_ms"
        case levels
    }

    public func validate() throws {
        try requireAtLeast(startAt, 0, "start_at")
        try requireRange(stepMs, 10, 100, "step_ms")
        try requireRange(levels.count, 1, 600, "levels count")
        for level in levels {
            try requireRange(level, 0, 1, "levels")
        }
    }
}

// MARK: - Audio

public struct MicOpen: MessageBody, Equatable {
    public var session: UInt32
    public var maxMs: Int

    public init(session: UInt32, maxMs: Int) {
        self.session = session
        self.maxMs = maxMs
    }

    private enum CodingKeys: String, CodingKey {
        case session
        case maxMs = "max_ms"
    }

    public func validate() throws {
        try requireRange(maxMs, 1000, 30000, "max_ms")
    }
}

public struct MicClose: MessageBody, Equatable {
    public var session: UInt32

    public init(session: UInt32) {
        self.session = session
    }

    public func validate() throws {}
}

public struct MicClosed: MessageBody, Equatable {
    public var session: UInt32
    public var reason: MicCloseReason

    public init(session: UInt32, reason: MicCloseReason) {
        self.session = session
        self.reason = reason
    }

    public func validate() throws {}
}

public struct SoundPlay: MessageBody, Equatable {
    /// Identifier of a preloaded sound: `^[a-z0-9_]{1,32}$`.
    public var id: String
    /// Default 1 when nil.
    public var gain: Double?
    public var at: Int64?

    public init(id: String, gain: Double? = nil, at: Int64? = nil) {
        self.id = id
        self.gain = gain
        self.at = at
    }

    public func validate() throws {
        let scalars = id.unicodeScalars
        try require(scalars.count >= 1 && scalars.count <= 32, "id must have 1 to 32 characters")
        for scalar in scalars {
            let isLower = scalar.value >= 0x61 && scalar.value <= 0x7A
            let isDigit = scalar.value >= 0x30 && scalar.value <= 0x39
            try require(isLower || isDigit || scalar == "_", "id must match ^[a-z0-9_]{1,32}$")
        }
        try requireRange(gain, 0, 1, "gain")
        try requireAtLeast(at, 0, "at")
    }
}

public struct TtsBegin: MessageBody, Equatable {
    public static let allowedSampleRates = [16000, 22050, 24000, 48000]

    public var utterance: UInt32
    public var sampleRate: Int
    /// Always 1 in protocol v1.
    public var channels: Int
    /// Always `s16le` in protocol v1.
    public var format: String

    public init(utterance: UInt32, sampleRate: Int, channels: Int = 1, format: String = "s16le") {
        self.utterance = utterance
        self.sampleRate = sampleRate
        self.channels = channels
        self.format = format
    }

    private enum CodingKeys: String, CodingKey {
        case utterance
        case sampleRate = "sample_rate"
        case channels, format
    }

    public func validate() throws {
        try require(TtsBegin.allowedSampleRates.contains(sampleRate), "sample_rate not allowed")
        try require(channels == 1, "channels must be 1")
        try require(format == "s16le", "format must be s16le")
    }
}

public struct TtsEnd: MessageBody, Equatable {
    public var utterance: UInt32

    public init(utterance: UInt32) {
        self.utterance = utterance
    }

    public func validate() throws {}
}

public struct TtsCancel: MessageBody, Equatable {
    public var utterance: UInt32

    public init(utterance: UInt32) {
        self.utterance = utterance
    }

    public func validate() throws {}
}

public struct TtsPlayout: MessageBody, Equatable {
    public var utterance: UInt32
    public var startedAt: Int64
    /// Nil while the utterance is still playing.
    public var endedAt: Int64?
    public var underruns: Int
    public var cancelled: Bool

    public init(utterance: UInt32, startedAt: Int64, endedAt: Int64?, underruns: Int, cancelled: Bool) {
        self.utterance = utterance
        self.startedAt = startedAt
        self.endedAt = endedAt
        self.underruns = underruns
        self.cancelled = cancelled
    }

    private enum CodingKeys: String, CodingKey {
        case utterance
        case startedAt = "started_at"
        case endedAt = "ended_at"
        case underruns, cancelled
    }

    public init(from decoder: Decoder) throws {
        let c = try decoder.container(keyedBy: CodingKeys.self)
        utterance = try c.decode(UInt32.self, forKey: .utterance)
        startedAt = try c.decode(Int64.self, forKey: .startedAt)
        endedAt = try c.decodeNullableField(Int64.self, forKey: .endedAt)
        underruns = try c.decode(Int.self, forKey: .underruns)
        cancelled = try c.decode(Bool.self, forKey: .cancelled)
    }

    public func encode(to encoder: Encoder) throws {
        var c = encoder.container(keyedBy: CodingKeys.self)
        try c.encode(utterance, forKey: .utterance)
        try c.encode(startedAt, forKey: .startedAt)
        try c.encodeNullable(endedAt, forKey: .endedAt)
        try c.encode(underruns, forKey: .underruns)
        try c.encode(cancelled, forKey: .cancelled)
    }

    public func validate() throws {
        try requireAtLeast(startedAt, 0, "started_at")
        try requireAtLeast(endedAt, 0, "ended_at")
        try requireAtLeast(underruns, 0, "underruns")
    }
}

// MARK: - Perception and video

public struct FrameSize: Codable, Sendable, Equatable {
    public var w: Int
    public var h: Int

    public init(w: Int, h: Int) {
        self.w = w
        self.h = h
    }
}

/// Normalized box, 0 to 1, origin at the top-left of the upright landscape image.
public struct FaceBox: Codable, Sendable, Equatable {
    public var x: Double
    public var y: Double
    public var w: Double
    public var h: Double

    public init(x: Double, y: Double, w: Double, h: Double) {
        self.x = x
        self.y = y
        self.w = w
        self.h = h
    }
}

public struct Face: Codable, Sendable, Equatable {
    public var trackId: Int
    public var box: FaceBox
    public var yawDeg: Double?
    public var rollDeg: Double?
    public var confidence: Double?

    public init(
        trackId: Int,
        box: FaceBox,
        yawDeg: Double? = nil,
        rollDeg: Double? = nil,
        confidence: Double? = nil
    ) {
        self.trackId = trackId
        self.box = box
        self.yawDeg = yawDeg
        self.rollDeg = rollDeg
        self.confidence = confidence
    }

    private enum CodingKeys: String, CodingKey {
        case trackId = "track_id"
        case box
        case yawDeg = "yaw_deg"
        case rollDeg = "roll_deg"
        case confidence
    }

    func validate() throws {
        try requireAtLeast(trackId, 0, "track_id")
        try requireRange(box.x, 0, 1, "box.x")
        try requireRange(box.y, 0, 1, "box.y")
        try requireRange(box.w, 0, 1, "box.w")
        try requireRange(box.h, 0, 1, "box.h")
        try requireRange(yawDeg, -90, 90, "yaw_deg")
        try requireRange(rollDeg, -180, 180, "roll_deg")
        try requireRange(confidence, 0, 1, "confidence")
    }
}

public struct FacesReport: MessageBody, Equatable {
    public var tCapture: Int64
    public var frame: FrameSize
    public var faces: [Face]

    public init(tCapture: Int64, frame: FrameSize, faces: [Face]) {
        self.tCapture = tCapture
        self.frame = frame
        self.faces = faces
    }

    private enum CodingKeys: String, CodingKey {
        case tCapture = "t_capture"
        case frame, faces
    }

    public func validate() throws {
        try requireAtLeast(tCapture, 0, "t_capture")
        try requireRange(frame.w, 1, 8192, "frame.w")
        try requireRange(frame.h, 1, 8192, "frame.h")
        try require(faces.count <= 10, "at most 10 faces")
        for face in faces {
            try face.validate()
        }
    }
}

public struct VideoConfig: MessageBody, Equatable {
    public var mode: VideoMode
    /// Default 1 when nil.
    public var snapshotFps: Double?
    /// Default 0.6 when nil.
    public var jpegQuality: Double?
    public var whipUrl: String?
    /// Face detection on the camera, with no image leaving the phone (added 14 December 2026).
    /// Default false when nil. With `mode` off, `true` is the only way to turn the camera on.
    public var faces: Bool?

    public init(
        mode: VideoMode,
        snapshotFps: Double? = nil,
        jpegQuality: Double? = nil,
        whipUrl: String? = nil,
        faces: Bool? = nil
    ) {
        self.mode = mode
        self.snapshotFps = snapshotFps
        self.jpegQuality = jpegQuality
        self.whipUrl = whipUrl
        self.faces = faces
    }

    private enum CodingKeys: String, CodingKey {
        case mode
        case snapshotFps = "snapshot_fps"
        case jpegQuality = "jpeg_quality"
        case whipUrl = "whip_url"
        case faces
    }

    public func validate() throws {
        try requireRange(snapshotFps, 0.5, 2, "snapshot_fps")
        try requireRange(jpegQuality, 0.3, 0.9, "jpeg_quality")
        if let whipUrl {
            try requireMaxLength(whipUrl, 512, "whip_url")
        }
    }
}

// MARK: - Logs

public struct LogEntry: MessageBody, Equatable {
    public var level: LogLevel
    public var subsystem: String
    public var message: String

    public init(level: LogLevel, subsystem: String, message: String) {
        self.level = level
        self.subsystem = subsystem
        self.message = message
    }

    public func validate() throws {
        try requireMaxLength(subsystem, 32, "subsystem")
        try requireMaxLength(message, 1024, "message")
    }
}

public struct LogRequest: MessageBody, Equatable {
    /// Default 200 when nil.
    public var maxLines: Int?
    /// Default `info` when nil.
    public var minLevel: LogLevel?

    public init(maxLines: Int? = nil, minLevel: LogLevel? = nil) {
        self.maxLines = maxLines
        self.minLevel = minLevel
    }

    private enum CodingKeys: String, CodingKey {
        case maxLines = "max_lines"
        case minLevel = "min_level"
    }

    public func validate() throws {
        try requireRange(maxLines, 1, 1000, "max_lines")
    }
}

/// One line of a `log.dump`: a log entry plus its common-clock time (nil before clock sync).
public struct LogLine: Codable, Sendable, Equatable {
    public var t: Int64?
    public var level: LogLevel
    public var subsystem: String
    public var message: String

    public init(t: Int64?, level: LogLevel, subsystem: String, message: String) {
        self.t = t
        self.level = level
        self.subsystem = subsystem
        self.message = message
    }

    private enum CodingKeys: String, CodingKey {
        case t, level, subsystem, message
    }

    public init(from decoder: Decoder) throws {
        let c = try decoder.container(keyedBy: CodingKeys.self)
        t = try c.decodeNullableField(Int64.self, forKey: .t)
        level = try c.decode(LogLevel.self, forKey: .level)
        subsystem = try c.decode(String.self, forKey: .subsystem)
        message = try c.decode(String.self, forKey: .message)
    }

    public func encode(to encoder: Encoder) throws {
        var c = encoder.container(keyedBy: CodingKeys.self)
        try c.encodeNullable(t, forKey: .t)
        try c.encode(level, forKey: .level)
        try c.encode(subsystem, forKey: .subsystem)
        try c.encode(message, forKey: .message)
    }

    func validate() throws {
        try requireAtLeast(t, 0, "t")
        try requireMaxLength(subsystem, 32, "subsystem")
        try requireMaxLength(message, 1024, "message")
    }
}

public struct LogDump: MessageBody, Equatable {
    public var lines: [LogLine]
    public var dropped: Int

    public init(lines: [LogLine], dropped: Int) {
        self.lines = lines
        self.dropped = dropped
    }

    public func validate() throws {
        try require(lines.count <= 1000, "at most 1000 lines")
        for line in lines {
            try line.validate()
        }
        try requireAtLeast(dropped, 0, "dropped")
    }
}
