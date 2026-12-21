"""H1 bench tools: python -m head_bridge.h1 --help. Protocol v1 unchanged."""
from __future__ import annotations

import argparse
import asyncio
import csv
import json
import logging
import math
import time
from contextlib import suppress
from datetime import datetime, timezone

from .client import BridgeConfig, HeadClient, backoff_delays
from .clock import MonotonicClock
from .discovery import discover
from .measurement import HealthRun, PCMStats, frame_latency, gaze_target, percentile, text_metrics
from .measurement_audio import recognize, synthesize, tone
from .protocol import BinaryKind


class BenchError(RuntimeError):
    """Fixed local diagnostic only; never construct from protocol text or backend errors."""


class Report:
    """Only call with explicit aggregate/numeric fields, never protocol bodies or exceptions."""
    def __init__(self, path: str | None, args):
        self.file = open(path, 'x', encoding='utf8') if path else None
        self.emit('run', date_utc=datetime.now(timezone.utc).isoformat(), tool=args.check,
                  placement=args.placement, bench_dependent=args.placement == 'bench',
                  host='MacBook Pro (operator must verify)', protocol=1,
                  role=getattr(args, 'role', 'eyes'),
                  expected_phone='iPhone 6s' if getattr(args, 'role', 'eyes') == 'mouth' else 'iPhone 7',
                  hardware_verified=False)

    def emit(self, event: str, **fields):
        line = json.dumps(dict(event=event, **fields), allow_nan=False)
        print(line, flush=True)
        if self.file:
            self.file.write(line+'\n')
            self.file.flush()

    def close(self):
        if self.file:
            self.file.close()


class Marker:
    """Local Tk window. Timestamps bracket drawing, NOT photon emission.

    Film the actual stimulus and response together. UI flips cannot certify timing.
    """
    def __init__(self, clock, enabled=True):
        self.clock, self.stopped = clock, False
        self.cut_us = self.restored_us = self.fire_us = None
        self.draw_before_us = self.draw_after_us = 0
        self.root = None
        if enabled:
            import tkinter as tk
            self.root = tk.Tk()
            self.root.title('H1 — common clock (ms) — no media')
            self.root.geometry('1000x600')
            self.text = tk.Label(self.root, font=('Helvetica', 44), bg='black', fg='white')
            self.text.pack(fill='both', expand=True)
            self.root.bind('<Key-space>', lambda _: self.fire())
            self.root.bind('<Key-c>', lambda _: self.cut())
            self.root.bind('<Key-r>', lambda _: self.restore())
            self.root.protocol('WM_DELETE_WINDOW', self.stop)
            self.show('PREPARAR', 'black')

    def fire(self):
        if self.fire_us is None:
            self.fire_us = self.clock.now_us()

    def cut(self):
        if self.cut_us is None:
            self.cut_us = self.clock.now_us()
            self.show('CORTE marcado — c', 'red')

    def restore(self):
        if self.cut_us is not None and self.restored_us is None:
            self.restored_us = self.clock.now_us()
            self.show('RED restaurada — r', 'green')

    def stop(self):
        self.stopped = True

    def show(self, label, colour='black'):
        self.draw_before_us = self.clock.now_us()
        if self.root:
            self.text.config(text=f'{label}\n{self.draw_before_us/1000:.1f} ms', bg=colour)
            self.root.update_idletasks()
        self.draw_after_us = self.clock.now_us()

    async def pump(self):
        while not self.stopped:
            if self.root:
                self.root.update()
            await asyncio.sleep(.005)

    def close(self):
        if self.root:
            self.root.destroy()


def require_ok(reply):
    if reply.type != 'ack' or not reply.body.get('ok'):
        raise BenchError('command refused')


async def resolve(args):
    if args.url:
        return args.url
    heads = await discover(role=args.role, timeout=2, stop_after=1)
    if not heads:
        raise OSError('head unavailable')
    return heads[0].url


