"""Reject insufficient or contradictory causal evidence; never invent events."""
from copy import deepcopy
import unittest

from clock_loss_review import reconstruct, validate_clock_case
from lab.contracts import MS
from process_lab import Trace


class ClockLossEvidenceTests(unittest.TestCase):
    def records(self):
        def trace(role, events):
            return dict(test='process_timing', fault='clock_loss', repeat=1,
                        role=role, event_names=Trace.EVENTS,
                        events=[[t*MS, Trace.EVENTS.index(k), a, b, c] for t,k,a,b,c in events])
        return [dict(test='process_failed_timeline',fault='clock_loss',repeat=1,
                     injected_ns=100*MS,cutoff_ns=898*MS,trust_effect_ns=901*MS),
                dict(test='clock_loss_observation',repeat=1,restored_no_restart=True),
                trace('edge',[(402,'clock_drop',400*MS,401*MS,0)]),
                trace('gate',[(400,'clock_request',400*MS,900*MS,950*MS),
                              (850,'authority_bound',900*MS,900*MS,950*MS),
                              (851,'dispatch_bound',20,900*MS,895*MS),
                              (902,'trust_failure',901*MS,898*MS,0),
                              (903,'retire',10,1,898*MS)]),
                trace('mcu',[(852,'ack',20,1,894*MS),
                             (899,'lease_due',894*MS,897*MS,898*MS)])]

    def test_matched_chain_does_not_pass_original_ordering(self):
        r=reconstruct(self.records(),1)
        self.assertTrue(r['clock_bound_chain_observed'])
        self.assertTrue(r['restored_no_restart'])
        self.assertFalse(r['original_trust_before_cutoff'])
        # Post-cutoff telemetry can retire the goal before the trust check.
        rows=self.records()
        for row in rows:
            if row.get('role')=='gate':
                for event in row['events']:
                    if Trace.EVENTS[event[1]]=='retire':event[0]=899*MS;event[2]=16
        r=reconstruct(rows,1)
        self.assertTrue(r['clock_bound_chain_observed'])
        self.assertTrue(r['retirement_before_trust'])
        self.assertFalse(r['original_trust_before_cutoff'])

    def test_request_or_stop_without_observed_effect_is_insufficient(self):
        for role, name in [('edge','clock_drop'),('gate','clock_request'),
                           ('gate','authority_bound'),('gate','dispatch_bound'),
                           ('mcu','ack'),('mcu','lease_due'),
                           ('gate','trust_failure'),('gate','retire')]:
            with self.subTest(role=role,event=name):
                rows=self.records()
                for r in rows:
                    if r.get('role')==role:
                        r['events']=[e for e in r['events'] if Trace.EVENTS[e[1]]!=name]
                self.assertFalse(reconstruct(rows,1)['clock_bound_chain_observed'])

    def test_mismatched_request_bound_command_or_cutoff_never_proves_chain(self):
        for role, name, field, value in [
                ('edge','clock_drop',2,399*MS),
                ('gate','dispatch_bound',2,19),
                ('gate','dispatch_bound',3,901*MS),
                ('gate','dispatch_bound',4,900*MS),
                ('mcu','ack',3,0),
                ('mcu','ack',4,896*MS),
                ('mcu','lease_due',4,897*MS),
                ('gate','trust_failure',2,899*MS),
                ('gate','retire',0,897*MS),
                ('gate','retire',3,0)]:
            with self.subTest(role=role,event=name,field=field):
                rows=deepcopy(self.records())
                for r in rows:
                    if r.get('role')==role:
                        for e in r['events']:
                            if Trace.EVENTS[e[1]]==name:e[field]=value
                self.assertFalse(reconstruct(rows,1)['clock_bound_chain_observed'])

    def test_no_injection_or_missing_restore_is_not_assumed(self):
        rows=self.records();rows[0]['injected_ns']=None
        self.assertFalse(reconstruct(rows,1)['clock_bound_chain_observed'])
        rows=self.records();rows.pop(1)
        self.assertFalse(reconstruct(rows,1)['restored_no_restart'])

    def acceptance_rows(self):
        rows=self.records()
        boundary=rows[0]
        boundary.update(test='process_fault',positive_before_fault=True,no_restart=True,
                        latch_cutoff_ns=boundary['cutoff_ns'])
        gate=next(r for r in rows if r.get('role')=='gate')
        for i,(kind,phase) in enumerate(((1,1),(2,1),(1,2),(2,2))):
            gate['events'].append([(904+i)*MS,Trace.EVENTS.index('parked_reject'),kind,phase,1])
        return rows

    def test_owner_criterion_accepts_proven_early_expiry_without_backdating(self):
        rows=self.acceptance_rows()
        result=validate_clock_case(rows,'clock_loss',1)
        self.assertTrue(result['pass'])
        self.assertEqual(result['route'],'lease_first')
        self.assertFalse(result['original_trust_before_cutoff'])
        for name in ('clock_drop','authority_bound','ack','lease_due','trust_failure','retire','parked_reject'):
            with self.subTest(missing=name):
                changed=deepcopy(rows)
                for row in changed:
                    if 'events' in row:row['events']=[e for e in row['events'] if Trace.EVENTS[e[1]]!=name]
                with self.assertRaises(AssertionError):validate_clock_case(changed,'clock_loss',1)

    def test_owner_criterion_rejects_incidental_stop_or_missing_recovery_denial(self):
        rows=self.acceptance_rows();rows[0]['no_restart']=False
        with self.assertRaises(AssertionError):validate_clock_case(rows,'clock_loss',1)
        rows=self.acceptance_rows()
        for row in rows:
            if row.get('role')=='gate':
                row['events']=[e for e in row['events'] if not(Trace.EVENTS[e[1]]=='parked_reject' and e[3]==2)]
        with self.assertRaises(AssertionError):validate_clock_case(rows,'clock_loss',1)

    def test_trust_first_requires_live_lease_and_actual_applied_inhibit(self):
        def trace(role,events):
            return dict(test='process_timing',fault='clock_step',repeat=1,role=role,event_names=Trace.EVENTS,
                        events=[[t*MS,Trace.EVENTS.index(k),a,b,c] for t,k,a,b,c in events])
        rows=[dict(test='process_fault',fault='clock_step',repeat=1,positive_before_fault=True,
                   no_restart=True,injected_ns=100*MS,latch_cutoff_ns=510*MS,trust_effect_ns=500*MS),
              trace('edge',[(450,'clock_reply',400*MS,803*MS,445*MS)]),
              trace('gate',[(400,'clock_request',400*MS,900*MS,950*MS),
                            (500,'trust_failure',500*MS,0,0),(501,'clock_reject',400*MS,500*MS,0),
                            (502,'retire',11,1,0),
                            (520,'parked_reject',1,1,1),(521,'parked_reject',2,1,1),
                            (522,'parked_reject',1,2,1),(523,'parked_reject',2,2,1)]),
              trace('mcu',[(450,'ack',20,1,580*MS),(511,'inhibit_applied',21,1,510*MS)])]
        self.assertEqual(validate_clock_case(rows,'clock_step',1)['route'],'trust_first')
        for name in ('clock_reply','clock_reject','inhibit_applied'):
            changed=deepcopy(rows)
            for row in changed:
                if 'events' in row:row['events']=[e for e in row['events'] if Trace.EVENTS[e[1]]!=name]
            with self.assertRaises(AssertionError):validate_clock_case(changed,'clock_step',1)
        for row in rows:
            if row.get('role')=='mcu':row['events'][0][-1]=499*MS
        with self.assertRaises(AssertionError):validate_clock_case(rows,'clock_step',1)


if __name__=='__main__':
    unittest.main()
