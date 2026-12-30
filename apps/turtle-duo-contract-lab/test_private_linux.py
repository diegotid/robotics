"""Actual Linux permission, credential, queue and exclusive virtual-device checks."""
import errno
import multiprocessing as mp
import os
from pathlib import Path
import socket
import tempfile
import time
import unittest
from private_transport import PrivateListener, VirtualSerial, receive_latest, send_latest
from ros_roundtrip import guard


def client(path,ready,release):
    ready.wait()
    peer=socket.socket(socket.AF_UNIX,socket.SOCK_SEQPACKET)
    peer.connect(path)
    peer.send(b'authorized')
    release.wait(2)
    peer.close()


class LinuxBoundaryTests(unittest.TestCase):
    def test_exact_peer_pid_uid_permissions_and_single_writer(self):
        with tempfile.TemporaryDirectory() as root:
            os.chmod(root,0o700)
            path=str(Path(root)/'private.sock')
            ready,release=mp.Event(),mp.Event()
            proc=mp.Process(target=client,args=(path,ready,release));proc.start()
            listener=PrivateListener(root,'private.sock',proc.pid,os.getuid())
            try:
                self.assertEqual(os.stat(path).st_mode&0o777,0o600)
                intruder=socket.socket(socket.AF_UNIX,socket.SOCK_SEQPACKET);intruder.connect(path)
                with self.assertRaises(PermissionError):listener.accept()
                intruder.close()
                ready.set()
                until=time.monotonic()+1
                peer=None
                while peer is None and time.monotonic()<until:
                    try:peer=listener.accept()
                    except BlockingIOError:time.sleep(.001)
                self.assertIsNotNone(peer)
                until=time.monotonic()+1
                data=None
                while data is None and time.monotonic()<until:
                    data=receive_latest(peer)
                self.assertEqual(data,b'authorized')
                second=socket.socket(socket.AF_UNIX,socket.SOCK_SEQPACKET);second.connect(path)
                with self.assertRaises(PermissionError):listener.accept()
                second.close()
            finally:
                release.set();ready.set();proc.join(2)
                if proc.is_alive():proc.terminate();proc.join()
                listener.close()
            self.assertFalse(Path(path).exists())
            os.chmod(root,0o755)
            with self.assertRaises(PermissionError):PrivateListener(root,'bad.sock',os.getpid(),os.getuid())
        with tempfile.TemporaryDirectory() as root:
            os.chmod(root,0o700)
            listener=PrivateListener(root,'uid.sock',os.getpid(),os.getuid()+1)
            peer=socket.socket(socket.AF_UNIX,socket.SOCK_SEQPACKET);peer.connect(str(listener.path))
            try:
                with self.assertRaises(PermissionError):listener.accept()
            finally:peer.close();listener.close()

    def test_kernel_packets_overflow_inhibit_and_backpressure(self):
        a,b=socket.socketpair(socket.AF_UNIX,socket.SOCK_SEQPACKET)
        a.setblocking(False);b.setblocking(False)
        try:
            send_latest(a,b'old');send_latest(a,b'new')
            self.assertEqual(receive_latest(b),b'new')
            send_latest(a,b'old');send_latest(a,b'INHIBIT');send_latest(a,b'later')
            self.assertEqual(receive_latest(b),b'INHIBIT')
            # The consumer retires its context on inhibit; later bytes cannot rearm it.
            self.assertEqual(receive_latest(b),b'later')
            a.send(b'x'*513)
            with self.assertRaises(ValueError):receive_latest(b)
            for i in range(9):a.send(bytes([i+1]))
            with self.assertRaises(BufferError):receive_latest(b)
            while receive_latest(b) is not None:pass
            a.setsockopt(socket.SOL_SOCKET,socket.SO_SNDBUF,4096)
            with self.assertRaises(BufferError):
                for _ in range(1000):send_latest(a,b'x'*512)
        finally:a.close();b.close()

    def test_incomplete_actual_pty_write_fault_and_parser_nonadmission(self):
        from unittest.mock import patch
        from lab import serial_protocol as sp
        from lab.contracts import MS, uid
        from process_lab import write_raw_serial
        serial=VirtualSerial()
        try:
            packet=sp.Packet(sp.COMMAND,uid(),1,(uid(),1,50,.01,0.,.1,0.,100))
            raw=sp.encode(packet)
            real_write=os.write
            # Deliberately inject the short count while really transmitting
            # only that prefix through the fresh isolated PTY.
            with patch('process_lab.os.write',side_effect=lambda fd,data:real_write(fd,data[:7])) as output:
                with self.assertRaises(BufferError):write_raw_serial(serial.slave,raw)
                output.assert_called_once()
            import select
            self.assertTrue(select.select([serial.master],[],[],1)[0])
            first=os.read(serial.master,4096)
            self.assertEqual(first,raw[:7])
            parser=sp.StreamParser()
            self.assertEqual(parser.feed(first,0),[])
            parser.tick(25*MS)
            self.assertEqual(parser.feed(raw[7:],26*MS),[])
            self.assertEqual(len(parser.feed(raw,27*MS)),1)  # delimiter recovery only, not a retry authorization
        finally:serial.close()

    def test_exclusive_allocated_pty_and_close(self):
        serial=VirtualSerial()
        try:
            with self.assertRaises(OSError) as error:os.open(serial.path,os.O_RDWR|os.O_NOCTTY)
            self.assertEqual(error.exception.errno,errno.EBUSY)
            os.write(serial.slave,b'virtual-only')
            self.assertEqual(os.read(serial.master,64),b'virtual-only')
        finally:serial.close()
        with self.assertRaises(OSError):os.fstat(serial.slave)
        fresh_read,fresh_write=os.pipe()
        try:
            serial.close()  # Must not close descriptors reused after the first close.
            os.fstat(fresh_read);os.fstat(fresh_write)
        finally:os.close(fresh_read);os.close(fresh_write)