async def connect(args, clock, report, **kwargs):
    client = HeadClient(await resolve(args), BridgeConfig(mic_max_ms=30000), clock=clock,
                        retain_frames=False, **kwargs)
    try:
        await client.connect()
        if client.role != args.role:
            raise BenchError('wrong role')
        report.emit('clock', common_us=clock.now_us(), rtt_ms=client.clock_estimate.rtt_ms,
                    error_ms=client.clock_estimate.error_ms)
        return client
    except BaseException:
        await client.close()
        raise


async def gaze(args, clock, marker, report):
    pending = None
    packets = 0
    def message(m):
        nonlocal pending, packets
        if m.type == 'faces':
            pending = m
            packets += 1
    client = await connect(args, clock, report, on_message=message)
    try:
        require_ok(await client.video_config('off', faces=True))
        await client.set_expression('neutral', transition_ms=0)
        begin = clock.now_us()
        last_cue = -1
        while clock.now_us()-begin < args.seconds*1e6 and not marker.stopped:
            if client.is_closed:
                raise ConnectionError('link lost')
            cue = int((clock.now_us()-begin)/2e6)
            if cue != last_cue:
                # Deliberately only a cue: never substitute it for actual face appearance.
                marker.show(('OCULTAR CARA', 'MOSTRAR CENTRO', 'MOVER IZQUIERDA', 'MOVER DERECHA')[cue % 4],
                            ('black', 'navy', 'darkgreen', 'maroon')[cue % 4])
                last_cue = cue
            if pending is not None:
                m, pending = pending, None
                await client.set_gaze(*gaze_target(m.body['faces']), transition_ms=args.transition_ms)
                # Do not keep boxes, tracks or frame metadata in the report.
            await asyncio.sleep(.005)
        report.emit('gaze_summary', faces_messages=packets, transition_ms=args.transition_ms,
                    hfov_assumed_deg=57, vfov_assumed_deg=44, status='external_video_required')
    finally:
        if not client.is_closed:
            with suppress(Exception):
                await client.video_config('off', faces=False)
        await client.close()


async def send_pcm(client, pcm: bytes, utterance: int, rate=16000):
    await client.tts_begin(utterance, rate)
    start = time.monotonic()
    size = rate//50*2
    for index, offset in enumerate(range(0, len(pcm), size)):
        await client.tts_audio(pcm[offset:offset+size])
        await asyncio.sleep(max(0., start+(index+1)*.02-time.monotonic()))
    await client.tts_end()
    return await client.wait_for('tts.playout', timeout=8,
                                predicate=lambda m: m.body['utterance'] == utterance and m.body['ended_at'] is not None)


