import sys
import json
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from readiness_observer import Observer, TOOL_ID, nested
from readiness_analysis import mapped_interval, index_unique


class ObservationTests(unittest.TestCase):
    def test_ready_has_no_sequence_and_does_not_consume(self):
        obs = Observer('pi')
        handle = SimpleNamespace(pointer=17)
        sub = SimpleNamespace(handle=handle, topic_name='/synthetic/motion/permit')
        obs.record('subscription_return', SimpleNamespace(f_locals={}), 1, sub)
        local = dict(subs_ready=[17], sub_handles=[handle])
        obs.record('ready', SimpleNamespace(f_locals=local), 2)
        self.assertEqual(local, dict(subs_ready=[17], sub_handles=[handle]))
        self.assertTrue(obs.rows[-1]['ready'])
        self.assertNotIn('seq', obs.rows[-1])
        obs.record('selection_return', SimpleNamespace(f_locals={}), 3, ('task', sub, None))
        obs.record('take_return', SimpleNamespace(f_locals=dict(
            sub=sub, msg_info=(SimpleNamespace(envelope=SimpleNamespace(seq=9)), None))), 4, object())
        self.assertEqual(obs.rows[-1]['seq'], 9)
        self.assertEqual(obs.rows[-2]['snapshot'], 1)

    def test_not_in_waitset_is_not_a_negative_sample(self):
        obs = Observer('pi')
        obs.sub = SimpleNamespace(handle=SimpleNamespace(pointer=17))
        obs.pointer = 17
        obs.record('ready', SimpleNamespace(f_locals=dict(subs_ready=[], sub_handles=[])), 1)
        self.assertFalse(obs.rows[-1]['included'])
        self.assertFalse(obs.rows[-1]['ready'])

    def test_empty_original_take_does_not_invent_sequence(self):
        obs = Observer('pi')
        obs.sub = object()
        obs.record('take_return', SimpleNamespace(f_locals=dict(sub=obs.sub, msg_info=None)), 1, None)
        self.assertFalse(obs.rows[-1]['sample_returned'])
        self.assertIsNone(obs.rows[-1]['seq'])

    def test_overflow_and_errors_are_counted(self):
        obs = Observer('pi', capacity=1)
        obs.add('first', 1)
        obs.add('second', 2)
        obs.pointer = 17
        obs._invoke('ready', SimpleNamespace(f_locals={}))
        self.assertEqual(obs.lost, 1)
        self.assertEqual(obs.errors, 1)
        self.assertEqual(len(obs.rows), 1)

    @unittest.skipUnless(hasattr(sys, 'monitoring'), 'CPython monitoring unavailable')
    def test_monitoring_reads_original_frame_without_changing_result(self):
        obs = Observer('edge')
        class Publisher:
            topic_name = '/synthetic/motion/permit'
            def publish(self, msg):
                return msg
        monitor = sys.monitoring
        monitor.use_tool_id(TOOL_ID, 'test-readiness')
        obs.monitoring = True
        obs.codes = {Publisher.publish.__code__: ('publish_start', 'publish_return')}
        monitor.register_callback(TOOL_ID, monitor.events.PY_START, obs.start_event)
        monitor.register_callback(TOOL_ID, monitor.events.PY_RETURN, obs.return_event)
        monitor.set_local_events(TOOL_ID, Publisher.publish.__code__,
                                 monitor.events.PY_START | monitor.events.PY_RETURN)
        message = SimpleNamespace(envelope=SimpleNamespace(seq=8))
        try:
            self.assertIs(Publisher().publish(message), message)
        finally:
            obs.close()
        self.assertEqual(obs.errors, 0)
        self.assertEqual([x['event'] for x in obs.rows], ['publish_start', 'publish_return'])
        self.assertEqual([x['seq'] for x in obs.rows], [8, 8])

    def test_nested_lookup_is_exact(self):
        def parent():
            def child():
                pass
        name = parent.__qualname__+'.<locals>.child'
        self.assertEqual(nested(parent.__code__, name).co_name, 'child')
        self.assertIsNone(nested(parent.__code__, 'absent'))

    def test_cross_clock_interval_requires_original_live_map(self):
        mapping = dict(observed_ns=100, error_ns=1_000_000, offset_ns=20)
        self.assertIsNone(mapped_interval(80, 99, mapping))
        self.assertIsNone(mapped_interval(80, 1_000_000_100, mapping))
        self.assertEqual(mapped_interval(80, 100, mapping), [-1_000_000, 1_000_000])
        self.assertEqual(mapped_interval(80, 101, mapping), [-1_000_000, 1_000_002])

    def test_duplicate_stage_is_incomplete_instead_of_overwritten(self):
        with self.assertRaises(ValueError):
            index_unique([dict(seq=1), dict(seq=1)], 'seq')

    def test_closure_emits_one_complete_bounded_line_per_write(self):
        obs = Observer('pi')
        obs.add('sample', 1)
        writes = []
        with patch('readiness_observer.os.write', side_effect=lambda fd, data: writes.append(data)):
            obs.finish()
        self.assertEqual(len(writes), 2)
        for line in writes:
            self.assertLessEqual(len(line), 4096)
            self.assertEqual(line.count(b'\n'), 1)
            json.loads(line)
        self.assertEqual(json.loads(writes[1])['records'], 1)


if __name__ == '__main__':
    unittest.main()
