#!/usr/bin/env python3
"""Synthetic parked-only ROS 2 probe. No real Quillo interfaces or actuator path."""
import argparse
import json
import os
import pathlib
import re
import stat
import time
from permit_fixture import ClockInterval, Receiver, sign, verified


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('role', choices=['pi','edge'])
    p.add_argument('--session', required=True, help='fresh synthetic hex session ID')
    p.add_argument('--key-file', required=True, type=pathlib.Path)
    p.add_argument('--duration', type=float, default=300)
    p.add_argument('--warmup', type=float, default=10)
    p.add_argument('--qos', choices=['be1','r1','r10'], default='be1')
    p.add_argument('--pause-at', type=float, default=None, help='edge only: relative seconds from process start')
    p.add_argument('--pause-ms', type=int, default=0, help='edge only: suppress synthetic sends')
    args = p.parse_args()
    if os.environ.get('QUILLO_E2_PHYSICALLY_ISOLATED') != '1' or os.environ.get('ROS_DOMAIN_ID') != '188':
        p.error('requires operator-confirmed physical isolation and dedicated lab domain 188')
    if not re.fullmatch('[a-f0-9]{32}', args.session):
        p.error('use fresh synthetic hex ID')
    if args.key_file.is_symlink() or stat.S_IMODE(args.key_file.stat().st_mode) != 0o600:
        p.error('synthetic ephemeral key must be a non-symlink file with mode 0600')
    key = args.key_file.read_bytes()
    if len(key) != 32:
        p.error('use exactly 32 random bytes, never a production key')
    if args.duration <= 0 or args.warmup < 0 or not 0 <= args.pause_ms <= 5000:
        p.error('invalid test duration/pause')
    import rclpy
    from rclpy.qos import QoSProfile, ReliabilityPolicy, DurabilityPolicy, HistoryPolicy
    from std_msgs.msg import String
    rclpy.init(args=[])
    node = rclpy.create_node('e2_' + args.role, namespace='/e2_lab_' + args.session)
    qos = QoSProfile(depth=10 if args.qos=='r10' else 1,
                     history=HistoryPolicy.KEEP_LAST,
                     reliability=ReliabilityPolicy.BEST_EFFORT if args.qos=='be1' else ReliabilityPolicy.RELIABLE,
                     durability=DurabilityPolicy.VOLATILE)
    topics = dict(request='clock_request', reply='clock_reply', probe='synthetic_probe', echo='synthetic_echo')
    pubs = {k: node.create_publisher(String, topics[k], qos) for k in
            (('request','echo') if args.role=='pi' else ('reply','probe'))}
    start = time.monotonic_ns()
    def log(event, **kwargs):
        elapsed = (time.monotonic_ns()-start)/1e9
        print(json.dumps(dict(event=event, t_s=elapsed, warm=elapsed>=args.warmup, **kwargs)), flush=True)
    def send(kind, fields):
        msg = String(data=sign(key, fields))
        pubs[kind].publish(msg)
    def receive(msg, kind):
        f = verified(key, msg.data)
        if f is None or f.get('kind')!=kind or f.get('session')!=args.session:
            log('rejected_packet', kind=kind)
            return None
        return f
    pending = {}
    clock = None
    n = 0
    receiver = Receiver(args.session)
    last_control = None
    last_send = None
    last_probe = -1
    did_retire = False
    def request():
        nonlocal n
        t0=time.monotonic_ns(); n+=1
        pending.clear(); pending[n]=t0
        send('request',dict(kind='request',session=args.session,seq=n,t0=t0))
    def on_request(msg):
        t1=time.monotonic_ns(); f=receive(msg,'request')
        if f is None or type(f.get('seq')) is not int or type(f.get('t0')) is not int: return
        t2=time.monotonic_ns()
        send('reply',dict(kind='reply',session=args.session,seq=f['seq'],t0=f['t0'],t1=t1,t2=t2))
    def on_reply(msg):
        nonlocal clock
        t3=time.monotonic_ns(); f=receive(msg,'reply')
        if f is None or type(f.get('seq')) is not int: return
        t0=pending.pop(f['seq'],None)
        if t0 is None or f.get('t0')!=t0: return
        try:
            clock=ClockInterval(t0,f.get('t1'),f.get('t2'),t3)
            log('clock', rtt_ms=(t3-t0)/1e6,error_ms=(clock.hi-clock.lo)/2e6)
        except ValueError:
            clock=None
            if receiver.deadline is not None:
                receiver.retired=True
            log('clock_invalid')
    def probe():
        nonlocal n,last_send
        t=time.monotonic_ns(); elapsed=(t-start)/1e9
        if args.pause_at is not None and args.pause_at <= elapsed < args.pause_at+args.pause_ms/1000:
            return
        n+=1
        log('send',seq=n,gap_ms=None if last_send is None else (t-last_send)/1e6)
        last_send=t
        send('probe',dict(kind='probe',session=args.session,seq=n,created_ns=t))
    def on_probe(msg):
        nonlocal last_probe
        t=time.monotonic_ns(); f=receive(msg,'probe')
        if f is None: return
        status,age,gap=receiver.observe(f,t,clock)
        log('arrival',seq=f.get('seq'),status=status,age_upper_ms=None if age is None else age/1e6,
            valid_gap_ms=None if gap is None else gap/1e6,retired=receiver.retired)
        if type(f.get('seq')) is int and type(f.get('created_ns')) is int and f['seq']>last_probe:
            last_probe=f['seq']
            send('echo',dict(kind='echo',session=args.session,seq=f['seq'],created_ns=f['created_ns']))
    def on_echo(msg):
        t=time.monotonic_ns(); f=receive(msg,'echo')
        if f is not None and type(f.get('created_ns')) is int and type(f.get('seq')) is int:
            log('echo',seq=f['seq'],rtt_ms=(t-f['created_ns'])/1e6)
    def control():
        nonlocal last_control,did_retire
        t=time.monotonic_ns(); receiver.tick(t)
        log('control_tick',gap_ms=None if last_control is None else (t-last_control)/1e6)
        last_control=t
        if receiver.retired and not did_retire:
            did_retire=True; log('retired')
    if args.role=='pi':
        node.create_subscription(String,topics['reply'],on_reply,qos)
        node.create_subscription(String,topics['probe'],on_probe,qos)
        node.create_timer(.5,request)
        node.create_timer(.01,control)
    else:
        node.create_subscription(String,topics['request'],on_request,qos)
        node.create_subscription(String,topics['echo'],on_echo,qos)
        node.create_timer(.05,probe)
    log('start',role=args.role,qos=args.qos, duration=args.duration,warmup=args.warmup)
    try:
        while rclpy.ok() and time.monotonic_ns()-start < (args.duration+args.warmup)*1e9:
            rclpy.spin_once(node,timeout_sec=.01)
        log('end',retired=receiver.retired if args.role=='pi' else None)
    finally:
        node.destroy_node(); rclpy.try_shutdown()

if __name__=='__main__': main()
