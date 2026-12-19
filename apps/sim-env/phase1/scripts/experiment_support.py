"""Wall-time test helpers; calibrated simulation assets are not modified."""
import json
import os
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
profile = json.loads(Path('/results/experiment.json').read_text()) if Path('/results/experiment.json').exists() else {'link':False}
base.pub = node.create_publisher(Twist, '/cmd_vel_raw' if profile['link'] else '/cmd_vel_nav', 1)
trace, output, statuses = [], [], []
gate_statuses = []
link_states = []
phase_pub = node.create_publisher(String, '/experiment/link_phase', 10)
phase_sub = node.create_subscription(String, '/experiment/link_ready', lambda m: link_states.append(json.loads(m.data)), 10)
start_wall = None
start_sim = None
window_wall = None
window_sim = None
rtf_windows = []
last_truth_stamp = None
last_input_wall = None
criteria = json.loads(Path('/phase1/config/degradation_criteria.json').read_text())
minimum_rtf = criteria['timing_valid_minimum_rtf']
minimum_window_rtf = criteria.get('timing_valid_minimum_window_rtf', minimum_rtf)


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
    node.create_subscription(String, "/velocity_gate/status", lambda m: gate_statuses.append(json.loads(m.data)), 100),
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
        if rtf < minimum_window_rtf:
            Path('/results/RTF_STOP').write_text(json.dumps(rtf_windows[-1]))
            if os.environ.get('PHASE1_RTF_POLICY', 'stop') == 'stop':
                raise RuntimeError(f'RTF {rtf:.5f} below {minimum_window_rtf}: stop before continuing')
            print(f'WARNING RTF {rtf:.5f} below {minimum_window_rtf}: wall-time delay is scaled by this factor in simulation time', flush=True)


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
        report['timing_thresholds'] = {'overall': minimum_rtf, 'complete_10s_window': minimum_window_rtf}
        report['timing_valid'] = report['rtf'] >= minimum_rtf and all(v['rtf'] >= minimum_window_rtf for v in rtf_windows)
        if report['rtf'] < minimum_rtf:
            if os.environ.get('PHASE1_RTF_POLICY', 'stop') == 'stop':
                report['pass'] = False
            report['rtf_stop'] = True
            Path('/results/RTF_STOP').write_text(json.dumps({'rtf': report['rtf']}))
    report['link_phases'] = link_states
    report['gate_statuses'] = gate_statuses
    report['gate_final'] = gate_statuses[-1] if gate_statuses else None
    expires = [b for a,b in zip(statuses, statuses[1:]) if not a['expired'] and b['expired']]
    report['watchdog_expirations_total'] = len(expires)
    active_start = report.get('navigation_wall_start_s', start_wall or 0)
    report['watchdog_expirations'] = sum(v['wall_s'] >= active_start for v in expires)
    report['watchdog_moving_expirations'] = 0
    for event in expires:
        previous_output = [v for v in output if v['wall_s'] < event['wall_s']-.02]
        if event['wall_s'] >= active_start and previous_output and (abs(previous_output[-1]['v']) > .005 or abs(previous_output[-1]['w']) > .02):
            report['watchdog_moving_expirations'] += 1
    report['physical_stops'] = 0
    moving = False
    still_since = None
    for a,b in zip(trace, trace[1:]):
        dt = b['truth_stamp_s']-a['truth_stamp_s']
        if dt <= 0:
            continue
        speed = math.dist(a['truth'][:2], b['truth'][:2])/dt
        omega = abs(math.remainder(b['truth'][2]-a['truth'][2], 2*math.pi))/dt
        if speed > .02 or omega > .05:
            moving = True
            still_since = None
        elif speed < .005 and omega < .02:
            still_since = b['wall_s'] if still_since is None else still_since
            if moving and b['wall_s']-still_since >= .2:
                report['physical_stops'] += 1
                moving = False
        else:
            still_since = None
    if trace:
        report['minimum_obstacle_clearance_m'] = min(math.hypot(max(abs(r['truth'][0]-2.1)-.175, 0), max(abs(r['truth'][1]-2.0)-.175, 0))-.17 for r in trace)
        report['closer_than_original_no_link'] = report['minimum_obstacle_clearance_m'] < .22988559220485186
    publish()
    # Let the valid explicit zero reach the watchdog, including on failure.
    for _ in range(10):
        rclpy.spin_once(node, timeout_sec=.01)
    Path('/results/'+filename+'.json').write_text(json.dumps(report, indent=2)+'\n')
    Path('/results/trace.json').write_text(json.dumps(trace)+'\n')
    Path('/results/commands.json').write_text(json.dumps({'output': output, 'watchdog': statuses})+'\n')
    node.destroy_node()
    rclpy.shutdown()


def reset_link(phase):
    if not profile['link']:
        return
    before=len(link_states)
    phase_pub.publish(String(data=phase))
    end=time.monotonic()+10
    while not any(v['phase']==phase for v in link_states[before:]):
        assert time.monotonic()<end, 'Link phase reset timeout'
        pump(.05)
    pump(1)
