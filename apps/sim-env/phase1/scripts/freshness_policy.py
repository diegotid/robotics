"""Deterministic robot-side policy; times are seconds in a common steady domain."""
import math


class FreshnessPolicy:
    def __init__(self, max_age_s=.250, offset_limit_s=.050, recovery_commands=5,
                 resume_window_s=2., resume_policy='B', clock_sample_timeout_s=1.):
        for value in (max_age_s, offset_limit_s, resume_window_s, clock_sample_timeout_s):
            if not math.isfinite(value) or value <= 0:
                raise ValueError('Thresholds must be finite and positive')
        if resume_policy not in ('A', 'B') or recovery_commands < 1 or int(recovery_commands) != recovery_commands:
            raise ValueError('Invalid policy or recovery count')
        self.max_age = max_age_s
        self.offset_limit = offset_limit_s
        self.required = recovery_commands
        self.window = resume_window_s
        self.policy = resume_policy
        self.clock_timeout = clock_sample_timeout_s
        self.offset = None
        self.clock_at = None
        self.clock_fault = True
        self.goal = None
        self.active = False
        self.terminal = set()
        self.seen_goals = set()
        self.last_seq = -1
        self.last_created = None
        self.last_fresh = None
        self.stopped = True
        self.need_goal = True
        self.expiry_goal = None
        self.recovery = 0
        self.resume_ok = False
        self.counts = dict(accepted=0, stale=0, out_of_order=0, duplicates=0,
                           expiries=0, offset=0, invalid=0, blocked=0)

    def stop(self, require_goal=False):
        self.stopped = True
        self.need_goal |= require_goal
        self.recovery = 0
        self.resume_ok = False

    def clock(self, offset, now):
        first = self.clock_at is None
        self.offset, self.clock_at = offset, now
        fault = not math.isfinite(offset) or abs(offset) > self.offset_limit
        if fault and (first or not self.clock_fault):
            self.counts['offset'] += 1
        self.clock_fault = fault
        if fault:
            self.stop(True)

    def goal_status(self, goal, status):
        if status in (4, 5, 6):
            self.terminal.add(goal)
            if goal == self.goal:
                self.active = False
                self.stop(True)
        elif status in (1, 2) and goal not in self.terminal:
            if goal != self.goal and goal not in self.seen_goals:
                self.seen_goals.add(goal)
                self.goal = goal
                self.expiry_goal = goal
                self.active = True
                self.stop()
                self.need_goal = self.clock_fault
                self.recovery = 0
                self.resume_ok = not self.need_goal
                self.last_created = None
                self.last_fresh = None
            elif goal == self.goal:
                self.active = True

    def tick(self, now):
        if self.clock_at is None or now-self.clock_at > self.clock_timeout:
            if not self.clock_fault:
                self.counts['offset'] += 1
            self.clock_fault = True
            self.stop(True)
        if self.last_created is not None and now+(self.offset or 0)-self.last_created > self.max_age:
            if not self.stopped:
                self.counts['expiries'] += 1
                self.expiry_goal = self.goal
                self.stop(self.policy == 'A')
            elif self.last_fresh is not None:
                self.recovery = 0
                self.resume_ok = False
        if self.stopped and self.last_fresh is not None and now-self.last_fresh > self.window:
            self.need_goal = True

    def receive(self, seq, created, goal, now):
        self.tick(now)
        if self.clock_fault:
            self.recovery = 0
            return False, 'offset'
        if not isinstance(seq, int) or isinstance(seq, bool) or seq < 0 or not math.isfinite(created):
            self.counts['invalid'] += 1
            self.stop(True)
            return False, 'invalid'
        age = now+self.offset-created
        if age > self.max_age:
            self.counts['stale'] += 1
            self.recovery = 0
            return False, 'stale'
        if age < 0:
            self.counts['invalid'] += 1
            self.stop(True)
            return False, 'future'
        if seq <= self.last_seq:
            self.counts['out_of_order'] += 1
            self.counts['duplicates'] += int(seq == self.last_seq)
            self.recovery = 0
            return False, 'order'
        self.last_seq = seq
        if not self.active or goal != self.goal or self.need_goal:
            self.counts['blocked'] += 1
            self.recovery = 0
            return False, 'goal'
        if self.stopped:
            if not self.resume_ok:
                self.resume_ok = (self.policy == 'B' and self.expiry_goal == goal and
                                  self.last_fresh is not None and now-self.last_fresh <= self.window)
                if not self.resume_ok:
                    self.need_goal = True
                    self.counts['blocked'] += 1
                    return False, 'resume'
            self.recovery += 1
        self.last_created, self.last_fresh = created, now
        if self.stopped and self.recovery < self.required:
            return False, 'recovering'
        self.stopped = False
        self.counts['accepted'] += 1
        return True, 'accepted'