async def sound(args, clock, marker, report):
    pcm = tone(args.tone_seconds, args.rate) if args.check == 'timing' else None
    client = await connect(args, clock, report)
    warm_session, warm_opened_us = 1, 0
    async def keep_warm():
        nonlocal warm_session, warm_opened_us
        if args.condition != 'warm' or clock.now_us()-warm_opened_us < 20_000_000:
            return
        if warm_session in client._mic_sessions:
            require_ok(await client.mic_close(warm_session))
        warm_session += 1
        require_ok(await client.mic_open(warm_session, 30000))
        warm_opened_us = clock.now_us()
    try:
        # Warm holds capture open; nil closes capture and relies on the explicit app variant.
        if args.condition != 'cold':
            require_ok(await client.mic_open(1, 30000))
            warm_opened_us = clock.now_us()
            await asyncio.sleep(3)
            if args.condition != 'warm':
                require_ok(await client.mic_close(1))
        for trial in range(1, args.repeat+1):
            if marker.stopped or client.is_closed:
                raise ConnectionError('measurement interrupted')
            await asyncio.sleep(1 if args.condition == 'warm' else 7)
            await keep_warm()
            key_us = None
            if args.manual_event:
                marker.fire_us = None
                marker.show(f'PRUEBA {trial} — ESPACIO dispara', 'navy')
                while marker.fire_us is None and not marker.stopped and not client.is_closed:
                    await keep_warm()
                    await asyncio.sleep(.005)
                if marker.stopped or client.is_closed:
                    raise BenchError('manual stimulus interrupted')
                key_us = marker.fire_us
            marker.show(f'{args.check} {trial}', 'white')
            before = clock.now_us()
            if args.check == 'sound':
                await client.sound_play('tick', gain=args.gain)
                after = clock.now_us()
                report.emit('sound_event', trial=trial, condition=args.condition, key_event_us=key_us, mic_held_open=args.condition == 'warm',
                            send_before_us=before, send_after_us=after,
                            draw_before_us=marker.draw_before_us, draw_after_us=marker.draw_after_us,
                            clock_error_ms=client.clock_estimate.error_ms,
                            status='acoustic_onset_required')
                await asyncio.sleep(.5)
            else:
                # Timing marker precedes tts.begin; acoustic onset is compared to started_at.
                result = await send_pcm(client, pcm, trial, args.rate)
                b = result.body
                report.emit('tts_timing', trial=trial, condition=args.condition, rate=args.rate,
                            marker_us=before, draw_before_us=marker.draw_before_us,
                            draw_after_us=marker.draw_after_us, started_at=b['started_at'],
                            ended_at=b['ended_at'], sent_duration_ms=len(pcm)/2/args.rate*1000,
                            duration_excess_ms=b['ended_at']-b['started_at']-len(pcm)/2/args.rate*1000,
                            underruns=b['underruns'], cancelled=b['cancelled'],
                            clock_error_ms=client.clock_estimate.error_ms,
                            status='acoustic_onset_required')
            marker.show('ESPERAR', 'black')
        # Logs may carry private data: do not dump arbitrary log strings here.
    finally:
        await client.close()


async def health(args, clock, marker, report):
    client = None
    state = None
    latest = None
    next_minute = 0
    pending = None
    workload = None
    speech = await synthesize(PHRASE, args.tts_bin) if args.audio_load else None
    async def audio_load():
        session = 0
        while True:
            session += 1
            require_ok(await client.mic_open(session, 30000))
            await asyncio.sleep(2)
            result = await send_pcm(client, speech, session)
            if result.body['cancelled'] or result.body['underruns']:
                raise BenchError('audio workload interrupted')
            await asyncio.sleep(1)
            require_ok(await client.mic_close(session))
            await client.wait_for('mic.closed', timeout=3, predicate=lambda m: m.body['session'] == session)
            await asyncio.sleep(1)
    def message(m):
        nonlocal latest, next_minute, pending
        if m.type == 'faces':
            pending = m
        if state is not None and m.type == 'heartbeat':
            now = clock.now_us()
            state.heartbeat(now, m.body)
            latest = m.body
            elapsed = (now-state.started_us)/1e6
            if elapsed >= next_minute:
                report.emit('minute', elapsed_s=elapsed, battery_level=latest['battery_level'],
                            battery_state=latest['battery_state'], thermal=latest['thermal'], fps=latest['fps'])
                next_minute += 60
    try:
        client = await connect(args, clock, report, on_message=message)
        if args.role == 'eyes':
            require_ok(await client.video_config('off', faces=True))
        # Duration starts once the workload is enabled, not during discovery/permission prompts.
        state = HealthRun(clock.now_us())
        report.emit('health_workload', faces=args.role == 'eyes', audio_load=args.audio_load, stt=False)
        if speech:
            workload = asyncio.create_task(audio_load())
        marker.show('2 h — cámara y pantalla activas', 'navy')
        while clock.now_us()-state.started_us < args.seconds*1e6 and not marker.stopped:
            if client.is_closed:
                state.interruptions += 1
                report.emit('link_interruption', elapsed_s=(clock.now_us()-state.started_us)/1e6,
                            crash_proven=False)
                break  # interrupted run cannot pass; preserve the observed evidence
            if state.serious:
                break
            if workload and workload.done():
                state.interruptions += 1
                report.emit('workload_interruption', crash_proven=False)
                break
            if pending is not None:
                m, pending = pending, None
                await client.set_gaze(*gaze_target(m.body['faces']))
            await asyncio.sleep(.01)
        report.emit('health_summary', **state.summary(clock.now_us()))
    finally:
        if workload:
            workload.cancel()
            await asyncio.gather(workload, return_exceptions=True)
        if client:
            if args.audio_load and not client.is_closed:
                with suppress(Exception):
                    await client.safe_state('h1_done')
            if not client.is_closed and args.role == 'eyes':
                with suppress(Exception):
                    await client.video_config('off', faces=False)
            await client.close()


