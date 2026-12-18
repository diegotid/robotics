"""Simulated local microcontroller watchdog; expiry uses steady wall time."""
import json
import math
import time

import rclpy
from rclpy.clock import Clock, ClockType
from rclpy.node import Node
from rclpy.qos import QoSProfile, DurabilityPolicy
from geometry_msgs.msg import Twist
from std_msgs.msg import String


class CommandWatchdog(Node):
    def __init__(self):
        super().__init__('command_watchdog')
        self.timeout = float(self.declare_parameter('timeout_s', 0.5).value)
        rate = float(self.declare_parameter('publish_hz', 20.0).value)
        self.max_linear = float(self.declare_parameter('max_linear_m_s', 0.3).value)
        self.max_angular = float(self.declare_parameter('max_angular_rad_s', 0.8).value)
        if not all(math.isfinite(x) and x > 0 for x in (self.timeout, rate, self.max_linear, self.max_angular)):
            raise ValueError('Watchdog parameters must be finite and positive')
        qos = QoSProfile(depth=1, durability=DurabilityPolicy.VOLATILE)
        self.output = self.create_publisher(Twist, '/cmd_vel', qos)
        self.status = self.create_publisher(String, '/watchdog/status', 10)
        self.input = self.create_subscription(Twist, '/cmd_vel_nav', self.receive, qos)
        self.last_valid = None
        self.command = Twist()
        self.rejected = 0
        self.timer = self.create_timer(1/rate, self.tick, clock=Clock(clock_type=ClockType.STEADY_TIME))

    def receive(self, msg):
        values = (msg.linear.x, msg.linear.y, msg.linear.z, msg.angular.x, msg.angular.y, msg.angular.z)
        valid = (all(math.isfinite(x) for x in values) and
                 all(x == 0 for x in (msg.linear.y, msg.linear.z, msg.angular.x, msg.angular.y)) and
                 abs(msg.linear.x) <= self.max_linear and abs(msg.angular.z) <= self.max_angular)
        if not valid:
            self.rejected += 1
            self.last_valid = None
            self.command = Twist()
            self.tick()
            return
        self.command = msg
        self.last_valid = time.monotonic()

    def tick(self):
        now = time.monotonic()
        expired = self.last_valid is None or now-self.last_valid >= self.timeout
        self.output.publish(Twist() if expired else self.command)
        self.status.publish(String(data=json.dumps({'wall_s': now, 'last_valid_wall_s': self.last_valid,
            'expired': expired, 'rejected': self.rejected, 'timeout_s': self.timeout})))


def main():
    rclpy.init()
    node = CommandWatchdog()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.output.publish(Twist())
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
