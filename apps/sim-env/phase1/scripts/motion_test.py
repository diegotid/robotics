"""Pre-navigation measurements. Ground truth is instrumentation, never route control."""
import sys
import statistics
import xml.etree.ElementTree as ET
from test_support import *

mode = sys.argv[1]
trace = []
pose_history = {'truth': [], 'odom': []}

def odom_at(stamp):
    # Linear interpolation of unwrapped local angular changes, never extrapolation.
    history = pose_history['odom']
    for (t0, a0), (t1, a1) in zip(history, history[1:]):
        if t0 <= stamp <= t1:
            return a0 + math.remainder(a1-a0, 2*math.pi)*(stamp-t0)/(t1-t0)
    raise AssertionError(f'No odometry samples bracketing physical stamp {stamp}')

# Capture poses, tilt and wheel motion for explaining contact events. At most 20 Hz.
last_sample = -1.
def sample():
    global last_sample
    if not all(k in latest for k in ('clock', 'truth', 'odom', 'joints')):
        return
    poses = snapshot()
    for key in ('truth', 'odom'):
        stamp = poses[key+'_stamp_s']
        if not pose_history[key] or stamp > pose_history[key][-1][0]:
            pose_history[key].append((stamp, poses[key][2]))
    t = sim_time()
    if t-last_sample < 0.049:
        return
    last_sample = t
    tr = next(t for t in latest['truth'].transforms if t.child_frame_id == 'companion')
    q = tr.transform.rotation
    trace.append({'t': t, **snapshot(), 'z': tr.transform.translation.z,
                  'roll': math.atan2(2*(q.w*q.x+q.y*q.z), 1-2*(q.x*q.x+q.y*q.y)),
                  'pitch': math.asin(max(-1., min(1., 2*(q.w*q.y-q.z*q.x)))),
                  'contact_time': {side: latest[side+'_contacts'].header.stamp.sec+latest[side+'_contacts'].header.stamp.nanosec/1e9 for side in ('left', 'right') if side+'_contacts' in latest},
                  'contacts': {side: [{'collision1': c.collision1.name, 'collision2': c.collision2.name, 'positions': [[p.x, p.y, p.z] for p in c.positions]} for c in latest[side+'_contacts'].contacts] for side in ('left', 'right') if side+'_contacts' in latest},
                  'joints': dict(zip(latest['joints'].name, latest['joints'].position))})
# Shared callbacks invoke observers after receiving each message.
observers.append(sample)

code = 0
try:
    wait_for(lambda: all(k in latest for k in ('clock', 'truth', 'odom', 'joints', 'scan')), 45)
    segment('settle', 2)
    t0, s0 = time.monotonic(), sim_time()
    if mode == 'yaw':
        rows = []
        # Equal commanded angle, two speeds, three left/right pairs per speed.
        for speed in (0.25, 0.5):
            for rep in range(3):
                for sign in (1, -1):
                    before = snapshot()
                    segment(f'turn {speed} {rep+1} {sign:+}', 1/speed, w=sign*speed)
                    moving = report['segments'][-1]['after']
                    segment('settled zero', 1)
                    after = snapshot()
                    physical = math.remainder(after['truth'][2]-before['truth'][2], 2*math.pi)
                    odom = math.remainder(after['odom'][2]-before['odom'][2], 2*math.pi)
                    row = {'speed': speed*sign, 'repetition': rep+1, 'physical_rad': physical,
                           'odom_rad': odom, 'error_percent': 100*(odom-physical)/physical,
                           'physical_to_odom': physical/odom, 'before': before, 'moving': moving, 'after': after}
                    moving_physical = math.remainder(moving['truth'][2]-before['truth'][2], 2*math.pi)
                    moving_odom = math.remainder(odom_at(moving['truth_stamp_s'])-odom_at(before['truth_stamp_s']), 2*math.pi)
                    row['moving_aligned_error_percent'] = 100*(moving_odom-moving_physical)/moving_physical
                    row['moving_snapshot_skew_s'] = moving['odom_stamp_s']-moving['truth_stamp_s']
                    rows.append(row)
                    print('YAW '+json.dumps(row), flush=True)
        report['yaw'] = rows
        report['summary'] = {}
        for speed in (0.25, 0.5):
            errors = [r['error_percent'] for r in rows if abs(r['speed']) == speed]
            report['summary'][str(speed)] = {'n': len(errors), 'mean_error_percent': statistics.mean(errors),
                'sd_error_percentage_points': statistics.stdev(errors), 'min_error_percent': min(errors), 'max_error_percent': max(errors)}
        print('SUMMARY '+json.dumps(report['summary']), flush=True)
        report['target_met'] = all(abs(r['error_percent']) < 2 for r in rows)
        check('yaw error under 2 percent', report['target_met'], report['summary'])
        check('timestamp-aligned moving yaw under 2 percent', all(abs(r['moving_aligned_error_percent']) < 2 for r in rows),
              [r['moving_aligned_error_percent'] for r in rows])
    else:
        # Open-loop command replay. Evaluate the route solely with physical poses.
        segment('corridor straight', 10.6, v=0.2)
        segment('stop before turn', 1)
        report['straight_end'] = snapshot()
        p = truth()
        check('physical corridor exit', 1.8 < p[0] < 2.4 and abs(p[1]) < 0.15 and abs(p[2]) < 0.15, snapshot())
        segment('left into corner', math.pi, w=0.5)
        segment('stop after corner turn', 1)
        segment('corner straight', 5, v=0.2)
        segment('final stop', 2)
        p = truth()
        check('physical corner arrival', math.dist(p[:2], (2.12, 1.0)) < 0.20 and abs(math.remainder(p[2]-math.pi/2, 2*math.pi)) < 0.15, snapshot())
        # Conservative 170 mm footprint including measured chassis pitch; ground-truth samples only.
        obstacles = []
        for model in ET.parse('/results/corridor.sdf').findall('.//world/model'):
            if model.get('name') in ('floor', 'threshold', 'threshold_approach', 'threshold_departure'):
                continue
            x, y = map(float, model.findtext('pose').split()[:2])
            sx, sy = map(float, model.findtext('link/collision/geometry/box/size').split()[:2])
            obstacles.append((x, y, sx/2, sy/2))
        margin = min(math.hypot(max(abs(r['truth'][0]-x)-hx, 0), max(abs(r['truth'][1]-y)-hy, 0))-.170
                     for r in trace for x, y, hx, hy in obstacles)
        report['minimum_wall_obstacle_margin_m'] = margin
        check('physical sampled wall and obstacle clearance', margin > 0.02, margin)

    report['rtf'] = (sim_time()-s0)/(time.monotonic()-t0)
    check('real-time factor', 0.95 < report['rtf'] < 1.05, report['rtf'])
except Exception as exc:
    report['error'] = str(exc)
    code = 1
    print(f'FAIL {exc}', flush=True)
finally:
    for _ in range(10):
        command()
        rclpy.spin_once(node, timeout_sec=0.02)
    if 't0' in globals():
        report['rtf'] = (sim_time()-s0)/(time.monotonic()-t0)
    report['pass'] = code == 0
    report['message_counts'] = dict(counts)
    Path(f'/results/{mode}.json').write_text(json.dumps(report, indent=2)+'\n')
    Path('/results/trace.json').write_text(json.dumps(trace)+'\n')
    node.destroy_node()
    rclpy.shutdown()
raise SystemExit(code)
