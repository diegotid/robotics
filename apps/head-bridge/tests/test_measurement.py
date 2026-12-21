"""H1 arithmetic, privacy, failure gates and observer-only client operation."""
import asyncio
import io
import json
import struct
import threading
import wave
from argparse import Namespace
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest
from head_bridge import BridgeConfig, HeadClient, PhoneSimulator
from head_bridge.h1 import Report, score
from head_bridge.measurement import HealthRun, PCMStats, frame_latency, gaze_target, percentile, text_metrics
from head_bridge.measurement_audio import recognize, tone, wav_bytes


def test_240fps_nearest_rank_and_strict_boundary():
    assert frame_latency(10, 45, 240) == pytest.approx(145.833333)
    assert frame_latency(0, 36, 240) == 150
    assert percentile([0]*47+[149, 151, 152]) == 149
    for data in ([], [float('nan')], [-1], [float('inf')]):
        with pytest.raises(ValueError):
            percentile(data)
    with pytest.raises(ValueError):
        frame_latency(10, 9, 240)


def test_gaze_uses_box_not_unsigned_isp_yaw():
    def face(x, y, w=.2, h=.2):
        return {'box': dict(x=x, y=y, w=w, h=h), 'yaw_deg': 90}
    assert gaze_target([]) == (0, 0)
    assert gaze_target([face(.4, .4)]) == pytest.approx((0, 0))
    yaw, pitch = gaze_target([face(.7, .1)])
    assert yaw < 0 and pitch > 0
    assert gaze_target([face(.7, .1), face(.1, .6, .4, .4)])[0] > 0


def test_text_matching_normalizes_spanish_and_does_not_return_text():
    metric = text_metrics('El pequeño robot cuenta siete estrellas', 'el PEQUENO robot cuenta siete estrellas')
    assert metric['wer'] == 0 and metric['reference_recall'] == 1
    assert metric['echo_candidate']
    assert not text_metrics('cuenta siete estrellas', '')['echo_candidate']
    assert text_metrics('a b c', 'a extra b c')['wer'] == pytest.approx(1/3)
    assert all(not isinstance(v, str) for v in metric.values())


def test_pcm_aggregates_and_detects_transport_and_capture_gaps():
    stats = PCMStats()
    payload = struct.pack('<320h', *([16384]*320))
    stats.add(payload, 0, 0)
    stats.add(payload, 1, 20000)
    assert stats.summary()['rms'] == .5
    assert stats.summary()['captured_s'] == .04
    stats.add(payload, 3, 80000)
    assert stats.gaps == 1
    assert stats.summary()['max_step_ms'] == 60


BEAT = dict(thermal='nominal', battery_state='charging', battery_level=.8, clock_synced=True, fps=15)


def test_health_observes_every_heartbeat_not_just_minute_samples():
    state = HealthRun(0)
    for second in range(1, 7201):
        body = dict(BEAT)
        if second == 31:
            body['thermal'] = 'serious'
        state.heartbeat(second*1_000_000, body)
    assert state.serious
    assert state.summary(7200_000_000)['status'] != 'pass_observed'


def test_health_requires_full_duration_power_and_no_unobserved_tail():
    state = HealthRun(0)
    for second in range(1, 7201):
        state.heartbeat(second*1_000_000, BEAT)
    assert state.summary(7200_000_000)['status'] == 'pass_observed'
    assert state.summary(7204_000_000)['status'] != 'pass_observed'
    state.interruptions = 1
    assert state.summary(7200_000_000)['status'] != 'pass_observed'
    state.interruptions = 0
    state.heartbeat(7201_000_000, dict(BEAT, battery_state='unknown'))
    assert state.summary(7201_000_000)['status'] != 'pass_observed'
    assert HealthRun(0).summary(7200_000_000)['status'] != 'pass_observed'


async def test_callback_only_client_retains_no_audio_and_stamps_raw_hello():
    frames, hellos = [], []
    async with PhoneSimulator() as phone:
        client = HeadClient(phone.url, BridgeConfig(clock_burst_interval_s=.01), retain_frames=False,
                            on_frame=frames.append, on_hello=lambda m: hellos.append(m.type))
        try:
            await client.connect()
            assert hellos == ['hello']
            assert (await client.mic_open(1, 1000)).body['ok']
            await asyncio.sleep(.2)
            assert frames and client._frames.empty()
            assert all(f.kind.value == 1 for f in frames)
            await client.mic_close(1)
        finally:
            await client.close()


def test_external_sound_scoring_never_accepts_borderline(tmp_path, capsys):
    path = tmp_path/'numbers.csv'
    path.write_text('event_common_ms,onset_common_ms,uncertainty_ms\n'+('1000,1295,5\n'*30))
    args = Namespace(check='score', placement='bench', kind='sound', csv=str(path))
    report = Report(None, args)
    score(args, report)
    result = json.loads(capsys.readouterr().out.splitlines()[-1])
    assert result['status'] != 'pass'
    path.write_text('event_common_ms,onset_common_ms,uncertainty_ms\n'+('1000,1200,5\n'*30))
    score(args, report)
    assert json.loads(capsys.readouterr().out.splitlines()[-1])['status'] == 'pass'


