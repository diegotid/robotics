"""Profile 2 semantic adapter for the aligned-clock, synthetic forward fixture.

No physical calibration, sensor hardware, or production time mapping.
Unsupported nonzero count/turn/modality fields are explicitly rejected.
"""
from .contracts import CRAWL, MS
from .model import Evidence, Snapshot
from . import wire as old
from . import serial_protocol as sp

STATE_NAMES = ('DISARMED', 'ARMED_IDLE', 'EXECUTING', 'FAULT_LATCHED', 'UNKNOWN')


def qualified_snapshot(state, ranges, mcu_boot, pi_boot, now):
    sp.validate(sp.STATE,state)
    sp.validate(sp.RANGES,ranges)
    tick, epoch, mode, faults, off, armed, drive, nc, seq, age, left, right, vl, vr, bits, pack, stopped = state
    # The fixture has no odometry nor actual battery/encoder. Only its zero
    # synthetic counts and equal, nonnegative forward numeric samples qualify.
    # A true nonzero count is unsupported, not silently mapped to zero travel.
    valid = (0 <= now-tick < 98*MS and mode in (1,2) and bool(any(epoch))
             and not faults and not off and armed and nc==15 and not stopped
             and bits==7 and pack>0 and left==right==0
             and 0<=vl<=CRAWL and 0<=vr<=CRAWL and vl==vr
             and bool(drive)==(vl>0) and (mode!=1 or not drive)
             and (mode!=2 or seq>0 and age<150))
    # Preserve exact zone identity; a missing/invalid/future zone never
    # substitutes a healthy value from another zone.
    distances=[0.]*4
    stamps=[0]*4
    for i in range(ranges[0]):
        zone, sample, status, distance=ranges[1+i*4:5+i*4]
        if status==1 and 0<=now-sample<298*MS:
            distances[zone]=distance
            stamps[zone]=sample-2*MS
    ev=Evidence(tick-2*MS,tuple(distances),tuple(stamps),wheel_valid=valid)
    # An invalid current snapshot cannot be read as ARMED_IDLE even if it
    # carries an otherwise valid old epoch.
    return Snapshot(mcu_boot,pi_boot,tick,epoch if any(epoch) else None,
                    STATE_NAMES[mode] if valid else 'UNKNOWN',
                    'NONE' if valid else 'SENSOR_UNKNOWN',bool(stopped),ev,tick+98*MS)


def receive_profile2(mcu,packet,stamp,*,clock=None):
    """Apply supported profile fields; sp validates/rejects unsupported ones."""
    sp.validate(packet.kind,packet.values)
    remaining=None
    if packet.kind==sp.REGISTER:
        payload=old.REG.pack(*packet.values[:8])  # other fields strictly validated (fixed subset)
    elif packet.kind==sp.COMMAND:
        goal,challenge,lease,v,w,distance,turn,remaining=packet.values
        payload=old.CMD.pack(goal,challenge,lease,v,w,distance)
    elif packet.kind==sp.INHIBIT:
        payload=old.INH.pack(packet.values[0])
    else:
        raise ValueError('unsupported MCU inbound frame')
    data=old.encode(old.Frame(packet.kind,packet.session,packet.seq,payload))
    # Sample immediately before the semantic decision, after codec work.
    # This still cannot bound a scheduler pause after the sample.
    decision=clock() if clock is not None else stamp
    if decision<stamp:
        mcu.stop("CLOCK_INVALID",decision)
        return False
    return mcu.receive(data,decision,remaining_ms=remaining,profile2=True)


def observe_profile2(pi,state,ranges,mcu_boot,pi_boot,now,seq):
    """Use a fresh telemetry sequence, never a new evidence timestamp."""
    from dataclasses import replace
    if seq<=pi.snapshot_seq:
        return False
    snapshot=replace(qualified_snapshot(state,ranges,mcu_boot,pi_boot,now),seq=seq)
    # Explicit invalid telemetry must not be hidden behind a prior valid sample.
    # An out-of-order packet was already rejected by Session in the gateway.
    if (snapshot.evidence.reason(now) or snapshot.reason!="NONE"
            or (snapshot.state=="EXECUTING" and not pi.grant)):
        if pi.grant or (snapshot.epoch and snapshot.epoch!=pi.retired_epoch) or (pi.snapshot and pi.snapshot.epoch and pi.snapshot.epoch!=pi.retired_epoch):
            pi.stop(snapshot.evidence.reason(now) or "STATUS_UNKNOWN",now,now)
            if snapshot.epoch:
                pi.retired_epoch=snapshot.epoch
        pi.snapshot=None
        pi.snapshot_seq=seq
        # A later absent epoch is not confirmation of a previously unknown stop.
        pi.state=("FAULT_LATCHED" if snapshot.epoch or state[2] in (3,4)
                  or pi.state=="FAULT_LATCHED" or not state[-1] else "DISARMED")
        return False
    return pi.observe(snapshot,now,now)
