"""E1 OS-process fault rig. Fresh Linux PTYs only; never opens a supplied device.

Five processes: synthetic edge, Pi gate, private serial gateway, fake MCU and
independent virtual latch/watchdog. Reuses the original Pi/MCU safety machines.
All times are steady clocks; only the fixture knows the synthetic edge offset.
The numeric audit is not motion, braking, electrical or real-time qualification.
"""
import errno
import gc
import itertools
import json
import multiprocessing as mp
import platform
import os
from pathlib import Path
import signal
import select
import socket
import struct
import tempfile
import time
from types import SimpleNamespace

from lab.contracts import Context, Grant, Permit, Primitive, MS, uid
from lab.model import FakePhysical, FakeMCU, MockPi, Evidence
from lab.serial_adapter import observe_profile2, receive_profile2
from lab.security import CredentialStore, Pair, ClockPacket
from lab.timing import dispatch_deadline, dispatch_decision, gateway_write_deadline
from lab import wire as old
from lab import serial_protocol as sp
from private_transport import PrivateListener, VirtualSerial, LatestCommand, send_latest, receive_latest
from ros_roundtrip import guard
from atomic_fixture import AtomicCell, AtomicEvent, AtomicPage

REASONS=('NONE','COMPLETE','CANCELLED','PHYSICAL_OFF','BUMPER','DRIVER_FAULT','POWER_FAULT','WATCHDOG','GREEN_STOP','STALE_PERMIT','LINK_LOSS','CLOCK_INVALID','SERIAL_LOSS','PROTOCOL_INVALID','WRONG_CONTEXT','REPLAY','SENSOR_UNKNOWN','OBSTACLE','NO_PROGRESS','OVERSPEED','GOAL_LIMIT','RESOURCE_PRESSURE','REQUIRED_PHONE_LOST','INFERENCE_UNAVAILABLE','NOT_ARMED','UNAUTHORIZED','INTERNAL_ERROR','STATUS_UNKNOWN')
OFFSET = 603*MS
G = struct.Struct('<QQ16s32s')
P = struct.Struct('<QQH16s32s')
CLOCK = struct.Struct('<16sQQQ32s')
STATE_NAMES = ('DISARMED', 'ARMED_IDLE', 'EXECUTING', 'FAULT_LATCHED', 'UNKNOWN')


def debug(role,event,**values):
    if os.environ.get('E1_DEBUG')=='1':
        print(json.dumps({'diagnostic':role,'event':event,'time_ns':now(),**values}),flush=True)


def now():
    return time.monotonic_ns()


class Trace:
    """Bounded single-writer diagnostics; no printing or filesystem IO in loops.

    Wall minus thread CPU includes descheduling and blocking, not just vCPU
    scheduling. Never use these diagnostic clocks to renew a safety deadline.
    """
    N = 128
    EVENTS = ('loop', 'challenge', 'map', 'ack', 'send', 'skip', 'hello', 'cut', 'gc_start', 'gc_stop', 'defer', 'enqueue', 'permit_accept', 'permit_reject', 'inject', 'lease_due', 'clock_request', 'clock_drop', 'authority_bound', 'dispatch_bound', 'trust_failure', 'retire', 'clock_reply', 'clock_reject', 'inhibit_applied', 'parked_reject')

    def __init__(self, shared, role):
        self.data = shared['trace_' + role]
        self.last = now()
        self.cpu = time.thread_time_ns()
        gc.callbacks.append(self.collection)

    def collection(self, phase, info):
        self.event("gc_start" if phase=="start" else "gc_stop",info["generation"])

    def loop(self):
        stamp, cpu = now(), time.thread_time_ns()
        gap, used = stamp-self.last, cpu-self.cpu
        if gap > self.data[1]:
            self.data[1:5] = (gap, used, stamp, max(0, gap-used))
            if gap >= 5*MS:
                # Kernel accounting is cumulative at this maximum, not a
                # measurement of host/vCPU steal or proof of its cause.
                self.data[5:8] = tuple(map(int,Path('/proc/self/schedstat').read_text().split()))
        self.last, self.cpu = stamp, cpu

    def event(self, kind, a=0, b=0, c=0):
        index = self.data[0]
        offset = 8 + (index % self.N)*5
        self.data[offset:offset+5] = (now(), self.EVENTS.index(kind), a, b, c)
        self.data[0] = index+1

    @classmethod
    def records(cls, shared, fault, repeat):
        records=[]
        for role in ('watchdog','mcu','gateway','gate','edge'):
            data=shared['trace_'+role];count=data[0]
            records.append({'test':'process_timing','fault':fault,'repeat':repeat,
                'role':role,'event_names':cls.EVENTS,
                'events':[list(data[8+(i%cls.N)*5:13+(i%cls.N)*5])
                          for i in range(max(0,count-cls.N),count)]})
        return records

    @classmethod
    def report(cls, shared, fault, repeat, failed):
        for role in ('watchdog','mcu','gateway','gate','edge'):
            data = shared['trace_'+role]
            if role=='watchdog' and shared['native_gap'].value:
                data[1:5]=(shared['native_gap'].value,shared['native_cpu'].value,
                           shared['native_gap_at'].value,
                           max(0,shared['native_gap'].value-shared['native_cpu'].value))
            report = {'test':'process_timing', 'fault':fault, 'repeat':repeat,
                      'role':role, 'max_loop_gap_ms':data[1]/MS,
                      'cpu_in_gap_ms':data[2]/MS, 'gap_at_ns':data[3],
                      'non_cpu_gap_ms':data[4]/MS,
                      'schedstat_at_max_gap':list(data[5:8])}
            if failed or fault in ('clock_loss','clock_step'):
                count=data[0]
                report['events']=[list(data[8+(i%cls.N)*5:13+(i%cls.N)*5])
                                  for i in range(max(0,count-cls.N),count)]
                report['event_names']=cls.EVENTS
            print(json.dumps(report),flush=True)


class Physical(FakePhysical):
    """Shared virtual latch; MCU suspension cannot freeze the independent watchdog."""
    def __init__(self, shared):
        self.shared = shared
        self.held = False

    @property
    def reason(self):return REASONS[self.shared['reason'].value]
    @reason.setter
    def reason(self,value):self.shared['reason'].value=REASONS.index(value)

    @property
    def epoch(self):
        # Epoch bytes are published once before the release of the active flag.
        # Only the local fixture arms; every other writer can only clear it.
        if not self.shared['active'].value:
            return None
        value = bytes(self.shared['epoch'])
        return value if self.shared['active'].value else None

    @epoch.setter
    def epoch(self, value):
        if value is None:
            if self.shared['active'].compare_exchange(1, 0):
                # Actual edge, conservatively timestamped after the atomic clear.
                self.shared['cutoff'].value = now()
        else:
            if self.shared['cutoff'].value:
                raise AssertionError('fixture arm epoch is permanently retired')
            self.shared['epoch'][:] = value
            self.shared['active'].value = 1

    def arm_switch(self, pressed, stamp, ready):
        # Publish a valid heartbeat before releasing the newly active latch.
        # The unchanged base implementation writes the same original deadline.
        if pressed and not self.held and ready and not self.off and self.healthy and self.epoch is None:
            self.watchdog_deadline=stamp+150*MS
        return super().arm_switch(pressed,stamp,ready)

    @property
    def off(self): return bool(self.shared['off'].value)
    @off.setter
    def off(self, value): self.shared['off'].value = value
    @property
    def healthy(self): return bool(self.shared['healthy'].value)
    @healthy.setter
    def healthy(self, value): self.shared['healthy'].value = value
    @property
    def watchdog_deadline(self): return self.shared['watchdog'].value
    @watchdog_deadline.setter
    def watchdog_deadline(self, value): self.shared['watchdog'].value = value


