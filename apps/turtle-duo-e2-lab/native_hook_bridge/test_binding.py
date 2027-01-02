"""Functional test binding only: imports are audited before extension import."""
import importlib.abc
from pathlib import Path
import sys
import unittest


class DenyROS(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname.split('.')[0] in {'rclpy', '_rclpy_pybind11'}:
            raise AssertionError('ROS import is forbidden in this test')


assert not any('rclpy' in name for name in sys.modules)
sys.meta_path.insert(0, DenyROS())
import _quillo_hook_test as bridge  # noqa: E402 -- deliberately after import guard


def sub(backlog=0):
    return bridge.create_test_subscription(backend='test-only', backlog=backlog)


class BindingTests(unittest.TestCase):
    def test_import_and_backend_selection(self):
        self.assertEqual(bridge.BACKEND, 'test-only')
        self.assertIs(bridge.REAL_REGISTRATION_AVAILABLE, False)
        self.assertLessEqual(bridge.STATE_BYTES, 256)
        self.assertFalse(any('rclpy' in name for name in sys.modules))
        if Path('/proc/self/maps').exists():
            maps = Path('/proc/self/maps').read_text()
            for library in ('librcl.so', 'librmw', 'libzenoh', '_rclpy_pybind11'):
                self.assertNotIn(library, maps)
        with self.assertRaises(TypeError):
            bridge.create_test_subscription()
        for backend in ('real', 'rmw', '', 'test'):
            with self.assertRaises(ValueError):
                bridge.create_test_subscription(backend=backend)

    def test_types_and_invalid_arguments(self):
        for value in (None, 42, object(), 'pointer', {'pointer': 1}):
            with self.assertRaises(TypeError):
                bridge.attach(value)
        for value in (True, 1.0, '1', None, -1, 2**64):
            with self.assertRaises((TypeError, OverflowError)):
                sub(value)
        subscription = sub()
        with bridge.attach(subscription):
            for value in (False, 1.1, '1', None, -1, 2**64):
                with self.assertRaises((TypeError, OverflowError)):
                    subscription.emit_native(value)
            for kwargs in ({'repetitions': 0}, {'repetitions': 10001},
                           {'workers': 0}, {'workers': 9}):
                with self.assertRaises(ValueError):
                    subscription.emit_native(1, **kwargs)
        subscription.destroy()

    def test_backlog_and_native_threads_while_gil_held(self):
        subscription = sub(11)
        with bridge.attach(subscription) as observer:
            initial = observer.snapshot()
            self.assertEqual((initial['calls'], initial['events'], initial['registration_overlap']),
                             (1, 11, 1))
            self.assertEqual(subscription.emit_native(3, repetitions=17, workers=4), 68)
        final = observer.snapshot()
        self.assertEqual((final['calls'], final['events']), (69, 215))
        self.assertTrue(final['complete'] and final['closed'])
        self.assertEqual(subscription.emit_native(7), 0)
        self.assertEqual(final, observer.snapshot())
        observer.close()
        observer.detach()
        subscription.destroy()

    def test_overflow_and_zero_sticky_validity(self):
        subscription = sub()
        with bridge.attach(subscription) as observer:
            subscription.emit_native(2**64 - 1)
            self.assertTrue(observer.snapshot()['complete'])
            subscription.emit_native(1)
            subscription.emit_native(0)
        final = observer.snapshot()
        self.assertEqual(final['events'], 2**64 - 1)
        self.assertEqual(final['calls'], 3)
        self.assertTrue(final['overflow'] and final['zero_events'])
        self.assertFalse(final['complete'])
        subscription.destroy()

    def test_explicit_close_and_out_of_lifetime(self):
        subscription = sub()
        observer = bridge.attach(subscription)
        try:
            with self.assertRaises(RuntimeError):
                bridge.attach(subscription)
            with self.assertRaises(RuntimeError):
                subscription.destroy()
        finally:
            observer.close()
        with self.assertRaises(RuntimeError):
            observer.__enter__()
        subscription.destroy()
        with self.assertRaises(RuntimeError):
            subscription.emit_native(1)
        with self.assertRaises(RuntimeError):
            bridge.attach(subscription)
        observer.detach()
        self.assertTrue(observer.snapshot()['closed'])
        del observer

    def test_exception_context_closes_and_owner_retains_subscription(self):
        subscription = sub()
        observer = bridge.attach(subscription)
        del subscription
        with self.assertRaisesRegex(ValueError, 'synthetic'):
            with observer:
                raise ValueError('synthetic')
        self.assertTrue(observer.snapshot()['closed'])


if __name__ == '__main__':
    unittest.main(verbosity=2)
