"""Bounded observational launcher for unchanged v10; never an authority input.

CPython monitoring reads existing executor locals. No extra wait, readiness
query, take, spin, subscription, timer or callback wrapper is installed.
Readiness describes the original subscription, never a particular sequence.
"""
import argparse
import hashlib
import inspect
import json
import os
from pathlib import Path
import sys
import time
import types

EXECUTOR_SHA256 = 'c0c62cf17fa30fd62330e04bcb6bf8d8e032c202bc87f5a2c09ffbfe696ed429'
RUNTIME_SHA256 = {
    'flow_authority.py': '0ee89bdd643097f1d5ad4ae58c8cdbff4b4ac6386fd22d7d54c1a594b0253f03',
    'flow_authority_edge.py': '0d91951e1e0ea1de6ea77270a05a40477fc8d9fd53093f64bfad1033448ad517',
}
CAPACITY = 20000
TOOL_ID = 4


def nested(code, qualname):
    if code.co_qualname == qualname:
        return code
    for item in code.co_consts:
        if isinstance(item, types.CodeType):
            found = nested(item, qualname)
            if found is not None:
                return found
    return None


class Observer:
    def __init__(self, side, capacity=CAPACITY):
        self.side = side
        self.capacity = capacity
        self.rows = []
        self.lost = self.errors = self.calls = self.work_ns = self.max_work_ns = 0
        self.sub = self.pointer = None
        self.snapshot = self.dispatch = 0
        self.latest_ready = None
        self.codes = {}
        self.monitoring = False

    def add(self, event, at, **values):
        if len(self.rows) < self.capacity:
            self.rows.append(dict(event=event, at_ns=at, **values))
        else:
            self.lost += 1

    def record(self, kind, frame, stamp, result=None):
        # Explicit scalar allowlist: never serialize frames, credentials,
        # addresses, message payloads, object identities or authenticated IDs.
        local = frame.f_locals
        if kind == 'subscription_return':
            if result.topic_name.endswith('/motion/permit'):
                if self.sub is not None:
                    raise ValueError('multiple permit subscriptions')
                self.sub = result
                self.pointer = result.handle.pointer
                self.add('subscription_registered', stamp)
        elif kind == 'ready':
            self.snapshot += 1
            ready = self.pointer in local['subs_ready'] if self.pointer is not None else False
            included = any(x is self.sub.handle for x in local['sub_handles']) if self.sub else False
            self.latest_ready = self.snapshot if ready else None
            self.add('subscription_ready_snapshot', stamp, snapshot=self.snapshot,
                     included=included, ready=ready)
        elif kind == 'selection_return':
            if result[1] is self.sub and self.sub is not None:
                self.dispatch += 1
                self.add('handler_selected', stamp, dispatch=self.dispatch,
                         snapshot=self.latest_ready)
        elif kind in ('take_start', 'take_return'):
            if local['sub'] is self.sub and self.sub is not None:
                values = dict(dispatch=self.dispatch)
                if kind == 'take_return':
                    msg_info = local.get('msg_info')
                    values.update(sample_returned=result is not None,
                                  seq=int(msg_info[0].envelope.seq) if msg_info else None)
                self.add(kind, stamp, **values)
        elif kind in ('receiver_start', 'receiver_return'):
            self.add(kind, stamp, dispatch=self.dispatch, seq=int(local['msg'].envelope.seq))
        elif kind == 'sender_start':
            self.add(kind, stamp, seq=int(local['seq'])+1,
                     expected_release_ns=local['expected_release'])
        elif kind in ('publish_start', 'publish_return'):
            if local['self'].topic_name.endswith('/motion/permit'):
                self.add(kind, stamp, seq=int(local['msg'].envelope.seq))

    def _invoke(self, kind, frame, result=None):
        started = time.monotonic_ns()
        try:
            self.record(kind, frame, started, result)
        except Exception:
            # Observer failure cannot change an authority decision. It makes
            # the diagnostic INCOMPLETE, counted even if its buffer is full.
            self.errors += 1
        finally:
            work = time.monotonic_ns()-started
            self.calls += 1
            self.work_ns += work
            self.max_work_ns = max(self.max_work_ns, work)

    def start_event(self, code, offset):
        self._invoke(self.codes[code][0], sys._getframe(1))

    def return_event(self, code, offset, result):
        self._invoke(self.codes[code][1], sys._getframe(1), result)

    def line_event(self, code, line):
        if line != self.ready_line:
            return sys.monitoring.DISABLE
        self._invoke('ready', sys._getframe(1))

    def install(self, authority, edge):
        from rclpy.executors import Executor
        from rclpy.node import Node
        from rclpy.publisher import Publisher
        if sys.version_info[:2] != (3, 12):
            raise RuntimeError('observer requires pinned CPython 3.12')
        if hashlib.sha256(Path(inspect.getsourcefile(Executor)).read_bytes()).hexdigest() != EXECUTOR_SHA256:
            raise RuntimeError('executor source differs from inspected API')
        monitor = sys.monitoring
        monitor.use_tool_id(TOOL_ID, 'quillo-e2-readiness')
        self.monitoring = True
        monitor.register_callback(TOOL_ID, monitor.events.PY_START, self.start_event)
        monitor.register_callback(TOOL_ID, monitor.events.PY_RETURN, self.return_event)
        monitor.register_callback(TOOL_ID, monitor.events.LINE, self.line_event)
        if self.side == 'pi':
            self.codes = {
                Node.create_subscription.__code__: (None, 'subscription_return'),
                Executor.wait_for_ready_callbacks.__code__: (None, 'selection_return'),
                Executor._take_subscription.__code__: ('take_start', 'take_return'),
                nested(authority.gate.__code__, 'gate.<locals>.permit'): ('receiver_start', 'receiver_return'),
            }
            code = Executor._wait_for_ready_callbacks.__code__
            lines, start = inspect.getsourcelines(Executor._wait_for_ready_callbacks)
            matches = [start+i for i, line in enumerate(lines)
                       if "guards_ready = wait_set.get_ready_entities('guard_condition')" in line]
            if len(matches) != 1:
                raise RuntimeError('readiness observation site unavailable')
            self.ready_line = matches[0]
            self.line_code = code
            monitor.set_local_events(TOOL_ID, code, monitor.events.LINE)
        else:
            self.codes = {
                nested(edge.run.__code__, 'run.<locals>.send'): ('sender_start', None),
                Publisher.publish.__code__: ('publish_start', 'publish_return'),
            }
        for code, (begin, end) in self.codes.items():
            if code is None:
                raise RuntimeError('observation code unavailable')
            monitor.set_local_events(TOOL_ID, code,
                                     (monitor.events.PY_START if begin else 0) |
                                     (monitor.events.PY_RETURN if end else 0))

    def close(self):
        if self.monitoring:
            for code in list(self.codes)+([self.line_code] if hasattr(self, 'line_code') else []):
                sys.monitoring.set_local_events(TOOL_ID, code, 0)
            sys.monitoring.free_tool_id(TOOL_ID)
            self.monitoring = False

    def finish(self):
        self.close()
        for row in self.rows:
            os.write(1, (json.dumps(dict(role='readiness_'+self.side, **row))+'\n').encode())
        os.write(1, (json.dumps(dict(event='readiness_observer_end', side=self.side,
                              records=len(self.rows), capacity=self.capacity,
                              overflow=self.lost, errors=self.errors,
                              hook_calls=self.calls, hook_work_ns=self.work_ns,
                              max_hook_work_ns=self.max_work_ns,
                              at_ns=time.monotonic_ns()))+'\n').encode())


def observed_gate(*args):
    import flow_authority as authority
    import flow_authority_edge as edge
    observer = Observer('pi')
    # The unchanged function is retained separately by the launcher before fork.
    authority.gate = ORIGINAL_GATE
    try:
        observer.install(authority, edge)
        return ORIGINAL_GATE(*args)
    finally:
        observer.finish()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--side', choices=('pi', 'edge'), required=True)
    args, remainder = parser.parse_known_args()
    for filename, expected in RUNTIME_SHA256.items():
        if hashlib.sha256(Path(__file__).with_name(filename).read_bytes()).hexdigest() != expected:
            raise RuntimeError('v10 source mismatch')
    import flow_authority as authority
    import flow_authority_edge as edge
    sys.argv = [sys.argv[0]]+remainder
    if args.side == 'pi':
        global ORIGINAL_GATE
        ORIGINAL_GATE = authority.gate
        authority.gate = observed_gate
        authority.main()
    else:
        observer = Observer('edge')
        try:
            observer.install(authority, edge)
            edge.main()
        finally:
            observer.finish()


if __name__ == '__main__':
    main()
