"""Semantic bounds remain mandatory even when generated ROS setters accept data."""
from dataclasses import replace
from types import SimpleNamespace
import unittest
from lab.contracts import Primitive, Context, uid
from ros_roundtrip import convert_primitive, convert_context, put_primitive


class AdapterBoundaryTests(unittest.TestCase):
    def test_exact_supported_decoded_primitive(self):
        value=Primitive()
        self.assertEqual(convert_primitive(SimpleNamespace(**vars(value))),value)

    def test_generated_scalar_fields_do_not_bypass_admission(self):
        for fields in ({'distance_m':float('nan')},{'distance_m':float('inf')},
                       {'kind':99},{'footprint_revision':'x'*49},
                       {'max_v_m_s':.25},{'max_duration_ms':10001}):
            with self.subTest(fields=fields),self.assertRaises(ValueError):
                convert_primitive(SimpleNamespace(**vars(replace(Primitive(),**fields))))

    def test_fractional_values_are_normalized_before_signing(self):
        import struct
        value=replace(Primitive(),distance_m=.1,max_v_m_s=.04)
        message=SimpleNamespace()
        put_primitive(message,value)
        decoded=convert_primitive(message)
        self.assertEqual(decoded.distance_m,struct.unpack("<f",struct.pack("<f",.1))[0])
        self.assertEqual(decoded.max_v_m_s,struct.unpack("<f",struct.pack("<f",.04))[0])
        self.assertNotEqual(decoded.canonical(),value.canonical())

    def test_context_requires_nonzero_fixed_ids(self):
        good=Context(*(uid() for _ in range(7)))
        self.assertEqual(convert_context(SimpleNamespace(**vars(good))),good)
        for value in (b"",bytes(16),b"x"*17):
            with self.subTest(value=value),self.assertRaises(ValueError):
                convert_context(SimpleNamespace(**vars(replace(good,robot_boot=value))))


class QoSAdmissionTests(unittest.TestCase):
    def setUp(self):
        self.profile={'reliability':'BEST_EFFORT','durability':'VOLATILE',
                      'liveliness':'AUTOMATIC','deadline_ns':100000000,'lease_ns':150000000}

    def test_explicit_compatible_policies(self):
        from lab.qos_contract import compatible
        self.assertTrue(compatible(self.profile,self.profile))
        self.assertTrue(compatible({**self.profile,'reliability':'RELIABLE'},self.profile))

    def test_incompatible_and_unknown_offers_fail_closed(self):
        from lab.qos_contract import compatible
        for fields in ({'deadline_ns':1000000000},{'deadline_ns':0},
                       {'lease_ns':300000000},{'reliability':'UNKNOWN'}):
            with self.subTest(fields=fields):
                self.assertFalse(compatible({**self.profile,**fields},self.profile))
        self.assertFalse(compatible(self.profile,{**self.profile,'reliability':'RELIABLE'}))
        self.assertFalse(compatible(self.profile,{**self.profile,'durability':'TRANSIENT_LOCAL'}))
        self.assertFalse(compatible({},self.profile))