async def reconnect(args, clock, marker, report):
    if args.no_window:
        raise ValueError('reconnect needs the window: c marks cut, r marks restoration')
    client = await connect(args, clock, report)
    deadline = clock.now_us()+args.seconds*1e6
    try:
        await client.wait_for('heartbeat', timeout=4)
        marker.show('C antes de cortar / R al restaurar', 'navy')
        while marker.cut_us is None and not marker.stopped and clock.now_us() < deadline:
            if client.is_closed:
                raise ConnectionError('link lost before cut mark')
            await asyncio.sleep(.005)
        if marker.cut_us is None:
            raise BenchError('no cut mark')
        report.emit('cut_marker', common_us=marker.cut_us, physical_cut_verified=False)
        while not client.is_closed and not marker.stopped and clock.now_us() < deadline:
            await asyncio.sleep(.005)
        if not client.is_closed:
            raise BenchError('no link loss observed')
        report.emit('loss_observed', common_us=clock.now_us())
    finally:
        await client.close()
    for delay in backoff_delays():
        if marker.stopped or clock.now_us() >= deadline:
            report.emit('reconnect_summary', status='incomplete', recovered=False)
            return
        await asyncio.sleep(delay)
        hello_us = None
        first_beat_us = None
        def hello(_):
            nonlocal hello_us
            hello_us = clock.now_us()
        def message(m):
            nonlocal first_beat_us
            if m.type == 'heartbeat' and first_beat_us is None:
                first_beat_us = clock.now_us()
        client = None
        try:
            client = await connect(args, clock, report, on_hello=hello, on_message=message)
            await client.wait_for('heartbeat', timeout=4)
            report.emit('reconnect_summary', recovered=True, hello_us=hello_us, heartbeat_us=first_beat_us,
                        cut_to_hello_ms=(hello_us-marker.cut_us)/1000,
                        cut_to_heartbeat_ms=(first_beat_us-marker.cut_us)/1000,
                        restored_to_hello_ms=(hello_us-marker.restored_us)/1000 if marker.restored_us else None,
                        restored_to_heartbeat_ms=(first_beat_us-marker.restored_us)/1000 if marker.restored_us else None,
                        status='physical_cut_timestamp_required')
            marker.show('RECONECTADO', 'green')
            return
        except (OSError, ConnectionError, TimeoutError):
            pass
        except Exception as error:
            # HandshakeError/WebSocketException are link failures; never print URLs/identifiers.
            from .client import HandshakeError
            from websockets.exceptions import WebSocketException
            if not isinstance(error, (HandshakeError, WebSocketException)):
                raise
        finally:
            if client:
                await client.close()


PHRASE = 'La nave naranja visita siete planetas. El pequeño robot cuenta estrellas junto a la ventana.'
CONTROL_PHRASE = 'mi bicicleta azul tiene cuatro ruedas'


