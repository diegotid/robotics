"""E1 reference profile: standard HMAC-SHA256, explicit roles and fail-closed pairing.

Only synthetic, locally provisioned laboratory credentials are supported. This
module does not provision devices, authenticate a ROS graph, or approve hardware.
Canonical bytes are independent of CDR, JSON, wall time and platform byte order.
"""
from dataclasses import dataclass
import hashlib
import hmac
import os
from pathlib import Path
import secrets
import stat
import struct
from .contracts import ClockMap, Grant, Permit, MS, ident, uint, uid

PROFILE = 1
REVISION = b"quillo-e1-hmac-sha256-v1"
KINDS = {"clock_request": 1, "clock_reply": 2, "grant": 3, "permit": 4}
HEADER = struct.Struct("<HHI16s16s16s16sH")


def canonical(kind, epoch, session, pi_boot, edge_boot, map_id, payload):
    if (kind not in KINDS or not uint(epoch, 32) or epoch == 0
            or not all(ident(v) for v in (session, pi_boot, edge_boot, map_id))
            or type(payload) is not bytes or len(payload) > 1024):
        raise ValueError("security envelope")
    return (b"QUILLO-E1/AUTH\0" + bytes([len(REVISION)]) + REVISION
            + HEADER.pack(PROFILE, KINDS[kind], epoch, session, pi_boot,
                          edge_boot, map_id, len(payload)) + payload)