def context(cfg, epoch):
    return Context(cfg['pi_boot'],cfg['mcu_boot'],cfg['edge_boot'],epoch,
                   cfg['grant_id'],cfg['goal_id'],cfg['session'])


def connect(path, stop):
    while not stop.is_set():
        peer = socket.socket(socket.AF_UNIX,socket.SOCK_SEQPACKET)
        try:
            peer.connect(str(path)); peer.setblocking(False)
            return peer
        except (FileNotFoundError,ConnectionRefusedError):
            peer.close(); time.sleep(.002)
    return None


def read_serial(fd, parser):
    try:
        data = os.read(fd,4096)
    except BlockingIOError:
        return []
    except OSError as error:
        if error.errno == errno.EIO:
            return []
        raise
    return parser.feed(data,now())


def write_raw_serial(fd, data):
    try:
        count = os.write(fd,data)
    except BlockingIOError as error:
        raise BufferError('serial backpressure') from error
    if count != len(data):
        raise BufferError('serial partial write; parser must timeout')


def write_serial(fd, packet):
    write_raw_serial(fd, sp.encode(packet))


def watchdog_worker(cfg, shared, start, stop, serial):
    serial.close();start.wait()
    page=shared['atomic_page']
    os.set_inheritable(page.fd,True)
    names=('active','off','healthy','watchdog','command','effective','positive',
           'last_positive','cutoff','reason','watchdog_target','watchdog_wakeup',
           'native_gap','native_cpu','native_gap_at','stop')
    args=['/tmp/quillo_watchdog',str(page.fd)]
    args += [str((stop if name=='stop' else shared[name]).offset) for name in names]
    os.execv(args[0],args)  # No Python interpreter, semaphore or IO on the watchdog loop.


class ProcessMCU(FakeMCU):
    """Opt-in shorter single-use challenge window; never refreshes a lease.

    A missed 20 ms operating window must not leave the same unusable challenge
    outstanding for 150 ms while an 80 ms lease expires. Retire that identity,
    then issue a different counter. Old packets fail; the original goal, permit,
    heartbeat, minimum command interval and lease expiry remain authoritative.
    """
    CHALLENGE_LIFETIME = 20*MS

    def expire_challenge(self, stamp):
        if self.challenge and stamp-self.challenge[1] >= self.CHALLENGE_LIFETIME:
            self.challenge = None

    def issue_challenge(self, stamp):
        self.expire_challenge(stamp)
        return super().issue_challenge(stamp)

    def receive(self, data, stamp, **kwargs):
        self.expire_challenge(stamp)
        return super().receive(data,stamp,**kwargs)


