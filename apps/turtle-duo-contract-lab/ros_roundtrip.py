"""Two-process Jazzy contract scenarios, only inside the isolated lab container.

This is a test adapter, NOT a robot node or remotely accessible service.
Both peers use a synthetic secret and a virtual fixture clock.
"""
import json
import os
from pathlib import Path
import sys
import struct
import threading
import time
from dataclasses import fields, replace

from lab.contracts import Context, Grant, Permit, Primitive, MS, mac, uid
from lab.rig import Rig

NS = "/quillo/contract_lab_r1"
SCENARIO = sys.argv[2] if len(sys.argv)>2 else "cancel"
FIXTURE = Path("/tmp/quillo-lab-fixture-"+SCENARIO+".json")


def guard():
    if (sys.platform != "linux" or os.environ.get("QUILLO_ISOLATED_LAB") != "1"
            or os.environ.get("ROS_DOMAIN_ID") != "187"
            or os.environ.get("ROS_LOCALHOST_ONLY") != "1"
            or set(os.listdir("/sys/class/net")) != {"lo"}):
        raise SystemExit("REFUSED: run exclusively via run_jazzy.sh (--network none)")


def convert_context(msg):
    value=Context(*(bytes(getattr(msg,f.name)) for f in fields(Context)))
    if not value.valid():
        raise ValueError("invalid motion context")
    return value


def put_context(msg,c):
    for f in fields(Context):
        setattr(msg,f.name,list(getattr(c,f.name)))


def convert_primitive(msg):
    value=Primitive(*(getattr(msg,f.name) for f in fields(Primitive)))
    if not value.valid():
        raise ValueError("unsupported or invalid primitive")
    return value


def put_primitive(msg,p):
    for f in fields(Primitive):
        value=getattr(p,f.name)
        if f.name in ("distance_m","angle_rad","max_v_m_s","max_omega_rad_s"):
            value=struct.unpack("<f",struct.pack("<f",value))[0]
        setattr(msg,f.name,value)


def convert_grant(msg):
    return Grant(convert_context(msg.context),convert_primitive(msg.primitive),
                 msg.issued_edge_steady_ns,msg.admission_deadline_edge_ns,
                 bytes(msg.clock_map_id),bytes(msg.grant_nonce),
                 msg.policy_revision,msg.caregiver_key_id,bytes(msg.signature))


def convert_permit(msg):
    e=msg.envelope
    value=Permit(convert_context(e.context),e.seq,e.created_edge_ns,e.ttl_ms,
                 bytes(e.clock_map_id),bytes(e.trace_id),msg.key_id,bytes(msg.auth_tag))
    value.canonical()  # Explicit scalar/bounds checks; generated setters are not an admission gate.
    return value


def binding(message,pair):
    return (message.profile==PROFILE_VALUE and message.credential_epoch==pair.epoch
            and bytes(message.pi_boot)==pair.pi_boot and bytes(message.edge_boot)==pair.edge_boot
            and bytes(message.authority_session)==pair.session and bytes(message.clock_map_id)==pair.map_id)


from lab.security import PROFILE as PROFILE_VALUE


