"""Private temporary synthetic material for isolated tests; never system trust.

No secret content is supplied in process arguments or written to public logs.
Only files owned by this newly created temporary tree are deleted by cleanup.
"""
import hashlib
import os
from pathlib import Path
import ssl
import subprocess
import tempfile

from .portable import CredentialStore, MS, uid


class Material:
    def __init__(self):
        self.temp = tempfile.TemporaryDirectory(prefix='quillo-native-e2-')
        self.root = Path(self.temp.name); os.chmod(self.root, 0o700)
        self.binding = dict(epoch=1, session=uid(), pi_boot=uid(), edge_boot=uid(), map_id=uid())
        self.challenge = uid()
        self.command('req', '-x509', '-newkey', 'rsa:2048', '-nodes', '-days', '1',
                     '-subj', '/CN=E2-synthetic-CA', '-keyout', 'ca.key', '-out', 'ca.crt')
        self.command('req', '-x509', '-newkey', 'rsa:2048', '-nodes', '-days', '1',
                     '-subj', '/CN=E2-untrusted-CA', '-keyout', 'wrong.key', '-out', 'wrong.crt')
        for role, ca, purpose in [('pi', 'ca', 'serverAuth'), ('mac', 'ca', 'clientAuth'),
                                   ('other', 'ca', 'clientAuth'), ('untrusted', 'wrong', 'clientAuth')]:
            self.command('req', '-new', '-newkey', 'rsa:2048', '-nodes', '-subj', '/CN=E2-synthetic-'+role,
                         '-keyout', role+'.key', '-out', role+'.csr')
            self.write(role+'.ext', ('extendedKeyUsage='+purpose+'\nbasicConstraints=CA:FALSE\n').encode())
            self.command('x509', '-req', '-in', role+'.csr', '-CA', ca+'.crt', '-CAkey', ca+'.key',
                         '-CAcreateserial', '-days', '1', '-extfile', role+'.ext', '-out', role+'.crt')
        for path in self.root.iterdir(): os.chmod(path, 0o600)

    def command(self, *args):
        # OpenSSL generates keys directly in the private tree. Captures contain
        # diagnostics only; neither argv nor stdout ever contains key material.
        subprocess.run(['openssl']+list(args), cwd=self.root, check=True,
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=15)
        for path in self.root.iterdir(): os.chmod(path, 0o600)

    def write(self, name, data):
        fd = os.open(self.root/name, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        with os.fdopen(fd, 'wb') as stream: stream.write(data)

    def pin(self, role):
        der = ssl.PEM_cert_to_DER_cert((self.root/(role+'.crt')).read_text())
        return hashlib.sha256(der).hexdigest()

    def credentials(self, clock):
        import struct
        # Separate stores and role-local monotonic lifetime. Ingress never gets
        # either path/object. This is the existing filesystem backend.
        key = os.urandom(32); stores = []
        for role in ('native', 'gate'):
            store = CredentialStore(self.root/(role+'-keys')); now = clock()
            store._write('credential', struct.pack('<IQQ', 1, now, now+600_000*MS)+key)
            store._write('state', struct.pack('<II', 1, 1))
            stores.append(CredentialStore(store.directory))
        return stores

    def close(self): self.temp.cleanup()
