"""Correctness checks for diagnostic accounting and TCP stream framing."""
import json
import os
import pathlib
import select
import socket
import subprocess
import sys
import tempfile
import unittest

from root_cause_probe import FRAME, stats
from summarize_root_cause import socket_pair


class DiagnosticTests(unittest.TestCase):
    def test_empty_statistics_are_unknown(self):
        self.assertEqual(stats([]), dict(n=0, p50=None, p95=None, p99=None, max=None))

    def test_nearest_rank_tail(self):
        self.assertEqual(stats(list(range(1, 201))),
                         dict(n=200, p50=100, p95=190, p99=198, max=200))

    def test_fixed_frame_roundtrip(self):
        self.assertEqual(FRAME.size, 40)
        values = (2**64-1, 1, 2, 3, 0)
        self.assertEqual(FRAME.unpack(FRAME.pack(*values)), values)

    def test_measurement_phase_follows_send_not_late_echo(self):
        client = [dict(event='send', warm=False, seq=1, t_ns=10),
                  dict(event='send', warm=True, seq=2, t_ns=20, gap_ms=50),
                  dict(event='echo', warm=True, seq=1, t_ns=30, rtt_ms=999, processing_ms=0),
                  dict(event='echo', warm=True, seq=2, t_ns=40, rtt_ms=5, processing_ms=.01)]
        server = [dict(event='receive', warm=True, seq=1, t_ns=100),
                  dict(event='receive', warm=True, seq=2, t_ns=200, gap_ms=50)]
        with tempfile.TemporaryDirectory() as directory:
            a, b = [pathlib.Path(directory)/n for n in ('client', 'server')]
            a.write_text('\n'.join(json.dumps(r) for r in client))
            b.write_text('\n'.join(json.dumps(r) for r in server))
            result = socket_pair(a, b)
        self.assertEqual((result['sent'], result['received'], result['echoed']), (1, 1, 1))
        self.assertEqual(result['rtt_ms']['max'], 5)

    def test_tcp_fragmented_and_coalesced_frames(self):
        # Reserve a loopback port only; no external endpoint or authority data.
        with socket.socket() as reserve:
            reserve.bind(('127.0.0.1', 0))
            port = reserve.getsockname()[1]
        cmd = [sys.executable, str(pathlib.Path(__file__).with_name('root_cause_probe.py')),
               'server', '--transport', 'tcp', '--port', str(port),
               '--duration', '3', '--warmup', '0']
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1'))
        try:
            self.assertTrue(select.select([proc.stdout], [], [], 2)[0])
            self.assertEqual(json.loads(proc.stdout.readline())['event'], 'ready')
            frames = [FRAME.pack(n, n+10, 0, 0, 0) for n in range(3)]
            with socket.create_connection(('127.0.0.1', port), timeout=2) as peer:
                peer.sendall(frames[0][:7])
                peer.sendall(frames[0][7:]+frames[1]+frames[2])
                reply = b''
                while len(reply) < 3*FRAME.size:
                    chunk = peer.recv(3*FRAME.size-len(reply))
                    self.assertTrue(chunk)
                    reply += chunk
            for n in range(3):
                fields = FRAME.unpack(reply[n*FRAME.size:(n+1)*FRAME.size])
                self.assertEqual(fields[:2], (n, n+10))
                self.assertGreaterEqual(fields[3], fields[2])
            stdout, stderr = proc.communicate(timeout=3)
            self.assertEqual(proc.returncode, 0, stderr)
            rows = [json.loads(line) for line in stdout.splitlines()]
            self.assertEqual([r['seq'] for r in rows if r['event']=='receive'], [0, 1, 2])
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.communicate()


if __name__ == '__main__':
    unittest.main()
