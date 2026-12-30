"""Prevent absent controls, uncertain exits and incidental stops becoming PASS."""
import json
from pathlib import Path
import tempfile
import unittest
from summarize_flow_authority import summarize_cell


class EvidenceQualification(unittest.TestCase):
    def cell(self,scenario,supervisor,edge,rows):
        root=tempfile.TemporaryDirectory();self.addCleanup(root.cleanup);p=Path(root.name)
        (p/'result.json').write_text(json.dumps(dict(label='synthetic',scenario=scenario,revision='synthetic',
            exits={'edge':0,'pi':0},supervisor=supervisor,edge=edge,teardown_errors=False,observer_lost=0)))
        rows=rows+[dict(role=x,event='observer_end',lost=0) for x in ['gate','gateway','stub','edge']]
        (p/'pi.stdout').write_text(''.join(json.dumps(x)+'\n' for x in rows));(p/'edge.stdout').write_text('')
        return summarize_cell(p)
    def test_missing_positive_control_does_not_qualify_partial_write(self):
        s=dict(process_exits={x:0 for x in ['watchdog','stub','gateway','gate']},positive_control=False,injected_ns=10,cutoff_ns=30,no_restart=True,fault_seen=True,cutoff_from_local_injection_ms=.00002)
        e=dict(admitted=True,terminal_received=True,terminal=2,reason=27,stopped_confirmed=False,old_goal_denied=True,fresh_old_epoch_goal_denied=True)
        x=self.cell('partial_write',s,e,[dict(event='partial_write_injected',at_ns=20)])
        self.assertEqual(x['scoped_functional_checks'],'FAIL / INCOMPLETE')
    def test_incidental_sensor_unknown_without_required_bound_chain_fails(self):
        s=dict(process_exits={x:0 for x in ['watchdog','stub','gateway','gate']},positive_control=True,positive_qualified_ns=10,injected_ns=20,cutoff_ns=60,no_restart=True,fault_seen=True,requested_gate_reason='SENSOR_UNKNOWN')
        e=dict(admitted=True,terminal_received=True,terminal=2,reason=27,stopped_confirmed=False,old_goal_denied=True,fresh_old_epoch_goal_denied=True)
        rows=[dict(event='semantic_stop',role='gate',had_grant=True,at_ns=50,stamp_ns=50),dict(event='required_ranges_omitted',at_ns=30)]
        x=self.cell('ranges_loss',s,e,rows)
        self.assertFalse(x['causal_required_beam_deadline_chain']);self.assertEqual(x['scoped_functional_checks'],'FAIL / INCOMPLETE')
    def test_unknown_exit_does_not_make_empty_process_map_clean(self):
        x=self.cell('normal',{}, {},[])
        # No process exits are present: a parsed result is not provenance.
        self.assertFalse(x['clean_process_and_observer_provenance'])
        self.assertEqual(x['scoped_functional_checks'],'FAIL / INCOMPLETE')
    def normal(self,stop_stamp,planned=True,no_restart=True):
        s=dict(process_exits={x:0 for x in ['watchdog','stub','gateway','gate']},
            positive_control=True,positive_qualified_ns=10,cutoff_ns=60,
            normal_available=True,no_restart=no_restart)
        e=dict(admitted=True,normal_window_completed=True,planned_stop_accepted=planned,
            terminal_received=True,terminal=2,reason=27,stopped_confirmed=False,
            old_goal_denied=True,fresh_old_epoch_goal_denied=True)
        rows=[dict(event='semantic_stop',role='gate',had_grant=True,at_ns=stop_stamp,
                   stamp_ns=stop_stamp),
              *[dict(event='permit',accepted=True,entry_ns=t,last_valid_ns=t,
                     age_upper_ns=1) for t in (20,40)]]
        return self.cell('normal',s,e,rows)
    def test_completed_offer_does_not_hide_cutoff_before_planned_stop(self):
        self.assertEqual(self.normal(61)['scoped_functional_checks'],'FAIL / INCOMPLETE')
        self.assertEqual(self.normal(59)['scoped_functional_checks'],'PASS')
    def test_normal_requires_accepted_planned_stop_and_no_restart(self):
        for planned,no_restart in [(False,True),(True,False)]:
            self.assertEqual(self.normal(59,planned,no_restart)['scoped_functional_checks'],
                             'FAIL / INCOMPLETE')

if __name__=='__main__':unittest.main()
