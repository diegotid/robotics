"""Directed A regressions. All motion values and clocks are synthetic."""
from dataclasses import replace
from pathlib import Path
import os
import tempfile
import unittest
from unittest.mock import patch

from lab.contracts import MS, Context, Grant, Permit, Primitive, mac, uid
from lab.rig import Rig
from lab.security import CredentialStore, Pair
from lab.serial_adapter import qualified_snapshot, observe_profile2, receive_profile2
from lab import serial_protocol as sp, wire as old
from private_transport import LatestCommand
from process_lab import ProcessWire, ProcessMCU, write_raw_serial


class AlignedRig(Rig):
    @property
    def pt(self): return self.elapsed
    @property
    def mt(self): return self.elapsed
    @property
    def et(self): return self.elapsed+603*MS


def paired(r,store):
    pair=Pair(store,r.pi.boot,r.edge.boot,r.pt,maintenance=True,drive_off=True,
              session=r.edge.session,map_id=r.map_id)
    pair.accept(*pair.prove(r.pt),r.pt)
    request,tag=pair.begin(r.pt)
    reply,tag=pair.reply(request,tag,r.et,r.et,credential_now=r.pt)
    assert r.pi.set_mapping(pair.finish(reply,tag,r.pt),r.pt,r.mt)
    r.pi.motion_verifier=pair.verify_motion
    r.pi.authority_freshness=pair.freshness_deadline
    return pair


