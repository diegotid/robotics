"""E2-only typed bench adapter and finite, disconnected gateway/MCU integration.

Imports the accepted E1 semantics without altering its launchers or guard. Only
supervisor-created Linux PTYs are supported. No hardware/device path or remote
ARM API exists. Ephemeral synthetic identities are not deployed trust approval.
"""
import argparse
from dataclasses import replace
import json
import multiprocessing as mp
import os
from pathlib import Path
import select
import signal
import socket
import sys
import tempfile
import time

E1 = Path(__file__).resolve().parents[1] / 'turtle-duo-contract-lab'
sys.path.insert(0, str(E1))
from lab.contracts import Context, Grant, Permit, Primitive, MS, MAJOR, MINOR, uid
from lab.model import MockPi, Evidence
from lab.security import CredentialStore, Pair, ClockPacket, PROFILE
from lab.serial_adapter import observe_profile2, receive_profile2
from lab import serial_protocol as sp
from private_transport import PrivateListener, VirtualSerial, LatestCommand, send_latest, receive_latest
from process_lab import (Physical, ProcessMCU, ProcessWire, Trace, REASONS, now,
                         connect, context, read_serial, write_serial, write_raw_serial)
from atomic_fixture import AtomicPage, AtomicCell, AtomicEvent
from ros_roundtrip import (convert_context, convert_primitive, convert_grant,
                           convert_permit, put_context, put_primitive, binding)


class Records:
    """Finite buffered observer, independent of safety decisions."""
    def __init__(self, role):
        self.role, self.data, self.lost = role, [], 0

    def add(self, event, **values):
        if len(self.data) < 20000:
            self.data.append(dict(role=self.role, event=event, at_ns=now(), **values))
        else:
            self.lost += 1

    def finish(self):
        for row in self.data:
            os.write(1, (json.dumps(row)+'\n').encode())
        print(json.dumps(dict(role=self.role, event='observer_end', lost=self.lost,
                              records=len(self.data))), flush=True)


def map_limits(mapping):
    """Diagnostic copies only. Never feed these values to the authority."""
    if mapping is None:
        return {}
    return dict(map_age=mapping.observed_pi_ns+1000*MS,
                map_error=mapping.observed_pi_ns+(50*MS-mapping.error_ns)*10000+1)


def map_rejection(mapping, previous, active, boot, stamp):
    """Explain a failed set_mapping at the exact original decision sample."""
    try:
        mapping.error(stamp)
    except ValueError as exc:
        return 'candidate '+str(exc)
    if mapping.edge_boot != boot:
        return 'edge boot mismatch'
    if active and previous:
        try:
            previous.error(stamp)
        except ValueError as exc:
            return 'previous '+str(exc)
        if mapping.map_id != previous.map_id:
            return 'map identity mismatch'
        if abs(mapping.offset_ns-previous.offset_ns)>mapping.error_ns+previous.error_ns:
            return 'disjoint offset intervals'
    return 'unclassified'


def guard(session):
    if (sys.platform != 'linux' or os.environ.get('QUILLO_E2_PHYSICALLY_ISOLATED') != '1'
            or os.environ.get('ROS_DOMAIN_ID') != '188'
            or os.environ.get('RMW_IMPLEMENTATION') != 'rmw_zenoh_cpp'
            or len(session) != 32 or any(c not in '0123456789abcdef' for c in session)):
        raise PermissionError('E2 isolated compute-only bench, domain 188 and synthetic session required')


def supported_primitive(value):
    # Profile 2 supports only the qualified synthetic forward subset. Do not
    # silently strip modalities, turns, limits or reinterpret a learned proposal.
    return value.valid() and value.required_modalities == 0


def read_config(path):
    p = Path(path)
    if p.is_symlink() or p.stat().st_size>16384 or not p.is_file() or p.stat().st_uid != os.getuid() or p.stat().st_nlink != 1 or p.stat().st_mode & 0o077:
        raise PermissionError('private synthetic bootstrap configuration required')
    cfg = json.loads(p.read_text())
    root=Path(cfg['root']).resolve()
    marker=root/'E2_DISCONNECTED_FIXTURE'
    if (Path('/tmp') not in root.parents or p.resolve().parent!=root
            or marker.is_symlink() or not marker.is_file()
            or marker.stat().st_uid!=os.getuid() or marker.stat().st_mode & 0o077
            or marker.read_bytes()!=b'QUILLO-E2-FRESH-PTY-ONLY\n'):
        raise PermissionError('fresh marked /tmp E2 fixture required; no existing production store')
    for key in ('pi_boot','mcu_boot','edge_boot','session','serial_session','map_id',
                'nonce','grant_id','goal_id','pair_challenge'):
        cfg[key] = bytes.fromhex(cfg[key])
        if len(cfg[key]) != 16 or not any(cfg[key]): raise ValueError('synthetic identity bounds')
    guard(cfg['session'].hex())
    return cfg


