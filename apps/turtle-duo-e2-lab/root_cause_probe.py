#!/usr/bin/env python3
"""Finite diagnostic timing/socket probe. Synthetic data only; no authority or devices.

Socket timestamps are endpoint-local. RTT minus receiver processing is not one-way
latency. UDP missing echoes are application loss, not RF packet loss. No catch-up
bursts: a missed release is counted and skipped. JSONL can be buffered or streamed.
"""
import argparse
import json
import math
import os
import select
import socket
import struct
import time

FRAME = struct.Struct('!5Q')


def stats(values):
    a = sorted(values)
    return dict(n=len(a), **{k: a[min(len(a)-1, math.ceil(len(a)*q)-1)] if a else None
                           for k, q in [('p50', .5), ('p95', .95), ('p99', .99), ('max', 1)]})


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('role', choices=['timer', 'server', 'client'])
    p.add_argument('--host', default='127.0.0.1')
    p.add_argument('--port', type=int, default=18848)
    p.add_argument('--transport', choices=['udp', 'tcp'], default='udp')
    p.add_argument('--duration', type=float, default=15)
    p.add_argument('--warmup', type=float, default=2)
    p.add_argument('--period', type=float, default=.05)
    p.add_argument('--clock', choices=['absolute', 'relative', 'ros'], default='absolute')
    p.add_argument('--logging', choices=['buffer', 'stream'], default='buffer')
    a = p.parse_args()
    if not (0 < a.duration <= 120 and 0 <= a.warmup <= 10 and .001 <= a.period <= 1):
        p.error('bounded duration, warmup and period required')
    if a.clock == 'ros' and (a.role != 'timer' or os.environ.get('ROS_DOMAIN_ID') != '188'):
        p.error('ROS timer diagnostics require role timer and isolated ROS_DOMAIN_ID=188')
    rows = []
    start = time.monotonic_ns()
    wall = time.time_ns()
    cpu = time.process_time_ns()
    period = int(a.period*1e9)
    end = start+int((a.duration+a.warmup)*1e9)
    def record(event, t=None, **kw):
        t = time.monotonic_ns() if t is None else t
        row = dict(event=event, t_ns=t, warm=t >= start+a.warmup*1e9, **kw)
        rows.append(row)
        if a.logging == 'stream':
            print(json.dumps(row), flush=True)
    def emit():
        elapsed = time.monotonic_ns()-start
        sent = {r['seq'] for r in rows if r['event']=='send' and r['warm']}
        summary = dict(event='summary', role=a.role, transport=a.transport, clock=a.clock,
                       logging=a.logging, duration_s=a.duration, warmup_s=a.warmup,
                       elapsed_s=elapsed/1e9, cpu_ms=(time.process_time_ns()-cpu)/1e6,
                       wall_minus_mono_ms=((time.time_ns()-wall)-elapsed)/1e6)
        for field in ['gap_ms', 'late_ms', 'rtt_ms', 'processing_ms']:
            summary[field] = stats([r[field] for r in rows if field in r and
                                   (r['seq'] in sent if r['event']=='echo' else r['warm'])])
        summary['missed_releases'] = (None if a.clock == 'ros' else
                                     sum(r.get('missed', 0) for r in rows if r['warm']))
        summary['sent'] = sum(r['event']=='send' and r['warm'] for r in rows)
        summary['echoes'] = len({r['seq'] for r in rows if r['event']=='echo' and r['seq'] in sent})
        if a.logging == 'buffer':
            for row in rows:
                print(json.dumps(row))
        print(json.dumps(summary), flush=True)
    if a.role == 'timer':
        last = None
        due = start+period
        def tick():
            nonlocal last, due
            now = time.monotonic_ns()
            missed = max(0, (now-due)//period)
            # ROS owns its release phase. Only report callback intervals; a
            # process-start grid cannot measure ROS deadline lateness.
            record('tick', now, **({} if a.clock == 'ros' else
                   dict(late_ms=(now-due)/1e6, missed=missed)),
                   **({'gap_ms': (now-last)/1e6} if last else {}))
            last = now
            due += (missed+1)*period
            if a.clock == 'relative':
                due = time.monotonic_ns()+period
        if a.clock == 'ros':
            import rclpy
            rclpy.init(args=[])
            node = rclpy.create_node('e2_rca_timer')
            node.create_timer(a.period, tick)
            try:
                while time.monotonic_ns() < end:
                    rclpy.spin_once(node, timeout_sec=.01)
            finally:
                node.destroy_node()
                rclpy.try_shutdown()
        else:
            while due < end:
                time.sleep(max(0, (due-time.monotonic_ns())/1e9))
                tick()
        emit()
        return
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM if a.transport=='udp' else socket.SOCK_STREAM)
    sock.settimeout(3)
    if a.role == 'server':
        sock.bind((a.host, a.port))
        listener = None
        if a.transport == 'tcp':
            sock.listen(1)
            listener = sock
            print(json.dumps(dict(event='ready', transport=a.transport)), flush=True)
            sock.settimeout(a.duration+a.warmup)
            sock, _ = sock.accept()
            sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        else:
            print(json.dumps(dict(event='ready', transport=a.transport)), flush=True)
        sock.settimeout(.2)
        pending = b''
        last = None
        while time.monotonic_ns() < end:
            try:
                if a.transport == 'udp':
                    data, peer = sock.recvfrom(FRAME.size+1)
                else:
                    if len(pending) < FRAME.size:
                        data = sock.recv(4096)
                        if not data:
                            break
                        pending += data
                    if len(pending) < FRAME.size:
                        continue
                    data, pending = pending[:FRAME.size], pending[FRAME.size:]
                now = time.monotonic_ns()
                if len(data) != FRAME.size:
                    continue
                seq, origin, _, _, _ = FRAME.unpack(data)
                out = FRAME.pack(seq, origin, now, time.monotonic_ns(), 0)
                if a.transport == 'udp':
                    sock.sendto(out, peer)
                else:
                    sock.sendall(out)
                record('receive', now, seq=seq,
                       **({'gap_ms': (now-last)/1e6} if last else {}))
                last = now
            except socket.timeout:
                continue
        sock.close()
        if listener:
            listener.close()
        emit()
        return
    sock.connect((a.host, a.port))
    if a.transport == 'tcp':
        sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
    sock.setblocking(False)
    due = start+period
    seq = 0
    last = None
    pending = b''
    while time.monotonic_ns() < end+int(1e9):
        now = time.monotonic_ns()
        if now >= due and due < end:
            seq += 1
            missed = max(0, (now-due)//period)
            packet = FRAME.pack(seq, now, 0, 0, 0)
            # At 20 Hz/40 B a partial or blocked send invalidates the cell.
            if sock.send(packet) != len(packet):
                raise RuntimeError('partial diagnostic send; incomplete cell')
            record('send', now, seq=seq, late_ms=(now-due)/1e6, missed=missed,
                   **({'gap_ms': (now-last)/1e6} if last else {}))
            last = now
            due += (missed+1)*period
        ready, _, _ = select.select([sock], [], [], max(0, min(.01, (due-time.monotonic_ns())/1e9)) if due < end else .01)
        if ready:
            data = sock.recv(4096)
            if not data:
                break
            pending += data
            while len(pending) >= FRAME.size:
                data, pending = pending[:FRAME.size], pending[FRAME.size:]
                seq_rx, origin, rx, tx, _ = FRAME.unpack(data)
                now = time.monotonic_ns()
                record('echo', now, seq=seq_rx, rtt_ms=(now-origin)/1e6, processing_ms=(tx-rx)/1e6)
    sock.close()
    emit()


if __name__ == '__main__':
    main()