class WrappedEndpointTests(unittest.TestCase):
    def setUp(self):
        root=None
        if os.environ.get('QUILLO_ISOLATED_LAB')!='1':
            root=Path(__file__).resolve().parents[3]/'.build'/'turtle-duo-contract-lab-tmp'
            root.mkdir(parents=True,exist_ok=True)
        tmp=tempfile.TemporaryDirectory(dir=root)
        self.addCleanup(tmp.cleanup)
        self.r=AlignedRig()
        self.store=CredentialStore(Path(tmp.name)/'keys')
        self.store.provision(self.r.pt,5000*MS,maintenance=True,drive_off=True)
        self.pair=paired(self.r,self.store)
        self.key=self.store.key(self.pair.epoch,self.r.pt)
        self.r.arm()
        self.c=Context(self.r.pi.boot,self.r.mcu.boot,self.r.edge.boot,self.r.hw.epoch,uid(),uid(),self.r.edge.session)
        self.g=Grant(self.c,Primitive(),self.r.et,self.r.et+5000*MS,self.r.map_id,uid())

    def sign(self,value):
        return replace(value,tag=self.pair.sign_motion(value,self.r.pt))

    def admit(self,g):
        return self.r.pi.admit(g,g.primitive,g.context,self.r.pt,self.r.mt)

    def permit(self,seq=1):
        return Permit(self.c,seq,self.r.et,250,self.r.map_id,uid())

    def test_wrapped_only_grant_and_live_permit(self):
        r=self.r
        self.assertFalse(self.admit(replace(self.g,tag=mac(self.key,self.g))))
        self.assertTrue(self.admit(self.sign(self.g)))
        p=self.permit()
        self.assertTrue(r.pi.permit(self.sign(p),r.pt,r.mt))
        r.send();r.advance(50,clock=False)
        self.assertTrue(r.pi.permit(self.sign(self.permit(2)),r.pt,r.mt))
        r.send();self.assertGreater(r.mcu.output,0)
        before=r.pi.permit_deadline
        downgrade=self.permit(2**63)
        self.assertFalse(r.pi.permit(replace(downgrade,tag=mac(self.key,downgrade)),r.pt,r.mt))
        self.assertEqual(r.pi.permit_deadline,before)
        self.assertEqual(r.pi.last_permit_seq,2)
        r.advance(10,clock=False)
        self.assertTrue(r.pi.permit(self.sign(self.permit(3)),r.pt,r.mt))

    def test_verified_permit_processed_after_prior_expiry_cannot_resurrect(self):
        r=self.r
        self.assertTrue(self.admit(self.sign(self.g)))
        self.assertTrue(r.pi.permit(self.sign(self.permit()),r.pt,r.mt))
        previous=r.pi.permit_deadline
        # The input was received and authenticated while live, but the
        # decision executes after the prior expiry. No fresh receipt lease.
        late=self.sign(self.permit(2))
        r.pi.decision_clock=lambda:previous
        self.assertFalse(r.pi.permit(late,r.pt,r.mt))
        self.assertIsNone(r.pi.grant)
        self.assertEqual(r.mcu.output,0)

    def test_pair_epoch_and_replacement_are_not_authority(self):
        r=self.r
        original=self.sign(self.g);p=self.sign(self.permit())
        self.assertTrue(self.admit(original))
        self.assertTrue(r.pi.permit(p,r.pt,r.mt))
        self.store.provision(r.pt,5000*MS,maintenance=True,drive_off=True)
        self.assertFalse(r.pi.permit(self.sign_if_possible(p),r.pt,r.mt))
        r.pi.stop('CLOCK_INVALID',r.pt,r.mt)
        self.assertIsNone(r.hw.epoch)
        fresh=AlignedRig()
        replacement=paired(fresh,self.store)
        self.assertTrue(replacement.paired)
        self.assertIsNotNone(replacement.check(fresh.pt))
        # A usable new pair and fresh wrapped message still cannot arm parked.
        self.assertFalse(replacement.verify_motion(original,fresh.pt))
        self.assertFalse(replacement.verify_motion(p,fresh.pt))
        self.assertFalse(fresh.pi.admit(original,original.primitive,original.context,fresh.pt,fresh.mt))
        self.assertFalse(fresh.pi.permit(p,fresh.pt,fresh.mt))
        new_context=replace(self.c,robot_boot=fresh.pi.boot,mcu_boot=fresh.mcu.boot,
                            edge_boot=fresh.edge.boot,authority_session=fresh.edge.session)
        new_grant=replace(self.g,context=new_context,clock_map_id=fresh.map_id)
        new_grant=replace(new_grant,tag=replacement.sign_motion(new_grant,fresh.pt))
        self.assertTrue(replacement.verify_motion(new_grant,fresh.pt))
        self.assertFalse(fresh.pi.admit(new_grant,new_grant.primitive,new_context,fresh.pt,fresh.mt))
        self.assertEqual(fresh.mcu.output,0)
        self.assertIsNone(fresh.hw.epoch)

    def sign_if_possible(self,p):
        with self.assertRaises(PermissionError):
            self.pair.sign_motion(p,self.r.pt)
        return p

    def test_wrong_envelope_even_with_correct_semantic_bytes_and_shared_key(self):
        r=self.r
        other=Pair(self.store,r.pi.boot,r.edge.boot,r.pt,maintenance=True,drive_off=True,
                   session=uid(),map_id=r.map_id)
        wrong=replace(self.g,tag=other.sign('grant',self.g.canonical(),r.pt))
        self.assertFalse(self.admit(wrong))
        self.assertTrue(self.admit(self.sign(self.g)))
        p=self.permit()
        self.assertFalse(r.pi.permit(replace(p,tag=self.pair.sign('grant',p.canonical(),r.pt)),r.pt,r.mt))
        self.assertTrue(r.pi.permit(self.sign(p),r.pt,r.mt))

    def test_credential_expiry_is_original_and_exact(self):
        r=AlignedRig()
        self.store.provision(r.pt,25*MS,maintenance=True,drive_off=True)
        pair=paired(r,self.store)
        self.assertEqual(pair.freshness_deadline(r.pt),r.pt+25*MS)
        self.assertEqual(pair.freshness_deadline(r.pt+25*MS-1),r.pt+25*MS)
        with self.assertRaises(PermissionError):pair.freshness_deadline(r.pt+25*MS)

    def test_pair_deadline_includes_credential_rpc_and_map_uncertainty(self):
        r=self.r
        self.assertEqual(self.pair.freshness_deadline(r.pt),r.pt+1000*MS)
        self.pair.begin(r.pt+10*MS)
        self.assertEqual(self.pair.freshness_deadline(r.pt+10*MS),r.pt+510*MS)
        with self.assertRaises(PermissionError):
            self.pair.freshness_deadline(r.pt+510*MS)
        self.assertFalse(self.pair.paired)

    def test_replay_during_live_authority_does_not_refresh_and_late_execution_fails(self):
        r=self.r
        self.assertTrue(self.admit(self.sign(self.g)))
        r.pi.permit(self.sign(self.permit()),r.pt,r.mt);r.send()
        r.advance(50,clock=False)
        p=self.sign(self.permit(2));self.assertTrue(r.pi.permit(p,r.pt,r.mt))
        r.send();self.assertGreater(r.mcu.output,0)
        expiry=r.pi.permit_deadline
        r.advance(50,clock=False)
        self.assertFalse(r.pi.permit(p,r.pt,r.mt))
        self.assertEqual(r.pi.permit_deadline,expiry)
        r.send()  # Fresh local command under the original still-valid permit.
        self.assertLessEqual(r.mcu.lease,expiry)
        lease=r.mcu.lease
        # Freeze the MCU transition, not its clock; check exact and delayed expiry.
        r.mcu.evidence=replace(r.mcu.evidence,stamp=lease,beam_stamps=(lease,)*4)
        r.mcu.tick(lease+8*MS)
        self.assertEqual(r.mcu.output,0);self.assertIsNone(r.hw.epoch)
        self.assertFalse(r.pi.permit(p,expiry,expiry))
        self.assertEqual(r.mcu.output,0)