async def echo(args, clock, marker, report):
    """Five minutes captured, 29 s sessions renewed only when speech is silent.

    Capture and local STT run concurrently. At most two 29 s windows wait for STT;
    if it falls behind, stop rather than drop audio or grow memory without bound.
    """
    pcm = await synthesize(PHRASE, args.tts_bin)
    direct = await asyncio.to_thread(recognize, pcm, args.stt_url)
    direct_metrics = text_metrics(PHRASE, direct)
    del direct
    report.emit('stt_synthetic_control', **direct_metrics)
    if direct_metrics['reference_recall'] < .5:
        raise BenchError('STT failed synthetic positive control')
    duration = len(pcm)/32000
    if not 1 <= duration <= 20:
        raise ValueError('synthetic phrase duration outside 1–20 seconds')
    capture = bytearray()
    stats, voice_stats = PCMStats(), PCMStats()
    first_us = last_us = None
    voice_begin_us = voice_end_us = None
    overflow = False
    def frame(f):
        nonlocal first_us, last_us, overflow
        if f.kind != BinaryKind.MIC_PCM:
            return
        if len(capture) + len(f.payload) > 30*32000:
            overflow = True
            return
        capture.extend(f.payload)
        stats.add(f.payload, f.seq, f.t_us)
        first_us = first_us if first_us is not None else f.t_us
        last_us = f.t_us+20_000
        # Send-to-final-playout interval, including buffering; no claim of ERLE.
        if voice_begin_us is not None and f.t_us >= voice_begin_us and (voice_end_us is None or f.t_us <= voice_end_us):
            voice_stats.add(f.payload, f.seq, f.t_us)
    client = await connect(args, clock, report, on_frame=frame)
    session = 0
    total_s = 0.
    total_voice_s = 0.
    previous_end = None
    candidate_count = nonempty = 0
    max_renewal_ms = 0.
    jobs = asyncio.Queue(maxsize=2)
    async def infer():
        nonlocal candidate_count, nonempty
        while True:
            job = await jobs.get()
            if job is None:
                return
            data, reference, number, summary, levels = job
            hypothesis = await asyncio.to_thread(recognize, data, args.stt_url)
            metrics = text_metrics(reference, hypothesis)
            # Attribution is reviewed live, never persisted as a transcript.
            if metrics['transcript_words']:
                marker.show('REVISAR ECO (solo RAM):\n'+hypothesis[:250], 'maroon')
            del hypothesis, data
            candidate_count += metrics['echo_candidate']
            nonempty += metrics['transcript_words'] > 0
            report.emit('echo_window', window=number, **metrics, **summary,
                        voice_rms=levels['rms'], voice_peak=levels['peak'])
    worker = None
    async def open_window(label):
        nonlocal session, stats, voice_stats, first_us, last_us, overflow
        capture.clear()
        stats, voice_stats = PCMStats(), PCMStats()
        first_us = last_us = None
        overflow = False
        session += 1
        marker.show(label, 'navy')
        require_ok(await client.mic_open(session, 30000))
    async def close_window():
        require_ok(await client.mic_close(session))
        await client.wait_for('mic.closed', timeout=3, predicate=lambda m: m.body['session'] == session)
    try:
        # Positive control through the actual phone microphone, before silence-only echo.
        await open_window('CONTROL: di «'+CONTROL_PHRASE+'»')
        await asyncio.sleep(6)
        await close_window()
        human = await asyncio.to_thread(recognize, bytes(capture), args.stt_url)
        human_metrics = text_metrics(CONTROL_PHRASE, human)
        del human
        report.emit('stt_microphone_control', **human_metrics, **stats.summary())
        if human_metrics['reference_recall'] < .5 or stats.frames == 0 or stats.summary()['rms'] < .0001:
            raise BenchError('real microphone positive control failed')
        marker.show('SILENCIO: empieza prueba de eco', 'black')
        await asyncio.sleep(2)
        wall_start = clock.now_us()
        worker = asyncio.create_task(infer())
        while total_s < args.seconds and not marker.stopped:
            if worker.done():
                await worker  # surface STT failures before continuing capture
            voice_begin_us = voice_end_us = None
            await open_window('ECO — permanecer en silencio')
            slot_start = time.monotonic()
            # One second of silence, including engine settling on the first window.
            await asyncio.sleep(2)
            if previous_end is not None and first_us is not None:
                max_renewal_ms = max(max_renewal_ms, (first_us-previous_end)/1000)
            repeats = 0
            while time.monotonic()-slot_start + duration+3 < 29:
                voice_begin_us, voice_end_us = clock.now_us(), None
                result = await send_pcm(client, pcm, session*100+repeats)
                if result.body['cancelled'] or result.body['underruns']:
                    raise BenchError('invalid speech playout')
                await asyncio.sleep(1)  # audible tail before renewing a session
                voice_end_us = clock.now_us()
                repeats += 1
            await asyncio.sleep(max(0., slot_start+29-time.monotonic()))
            await close_window()
            previous_end = last_us
            summary, levels = stats.summary(), voice_stats.summary()
            if overflow or summary['captured_s'] < 27 or stats.gaps or repeats == 0:
                report.emit('coverage_rejected', **summary, overflow=overflow, voice_repeats=repeats)
                raise BenchError('missing microphone coverage')
            total_s += summary['captured_s']
            total_voice_s += repeats*duration
            # No await on a full queue: abort instead of silently pausing the microphone.
            jobs.put_nowait((bytes(capture), PHRASE*repeats, session-1, summary, levels))
            capture.clear()
        if worker.done():
            await worker
        finish = asyncio.create_task(jobs.put(None))
        try:
            await asyncio.wait({finish, worker}, return_when=asyncio.FIRST_COMPLETED)
            if worker.done():
                await worker
            await finish
            await worker
        finally:
            finish.cancel()
            await asyncio.gather(finish, return_exceptions=True)
        report.emit('echo_summary', captured_s=total_s, sent_voice_s=total_voice_s,
                    wall_s=(clock.now_us()-wall_start)/1e6,
                    echo_candidates=candidate_count, nonempty_windows=nonempty,
                    max_renewal_gap_ms=max_renewal_ms, continuous_open=False,
                    status=('plan_b_candidate_review' if candidate_count else
                            'no_transcript_observed_segmented' if total_s >= 300 and not nonempty else 'review_or_incomplete'),
                    plan_b_decided=False)
    finally:
        capture.clear()
        if worker:
            worker.cancel()
            await asyncio.gather(worker, return_exceptions=True)
        if not client.is_closed:
            with suppress(Exception):
                await client.safe_state('h1_done')
        await client.close()


