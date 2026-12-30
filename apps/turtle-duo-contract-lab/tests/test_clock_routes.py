"""Both reference clock-protection routes and fresh parked clock recovery.

Exact virtual timestamps; no OS/physical timing or new ARM authorization.
"""
from dataclasses import replace
from pathlib import Path
import os
import tempfile
import unittest

from lab.contracts import MS,Context,Grant,Permit,Primitive,uid
from lab.security import CredentialStore
import test_semantic_closure as semantic


class ClockRouteTests(unittest.TestCase):
    def setUp(self):
        base=None
        if os.environ.get('QUILLO_ISOLATED_LAB')!='1':
            base=Path(__file__).resolve().parents[3]/'.build/turtle-duo-contract-lab-tmp'
            base.mkdir(parents=True,exist_ok=True)
        tmp=tempfile.TemporaryDirectory(dir=base);self.addCleanup(tmp.cleanup)
        self.r=semantic.AlignedRig();r=self.r
        self.store=CredentialStore(Path(tmp.name)/'keys')
        self.store.provision(r.pt,5000*MS,maintenance=True,drive_off=True)
        self.pair=semantic.paired(r,self.store)
        r.arm()
        self.c=Context(r.pi.boot,r.mcu.boot,r.edge.boot,r.hw.epoch,uid(),uid(),r.edge.session)
        self.g=Grant(self.c,Primitive(),r.et,r.et+5000*MS,r.map_id,uid())
        grant=replace(self.g,tag=self.pair.sign_motion(self.g,r.pt))
        self.assertTrue(r.pi.admit(grant,grant.primitive,grant.context,r.pt,r.mt))
        self.seq=0;self.pulse();r.advance(50,clock=False);self.pulse()
        self.assertGreater(r.mcu.output,0)

    def pulse(self):
        r=self.r;self.seq+=1
        p=Permit(self.c,self.seq,r.et,250,r.map_id,uid())
        p=replace(p,tag=self.pair.sign_motion(p,r.pt))
        self.assertTrue(r.pi.permit(p,r.pt,r.mt));r.send()

    def recover_parked(self):
        r=self.r
        self.assertIsNone(r.pi.grant);self.assertEqual(r.mcu.output,0)
        self.assertIsNone(r.hw.epoch)
        old_grant=replace(self.g,tag=bytes(32))
        self.assertFalse(r.pi.admit(old_grant,old_grant.primitive,old_grant.context,r.pt,r.mt))
        # Fresh authenticated OFF-maintenance clock context on the same Pi;
        # no ARM edge. A valid signature still cannot revive the retired epoch.
        r.edge.session=uid();r.map_id=uid();r.pi.authority_session=r.edge.session
        fresh=semantic.paired(r,self.store)
        self.assertIsNotNone(fresh.check(r.pt));self.assertIsNotNone(r.pi.map)
        context=replace(self.c,authority_session=r.edge.session)
        grant=Grant(context,Primitive(),r.et,r.et+5000*MS,r.map_id,uid())
        grant=replace(grant,tag=fresh.sign_motion(grant,r.pt))
        self.assertTrue(fresh.verify_motion(grant,r.pt))
        self.assertFalse(r.pi.admit(grant,grant.primitive,context,r.pt,r.mt))
        permit=Permit(context,1,r.et,250,r.map_id,uid())
        permit=replace(permit,tag=fresh.sign_motion(permit,r.pt))
        self.assertFalse(r.pi.permit(permit,r.pt,r.mt))
        self.assertIsNone(r.mcu.local_arm(True,r.mt))  # held switch, no new edge
        r.advance(200,clock=False)
        self.assertIsNone(r.hw.epoch);self.assertEqual(r.mcu.output,0)

    def test_preventive_lease_expiry_then_actual_timeout_and_parked_recovery(self):
        r=self.r;request,_=self.pair.begin(r.pt);deadline=request.t0+500*MS
        while r.pt<deadline-50*MS:
            r.advance(50,clock=False);self.pulse()
        lease=r.mcu.lease
        self.assertLessEqual(lease,deadline-5*MS)
        self.assertLess(lease,deadline)  # omission-only trust-first is unreachable
        r.advance((lease-r.pt)//MS-1,clock=False)
        self.assertGreater(r.mcu.output,0)
        r.advance(1,clock=False)
        self.assertEqual(r.mcu.output,0);self.assertIsNotNone(self.pair.check(r.pt))
        r.advance((deadline-r.pt)//MS,clock=False)
        with self.assertRaises(PermissionError):self.pair.check(r.pt)
        self.recover_parked()

    def test_authenticated_discontinuity_during_live_lease_and_parked_recovery(self):
        r=self.r;lease=r.mcu.lease
        self.assertLess(r.pt,lease)
        request,tag=self.pair.begin(r.pt)
        reply,tag=self.pair.reply(request,tag,r.et+200*MS,r.et+200*MS,credential_now=r.pt)
        mapping=self.pair.finish(reply,tag,r.pt)
        self.assertFalse(r.pi.set_mapping(mapping,r.pt,r.mt))
        self.pair.close()
        self.assertLess(r.pt,lease);self.assertEqual(r.mcu.output,0)
        self.recover_parked()
