"""Security, stream resynchronization and immutable private-command regressions."""
from dataclasses import replace
import os
from pathlib import Path
import struct
import tempfile
import unittest
from lab.contracts import MS, uid, Context, Primitive, Grant, Permit, mac
from lab.security import CredentialStore, Pair, ClockPacket, canonical
from lab import serial_protocol as sp
from private_transport import LatestCommand


class SecurityTests(unittest.TestCase):
    def setUp(self):
        if os.environ.get('QUILLO_ISOLATED_LAB')=='1':
            self.tmp = tempfile.TemporaryDirectory()
        else:
            root=Path(__file__).resolve().parents[3]/'.build'/'turtle-duo-contract-lab-tmp'
            root.mkdir(parents=True,exist_ok=True)
            self.tmp = tempfile.TemporaryDirectory(dir=root)
        self.addCleanup(self.tmp.cleanup)
        self.store = CredentialStore(Path(self.tmp.name)/'keys')
        self.now = 1000*MS
        self.store.provision(self.now, 5000*MS, maintenance=True, drive_off=True)
        self.pair = Pair(self.store, uid(), uid(), self.now, maintenance=True, drive_off=True)

    def paired(self):
        self.pair.accept(*self.pair.prove(self.now), self.now)
        return self.pair

    def clock(self):
        pair = self.paired()
        request, tag = pair.begin(self.now)
        reply, tag = pair.reply(request, tag, self.now+603*MS, self.now+604*MS, credential_now=self.now)
        return pair.finish(reply, tag, self.now+2*MS)

    def test_authenticated_asymmetric_clock_and_replay(self):
        pair = self.paired()
        request, tag = pair.begin(self.now)
        reply, tag = pair.reply(request, tag, self.now+603*MS, self.now+605*MS, credential_now=self.now)
        result = pair.finish(reply, tag, self.now+12*MS)
        self.assertEqual(result.map_id, pair.map_id)
        self.assertLessEqual(result.error_ns, 50*MS)
        with self.assertRaises(PermissionError):
            pair.finish(reply, tag, self.now+13*MS)
        self.assertIsNone(pair.mapping)

    def test_clock_all_bound_fields_and_roles(self):
        pair = self.paired()
        request, tag = pair.begin(self.now)
        reply, good = pair.reply(request, tag, self.now+603*MS, self.now+604*MS, credential_now=self.now)
        for field in ('nonce', 't0', 't1', 't2'):
            bad = replace(reply, **{field:uid() if field == 'nonce' else getattr(reply,field)+1})
            self.assertFalse(pair.verify('clock_reply', bad.canonical(), good, self.now))
        for kind in ('clock_request', 'grant', 'permit'):
            self.assertFalse(pair.verify(kind, reply.canonical(), good, self.now))
        for field in ('session', 'pi_boot', 'edge_boot', 'map_id', 'epoch'):
            old = getattr(pair, field)
            setattr(pair, field, old+1 if field == 'epoch' else uid())
            self.assertFalse(pair.verify('clock_reply', reply.canonical(), good, self.now))
            setattr(pair, field, old)
        self.assertFalse(pair.verify('clock_reply', reply.canonical(), b'bad', self.now))

    def test_unpaired_unknown_profile_and_pair_reflection(self):
        with self.assertRaises(PermissionError): self.pair.begin(self.now)
        with self.assertRaises(PermissionError):
            Pair(self.store,uid(),uid(),self.now,maintenance=True,drive_off=True,profile=2)
        pi, edge = self.pair.prove(self.now)
        with self.assertRaises(PermissionError): self.pair.accept(edge, pi, self.now)
        self.assertFalse(self.pair.paired)

    def test_clock_timeout_future_expiry_and_step(self):
        pair = self.paired()
        for rx, tx, receipt in ((603,604,501),(603,604,0),(700,800,2)):
            if not pair.paired:
                pair.challenge=uid();pair.last_reply_t0=-1;pair.accept(*pair.prove(self.now),self.now)
            request, tag = pair.begin(self.now)
            reply, tag = pair.reply(request,tag,self.now+rx*MS,self.now+tx*MS,credential_now=self.now)
            with self.assertRaises(ValueError): pair.finish(reply,tag,self.now+receipt*MS)
        self.pair.close()
        self.pair.challenge=uid()
        self.pair.last_reply_t0=-1
        self.clock()
        with self.assertRaises(PermissionError): self.pair.check(self.now+1002*MS)
        self.assertFalse(self.pair.paired)

    def test_rotation_revocation_expiry_invalidate_live_pair(self):
        for operation in ('rotate','revoke','expire','restart'):
            with self.subTest(operation=operation):
                self.setUp()
                self.clock()
                old = self.pair.sign('permit',b'fixture',self.now)
                if operation == 'rotate':
                    self.store.provision(self.now,5000*MS,maintenance=True,drive_off=True)
                elif operation == 'revoke': self.store.revoke()
                elif operation == 'restart':
                    peer = Pair(self.store,self.pair.pi_boot,uid(),self.now,maintenance=True,drive_off=True)
                    self.assertFalse(peer.verify('permit',b'fixture',old,self.now))
                    self.pair.close()
                when = self.now+5000*MS if operation == 'expire' else self.now+3*MS
                with self.assertRaises(PermissionError): self.pair.check(when)
                self.assertFalse(self.pair.paired)
                self.assertIsNone(self.pair.mapping)

    def test_outstanding_replayed_and_malformed_clock_retire_map(self):
        self.clock()
        pair=self.pair
        request,tag=pair.begin(self.now+3*MS)
        with self.assertRaises(PermissionError):pair.begin(self.now+4*MS)
        reply,tag=pair.reply(request,tag,self.now+606*MS,self.now+607*MS,credential_now=self.now+3*MS)
        with self.assertRaises(PermissionError):
            pair.reply(request,pair.sign('clock_request',request.canonical(),self.now),
                       self.now+608*MS,self.now+609*MS,credential_now=self.now+4*MS)
        with self.assertRaises(ValueError):
            pair.finish(replace(reply,t2=reply.t1-1),tag,self.now+5*MS)
        self.assertIsNone(pair.mapping)
        self.assertFalse(pair.paired)

    def test_durable_revocation_restart_and_torn_rotation_fail_closed(self):
        epoch=self.store.active
        saved=(self.store.directory/'credential').read_bytes()
        self.store.revoke()
        # Simulate a key file surviving deletion after a crash. Tombstone wins.
        path=self.store.directory/'credential'
        path.write_bytes(saved);os.chmod(path,0o600)
        reopened=CredentialStore(self.store.directory)
        self.assertIsNone(reopened.active)
        with self.assertRaises(PermissionError):reopened.key(epoch,self.now)
        new=reopened.provision(self.now,MS,maintenance=True,drive_off=True)
        self.assertGreater(new,epoch)
        # Simulate a crash after the key commit but before the matching state commit.
        reopened._write('state',struct.pack('<II',epoch,epoch))
        with self.assertRaises(PermissionError):CredentialStore(reopened.directory).key(epoch,self.now)

    def test_local_off_and_private_storage_required(self):
        for maintenance, drive_off in ((False,True),(True,False)):
            with self.assertRaises(PermissionError):
                self.store.provision(self.now,MS,maintenance=maintenance,drive_off=drive_off)
        path = self.store.directory/'credential'
        os.chmod(path,0o644)
        with self.assertRaises(PermissionError): self.store.key(self.store.active,self.now)
        os.chmod(path,0o600)
        path.unlink(); path.symlink_to('absent')
        with self.assertRaises(PermissionError): self.store.key(self.store.active,self.now)