class CredentialStore:
    """Owner-only atomic local store; expiry/revocation also invalidates live pairs.

    This is a filesystem reference backend, not a production keystore. Provision
    and rotation are local maintenance operations with the virtual drive OFF.
    No key material is returned in diagnostics. Revocation is monotonic per store.
    """
    def __init__(self, directory):
        self.directory = Path(directory)
        self.directory.mkdir(mode=0o700, parents=False, exist_ok=True)
        self._check(self.directory, 0o700, directory=True)
        self.generation = 0
        self.active = None
        self.revoked = set()
        state_path = self.directory / "state"
        if state_path.exists():
            self.generation, active = self._state()
            self.active = active or None
        elif (self.directory / "credential").exists():
            raise PermissionError("unversioned credential store")

    def _read(self, name, size):
        path = self.directory / name
        self._check(path, 0o600)
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
        with os.fdopen(fd, "rb") as stream:
            info = os.fstat(stream.fileno())
            if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid()
                    or stat.S_IMODE(info.st_mode) != 0o600 or info.st_nlink != 1):
                raise PermissionError("opened credential ownership or permissions")
            data = stream.read(size+1)
        if len(data) != size:
            raise ValueError("credential record length")
        return data

    def _state(self):
        generation, active = struct.unpack("<II", self._read("state",8))
        if not generation or active > generation:
            raise ValueError("credential state")
        return generation, active

    def _sync_directory(self):
        fd = os.open(self.directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try: os.fsync(fd)
        finally: os.close(fd)

    def _write(self, name, data):
        temporary = self.directory / (name+".new")
        fd = os.open(temporary, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
        try:
            with os.fdopen(fd, "wb") as stream:
                stream.write(data)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary,self.directory/name)
            self._sync_directory()
        finally: temporary.unlink(missing_ok=True)

    @staticmethod
    def _check(path, mode, directory=False):
        info = path.lstat()
        expected = stat.S_ISDIR if directory else stat.S_ISREG
        if not expected(info.st_mode) or info.st_uid != os.getuid() or stat.S_IMODE(info.st_mode) != mode:
            raise PermissionError("credential ownership or permissions")

    def provision(self, now, lifetime_ns, *, maintenance, drive_off):
        if not maintenance or not drive_off or not uint(now) or not uint(lifetime_ns) or not 0 < lifetime_ns <= 24*3600*10**9:
            raise PermissionError("local OFF maintenance required")
        self._check(self.directory, 0o700, directory=True)
        if not uint(now+lifetime_ns) or self.generation >= 2**32-1:
            raise ValueError("credential generation or expiry overflow")
        epoch = self.generation+1
        data = struct.pack("<IQQ", epoch, now, now+lifetime_ns) + secrets.token_bytes(32)
        # A crash between the two commits yields mismatched records and denies use.
        self._write("credential",data)
        self._write("state",struct.pack("<II",epoch,epoch))
        if self.active is not None:
            self.revoked.add(self.active)
        self.active = self.generation = epoch
        return epoch

    def credential(self, epoch, now):
        if not uint(epoch,32) or epoch==0 or not uint(now):
            raise PermissionError("credential epoch or clock")
        self._check(self.directory, 0o700, directory=True)
        generation, active = self._state()
        if active != epoch or epoch != self.active or epoch in self.revoked:
            raise PermissionError("rotated or revoked credential")
        data = self._read("credential",52)
        stored, start, end = struct.unpack("<IQQ", data[:20])
        if stored != epoch or not start <= now < end:
            raise PermissionError("expired or inconsistent credential")
        return data[20:], end

    def key(self, epoch, now):
        return self.credential(epoch, now)[0]

    def revoke(self):
        self._check(self.directory,0o700,directory=True)
        if self.active is not None:
            self.revoked.add(self.active)
        if self.generation:
            # Durable tombstone precedes deletion; a surviving key cannot revive it.
            self._write("state",struct.pack("<II",self.generation,0))
        self.active = None
        (self.directory / "credential").unlink(missing_ok=True)
        self._sync_directory()


@dataclass(frozen=True)
class ClockPacket:
    nonce: bytes
    t0: int
    t1: int = 0
    t2: int = 0

    def canonical(self):
        if not ident(self.nonce) or not all(uint(t) for t in (self.t0, self.t1, self.t2)) or self.t1 > self.t2:
            raise ValueError("clock packet")
        return self.nonce + struct.pack("<QQQ", self.t0, self.t1, self.t2)


class Pair:
    """Mutual proof of key possession, bound to locally selected role/boots/profile.

    Pairing is enabled only by a local OFF fixture, never by a ROS request. Each
    instance owns a fresh session/map; restarting/revoking retires all old bytes.
    A shared key is a gateway credential; inference never receives this object.
    """
    def __init__(self, store, pi_boot, edge_boot, now, *, maintenance, drive_off,
                 profile=PROFILE, session=None, map_id=None):
        if not maintenance or not drive_off or profile != PROFILE or not ident(pi_boot) or not ident(edge_boot):
            raise PermissionError("pair profile or local OFF precondition")
        self.store, self.epoch = store, store.active
        store.key(self.epoch, now)
        self.pi_boot, self.edge_boot = pi_boot, edge_boot
        self.session, self.map_id = session or uid(), map_id or uid()
        self.paired = False
        self.pending = None
        self.last_reply_t0 = -1
        self.mapping = None
        self.challenge = uid()

    def sign(self, kind, payload, now):
        return hmac.digest(self.store.key(self.epoch, now), canonical(kind, self.epoch,
            self.session, self.pi_boot, self.edge_boot, self.map_id, payload), hashlib.sha256)

    def verify(self, kind, payload, tag, now):
        try:
            valid = type(tag) is bytes and len(tag) == 32 and hmac.compare_digest(self.sign(kind, payload, now), tag)
        except (ValueError, OSError, TypeError):
            self.close()
            return False
        return valid

    def motion_kind(self, value):
        kind = 'grant' if isinstance(value, Grant) else 'permit' if isinstance(value, Permit) else None
        if (not self.paired or kind is None
                or (value.context.robot_boot,value.context.edge_boot,value.context.authority_session,
                    value.clock_map_id) != (self.pi_boot,self.edge_boot,self.session,self.map_id)):
            raise PermissionError("motion pair binding")
        return kind

    def sign_motion(self, value, now):
        """Profile 1 wrapped grant/permit; no legacy MAC fallback."""
        return self.sign(self.motion_kind(value), value.canonical(), now)

    def verify_motion(self, value, now):
        try:
            key, _ = self._fresh_credentials(now)  # Pi must possess the current authenticated map.
            kind = self.motion_kind(value)
            transcript=canonical(kind,self.epoch,self.session,self.pi_boot,self.edge_boot,
                                 self.map_id,value.canonical())
            return type(value.tag) is bytes and len(value.tag)==32 and hmac.compare_digest(
                hmac.digest(key,transcript,hashlib.sha256),value.tag)
        except (ValueError, OSError, TypeError, AttributeError, OverflowError, struct.error):
            return False

    def prove(self, now):
        # Distinct transcript labels prevent reflection between the two roles.
        transcript = b"PAIR/1\0" + self.challenge
        return self.sign("clock_request", transcript, now), self.sign("clock_reply", transcript, now)

    def accept(self, pi_proof, edge_proof, now):
        if self.paired or self.challenge is None:
            self.close()
            raise PermissionError("pair already consumed")
        transcript = b"PAIR/1\0" + self.challenge
        if self.paired or not self.verify("clock_request", transcript, pi_proof, now) or not self.verify("clock_reply", transcript, edge_proof, now):
            self.close()
            raise PermissionError("pair proof")
        self.paired = True
        self.challenge = None

    def begin(self, now):
        if not self.paired or self.pending is not None:
            raise PermissionError("unpaired clock or outstanding request")
        self.store.key(self.epoch, now)
        packet = ClockPacket(uid(), now)
        self.pending = packet
        return packet, self.sign("clock_request", packet.canonical(), now)

    def reply(self, request, tag, now_rx, now_tx, *, credential_now):
        if not self.paired or request.t0<=self.last_reply_t0 or request.t1 or request.t2 or not self.verify("clock_request", request.canonical(), tag, credential_now):
            raise PermissionError("clock request authentication")
        self.last_reply_t0 = request.t0
        packet = ClockPacket(request.nonce, request.t0, now_rx, now_tx)
        return packet, self.sign("clock_reply", packet.canonical(), credential_now)

    def finish(self, reply, tag, now):
        pending, self.pending = self.pending, None  # failed responses also consume request
        self.mapping = None  # No old authorization survives a malformed response.
        try:
            if (not self.paired or pending is None or (reply.nonce, reply.t0) != (pending.nonce, pending.t0)
                    or not self.verify("clock_reply", reply.canonical(), tag, now)):
                raise PermissionError("unmatched or unauthenticated clock")
            self.mapping = ClockMap.from_exchange(self.map_id, self.edge_boot, reply.t0, reply.t1, reply.t2, now)
            return self.mapping
        except (ValueError, PermissionError, TypeError, AttributeError):
            self.close()
            raise

    def _fresh_credentials(self, now):
        """One checked boot-local credential/map/RPC decision, never a new TTL."""
        try:
            key, end = self.store.credential(self.epoch, now)
            if self.pending is not None and now-self.pending.t0>=500*MS:
                raise PermissionError("clock RPC timeout")
            if not self.paired or self.mapping is None:
                raise PermissionError("missing authenticated clock")
            self.mapping.error(now)
            # Map becomes invalid at age 1000 ms or error > 50 ms.
            end = min(end, self.mapping.observed_pi_ns+1000*MS,
                      self.mapping.observed_pi_ns+(50*MS-self.mapping.error_ns)*10000+1)
            if self.pending is not None:
                end = min(end, self.pending.t0+500*MS)
            if now >= end:
                raise PermissionError("expired pair decision")
            return key,end
        except (ValueError, OSError):
            self.close()
            raise PermissionError("pair or clock invalid")

    def freshness_deadline(self, now):
        return self._fresh_credentials(now)[1]

    def check(self, now):
        self.freshness_deadline(now)
        return self.mapping

    def close(self):
        self.paired, self.pending, self.mapping = False, None, None
