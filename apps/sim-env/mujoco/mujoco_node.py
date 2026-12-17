#!/opt/venv/bin/python3
"""Minimal MuJoCo <-> ROS 2 node for the spike (plan B). Not the phase 1 simulator.

Steps spike_diffdrive.xml in real time and provides what Nav2 needs from a simulator:
  /clock              rosgraph_msgs/Clock, from the simulation time
  /odom               nav_msgs/Odometry, from the ground-truth pose (no noise, no wheel slip model)
  tf  odom->base_link from the same pose;  tf_static base_link->laser
  /scan               sensor_msgs/LaserScan from mujoco.mj_ray (CPU only, no OpenGL), 360 beams, 10 Hz
  /cmd_vel            geometry_msgs/Twist in, converted to wheel speeds
It logs the real-time factor every 10 s. Needs the venv of the Dockerfile (WITH_MUJOCO=1).
"""

import math
import sys
import time

import mujoco
import numpy as np
import rclpy
from geometry_msgs.msg import Twist, TransformStamped
from nav_msgs.msg import Odometry
from rclpy.node import Node
from rosgraph_msgs.msg import Clock
from sensor_msgs.msg import LaserScan
from tf2_ros import StaticTransformBroadcaster, TransformBroadcaster

WHEEL_R = 0.05
HALF_TRACK = 0.11
STEP_S = 0.01          # one ROS timer tick = 5 physics steps of 2 ms
SCAN_HZ = 10.0
N_BEAMS = 360


class Sim(Node):
    def __init__(self, model_path):
        super().__init__("mujoco_diffdrive")
        self.m = mujoco.MjModel.from_xml_path(model_path)
        self.d = mujoco.MjData(self.m)
        self.base = mujoco.mj_name2id(self.m, mujoco.mjtObj.mjOBJ_BODY, "base_link")
        self.site = mujoco.mj_name2id(self.m, mujoco.mjtObj.mjOBJ_SITE, "laser_site")
        self.nsub = max(1, round(STEP_S / self.m.opt.timestep))
        self.cmd = (0.0, 0.0)
        self.cmd_time = 0.0
        self.create_subscription(Twist, "/cmd_vel", self.on_cmd, 10)
        self.clock_pub = self.create_publisher(Clock, "/clock", 10)
        self.odom_pub = self.create_publisher(Odometry, "/odom", 10)
        self.scan_pub = self.create_publisher(LaserScan, "/scan", 10)
        self.tf = TransformBroadcaster(self)
        static = StaticTransformBroadcaster(self)
        t = TransformStamped()
        t.header.frame_id, t.child_frame_id = "base_link", "laser"
        t.transform.translation.z = float(self.m.site_pos[self.site][2])
        t.transform.rotation.w = 1.0
        static.sendTransform(t)
        self.wall0, self.sim0 = time.monotonic(), 0.0
        self.last_scan = -1.0
        self.last_log = time.monotonic()
        self.create_timer(STEP_S, self.tick)  # drift-corrected below by running as many ticks as owed

    def on_cmd(self, msg):
        self.cmd = (msg.linear.x, msg.angular.z)
        self.cmd_time = self.d.time

    def stamp(self):
        s = self.d.time
        return rclpy.time.Time(seconds=int(s), nanoseconds=int((s % 1) * 1e9)).to_msg()

    def tick(self):
        v, w = self.cmd
        if self.d.time - self.cmd_time > 0.5:       # same idea as the microcontroller watchdog
            v = w = 0.0
        self.d.ctrl[0] = (v - w * HALF_TRACK) / WHEEL_R   # left wheel
        self.d.ctrl[1] = (v + w * HALF_TRACK) / WHEEL_R   # right wheel
        # Run as many steps as real time owes, so the simulation does not fall behind a late timer.
        owed = (time.monotonic() - self.wall0) - (self.d.time - self.sim0)
        for _ in range(max(1, int(owed / self.m.opt.timestep))):
            mujoco.mj_step(self.m, self.d)
            if self.d.time - self.sim0 > time.monotonic() - self.wall0 + 0.05:
                break
        stamp = self.stamp()
        self.clock_pub.publish(Clock(clock=stamp))
        pos, quat = self.d.xpos[self.base], self.d.xquat[self.base]  # quat is w x y z
        yaw = math.atan2(2 * (quat[0] * quat[3] + quat[1] * quat[2]), 1 - 2 * (quat[2] ** 2 + quat[3] ** 2))

        tr = TransformStamped()
        tr.header.stamp, tr.header.frame_id, tr.child_frame_id = stamp, "odom", "base_link"
        tr.transform.translation.x, tr.transform.translation.y = float(pos[0]), float(pos[1])
        tr.transform.rotation.z, tr.transform.rotation.w = math.sin(yaw / 2), math.cos(yaw / 2)
        self.tf.sendTransform(tr)

        od = Odometry()
        od.header.stamp, od.header.frame_id, od.child_frame_id = stamp, "odom", "base_link"
        od.pose.pose.position.x, od.pose.pose.position.y = float(pos[0]), float(pos[1])
        od.pose.pose.orientation = tr.transform.rotation
        vel = np.zeros(6)
        mujoco.mj_objectVelocity(self.m, self.d, mujoco.mjtObj.mjOBJ_BODY, self.base, vel, 1)  # local frame
        od.twist.twist.linear.x, od.twist.twist.angular.z = float(vel[3]), float(vel[2])
        self.odom_pub.publish(od)

        if self.d.time - self.last_scan >= 1.0 / SCAN_HZ:
            self.last_scan = self.d.time
            self.publish_scan(stamp, yaw)
        if time.monotonic() - self.last_log >= 10:
            self.last_log = time.monotonic()
            rtf = (self.d.time - self.sim0) / (time.monotonic() - self.wall0)
            self.get_logger().info(f"sim time {self.d.time:.1f} s, mean real-time factor {rtf:.3f}")

    def publish_scan(self, stamp, yaw):
        origin = self.d.site_xpos[self.site].copy()
        geomid = np.zeros(1, dtype=np.int32)
        inc = 2 * math.pi / N_BEAMS
        ranges = []
        for i in range(N_BEAMS):
            a = yaw - math.pi + i * inc
            vec = np.array([math.cos(a), math.sin(a), 0.0])
            dist = mujoco.mj_ray(self.m, self.d, origin, vec, None, 1, self.base, geomid)
            ranges.append(float(dist) if 0.12 <= dist <= 12.0 else float("inf"))
        s = LaserScan()
        s.header.stamp, s.header.frame_id = stamp, "laser"
        s.angle_min, s.angle_max, s.angle_increment = -math.pi, math.pi - inc, inc
        s.range_min, s.range_max, s.time_increment, s.scan_time = 0.12, 12.0, 0.0, 1.0 / SCAN_HZ
        s.ranges = ranges
        self.scan_pub.publish(s)


def main():
    rclpy.init()
    node = Sim(sys.argv[1] if len(sys.argv) > 1 else "/opt/sim-env/mujoco/spike_diffdrive.xml")
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