class SerialTests(unittest.TestCase):
    def samples(self):
        identity = uid()
        return [sp.Packet(kind,identity,i+1,values) for i,(kind,values) in enumerate([
            (sp.HELLO,(uid(),uid(),uid(),1,1)),(sp.HELLO_ACK,(uid(),uid(),uid(),1,1)),
            (sp.REGISTER,(uid(),uid(),uid(),1,100,10000,.25,Primitive().max_v_m_s,0,0,1,0.,0.)),
            (sp.COMMAND,(uid(),2,100,.01,0.,.25,0.,9000)),(sp.INHIBIT,(2,)),
            (sp.STATE,(1000,bytes(16),0,0,1,0,0,15,0,65535,0,0,0.,0.,7,4.8,1)),
            (sp.RANGES,(4,*sum(([i,1000,1,1.] for i in range(4)),[]))),
            (sp.EVENT,(1000,1,8,1,uid())),(sp.CHALLENGE,(1,1000,150001000)),
            (sp.ACK,(1,1,0,1000)),(sp.FAULT,(1000,13,1))])]

    def test_all_frame_types_fragmentation_and_coalescing(self):
        for packet in self.samples():
            data=sp.encode(packet)
            self.assertLessEqual(len(data),194)
            normalized=sp.decode(data)
            for cut in range(1,len(data)):
                parser=sp.StreamParser()
                self.assertEqual(parser.feed(data[:cut],0),[])
                self.assertEqual(parser.feed(data[cut:],MS),[normalized])
        data=b''.join(sp.encode(p) for p in self.samples())
        self.assertEqual(len(sp.StreamParser().feed(data,0)),11)

    def test_partial_timeout_overflow_crc_and_resynchronization(self):
        data=sp.encode(self.samples()[2])
        parser=sp.StreamParser()
        self.assertEqual(parser.feed(data[:15],0),[])
        parser.tick(25*MS)
        self.assertEqual(parser.feed(data[15:],26*MS),[])
        self.assertEqual(len(parser.feed(data,27*MS)),1)
        self.assertEqual(parser.feed(b'x'*10000+b'\0',28*MS),[])
        self.assertEqual(len(parser.buffer),0)
        for i in range(len(data)-1):
            broken=bytearray(data);broken[i]^=1
            self.assertEqual(parser.feed(bytes(broken),29*MS),[])
            # A corrupted COBS code can itself become a delimiter; recover explicitly.
            parser.feed(b'\0',29*MS)
        self.assertEqual(len(parser.feed(data,30*MS)),1)

    def test_unknown_nonfinite_and_bad_semantics(self):
        packet=self.samples()[3]
        for changes in ({'kind':99},{'seq':0},{'session':bytes(16)}):
            with self.assertRaises(ValueError): sp.encode(replace(packet,**changes))
        for index,value in ((2,151),(3,float('nan')),(4,.1),(6,.1)):
            values=list(packet.values);values[index]=value
            with self.assertRaises(ValueError): sp.encode(replace(packet,values=tuple(values)))
        ranges=self.samples()[6]
        values=list(ranges.values);values[3]=0;values[4]=1.
        with self.assertRaises(ValueError): sp.encode(replace(ranges,values=tuple(values)))

    def test_session_direction_replay_and_handshake(self):
        packet=self.samples()[0]
        session=sp.Session((sp.COMMAND,sp.INHIBIT))
        session.establish(packet,*packet.values[:3])
        command=replace(self.samples()[3],session=packet.session,seq=2)
        session.accept(command)
        for bad in (command,replace(command,session=uid(),seq=3),replace(packet,seq=3)):
            with self.assertRaises(ValueError): session.accept(bad)


