"""Wall-time test helpers; calibrated simulation assets are not modified."""
import json
import math
import time
from pathlib import Path

import test_support as base
from geometry_msgs.msg import Twist
from std_msgs.msg import String
import rclpy

node, latest = base.node, base.latest
node.set_parameters([rclpy.parameter.Parameter('use_sim_time', value=True)])
node.destroy_publisher(base.pub)
base.pub = node.create_publisher(Twist, '/cmd_vel_nav', 1)
trace, output, statuses = [], [], []
start_wall = None
start_sim = None
window_wall = None
window_sim = None
rtf_windows = []
last_truth_stamp = None
last_input_wall = None


def observe():
    global last_truth_stamp
    if not all(k in latest for k in ('clock', 'truth', 'odom')):
        return
    pose = base.snapshot()
    if pose['truth_stamp_s'] != last_truth_stamp:
        last_truth_stamp = pose['truth_stamp_s']
        trace.append({'wall_s': time.monotonic(), 't': base.sim_time(), **pose})


base.observers.append(observe)
subscriptions = [
    node.create_subscription(Twist, '/cmd_vel', lambda m: output.append({'wall_s': time.monotonic(), 'v': m.linear.x, 'w': m.angular.z}), 100),
    node.create_subscription(String, '/watchdog/status', lambda m: statuses.append(json.loads(m.data)), 100)]


def begin():
    global start_wall, start_sim, window_wall, window_sim
    base.wait_for(lambda: all(k in latest for k in ('clock', 'truth', 'odom', 'scan', 'tf_static')) and bool(statuses), 45)
    pump(2, 0.)
    start_wall = window_wall = time.monotonic()
    start_sim = window_sim = base.sim_time()


def guard():
    global window_wall, window_sim
    now = time.monotonic()
    if window_wall is not None and now-window_wall >= 10:
        rtf = (base.sim_time()-window_sim)/(now-window_wall)
        rtf_windows.append({'wall_s': now, 'seconds_wall': now-window_wall, 'rtf': rtf})
        window_wall, window_sim = now, base.sim_time()
        if rtf < .95:
            Path('/results/RTF_STOP').write_text(json.dumps(rtf_windows[-1]))
            raise RuntimeError(f'RTF {rtf:.5f} below 0.95: stop before continuing')


def publish(v=0., w=0., invalid=None):
    global last_input_wall
    msg = Twist()
    msg.linear.x, msg.angular.z = float(v), float(w)
    if invalid == 'nan':
        msg.linear.x = float('nan')
    if invalid == 'nonplanar':
        msg.linear.y = .1
    base.pub.publish(msg)
    last_input_wall = time.monotonic()


def pump(seconds, v=None, w=0., invalid=None):
    """20 Hz wall-clock source; None means no messages, not explicit zeros."""
    end = time.monotonic()+seconds
    next_pub = time.monotonic()
    while time.monotonic() < end:
        if v is not None and time.monotonic() >= next_pub:
            publish(v, w, invalid)
            next_pub += .05
        rclpy.spin_once(node, timeout_sec=.005)
        guard()


def finish(report, filename):
    if start_wall is not None:
        report['wall_start_s'], report['wall_end_s'] = start_wall, time.monotonic()
        report['rtf'] = (base.sim_time()-start_sim)/(report['wall_end_s']-start_wall)
        report['rtf_windows'] = rtf_windows
        if report['rtf'] < .95:
            report['pass'] = False
            report['rtf_stop'] = True
            Path('/results/RTF_STOP').write_text(json.dumps({'rtf': report['rtf']}))
    publish()
    # Let the valid explicit zero reach the watchdog, including on failure.
    for _ in range(10):
        rclpy.spin_once(node, timeout_sec=.01)
    Path('/results/'+filename+'.json').write_text(json.dumps(report, indent=2)+'\n')
    Path('/results/trace.json').write_text(json.dumps(trace)+'\n')
    Path('/results/commands.json').write_text(json.dumps({'output': output, 'watchdog': statuses})+'\n')
    node.destroy_node()
    rclpy.shutdown()
