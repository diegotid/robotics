import sys
import unittest
from dataclasses import replace
from pathlib import Path
from lab.contracts import *
from lab.model import *
from lab.rig import Rig
from lab.wire import *
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"ros2-link"/"replay"))
from link_model import Constant, LinkModel, Trace


class ContractTests(unittest.TestCase):
    def test_auth_and_no_arm(self):
        r=Rig()
        self.assertEqual(r.mcu.output,0)
        self.assertEqual(r.edge.suggest("PROPOSE_FORWARD"),"SUGGESTION_ONLY")
        r.arm()
        c=Context(r.pi.boot,r.mcu.boot,r.edge.boot,r.hw.epoch,uid(),uid(),r.edge.session)
        self.assertIsNone(r.edge.confirm(c,Primitive(),r.et,r.map_id))
        g=r.edge.confirm(c,Primitive(),r.et,r.map_id,caregiver=True)
        self.assertFalse(r.pi.admit(replace(g,tag=b"x"*32),g.primitive,c,r.pt,r.mt))
        self.assertFalse(r.pi.admit(g,replace(g.primitive,distance_m=.1),c,r.pt,r.mt))
        self.assertFalse(r.pi.admit(g,g.primitive,replace(c,goal_id=uid()),r.pt,r.mt))
        self.assertTrue(r.pi.admit(g,g.primitive,c,r.pt,r.mt))
        self.assertIsNone(r.send())
        self.assertEqual(r.mcu.output,0)

    def test_bounds_and_canonical(self):
        for changes in (dict(distance_m=float("nan")),dict(distance_m=float("inf")),
                        dict(distance_m=-.1),dict(distance_m=.51),dict(kind=1),
                        dict(kind=99),dict(max_duration_ms=10001),dict(max_v_m_s=.25),
                        dict(required_modalities=4),dict(footprint_revision="x"*49),
                        dict(angle_rad=.2),dict(max_omega_rad_s=.1)):
            with self.subTest(changes=changes):
                self.assertFalse(replace(Primitive(),**changes).valid())
        r=Rig(); r.arm(); g,ok=r.authorize()
        self.assertTrue(ok)
        for field in ("robot_boot","mcu_boot","edge_boot","arm_epoch","grant_id","goal_id","authority_session"):
            self.assertFalse(verified(r.edge.key,replace(g,context=replace(g.context,**{field:uid()}))))
        for field,value in (("nonce",uid()),("clock_map_id",uid()),("issued_edge_ns",g.issued_edge_ns+1),
                            ("admission_deadline_edge_ns",g.admission_deadline_edge_ns-1),
                            ("policy_revision","other"),("key_id","other")):
            self.assertFalse(verified(r.edge.key,replace(g,**{field:value})))

    def test_clock_interval_and_refresh(self):
        r=Rig()
        m=r.pi.map
        self.assertLessEqual(abs(m.offset_ns-(r.pt-r.et)),m.error_ns)
        self.assertFalse(r.refresh_map(outbound=100,inbound=10))
        with self.assertRaises(ValueError):
            ClockMap.from_exchange(uid(),uid(),10,30,50,20)
        r=Rig(); r.moving()
        deadline=r.pi.permit_deadline
        self.assertTrue(r.refresh_map())
        self.assertEqual(r.pi.permit_deadline,deadline)
        self.assertFalse(r.pi.set_mapping(replace(r.pi.map,offset_ns=r.pi.map.offset_ns+100*MS),r.pt,r.mt))
        self.assertEqual(r.mcu.output,0)

    def test_permit_negative(self):
        r=Rig(); r.moving()
        valid=r.edge.permit(r.et,r.map_id)
        before=r.pi.permit_deadline
        for changes in (dict(tag=b"x"*32),dict(seq=0),dict(seq=2**64-1),
                        dict(ttl_ms=251),dict(clock_map_id=uid()),dict(context=replace(valid.context,goal_id=uid())),
                        dict(created_edge_ns=r.et-300*MS),dict(created_edge_ns=r.et+100*MS)):
            p=replace(valid,**changes)
            try:
                if "tag" not in changes: p=replace(p,tag=mac(r.edge.key,p))
            except ValueError: pass
            self.assertFalse(r.pi.permit(p,r.pt,r.mt))
            self.assertEqual(r.pi.permit_deadline,before)
        self.assertTrue(r.pi.permit(valid,r.pt,r.mt))
        before=r.pi.permit_deadline
        r.advance(10)
        self.assertFalse(r.pi.permit(valid,r.pt,r.mt))
        self.assertEqual(r.pi.permit_deadline,before)

    def test_wire_codec(self):
        self.assertEqual(crc32c(b"123456789"),0xe3069283)
        f=Frame(INHIBIT,uid(),1,b"\0")
        wire=encode(f)
        self.assertEqual(decode(wire),f)
        for bad in (wire[:-1],wire+b"\0",b"x"*195+b"\0",b"\0",wire[:4]+b"\0"+wire[5:]):
            with self.assertRaises(ValueError): decode(bad)
        raw=bytearray(cobs_decode(wire[:-1]))
        for off in (0,1,2,4,20,24,-1):
            copy=raw[:]; copy[off]^=1
            with self.assertRaises(ValueError): decode(cobs_encode(copy)+b"\0")

    def test_serial_replay_delayed_and_private_writer(self):
        r=Rig(); r.moving()
        r.advance(50)
        data=r.send(deliver=False)
        self.assertIsNotNone(data)
        self.assertFalse(r.wire.transmit(object(),data,r.mt))
        lease=r.mcu.lease
        self.assertTrue(r.wire.transmit(r.wire._writer,data,r.mt))
        current=r.mcu.lease
        self.assertFalse(r.wire.transmit(r.wire._writer,data,r.mt))
        self.assertEqual(r.mcu.lease,current)
        other=replace(decode(data),session=uid(),seq=999)
        self.assertFalse(r.wire.transmit(r.wire._writer,encode(other),r.mt))
        self.assertGreaterEqual(current,lease)
        r.advance(50)
        data=r.send(deliver=False)
        r.advance(160,pi=False)
        self.assertFalse(r.wire.transmit(r.wire._writer,data,r.mt))
        self.assertEqual(r.mcu.output,0)

    def test_cancel_complete_no_restart(self):
        for normal in (True,False):
            r=Rig(); g=r.moving()
            if normal:
                r.evidence_args["traveled_m"]=g.primitive.distance_m
                r.advance(1)
            else:
                self.assertFalse(r.pi.cancel(uid(),r.pt,r.mt))
                self.assertTrue(r.pi.cancel(g.context.goal_id,r.pt,r.mt))
            self.assertEqual(r.mcu.output,0)
            self.assertEqual(len(r.pi.results),1)
            self.assertEqual(r.pi.results[0][1],"SUCCEEDED" if normal else "CANCELLED")
            self.assertFalse(r.pi.cancel(g.context.goal_id,r.pt,r.mt))
            self.assertFalse(r.pi.admit(g,g.primitive,g.context,r.pt,r.mt))
            self.assertIsNone(r.mcu.local_arm(True,r.mt))
            r.evidence_args.clear(); r.advance(1)
            self.assertNotEqual(r.arm(),g.context.arm_epoch)
            self.assertFalse(r.pi.admit(g,g.primitive,g.context,r.pt,r.mt))
            _,ok=r.authorize(); self.assertTrue(ok)
            self.assertEqual(r.mcu.output,0)

    def test_unknown_stop_not_success(self):
        r=Rig(); g=r.moving()
        r.wire.connected=False
        r.pi.cancel(g.context.goal_id,r.pt,r.mt)
        self.assertEqual(r.pi.results[0][1:],("ABORTED","STATUS_UNKNOWN",False))
        r.advance(150)
        self.assertEqual(r.mcu.output,0)

    def test_armed_idle_timeout(self):
        r=Rig(); r.arm()
        r.advance(10000)
        self.assertIsNone(r.hw.epoch)
        self.assertIsNone(r.mcu.local_arm(True,r.mt))

    def test_fault_matrix_ten_repeats(self):
        cases=("permit_loss","serial_loss","pi_suspend","mcu_suspend","both_suspend","off","bumper",
               "green","unknown_range","stale_range","wheel_invalid","obstacle","overspeed",
               "no_progress","clock_stale","edge_restart","mcu_restart","pi_restart","required_phone")
        for case in cases:
            for repetition in range(10):
                with self.subTest(case=case,repetition=repetition):
                    r=Rig()
                    if case=="required_phone":
                        r.arm(); g,ok=r.authorize(Primitive(required_modalities=1)); self.assertTrue(ok)
                        r.pulse(); r.advance(50); r.pulse()
                    else: g=r.moving()
                    self.assertGreater(r.mcu.output,0)
                    if case=="permit_loss": r.advance(150)
                    elif case=="serial_loss":
                        r.wire.connected=False; r.advance(150)
                    elif case=="pi_suspend": r.advance(150,pi=False)
                    elif case=="mcu_suspend": r.advance(150,mcu=False,observe=False)
                    elif case=="both_suspend": r.advance(150,mcu=False,pi=False)
                    elif case=="off": r.hw.set_off(True); r.advance(1)
                    elif case=="bumper": r.hw.healthy=False; r.advance(1)
                    elif case=="green": r.mcu.green_press(r.mt); r.advance(1)
                    elif case=="unknown_range": r.evidence_args["ranges"]=(0,1,1,1); r.advance(1)
                    elif case=="stale_range": r.evidence_args["beam_stamps"]=(r.mt-300*MS,)*4; r.advance(1)
                    elif case=="wheel_invalid": r.evidence_args["wheel_valid"]=False; r.advance(1)
                    elif case=="obstacle": r.evidence_args["ranges"]=(.2,1,1,1); r.advance(1)
                    elif case=="overspeed": r.evidence_args["overspeed"]=True; r.advance(1)
                    elif case=="no_progress": r.evidence_args["no_progress"]=True; r.advance(1)
                    elif case=="required_phone": r.evidence_args["modalities"]=2; r.advance(1)
                    elif case=="clock_stale":
                        for _ in range(22):
                            r.advance(50,clock=False); r.pulse()
                    elif case=="edge_restart":
                        r.edge=MockEdge(); r.advance(150)
                    elif case=="mcu_restart":
                        r.mcu.handshake(r.pi.boot,uid(),r.mt); r.mcu.boot=uid(); r.advance(1)
                    elif case=="pi_restart":
                        r.pi=MockPi(r.edge.boot,r.edge.session,r.edge.key,r.wire)
                        r.mcu.handshake(r.pi.boot,r.pi.session,r.mt); r.advance(1)
                    self.assertEqual(r.mcu.output,0)
                    self.assertIsNone(r.hw.epoch)
                    r.wire.connected=True; r.hw.set_off(False); r.hw.healthy=True
                    r.evidence_args.clear(); r.advance(10)
                    self.assertIsNone(r.mcu.local_arm(True,r.mt))  # held ARM cannot renew
                    self.assertFalse(r.pi.admit(g,g.primitive,g.context,r.pt,r.mt))
                    self.assertEqual(r.mcu.output,0)

    def test_replay_link_model(self):
        # Reuse queue/drop model; no old watchdog or automatic resume policy.
        for mode in ("hold","drop"):
            for duration in (.15,.25,.5,1,2,5):
                with self.subTest(mode=mode,duration=duration):
                    r=Rig(); r.moving()
                    model=LinkModel(Constant(5),outage_period_s=10,outage_s=duration,
                                    outage_first_s=0,outage_mode=mode)
                    queue=[]
                    for t in range(int(duration*1000)+250):
                        if t%50==0:
                            p=r.edge.permit(r.et,r.map_id)
                            deadline=model.schedule(t/1000)
                            if deadline is not None: queue.append((deadline,p))
                        for deadline,p in queue[:]:
                            if deadline<=t/1000:
                                r.pi.permit(p,r.pt,r.mt); queue.remove((deadline,p))
                        if t%50==0: r.send()
                        r.advance(1)
                    self.assertEqual(r.mcu.output,0)
                    self.assertIsNone(r.hw.epoch)

    def test_stale_status_and_boot_mismatch(self):
        r=Rig(); r.moving()
        old=r.pi.snapshot
        r.advance(20)
        self.assertFalse(r.pi.observe(old,r.pt,r.mt))
        self.assertFalse(r.pi.observe(replace(old,seq=999999,valid_until=r.pt-1),r.pt,r.mt))
        self.assertFalse(r.pi.observe(replace(r.pi.snapshot,boot=uid()),r.pt,r.mt))
        self.assertEqual(r.mcu.output,0)

    def test_expired_grant_and_permit_boundary(self):
        r=Rig(); r.advance(6000); r.arm()
        c=Context(r.pi.boot,r.mcu.boot,r.edge.boot,r.hw.epoch,uid(),uid(),r.edge.session)
        g=r.edge.confirm(c,Primitive(),r.et-5000*MS,r.map_id,caregiver=True)
        self.assertFalse(r.pi.admit(g,g.primitive,c,r.pt,r.mt))
        r=Rig(); r.moving()
        r.advance(149,pi=False)
        r.advance(1,pi=False)
        p=r.edge.permit(r.et,r.map_id)
        self.assertFalse(r.pi.permit(p,r.pt,r.mt))
        self.assertEqual(r.mcu.output,0)

    def test_serial_wrong_challenge_and_numeric_bounds(self):
        r=Rig(); r.moving(); r.advance(50)
        frame=decode(r.send(deliver=False))
        goal,challenge,lease,v,omega,remaining=CMD.unpack(frame.payload)
        for args in ((goal,challenge+1,lease,v,omega,remaining),
                     (goal,challenge,151,v,omega,remaining),
                     (goal,challenge,lease,float("nan"),omega,remaining),
                     (goal,challenge,lease,-.01,omega,remaining),
                     (goal,challenge,lease,v,.01,remaining),
                     (goal,challenge,lease,v,omega,1.0)):
            before=r.mcu.lease
            self.assertFalse(r.mcu.receive(encode(replace(frame,payload=CMD.pack(*args))),r.mt))
            self.assertEqual(r.mcu.lease,before)
        self.assertTrue(r.mcu.receive(encode(frame),r.mt))

    def test_historical_trace_preserves_origin_and_no_resume(self):
        trace_dir=Path(__file__).resolve().parents[2]/"ros2-link"/"replay"/"traces"
        for name in ("wifi-ch112-baseline.csv","wifi-ch112-2s-stall.csv"):
            r=Rig(); r.moving()
            model=LinkModel(Trace.load(str(trace_dir/name),start_s=68 if "stall" in name else 0,
                                       window_s=6,loop=False))
            waiting=[]; retired=False
            for t in range(5500):
                if t%50==0:
                    p=r.edge.permit(r.et,r.map_id)
                    delivery=model.schedule(t/1000)
                    if delivery is not None: waiting.append((delivery,p))
                for delivery,p in waiting[:]:
                    if delivery<=t/1000:
                        r.pi.permit(p,r.pt,r.mt); waiting.remove((delivery,p))
                if t%50==0: r.send()
                r.advance(1)
                if retired:
                    self.assertEqual(r.mcu.output,0)
                if r.hw.epoch is None: retired=True
            if "stall" in name:
                self.assertTrue(retired)
                self.assertIsNone(r.hw.epoch)
            else:
                self.assertFalse(retired)
                self.assertGreater(r.mcu.output,0)

    def test_clock_exchange_nonce_auth_and_replay(self):
        r=Rig()
        req=r.exchange.begin(r.pt-10*MS)
        reply=ClockReply(req,r.edge.boot,r.map_id,r.et-7*MS,r.et-5*MS)
        signed=replace(reply,tag=mac(r.edge.key,reply))
        for bad in (replace(signed,tag=b"x"*32),replace(signed,edge_boot=uid()),
                    replace(signed,request=replace(req,nonce=uid()))):
            with self.assertRaises(ValueError): r.exchange.finish(bad,r.pt)
        self.assertIsInstance(r.exchange.finish(signed,r.pt),ClockMap)
        with self.assertRaises(ValueError): r.exchange.finish(signed,r.pt)

    def test_no_graph_or_hardware_api(self):
        # Static smoke: physical transport APIs absent; all actuation is in-memory.
        import ast
        for path in (Path(__file__).resolve().parents[1]/"lab").glob("*.py"):
            tree=ast.parse(path.read_text())
            for node in ast.walk(tree):
                if isinstance(node,ast.Import):
                    self.assertTrue(all(x.name.split(".")[0] not in
                        {"serial","socket","gpiozero","RPi","rclpy","subprocess"} for x in node.names))
                if isinstance(node,ast.ImportFrom) and node.module:
                    self.assertNotIn(node.module.split(".")[0],{"serial","socket","gpiozero","RPi","rclpy","subprocess"})

    def test_goal_deadline_with_continuously_live_permits(self):
        r=Rig(); r.arm()
        g,ok=r.authorize(Primitive(max_duration_ms=250))
        self.assertTrue(ok)
        r.pulse(); r.advance(50); r.pulse()
        self.assertGreater(r.mcu.output,0)
        for _ in range(5):
            r.advance(50); r.pulse()
        self.assertEqual(r.mcu.output,0)
        self.assertIsNone(r.hw.epoch)
        self.assertFalse(r.pi.admit(g,g.primitive,g.context,r.pt,r.mt))
        self.assertEqual(len(r.pi.results),1)

    def test_mcu_frozen_no_pi_callback_watchdog(self):
        r=Rig(); r.moving()
        r.advance(149,mcu=False,observe=False)
        self.assertGreater(r.mcu.v,0)  # cached numeric output, frozen MCU
        self.assertGreater(r.mcu.output,0)
        r.advance(1,mcu=False,observe=False)
        self.assertEqual(r.mcu.output,0)
        self.assertEqual(r.hw.reason,"WATCHDOG")
        self.assertGreater(r.mcu.v,0)  # hardware veto, not an MCU callback


if __name__=="__main__":
    unittest.main()
