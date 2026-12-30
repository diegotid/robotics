"""Deterministic counterexamples and recovery; no OS timing certification."""
from types import SimpleNamespace
from unittest.mock import patch
import unittest
from lab.contracts import MS
from lab.timing import dispatch_decision, dispatch_deadline, gateway_write_deadline, WatchdogTiming, QUEUE_RESERVE_NS, SERIAL_RESERVE_NS
from lab.rig import Rig
from lab import wire as old
from lab import serial_protocol as sp
from private_transport import LatestCommand
from process_lab import ProcessWire, ProcessMCU


class TimingArithmeticTests(unittest.TestCase):
    def test_strict_dispatch_boundary_reserves_transport_without_extending_expiry(self):
        expiry=20*MS
        self.assertEqual(dispatch_deadline(100*MS,expiry),15*MS)
        self.assertEqual(dispatch_decision(15*MS-1,100*MS,expiry),'enqueue')
        for stamp in (15*MS,19_035_874,20*MS,21_973_604):
            self.assertEqual(dispatch_decision(stamp,100*MS,expiry),'defer_challenge')
        self.assertEqual(dispatch_deadline(12*MS,expiry),9_500_000)
        self.assertEqual(dispatch_decision(12*MS,12*MS,expiry),'expired_authority')

    def test_two_hop_envelope_keeps_queue_and_serial_budgets_separate(self):
        expiry=20*MS
        admitted=dispatch_deadline(100*MS,expiry)-1
        write_deadline=gateway_write_deadline(100*MS,expiry)
        self.assertEqual(write_deadline,17_500_000)
        for queued in (0,QUEUE_RESERVE_NS//2,QUEUE_RESERVE_NS):
            write=admitted+queued
            self.assertLess(write,write_deadline)
            for serial in (0,SERIAL_RESERVE_NS//2,SERIAL_RESERVE_NS):
                self.assertLess(write+serial,expiry)
        # Outside the declared queue bound the strict boundary must reject.
        self.assertEqual(admitted+QUEUE_RESERVE_NS+1,write_deadline)
        from lab.contracts import Context, uid
        context=Context(*(uid() for _ in range(7)))
        slot=LatestCommand(context.robot_boot,uid(),context)
        data=slot.HEADER.pack(context.canonical(),slot.boot,slot.session,
                              1,admitted,write_deadline)+b'packet'
        # Crossing the gate admission boundary is not expiry at the gateway.
        slot.put(data,admitted+MS)
        self.assertEqual(slot.take(admitted+MS),data)
        slot=LatestCommand(slot.boot,slot.session,context)
        with self.assertRaises(ValueError):slot.put(data,write_deadline)

    def test_historical_native_overrun_is_an_exact_counterexample(self):
        # Original timestamps shifted by a common origin, preserving differences.
        timing=WatchdogTiming(fault=1_248_783,heartbeat=0,
            detection_lateness=17_809_239,clear_work=2_166)
        self.assertEqual(timing.latency,161_562_622)
        self.assertEqual(timing.available_lateness_and_work,6_248_783)
        self.assertFalse(timing.passes)

    def test_deadline_boundary_and_kill_delivery_heartbeat_race(self):
        self.assertTrue(WatchdogTiming(0,0,5*MS,0).passes)
        self.assertFalse(WatchdogTiming(0,0,5*MS,1).passes)
        # A heartbeat after the fault REQUEST consumes part of the 5 ms budget.
        self.assertFalse(WatchdogTiming(0,MS,5*MS,0).passes)
        self.assertTrue(WatchdogTiming(0,MS,4*MS,0).passes)
        with self.assertRaises(ValueError):WatchdogTiming(0,0,-1,0)

    def test_exhaustive_bounded_integer_grid_matches_budget_condition(self):
        # A bounded 1 us grid is finite model evidence, not continuous-time proof.
        for age in (-MS,0,MS,5*MS):
            for lateness in range(0,20*MS+1,1000):
                value=WatchdogTiming(5*MS,5*MS-age,lateness,2000)
                self.assertEqual(value.passes,
                    lateness+2000<=value.available_lateness_and_work)


class DeterministicProcessDispatchTests(unittest.TestCase):
    def prepared(self):
        class AlignedRig(Rig):
            @property
            def pt(self):return self.elapsed
            @property
            def mt(self):return self.elapsed
            @property
            def et(self):return self.elapsed+603*MS
        isolate=patch('process_lab.send_latest');isolate.start();self.addCleanup(isolate.stop)
        r=AlignedRig();r.mcu.__class__=ProcessMCU;r.moving();r.advance(45)
        challenge=r.mcu.issue_challenge(r.mt)
        self.assertIsNotNone(challenge)
        cfg={'mcu_boot':r.mcu.boot,'pi_boot':r.pi.boot,'serial_session':r.pi.session}
        wire=ProcessWire(cfg,{},object());wire.c=r.pi.grant.context;wire.pi=r.pi
        r.pi.wire=wire
        wire.challenge_deadline=r.mt+20*MS
        return r,wire,challenge,r.pt

    def test_near_expiry_is_unsent_and_fresh_counter_recovers_without_fake_ack(self):
        r,wire,challenge,created=self.prepared()
        original_lease=r.mcu.lease;original_history=r.pi.last_cmd_time
        r.advance(19)
        with patch('process_lab.now',side_effect=lambda:r.pt),patch('process_lab.send_latest') as output:
            frame=r.pi.command(r.pt,r.mt,challenge,created)
            self.assertIsNotNone(frame)  # A proposal is not an enqueued command.
            output.assert_not_called()
            self.assertIsNone(wire.queued_generation)
            self.assertFalse(wire.pending)
            self.assertEqual(r.pi.last_cmd_time,original_history)
            self.assertEqual(r.mcu.lease,original_lease)
            r.advance(2)
            fresh=r.mcu.issue_challenge(r.mt)
            self.assertNotEqual(fresh,challenge)
            wire.challenge_deadline=r.mt+20*MS
            generated=r.pt
            self.assertIsNotNone(r.pi.command(r.pt,r.mt,fresh,generated))
            self.assertEqual(wire.queued_generation,generated)
            self.assertEqual(r.pi.last_cmd_time,original_history)  # Still no ACK.
            data=output.call_args.args[1]
        slot=LatestCommand(r.pi.boot,r.pi.session,wire.c)
        r.advance(3)
        slot.put(data,r.pt);data=slot.take(r.pt)
        packet=sp.decode(data[LatestCommand.HEADER.size:])
        g,ch,lease,v,w,distance,turn,remaining=packet.values
        native=old.encode(old.Frame(old.COMMAND,packet.session,packet.seq,
            old.CMD.pack(g,ch,lease,v,w,distance)))
        self.assertTrue(r.mcu.receive(native,r.mt))
        self.assertGreater(r.mcu.lease,original_lease)
        # Apply the same asynchronous ACK history as the gate; never receipt time.
        kind,values,sent=wire.pending.pop(packet.seq)
        r.pi.last_cmd_time=sent;r.pi.last_cmd_v=values[3]
        self.assertEqual(sent,generated)
        r.advance(46)
        next_ch=r.mcu.issue_challenge(r.mt)
        self.assertIsNone(r.pi.command(r.pt,r.mt,next_ch,r.pt))  # < 50 ms pacing.

    def test_deferral_cannot_keep_a_goal_alive_or_rearm_it(self):
        r,wire,challenge,created=self.prepared()
        original_lease=r.mcu.lease
        r.advance(19)
        with patch('process_lab.now',side_effect=lambda:r.pt),patch('process_lab.send_latest') as output:
            r.pi.command(r.pt,r.mt,challenge,created)
            output.assert_not_called()
        while r.mt<=original_lease:
            r.advance(1)
            r.mcu.issue_challenge(r.mt)
        self.assertIsNone(r.hw.epoch)
        self.assertEqual(r.mcu.output,0)
        r.advance(20)
        self.assertIsNone(r.hw.epoch)
        self.assertFalse(wire.pending)

    def test_pause_between_encoding_and_write_is_checked_again(self):
        r,wire,challenge,created=self.prepared()
        r.advance(5)  # Reach the unchanged 50 ms command cadence.
        early=r.pt+MS;late=wire.challenge_deadline-MS
        # First clock read computes remaining goal, second admits; last read
        # observes a pause before actual enqueue. No packet or fake ACK escapes.
        with patch('process_lab.now',side_effect=[early,early,late]),patch('process_lab.send_latest') as output:
            r.pi.command(r.pt,r.mt,challenge,created)
            output.assert_not_called()
            self.assertEqual(wire.last_dispatch,'defer_challenge')
            self.assertIsNone(wire.queued_generation)
            self.assertFalse(wire.pending)

    def test_logical_hardware_event_is_distinct_from_descheduled_software(self):
        from lab.model import FakePhysical
        hw=FakePhysical();hw.set_off(False)
        self.assertIsNotNone(hw.arm_switch(True,0,True))
        hw.tick(150*MS-1)
        self.assertIsNotNone(hw.epoch)
        hw.tick(150*MS)
        self.assertIsNone(hw.epoch)
        self.assertEqual(hw.reason,'WATCHDOG')
        # Same deadline policy, but execution 17 ms late does not meet it.
        self.assertFalse(WatchdogTiming(0,0,17*MS,0).passes)
