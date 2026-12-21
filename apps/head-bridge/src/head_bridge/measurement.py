"""Pure H1 measurement logic. Never accepts or persists device identities or media."""
from __future__ import annotations

import math
import re
import struct
import unicodedata
from dataclasses import dataclass


def percentile(values: list[float], q: float = .95) -> float:
    """Nearest rank, including small samples. Reject invalid observations."""
    if not values or not 0 < q <= 1 or any(not math.isfinite(x) or x < 0 for x in values):
        raise ValueError("nonempty finite nonnegative samples required")
    return sorted(values)[math.ceil(len(values) * q) - 1]


def frame_latency(event: int, response: int, fps: float) -> float:
    if event < 0 or response < event or not math.isfinite(fps) or fps <= 0:
        raise ValueError("invalid frame pair or capture fps")
    return (response - event) * 1000 / fps


def gaze_target(faces: list[dict], hfov: float = 57, vfov: float = 44) -> tuple[float, float]:
    """Largest box, no identity tracking. FOVs are bench assumptions, not calibration.

    Captured image is unmirrored: image right is robot right (negative yaw).
    Use the box centre, never the ISP's unsigned head-pose yaw.
    """
    if not faces:
        return 0., 0.
    b = max(faces, key=lambda f: f['box']['w'] * f['box']['h'])['box']
    x, y = b['x'] + b['w'] / 2, b['y'] + b['h'] / 2
    yaw = math.degrees(math.atan((1 - 2*x) * math.tan(math.radians(hfov/2))))
    pitch = math.degrees(math.atan((1 - 2*y) * math.tan(math.radians(vfov/2))))
    return max(-45., min(45., yaw)), max(-30., min(30., pitch))


def words(text: str) -> list[str]:
    plain = ''.join(c for c in unicodedata.normalize('NFKD', text.lower()) if not unicodedata.combining(c))
    return re.findall(r'[^\W_]+', plain, re.UNICODE)


def text_metrics(reference: str, hypothesis: str) -> dict:
    """Word edit distance and common subsequence; return counts, never text."""
    ref, hyp = words(reference), words(hypothesis)
    prev = list(range(len(hyp) + 1))
    common = [0] * (len(hyp) + 1)
    for i, a in enumerate(ref, 1):
        row, lcs = [i], [0]
        for j, b in enumerate(hyp, 1):
            row.append(min(row[-1]+1, prev[j]+1, prev[j-1]+(a != b)))
            lcs.append(common[j-1]+1 if a == b else max(common[j], lcs[-1]))
        prev, common = row, lcs
    matches = common[-1]
    return dict(reference_words=len(ref), transcript_words=len(hyp), matched_words=matches,
                wer=prev[-1]/max(1, len(ref)), reference_recall=matches/max(1, len(ref)),
                # A candidate needs review; absence of this flag does not prove no echo.
                echo_candidate=matches >= 2)


@dataclass
class PCMStats:
    frames: int = 0
    samples: int = 0
    squares: int = 0
    peak: int = 0
    gaps: int = 0
    last_seq: int | None = None
    last_t_us: int | None = None
    max_step_us: int = 0

    def add(self, payload: bytes, seq: int, t_us: int) -> None:
        values = struct.unpack(f'<{len(payload)//2}h', payload)
        if self.last_seq is not None:
            self.gaps += seq != self.last_seq + 1 or abs(t_us - self.last_t_us - 20_000) > 10_000
            self.max_step_us = max(self.max_step_us, t_us - self.last_t_us)
        self.last_seq, self.last_t_us = seq, t_us
        self.frames += 1
        self.samples += len(values)
        self.squares += sum(v*v for v in values)
        self.peak = max(self.peak, max(map(abs, values), default=0))

    def summary(self) -> dict:
        return dict(frames=self.frames, captured_s=self.samples/16000,
                    rms=math.sqrt(self.squares/max(1, self.samples))/32768,
                    peak=self.peak/32768, gaps=self.gaps, max_step_ms=self.max_step_us/1000)


@dataclass
class HealthRun:
    """Every heartbeat is inspected; only minute samples need persistence."""
    started_us: int
    last_us: int | None = None
    beats: int = 0
    serious: bool = False
    unplugged: bool = False
    unknown_battery: bool = False
    unsynced: bool = False
    max_gap_ms: float = 0
    interruptions: int = 0
    min_fps: float | None = None
    max_thermal: int = 0
    thermals: tuple = ('nominal', 'fair', 'serious', 'critical')

    def heartbeat(self, now_us: int, body: dict) -> None:
        gap = (now_us - (self.last_us if self.last_us is not None else self.started_us))/1000
        self.max_gap_ms = max(self.max_gap_ms, gap)
        self.last_us = now_us
        self.beats += 1
        self.max_thermal = max(self.max_thermal, self.thermals.index(body['thermal']))
        self.serious |= body['thermal'] in ('serious', 'critical')
        self.unplugged |= body['battery_state'] == 'unplugged'
        self.unknown_battery |= body['battery_state'] == 'unknown' or body['battery_level'] is None
        self.unsynced |= not body['clock_synced']
        self.min_fps = min(self.min_fps if self.min_fps is not None else body['fps'], body['fps'])

    def summary(self, end_us: int, required_s: float = 7200) -> dict:
        tail = (end_us - (self.last_us if self.last_us is not None else self.started_us))/1000
        max_gap = max(self.max_gap_ms, tail)
        continuous = max_gap <= 3000 and self.interruptions == 0
        passed = ((end_us-self.started_us)/1e6 >= required_s and self.beats > 0 and continuous
                  and not self.serious and not self.unplugged and not self.unknown_battery and not self.unsynced)
        return dict(elapsed_s=(end_us-self.started_us)/1e6, beats=self.beats,
                    max_heartbeat_gap_ms=max_gap, interruptions=self.interruptions,
                    thermal_max=self.thermals[self.max_thermal] if self.beats else None, serious_seen=self.serious,
                    unplugged_seen=self.unplugged, unknown_battery=self.unknown_battery,
                    min_fps=self.min_fps, status='pass_observed' if passed else 'incomplete_or_fail',
                    crash_proven=False)