class PrivateDeadlineTests(unittest.TestCase):
    def prepared(self):
        r=AlignedRig();r.mcu.__class__=ProcessMCU;r.moving();r.advance(50,clock=False)
        ch=r.mcu.issue_challenge(r.mt)
        c=r.pi.grant.context
        wire=ProcessWire({'mcu_boot':c.mcu_boot,'pi_boot':c.robot_boot,'serial_session':r.pi.session},{},object())
        r.pi.wire=wire;wire.pi=r.pi;wire.c=c
        wire.challenge_deadline=r.pt+20*MS
        return r,wire,ch

    def test_minimum_of_all_original_deadlines_and_queue_equality(self):
        for limiting in ('permit','goal','snapshot','aggregate','beam','map','credential'):
            with self.subTest(limiting=limiting):
                r,w,ch=self.prepared();t=r.pt;limit=t+12*MS
                if limiting=='permit':r.pi.permit_deadline=limit
                if limiting=='goal':r.pi.goal_deadline=limit
                if limiting=='snapshot':r.pi.snapshot=replace(r.pi.snapshot,valid_until=limit)
                if limiting=='aggregate':
                    r.pi.snapshot=replace(r.pi.snapshot,evidence=replace(r.pi.snapshot.evidence,stamp=limit-100*MS))
                if limiting=='beam':
                    r.pi.snapshot=replace(r.pi.snapshot,evidence=replace(r.pi.snapshot.evidence,beam_stamps=(t,t,t,limit-300*MS)))
                if limiting=='map':
                    # Use an independently valid challenge received after this old map.
                    r.pi.map=replace(r.pi.map,observed_pi_ns=limit-1000*MS)
                if limiting=='credential':r.pi.authority_freshness=lambda _:limit
                self.assertEqual(r.pi.original_deadline(t),limit)
                with patch('process_lab.now',return_value=t),patch('process_lab.send_latest') as output:
                    self.assertIsNotNone(r.pi.command(t,t,ch,t))
                    data=output.call_args.args[1]
                created,deadline=LatestCommand.HEADER.unpack_from(data)[-2:]
                self.assertEqual((created,deadline),(t,limit-5*MS))
                slot=LatestCommand(r.pi.boot,r.pi.session,w.c)
                slot.put(data,deadline-1)
                # A subsequent renewed map/snapshot cannot extend queued bytes.
                r.pi.map=replace(r.pi.map,observed_pi_ns=t)
                with self.assertRaises(ValueError):slot.take(deadline)
                with self.assertRaises(ValueError):LatestCommand(r.pi.boot,r.pi.session,w.c).put(data,deadline)

    def test_expired_during_encoding_retires_authority_and_does_not_enqueue(self):
        r,w,ch=self.prepared();t=r.pt
        r.pi.authority_freshness=lambda _:t+10*MS
        with patch('process_lab.now',side_effect=[t,t,t+10*MS]),patch('process_lab.send_latest') as transport:
            self.assertIsNone(r.pi.command(t,t,ch,t))
        self.assertEqual([x.args[1] for x in transport.call_args_list],[b'INHIBIT'])
        self.assertIsNone(r.pi.grant)
        self.assertEqual(r.pi.results[-1][2: ],('STATUS_UNKNOWN',False))
        self.assertFalse(w.pending)


