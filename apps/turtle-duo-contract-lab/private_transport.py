"""Linux-only private E1 IPC and exclusive freshly allocated PTY ownership.

No supplied hardware path can be opened. SO_PEERCRED binds exact supervisor-
selected PID and UID; filesystem ACLs alone do not authenticate a writer.
"""
import fcntl
import os
from pathlib import Path
import socket
import stat
import struct
import termios
import time
import tty

MAX_IPC = 512


class PrivateListener:
    def __init__(self, directory, name, expected_pid, expected_uid):
        root = Path(directory)
        info = root.lstat()
        if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or stat.S_IMODE(info.st_mode) != 0o700:
            raise PermissionError('private IPC directory')
        if '/' in name or not name:
            raise ValueError('IPC name')
        self.path = root / name
        self.expected = expected_pid, expected_uid
        self.socket = socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET)
        self.socket.setblocking(False)
        self.socket.bind(str(self.path))
        os.chmod(self.path, 0o600)
        self.socket.listen(1)
        self.peer = None

    def accept(self):
        peer, _ = self.socket.accept()
        pid, uid, _ = struct.unpack('3i', peer.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))
        if self.peer is not None or (pid, uid) != self.expected:
            peer.close()
            raise PermissionError('exclusive IPC peer credentials')
        peer.setblocking(False)
        self.peer = peer
        return peer

    def close(self):
        if self.peer is not None:
            self.peer.close()
        self.socket.close()
        self.path.unlink(missing_ok=True)


def receive_latest(peer):
    """Drain at most eight packets; overflow faults rather than growing a queue.

    Inhibit dominates the whole batch. No receipt timestamp replaces origin time.
    Kernel buffering is finite; stale data must still fail command deadlines.
    """
    latest = None
    for _ in range(8):
        try:
            data, _, flags, _ = peer.recvmsg(MAX_IPC)
        except BlockingIOError:
            return latest
        if not data:
            raise ConnectionError('IPC peer closed')
        if flags & socket.MSG_TRUNC:
            raise ValueError('IPC oversized packet')
        if data == b'INHIBIT':
            return data
        latest = data
    raise BufferError('IPC flood: bounded drain exceeded')


def send_latest(peer, data):
    if type(data) is not bytes or not 0 < len(data) <= MAX_IPC:
        raise ValueError('IPC bounds')
    try:
        count = peer.send(data, socket.MSG_DONTWAIT | socket.MSG_NOSIGNAL)
    except BlockingIOError as error:
        raise BufferError('IPC backpressure: inhibit, never queue commands') from error
    if count != len(data):
        raise ConnectionError('IPC partial datagram')


class VirtualSerial:
    """Supervisor-created PTY only; one gateway owns slave, one fake MCU master.

    TIOCEXCL denies later opens (CAP_SYS_ADMIN is dropped by launcher); flock
    rejects a second cooperating owner even for inherited descriptors.
    """
    def __init__(self):
        self.master, self.slave = os.openpty()
        tty.setraw(self.slave)
        self.path = os.ttyname(self.slave)
        if not self.path.startswith('/dev/pts/'):
            self.close()
            raise PermissionError('isolated Linux PTY required')
        os.set_blocking(self.master, False)
        os.set_blocking(self.slave, False)
        fcntl.ioctl(self.slave, termios.TIOCEXCL)
        fcntl.flock(self.slave, fcntl.LOCK_EX | fcntl.LOCK_NB)

    def close(self):
        descriptors=(self.master,self.slave)
        self.master=self.slave=-1
        for fd in descriptors:
            if fd<0:continue
            try:
                os.close(fd)
            except OSError:
                pass


class LatestCommand:
    """One command slot; strict boot/session/sequence and immutable local expiry."""
    HEADER = struct.Struct('<112s16s16sQQQ')  # gate boot, session, seq, creation, deadline

    def __init__(self, boot, session, context):
        self.context = context.canonical()
        self.boot, self.session, self.seq, self.slot = boot, session, 0, None
        self.retired = False

    def put(self, data, now):
        if data == b'INHIBIT':
            self.slot = data
            self.retired = True
            return
        if len(data) <= self.HEADER.size:
            raise ValueError('IPC command length')
        context, boot, session, seq, created, deadline = self.HEADER.unpack_from(data)
        if (self.retired or context != self.context or boot != self.boot or session != self.session or not self.seq < seq < 2**64-1
                or not created <= now < deadline or not 0 < deadline-created <= 150_000_000):
            self.slot = None
            raise ValueError('IPC stale/context/replay')
        self.seq, self.slot = seq, data

    def take(self, now):
        value, self.slot = self.slot, None
        if value is not None and value != b'INHIBIT' and now >= self.HEADER.unpack_from(value)[-1]:
            raise ValueError('IPC expired before serial write')
        return value