def score(args, report):
    with open(args.csv, newline='') as source:
        rows = list(csv.DictReader(source))
    if args.kind == 'gaze':
        observations = [frame_latency(int(r['event_frame']), int(r['response_frame']), 240) for r in rows]
        p95 = percentile(observations)
        report.emit('gaze_score', n=len(rows), fps=240, p95_ms=p95, max_ms=max(observations),
                    frame_uncertainty_ms=1000/240,
                    status='pass' if len(rows) >= 50 and p95+1000/240 < 150 else 'incomplete_or_fail')
    else:
        # External-device clock is mapped to the common clock by filming the marker.
        observations = [float(r['onset_common_ms'])-float(r['event_common_ms']) for r in rows]
        uncertainties = [float(r['uncertainty_ms']) for r in rows]
        if not observations or any(not math.isfinite(v) for v in observations):
            raise ValueError('nonempty finite observations required')
        percentile(uncertainties)
        if args.kind == 'sound' and any(v < 0 for v in observations):
            raise ValueError('negative sound latency')
        report.emit(args.kind+'_score', n=len(rows), p95_ms=sorted(observations)[math.ceil(.95*len(rows))-1],
                    median_ms=sorted(observations)[(len(rows)-1)//2], min_ms=min(observations), max_ms=max(observations),
                    max_uncertainty_ms=max(uncertainties),
                    status=('pass' if len(rows) >= 30 and max(v+u for v,u in zip(observations,uncertainties)) < 300
                            else 'incomplete_or_fail') if args.kind == 'sound' else 'physical_comparison_required')


async def run(args):
    # Silence library diagnostics which may include addresses or received error strings.
    logging.disable(logging.CRITICAL)
    report = Report(args.output, args)
    marker = None
    pump = None
    try:
        if args.check == 'score':
            score(args, report)
            return 0
        clock = MonotonicClock()
        marker = Marker(clock, not args.no_window)
        pump = asyncio.create_task(marker.pump())
        action = dict(gaze=gaze, sound=sound, timing=sound, echo=echo, health=health, reconnect=reconnect)[args.check]
        await action(args, clock, marker, report)
        return 0
    except Exception as error:
        report.emit('aborted', exception_type=type(error).__name__,
                    reason=str(error) if isinstance(error, BenchError) else None, status='incomplete')
        return 1
    finally:
        if pump:
            pump.cancel()
            await asyncio.gather(pump, return_exceptions=True)
        if marker:
            marker.close()
        report.close()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--url', help='omit to rediscover on every reconnect attempt; never logged')
    parser.add_argument('--role', choices=['eyes', 'mouth'], default='eyes')
    parser.add_argument('--placement', choices=['bench', 'mounted'], default='bench')
    parser.add_argument('--output', help='exclusive-create numeric JSONL report; no media or transcripts')
    parser.add_argument('--no-window', action='store_true', help='headless collectors only; no visual timing reference')
    sub = parser.add_subparsers(dest='check', required=True)
    g = sub.add_parser('gaze')
    g.add_argument('--seconds', type=float, default=120)
    g.add_argument('--transition-ms', type=int, default=80)
    for name in ('sound', 'timing'):
        p = sub.add_parser(name)
        p.add_argument('--condition', choices=['cold', 'warm', 'warm-nil'], required=True)
        p.add_argument('--repeat', type=int, default=30)
        p.add_argument('--gain', type=float, default=.3)
        p.add_argument('--manual-event', action='store_true', help='Space key stimulus visible in external recording')
        p.add_argument('--rate', type=int, choices=[16000, 24000, 48000], default=16000)
        p.add_argument('--tone-seconds', type=float, default=5)
    e = sub.add_parser('echo')
    e.add_argument('--seconds', type=float, default=300, help='captured seconds, not wall time')
    e.add_argument('--tts-bin', default='espeak-ng')
    e.add_argument('--stt-url', default='http://127.0.0.1:8080/inference')
    h = sub.add_parser('health')
    h.add_argument('--seconds', type=float, default=7200)
    h.add_argument('--audio-load', action='store_true', help='synthetic voice + open mic, no STT')
    h.add_argument('--tts-bin', default='espeak-ng')
    r = sub.add_parser('reconnect')
    r.add_argument('--seconds', type=float, default=120)
    s = sub.add_parser('score')
    s.add_argument('--kind', required=True, choices=['gaze', 'sound', 'timing'])
    s.add_argument('--csv', required=True)
    args = parser.parse_args(argv)
    if hasattr(args, 'seconds') and (not 0 < args.seconds <= 86400):
        parser.error('seconds must be in (0, 86400]')
    if args.check in ('sound', 'timing') and args.manual_event and args.no_window:
        parser.error('manual event needs a visible window')
    if args.check in ('sound', 'timing') and (not 1 <= args.repeat <= 1000 or not 0 <= args.gain <= 1 or not 1 <= args.tone_seconds <= 15):
        parser.error('invalid repetition count, gain or tone duration')
    if args.check == 'health' and args.role == 'mouth' and args.audio_load:
        parser.error('mouth has no audio')
    if args.role != 'eyes' and args.check not in ('health', 'reconnect', 'score'):
        parser.error('this check requires eyes')
    try:
        return asyncio.run(run(args))
    except KeyboardInterrupt:
        return 130


if __name__ == '__main__':
    raise SystemExit(main())
