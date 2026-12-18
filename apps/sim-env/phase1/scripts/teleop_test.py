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


def yaw(q):
    return math.atan2(2*(q.w*q.z+q.x*q.y), 1-2*(q.y*q.y+q.z*q.z))


rclpy.init()
node = rclpy.create_node('phase1_teleoperation_test')
pub = node.create_publisher(Twist, '/cmd_vel', 10)
counts = Counter()
latest = {}
transforms = set()
report = {'checks': [], 'segments': []}


def receive(key, msg):
    counts[key] += 1
    latest[key] = msg
    if key in ('tf', 'tf_static'):
        transforms.update((t.header.frame_id, t.child_frame_id) for t in msg.transforms)


subscriptions = []
for topic, key, msg_type in (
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
    return {'truth': truth(), 'odom': (p.position.x, p.position.y, yaw(p.orientation))}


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


exit_code = 0
try:
    wait_for(lambda: all(k in latest for k in ('clock', 'scan', 'odom', 'tf', 'truth', 'joints', 'tf_static')), 45)
    segment('settle', 2)
    scan = latest['scan']
    front_index = round((0-scan.angle_min)/scan.angle_increment)
    left_index = round((math.pi/2-scan.angle_min)/scan.angle_increment)
    left = scan.ranges[left_index]
    check('scan geometry and frame', len(scan.ranges) == 360 and scan.header.frame_id == 'lidar_link' and abs(left-0.6) < 0.04,
          {'beams': len(scan.ranges), 'frame': scan.header.frame_id, 'left_wall_m': left, 'front_m': scan.ranges[front_index]})
    check('odometry frames', latest['odom'].header.frame_id == 'odom' and latest['odom'].child_frame_id == 'base_footprint',
          [latest['odom'].header.frame_id, latest['odom'].child_frame_id])
    required = {('odom', 'base_footprint'), ('base_footprint', 'base_link'), ('base_link', 'lidar_link'), ('base_link', 'left_wheel'), ('base_link', 'right_wheel')}
    check('TF tree', required <= transforms, sorted(transforms))
    check('wheel joint states', set(latest['joints'].name) == {'left_wheel_joint', 'right_wheel_joint'}, latest['joints'].name)
    t0, s0, n0 = time.monotonic(), sim_time(), counts['scan']
    segment('real-time sample', 20)
    elapsed = time.monotonic()-t0
    rtf = (sim_time()-s0)/elapsed
    report['rtf'] = rtf
    check('real-time factor', 0.90 <= rtf <= 1.05, {'rtf': rtf, 'wall_s': elapsed, 'scan_hz_wall': (counts['scan']-n0)/elapsed})
    # Operator-style timed commands on flat ground, before the threshold.
    # Threshold route attempts reached the three-approach limit; see README.
    before, after = segment('forward', 2, 0.2)
    command()
    segment('stop after forward', 1)
    dx = after['truth'][0]-before['truth'][0]
    check('physical forward travel', 0.30 < dx < 0.45 and abs(after['truth'][1]) < 0.03, {'dx_m': dx, 'end': after})
    before, after = segment('reverse', 2, -0.2)
    command()
    segment('stop after reverse', 1)
    dx = after['truth'][0]-before['truth'][0]
    check('physical reverse travel', -0.45 < dx < -0.30, {'dx_m': dx, 'end': after})
    before, after = segment('turn left', 2, 0, 0.5)
    command()
    segment('stop after turn', 1)
    angle = math.remainder(after['truth'][2]-before['truth'][2], 2*math.pi)
    check('physical rotation', 0.8 < angle < 1.2, {'yaw_change_rad': angle})
    before, after = segment('explicit zero hold', 2)
    drift = math.dist(before['truth'][:2], after['truth'][:2])
    check('explicit zero stops motion', drift < 0.02 and abs(latest['odom'].twist.twist.linear.x) < 0.02, {'drift_m': drift, 'odom_v_m_s': latest['odom'].twist.twist.linear.x})
    check('odometry tracks physical pose', math.dist(after['truth'][:2], after['odom'][:2]) < 0.2, after)
except Exception as exc:
    report['error'] = str(exc)
    print(f'FAIL {exc}', flush=True)
    exit_code = 1
finally:
    for _ in range(10):
        command()
        rclpy.spin_once(node, timeout_sec=0.02)
    report['message_counts'] = dict(counts)
    report['pass'] = exit_code == 0
    Path('/results/teleop.json').write_text(json.dumps(report, indent=2)+'\n')
    node.destroy_node()
    rclpy.shutdown()
raise SystemExit(exit_code)