def main(role):
    guard()
    import rclpy
    from rclpy.action import ActionClient, ActionServer, CancelResponse, GoalResponse
    from rclpy.callback_groups import ReentrantCallbackGroup
    from rclpy.duration import Duration
    from rclpy.executors import MultiThreadedExecutor
    from rclpy.qos import QoSProfile, ReliabilityPolicy, DurabilityPolicy, HistoryPolicy, LivelinessPolicy
    from quillo_interfaces_v1.action import ExecutePrimitive
    from quillo_interfaces_v1.msg import MotionPermit, MotionStatus, Reason, SafetyMode, StopRequest
    from quillo_interfaces_v1.srv import RequestStop, GetMotionState, GetCapabilities, PairSession, AuthenticatedClockExchange as ClockExchange
    from lab.contracts import MAJOR, MINOR
    from lab.security import CredentialStore, Pair, ClockPacket, PROFILE

    qos = QoSProfile(history=HistoryPolicy.KEEP_LAST,depth=1,
                     reliability=ReliabilityPolicy.BEST_EFFORT,
                     durability=DurabilityPolicy.VOLATILE,
                     liveliness=LivelinessPolicy.AUTOMATIC,
                     liveliness_lease_duration=Duration(nanoseconds=150*MS),
                     deadline=Duration(nanoseconds=100*MS),
                     lifespan=Duration(nanoseconds=250*MS))
    service_qos=QoSProfile(depth=8,reliability=ReliabilityPolicy.RELIABLE,
                           durability=DurabilityPolicy.VOLATILE,liveliness=LivelinessPolicy.AUTOMATIC)
    status_qos=QoSProfile(depth=1,reliability=ReliabilityPolicy.RELIABLE,
                          durability=DurabilityPolicy.TRANSIENT_LOCAL,liveliness=LivelinessPolicy.AUTOMATIC)
    from rclpy.signals import SignalHandlerOptions
    rclpy.init(signal_handler_options=SignalHandlerOptions.NO if role=="server" else SignalHandlerOptions.ALL)
    node = rclpy.create_node("mock_pi" if role=="server" else "mock_edge",namespace=NS)
    try:
        if role=="server":
            rig=Rig()
            lock=threading.RLock()
            group=ReentrantCallbackGroup()
            origin=time.monotonic_ns()
            initial=rig.elapsed
            # Ephemeral test fixture, private container scratch only. No real credentials.
            store=CredentialStore(Path("/tmp")/("quillo-credential-"+SCENARIO))
            store.provision(rig.pt,60_000*MS,maintenance=True,drive_off=True)
            pair=Pair(store,rig.pi.boot,rig.edge.boot,rig.pt,maintenance=True,drive_off=True,
                      session=rig.edge.session,map_id=rig.map_id)
            rig.edge.key=store.key(store.active,rig.pt)
            rig.pi.key=None  # No legacy verification key at an E1 endpoint.
            rig.pi.motion_verifier=pair.verify_motion
            rig.pi.authority_freshness=pair.freshness_deadline
            rig.arm()  # Local virtual fixture, after OFF-only credential setup.
            c=Context(rig.pi.boot,rig.mcu.boot,rig.edge.boot,rig.hw.epoch,uid(),uid(),rig.edge.session)
            rig.pi.map=None  # No motion map from the old in-memory clock fixture.
            fixture={"pair_challenge":pair.challenge.hex(),"credential_dir":str(store.directory),"context":[x.hex() for x in vars(c).values()],
                     "map":rig.map_id.hex(),"origin":origin,"edge":rig.et}
            temp=FIXTURE.with_suffix(".tmp")
            fd=os.open(str(temp),os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
            with os.fdopen(fd,"w") as f: json.dump(fixture,f)
            os.replace(temp,FIXTURE)
            last_send=0
            started=None
            stop_ids=[]
            status_seq=0
            clock_future=None
            clock_request=None
            clock_checked=False
            trust_failed=False
            pair_future=None
            pair_pi_proof=None
            next_clock=0
            pair_client=node.create_client(PairSession,"clock/pair",qos_profile=service_qos,callback_group=group)
            clock_client=node.create_client(ClockExchange,"clock/exchange",qos_profile=service_qos,callback_group=group)

            def status(gid=None):
                nonlocal status_seq
                msg=MotionStatus()
                status_seq+=1
                msg.meta.schema_minor=MINOR
                msg.meta.source_boot=list(rig.pi.boot)
                msg.meta.stream_seq=status_seq
                msg.meta.capture_steady_ns=rig.pt
                msg.meta.valid_for_ms=300
                msg.meta.capture_valid=True
                msg.state.value=getattr(SafetyMode,rig.pi.state,SafetyMode.UNKNOWN)
                msg.reason.value=getattr(Reason,rig.pi.reason,Reason.INTERNAL_ERROR)
                if rig.pi.grant:
                    put_context(msg.context,rig.pi.grant.context)
                    msg.active_primitive=MotionStatus.FORWARD_SEGMENT
                elif gid==c.goal_id:
                    put_context(msg.context,c)
                msg.stopped_confirmed=bool(rig.mcu.stop_confirmable and rig.mcu.output==0 and rig.hw.epoch is None)
                msg.last_permit_age_upper_ms=min(65535,max(0,(rig.pt-rig.pi.last_valid_permit)//MS)) if rig.pi.last_valid_permit is not None else 65535
                return msg

            status_pub=node.create_publisher(MotionStatus,"motion/status",qos)

            def step():
                nonlocal last_send,clock_future,clock_request,clock_checked,pair_future,pair_pi_proof,next_clock,trust_failed
                with lock:
                    delta=(initial+time.monotonic_ns()-origin-rig.elapsed)//MS
                    if SCENARIO=="complete" and started is not None and rig.pt-started>=300*MS:
                        rig.evidence_args["traveled_m"]=c_primitive.distance_m
                    if delta>=50 and rig.pi.grant:
                        print(json.dumps({"test":"ros_execution_gap","scenario":SCENARIO,
                            "advance_ms":delta,"lease_remaining_before_advance_ms":(rig.mcu.lease-rig.mt)/MS,
                            "last_send_age_ms":(rig.pt-last_send)/MS}),flush=True)
                    if delta>0: rig.advance(delta,clock=False)
                    if pair_future is None and pair_client.service_is_ready():
                        pair_pi_proof,_=pair.prove(rig.pt)
                        request=PairSession.Request(profile=PROFILE,credential_epoch=pair.epoch,
                            pi_boot=list(pair.pi_boot),edge_boot=list(pair.edge_boot),
                            authority_session=list(pair.session),clock_map_id=list(pair.map_id),
                            challenge=list(pair.challenge),pi_proof=list(pair_pi_proof))
                        pair_future=pair_client.call_async(request)
                    if pair_future is not None and pair_future.done() and not pair.paired and not trust_failed:
                        response=pair_future.result()
                        assert response.accepted
                        pair.accept(pair_pi_proof,bytes(response.edge_proof),rig.pt)
                    if pair.paired and not trust_failed and clock_future is None and rig.pt>=next_clock and clock_client.service_is_ready():
                        packet,tag=pair.begin(rig.pt)
                        clock_request=ClockExchange.Request(profile=PROFILE,credential_epoch=pair.epoch,
                            pi_boot=list(pair.pi_boot),edge_boot=list(pair.edge_boot),
                            authority_session=list(pair.session),clock_map_id=list(pair.map_id),
                            nonce=list(packet.nonce),t0_pi_ns=packet.t0,auth_tag=list(tag))
                        clock_future=clock_client.call_async(clock_request)
                    if clock_future is not None and clock_future.done():
                        reply=clock_future.result()
                        try:
                            if not reply.authenticated or not binding(reply,pair):
                                raise PermissionError("clock response binding")
                            packet=ClockPacket(bytes(reply.nonce),reply.t0_pi_ns,reply.t1_edge_rx_ns,reply.t2_edge_tx_ns)
                            mapping=pair.finish(packet,bytes(reply.auth_tag),rig.pt)
                            if not rig.pi.set_mapping(mapping,rig.pt,rig.mt):
                                raise ValueError("clock map continuity")
                            clock_checked=True
                            next_clock=rig.pt+500*MS
                            print(json.dumps({"test":"authenticated_clock_exchange","scenario":SCENARIO,
                                              "direction":"pi_to_edge","pass":True,"installs_authorization_map":True}),flush=True)
                        except (PermissionError,ValueError):
                            pair.close();rig.pi.map=None;trust_failed=True
                            rig.pi.stop("CLOCK_INVALID",rig.pt,rig.mt)
                        clock_future=None
                    if clock_checked and not trust_failed:
                        try:
                            pair.check(rig.pt)
                        except PermissionError:
                            rig.pi.map=None;trust_failed=True
                            rig.pi.stop("CLOCK_INVALID",rig.pt,rig.mt)
                    if rig.pi.grant and rig.pi.last_permit_seq and rig.pt-last_send>=50*MS:
                        rig.send(); last_send=rig.pt

            def permit(msg):
                with lock:
                    step()
                    from lab.qos_contract import compatible
                    from ros_qos_checks import profile_spec
                    writers=node.get_publishers_info_by_topic(NS+"/motion/permit")
                    if not writers or any(not compatible(profile_spec(writer.qos_profile),profile_spec(qos)) for writer in writers):
                        if rig.pi.grant:
                            rig.pi.stop("PROTOCOL_INVALID",rig.pt,rig.mt)
                        return
                    try:
                        value=convert_permit(msg)
                        before=rig.pi.permit_deadline
                        accepted=rig.pi.permit(value,rig.pt,rig.mt)
                        if SCENARIO=="auth_profile" and value.seq==2**63:
                            passed=bool(rig.pi.grant and rig.mcu.output>0 and not accepted and before==rig.pi.permit_deadline)
                            print(json.dumps({"test":"ros_legacy_permit","pass":passed,
                                              "deadline_unchanged":before==rig.pi.permit_deadline}),flush=True)
                            assert passed
                    except (ValueError,TypeError,AttributeError,OverflowError):
                        pass  # Invalid input cannot renew a deadline or escape the callback.

            c_primitive=Primitive()

            def goal(request):
                nonlocal started, c_primitive
                with lock:
                    step()
                    try:
                        ok=rig.pi.admit(convert_grant(request.grant),convert_primitive(request.primitive),
                                        convert_context(request.context),rig.pt,rig.mt)
                    except (ValueError,TypeError,AttributeError,OverflowError):
                        ok=False
                    if ok:
                        started=rig.pt
                        c_primitive=convert_primitive(request.primitive)
                    return GoalResponse.ACCEPT if ok else GoalResponse.REJECT

            def cancel(handle):
                with lock:
                    step()
                    ok=rig.pi.cancel(bytes(handle.request.context.goal_id),rig.pt,rig.mt)
                    return CancelResponse.ACCEPT if ok else CancelResponse.REJECT

            def execute(handle):
                gid=bytes(handle.request.context.goal_id)
                until=time.monotonic()+12
                last_feedback=0
                while time.monotonic()<until:
                    with lock:
                        result=next((x for x in rig.pi.results if x[0]==gid),None)
                        if result:
                            _,term,reason,confirmed=result
                            response=ExecutePrimitive.Result()
                            response.terminal={"SUCCEEDED":0,"CANCELLED":1,"ABORTED":2}[term]
                            response.reason.value=getattr(Reason,reason,Reason.INTERNAL_ERROR)
                            response.stopped_confirmed=confirmed
                            response.elapsed_ms=max(0,(rig.pt-started)//MS)
                            assert clock_checked,"typed Pi-to-edge clock service not exercised"
                            assert any(row[1]>0 for row in rig.mcu.audit),"scenario never exercised positive synthetic output"
                            assert rig.mcu.output==0 and rig.hw.epoch is None,"terminal output/latch not safe"
                            if term=="CANCELLED" and SCENARIO in ("cancel","fractional") and not handle.is_cancel_requested:
                                pass  # wait for action state transition
                            else:
                                if term=="CANCELLED" and handle.is_cancel_requested:
                                    if not rig.mcu.audit:
                                        response.terminal=2; response.reason.value=26
                                        handle.abort()
                                    else:
                                        handle.canceled()
                                elif term=="SUCCEEDED":
                                    handle.succeed()
                                else:
                                    response.terminal=ExecutePrimitive.Result.ABORTED
                                    handle.abort()
                                print(json.dumps({"test":"action_terminal","scenario":SCENARIO,"terminal":term,
                                      "reason":reason,"audit_count":len(rig.mcu.audit),
                                      "nonzero_audit":any(row[1]>0 for row in rig.mcu.audit),
                                      "effective_output_zero":rig.mcu.output==0,"latch_cleared":rig.hw.epoch is None}),flush=True)
                                return response
                        elif rig.pi.grant and time.monotonic()-last_feedback>=.1:
                            last_feedback=time.monotonic()
                            feedback=ExecutePrimitive.Feedback()
                            feedback.status=status(gid)
                            feedback.remaining_ms=max(0,(rig.pi.goal_deadline-rig.pt)//MS)
                            feedback.remaining_distance_m=rig.pi.grant.primitive.distance_m
                            handle.publish_feedback(feedback)
                    time.sleep(.02)
                with lock: rig.pi.stop("INTERNAL_ERROR",rig.pt,rig.mt)
                handle.abort()
                return ExecutePrimitive.Result(terminal=2)

            def stop(req,res):
                with lock:
                    step()
                    request_id=bytes(req.request_id)
                    if any(request_id) and request_id not in stop_ids:
                        if SCENARIO=="unknown_stop":
                            rig.mcu.stop_confirmable=False
                        reason=next((name for name in dir(Reason) if name.isupper() and getattr(Reason,name)==req.reason.value),"INTERNAL_ERROR")
                        if reason in ("COMPLETE","NONE"):
                            reason="PROTOCOL_INVALID"  # An inhibit requester cannot declare successful completion.
                        rig.pi.stop(reason,rig.pt,rig.mt)
                        stop_ids.append(request_id)
                        del stop_ids[:-16]
                    res.accepted=any(request_id)
                    res.inhibit_requested=any(request_id)
                    res.status=status(c.goal_id)
                    return res

            def stop_topic(msg):
                if bytes(msg.target_robot_boot)==rig.pi.boot:
                    req=RequestStop.Request(request_id=msg.request_id,reason=msg.reason)
                    stop(req,RequestStop.Response())

            def query(req,res):
                with lock:
                    step()
                    gid=bytes(req.goal_id)
                    if any(gid) and gid!=c.goal_id:
                        res.status=MotionStatus()
                        res.status.state.value=SafetyMode.UNKNOWN
                        res.status.reason.value=Reason.WRONG_CONTEXT
                    else:
                        res.status=status(gid)
                    return res

            def capabilities(req,res):
                res.robot_boot=list(rig.pi.boot); res.mcu_boot=list(rig.mcu.boot); res.edge_boot=list(rig.edge.boot)
                res.compatible=req.schema_major==MAJOR and req.schema_minor==MINOR
                res.role="isolated_mock_pi"; res.capability_bits=1
                put_primitive(res.bounds,Primitive())
                res.configuration_revision="synthetic-v1"
                # Fingerprint of the generated-hash/CDR manifest, not an individual ROS type hash.
                import hashlib
                manifest=json.loads(Path("/tmp/pi-types.json").read_text())
                identity={name:manifest[name] for name in ("package_version","generated_hashes")}
                res.interface_hash=hashlib.sha256(json.dumps(identity,sort_keys=True).encode()).hexdigest()
                return res

            node.create_service(GetMotionState,"motion/query_state",query,callback_group=group,qos_profile=service_qos)
            node.create_service(GetCapabilities,"system/capabilities",capabilities,callback_group=group,qos_profile=service_qos)
            node.create_subscription(StopRequest,"motion/stop_request",stop_topic,
                QoSProfile(depth=4,reliability=ReliabilityPolicy.RELIABLE,lifespan=Duration(nanoseconds=250*MS)),callback_group=group)
            node.create_timer(.1,lambda:status_pub.publish(status()),callback_group=group)

            node.create_subscription(MotionPermit,"motion/permit",permit,qos,callback_group=group)
            node.create_service(RequestStop,"motion/request_stop",stop,callback_group=group,qos_profile=service_qos)
            server=ActionServer(node,ExecutePrimitive,"motion/execute_primitive",execute,
                                goal_callback=goal,cancel_callback=cancel,callback_group=group,
                                goal_service_qos_profile=service_qos,result_service_qos_profile=service_qos,
                                cancel_service_qos_profile=service_qos,feedback_pub_qos_profile=qos,
                                status_pub_qos_profile=status_qos,result_timeout=2)
            node.create_timer(.01,step,callback_group=group)
            exec_=MultiThreadedExecutor(num_threads=3)
            exec_.add_node(node)
            import signal
            shutdown=threading.Event()
            signal.signal(signal.SIGTERM,lambda *_:shutdown.set())
            signal.signal(signal.SIGINT,lambda *_:shutdown.set())
            try:
                while not shutdown.is_set():
                    exec_.spin_once(timeout_sec=.05)
            finally:
                with lock:
                    if rig.pi.grant:
                        rig.pi.stop("INTERNAL_ERROR",rig.pt,rig.mt)
                from lab.ros_lifecycle import quiesce
                quiesce(node,exec_)
                server.destroy()
                print(json.dumps({"test":"clean_teardown","scenario":SCENARIO,"pass":True}),flush=True)
        elif role=="client":
            # Wait for the isolated peer, not a physical robot or network discovery outside container.
            until=time.monotonic()+10
            while not FIXTURE.exists() and time.monotonic()<until: time.sleep(.05)
            data=json.loads(FIXTURE.read_text())
            c=Context(*(bytes.fromhex(x) for x in data["context"]))
            store=CredentialStore(data["credential_dir"])
            key=store.key(store.active,data["edge"]-603*MS); mid=bytes.fromhex(data["map"])
            def edge_now(): return data["edge"]+time.monotonic_ns()-data["origin"]
            store=CredentialStore(data["credential_dir"])
            pair=Pair(store,c.robot_boot,c.edge_boot, data["edge"]-603*MS,
                      maintenance=True,drive_off=True,session=c.authority_session,map_id=mid)
            pair.challenge=bytes.fromhex(data["pair_challenge"])
            def pairing(req,res):
                if not binding(req,pair) or bytes(req.challenge)!=pair.challenge or pair.paired:
                    return res
                _,edge_proof=pair.prove(edge_now()-603*MS)
                try:
                    pair.accept(bytes(req.pi_proof),edge_proof,edge_now()-603*MS)
                except PermissionError:
                    return res
                res.accepted=True;res.edge_proof=list(edge_proof)
                return res
            clock_calls=0
            def clock(req,res):
                nonlocal clock_calls
                clock_calls+=1
                if not binding(req,pair):
                    return res
                packet=ClockPacket(bytes(req.nonce),req.t0_pi_ns)
                try:
                    reply,tag=pair.reply(packet,bytes(req.auth_tag),edge_now(),edge_now(),
                                         credential_now=edge_now()-603*MS)
                except (PermissionError,ValueError):
                    return res
                res.authenticated=True;res.profile=PROFILE;res.credential_epoch=pair.epoch
                res.pi_boot=list(pair.pi_boot);res.edge_boot=list(pair.edge_boot)
                res.authority_session=list(pair.session);res.clock_map_id=list(pair.map_id)
                res.nonce=list(reply.nonce);res.t0_pi_ns=reply.t0
                res.t1_edge_rx_ns=reply.t1;res.t2_edge_tx_ns=reply.t2;res.auth_tag=list(tag)
                if clock_calls>=2 and SCENARIO=="clock_bad_tag":
                    res.auth_tag[0]^=1
                if clock_calls>=2 and SCENARIO=="clock_wrong_session":
                    res.authority_session=list(uid())
                return res
            node.create_service(PairSession,"clock/pair",pairing,qos_profile=service_qos)
            node.create_service(ClockExchange,"clock/exchange",clock,qos_profile=service_qos)
            def wait(future,timeout=4):
                rclpy.spin_until_future_complete(node,future,timeout_sec=timeout)
                assert future.done(), "ROS operation timed out"
                return future.result()
            action=ActionClient(node,ExecutePrimitive,"motion/execute_primitive",
                                goal_service_qos_profile=service_qos,result_service_qos_profile=service_qos,
                                cancel_service_qos_profile=service_qos,feedback_sub_qos_profile=qos,
                                status_sub_qos_profile=status_qos)
            pub=node.create_publisher(MotionPermit,"motion/permit",qos)
            assert action.wait_for_server(timeout_sec=5)
            until=time.monotonic()+5
            while not pair.paired and time.monotonic()<until:
                rclpy.spin_once(node,timeout_sec=.01)
            assert pair.paired
            # Process the first authenticated clock RPC before sending any grants.
            until=time.monotonic()+.2
            while time.monotonic()<until:
                rclpy.spin_once(node,timeout_sec=.01)
            wire_primitive=__import__("quillo_interfaces_v1.msg",fromlist=["Primitive"]).Primitive()
            source_primitive=replace(Primitive(),distance_m=.1,max_v_m_s=.04) if SCENARIO=="fractional" else Primitive()
            put_primitive(wire_primitive,source_primitive)
            p=convert_primitive(wire_primitive)
            def request(valid):
                goal=ExecutePrimitive.Goal()
                put_context(goal.context,c); put_primitive(goal.primitive,p)
                put_context(goal.grant.context,c); put_primitive(goal.grant.primitive,p)
                # Round-trip float32 before signing; this primitive uses exact f32 values.
                created=edge_now()
                grant=Grant(c,p,created,created+5000*MS,mid,uid())
                g=goal.grant
                g.issued_edge_steady_ns=created; g.admission_deadline_edge_ns=grant.admission_deadline_edge_ns
                g.clock_map_id=list(mid); g.grant_nonce=list(grant.nonce)
                g.policy_revision=grant.policy_revision; g.caregiver_key_id=grant.key_id
                g.signature=list(mac(key,grant) if valid=="legacy" else pair.sign_motion(grant,edge_now()-603*MS) if valid else b"x"*32)
                return goal
            assert not wait(action.send_goal_async(request(False))).accepted
            assert not wait(action.send_goal_async(request("legacy"))).accepted, "legacy grant downgrade admitted"
            for kind in (float("nan"),float("inf")):
                invalid=request(True); invalid.primitive.distance_m=kind
                assert not wait(action.send_goal_async(invalid)).accepted
            invalid=request(True); invalid.primitive.kind=99
            assert not wait(action.send_goal_async(invalid)).accepted
            wrong=request(True); wrong.context.goal_id=list(uid())
            assert not wait(action.send_goal_async(wrong)).accepted
            for major,minor,compatible in ((MAJOR,MINOR,True),(MAJOR+1,MINOR,False),(MAJOR,MINOR+1,False)):
                cap=node.create_client(GetCapabilities,"system/capabilities",qos_profile=service_qos)
                assert cap.wait_for_service(timeout_sec=3)
                response=wait(cap.call_async(GetCapabilities.Request(schema_major=major,schema_minor=minor)))
                assert response.compatible==compatible and response.role=="isolated_mock_pi"
                assert convert_primitive(response.bounds).valid()
                node.destroy_client(cap)
            feedback=[]
            original_request=request(True)
            handle=wait(action.send_goal_async(original_request,feedback_callback=lambda msg: feedback.append(msg.feedback)))
            assert handle.accepted
            permit_seq=0
            saved_permit=None
            def publish_permit(legacy=False):
                nonlocal permit_seq,saved_permit
                if not legacy: permit_seq+=1
                value=Permit(c, (2**63 if legacy else permit_seq),edge_now(),250,mid,uid())
                msg=MotionPermit()
                put_context(msg.envelope.context,c)
                msg.envelope.seq=value.seq;msg.envelope.created_edge_ns=value.created_edge_ns
                msg.envelope.ttl_ms=value.ttl_ms;msg.envelope.clock_map_id=list(mid)
                msg.envelope.trace_id=list(value.trace_id)
                msg.key_id=value.key_id;msg.auth_tag=list(mac(key,value) if legacy else pair.sign_motion(value,edge_now()-603*MS))
                if not legacy:saved_permit=msg
                pub.publish(msg)
            publish_permit()
            permit_timer=node.create_timer(.05,lambda:publish_permit())
            assert not wait(action.send_goal_async(request(True))).accepted,"busy goal admitted"
            until=time.monotonic()+.4
            while time.monotonic()<until:
                rclpy.spin_once(node,timeout_sec=.01)
            pub.publish(saved_permit)  # same sequence cannot extend authorization
            if SCENARIO=="auth_profile":
                publish_permit(legacy=True)
                # Subsequent genuine low-sequence permits must sustain the goal.
                until=time.monotonic()+.4
                while time.monotonic()<until:
                    rclpy.spin_once(node,timeout_sec=.01)
            if SCENARIO=="expiry":
                permit_timer.cancel()
            if SCENARIO=="credential_revoked":
                permit_timer.cancel()
                store.revoke()
            stop_client=node.create_client(RequestStop,"motion/request_stop",qos_profile=service_qos)
            assert stop_client.wait_for_service(timeout_sec=3)
            if SCENARIO=="qos_mismatch":
                bad_pub=node.create_publisher(MotionPermit,"motion/permit",QoSProfile(depth=1,
                    reliability=ReliabilityPolicy.BEST_EFFORT,deadline=Duration(nanoseconds=1000*MS)))
                until=time.monotonic()+3
                while bad_pub.get_subscription_count()<1 and time.monotonic()<until:
                    rclpy.spin_once(node,timeout_sec=.01)
                assert bad_pub.get_subscription_count()>=1
                bad_pub.publish(saved_permit)
            if SCENARIO in ("cancel","fractional","auth_profile"):
                response=wait(handle.cancel_goal_async())
                if not response.goals_canceling:
                    print(json.dumps({"test":"cancel_precondition_failure","scenario":SCENARIO,
                        "pass":False,"client_goal_status":handle.status,
                        "detail":"cancel was not admitted; correlate server terminal reason, not teardown warnings"}),flush=True)
                assert response.goals_canceling,"cancel not admitted"
            elif SCENARIO in ("stop_service","unknown_stop","stop_false_complete"):
                req=RequestStop.Request(request_id=list(uid()),reason=Reason(value=Reason.COMPLETE if SCENARIO=="stop_false_complete" else Reason.GREEN_STOP))
                response=wait(stop_client.call_async(req))
                assert response.inhibit_requested
                assert response.status.stopped_confirmed==(SCENARIO!="unknown_stop")
                duplicate=wait(stop_client.call_async(req))
                assert duplicate.inhibit_requested
            elif SCENARIO=="stop_topic":
                stop_pub=node.create_publisher(StopRequest,"motion/stop_request",QoSProfile(depth=4,reliability=ReliabilityPolicy.RELIABLE))
                until=time.monotonic()+3
                while stop_pub.get_subscription_count()<1 and time.monotonic()<until:
                    rclpy.spin_once(node,timeout_sec=.02)
                assert stop_pub.get_subscription_count()>=1
                msg=StopRequest(request_id=list(uid()),target_robot_boot=list(c.robot_boot),reason=Reason(value=Reason.GREEN_STOP))
                stop_pub.publish(msg)
            result_envelope=wait(handle.get_result_async())
            result=result_envelope.result
            permit_timer.cancel()
            expected={"cancel":1,"fractional":1,"auth_profile":1,"complete":0}.get(SCENARIO,2)
            assert result.terminal==expected,(SCENARIO,result)
            assert result_envelope.status=={"cancel":5,"fractional":5,"auth_profile":5,"complete":4}.get(SCENARIO,6)
            assert result.stopped_confirmed==(SCENARIO!="unknown_stop")
            if SCENARIO=="unknown_stop":
                assert result.reason.value==Reason.STATUS_UNKNOWN
            if SCENARIO in ("qos_mismatch","stop_false_complete"):
                assert result.reason.value==Reason.PROTOCOL_INVALID
            if SCENARIO in ("stop_service","stop_topic"):
                assert result.reason.value==Reason.GREEN_STOP,"lease expiry cannot count as a typed-stop pass"
            if SCENARIO in ("cancel","fractional","auth_profile"):
                assert result.reason.value==Reason.CANCELLED
            if SCENARIO=="complete":
                assert result.reason.value==Reason.COMPLETE
            if SCENARIO in ("clock_bad_tag","clock_wrong_session","credential_revoked"):
                assert result.reason.value==Reason.CLOCK_INVALID
            if SCENARIO=="expiry":
                assert result.reason.value in (Reason.SERIAL_LOSS,Reason.STALE_PERMIT)
            assert result.elapsed_ms>0
            assert feedback,"no action feedback received"
            pub.publish(saved_permit)  # terminal context cannot restart through permit replay
            assert not wait(action.send_goal_async(original_request)).accepted,"replay rearmed"
            state_client=node.create_client(GetMotionState,"motion/query_state",qos_profile=service_qos)
            assert state_client.wait_for_service(timeout_sec=3)
            state=wait(state_client.call_async(GetMotionState.Request(goal_id=list(c.goal_id)))).status
            assert state.state.value in (SafetyMode.DISARMED,SafetyMode.FAULT_LATCHED)
            assert state.stopped_confirmed==(SCENARIO!="unknown_stop")
            unknown=wait(state_client.call_async(GetMotionState.Request(goal_id=list(uid())))).status
            assert unknown.state.value==SafetyMode.UNKNOWN and not unknown.stopped_confirmed
            for name,types in node.get_topic_names_and_types():
                assert not name.endswith(("/cmd_vel","/motor_command","/arm")),name
            print(json.dumps({"test":"ros_roundtrip","scenario":SCENARIO,"pass":True,
                              "action_status":result_envelope.status,"reason":result.reason.value,
                              "feedback_samples":len(feedback),"services":5}),flush=True)
            if SCENARIO!="cancel":
                for _ in range(10):
                    rclpy.spin_once(node,timeout_sec=.01)
                action.destroy()
                return
            from ros_qos_checks import run as run_qos
            run_qos(node)
            for _ in range(10):
                rclpy.spin_once(node,timeout_sec=.01)
            action.destroy()

        else:
            raise ValueError(role)
    finally:
        node.executor=None
        node.destroy_node()
        rclpy.try_shutdown()


if __name__=="__main__":
    main(sys.argv[1])