class KillSafeFixtureTests(unittest.TestCase):
    def test_killed_semaphore_owner_demonstrates_old_harness_failure(self):
        import signal
        lock=mp.RLock()
        parent,child=mp.Pipe(duplex=False)
        def owner():
            lock.acquire();child.send(True)
            time.sleep(10)
        proc=mp.Process(target=owner);proc.start()
        try:
            self.assertTrue(parent.poll(2));self.assertTrue(parent.recv())
            os.kill(proc.pid,signal.SIGKILL);proc.join(1)
            # The semaphore survives its owner. A watchdog using it is not independent.
            self.assertFalse(lock.acquire(timeout=.02))
        finally:
            if proc.is_alive():proc.kill();proc.join(1)
            parent.close();child.close()

    def test_atomic_latch_clear_survives_suspended_writer(self):
        import signal
        from atomic_fixture import AtomicCell, AtomicEvent
        from process_lab import Physical
        active=AtomicCell();stop=AtomicEvent()
        shared={'active':active,'epoch':mp.RawArray('B',16),'cutoff':AtomicCell(),
                'reason':AtomicCell(), 'watchdog':AtomicCell()}
        hw=Physical(shared);hw.epoch=b'x'*16
        parent,child=mp.Pipe(duplex=False)
        def writer():
            child.send(True)
            while not stop.is_set():
                shared['watchdog'].value=time.monotonic_ns()+150_000_000
                _=hw.epoch
        proc=mp.Process(target=writer);proc.start()
        try:
            self.assertTrue(parent.poll(2));self.assertTrue(parent.recv())
            os.kill(proc.pid,signal.SIGSTOP)
            stamp=time.monotonic_ns();hw.trip('WATCHDOG')
            self.assertIsNone(hw.epoch)
            self.assertGreaterEqual(shared['cutoff'].value,stamp)
            self.assertLess(time.monotonic_ns()-stamp,150_000_000)
            with self.assertRaises(AssertionError):hw.epoch=b'y'*16
            sample=AtomicCell(.125);self.assertEqual(sample.value,.125)
        finally:
            stop.set();os.kill(proc.pid,signal.SIGCONT);proc.join(1)
            if proc.is_alive():proc.kill();proc.join(1)
            parent.close();child.close()


def restored_client(path,ready,release,payload):
    ready.wait()
    peer=socket.socket(socket.AF_UNIX,socket.SOCK_SEQPACKET)
    peer.connect(path)
    send_latest(peer,payload)
    send_latest(peer,b'PARKED_QUERY')
    import select
    assert select.select([peer],[],[],1)[0] and peer.recv(512)==b'PARKED_ACK'
    release.wait(2)
    peer.close()


class RestartBoundaryTests(unittest.TestCase):
    def test_new_supervised_peer_can_connect_but_old_context_is_denied(self):
        from lab.contracts import Context, uid
        from private_transport import LatestCommand
        with tempfile.TemporaryDirectory() as root:
            old=Context(*(uid() for _ in range(7)))
            old_session=uid()
            fresh=Context(*(uid() for _ in range(7)))
            fresh_session=uid()
            path=str(Path(root)/'restore.sock')
            # Preserve the old bytes, not a new receipt-based deadline.
            created=time.monotonic_ns()
            old_bytes=LatestCommand.HEADER.pack(old.canonical(),old.robot_boot,old_session,1,
                                                created,created+150_000_000)+b'old'
            old_pid=None
            for ctx,session,expected in ((old,old_session,True),(fresh,fresh_session,False)):
                ready,release=mp.Event(),mp.Event()
                proc=mp.Process(target=restored_client,args=(path,ready,release,old_bytes))
                proc.start()
                listener=PrivateListener(root,'restore.sock',proc.pid,os.getuid())
                try:
                    if old_pid is not None:
                        self.assertNotEqual(proc.pid,old_pid)
                    ready.set()
                    until=time.monotonic()+1
                    peer=None
                    while peer is None and time.monotonic()<until:
                        try:peer=listener.accept()
                        except BlockingIOError:time.sleep(.001)
                    self.assertIsNotNone(peer)
                    import select
                    packets=[]
                    for _ in range(2):
                        self.assertTrue(select.select([peer],[],[],1)[0])
                        packets.append(peer.recv(512))
                    self.assertEqual(packets,[old_bytes,b'PARKED_QUERY'])
                    slot=LatestCommand(ctx.robot_boot,session,ctx)
                    if expected:
                        # Verify header logically using original creation. The
                        # real IPC delivery above does not prove a timing bound.
                        slot.put(packets[0],created)
                        self.assertEqual(slot.take(created),old_bytes)
                        slot.put(b'INHIBIT',created)
                        with self.assertRaises(ValueError):slot.put(old_bytes,created)
                    else:
                        with self.assertRaises(ValueError):slot.put(packets[0],created)
                    send_latest(peer,b'PARKED_ACK')
                    old_pid=proc.pid
                finally:
                    release.set();ready.set();proc.join(2)
                    if proc.is_alive():proc.terminate();proc.join(1)
                    listener.close()
                self.assertEqual(proc.exitcode,0)


if __name__=='__main__':
    guard()
    unittest.main()
