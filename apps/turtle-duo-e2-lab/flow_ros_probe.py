#!/usr/bin/env python3
"""Finite F6 ROS probe with buffered application-point traces, not F0 authority.

No Quillo motion types, keys, physical interfaces or E1 guard changes. Timer due
brackets are observations using the installed steady timer API, not hardware
timestamps or proof of the internal RMW queue's contents.
"""
import argparse
import json
import os
import re
import time

from root_cause_probe import stats


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('role', choices=['ping', 'echo'])
    p.add_argument('--session', required=True)
    p.add_argument('--qos', choices=['be1', 'r1', 'r10'], required=True)
    p.add_argument('--pattern', choices=['regular', 'pairs'], default='regular')
    p.add_argument('--duration', type=float, default=8)
    p.add_argument('--warmup', type=float, default=2)
    p.add_argument('--drain', type=float, default=1)
    a = p.parse_args()
    if (os.environ.get('ROS_DOMAIN_ID') != '188'
            or os.environ.get('RMW_IMPLEMENTATION') != 'rmw_zenoh_cpp'
            or os.environ.get('QUILLO_E2_PHYSICALLY_ISOLATED') != '1'
            or not re.fullmatch('[a-f0-9]{32}', a.session)):
        p.error('requires operator-confirmed isolation, lab domain 188, pinned RMW and synthetic session')
    if not (0 < a.duration <= 60 and 0 <= a.warmup <= 10 and 0 <= a.drain <= 3):
        p.error('finite diagnostic bounds required')
    import rclpy
    from rclpy.clock import Clock
    from rclpy.clock_type import ClockType
    from rclpy.context import Context
    from rclpy.executors import SingleThreadedExecutor
    from rclpy.qos import QoSProfile, ReliabilityPolicy, DurabilityPolicy, HistoryPolicy
    from rclpy.signals import SignalHandlerOptions
    from std_msgs.msg import Int64MultiArray
    context = Context()
    rclpy.init(args=[], context=context, signal_handler_options=SignalHandlerOptions.NO)
    node = rclpy.create_node('flow_probe_'+a.role, namespace='/e2_flow_probe_'+a.session,
                            context=context)
    executor = SingleThreadedExecutor(context=context)
    executor.add_node(node)
    qos = QoSProfile(history=HistoryPolicy.KEEP_LAST, depth=10 if a.qos=='r10' else 1,
                     reliability=ReliabilityPolicy.BEST_EFFORT if a.qos=='be1' else ReliabilityPolicy.RELIABLE,
                     durability=DurabilityPolicy.VOLATILE)
    steady = Clock(clock_type=ClockType.STEADY_TIME)
    rows = []
    overflow = 0
    origin = time.monotonic_ns()
    end = origin+int((a.warmup+a.duration)*1e9)
    last = None
    seq = 0
    count = 0
    due = None
    timer = None
    origins = {}
    pub = node.create_publisher(Int64MultiArray, 'pong' if a.role=='echo' else 'ping', qos)

    def record(event, **fields):
        nonlocal overflow
        if len(rows) < 10000:
            rows.append(dict(event=event, **fields))
        else:
            overflow += 1

    def send():
        nonlocal seq, last
        if time.monotonic_ns() >= end:
            return
        for _ in range(2 if a.pattern=='pairs' else 1):
            stamp = time.monotonic_ns()
            seq += 1
            origins[seq] = stamp
            msg = Int64MultiArray(data=[seq, stamp, 0, 0, 0])
            before = time.monotonic_ns()
            pub.publish(msg)
            returned = time.monotonic_ns()
            record('send', seq=seq, callback_ns=stamp, created_ns=stamp,
                   publish_entry_ns=before, publish_return_ns=returned,
                   observed_due_bracket_ns=due,
                   measured=stamp>=origin+a.warmup*1e9,
                   gap_ms=None if last is None else (stamp-last)/1e6)
            last = stamp

    def receive(msg):
        nonlocal last, count
        stamp = time.monotonic_ns()
        data = list(msg.data)
        if len(data) != 5:
            record('invalid_frame', callback_ns=stamp)
            return
        if a.role=='echo':
            count += 1
            gap = 0 if last is None else stamp-last
            data[2], data[3] = count, gap
            before = time.monotonic_ns()
            data[4] = before-stamp
            pub.publish(Int64MultiArray(data=data))
            returned = time.monotonic_ns()
            record('receive', seq=data[0], callback_ns=stamp,
                   publish_entry_ns=before, publish_return_ns=returned,
                   gap_ms=None if last is None else gap/1e6)
            last = stamp
        else:
            if origins.get(data[0]) != data[1]:
                record('invalid_echo', seq=data[0], callback_ns=stamp)
                return
            record('echo', seq=data[0], created_ns=data[1], callback_ns=stamp,
                   rtt_ms=(stamp-data[1])/1e6, peer_count=data[2],
                   peer_gap_ms=data[3]/1e6, peer_gap_ns=data[3], peer_pre_publish_ms=data[4]/1e6)

    node.create_subscription(Int64MultiArray, 'ping' if a.role=='echo' else 'pong', receive, qos)
    if a.role=='ping':
        timer = node.create_timer(.1 if a.pattern=='pairs' else .05, send, clock=steady)
    print(json.dumps(dict(event='ready', role=a.role, qos=a.qos, pattern=a.pattern)), flush=True)
    try:
        while context.ok() and time.monotonic_ns() < end+int(a.drain*1e9):
            if timer is not None:
                # The internal API samples time between these two steady reads.
                # This is an observed bracket, not an asserted executor-ready time.
                before = steady.now().nanoseconds
                remaining = timer.time_until_next_call()
                after = steady.now().nanoseconds
                due = None if remaining is None else [before+remaining, after+remaining]
            executor.spin_once(timeout_sec=.001)
    finally:
        # A single owner, no rclpy-installed SIGINT shutdown handler or duplicate
        # shutdown call. Historical probe source and its errors remain untouched.
        executor.remove_node(node)
        executor_stopped = executor.shutdown(timeout_sec=2)
        node.destroy_node()
        if context.ok():
            context.shutdown()
        if executor_stopped is False:
            raise RuntimeError('executor did not quiesce; incomplete diagnostic')
    for row in rows:
        print(json.dumps(row))
    sends = [r for r in rows if r['event']=='send' and r['measured']]
    ids = {r['seq'] for r in sends}
    echoes = {r['seq']:r for r in rows if r['event']=='echo' and r['seq'] in ids}
    print(json.dumps(dict(event='summary', role=a.role, qos=a.qos, pattern=a.pattern,
                          measured_s=a.duration, warmup_s=a.warmup, observer_records_lost=overflow,
                          measured_sends=len(ids), measured_echoes=len(echoes),
                          rtt_ms=stats([r['rtt_ms'] for r in echoes.values()]),
                          publish_ms=stats([(r['publish_return_ns']-r['publish_entry_ns'])/1e6
                                            for r in sends]),
                          source_gap_ms=stats([r['gap_ms'] for r in sends if r['gap_ms'] is not None]),
                          clean_context_shutdown=True)), flush=True)
    if overflow:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
