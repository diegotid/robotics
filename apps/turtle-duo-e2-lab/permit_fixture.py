#!/usr/bin/env python3
"""Non-motion E2 transport surrogate: synthetic HMAC + conservative clock interval.

No Quillo motion message, actuator command, hardware API, serial or ARM path.
Not the E1 wire profile; do not install as an authority service.
"""
import hashlib
import hmac
import json

TTL = 250_000_000
SILENCE = 150_000_000
MAP_MAX_AGE = 1_000_000_000
MAX_ERROR = 50_000_000
# Experimental combined relative drift allowance, not qualified oscillator bound.
DRIFT_PPM = 100


def sign(key, fields):
    body = json.dumps(fields, sort_keys=True, separators=(',', ':'), allow_nan=False)
    tag = hmac.new(key, body.encode(), hashlib.sha256).hexdigest()
    return json.dumps([body, tag], separators=(',', ':'))


def verified(key, packet):
    if not isinstance(packet, str) or len(packet) > 4096:
        return None
    try:
        pair = json.loads(packet)
        if not isinstance(pair, list) or len(pair) != 2 or not all(isinstance(s, str) for s in pair):
            return None
        body, tag = pair
        if not hmac.compare_digest(hmac.new(key, body.encode(), hashlib.sha256).hexdigest(), tag):
            return None
        fields = json.loads(body)
        return fields if isinstance(fields, dict) else None
    except (ValueError, TypeError, UnicodeError):
        return None


class ClockInterval:
    def __init__(self, t0, t1, t2, t3):
        if not all(type(t) is int and t >= 0 for t in (t0,t1,t2,t3)) or t3 < t0 or t2 < t1:
            raise ValueError('invalid timestamps')
        self.lo, self.hi, self.received = t0-t1, t3-t2, t3
        if self.hi < self.lo or self.hi-self.lo > 2*MAX_ERROR:
            raise ValueError('uncertain mapping')

    def bounds(self, edge_created, now):
        if type(edge_created) is not int or type(now) is not int or edge_created < 0:
            raise ValueError('invalid timestamp')
        elapsed = now-self.received
        if not 0 <= elapsed < MAP_MAX_AGE:
            raise ValueError('expired mapping')
        # Expand for mapping sample age AND original envelope horizon.
        drift = ((elapsed+TTL)*DRIFT_PPM + 999_999)//1_000_000
        lo, hi = self.lo-drift, self.hi+drift
        if hi-lo > 2*MAX_ERROR:
            raise ValueError('uncertain mapping')
        return now-edge_created-hi, now-edge_created-lo


class Receiver:
    """Measure fresh arrivals even after retire; never mark active again.

    A new fixture process/session, explicitly created by operator, is required
    for a new positive control. This is diagnostic, not authorization.
    """
    def __init__(self, session):
        self.session = session
        self.last_seq = -1
        self.last_valid = None
        self.deadline = None
        self.retired = False

    def tick(self, now):
        if self.deadline is not None and now >= self.deadline:
            self.retired = True

    def observe(self, fields, now, clock):
        self.tick(now)
        if not isinstance(fields, dict) or set(fields) != {'kind','session','seq','created_ns'}:
            return 'schema', None, None
        if fields['kind'] != 'probe' or fields['session'] != self.session:
            return 'context', None, None
        seq = fields['seq']
        if type(seq) is not int or not 0 <= seq < 2**64 or seq <= self.last_seq:
            return 'sequence', None, None
        try:
            low, high = clock.bounds(fields['created_ns'], now)
        except (ValueError, AttributeError):
            return 'clock', None, None
        if high < 0 or high >= TTL:
            return 'age', high, None
        gap = None if self.last_valid is None else now-self.last_valid
        self.last_seq, self.last_valid = seq, now
        if not self.retired:
            self.deadline = min(now+SILENCE, now+TTL-max(0, high))
            # Mapping is a required input for this fixture. It does not extend
            # an already accepted original envelope on subsequent remapping.
            self.deadline = min(self.deadline, clock.received+MAP_MAX_AGE)
        return 'valid', high, gap