class SerialSemanticTests(unittest.TestCase):
    def telemetry(self,r):
        t=r.pt
        state=(t,r.hw.epoch,2,0,0,1,1,15,r.mcu.seq,5,0,0,.01,.01,7,4.8,0)
        ranges=(4,*sum(([i,t,1,1.] for i in range(4)),[]))
        return state,ranges

    def test_required_flags_and_wheel_evidence_veto(self):
        for index,value in ((3,1),(4,1),(5,0),(6,0),(7,14),(8,0),(9,150),(10,1),(11,1),
                            (12,-.01),(13,.02),(14,6),(15,0),(16,1),(2,0)):
            with self.subTest(field=index,value=value):
                r=AlignedRig();r.moving();state,ranges=self.telemetry(r)
                self.assertIsNone(qualified_snapshot(state,ranges,r.mcu.boot,r.pi.boot,r.pt).evidence.reason(r.pt))
                bad=list(state);bad[index]=value
                self.assertFalse(observe_profile2(r.pi,tuple(bad),ranges,r.mcu.boot,r.pi.boot,r.pt,r.pi.snapshot_seq+1))
                self.assertIsNone(r.pi.grant);self.assertEqual(r.mcu.output,0)
                self.assertIsNone(r.hw.epoch)

    def test_unexpected_executing_state_cannot_create_authority(self):
        r=AlignedRig();r.arm()
        state,ranges=self.telemetry(r)
        self.assertFalse(observe_profile2(r.pi,state,ranges,r.mcu.boot,r.pi.boot,r.pt,r.pi.snapshot_seq+1))
        self.assertIsNone(r.hw.epoch)
        self.assertIsNone(r.pi.grant)
        self.assertEqual(r.mcu.output,0)

    def test_ranges_are_by_identity_and_origin_not_arrival(self):
        r=AlignedRig();r.moving();state,ranges=self.telemetry(r);t=r.pt
        samples=[(3,t,1,.4),(1,t-50*MS,1,.5),(0,t,1,.6),(2,t,1,.7)]
        permuted=(4,*sum((list(x) for x in samples),[]))
        ev=qualified_snapshot(state,permuted,r.mcu.boot,r.pi.boot,t).evidence
        self.assertEqual(ev.ranges,(.6,.5,.7,.4))
        self.assertEqual(ev.beam_stamps[1],t-52*MS)
        for replacement in ((3,t,0,0),(3,t+1,1,.4),(3,t-298*MS,1,.4)):
            bad=(4,*sum((list(x) for x in [replacement,*samples[1:]]),[]))
            self.assertEqual(qualified_snapshot(state,bad,r.mcu.boot,r.pi.boot,t).evidence.reason(t),'SENSOR_UNKNOWN')
        missing=(3,*sum((list(x) for x in samples[1:]),[]),0,0,0,0.)
        self.assertFalse(observe_profile2(r.pi,state,missing,r.mcu.boot,r.pi.boot,t,r.pi.snapshot_seq+1))
        self.assertIsNone(r.pi.grant)

    def test_decode_pause_uses_decision_time_not_original_receive_time(self):
        r=AlignedRig();r.mcu.__class__=ProcessMCU;r.moving();r.advance(50)
        ch=r.mcu.issue_challenge(r.mt);created=r.mt
        frame=sp.Packet(sp.COMMAND,r.mcu.session,r.mcu.seq+1,
                        (r.pi.grant.context.goal_id,ch,80,.01,0.,.1,0.,10))
        original=r.mcu.lease
        self.assertFalse(receive_profile2(r.mcu,frame,created,clock=lambda:created+10*MS))
        self.assertEqual(r.mcu.lease,original)

    def test_remaining_ms_is_anchored_and_never_extends_goal(self):
        for remaining,delay,accepted in ((10,0,True),(10,10,False),(10000,0,True)):
            with self.subTest(remaining=remaining,delay=delay):
                r=AlignedRig();r.mcu.__class__=ProcessMCU;r.moving();r.advance(50)
                ch=r.mcu.issue_challenge(r.mt);created=r.mt;previous=r.mcu.goal_deadline
                frame=sp.Packet(sp.COMMAND,r.mcu.session,r.mcu.seq+1,
                                (r.pi.grant.context.goal_id,ch,80,.01,0.,.1,0.,remaining))
                self.assertEqual(receive_profile2(r.mcu,frame,created+delay*MS),accepted)
                if accepted:
                    self.assertEqual(r.mcu.goal_deadline,min(previous,created+remaining*MS))
                    self.assertAlmostEqual(r.mcu.goal[2],.1)
                    self.assertLessEqual(r.mcu.lease,r.mcu.goal_deadline)


class TerminalTransportTests(unittest.TestCase):
    def test_short_blocked_and_failed_serial_write_never_retries(self):
        for result in (0,2,BlockingIOError(),OSError('synthetic')):
            with self.subTest(result=result), patch('process_lab.os.write') as output:
                if isinstance(result,Exception):output.side_effect=result
                else:output.return_value=result
                with self.assertRaises((BufferError,OSError)):
                    write_raw_serial(123,b'abc')
                output.assert_called_once_with(123,b'abc')

    def test_failed_inhibit_and_late_ack_do_not_revive_authority(self):
        r,w,ch=PrivateDeadlineTests().prepared();t=r.pt
        with patch('process_lab.now',return_value=t),patch('process_lab.send_latest'):
            self.assertIsNotNone(r.pi.command(t,t,ch,t))
        reference=next(iter(w.pending));limit=w.pending_limits[reference]
        gid=r.pi.grant.context.goal_id
        for error in (BufferError('blocked'),ConnectionError('lost'),OSError('failed')):
            with patch('process_lab.send_latest',side_effect=error):
                r.pi.stop('LINK_LOSS',t,t)
            self.assertFalse(w.acknowledge(reference,True,limit,t))
            self.assertIsNone(r.pi.grant);self.assertFalse(r.pi.registered)
            self.assertEqual(list(r.pi.results),[(gid,'ABORTED','STATUS_UNKNOWN',False)])
            self.assertFalse(w.pending)