def test_report_exclusive_create_and_only_synthetic_aggregate(tmp_path):
    path = tmp_path/'aggregate.jsonl'
    args = Namespace(check='echo', placement='bench')
    report = Report(str(path), args)
    report.emit('echo_window', **text_metrics('texto de prueba', ''))
    report.close()
    assert 'texto de prueba' not in path.read_text()
    with pytest.raises(FileExistsError):
        Report(str(path), args)


def test_whisper_adapter_sends_wav_in_memory_without_files(tmp_path, monkeypatch):
    requests = []
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass
        def do_POST(self):
            requests.append(self.rfile.read(int(self.headers['Content-Length'])))
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b'{"text":"synthetic response"}')
    server = HTTPServer(('127.0.0.1', 0), Handler)
    thread = threading.Thread(target=server.serve_forever)
    thread.start()
    try:
        import builtins
        with monkeypatch.context() as m:
            m.setattr(builtins, 'open', lambda *a, **k: pytest.fail('audio adapter accessed a file'))
            assert recognize(bytes(640), f'http://127.0.0.1:{server.server_port}/inference') == 'synthetic response'
        assert b'RIFF' in requests[0] and b'name="file"' in requests[0]
        assert not list(tmp_path.iterdir())
    finally:
        server.shutdown()
        thread.join()
        server.server_close()
    with pytest.raises(ValueError):
        recognize(bytes(640), 'http://example.invalid/inference')


def test_wav_and_generated_tones_have_expected_duration():
    for rate in (16000, 24000, 48000):
        pcm = tone(5, rate)
        assert len(pcm) == rate*2*5
        with wave.open(io.BytesIO(wav_bytes(pcm, rate))) as w:
            assert w.getframerate() == rate and w.getnframes() == rate*5


async def test_gaze_tool_connects_faces_to_gaze_without_persisting_boxes(capsys):
    from head_bridge.h1 import Marker, gaze
    from head_bridge.clock import MonotonicClock
    args = Namespace(check='gaze', role='eyes', url=None, placement='bench', seconds=.2, transition_ms=80)
    async with PhoneSimulator() as phone:
        args.url = phone.url
        clock = MonotonicClock()
        report = Report(None, args)
        async def stimulus():
            while not phone.faces_enabled:
                await asyncio.sleep(.01)
            await phone.send_faces([{'track_id': 123, 'box': dict(x=.7, y=.1, w=.2, h=.2)}])
        sender = asyncio.create_task(stimulus())
        await gaze(args, clock, Marker(clock, False), report)
        await sender
        assert phone.gaze[0] < 0 and phone.gaze[1] > 0
        assert not phone.faces_enabled
        output = capsys.readouterr().out
        assert 'track_id' not in output and '"box"' not in output


async def test_health_tool_short_run_cannot_pass_h1(capsys):
    from head_bridge.h1 import Marker, health
    from head_bridge.clock import MonotonicClock
    args = Namespace(check='health', role='eyes', placement='bench', seconds=.1, audio_load=False)
    async with PhoneSimulator() as phone:
        args.url = phone.url
        clock = MonotonicClock()
        await health(args, clock, Marker(clock, False), Report(None, args))
        records = [json.loads(line) for line in capsys.readouterr().out.splitlines()]
        summary = next(r for r in records if r['event'] == 'health_summary')
        assert summary['status'] != 'pass_observed'
        assert summary['crash_proven'] is False
        assert not phone.faces_enabled


async def test_reconnect_tool_observes_new_hello_and_first_heartbeat(capsys):
    from head_bridge.h1 import Marker, reconnect
    from head_bridge.clock import MonotonicClock
    args = Namespace(check='reconnect', role='eyes', placement='bench', seconds=15, no_window=False)
    async with PhoneSimulator() as phone:
        args.url = phone.url
        clock = MonotonicClock()
        marker = Marker(clock, False)
        async def cut_link():
            while not phone.clock_synced:
                await asyncio.sleep(.01)
            await asyncio.sleep(1.1)
            marker.cut()
            await phone._ws.close(4000, 'synthetic link cut')
            marker.restore()
        cut = asyncio.create_task(cut_link())
        await reconnect(args, clock, marker, Report(None, args))
        await cut
        records = [json.loads(line) for line in capsys.readouterr().out.splitlines()]
        summary = next(r for r in records if r['event'] == 'reconnect_summary')
        assert summary['recovered']
        assert summary['heartbeat_us'] >= summary['hello_us'] > marker.cut_us
        assert summary['status'] == 'physical_cut_timestamp_required'
        assert phone.connections == 2


