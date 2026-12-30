import unittest
from authority_campaign import command_rows

class SparseStages(unittest.TestCase):
    def rows(self):
        return [dict(event='challenge',at_ns=1,created_ns=0),
                dict(event='authority_bound',at_ns=3,control_ns=2,permit_seq=1,limits_ns=dict(snapshot=100000000,permit=120000000,beams=[300000000]*4),deadline_ns=100000000),
                dict(event='enqueue',at_ns=5,values=[4,5,17000000]),
                dict(event='dispatch_bound',at_ns=6,values=[2,100000000,17000000])]
    def test_denied_write_never_invents_processing_or_ack(self):
        rows=self.rows()+[dict(event='write_denied',seq=2,at_ns=8,entry_ns=7,deadline_ns=17000000,encoded_ns=94000000)]
        x=command_rows(rows,0)[0]
        self.assertTrue(x['write_denied']);self.assertFalse(x['written']);self.assertFalse(x['processed']);self.assertFalse(x['ack_observed'])
    def test_queued_only_stages_stay_absent(self):
        x=command_rows(self.rows(),0)[0]
        self.assertFalse(x['written']);self.assertFalse(x['processed']);self.assertFalse(x['ack_observed'])
    def test_unmatched_write_is_incomplete(self):
        with self.assertRaises(ValueError):command_rows(self.rows()+[dict(event='write',seq=9)],0)

if __name__=='__main__':unittest.main()
