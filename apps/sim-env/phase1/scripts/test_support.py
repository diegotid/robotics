"""Replay operator commands and verify the bridge against physical world poses.

No planner, SLAM, watchdog or proximity controller is involved. Always sends zero on exit.
"""
import json
import math
import time
from collections import Counter
from pathlib import Path

import rclpy
from rclpy.qos import qos_profile_sensor_data, QoSProfile, DurabilityPolicy
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
from rosgraph_msgs.msg import Clock
from sensor_msgs.msg import LaserScan, JointState
from tf2_msgs.msg import TFMessage
from ros_gz_interfaces.msg import Contacts


def yaw(q):
    return math.atan2(2*(q.w*q.z+q.x*q.y), 1-2*(q.y*q.y+q.z*q.z))


rclpy.init()
node = rclpy.create_node('phase1_teleoperation_test')
pub = node.create_publisher(Twist, '/cmd_vel', 10)
counts = Counter()
latest = {}
transforms = set()
report = {'checks': [], 'segments': []}
observers = []


def receive(key, msg):
    counts[key] += 1
    latest[key] = msg
    if key in ('tf', 'tf_static'):
        transforms.update((t.header.frame_id, t.child_frame_id) for t in msg.transforms)
    for observer in observers:
        observer()


subscriptions = []
for topic, key, msg_type in (
    ('/diagnostics/left_contacts', 'left_contacts', Contacts),
    ('/diagnostics/right_contacts', 'right_contacts', Contacts),
    ('/odom', 'odom', Odometry), ('/scan', 'scan', LaserScan),
    ('/clock', 'clock', Clock), ('/tf', 'tf', TFMessage),
    ('/ground_truth', 'truth', TFMessage), ('/joint_states', 'joints', JointState),
):
    subscriptions.append(node.create_subscription(msg_type, topic, lambda m, k=key: receive(k, m), qos_profile_sensor_data))
subscriptions.append(node.create_subscription(
    TFMessage, '/tf_static', lambda m: receive('tf_static', m),
    QoSProfile(depth=10, durability=DurabilityPolicy.TRANSIENT_LOCAL)))


def sim_time():
    t = latest['clock'].clock
    return t.sec + t.nanosec/1e9


def command(v=0., w=0.):
    msg = Twist()
    msg.linear.x, msg.angular.z = float(v), float(w)
    pub.publish(msg)


def wait_for(predicate, seconds):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        rclpy.spin_once(node, timeout_sec=0.02)
        if predicate():
            return
    raise AssertionError(f'timeout after {seconds}s; counts={dict(counts)}')


def truth():
    items = latest['truth'].transforms
    t = next(t for t in items if t.child_frame_id == 'companion')
    return (t.transform.translation.x, t.transform.translation.y, yaw(t.transform.rotation))


def snapshot():
    p = latest['odom'].pose.pose
    tr = next(t for t in latest['truth'].transforms if t.child_frame_id == 'companion')
    return {'truth': truth(), 'odom': (p.position.x, p.position.y, yaw(p.orientation)),
            'truth_stamp_s': tr.header.stamp.sec+tr.header.stamp.nanosec/1e9,
            'odom_stamp_s': latest['odom'].header.stamp.sec+latest['odom'].header.stamp.nanosec/1e9}


def check(name, passed, detail):
    report['checks'].append({'name': name, 'pass': bool(passed), 'detail': detail})
    print(f'{"PASS" if passed else "FAIL"} {name}: {detail}', flush=True)
    assert passed, name


def segment(name, duration, v=0., w=0.):
    start = sim_time()
    before = snapshot()
    deadline = time.monotonic() + duration*2 + 10
    last_pub = 0
    while sim_time() - start < duration:
        now = time.monotonic()
        assert now < deadline, 'simulation running too slowly or clock stalled'
        if now-last_pub >= 0.05:
            command(v, w)
            last_pub = now
        rclpy.spin_once(node, timeout_sec=0.01)
    after = snapshot()
    report['segments'].append({'name': name, 'seconds_sim': duration, 'linear': v, 'angular': w, 'before': before, 'after': after})
    print(f'{name}: {after}', flush=True)
    return before, after


