"""Ephemeral E2 bench credentials and independent generated-type manifests.

Reads a synthetic random key from stdin, never argv/stdout. Only a new private
scratch directory is allowed. No production store or account is touched.
"""
import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import struct
import sys
import time


def manifest():
    from ament_index_python.packages import get_package_share_directory
    from rclpy.serialization import serialize_message,deserialize_message
    from rosidl_runtime_py.utilities import get_message,get_service,get_action
    root=Path(get_package_share_directory('quillo_interfaces_v1'))
    hashes={}
    for p in root.rglob('*.json'):
        for entry in json.loads(p.read_text()).get('type_hashes',[]):
            name,value=entry['type_name'],entry['hash_string']
            if name in hashes and hashes[name]!=value:raise ValueError('inconsistent generated hashes')
            hashes[name]=value
    if not hashes or not all(v.startswith('RIHS01_') for v in hashes.values()):raise ValueError('missing type hashes')
    checks={}
    for name in ('quillo_interfaces_v1/msg/MotionPermit','quillo_interfaces_v1/srv/PairSession','quillo_interfaces_v1/srv/AuthenticatedClockExchange','quillo_interfaces_v1/action/ExecutePrimitive'):
        cls=(get_message(name) if '/msg/' in name else get_service(name).Request if '/srv/' in name else get_action(name).Goal)
        wire=serialize_message(cls());deserialize_message(wire,cls());checks[name]=len(wire)
    identity=dict(package_version=(root/'package.xml').read_text().split('<version>')[1].split('</version>')[0],generated_hashes=dict(sorted(hashes.items())))
    return dict(**identity,interface_hash=hashlib.sha256(json.dumps(identity,sort_keys=True).encode()).hexdigest(),default_cdr_bytes=checks)


def initialize(root,source):
    from flow_authority import CredentialStore,MS,guard
    guard(source['config']['session'])
    root=Path(root).resolve()
    if Path('/tmp') not in root.parents:raise PermissionError('temporary /tmp E2 fixture only')
    root.mkdir(mode=0o700,parents=False,exist_ok=False)
    fd=os.open(root/'E2_DISCONNECTED_FIXTURE',os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
    with os.fdopen(fd,'wb') as f:f.write(b'QUILLO-E2-FRESH-PTY-ONLY\n')
    cfg=source['config'];cfg['root']=str(root)
    key=base64.b64decode(source['synthetic_key_b64'],validate=True)
    if len(key)!=32:raise ValueError('synthetic key length')
    store=CredentialStore(root/'keys');stamp=time.monotonic_ns()
    # Same disposable key, boot-local credential times on each endpoint. No
    # remote monotonic lifetime is interpreted as a local credential lifetime.
    store._write('credential',struct.pack('<IQQ',1,stamp,stamp+600_000*MS)+key)
    store._write('state',struct.pack('<II',1,1))
    fd=os.open(root/'config.json',os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
    with os.fdopen(fd,'w') as f:json.dump(cfg,f)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('stage',choices=['manifest','initialize']);p.add_argument('--root')
    a=p.parse_args()
    if a.stage=='manifest':print(json.dumps(manifest(),sort_keys=True))
    else:
        if not a.root:p.error('scratch root required')
        data=sys.stdin.buffer.read(16385)
        if len(data)>16384:raise ValueError('bootstrap bounds')
        initialize(a.root,json.loads(data))

if __name__=='__main__':main()
