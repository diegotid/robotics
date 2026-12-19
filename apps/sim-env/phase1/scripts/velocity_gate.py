"""Simulated SBC gate: original host String envelope -> local collision monitor.

Clock offset is a separate synthetic calibration oracle, never inferred from age.
No nonzero command is repeated by the timer. The downstream watchdog is unchanged.
"""
import base64
import json
import math
from pathlib import Path
import time

import rclpy
from rclpy.clock import Clock, ClockType
from rclpy.node import Node
from rclpy.signals import SignalHandlerOptions
from rclpy.serialization import deserialize_message
from action_msgs.msg import GoalStatusArray
from geometry_msgs.msg import Twist
from std_msgs.msg import String, Float64
from freshness_policy import FreshnessPolicy


class VelocityGate(Node):
    def __init__(self):
        super().__init__('velocity_gate')
        defaults = dict(max_age_s=.250, offset_limit_s=.050, recovery_commands=5,
                        resume_window_s=2., resume_policy='B', clock_sample_timeout_s=1.)
        values = {k:self.declare_parameter(k,v).value for k,v in defaults.items()}
        self.policy = FreshnessPolicy(**values)
        hz = self.declare_parameter('check_hz', 100.).value
        status_hz = self.declare_parameter('status_hz', 20.).value
        self.max_linear = self.declare_parameter('max_linear_m_s', .3).value
        self.max_angular = self.declare_parameter('max_angular_rad_s', .8).value
        if not all(math.isfinite(v) and v > 0 for v in (hz, status_hz, self.max_linear, self.max_angular)):
            raise ValueError('check_hz must be positive')
        self.output = self.create_publisher(Twist, '/robot/cmd_vel_remote', 1)
        self.status = self.create_publisher(String, '/velocity_gate/status', 10)
        self.subs = [self.create_subscription(String, '/link/commands_rx', self.receive, 1000),
                     self.create_subscription(Float64, '/experiment/clock_offset', self.clock, 10),
                     self.create_subscription(GoalStatusArray, '/navigate_to_pose/_action/status', self.goals, 10)]
        self.subs.append(self.create_subscription(GoalStatusArray, '/experiment/goal_status', self.goals, 10))
        self.log = Path('/results/gate-events.jsonl').open('w', buffering=1)
        self.timer = self.create_timer(1/hz, self.tick, clock=Clock(clock_type=ClockType.STEADY_TIME))
        self.was_stopped = True
        self.last_input_wall = None
        self.last_input_seq = None
        self.last_status = 0.
        self.status_interval = 1/status_hz

    def clock(self, msg):
        self.policy.clock(msg.data, time.monotonic())
        self.emit_stop()

    def goals(self, msg):
        for item in sorted(msg.status_list, key=lambda x:(x.goal_info.stamp.sec,x.goal_info.stamp.nanosec)):
            self.policy.goal_status(bytes(item.goal_info.goal_id.uuid).hex(), item.status)
        self.emit_stop()

    def emit_stop(self):
        if self.policy.stopped and not self.was_stopped:
            self.output.publish(Twist())
        self.was_stopped = self.policy.stopped

    def receive(self, msg):
        now = time.monotonic()
        value = {}
        try:
            value = json.loads(msg.data)
            if not isinstance(value, dict):
                value = {}
                raise ValueError('Command envelope must be an object')
            command = deserialize_message(base64.b64decode(value['data'], validate=True), Twist)
            numbers = (command.linear.x, command.linear.y, command.linear.z,
                       command.angular.x, command.angular.y, command.angular.z)
            if (not all(math.isfinite(x) for x in numbers) or
                    any(v != 0 for v in (command.linear.y, command.linear.z, command.angular.x, command.angular.y)) or
                    abs(command.linear.x) > self.max_linear or abs(command.angular.z) > self.max_angular):
                raise ValueError('Invalid planar velocity or base limit')
            accepted, reason = self.policy.receive(value['seq'], value['sent_wall_s'], value.get('goal_id'), now)
        except Exception as exc:
            self.policy.counts['invalid'] += 1
            self.policy.stop(True)
            accepted, reason = False, 'malformed: '+str(exc)
        self.last_input_wall = now
        self.last_input_seq = value.get('seq')
        self.emit_stop()
        if accepted:
            self.output.publish(command)
        self.log.write(json.dumps({'wall_s':now, 'seq':value.get('seq'), 'created_s':value.get('sent_wall_s'),
            'age_s':now+(self.policy.offset or 0)-value['sent_wall_s'] if isinstance(value.get('sent_wall_s'), (int, float)) else None,
            'accepted':accepted,'reason':reason,'goal_id':value.get('goal_id')})+'\n')

    def tick(self):
        now = time.monotonic()
        self.policy.tick(now)
        self.emit_stop()
        if now-self.last_status >= self.status_interval:
            self.last_status = now
            p = self.policy
            self.status.publish(String(data=json.dumps({'wall_s':now, **p.counts,
                'last_input_wall_s':self.last_input_wall,'last_input_seq':self.last_input_seq,
                'stopped':p.stopped,'needs_new_goal':p.need_goal,'recovery':p.recovery,
                'offset_s':p.offset,'clock_fault':p.clock_fault,'goal_id':p.goal,'active':p.active})))


def main():
    rclpy.init(signal_handler_options=SignalHandlerOptions.NO)
    node = VelocityGate()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.output.publish(Twist())
        node.log.close()
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