def test_signed_started_at_calibration_is_allowed(tmp_path, capsys):
    args = Namespace(check='score', kind='timing', placement='bench', csv=str(tmp_path/'numbers.csv'))
    (tmp_path/'numbers.csv').write_text('event_common_ms,onset_common_ms,uncertainty_ms\n1000,990,5\n')
    score(args, Report(None, args))
    result = json.loads(capsys.readouterr().out.splitlines()[-1])
    assert result['median_ms'] == -10
    assert result['status'] == 'physical_comparison_required'


def test_small_clock_resync_is_not_a_lost_audio_frame():
    stats = PCMStats()
    stats.add(bytes(640), 0, 100000)
    stats.add(bytes(640), 1, 120100)
    assert stats.gaps == 0
    stats.add(bytes(640), 3, 160100)
    assert stats.gaps == 1


async def test_manual_warm_sound_records_common_event_but_never_claims_acoustic_pass(capsys):
    from head_bridge import SimConfig
    from head_bridge.h1 import Marker, sound
    from head_bridge.clock import MonotonicClock
    args = Namespace(check='sound', role='eyes', placement='bench', condition='warm',
                     repeat=1, manual_event=True, gain=.3)
    class AutoKey(Marker):
        def show(self, label, colour='black'):
            super().show(label, colour)
            if 'ESPACIO' in label:
                self.fire()
    async with PhoneSimulator(SimConfig(known_sounds=frozenset({'tick'}))) as phone:
        args.url = phone.url
        clock = MonotonicClock()
        await sound(args, clock, AutoKey(clock, False), Report(None, args))
        records = [json.loads(line) for line in capsys.readouterr().out.splitlines()]
        event = next(r for r in records if r['event'] == 'sound_event')
        assert event['key_event_us'] <= event['send_before_us'] <= event['send_after_us']
        assert event['mic_held_open']
        assert event['status'] == 'acoustic_onset_required'
        assert phone.sounds == ['tick']


async def test_echo_session_has_coverage_and_no_transcripts_in_report(monkeypatch, capsys):
    from head_bridge import SimConfig
    from head_bridge import h1
    from head_bridge.clock import MonotonicClock
    async def synth(*args):
        return tone(1, 16000)
    calls = []
    def stt(*args):
        calls.append(True)
        return h1.CONTROL_PHRASE if len(calls) == 2 else h1.PHRASE
    monkeypatch.setattr(h1, 'synthesize', synth)
    monkeypatch.setattr(h1, 'recognize', stt)
    args = Namespace(check='echo', role='eyes', placement='bench', seconds=1, tts_bin='unused', stt_url='unused')
    # Real capture timestamps advance by samples, regardless of network scheduling jitter.
    # The general simulator dates frames when sending and uses cumulative sleeps; use a
    # capture-paced double here rather than relaxing the production coverage gate.
    from head_bridge.protocol import BinaryFrame, BinaryKind, encode_binary
    class CapturePhone(PhoneSimulator):
        async def _mic_stream(self, session, max_ms):
            start = self._common_us()
            for seq in range(max_ms//20):
                if self.mic_session != session:
                    return
                frame = BinaryFrame(BinaryKind.MIC_PCM, session, seq, start+seq*20000, tone(.02, 16000))
                await self._ws.send(encode_binary(frame))
                await asyncio.sleep(max(0, (start+(seq+1)*20000-self._common_us())/1e6))
            self.mic_session = None
            await self._send('mic.closed', dict(session=session, reason='timeout'))
    async with CapturePhone() as phone:
        args.url = phone.url
        clock = MonotonicClock()
        await h1.echo(args, clock, h1.Marker(clock, False), Report(None, args))
        output = capsys.readouterr().out
        assert h1.PHRASE not in output and h1.CONTROL_PHRASE not in output
        records = [json.loads(line) for line in output.splitlines()]
        summary = next(r for r in records if r['event'] == 'echo_summary')
        assert summary['captured_s'] >= 27
        assert summary['echo_candidates'] == 1
        assert summary['continuous_open'] is False
        assert summary['plan_b_decided'] is False
        assert phone.mic_session is None


async def test_empty_stt_positive_control_aborts_before_connect(monkeypatch, capsys):
    from head_bridge import h1
    from head_bridge.clock import MonotonicClock
    async def synth(*args):
        return tone(1, 16000)
    monkeypatch.setattr(h1, 'synthesize', synth)
    monkeypatch.setattr(h1, 'recognize', lambda *args: '')
    args = Namespace(check='echo', placement='bench', tts_bin='unused', stt_url='unused')
    clock = MonotonicClock()
    with pytest.raises(RuntimeError, match='synthetic positive control'):
        await h1.echo(args, clock, h1.Marker(clock, False), Report(None, args))
    assert 'echo_summary' not in capsys.readouterr().out
