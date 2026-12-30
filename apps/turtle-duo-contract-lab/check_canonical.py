"""Compare independently encoded C++/OpenSSL and Python/stdlib synthetic vectors."""
from dataclasses import replace
import hashlib
import hmac
import json
from pathlib import Path
import struct
import sys
from lab.contracts import Context, Grant, Permit, Primitive, MS
from lab.security import canonical, ClockPacket


def main(path):
    ident=lambda n:bytes([n])*16
    context=Context(*(ident(n) for n in range(1,8)))
    f32=lambda x:struct.unpack('<f',struct.pack('<f',x))[0]
    primitive=replace(Primitive(),distance_m=f32(.1),max_v_m_s=f32(.04))
    grant=Grant(context,primitive,1000*MS,2000*MS,ident(8),ident(9))
    permit=Permit(context,1,1000*MS,250,ident(8),ident(9))
    def wrap(kind,payload):return canonical(kind,1,ident(7),ident(1),ident(3),ident(8),payload)
    proof=b'PAIR/1\0'+ident(9)
    vectors={'grant':grant.canonical(),'permit':permit.canonical(),
             'clock_request':wrap('clock_request',ClockPacket(ident(9),1000*MS).canonical()),
             'clock_reply':wrap('clock_reply',ClockPacket(ident(9),1000*MS,1603*MS,1604*MS).canonical()),
             'pair_pi':wrap('clock_request',proof),'pair_edge':wrap('clock_reply',proof),
             'profile_grant':wrap('grant',grant.canonical()),'profile_permit':wrap('permit',permit.canonical())}
    actual=json.loads(Path(path).read_text())
    assert set(actual)==set(vectors)
    for name,value in vectors.items():
        assert actual[name]['canonical']==value.hex(),name
        assert actual[name]['tag']==hmac.digest(bytes(range(32)),value,hashlib.sha256).hex(),name
    print(json.dumps({'test':'cross_language_canonical','pass':True,'vectors':len(vectors),
                      'languages':['C++/OpenSSL','Python/stdlib'],'synthetic_key_only':True}),flush=True)


if __name__=='__main__':main(sys.argv[1])