def watchdog(cfg, shared, start, stop, serial):
    serial.close(); start.wait()
    page = shared['atomic_page']; os.set_inheritable(page.fd, True)
    names = ('active','off','healthy','watchdog','command','effective','positive',
             'last_positive','cutoff','reason','watchdog_target','watchdog_wakeup',
             'native_gap','native_cpu','native_gap_at','stop')
    binary = str(Path(cfg['root'])/'watchdog')
    args = [binary, str(page.fd)] + [str((stop if n=='stop' else shared[n]).offset) for n in names]
    os.environ['QUILLO_ISOLATED_LAB']='1'  # Native virtual-latch precondition only.
    os.execv(binary, args)


def apply_stub_packet(mcu, packet, clock=now):
    """Sample after codec/decision before any later MCU tick; never renew bytes."""
    accepted=receive_profile2(mcu,packet,clock(),clock=clock)
    return accepted,clock()


def stub(cfg, shared, start, stop, serial, control):
    """Fresh PTY master only; unchanged MCU model and profile-2 decisions."""
    os.close(serial.slave); start.wait()
    log = Records('stub'); hw = Physical(shared)
    mcu = ProcessMCU(hw); mcu.boot = cfg['mcu_boot']
    parser = sp.StreamParser(); rx = sp.Session((sp.REGISTER,sp.COMMAND,sp.INHIBIT))
    seq = 0; last_state = last_range = last_accept = sent_challenge = 0
    def emit(kind, values):
        nonlocal seq
        seq += 1
        write_serial(serial.master, sp.Packet(kind,cfg['serial_session'],seq,tuple(values)))
    try:
        while not stop.is_set():
            stamp = now(); mcu.evidence = Evidence(stamp,beam_stamps=(stamp,)*4)
            if mcu.goal and stamp >= mcu.lease:
                log.add('lease_due', deadline_ns=mcu.lease)
            mcu.tick(stamp)
            shared['mcu_reason'].value = REASONS.index(mcu.reason)
            parser.tick(stamp)
            for packet in read_serial(serial.master, parser):
                stamp = now()
                if packet.kind == sp.HELLO:
                    rx.establish(packet,cfg['pi_boot'],cfg['mcu_boot'],cfg['nonce'])
                    if packet.session != cfg['serial_session']: raise ValueError('serial session')
                    mcu.handshake(cfg['pi_boot'],packet.session,stamp); mcu.seq=packet.seq
                    emit(sp.HELLO_ACK,packet.values); shared['handshake'].set()
                    continue
                try: rx.accept(packet)
                except ValueError:
                    log.add('serial_reject', seq=packet.seq); continue
                original_challenge=mcu.challenge[1] if mcu.challenge else None
                previous_lease=mcu.lease
                accepted,stamp = apply_stub_packet(mcu,packet)
                if accepted and packet.kind in (sp.REGISTER,sp.COMMAND): last_accept=mcu.last_command_tick
                log.add('processed', kind=packet.kind, seq=packet.seq, accepted=bool(accepted),
                        lease_ns=mcu.lease, original_challenge_ns=original_challenge,mcu_decision_ns=mcu.last_now,
                        previous_lease_ns=previous_lease,reason=mcu.reason,
                        effective_positive=bool(mcu.output>0))
                emit(sp.ACK,(packet.seq,int(accepted),0 if accepted else 13,mcu.lease))
                if not accepted: emit(sp.FAULT,(now(),13,1))
            if control.poll():
                if control.recv() != 'LOCAL_ARM_ONCE': raise ValueError('no remote arm API')
                hw.set_off(False); mcu.local_arm(False,stamp); mcu.local_arm(True,stamp)
                if not hw.epoch: raise AssertionError('local virtual ARM failed')
                shared['armed'].set(); log.add('local_virtual_arm')
            if rx.session:
                challenge=mcu.issue_challenge(stamp) if stamp-last_accept>=45*MS else None
                if challenge and challenge!=sent_challenge:
                    emit(sp.CHALLENGE,(challenge,mcu.challenge[1],mcu.challenge[1]+mcu.CHALLENGE_LIFETIME))
                    sent_challenge=challenge; last_state=last_range=0
                if stamp-last_state>=50*MS:
                    values=(stamp,hw.epoch or bytes(16),('DISARMED','ARMED_IDLE','EXECUTING','FAULT_LATCHED','UNKNOWN').index(mcu.state),
                        0 if mcu.state in ('ARMED_IDLE','EXECUTING') else int(mcu.state=='FAULT_LATCHED'),
                        int(hw.off),int(bool(hw.epoch)),int(mcu.output>0),15,mcu.seq,
                        min(65535,(stamp-mcu.last_command_tick)//MS) if mcu.last_command_tick else 65535,
                        0,0,mcu.v,mcu.v,7,4.8,int(mcu.output==0 and hw.epoch is None))
                    emit(sp.STATE,values); last_state=stamp
                if stamp-last_range>=50*MS:
                    if shared['fault'].value!=11:
                        emit(sp.RANGES,(4,*sum(([i,stamp,1,1.] for i in range(4)),[])))
                    else:
                        shared['fault_seen'].set()
                        log.add('required_ranges_omitted')
                    last_range=stamp
            shared['command'].value=mcu.v
            select.select([serial.master,control],[],[],.001)
    finally:
        mcu.stop('INTERNAL_ERROR',now()); shared['command'].value=0
        os.close(serial.master); log.finish()


def encoded_expiry(packet, challenge):
    """Reject already unusable bytes in the aligned PTY fixture only."""
    if challenge is None or packet.session != challenge.session:
        raise ValueError('missing current serial challenge')
    if packet.kind == sp.REGISTER:
        counter, lease_ms, goal_ms = packet.values[3:6]
    elif packet.kind == sp.COMMAND:
        counter, lease_ms = packet.values[1:3]
        goal_ms = packet.values[-1]
    else:
        raise ValueError('unexpected private command')
    expected, issue, expires = challenge.values
    if counter != expected:
        raise ValueError('replaced challenge')
    return min(expires, issue+min(lease_ms, goal_ms)*MS)


def gateway(cfg, shared, start, stop, serial):
    """Exclusive slave, exact supervised gate PID/UID, bounded immutable slot."""
    os.close(serial.master); start.wait(); log=Records('gateway')
    listener=PrivateListener(cfg['root'],'serial.sock',shared['gate_pid'].value,os.getuid())
    parser=sp.StreamParser(); rx=sp.Session((sp.STATE,sp.RANGES,sp.EVENT,sp.CHALLENGE,sp.ACK,sp.FAULT))
    peer=None; slot=None; seq=1; hello=False; retired=False; challenge=None
    def inhibit():
        nonlocal seq
        seq+=1; write_serial(serial.slave,sp.Packet(sp.INHIBIT,cfg['serial_session'],seq,(13,)))
    try:
        while not stop.is_set():
            stamp=now()
            if peer is None:
                try: peer=listener.accept()
                except BlockingIOError: pass
            if not hello:
                write_serial(serial.slave,sp.Packet(sp.HELLO,cfg['serial_session'],1,
                    (cfg['pi_boot'],cfg['mcu_boot'],cfg['nonce'],sp.REVISION,sp.CAPS)))
                hello=True
            parser.tick(stamp)
            for packet in read_serial(serial.slave,parser):
                if packet.kind==sp.HELLO_ACK:
                    challenge=None
                    rx.establish(packet,cfg['pi_boot'],cfg['mcu_boot'],cfg['nonce']);shared['gateway_ready'].set()
                else:
                    rx.accept(packet)
                    if packet.kind==sp.CHALLENGE: challenge=packet
                    if peer: send_latest(peer,sp.encode(packet))
            if peer:
                data=receive_latest(peer)
                if data is not None:
                    received=now()
                    if data==b'INHIBIT':
                        retired=True
                        if slot: slot.put(data,now())
                        inhibit();log.add('inhibit_write')
                    else:
                        if retired: raise ValueError('retired gateway')
                        if slot is None:
                            epoch=Physical(shared).epoch
                            if not epoch: raise ValueError('absent local epoch')
                            slot=LatestCommand(cfg['pi_boot'],cfg['serial_session'],context(cfg,epoch))
                        slot.put(data,now()); data=slot.take(now());taken=now()
                        header=LatestCommand.HEADER.unpack_from(data); raw=data[LatestCommand.HEADER.size:]
                        packet=sp.decode(raw);seq=max(seq,packet.seq)
                        deadline=header[-1]
                        encoded=encoded_expiry(packet,challenge)
                        challenge=None
                        mode=shared['fault'].value
                        # The shared fault read may stall. Sample after it, with
                        # no further shared reads before either write path.
                        entering=now()
                        if entering>=deadline or entering>=encoded:
                            log.add('write_denied',seq=packet.seq,received_ns=received,taken_ns=taken,
                                    entry_ns=entering,deadline_ns=deadline,encoded_ns=encoded)
                            raise ValueError('expired before serial write')
                        if mode==12:
                            # Actual partial PTY write; remainder is never retried.
                            os.write(serial.slave,raw[:1]);shared['fault_seen'].set()
                            log.add('partial_write_injected',seq=packet.seq,bytes=1,deadline_ns=deadline)
                            raise BufferError('injected partial serial write')
                        if mode==13:
                            # Model a blocked writer by withholding the original bytes
                            # past their original deadline, then checking before any write.
                            shared['fault_seen'].set()
                            while now()<deadline and not stop.is_set(): time.sleep(.001)
                            log.add('blocked_write_expired',seq=packet.seq,deadline_ns=deadline)
                            raise BufferError('injected blocked serial writer')
                        write_raw_serial(serial.slave,raw)
                        log.add('write',seq=packet.seq,created_ns=header[-2],deadline_ns=deadline,
                                entry_ns=entering,returned_ns=now(),received_ns=received,taken_ns=taken,encoded_ns=encoded,
                                bytes=len(raw),slot_depth=1)
            select.select([serial.slave,peer if peer else listener.socket],[],[],.001)
    except (OSError,ValueError,BufferError,ConnectionError) as error:
        log.add('gateway_fault',error=type(error).__name__,detail=str(error));shared['gateway_fault'].set()
        try: inhibit()
        except (OSError,ValueError,BufferError): pass
        while not stop.is_set(): time.sleep(.002)
    finally:
        try: inhibit()
        except (OSError,ValueError,BufferError): pass
        listener.close();os.close(serial.slave);log.finish()


def qos_profiles():
    from rclpy.duration import Duration
    from rclpy.qos import QoSProfile, ReliabilityPolicy, DurabilityPolicy, HistoryPolicy, LivelinessPolicy
    # Accepted reference motion QoS, unchanged. No depth-10 inference from F6.
    permit=QoSProfile(depth=1,history=HistoryPolicy.KEEP_LAST,liveliness=LivelinessPolicy.AUTOMATIC,reliability=ReliabilityPolicy.BEST_EFFORT,
        durability=DurabilityPolicy.VOLATILE,deadline=Duration(nanoseconds=100*MS),
        lifespan=Duration(nanoseconds=250*MS),liveliness_lease_duration=Duration(nanoseconds=150*MS))
    service=QoSProfile(depth=8,reliability=ReliabilityPolicy.RELIABLE,durability=DurabilityPolicy.VOLATILE,liveliness=LivelinessPolicy.AUTOMATIC)
    return permit,service


def gate(cfg, shared, start, stop, serial):
    serial.close(); start.wait()
    import rclpy
    from rclpy.action import ActionServer, GoalResponse, CancelResponse
    from rclpy.context import Context as RosContext
    from rclpy.executors import SingleThreadedExecutor
    from rclpy.signals import SignalHandlerOptions
    from rclpy.task import Future
    from quillo_interfaces_v1.action import ExecutePrimitive
    from quillo_interfaces_v1.msg import MotionPermit, MotionStatus, Reason, SafetyMode, StopRequest
    from quillo_interfaces_v1.srv import RequestStop, GetMotionState, GetCapabilities, PairSession, AuthenticatedClockExchange
    log=Records('gate'); ros=RosContext();rclpy.init(context=ros,signal_handler_options=SignalHandlerOptions.NO)
    node=rclpy.create_node('e2_disconnected_gate',namespace='/e2_flow_'+cfg['session'].hex(),context=ros)
    executor=SingleThreadedExecutor(context=ros);executor.add_node(node)
    peer=connect(Path(cfg['root'])/'serial.sock',stop)
    if peer is None: raise ConnectionError('gateway absent')
    wire=ProcessWire(cfg,shared,peer)
    pi=MockPi(cfg['edge_boot'],cfg['session'],None,wire);pi.boot=cfg['pi_boot'];pi.session=cfg['serial_session'];wire.pi=pi
    store=CredentialStore(Path(cfg['root'])/'keys')
    pair=Pair(store,cfg['pi_boot'],cfg['edge_boot'],now(),maintenance=True,drive_off=True,
              session=cfg['session'],map_id=cfg['map_id']);pair.challenge=cfg['pair_challenge']
    auth_times=None
    def verified(value,stamp):
        nonlocal auth_times
        begin=now()
        ok=pair.verify_motion(value,stamp)
        auth_times=(begin,now(),ok)
        return ok
    def freshness(stamp):
        nonlocal trust_limit
        trust_limit=pair.freshness_deadline(stamp)
        return trust_limit
    trust_limit=None
    pi.motion_verifier=verified;pi.authority_freshness=freshness;pi.decision_clock=now
    deadline_fn=pi.original_deadline
    def original_deadline(stamp):
        bound=deadline_fn(stamp)
        ev=pi.snapshot.evidence
        log.add('authority_bound',deadline_ns=bound,control_ns=stamp,permit_seq=pi.last_permit_seq,
                challenge_ns=challenge_at,limits_ns=dict(permit=pi.permit_deadline,goal=pi.goal_deadline,
                    snapshot=pi.snapshot.valid_until,state=ev.stamp+100*MS,
                    beams=[t+300*MS for t in ev.beam_stamps],trust=trust_limit,
                    rpc=pair.pending.t0+500*MS if pair.pending else None,**map_limits(pi.map)))
        return bound
    pi.original_deadline=original_deadline
    wire.trace=lambda event,*v:log.add(event,values=list(v))
    state=ranges=None;telemetry_seq=observed_seq=0;challenge=challenge_at=last_send=0;last_loop=now()
    pair_future=clock_future=None;proof=None;next_clock=0;trust_failed=False
    active_handle=None;result_future=None;started=0;requested_reason=None;terminal_sent=False
    status_seq=accepted_count=invalid_count=goal_rejected=0;stop_ids=[];last_feedback=0
    pq,sq=qos_profiles()
    from std_msgs.msg import UInt64
    control_pub=node.create_publisher(UInt64,'lab/positive_control',sq)
    control_announced=False
    pair_client=node.create_client(PairSession,'clock/pair',qos_profile=sq)
    clock_client=node.create_client(AuthenticatedClockExchange,'clock/exchange',qos_profile=sq)
    def retire(reason):
        nonlocal requested_reason
        if pi.grant and requested_reason is None: requested_reason=reason
        log.add('retire',reason=reason,had_grant=bool(pi.grant),permit_deadline_ns=pi.permit_deadline)
        pi.stop(reason,now(),now())
    # Log exact requested reasons without changing stop/confirmation semantics.
    original_stop=pi.stop
    def observed_stop(reason,stamp,mcu_stamp):
        nonlocal requested_reason
        if pi.grant and requested_reason is None: requested_reason=reason
        log.add('semantic_stop',reason=reason,had_grant=bool(pi.grant),stamp_ns=stamp,permit_deadline_ns=pi.permit_deadline,last_valid_ns=pi.last_valid_permit)
        return original_stop(reason,stamp,mcu_stamp)
    pi.stop=observed_stop
    def status(gid=None):
        nonlocal status_seq
        msg=MotionStatus(); status_seq+=1;stamp=now()
        msg.meta.schema_minor=MINOR;msg.meta.source_boot=list(pi.boot);msg.meta.stream_seq=status_seq
        msg.meta.capture_steady_ns=stamp;msg.meta.valid_for_ms=300;msg.meta.capture_valid=True
        msg.state.value=getattr(SafetyMode,pi.state,SafetyMode.UNKNOWN)
        msg.reason.value=getattr(Reason,pi.reason,Reason.STATUS_UNKNOWN)
        epoch=Physical(shared).epoch
        if wire.c: put_context(msg.context,wire.c)
        elif epoch: put_context(msg.context,context(cfg,epoch))
        msg.active_primitive=MotionStatus.FORWARD_SEGMENT if pi.grant else MotionStatus.NONE
        msg.stopped_confirmed=False  # Async IPC/ACK is never physical rest proof.
        msg.last_permit_age_upper_ms=min(65535,max(0,(stamp-pi.last_valid_permit)//MS)) if pi.last_valid_permit else 65535
        msg.accepted=accepted_count;msg.invalid=invalid_count;msg.goal_rejected=goal_rejected
        return msg
    def permit(msg):
        nonlocal accepted_count,invalid_count,auth_times
        auth_times=None
        entered=now();before=pi.permit_deadline;previous=pi.last_valid_permit
        try:
            value=convert_permit(msg)
            upper=(entered-(value.created_edge_ns+pi.map.offset_ns)+pi.map.error(entered)) if pi.map else None
            ok=pi.permit(value,entered,entered)
            seq=value.seq
        except (ValueError,OSError,TypeError,AttributeError,OverflowError):
            ok=False;upper=None;seq=0
        accepted_count+=int(ok);invalid_count+=int(not ok)
        log.add('permit',seq=seq,entry_ns=entered,accepted=ok,age_upper_ns=upper,
                before_deadline_ns=before,after_deadline_ns=pi.permit_deadline,
                previous_valid_ns=previous,last_valid_ns=pi.last_valid_permit,auth=auth_times,
                map_observed_ns=pi.map.observed_pi_ns if pi.map else None)
    def goal(req):
        nonlocal started,goal_rejected
        try:
            c=convert_context(req.context);p=convert_primitive(req.primitive);g=convert_grant(req.grant)
            ok=(supported_primitive(p) and c==wire.c and pi.admit(g,p,c,now(),now()))
        except (ValueError,OSError,TypeError,AttributeError,OverflowError): ok=False
        log.add('goal',accepted=bool(ok),goal_deadline_ns=pi.goal_deadline,permit_deadline_ns=pi.permit_deadline)
        if not ok:goal_rejected+=1;return GoalResponse.REJECT
        started=now();shared['admitted'].set();return GoalResponse.ACCEPT
    async def execute(handle):
        nonlocal active_handle,result_future
        active_handle=handle;result_future=Future(executor=executor)
        return await result_future
    def cancel(handle):
        if not pi.grant or active_handle is not handle:return CancelResponse.REJECT
        retire('CANCELLED');return CancelResponse.ACCEPT
    def stop_service(req,res):
        request_id=bytes(req.request_id)
        if any(request_id) and request_id not in stop_ids:
            reason=next((x for x in REASONS if getattr(Reason,x,-1)==req.reason.value),'INTERNAL_ERROR')
            if reason in ('NONE','COMPLETE'):reason='PROTOCOL_INVALID'
            retire(reason);stop_ids.append(request_id);del stop_ids[:-16]
        res.accepted=res.inhibit_requested=any(request_id);res.status=status();return res
    def query(req,res):
        if any(req.goal_id) and bytes(req.goal_id)!=cfg['goal_id']:
            res.status=MotionStatus();res.status.state.value=SafetyMode.UNKNOWN
        else:res.status=status()
        return res
    def capabilities(req,res):
        res.robot_boot=list(cfg['pi_boot']);res.mcu_boot=list(cfg['mcu_boot']);res.edge_boot=list(cfg['edge_boot'])
        res.compatible=req.schema_major==MAJOR and req.schema_minor==MINOR
        res.role='e2_disconnected_stub';res.capability_bits=1;res.configuration_revision='e2-typed-1';res.interface_hash=cfg['interface_hash']
        put_primitive(res.bounds,Primitive());return res
    node.create_subscription(MotionPermit,'motion/permit',permit,pq)
    node.create_service(RequestStop,'motion/request_stop',stop_service,qos_profile=sq)
    node.create_service(GetMotionState,'motion/query_state',query,qos_profile=sq)
    node.create_service(GetCapabilities,'system/capabilities',capabilities,qos_profile=sq)
    def stop_topic(msg):
        if bytes(msg.target_robot_boot)==pi.boot:
            stop_service(RequestStop.Request(request_id=msg.request_id,reason=msg.reason),RequestStop.Response())
    node.create_subscription(StopRequest,'motion/stop_request',stop_topic,sq)
    server=ActionServer(node,ExecutePrimitive,'motion/execute_primitive',execute,
        goal_callback=goal,cancel_callback=cancel,goal_service_qos_profile=sq,
        result_service_qos_profile=sq,cancel_service_qos_profile=sq,
        feedback_pub_qos_profile=pq,result_timeout=2)
    try:
        while not stop.is_set():
            executor.spin_once(timeout_sec=0)
            if shared['control_ready'].is_set() and not control_announced:
                control_pub.publish(UInt64(data=shared['positive_qualified'].value));control_announced=True
                log.add('positive_control_announced',qualified_ns=shared['positive_qualified'].value)
            stamp=now();log.add('control_iteration',gap_ns=stamp-last_loop);last_loop=stamp
            for _ in range(8):
                try:raw=peer.recv(512)
                except BlockingIOError:break
                if not raw:raise ConnectionError('gateway closed')
                packet=sp.decode(raw);stamp=now()
                if packet.kind==sp.STATE:state=packet.values;telemetry_seq=packet.seq
                elif packet.kind==sp.RANGES:ranges=packet.values;telemetry_seq=packet.seq
                elif packet.kind==sp.CHALLENGE:
                    challenge,challenge_at,wire.challenge_deadline=packet.values
                    log.add('challenge',counter=challenge,created_ns=challenge_at,deadline_ns=wire.challenge_deadline)
                elif packet.kind==sp.ACK:
                    reference,ok,reason,deadline=packet.values
                    admitted=wire.acknowledge(reference,ok,deadline,stamp)
                    log.add('ack',seq=reference,accepted=bool(ok),applied=bool(admitted),deadline_ns=deadline)
                elif packet.kind==sp.FAULT and pi.grant:retire('PROTOCOL_INVALID')
            if state is not None and ranges is not None and telemetry_seq>observed_seq:
                observe_profile2(pi,state,ranges,cfg['mcu_boot'],cfg['pi_boot'],now(),telemetry_seq)
                observed_seq=telemetry_seq
                log.add('evidence',seq=telemetry_seq,state_tick_ns=state[0],beam_ticks_ns=list(ranges[2::4]),valid=bool(pi.snapshot))
                if pi.snapshot and pi.snapshot.epoch and wire.c is None:wire.c=context(cfg,pi.snapshot.epoch)
            if not trust_failed:
                if pair_future is None and pair_client.service_is_ready():
                    proof,_=pair.prove(now())
                    req=PairSession.Request(profile=PROFILE,credential_epoch=pair.epoch,pi_boot=list(pair.pi_boot),
                        edge_boot=list(pair.edge_boot),authority_session=list(pair.session),clock_map_id=list(pair.map_id),
                        challenge=list(pair.challenge),pi_proof=list(proof))
                    pair_future=pair_client.call_async(req)
                if pair_future is not None and pair_future.done() and not pair.paired:
                    reply=pair_future.result()
                    if not reply.accepted:raise PermissionError('pair denied')
                    pair.accept(proof,bytes(reply.edge_proof),now());log.add('paired')
                if (pair.paired and clock_future is None and now()>=next_clock and clock_client.service_is_ready()
                        and (not pi.grant or (pi.last_cmd_time is not None and now()-pi.last_cmd_time<10*MS and not wire.pending))):
                    packet,tag=pair.begin(now())
                    req=AuthenticatedClockExchange.Request(profile=PROFILE,credential_epoch=pair.epoch,
                        pi_boot=list(pair.pi_boot),edge_boot=list(pair.edge_boot),authority_session=list(pair.session),
                        clock_map_id=list(pair.map_id),nonce=list(packet.nonce),t0_pi_ns=packet.t0,auth_tag=list(tag))
                    call=now()
                    clock_future=clock_client.call_async(req)
                    log.add('clock_request',t0_ns=packet.t0,call_ns=call,returned_ns=now(),
                            previous_limits_ns=map_limits(pi.map))
                if clock_future is not None and clock_future.done():
                    ready=now()
                    reply=clock_future.result();clock_future=None
                    if not reply.authenticated or not binding(reply,pair):raise PermissionError('clock binding')
                    response=ClockPacket(bytes(reply.nonce),reply.t0_pi_ns,reply.t1_edge_rx_ns,reply.t2_edge_tx_ns)
                    tag=bytes(reply.auth_tag)
                    t3=now()
                    try:
                        mapping=pair.finish(response,tag,t3)
                    finally:
                        log.add('clock_finish',ready_seen_ns=ready,t0_ns=response.t0,t1_ns=response.t1,
                                t2_ns=response.t2,t3_ns=t3,finish_ns=now())
                    previous,active=pi.map,bool(pi.grant)
                    checked=now()
                    installed=pi.set_mapping(mapping,checked,now())
                    log.add('map_candidate',error_ns=mapping.error_ns,offset_ns=mapping.offset_ns,
                            observed_ns=mapping.observed_pi_ns,checked_ns=checked,active=active,
                            rejection=None if installed else map_rejection(mapping,previous,active,pi.edge_boot,checked))
                    if not installed:raise PermissionError('clock map validation rejected')
                    shared['paired'].set();next_clock=now()+500*MS
                    log.add('map',error_ns=mapping.error_ns,observed_ns=mapping.observed_pi_ns)
                if pair.mapping:
                    try:shared['map_deadline'].value=pair.freshness_deadline(now())
                    except (PermissionError,ValueError,OSError) as exc:
                        log.add('trust_loss',detail=str(exc),limits_ns=map_limits(pi.map),
                                rpc_ns=pair.pending.t0+500*MS if pair.pending else None)
                        shared['map_deadline'].value=0;trust_failed=True;pair.close();pi.map=None;retire('CLOCK_INVALID')
            stamp=now()
            if shared['gateway_fault'].is_set() and pi.grant:retire('SERIAL_LOSS')
            pi.tick(stamp,stamp)
            if pi.grant and pi.last_permit_seq and challenge and stamp-last_send>=50*MS and 0<=stamp-challenge_at<20*MS and pi.snapshot and 0<=stamp-pi.snapshot.evidence.stamp<20*MS:
                frame=pi.command(stamp,stamp,challenge,challenge_at)
                if frame is not None and wire.queued_generation==stamp:last_send=stamp
            shared['gate_reason'].value=REASONS.index(requested_reason or pi.reason)
            if active_handle and result_future and not result_future.done():
                if not pi.grant:
                    # Preserve E1's asynchronous unconfirmed result exactly.
                    result=ExecutePrimitive.Result(terminal=2,reason=Reason(value=Reason.STATUS_UNKNOWN),
                        elapsed_ms=min(2**32-1,(now()-started)//MS),stopped_confirmed=False)
                    active_handle.abort();result_future.set_result(result);terminal_sent=True
                    log.add('terminal',requested_reason=requested_reason,terminal=2,stopped_confirmed=False)
                    shared['terminal'].set()
                elif now()-last_feedback>=100*MS:
                    active_handle.publish_feedback(ExecutePrimitive.Feedback(status=status(),remaining_ms=max(0,(pi.goal_deadline-now())//MS)))
                    last_feedback=now()
            time.sleep(.001)
    except (OSError,ValueError,PermissionError,BufferError,ConnectionError) as error:
        shared['map_deadline'].value=0
        log.add('gate_fault',error=type(error).__name__,detail=str(error));shared['gate_fault'].set()
        try:retire('CLOCK_INVALID' if isinstance(error,PermissionError) else 'LINK_LOSS')
        except (OSError,ValueError,BufferError):pass
        # Remain parked and service queries/denials; never pair/command again.
        shared['gate_reason'].value=REASONS.index(requested_reason or pi.reason)
        while not stop.is_set():
            executor.spin_once(timeout_sec=.005)
            if active_handle and result_future and not result_future.done():
                active_handle.abort();result_future.set_result(ExecutePrimitive.Result(terminal=2,reason=Reason(value=Reason.STATUS_UNKNOWN),stopped_confirmed=False));shared['terminal'].set()
    finally:
        shared['map_deadline'].value=0
        try:retire('INTERNAL_ERROR')
        except (OSError,ValueError,BufferError):pass
        executor.shutdown();server.destroy();executor.remove_node(node);node.destroy_node();ros.try_shutdown()
        peer.close();log.finish()


def make_shared():
    page=AtomicPage()
    values=dict(active=0,off=1,healthy=1,reason=3,mcu_reason=0,gate_reason=0,cutoff=0,watchdog=0,
        command=0.,effective=0.,positive=0,last_positive=0,gate_pid=0,edge_pid=0,fault=0,
        watchdog_target=0,watchdog_wakeup=0,native_gap=0,native_cpu=0,native_gap_at=0,positive_qualified=0,map_deadline=0)
    shared={k:AtomicCell(v,page=page) for k,v in values.items()}
    shared.update(atomic_page=page,epoch=mp.RawArray('B',16))
    for key in ('handshake','gateway_ready','paired','armed','fault_seen','gateway_fault','gate_fault','admitted','terminal','control_ready'):
        shared[key]=AtomicEvent(page=page)
    return shared,AtomicEvent(page=page),AtomicEvent(page=page)


def fixture_arm_allowed(shared, scenario, stamp, armed):
    """Only the first local virtual ARM, while the trusted map is still live."""
    return (not armed and scenario not in ('parked','startup_bad_clock')
            and not shared['gate_fault'].is_set() and not shared['gateway_fault'].is_set()
            and shared['gate_reason'].value==REASONS.index('NONE')
            and stamp<shared['map_deadline'].value
            and all(shared[x].is_set() for x in ('handshake','gateway_ready','paired')))


def supervise(cfg, duration, scenario):
    """One fresh local ARM, one context, finite window; no retries or restarts."""
    guard(cfg['session'].hex());mp.set_start_method('fork',force=True)
    shared,start,stop=make_shared();serial=VirtualSerial();parent,child=mp.Pipe();procs={}
    record=dict(event='supervisor_result',scenario=scenario,positive_control=False,injected=False,
                no_restart=None,normal_available=False,physical=False)
    start_ns=now();injected_ns=0;stable=None;cutoff=None;positive_qualified_ns=None;paired_at=None;startup_failed_at=None
    try:
        # Enforced PTY exclusion, no supplied device path even on this Pi.
        try:fd=os.open(serial.path,os.O_RDWR|os.O_NOCTTY|os.O_NONBLOCK)
        except OSError as error:
            if error.errno!=16:raise
        else:os.close(fd);raise AssertionError('second PTY opener admitted')
        for role,fn,args in [('watchdog',watchdog,()),('stub',stub,(child,)),('gateway',gateway,()),('gate',gate,())]:
            p=mp.Process(name='e2-'+role,target=fn,args=(cfg,shared,start,stop,serial,*args));p.start();procs[role]=p
        shared['gate_pid'].value=procs['gate'].pid;start.set();serial.close()
        armed=False
        until=time.monotonic()+duration
        while time.monotonic()<until:
            stamp=now()
            if shared['paired'].is_set() and paired_at is None:paired_at=stamp
            if shared['gate_fault'].is_set() and not shared['armed'].is_set() and startup_failed_at is None:startup_failed_at=stamp
            if startup_failed_at and stamp-startup_failed_at>=1500*MS:break
            if scenario=='parked' and paired_at and stamp-paired_at>=3000*MS:break
            if fixture_arm_allowed(shared,scenario,stamp,armed):
                parent.send('LOCAL_ARM_ONCE');armed=True
            positive=bool(shared['effective'].value>0 and Physical(shared).epoch and not shared['cutoff'].value)
            if positive:
                if stable is None:stable=stamp
                if stamp-stable>=250*MS:
                    record['positive_control']=True
                    if positive_qualified_ns is None:
                        positive_qualified_ns=stamp;shared['positive_qualified'].value=stamp;shared['control_ready'].set()
            elif not record['positive_control']:stable=None
            if record['positive_control'] and not injected_ns:
                if scenario in ('ranges_loss','partial_write','blocked_write','credential_revoke'):
                    injected_ns=stamp
                    if scenario=='credential_revoke':CredentialStore(Path(cfg['root'])/'keys').revoke()
                    else:shared['fault'].value={'ranges_loss':11,'partial_write':12,'blocked_write':13}[scenario]
                    record['injected']=True
                elif scenario not in ('normal','cancel','stop_service','stop_topic','permit_pause','bad_mac','replay','stale','wrong_context','clock_bad_tag','parked','startup_bad_clock'):
                    raise ValueError('unregistered scenario')
            if shared['cutoff'].value:
                cutoff=shared['cutoff'].value
                if injected_ns and stamp-cutoff>350*MS:
                    shared['fault'].value=0  # Restore input, never ARM or replace context.
                if stamp-cutoff>1500*MS:break
            if any(not p.is_alive() for p in procs.values()):raise RuntimeError('owned child exited unexpectedly')
            time.sleep(.001)
        record.update(startup_fault_observed=startup_failed_at is not None,admitted=shared['admitted'].is_set(),paired=shared['paired'].is_set(),armed=armed,
            positive_qualified_ns=positive_qualified_ns,positive_ever=bool(shared['positive'].value),effective_at_end=shared['effective'].value,
            cutoff_ns=shared['cutoff'].value,injected_ns=injected_ns or None,
            fault_seen=shared['fault_seen'].is_set(),requested_gate_reason=REASONS[shared['gate_reason'].value],
            mcu_reason=REASONS[shared['mcu_reason'].value],gate_fault=shared['gate_fault'].is_set(),
            gateway_fault=shared['gateway_fault'].is_set(),watchdog_target_ns=shared['watchdog_target'].value,
            watchdog_wakeup_ns=shared['watchdog_wakeup'].value,
            no_restart=(Physical(shared).epoch is None and shared['effective'].value==0) if cutoff else None,
            cutoff_from_local_injection_ms=(cutoff-injected_ns)/MS if cutoff and injected_ns else None,
            parked_ready=bool(scenario=='parked' and shared['paired'].is_set() and not shared['armed'].is_set() and not shared['positive'].value),
            normal_available=bool(scenario=='normal' and record['positive_control'] and not shared['gateway_fault'].is_set() and not shared['gate_fault'].is_set() and REASONS[shared['gate_reason'].value]=='GREEN_STOP'),
            elapsed_ms=(now()-start_ns)/MS)
    finally:
        stop.set();start.set()
        exits={}
        for role,p in procs.items():
            p.join(3)
            if p.is_alive():p.terminate();p.join(2)
            exits[role]=p.exitcode
        record['process_exits']=exits
        print(json.dumps(record),flush=True)
        serial.close();parent.close();child.close();shared['atomic_page'].close()


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config',required=True);p.add_argument('--duration',type=float,default=18)
    p.add_argument('--scenario',required=True,choices=('normal','cancel','stop_service','stop_topic','permit_pause','bad_mac','replay','stale','wrong_context','clock_bad_tag','ranges_loss','partial_write','blocked_write','credential_revoke','parked','startup_bad_clock'))
    a=p.parse_args()
    if not 5<=a.duration<=40:p.error('finite bench duration 5..40 s required')
    supervise(read_config(a.config),a.duration,a.scenario)

if __name__=='__main__':main()
