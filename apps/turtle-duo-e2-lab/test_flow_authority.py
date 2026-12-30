"""E2 boundary regressions, without importing a ROS runtime or opening devices."""
import os
from dataclasses import replace
import tempfile
import unittest
from unittest.mock import patch
from flow_authority import guard,supported_primitive,Primitive,Records,read_config


class Boundaries(unittest.TestCase):
    def test_isolation_and_domain_required(self):
        with patch.dict(os.environ,{},clear=True):
            with self.assertRaises(PermissionError):guard('a'*32)
    def test_synthetic_session_bounds(self):
        with patch('sys.platform','linux'),patch.dict(os.environ,{'QUILLO_E2_PHYSICALLY_ISOLATED':'1','ROS_DOMAIN_ID':'188','RMW_IMPLEMENTATION':'rmw_zenoh_cpp'}):
            guard('a'*32)
            for session in ('', 'g'*32, 'a'*31):
                with self.assertRaises(PermissionError):guard(session)
    def test_unsupported_dependencies_are_not_stripped(self):
        self.assertTrue(supported_primitive(Primitive()))
        for value in (replace(Primitive(),required_modalities=1),replace(Primitive(),kind=1),replace(Primitive(),max_v_m_s=float('nan'))):
            self.assertFalse(supported_primitive(value))
    def test_observer_bound_and_loss_counter(self):
        log=Records('test')
        for i in range(20003):log.add('bounded',seq=i)
        self.assertEqual(len(log.data),20000);self.assertEqual(log.lost,3)
    def test_unmarked_config_cannot_select_an_existing_store(self):
        import json
        from pathlib import Path
        with tempfile.TemporaryDirectory() as root:
            p=Path(root)/'config.json';p.write_text(json.dumps({'root':root}));p.chmod(0o600)
            with self.assertRaises(PermissionError):read_config(p)
    def arm_fixture(self):
        from types import SimpleNamespace
        shared={x:SimpleNamespace(is_set=lambda:True) for x in ['handshake','gateway_ready','paired']}
        shared.update({x:SimpleNamespace(is_set=lambda:False) for x in ['gate_fault','gateway_fault']})
        shared.update(gate_reason=SimpleNamespace(value=0),map_deadline=SimpleNamespace(value=100))
        return shared
    def test_virtual_arm_rejects_live_fault_despite_latched_pairing(self):
        from flow_authority import fixture_arm_allowed
        from types import SimpleNamespace
        for name in ['gate_fault','gateway_fault']:
            shared=self.arm_fixture();shared[name]=SimpleNamespace(is_set=lambda:True)
            self.assertFalse(fixture_arm_allowed(shared,'normal',50,False))
    def test_virtual_arm_rejects_map_at_expiry_and_never_rearms(self):
        from flow_authority import fixture_arm_allowed
        shared=self.arm_fixture()
        self.assertTrue(fixture_arm_allowed(shared,'normal',99,False))
        self.assertFalse(fixture_arm_allowed(shared,'normal',100,False))
        self.assertFalse(fixture_arm_allowed(shared,'normal',50,True))
    def test_parked_or_invalid_trust_never_arms(self):
        from flow_authority import fixture_arm_allowed
        shared=self.arm_fixture()
        for scenario in ['parked','startup_bad_clock']:
            self.assertFalse(fixture_arm_allowed(shared,scenario,50,False))
        shared['gate_reason'].value=27
        self.assertFalse(fixture_arm_allowed(shared,'normal',50,False))
    def test_post_codec_time_is_resampled_without_extending_lease(self):
        from flow_authority import apply_stub_packet,ProcessMCU,sp,MS,uid,Evidence
        from lab.model import FakePhysical
        from lab.contracts import CRAWL
        base=1000*MS;hw=FakePhysical();mcu=ProcessMCU(hw)
        mcu.evidence=Evidence(base,beam_stamps=(base,)*4)
        pi,session=uid(),uid();mcu.handshake(pi,session,base);hw.set_off(False)
        mcu.local_arm(False,base);epoch=mcu.local_arm(True,base)
        challenge=mcu.issue_challenge(base)
        packet=sp.Packet(sp.REGISTER,session,1,(epoch,uid(),uid(),challenge,80,1000,.25,CRAWL,0,0,sp.REVISION,0.,0.))
        times=iter([base+MS,base+2*MS,base+3*MS])
        accepted,after=apply_stub_packet(mcu,packet,clock=lambda:next(times))
        self.assertTrue(accepted);self.assertEqual(after,base+3*MS)
        self.assertEqual(mcu.lease,base+80*MS)
        mcu.tick(after)
        self.assertEqual(mcu.state,'EXECUTING');self.assertNotEqual(mcu.reason,'CLOCK_INVALID')
        self.assertEqual(mcu.lease,base+80*MS)
    def test_bootstrap_refuses_public_permissions_and_symlinks(self):
        with tempfile.TemporaryDirectory() as root:
            from pathlib import Path
            p=Path(root)/'config';p.write_text('{}');p.chmod(0o644)
            with self.assertRaises(PermissionError):read_config(p)
            p.chmod(0o600);link=Path(root)/'link';link.symlink_to(p)
            with self.assertRaises(PermissionError):read_config(link)

if __name__=='__main__':unittest.main()