class PrivateCommandTests(unittest.TestCase):
    def test_deadlines_replay_context_and_inhibit_dominate(self):
        context=Context(*(uid() for _ in range(7)))
        boot,session=uid(),uid()
        slot=LatestCommand(boot,session,context)
        def data(seq=1,created=0,deadline=100*MS,**changes):
            fields={'context':context.canonical(),'boot':boot,'session':session,
                    'seq':seq,'created':created,'deadline':deadline,**changes}
            return slot.HEADER.pack(*fields.values())+b'command'
        slot.put(data(),MS)
        with self.assertRaises(ValueError): slot.take(100*MS)
        for bad in (data(),data(seq=2,context=b'x'*112),data(seq=2,boot=uid()),
                    data(seq=2,session=uid()),data(seq=2,created=2*MS),data(seq=2,deadline=151*MS)):
            with self.assertRaises(ValueError): slot.put(bad,MS)
        slot.put(data(seq=2),MS)
        slot.put(b'INHIBIT',MS)
        self.assertEqual(slot.take(MS),b'INHIBIT')
        with self.assertRaises(ValueError): slot.put(data(seq=3),MS)


class LifecycleTests(unittest.TestCase):
    def test_selected_callbacks_finish_before_guard_shutdown(self):
        from types import SimpleNamespace
        from lab.ros_lifecycle import quiesce
        state={'alive':True,'retrieved':0}
        class Future:
            def done(self):return True
            def cancelled(self):return False
            def result(self):
                self.assert_alive()
                state['retrieved']+=1
            def assert_alive(self):
                if not state['alive']:raise RuntimeError('destroyed guard')
        def shutdown(**kwargs):
            self.assertEqual(state['retrieved'],3)
            state['alive']=False
            return True
        executor=SimpleNamespace(_futures=[Future() for _ in range(3)],shutdown=shutdown)
        node=SimpleNamespace(executor=executor)
        quiesce(node,executor)
        self.assertIsNone(node.executor)

    def test_late_callback_failure_is_propagated_after_cleanup(self):
        from types import SimpleNamespace
        from lab.ros_lifecycle import quiesce
        state={'shutdown':False,'retrieved':0}
        class Future:
            def done(self):return True
            def cancelled(self):return False
            def result(self):
                state['retrieved']+=1
                raise ValueError('injected callback failure')
        def shutdown(**kwargs):state['shutdown']=True;return True
        executor=SimpleNamespace(_futures=[Future(),Future()],shutdown=shutdown)
        with self.assertRaises(ExceptionGroup) as error:
            quiesce(SimpleNamespace(executor=executor),executor)
        self.assertTrue(state['shutdown'])
        self.assertEqual(state['retrieved'],2)
        self.assertEqual(len(error.exception.exceptions),2)


