"""No ROS/Gazebo dependency: exact threshold and state-machine checks."""
import unittest
from freshness_policy import FreshnessPolicy


class PolicyTests(unittest.TestCase):
    def armed(self, option='B', **kwargs):
        p = FreshnessPolicy(resume_policy=option, **kwargs)
        p.clock(0., 0.)
        p.goal_status('goal1', 2)
        for seq in range(1, 6):
            accepted, _ = p.receive(seq, seq*.05, 'goal1', seq*.05)
            self.assertEqual(accepted, seq == 5)
        return p

    def test_age_order_duplicate(self):
        p = self.armed()
        self.assertTrue(p.receive(6, .30, 'goal1', .30)[0])
        self.assertEqual(p.receive(7, .049, 'goal1', .30)[1], 'stale')
        self.assertEqual(p.receive(5, .30, 'goal1', .30)[1], 'order')
        self.assertEqual(p.receive(6, .30, 'goal1', .30)[1], 'order')
        self.assertEqual(p.counts['out_of_order'], 2)
        self.assertEqual(p.counts['duplicates'], 1)
        self.assertTrue(p.receive(7, .05, 'goal1', .30)[0])  # exact age limit

    def test_offset_boundary_and_latch(self):
        for offset in (-.100, -.050, .050, .100):
            with self.subTest(offset=offset):
                p = self.armed()
                p.clock(offset, .3)
                self.assertEqual(p.clock_fault, abs(offset) > .05)
                if abs(offset) > .05:
                    self.assertTrue(p.stopped)
                    self.assertEqual(p.counts['offset'], 1)
                    p.clock(0., .4)
                    self.assertFalse(p.receive(6, .4, 'goal1', .4)[0])
                    p.goal_status('goal2', 2)
                    for i in range(7, 12):
                        ok, _ = p.receive(i, .4, 'goal2', .4)
                    self.assertTrue(ok)
                else:
                    self.assertTrue(p.receive(6, .3+offset, 'goal1', .3)[0])

    def test_five_consecutive(self):
        p = self.armed()
        p.tick(.51)
        self.assertTrue(p.stopped)
        self.assertEqual(p.counts['expiries'], 1)
        for seq in range(6, 10):
            self.assertFalse(p.receive(seq, .55, 'goal1', .55)[0])
        self.assertEqual(p.receive(9, .55, 'goal1', .55)[1], 'order')
        for seq in range(10, 15):
            ok, _ = p.receive(seq, .6, 'goal1', .6)
            self.assertEqual(ok, seq == 14)

    def test_gap_matrix(self):
        for option in ('A', 'B'):
            for gap in (.3, 1., 1.9, 2., 2.1):
                with self.subTest(option=option, gap=gap):
                    p = self.armed(option)
                    end = .25+gap
                    p.clock(0., end)
                    p.tick(end)
                    for seq in range(6, 11):
                        t = end+(seq-6)*.05
                        ok, _ = p.receive(seq, t, 'goal1', t)
                    self.assertEqual(ok, option == 'B' and gap <= 2.)
                    if not ok:
                        p.goal_status('goal2', 2)
                        for seq in range(11, 16):
                            ok, _ = p.receive(seq, t, 'goal2', t)
                        self.assertTrue(ok)

    def test_abort_and_wrong_goal(self):
        p = self.armed()
        p.goal_status('goal1', 6)
        p.goal_status('goal1', 2)  # old status cannot resurrect an aborted goal
        self.assertFalse(p.receive(6, .3, 'goal1', .3)[0])
        p.goal_status('goal2', 2)
        self.assertFalse(p.receive(7, .3, 'goal1', .3)[0])
        for seq in range(8, 13):
            ok, _ = p.receive(seq, .3, 'goal2', .3)
        self.assertTrue(ok)

    def test_goal_change_zeroes_old_motion(self):
        p = self.armed()
        p.goal_status('goal2', 2)
        self.assertTrue(p.stopped)
        for seq in range(6, 11):
            ok, _ = p.receive(seq, .3, 'goal2', .3)
            self.assertEqual(ok, seq == 10)

    def test_clock_measurement_loss(self):
        p = self.armed()
        p.tick(1.01)
        self.assertTrue(p.stopped and p.need_goal and p.clock_fault)
        self.assertEqual(p.counts['offset'], 1)

    def test_recovery_gap_resets(self):
        p = self.armed()
        p.tick(.51)
        p.receive(6, .55, 'goal1', .55)
        p.tick(.81)
        self.assertEqual(p.recovery, 0)
        self.assertFalse(p.receive(7, .82, 'goal1', .82)[0])

    def test_interrupted_recovery_cannot_extend_resume_window(self):
        p = self.armed()
        p.tick(.51)
        p.receive(6, .55, 'goal1', .55)
        p.receive(6, .6, 'goal1', .6)  # interruption clears the streak
        self.assertEqual(p.recovery, 0)
        p.clock(0., 2.7)
        p.tick(2.7)
        self.assertTrue(p.need_goal)
        for seq in range(7, 12):
            self.assertFalse(p.receive(seq, 2.7, 'goal1', 2.7)[0])

    def test_initial_partial_recovery_can_restart_within_window(self):
        p = FreshnessPolicy()
        p.clock(0., 0.)
        p.goal_status('goal1', 2)
        p.receive(1, .05, 'goal1', .05)
        p.tick(.31)
        for seq in range(2, 7):
            ok, _ = p.receive(seq, .35, 'goal1', .35)
            self.assertEqual(ok, seq == 6)

    def test_parameters_and_malformed(self):
        for kwargs in ({'max_age_s':0}, {'offset_limit_s':float('nan')},
                       {'resume_policy':'C'}, {'recovery_commands':0}):
            with self.assertRaises(ValueError):
                FreshnessPolicy(**kwargs)
        p = self.armed()
        self.assertFalse(p.receive(6, float('nan'), 'goal1', .3)[0])
        self.assertTrue(p.stopped and p.need_goal)


if __name__ == '__main__':
    unittest.main(verbosity=2)
