"""Finite synthetic caregiver gateway for the E2 disconnected typed bench.

No enrollment or remote ARM; one supervised synthetic goal, immutable 20 Hz
permits, no catch-up/retry/new goal. Never use production keys or an actuator.
"""
import argparse
from dataclasses import replace
import json
from pathlib import Path
import time

from flow_authority import (read_config, Records, qos_profiles, now, MS, PROFILE,
    Pair, CredentialStore, ClockPacket, Context, Grant, Permit, Primitive, uid,
    put_context, put_primitive, convert_context, convert_primitive, binding)


def run(cfg,scenario,duration):
    import rclpy
    from rclpy.context import Context as RosContext
    from rclpy.executors import SingleThreadedExecutor
    from rclpy.signals import SignalHandlerOptions
    from rclpy.action import ActionClient
    from quillo_interfaces_v1.action import ExecutePrimitive
    from quillo_interfaces_v1.msg import MotionPermit, StopRequest, Reason, SafetyMode
    from quillo_interfaces_v1.srv import (PairSession, AuthenticatedClockExchange,
        GetMotionState, GetCapabilities, RequestStop)
    log=Records('edge');ros=RosContext();rclpy.init(context=ros,signal_handler_options=SignalHandlerOptions.NO)
    node=rclpy.create_node('e2_synthetic_caregiver',namespace='/e2_flow_'+cfg['session'].hex(),context=ros)
    executor=SingleThreadedExecutor(context=ros);executor.add_node(node)
    store=CredentialStore(Path(cfg['root'])/'keys')
    pair=Pair(store,cfg['pi_boot'],cfg['edge_boot'],now(),maintenance=True,drive_off=True,
        session=cfg['session'],map_id=cfg['map_id']);pair.challenge=cfg['pair_challenge']
    pq,sq=qos_profiles();clock_calls=0;inject=False
    from std_msgs.msg import UInt64
    positive_controls=[]
    node.create_subscription(UInt64,'lab/positive_control',lambda msg:positive_controls.append(msg.data) if not positive_controls else None,sq)
    def pairing(req,res):
        if pair.paired or not binding(req,pair) or bytes(req.challenge)!=pair.challenge:return res
        _,proof=pair.prove(now())
        pair.accept(bytes(req.pi_proof),proof,now())
        res.accepted=True;res.edge_proof=list(proof);log.add('paired');return res
    def clock(req,res):
        nonlocal clock_calls
        entered=now();clock_calls+=1
        if not binding(req,pair):return res
        try:
            reply,tag=pair.reply(ClockPacket(bytes(req.nonce),req.t0_pi_ns),bytes(req.auth_tag),entered,now(),credential_now=now())
        except (ValueError,PermissionError,OSError):return res
        if (inject and scenario=='clock_bad_tag') or scenario=='startup_bad_clock':
            tag=bytes([tag[0]^1])+tag[1:];log.add('clock_bad_tag_injected',t0_ns=req.t0_pi_ns)
        res.authenticated=True;res.profile=PROFILE;res.credential_epoch=pair.epoch
        res.pi_boot=list(pair.pi_boot);res.edge_boot=list(pair.edge_boot)
        res.authority_session=list(pair.session);res.clock_map_id=list(pair.map_id)
        res.nonce=list(reply.nonce);res.t0_pi_ns=reply.t0;res.t1_edge_rx_ns=reply.t1;res.t2_edge_tx_ns=reply.t2;res.auth_tag=list(tag)
        log.add('clock_reply',t0_ns=req.t0_pi_ns,entry_ns=entered,t2_ns=reply.t2)
        return res
    node.create_service(PairSession,'clock/pair',pairing,qos_profile=sq)
    node.create_service(AuthenticatedClockExchange,'clock/exchange',clock,qos_profile=sq)
    action=ActionClient(node,ExecutePrimitive,'motion/execute_primitive',goal_service_qos_profile=sq,
        result_service_qos_profile=sq,cancel_service_qos_profile=sq,feedback_sub_qos_profile=pq)
    query=node.create_client(GetMotionState,'motion/query_state',qos_profile=sq)
    cap=node.create_client(GetCapabilities,'system/capabilities',qos_profile=sq)
    stop_client=node.create_client(RequestStop,'motion/request_stop',qos_profile=sq)
    pub=node.create_publisher(MotionPermit,'motion/permit',pq)
    stop_pub=node.create_publisher(StopRequest,'motion/stop_request',sq)
    until=time.monotonic()+duration
    def spin(seconds=.002):executor.spin_once(timeout_sec=seconds)
    def wait(future,seconds=4):
        end=min(until,time.monotonic()+seconds)
        while not future.done() and time.monotonic()<end:spin()
        if not future.done():raise TimeoutError('typed operation incomplete')
        return future.result()
    result_record=dict(event='edge_result',scenario=scenario,admitted=False,normal_window_completed=False,
        negative_goals_denied=0,terminal_received=False,old_goal_denied=False,restored_permits_sent=0)
    feedback=[];seq=0;saved=None;first_send=None;last_sent=0
    try:
        print(json.dumps(dict(role='edge',event='ready')),flush=True)
        while time.monotonic()<until and not (query.service_is_ready() and cap.service_is_ready() and action.server_is_ready() and pair.paired):spin(.01)
        response=wait(cap.call_async(GetCapabilities.Request(schema_major=1,schema_minor=0)))
        if not response.compatible or response.capability_bits!=1 or response.role!='e2_disconnected_stub' or response.interface_hash!=cfg['interface_hash']:
            raise ValueError('typed compatibility manifest mismatch')
        if scenario in ('parked','startup_bad_clock'):
            q=wait(query.call_async(GetMotionState.Request()))
            expected=SafetyMode.DISARMED if scenario=='parked' else SafetyMode.FAULT_LATCHED
            while q.status.state.value!=expected and time.monotonic()<until:
                spin(.01);q=wait(query.call_async(GetMotionState.Request()))
            if q.status.state.value!=expected:raise AssertionError('expected parked state absent')
            c=Context(cfg['pi_boot'],cfg['mcu_boot'],cfg['edge_boot'],uid(),uid(),uid(),cfg['session'])
            p=Primitive();stamp=now();g=Grant(c,p,stamp,stamp+5000*MS,cfg['map_id'],uid())
            req=ExecutePrimitive.Goal();put_context(req.context,c);put_primitive(req.primitive,p)
            put_context(req.grant.context,c);put_primitive(req.grant.primitive,p)
            req.grant.issued_edge_steady_ns=stamp;req.grant.admission_deadline_edge_ns=stamp+5000*MS
            req.grant.clock_map_id=list(g.clock_map_id);req.grant.grant_nonce=list(g.nonce)
            req.grant.policy_revision=g.policy_revision;req.grant.caregiver_key_id=g.key_id;req.grant.signature=list(pair.sign_motion(g,now()))
            result_record['fresh_unarmed_goal_denied']=not wait(action.send_goal_async(req)).accepted
            result_record['parked_authenticated']=scenario=='parked'
            result_record['startup_clock_denied']=scenario=='startup_bad_clock'
            park_until=min(until,time.monotonic()+(3.25 if scenario=='parked' else .5))
            while time.monotonic()<park_until:spin(.01)
            return
        c=None
        while time.monotonic()<until:
            response=wait(query.call_async(GetMotionState.Request()))
            try:c=convert_context(response.status.context)
            except ValueError:spin(.01);continue
            if response.status.state.value==SafetyMode.ARMED_IDLE:break
            spin(.01)
        if c is None:raise TimeoutError('no locally armed fresh context')
        p=Primitive();wp=__import__('quillo_interfaces_v1.msg',fromlist=['Primitive']).Primitive();put_primitive(wp,p);p=convert_primitive(wp)
        def goal(valid=True,primitive=p):
            stamp=now();g=Grant(c,primitive,stamp,stamp+5000*MS,cfg['map_id'],uid())
            req=ExecutePrimitive.Goal();put_context(req.context,c);put_primitive(req.primitive,primitive)
            put_context(req.grant.context,c);put_primitive(req.grant.primitive,primitive)
            req.grant.issued_edge_steady_ns=g.issued_edge_ns;req.grant.admission_deadline_edge_ns=g.admission_deadline_edge_ns
            req.grant.clock_map_id=list(g.clock_map_id);req.grant.grant_nonce=list(g.nonce)
            req.grant.policy_revision=g.policy_revision;req.grant.caregiver_key_id=g.key_id
            req.grant.signature=list(pair.sign_motion(g,now()) if valid else b'x'*32)
            return req
        for req in (goal(False),goal(True,replace(p,required_modalities=1))):
            handle=wait(action.send_goal_async(req))
            if handle.accepted:raise AssertionError('unsupported/unauthenticated goal admitted')
            result_record['negative_goals_denied']+=1
        original=goal();handle=wait(action.send_goal_async(original,feedback_callback=lambda x:feedback.append(x.feedback)))
        result_record['admitted']=handle.accepted
        if not handle.accepted:raise AssertionError('positive grant admission failed')
        result_future=handle.get_result_async()
        def send(mode='valid',expected_release=None):
            nonlocal seq,saved,last_sent,first_send
            created=now();seq+=1
            value=Permit(c,seq,created,250,cfg['map_id'],uid())
            if mode=='stale':value=replace(value,created_edge_ns=created-350*MS)
            if mode=='wrong_context':value=replace(value,context=replace(c,goal_id=uid()))
            tag=pair.sign_motion(value,now())
            if mode=='bad_mac':tag=b'x'*32
            value=replace(value,tag=tag)
            msg=MotionPermit();put_context(msg.envelope.context,value.context)
            msg.envelope.seq=value.seq;msg.envelope.created_edge_ns=value.created_edge_ns;msg.envelope.ttl_ms=value.ttl_ms
            msg.envelope.clock_map_id=list(value.clock_map_id);msg.envelope.trace_id=list(value.trace_id)
            msg.key_id=value.key_id;msg.auth_tag=list(value.tag)
            if mode=='replay' and saved is not None:msg=saved
            entered=now();pub.publish(msg);returned=now()
            if saved is None:saved=msg
            if first_send is None:
                from rclpy.serialization import serialize_message
                result_record['permit_cdr_bytes']=len(serialize_message(msg))
                first_send=created
            last_sent=created
            log.add('permit_publish',seq=msg.envelope.seq,created_ns=msg.envelope.created_edge_ns,
                mode=mode,entry_ns=entered,returned_ns=returned,expected_release_ns=expected_release)
        send(expected_release=now());next_send=now()+50*MS
        injected_at=None;restored=False;stop_called=False;window_end=None
        while time.monotonic()<until:
            spin(.001);stamp=now()
            # Eligible receiver feedback must demonstrate an executing goal with
            # a supervisor-observed positive-control marker. It grants no authority.
            # The supervisor independently requires a
            # 250 ms continuously positive numeric control before local faults.
            receiver_positive=bool(positive_controls)
            if positive_controls:result_record['positive_control_receiver_ns']=positive_controls[0]
            if receiver_positive and injected_at is None:
                if scenario in ('permit_pause','bad_mac','replay','stale','wrong_context','clock_bad_tag'):
                    inject=True;injected_at=stamp;log.add('fault_begin',scenario=scenario)
                elif scenario in ('cancel','stop_service','stop_topic'):
                    injected_at=stamp
                    if scenario=='cancel':
                        cancel_response=wait(handle.cancel_goal_async());result_record['cancel_accepted']=bool(cancel_response.goals_canceling)
                    elif scenario=='stop_service':
                        req=RequestStop.Request(request_id=list(uid()),reason=Reason(value=Reason.GREEN_STOP))
                        result_record['stop_accepted']=wait(stop_client.call_async(req)).inhibit_requested
                        result_record['duplicate_stop_accepted']=wait(stop_client.call_async(req)).inhibit_requested
                    else:
                        stop_pub.publish(StopRequest(request_id=list(uid()),target_robot_boot=list(c.robot_boot),reason=Reason(value=Reason.GREEN_STOP)))
                    log.add('stop_requested',scenario=scenario)
                elif scenario=='normal' and first_send is not None and stamp-first_send>=2000*MS:
                    result_record['normal_window_completed']=True;window_end=stamp
                    req=RequestStop.Request(request_id=list(uid()),reason=Reason(value=Reason.GREEN_STOP))
                    result_record['planned_stop_accepted']=wait(stop_client.call_async(req)).inhibit_requested
                    stop_called=True;log.add('normal_window_end');injected_at=stamp
            if injected_at is not None and stamp-injected_at>=600*MS and not restored:
                inject=False;restored=True;log.add('input_restored')
            if stamp>=next_send:
                if not (inject and scenario=='permit_pause'):
                    mode=scenario if inject and scenario in ('bad_mac','replay','stale','wrong_context') else 'valid'
                    send(mode,expected_release=next_send)
                    if restored:result_record['restored_permits_sent']+=1
                else:log.add('permit_omitted',expected_release_ns=next_send)
                # No catch-up bursts; scheduled slots skipped remain observable.
                missed=max(0,(stamp-next_send)//(50*MS));next_send+=(missed+1)*50*MS
                if missed:log.add('generator_miss',slots=missed)
            if result_future.done() and (injected_at is None or stamp-injected_at>=1000*MS):break
        if result_future.done():
            envelope=result_future.result();res=envelope.result
            result_record.update(terminal_received=True,terminal=res.terminal,reason=res.reason.value,
                stopped_confirmed=res.stopped_confirmed,action_status=envelope.status)
            # Already admitted bytes and even a freshly signed old-epoch grant
            # must fail after retirement, without any local ARM/replacement.
            result_record['old_goal_denied']=not wait(action.send_goal_async(original)).accepted
            result_record['fresh_old_epoch_goal_denied']=not wait(action.send_goal_async(goal())).accepted
            q=wait(query.call_async(GetMotionState.Request(goal_id=list(c.goal_id))))
            result_record['state_after']=q.status.state.value
        result_record.update(window_end_ns=window_end,feedback=len(feedback),emitted=seq,clock_calls=clock_calls,
            fault_started=injected_at is not None and scenario!='normal',restored=restored)
    except Exception as error:
        result_record.update(error=type(error).__name__,detail=str(error))
    finally:
        print(json.dumps(result_record),flush=True)
        action.destroy();executor.shutdown();executor.remove_node(node);node.destroy_node();ros.try_shutdown();log.finish()


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--config',required=True)
    p.add_argument('--scenario',required=True);p.add_argument('--duration',type=float,default=25)
    a=p.parse_args()
    if not 5<=a.duration<=45:p.error('finite bench only')
    run(read_config(a.config),a.scenario,a.duration)

if __name__=='__main__':main()
