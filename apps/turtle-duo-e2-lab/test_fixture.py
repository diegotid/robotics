import unittest
from permit_fixture import ClockInterval, Receiver, sign, verified, TTL, SILENCE
from pi_resources import cpu_delta
from summarize import permit, resources

class Tests(unittest.TestCase):
    def test_auth(self):
        key = b'synthetic-only'
        pkt = sign(key, {'a': 1})
        self.assertEqual(verified(key, pkt), {'a': 1})
        self.assertIsNone(verified(b'wrong', pkt))
        self.assertIsNone(verified(key, '[1,2]'))
        self.assertIsNone(verified(key, 'x'*4097))
    def test_interval(self):
        c = ClockInterval(1000000000, 4000000000, 4001000000, 1011000000)
        lo, hi = c.bounds(4001000000, 1011000000)
        self.assertLessEqual(lo, 0)
        self.assertGreaterEqual(hi, 10000000)
        with self.assertRaises(ValueError):
            c.bounds(4001000000, 2011000000)
    def test_uncertain(self):
        with self.assertRaises(ValueError):
            ClockInterval(0, 0, 0, 101000000)
    def test_gap_and_recovery(self):
        c = ClockInterval(0,0,0,0)
        r = Receiver('test')
        f = lambda n,t: dict(kind='probe',session='test',seq=n,created_ns=t)
        self.assertEqual(r.observe(f(0,0),0,c)[0], 'valid')
        self.assertEqual(r.observe(f(0,0),10,c)[0], 'sequence')
        self.assertEqual(r.observe(f(1,0),TTL,c)[0], 'age')
        self.assertTrue(r.retired)
        self.assertEqual(r.observe(f(2,TTL),TTL,c)[0], 'valid')
        self.assertTrue(r.retired)
        self.assertEqual(r.deadline,SILENCE)
    def test_equal_deadline(self):
        c = ClockInterval(0,0,0,0)
        r = Receiver('test')
        r.observe(dict(kind='probe',session='test',seq=0,created_ns=0),0,c)
        r.tick(SILENCE)
        self.assertTrue(r.retired)
    def test_wrong_session_and_stale_no_renewal(self):
        c=ClockInterval(0,0,0,0);r=Receiver('test')
        f=dict(kind='probe',session='wrong',seq=0,created_ns=0)
        self.assertEqual(r.observe(f,0,c)[0],'context')
        self.assertIsNone(r.deadline)
        f['session']='test'; self.assertEqual(r.observe(f,0,c)[0],'valid')
        d=r.deadline
        self.assertEqual(r.observe(f,100,c)[0],'sequence')
        self.assertEqual(r.deadline,d)
        self.assertEqual(r.observe(dict(f,seq=1),100,None)[0],'clock')
        self.assertEqual(r.deadline,d)
    def test_summary_keeps_silent_tail(self):
        start=dict(event='start',role='pi',duration=1,warmup=0,t_s=0)
        good=dict(event='arrival',status='valid',age_upper_ms=5,valid_gap_ms=None,t_s=.05)
        end=dict(event='end',t_s=1,retired=True)
        out=permit([start,good,end])
        self.assertEqual(out['status'],'FAIL')
        self.assertGreater(out['max_gap_ms'],900)
        self.assertEqual(permit([start,good])['status'],'INCOMPLETE')
        self.assertEqual(resources([])['status'],'INCOMPLETE')
    def test_cpu(self):
        self.assertEqual(cpu_delta({'cpu': (100,70)}, {'cpu': (200,120)}),{'cpu': 50.0})
        self.assertIsNone(cpu_delta({'cpu': (100,70)}, {'cpu': (100,70)})['cpu'])

if __name__ == '__main__': unittest.main()