class AsyncAdapterTests(unittest.TestCase):
    def test_command_ack_keeps_generation_time_despite_delayed_send(self):
        from types import SimpleNamespace
        from unittest.mock import patch
        from process_lab import ProcessWire
        from lab import wire as old
        c=Context(*(uid() for _ in range(7)))
        cfg={'mcu_boot':c.mcu_boot,'pi_boot':c.robot_boot,'serial_session':uid()}
        wire=ProcessWire(cfg,{},object());wire.c=c
        wire.challenge_deadline=120*MS
        wire.pi=SimpleNamespace(grant=True,last_cmd_v=.001,last_cmd_time=50*MS,
            goal_deadline=500*MS,permit_deadline=250*MS,
            snapshot=SimpleNamespace(valid_until=200*MS))
        payload=old.CMD.pack(c.goal_id,3,80,.02,0.,.1)
        frame=old.encode(old.Frame(old.COMMAND,cfg['serial_session'],4,payload))
        with patch('process_lab.now',return_value=110*MS), patch('process_lab.send_latest') as sent_bytes:
            self.assertFalse(wire.transmit(wire._writer,frame,100*MS,authority_deadline=200*MS))
        kind,values,sent=wire.pending[5]
        self.assertEqual(sent,100*MS)  # 10 ms transport work cannot shift rate/acceleration history.
        self.assertAlmostEqual(values[3],.011)
        self.assertEqual(kind,old.COMMAND)
        self.assertEqual(LatestCommand.HEADER.unpack_from(sent_bytes.call_args.args[1])[-2:],(100*MS,117_500_000))
        with patch('process_lab.now',return_value=130*MS), patch('process_lab.send_latest') as unsent:
            self.assertFalse(wire.transmit(wire._writer,frame,101*MS,authority_deadline=200*MS))
            self.assertEqual(wire.queued_generation,100*MS)
            self.assertEqual(len(wire.pending),1)
            unsent.assert_not_called()
        with patch('process_lab.now',return_value=200*MS), patch('process_lab.send_latest') as unsent:
            with self.assertRaisesRegex(ValueError,'authority aged before private write'):
                wire.transmit(wire._writer,frame,101*MS,authority_deadline=200*MS)
            unsent.assert_not_called()


class ChallengeRecoveryTests(unittest.TestCase):
    def prepared(self):
        from lab.rig import Rig
        from process_lab import ProcessMCU
        rig=Rig();rig.mcu.__class__=ProcessMCU
        rig.moving();rig.advance(45)
        first=rig.mcu.issue_challenge(rig.mt)
        self.assertIsNotNone(first)
        lease=rig.mcu.lease
        rig.advance(21)
        second=rig.mcu.issue_challenge(rig.mt)
        self.assertNotEqual(first,second)
        self.assertEqual(rig.mcu.lease,lease)
        return rig,first,second,lease

    def test_expired_challenge_replacement_cannot_renew_lease(self):
        from lab import wire as old
        rig,first,second,lease=self.prepared()
        payload=old.CMD.pack(rig.pi.grant.context.goal_id,first,100,rig.mcu.v,0.,.1)
        packet=old.encode(old.Frame(old.COMMAND,rig.pi.session,rig.mcu.seq+1,payload))
        self.assertFalse(rig.mcu.receive(packet,rig.mt))
        self.assertEqual(rig.mcu.lease,lease)
        while rig.mt<lease:
            rig.advance(1);rig.mcu.issue_challenge(rig.mt)
        self.assertIsNone(rig.hw.epoch)
        self.assertEqual(rig.mcu.output,0)

    def test_fresh_counter_recovers_missed_window_with_original_authority(self):
        rig,first,second,lease=self.prepared()
        self.assertIsNotNone(rig.pi.command(rig.pt,rig.mt,second,rig.pt))
        self.assertGreater(rig.mcu.output,0)
        self.assertGreater(rig.mcu.lease,lease)
        # Recovery still cannot survive loss of the original live permit.
        rig.advance(151)
        self.assertIsNone(rig.hw.epoch)
        self.assertEqual(rig.mcu.output,0)