def mcu_worker(cfg, shared, start, stop, serial, control):
    os.close(serial.slave); start.wait()
    hw=Physical(shared)
    mcu=ProcessMCU(hw); mcu.boot=cfg['mcu_boot']
    parser=sp.StreamParser(); session=sp.Session((sp.REGISTER,sp.COMMAND,sp.INHIBIT))
    seq=0; last_state=0; last_range=0; sent_challenge=0; last_challenge=0;last_accept=0
    def emit(kind,values):
        nonlocal seq
        seq+=1
        write_serial(serial.master,sp.Packet(kind,cfg['serial_session'],seq,tuple(values)))
    observer=Trace(shared,"mcu")
    try:
        while not stop.is_set():
            observer.loop()
            stamp=now()
            mcu.evidence=Evidence(stamp,beam_stamps=(stamp,)*4)
            due=mcu.lease if mcu.goal and stamp>=mcu.lease else None
            mcu.tick(stamp)
            if due is not None:
                observer.event('lease_due',due,stamp,shared['cutoff'].value)
            shared['mcu_reason'].value=REASONS.index(mcu.reason)
            parser.tick(stamp)
            errors_before=parser.errors
            packets=read_serial(serial.master,parser)
            if parser.errors>errors_before and shared['fault'].value==2:
                shared['fault_effect'].set()
            for packet in packets:
                stamp=now()
                if packet.kind==sp.HELLO:
                    observer.event('hello', int(bool(hw.epoch)))
                    session.establish(packet,cfg['pi_boot'],cfg['mcu_boot'],cfg['nonce'])
                    if packet.session!=cfg['serial_session']: raise ValueError('unexpected serial session')
                    mcu.handshake(cfg['pi_boot'],packet.session,stamp)
                    mcu.seq=packet.seq
                    emit(sp.HELLO_ACK,packet.values)
                    shared['handshake'].set()
                    continue
                try:
                    session.accept(packet)
                except ValueError:
                    if shared['fault'].value==4:
                        shared['fault_effect'].set()
                    continue  # Never renew on replay, wrong direction or context.
                kind=packet.kind
                debug('mcu','receive',kind=kind)
                live_inhibit=(kind==sp.INHIBIT and mcu.output>0 and bool(hw.epoch))
                accepted=receive_profile2(mcu,packet,stamp,clock=now)
                stamp=now()
                if accepted and kind in (sp.REGISTER,sp.COMMAND):last_accept=mcu.last_command_tick
                if kind==sp.INHIBIT:
                    observer.event('inhibit_applied',packet.seq,int(accepted and live_inhibit),shared['cutoff'].value)
                observer.event('ack',packet.seq,int(accepted),mcu.lease)
                debug('mcu','ack',accepted=accepted,state=mcu.state,reason=mcu.reason,lease_left_ms=(mcu.lease-stamp)/MS)
                emit(sp.ACK,(packet.seq,int(accepted),0 if accepted else 13,mcu.lease))
                if not accepted:
                    emit(sp.FAULT,(stamp,13,1))
            if control.poll():
                command=control.recv()
                if command=='LOCAL_ARM_ONCE':
                    hw.set_off(False)
                    mcu.local_arm(False,stamp)
                    mcu.local_arm(True,stamp)
                    if not hw.epoch: raise AssertionError('local fixture could not arm')
                    shared['armed'].set()
                else: raise ValueError('no remote arm API')
            if session.session:
                challenge=mcu.issue_challenge(stamp) if stamp-last_accept>=45*MS else None
                if challenge and challenge!=sent_challenge:
                    observer.event('challenge',challenge,stamp,last_accept)
                    emit(sp.CHALLENGE,(challenge,mcu.challenge[1],mcu.challenge[1]+mcu.CHALLENGE_LIFETIME))
                    sent_challenge=challenge;last_challenge=stamp
                    last_state=0;last_range=0  # Fresh evidence accompanies a new challenge.
                if stamp-last_state>=50*MS:
                    bits=7
                    values=(stamp,hw.epoch or bytes(16),STATE_NAMES.index(mcu.state),
                            0 if mcu.state in ("ARMED_IDLE","EXECUTING") else int(mcu.state=="FAULT_LATCHED"),
                            int(hw.off),int(bool(hw.epoch)),int(mcu.output>0),15,mcu.seq,
                            min(65535,(stamp-mcu.last_command_tick)//MS) if mcu.last_command_tick else 65535,
                            0,0,mcu.v,mcu.v,bits,4.8,int(mcu.output==0 and hw.epoch is None))
                    emit(sp.STATE,values); last_state=stamp
                if stamp-last_range>=50*MS:
                    emit(sp.RANGES,(4,*sum(([i,stamp,1,1.] for i in range(4)),[])))
                    last_range=stamp
            shared['command'].value=mcu.v
            select.select([serial.master,control],[],[],.001)
    finally:
        mcu.stop('INTERNAL_ERROR',now()); shared['command'].value=0
        os.close(serial.master)


def gateway_worker(cfg, shared, start, stop, serial):
    os.close(serial.master); start.wait()
    listener=PrivateListener(cfg['root'],'serial.sock',shared['gate_pid'].value,os.getuid())
    parser=sp.StreamParser(); rx=sp.Session((sp.STATE,sp.RANGES,sp.EVENT,sp.CHALLENGE,sp.ACK,sp.FAULT))
    seq=1; last_hello=0; peer=None; slot=None; pending=None; retired=False
    def inhibit():
        nonlocal seq
        seq+=1
        write_serial(serial.slave,sp.Packet(sp.INHIBIT,cfg['serial_session'],seq,(13,)))
    observer=Trace(shared,"gateway")
    try:
        while not stop.is_set():
            observer.loop()
            stamp=now()
            if peer is None:
                try: peer=listener.accept()
                except BlockingIOError: pass
            if rx.session is None and not last_hello:
                write_serial(serial.slave,sp.Packet(sp.HELLO,cfg['serial_session'],1,
                    (cfg['pi_boot'],cfg['mcu_boot'],cfg['nonce'],sp.REVISION,sp.CAPS)))
                last_hello=stamp
            parser.tick(stamp)
            for packet in read_serial(serial.slave,parser):
                if packet.kind==sp.HELLO_ACK:
                    rx.establish(packet,cfg['pi_boot'],cfg['mcu_boot'],cfg['nonce'])
                    shared['gateway_ready'].set()
                else:
                    try: rx.accept(packet)
                    except ValueError: continue
                    if peer:
                        send_latest(peer,sp.encode(packet))
            if pending is not None and stamp>=LatestCommand.HEADER.unpack_from(pending)[-1]:
                if shared['fault'].value==3:shared['fault_effect'].set()
                raise ValueError('delayed IPC command expired before serial write')
            if peer:
                incoming=receive_latest(peer)
                stamp=now()
                if incoming is not None:
                    if slot is None and Physical(shared).epoch:
                        slot=LatestCommand(cfg['pi_boot'],cfg['serial_session'],context(cfg,Physical(shared).epoch))
                    if incoming==b'INHIBIT':
                        retired=True;pending=None
                        if slot: slot.put(incoming,stamp)
                        inhibit()
                        pending=None
                    elif retired:
                        raise ValueError("private command after inhibit")
                    elif slot is not None and rx.session:
                        slot.put(incoming,stamp)
                        candidate=slot.take(stamp)
                        if pending is None or shared['fault'].value!=3:
                            pending=candidate
                        if shared['fault'].value==3:  # Delay beyond the immutable origin deadline.
                            shared['fault_seen'].set()
                        elif pending:
                            raw=pending[LatestCommand.HEADER.size:]
                            packet=sp.decode(raw)
                            seq=max(seq,packet.seq)
                            if now()>=LatestCommand.HEADER.unpack_from(pending)[-1]:
                                raise ValueError('expired at serial write')
                            if shared['fault'].value==1:  # Virtual serial loss.
                                shared['fault_seen'].set()
                            elif shared['fault'].value==2:
                                data=bytearray(raw); data[-3]^=64
                                write_raw_serial(serial.slave,data); shared['fault_seen'].set()
                            elif shared['fault'].value==4:
                                write_raw_serial(serial.slave,raw)
                                if now()>=LatestCommand.HEADER.unpack_from(pending)[-1]:
                                    raise ValueError('expired duplicate at serial write')
                                write_raw_serial(serial.slave,raw)
                                shared['fault_seen'].set()
                            else:
                                # Recheck the original deadline immediately before the write.
                                if now()>=LatestCommand.HEADER.unpack_from(pending)[-1]:
                                    raise ValueError('expired at serial write')
                                write_raw_serial(serial.slave,raw)
                            pending=None
            select.select([serial.slave,peer if peer else listener.socket],[],[],.001)
    except (ConnectionError,ValueError,BufferError,OSError) as error:
        print(json.dumps({'test':'process_diagnostic','role':'gateway','error':type(error).__name__,'detail':str(error)}),flush=True)
        shared['gateway_fault'].set()
        try:inhibit()
        except (OSError,ValueError,BufferError):pass  # Lost virtual MCU: stop remains unconfirmed; watchdog is independent.
        while not stop.is_set(): time.sleep(.005)
    finally:
        try: inhibit()
        except (OSError,ValueError,BufferError): pass
        listener.close();os.close(serial.slave)


class ProcessWire:
    def __init__(self,cfg,shared,peer):
        self.cfg,self.shared,self.peer=cfg,shared,peer
        self._writer=object()
        self.pending={}
        self.pending_limits={}
        self.last_ack_generation=-1
        self.challenge_deadline=0
        self.queued_generation=None
        self.last_dispatch=None
        self.trace=None
        self.c=None
        self.pi=None
        self.mcu=SimpleNamespace(boot=cfg['mcu_boot'],stop_confirmable=False,v=0.,hw=Physical(shared))

    def acknowledge(self, reference, accepted, deadline, stamp):
        pending=self.pending.pop(reference,None)
        limit=self.pending_limits.pop(reference,None)
        if not pending or not self.pi.grant or self.pi.grant.context!=self.c:
            return False
        kind,values,sent=pending
        if not accepted or limit is None or not stamp < deadline <= limit or stamp >= limit:
            self.pi.stop('SERIAL_LOSS',stamp,stamp)
            return False
        if sent<=self.last_ack_generation:
            return False
        self.last_ack_generation=sent
        self.pi.registered=True
        self.pi.last_cmd_time=sent
        if kind==sp.COMMAND:self.pi.last_cmd_v=values[3]
        return True

    def transmit(self,writer,data,mcu_now,*,authority_deadline=None):
        if writer is not self._writer: return False
        frame=old.decode(data)
        if frame.kind==old.INHIBIT:
            self.pending.clear();self.pending_limits.clear();self.queued_generation=None
            send_latest(self.peer,b'INHIBIT')
            return False  # An async write is never fabricated as stop confirmation.
        if not self.c or not self.pi or not self.pi.grant: return False
        if authority_deadline is None:
            raise ValueError('missing original authority deadline')
        if frame.kind==old.REGISTER:
            values=old.REG.unpack(frame.payload)+(0,0,sp.REVISION,0.,0.)
        else:
            g,ch,lease,v,w,distance=old.CMD.unpack(frame.payload)
            # Stricter experimental ramp gives transport jitter room below the
            # unchanged MCU acceleration cap; never increase a safety limit.
            v=min(v,self.pi.last_cmd_v+.20*(mcu_now-self.pi.last_cmd_time)/1e9)
            remaining=(self.pi.goal_deadline-now())//MS
            if remaining<=0:
                raise ValueError('goal expired before encoding')
            values=(g,ch,lease,v,w,distance,0.,remaining)
        packet=sp.Packet(frame.kind,self.cfg['serial_session'],frame.seq+1,values)
        raw=sp.encode(packet)
        upstream=authority_deadline-5*MS
        checked=now()
        self.last_dispatch=dispatch_decision(checked,upstream,self.challenge_deadline)
        if self.last_dispatch=='expired_authority':
            raise ValueError('command authority aged before private write')
        if self.last_dispatch=='defer_challenge':
            if self.trace:self.trace('defer',checked,dispatch_deadline(upstream,self.challenge_deadline),self.challenge_deadline)
            # Nothing was sent: keep original ACK/rate history and wait for a
            # different fresh counter while the current lease remains valid.
            return False
        deadline=gateway_write_deadline(upstream,self.challenge_deadline)
        data=LatestCommand.HEADER.pack(self.c.canonical(),self.cfg['pi_boot'],self.cfg['serial_session'],
            frame.seq,mcu_now,deadline)+raw
        debug('gate','write',kind=frame.kind,lease=values[4] if frame.kind==sp.REGISTER else values[2])
        # Encoding/header work may also have been descheduled. Recheck at the
        # boundary; the gateway independently checks the same immutable expiry.
        checked=now()
        self.last_dispatch=dispatch_decision(checked,upstream,self.challenge_deadline)
        if self.last_dispatch=='expired_authority':
            raise ValueError('command authority aged before private write')
        if self.last_dispatch=='defer_challenge':
            if self.trace:self.trace('defer',checked,deadline,self.challenge_deadline)
            return False
        send_latest(self.peer,data)
        returned=now()
        if self.trace:self.trace('enqueue',checked,returned,deadline)
        if self.trace:self.trace('dispatch_bound',packet.seq,authority_deadline,deadline)
        self.queued_generation=mcu_now
        self.pending[packet.seq]=(frame.kind,values,mcu_now)
        self.pending_limits[packet.seq]=authority_deadline
        if len(self.pending)>4: raise BufferError('unacknowledged private command bound')
        return False


def gate_worker(cfg,shared,start,stop,serial):
    serial.close();start.wait()
    listener=PrivateListener(cfg['root'],'edge.sock',shared['edge_pid'].value,os.getuid())
    gateway=connect(Path(cfg['root'])/'serial.sock',stop)
    if gateway is None:
        listener.close();return
    wire=ProcessWire(cfg,shared,gateway)
    store=CredentialStore(Path(cfg['root'])/'keys')
    pair=Pair(store,cfg['pi_boot'],cfg['edge_boot'],now(),maintenance=True,drive_off=True,
              session=cfg['session'],map_id=cfg['map_id'])
    pair.challenge=cfg['pair_challenge']
    pi=MockPi(cfg['edge_boot'],cfg['session'],None,wire)
    pi.boot=cfg['pi_boot'];pi.session=cfg['serial_session'];wire.pi=pi
    def trust_failure(stamp):
        detected=now()
        shared['trust_effect_ns'].compare_exchange(0,detected)
        observer.event('trust_failure',stamp,shared['cutoff'].value)
    def checked_freshness(stamp):
        try:return pair.freshness_deadline(stamp)
        except PermissionError:
            trust_failure(stamp)
            raise
    pi.authority_freshness=checked_freshness
    pi.motion_verifier=pair.verify_motion
    pi.decision_clock=now
    peer=None;proof=None;clock_next=0;epoch=None;last_send=0;ready_sent=False
    state=None;ranges=None;telemetry_seq=0;observed_seq=0;challenge=None;challenge_received=0;last_mode=None
    observer=Trace(shared,"gate")
    wire.trace=observer.event
    original_deadline=pi.original_deadline
    def traced_deadline(stamp):
        deadline=original_deadline(stamp)
        observer.event('authority_bound',deadline,
                       pair.pending.t0+500*MS if pair.pending else 0,
                       pair.mapping.observed_pi_ns+1000*MS if pair.mapping else 0)
        return deadline
    pi.original_deadline=traced_deadline
    original_stop=pi.stop
    def traced_stop(reason,stamp,mcu_stamp):
        had_grant=bool(pi.grant)
        if reason=='CLOCK_INVALID':trust_failure(stamp)
        try:return original_stop(reason,stamp,mcu_stamp)
        finally:
            if had_grant:observer.event('retire',REASONS.index(reason),int(pi.grant is None),shared['cutoff'].value)
    pi.stop=traced_stop
    try:
        while not stop.is_set():
            observer.loop()
            stamp=now()
            if peer is None:
                try: peer=listener.accept()
                except BlockingIOError: pass
                if peer:
                    proof,_=pair.prove(stamp);send_latest(peer,b'B'+proof)
            # Telemetry is bounded, but must not be collapsed across distinct types.
            for _ in range(8):
                try: raw=gateway.recv(512)
                except BlockingIOError: break
                if not raw: raise ConnectionError('gateway lost')
                packet=sp.decode(raw)
                stamp=now()
                if packet.kind==sp.STATE: state=packet.values;telemetry_seq=packet.seq
                elif packet.kind==sp.RANGES: ranges=packet.values;telemetry_seq=packet.seq
                elif packet.kind==sp.CHALLENGE:
                    challenge=packet.values[0];challenge_received=packet.values[1]
                    wire.challenge_deadline=packet.values[2]
                    if not challenge_received <= stamp < packet.values[2]:
                        continue  # Preserve creation/expiry; late delivery cannot refresh it.
                    observer.event('challenge',challenge,packet.values[1],packet.values[2])
                elif packet.kind==sp.ACK:
                    reference,accepted,reason,deadline=packet.values
                    observer.event('ack',reference,accepted,deadline)
                    wire.acknowledge(reference,accepted,deadline,stamp)
                elif packet.kind==sp.FAULT and pi.grant:
                    pi.stop('PROTOCOL_INVALID',stamp,stamp)
            if state is not None and ranges is not None and telemetry_seq>observed_seq:
                valid=observe_profile2(pi,state,ranges,cfg['mcu_boot'],cfg['pi_boot'],stamp,telemetry_seq)
                observed_seq=telemetry_seq
                if valid and pi.snapshot.epoch and epoch is None:
                    epoch=pi.snapshot.epoch;wire.c=context(cfg,epoch)
            if peer:
                for _ in range(8):
                    try: raw=peer.recv(512)
                    except BlockingIOError: break
                    if not raw: raise ConnectionError('edge lost')
                    stamp=now()
                    if raw[:1]==b'b' and len(raw)==33:
                        pair.accept(proof,raw[1:],stamp)
                    elif raw[:1]==b'C' and len(raw)==1+CLOCK.size:
                        nonce,t0,t1,t2,tag=CLOCK.unpack(raw[1:])
                        try:
                            mapping=pair.finish(ClockPacket(nonce,t0,t1,t2),tag,stamp)
                            if not pi.set_mapping(mapping,stamp,stamp):raise ValueError('clock step')
                        except (ValueError,PermissionError):
                            trust_failure(stamp)
                            observer.event('clock_reject',t0,shared['trust_effect_ns'].value)
                            raise
                        observer.event('map',stamp,challenge_received)
                        shared['paired'].set()
                        clock_next=stamp+500*MS;debug('gate','map')
                    elif raw[:1]==b'G' and len(raw)==1+G.size and wire.c:
                        created,deadline,nonce,tag=G.unpack(raw[1:])
                        grant=Grant(wire.c,Primitive(),created,deadline,cfg['map_id'],nonce,tag=tag)
                        admitted=pi.admit(grant,grant.primitive,grant.context,stamp,stamp)
                        debug('gate','grant',accepted=admitted)
                        if not admitted:
                            shared['rejections'].value+=1
                            print(json.dumps({'test':'admission_rejected','state':pi.state,'health':pi.health(stamp,0),'reason':pi.reason}),flush=True)
                    elif raw[:1]==b'P' and len(raw)==1+P.size and wire.c:
                        seq,created,ttl,trace,tag=P.unpack(raw[1:])
                        permit=Permit(wire.c,seq,created,ttl,cfg['map_id'],trace,tag=tag)
                        before=pi.permit_deadline
                        old_seq=pi.last_permit_seq
                        had_grant=bool(pi.grant)
                        accepted=pi.permit(permit,stamp,stamp)
                        observer.event('permit_accept' if accepted else 'permit_reject',seq,before,pi.permit_deadline)
                        if not accepted:
                            shared['rejections'].value+=1
                            if shared['fault'].value==7 and had_grant and stamp<before and before==pi.permit_deadline:
                                shared['fault_effect'].set()
                            if seq==shared['delayed_seq'].value and before==pi.permit_deadline:
                                shared['fault_effect'].set()
                        if shared['fault'].value==9 and seq==shared['replay_seq'].value and had_grant and stamp<before and 0<seq<=old_seq and not accepted and before==pi.permit_deadline:
                            shared['replay_rejected'].value=stamp
                    else:
                        raise ValueError('bounded edge IPC schema')
                else:
                    if shared['fault'].value==8:shared['fault_effect'].set()
                    raise BufferError('edge IPC flood: bounded drain exceeded')
                if (pair.paired and pair.pending is None and stamp>=clock_next
                        and (not pi.grant or (pi.last_cmd_time is not None
                             and stamp-pi.last_cmd_time<10*MS and not wire.pending))):
                    packet,tag=pair.begin(stamp)
                    send_latest(peer,b'R'+CLOCK.pack(packet.nonce,packet.t0,0,0,tag))
                    observer.event('clock_request',packet.t0,packet.t0+500*MS,
                                   pair.mapping.observed_pi_ns+1000*MS if pair.mapping else 0)
                if pi.map:
                    checked_freshness(stamp)
                    if (wire.c and not ready_sent and challenge and challenge_received>=pi.map.observed_pi_ns
                            and 0<=stamp-challenge_received<20*MS and pi.snapshot
                            and 0<=stamp-pi.snapshot.evidence.stamp<20*MS):
                        send_latest(peer,b'A');ready_sent=True
            stamp=now()
            if shared['gateway_fault'].is_set() and pi.grant:
                pi.stop('SERIAL_LOSS',stamp,stamp)
            pi.tick(stamp,stamp)
            shared['gate_reason'].value=REASONS.index(pi.reason)
            if last_mode!=pi.state:
                debug('gate','state',state=pi.state,reason=pi.reason);last_mode=pi.state
            if (pi.grant and pi.last_permit_seq and challenge and stamp-last_send>=50*MS
                    and 0<=stamp-challenge_received<20*MS and pi.snapshot
                    and 0<=stamp-pi.snapshot.evidence.stamp<20*MS):
                frame=pi.command(stamp,stamp,challenge,challenge_received)
                if frame is not None and wire.queued_generation==stamp:
                    observer.event('send',challenge,wire.queued_generation,pi.snapshot.valid_until)
                    last_send=stamp
                elif frame is not None:
                    observer.event('defer',challenge,now(),wire.challenge_deadline)
                else:
                    observer.event('skip',challenge,pi.last_cmd_time or 0,pi.map.observed_pi_ns if pi.map else 0)
            select.select([gateway,peer if peer else listener.socket],[],[],.001)
    except (ConnectionError,PermissionError,ValueError,BufferError,OSError) as error:
        print(json.dumps({'test':'process_diagnostic','role':'gate','error':type(error).__name__,'detail':str(error),
                          'state':pi.state,'reason':pi.reason,'registered':pi.registered}),flush=True)
        try: pi.stop('LINK_LOSS',now(),now())
        except (OSError,ConnectionError,BufferError): pass
        shared['gate_fault'].set()
        while not stop.is_set():
            # Clock-test-only parked probes use the real admission methods.
            # They cannot pair, install a map, issue commands or ARM.
            if cfg['clock_conformance'] and peer:
                for _ in range(8):
                    try:raw=peer.recv(512)
                    except BlockingIOError:break
                    if not raw:break
                    stamp=now();kind=0
                    if raw[:1]==b'P' and len(raw)==1+P.size and wire.c:
                        seq,created,ttl,trace,tag=P.unpack(raw[1:])
                        accepted=pi.permit(Permit(wire.c,seq,created,ttl,cfg['map_id'],trace,tag=tag),stamp,stamp)
                        kind=2
                    elif raw[:1]==b'G' and len(raw)==1+G.size and wire.c:
                        created,deadline,nonce,tag=G.unpack(raw[1:])
                        grant=Grant(wire.c,Primitive(),created,deadline,cfg['map_id'],nonce,tag=tag)
                        accepted=pi.admit(grant,grant.primitive,grant.context,stamp,stamp)
                        kind=1
                    else:raise ValueError('parked probe schema')
                    if accepted or pi.grant or shared['effective'].value:
                        raise AssertionError('parked authority resumed')
                    phase=2 if shared['fault'].value==0 else 1
                    observer.event('parked_reject',kind,phase,int(pi.grant is None))
                    name='clock_denied_after' if phase==2 else 'clock_denied_before'
                    shared[name].value=shared[name].value | kind
            time.sleep(.001)
    finally:
        try: send_latest(gateway,b'INHIBIT')
        except (OSError,ConnectionError,BufferError): pass
        listener.close();gateway.close()


def edge_worker(cfg,shared,start,stop,serial):
    serial.close();start.wait()
    peer=connect(Path(cfg['root'])/'edge.sock',stop)
    if peer is None:return
    store=CredentialStore(Path(cfg['root'])/'keys')
    pair=Pair(store,cfg['pi_boot'],cfg['edge_boot'],now(),maintenance=True,drive_off=True,
              session=cfg['session'],map_id=cfg['map_id'])
    pair.challenge=cfg['pair_challenge']
    c=None;seq=0;last=0;granted=False;clock_replied=False;gate_ready=False;last_raw=None;delayed=None
    probed_phases=set()
    observer=Trace(shared,"edge")
    try:
        while not stop.is_set():
            observer.loop()
            stamp=now()
            for _ in range(8):
                try: raw=peer.recv(512)
                except BlockingIOError: break
                if not raw: raise ConnectionError('gate lost')
                stamp=now()
                if raw==b'A':
                    gate_ready=True
                elif raw[:1]==b'B' and len(raw)==33:
                    _,proof=pair.prove(stamp);pair.accept(raw[1:],proof,stamp)
                    send_latest(peer,b'b'+proof)
                elif raw[:1]==b'R' and len(raw)==1+CLOCK.size:
                    nonce,t0,t1,t2,tag=CLOCK.unpack(raw[1:])
                    if shared['fault'].value==5:
                        observer.event('clock_drop',t0,stamp)
                        shared['fault_seen'].set();continue
                    offset=OFFSET+(200*MS if shared['fault'].value==6 else 0)
                    packet,tag=pair.reply(ClockPacket(nonce,t0),tag,stamp+offset,now()+offset,credential_now=stamp)
                    send_latest(peer,b'C'+CLOCK.pack(packet.nonce,packet.t0,packet.t1,packet.t2,tag))
                    observer.event('clock_reply',t0,offset,stamp)
                    if offset!=OFFSET:shared['fault_seen'].set()
                    clock_replied=True;debug('edge','clock')
                else: raise ValueError('edge IPC schema')
            if delayed is not None and stamp>=delayed[0]:
                send_latest(peer,delayed[1]);delayed=None;shared['fault_seen'].set()
            epoch=Physical(shared).epoch
            if pair.paired and clock_replied and gate_ready and epoch and not granted:
                c=context(cfg,epoch)
                grant=Grant(c,Primitive(),stamp+OFFSET,stamp+OFFSET+5000*MS,cfg['map_id'],uid())
                send_latest(peer,b'G'+G.pack(grant.issued_edge_ns,grant.admission_deadline_edge_ns,grant.nonce,pair.sign_motion(grant,stamp)))
                granted=True;debug('edge','grant')
            if cfg['clock_conformance'] and granted and shared['gate_fault'].is_set():
                phase=2 if shared['fault'].value==0 else 1
                if phase not in probed_phases:
                    grant=Grant(c,Primitive(),stamp+OFFSET,stamp+OFFSET+5000*MS,cfg['map_id'],uid())
                    send_latest(peer,b'G'+G.pack(grant.issued_edge_ns,grant.admission_deadline_edge_ns,grant.nonce,pair.sign_motion(grant,stamp)))
                    probed_phases.add(phase)
            if granted and stamp-last>=50*MS:
                seq+=1;permit=Permit(c,seq,stamp+OFFSET,250,cfg['map_id'],uid())
                raw=b'P'+P.pack(seq,permit.created_edge_ns,permit.ttl_ms,permit.trace_id,pair.sign_motion(permit,stamp))
                if shared['fault'].value==7:
                    raw=raw[:-1]+bytes([raw[-1]^1]);shared['fault_seen'].set()
                mode=shared['fault'].value
                if mode==8:
                    for _ in range(9):send_latest(peer,raw)
                    shared['fault_seen'].set()
                elif mode==9 and last_raw is not None:
                    shared['replay_seq'].value=P.unpack(last_raw[1:])[0]
                    send_latest(peer,last_raw);observer.event('inject',mode,shared['replay_seq'].value);shared['fault_seen'].set()
                elif mode==10:
                    if delayed is None:
                        delayed=(stamp+300*MS,raw);shared['delayed_seq'].value=seq
                else:
                    send_latest(peer,raw)
                if mode not in (9,10):last_raw=raw
                last=stamp
            select.select([peer],[],[],.001)
    except (ConnectionError,PermissionError,ValueError,BufferError,OSError) as error:
        print(json.dumps({'test':'process_diagnostic','role':'edge','error':type(error).__name__,'detail':str(error)}),flush=True)
        shared['edge_fault'].set()
        while not stop.is_set():time.sleep(.005)
    finally:peer.close()


def wait_for(predicate, seconds, description):
    until=time.monotonic()+seconds
    while time.monotonic()<until:
        if predicate(): return
        time.sleep(.002)
    raise AssertionError(description)


class ClosedSerial:
    def close(self):pass


def one_case(fault,repeat,order):
    with tempfile.TemporaryDirectory(prefix='quillo-e1-') as root:
        os.chmod(root,0o700)
        cfg={name:uid() for name in ('pi_boot','mcu_boot','edge_boot','session','serial_session',
                                    'map_id','nonce','grant_id','goal_id','pair_challenge')}
        cfg['root']=root
        cfg['clock_conformance']=fault in ('clock_loss','clock_step')
        store=CredentialStore(Path(root)/'keys')
        store.provision(now(),60_000*MS,maintenance=True,drive_off=True)
        page=AtomicPage()
        shared={'atomic_page':page,'native_gap':AtomicCell(page=page),'native_cpu':AtomicCell(page=page),'native_gap_at':AtomicCell(page=page),**{'trace_'+role:mp.RawArray('q',8+Trace.N*5) for role in ('watchdog','mcu','gateway','gate','edge')},'watchdog_target':AtomicCell(page=page),'watchdog_wakeup':AtomicCell(page=page),'active':AtomicCell(page=page),'epoch':mp.RawArray('B',16),
                'off':AtomicCell(True, page=page),'healthy':AtomicCell(True, page=page),
                'reason':AtomicCell(3, page=page),'mcu_reason':AtomicCell(0, page=page),'gate_reason':AtomicCell(0, page=page),'cutoff':AtomicCell(0, page=page),'watchdog':AtomicCell(0, page=page),'command':AtomicCell(0., page=page),'effective':AtomicCell(0., page=page),
                'positive':AtomicCell(False, page=page),'last_positive':AtomicCell(0, page=page),
                'gate_pid':AtomicCell(0, page=page),'edge_pid':AtomicCell(0, page=page),
                'fault':AtomicCell(0, page=page),'rejections':AtomicCell(0, page=page),
                **{name:AtomicEvent(page=page) for name in ('handshake','gateway_ready','paired','armed','fault_seen','fault_effect','gateway_fault','gate_fault','edge_fault')},'replay_rejected':AtomicCell(page=page),'delayed_seq':AtomicCell(page=page),'replay_seq':AtomicCell(page=page),
                'trust_effect_ns':AtomicCell(page=page),
                'clock_denied_before':AtomicCell(page=page),'clock_denied_after':AtomicCell(page=page)}
        start,stop=AtomicEvent(page=page),AtomicEvent(page=page)
        serial=VirtualSerial();parent,child=mp.Pipe()
        targets={'watchdog':(watchdog_worker,()),'mcu':(mcu_worker,(child,)),
                 'gateway':(gateway_worker,()),'gate':(gate_worker,()),'edge':(edge_worker,())}
        procs={}
        injected=None;heartbeat_at_injection=None;signal_return=None
        failed=True;result=None;clock_error=None
        try:
            # TIOCEXCL must deny even a second process with the same UID.
            try:
                fd=os.open(serial.path,os.O_RDWR|os.O_NOCTTY|os.O_NONBLOCK)
            except OSError as error:
                assert error.errno==errno.EBUSY
            else:
                os.close(fd);raise AssertionError('second PTY writer admitted')
            for role in order:
                target,args=targets[role]
                proc=mp.Process(name='synthetic-'+role,target=target,args=(cfg,shared,start,stop,serial,*args))
                proc.start();procs[role]=proc
            shared['gate_pid'].value=procs['gate'].pid;shared['edge_pid'].value=procs['edge'].pid
            start.set();serial.close()
            wait_for(shared['handshake'].is_set,3,'serial handshake missing')
            wait_for(shared['gateway_ready'].is_set,3,'gateway handshake ACK missing before local ARM')
            wait_for(shared['paired'].is_set,3,'authenticated clock missing before local ARM')
            parent.send('LOCAL_ARM_ONCE')
            wait_for(lambda:shared['positive'].value,3,'authorized positive numeric audit missing: '+fault)
            stable_until=time.monotonic()+.25
            while time.monotonic()<stable_until:
                assert shared['effective'].value>0 and Physical(shared).epoch,('motion ended before fault injection',fault,repeat,REASONS[shared['mcu_reason'].value],REASONS[shared['gate_reason'].value],Physical(shared).reason)
                time.sleep(.002)
            assert shared['effective'].value>0 and Physical(shared).epoch and not shared['cutoff'].value, ('positive control expired before injection',fault,repeat)
            injected=now();suspended=None
            heartbeat_at_injection=shared['watchdog'].value
            signal_return=0
            if fault.endswith(('_suspend','_kill','_restart')):
                role,mode=fault.rsplit('_',1)
                os.kill(procs[role].pid,signal.SIGSTOP if mode=='suspend' else signal.SIGKILL)
                signal_return=now()
                if mode=='suspend':suspended=role
            elif fault=='credential_revoke':store.revoke()
            elif fault=='credential_rotate':store.provision(now(),60_000*MS,maintenance=True,drive_off=True)
            elif fault in ('serial_drop','serial_corrupt','serial_delay','serial_duplicate','clock_loss','clock_step','bad_mac','ipc_flood','ipc_replay','ipc_delay'):
                shared['fault'].value={'serial_drop':1,'serial_corrupt':2,'serial_delay':3,'serial_duplicate':4,
                                       'clock_loss':5,'clock_step':6,'bad_mac':7,'ipc_flood':8,'ipc_replay':9,'ipc_delay':10}[fault]
            elif fault=='wrong_peer':
                intruder=socket.socket(socket.AF_UNIX,socket.SOCK_SEQPACKET)
                intruder.connect(str(Path(root)/'edge.sock'))
                intruder.settimeout(.1)
                # Listener has a live authorized peer; kernel backlog cannot replace it.
                intruder.send(b'INHIBIT');intruder.close()
                shared['fault'].value=1
            elif fault=='normal_inhibit':
                Physical(shared).set_off(True)  # Local independent fixture edge, not ROS.
            else:raise ValueError(fault)
            if fault=='serial_duplicate':
                # Duplicate copies must never extend the lease; then remove fresh input.
                wait_for(shared['fault_seen'].is_set,1,'duplicate injection absent')
                wait_for(shared['fault_effect'].is_set,1,'duplicate receiver rejection absent')
                shared['fault'].value=1
            wait_for(lambda:Physical(shared).epoch is None and shared['effective'].value==0 and shared['cutoff'].value>0,1.8,
                     'fault failed to clear latch and numeric output')
            observed=now(); observation_gap=(observed-injected)/MS
            cutoff=shared['cutoff'].value
            if cfg['clock_conformance']:
                # Observe real trust loss after an early lease cutoff too.
                # Clock-a2 correlates both routes without moving either event.
                until=injected+1000*MS
                while not shared['trust_effect_ns'].value and now()<until:
                    time.sleep(.001)
            assert cutoff>=injected,('positive control cutoff preceded injection',fault,cutoff,injected)
            gap=(cutoff-injected)/MS
            if fault=='ipc_replay':
                assert shared['fault_seen'].is_set() and injected<=shared['replay_rejected'].value<=cutoff, 'replay not sent and rejected without renewal'
            if fault in ('credential_revoke','credential_rotate'):
                assert injected<=shared['trust_effect_ns'].value<=cutoff,'missing causal trust failure before cutoff'
            if fault in ('serial_corrupt','serial_delay','bad_mac','ipc_flood'):
                assert shared['fault_effect'].is_set(), 'fault receiver effect absent'
            if fault in ('serial_drop','serial_corrupt','serial_delay','bad_mac','ipc_flood','clock_loss','clock_step'):
                assert shared['fault_seen'].is_set(), 'requested injection not observed by sender/transport'
            # Timestamp the latch edge in the process that clears it; supervisor
            # polling is a separate observation-latency measurement. Both use the
            # same monotonic kernel clock. The cutoff limit remains unchanged.
            limit=1000 if fault in ('clock_loss','clock_step') else 150
            assert gap<=limit,(fault,'latch cutoff exceeded bound',gap)
            if cfg['clock_conformance']:
                wait_for(lambda:shared['clock_denied_before'].value==3,.5,
                         'clock fault did not reject grant and permit before restoration')
            restarted=[]
            if fault.endswith('_restart'):
                role=fault.rsplit('_',1)[0]
                fresh=dict(cfg)
                fresh[{'edge':'edge_boot','gate':'pi_boot','gateway':'mcu_boot','mcu':'mcu_boot'}[role]]=uid()
                if role in ('mcu','gateway'):
                    # A new serial session always needs both virtual transport peers;
                    # neither receives another local ARM edge or a fresh grant.
                    for target in ('gateway','mcu'):
                        if procs[target].is_alive():procs[target].terminate()
                        procs[target].join(1)
                    (Path(root)/'serial.sock').unlink(missing_ok=True)
                    fresh['serial_session']=uid();fresh['nonce']=uid()
                    fresh_serial=VirtualSerial()
                    for target in ('mcu','gateway'):
                        fn,args=targets[target]
                        proc=mp.Process(name='restarted-'+target,target=fn,
                            args=(fresh,shared,start,stop,fresh_serial,*args))
                        proc.start();procs[target+'_restarted']=proc;restarted.append(target)
                    fresh_serial.close()
                else:
                    procs[role].join(1)
                    if role=='gate':(Path(root)/'edge.sock').unlink(missing_ok=True)
                    fn,args=targets[role]
                    proc=mp.Process(name='restarted-'+role,target=fn,
                        args=(fresh,shared,start,stop,ClosedSerial(),*args))
                    proc.start();procs[role+'_restarted']=proc;restarted.append(role)
            if suspended:os.kill(procs[suspended].pid,signal.SIGCONT)
            shared['fault'].value=0
            if cfg['clock_conformance']:
                wait_for(lambda:shared['clock_denied_after'].value==3,.5,
                         'clock fault did not reject grant and permit after restoration')
            # Restoration and freshly sent old-context permits cannot rearm.
            time.sleep(.35 if fault=='ipc_delay' else .18)
            assert Physical(shared).epoch is None and shared['effective'].value==0,'automatic restart'
            if fault=='ipc_delay':
                assert shared['fault_seen'].is_set() and shared['fault_effect'].is_set(),'delayed old packet was not delivered and rejected'
            if cfg['clock_conformance']:
                print(json.dumps({'test':'clock_loss_observation','fault':fault,'repeat':repeat,
                    'injected_ns':injected,'cutoff_ns':cutoff,
                    'trust_effect_ns':shared['trust_effect_ns'].value,
                    'fault_seen':shared['fault_seen'].is_set(),
                    'restored_no_restart':True}),flush=True)
            failed=False
            result={'test':'process_fault','fault':fault,'repeat':repeat,'pass':True,
                              'cutoff_ms':round(gap,3),'cutoff_limit_ms':limit,'observation_ms':round(observation_gap,3),
                              'no_restart':True,'positive_before_fault':True,'restarted_processes':restarted,
                              'watchdog_target_ns':shared['watchdog_target'].value,
                              'watchdog_wakeup_ns':shared['watchdog_wakeup'].value,
                              'latch_cutoff_ns':cutoff,'injected_ns':injected,
                              'heartbeat_deadline_at_injection_ns':heartbeat_at_injection,
                              'replay_rejected_ns':shared['replay_rejected'].value,
                              'trust_effect_ns':shared['trust_effect_ns'].value,
                              'fault_seen':shared['fault_seen'].is_set(),'fault_effect':shared['fault_effect'].is_set(),
                              'signal_return_ns':signal_return}
        finally:
            stop.set();start.set()
            for proc in procs.values():
                if proc.is_alive():
                    try:os.kill(proc.pid,signal.SIGCONT)
                    except ProcessLookupError:pass
                proc.join(2)
                if proc.is_alive():proc.terminate();proc.join(1)
                assert not proc.is_alive(),'leaked process'
            if not failed and cfg['clock_conformance']:
                from clock_loss_review import validate_clock_case
                observation={'test':'clock_loss_observation','fault':fault,'repeat':repeat,'restored_no_restart':True}
                records=Trace.records(shared,fault,repeat)+[result,observation]
                try:
                    evidence=validate_clock_case(records,fault,repeat)
                    print(json.dumps({'test':'clock_acceptance','fault':fault,'repeat':repeat,**evidence}),flush=True)
                except AssertionError as error:
                    failed=True;clock_error=error
            Trace.report(shared,fault,repeat,failed)
            if failed:
                print(json.dumps({'test':'process_failed_timeline','fault':fault,'repeat':repeat,
                    'cutoff_ns':shared['cutoff'].value,
                    'watchdog_target_ns':shared['watchdog_target'].value,
                    'watchdog_wakeup_ns':shared['watchdog_wakeup'].value,
                    'injected_ns':injected,'signal_return_ns':signal_return,
                    'heartbeat_deadline_at_injection_ns':heartbeat_at_injection,
                    'cutoff_limit_ms':1000 if fault in ('clock_loss','clock_step') else 150,
                    'fault_injected':injected is not None,'fault_seen':shared['fault_seen'].is_set(),
                    'fault_effect':shared['fault_effect'].is_set(),'replay_rejected_ns':shared['replay_rejected'].value,
                    'trust_effect_ns':shared['trust_effect_ns'].value}),flush=True)
            page.close()
            serial.close();parent.close();child.close()
            if clock_error:raise clock_error
        print(json.dumps(result),flush=True)


def main():
    guard()
    environment={'test':'process_environment','kernel':platform.release(),
                 'scheduler_policy':os.sched_getscheduler(0),
                 'monotonic_resolution_s':time.get_clock_info('monotonic').resolution}
    for name in ('cpu.max','cpu.stat'):
        path=Path('/sys/fs/cgroup')/name
        environment[name]=path.read_text().strip() if path.exists() else 'unavailable'
    print(json.dumps(environment),flush=True)
    mp.set_start_method('fork')
    faults=[role+'_'+mode for role in ('edge','gate','gateway','mcu') for mode in ('suspend','kill','restart')]
    faults+=['credential_revoke','credential_rotate','serial_drop','serial_corrupt','serial_delay',
             'serial_duplicate','clock_loss','clock_step','bad_mac','wrong_peer','normal_inhibit',
             'ipc_flood','ipc_replay','ipc_delay']
    orders=[('watchdog','mcu','gateway','gate','edge'),('edge','gate','gateway','mcu','watchdog'),
            ('gate','watchdog','edge','mcu','gateway')]
    selected=os.environ.get('E1_CASES') or os.environ.get('E1_CASE')
    if selected:
        chosen=selected.split(',')
        assert len(set(chosen))==len(chosen) and all(f in faults for f in chosen)
        faults=chosen
    repeats=int(os.environ.get('E1_REPEATS','10'))
    assert 1<=repeats<=10
    failures=[]
    for repeat in range(repeats):
        for fault in faults:
            try:
                one_case(fault,repeat+1,orders[repeat%len(orders)])
            except Exception as error:
                failure={'test':'process_case_failure','fault':fault,'repeat':repeat+1,
                         'pass':False,'error':type(error).__name__,'detail':str(error)}
                failures.append(failure)
                print(json.dumps(failure),flush=True)
    print(json.dumps({'test':'process_matrix','pass':not failures,'fault_classes':len(faults),
                      'repeats':repeats,'cases':repeats*len(faults),'failed':len(failures),
                      'boot_orders':min(repeats,len(orders))}),flush=True)
    if failures:raise SystemExit(1)


if __name__=='__main__':main()
