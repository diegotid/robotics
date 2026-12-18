"""Ground-truth command-loss, short/long gap and invalid-command tests."""
import experiment_support as e
import math
import time
from test_support import truth, snapshot

report = {'checks': [], 'cases': [], 'pass': True}


def check(name, passed, detail):
    report['checks'].append({'name': name, 'pass': bool(passed), 'detail': detail})
    print(('PASS ' if passed else 'FAIL ')+name+': '+str(detail), flush=True)
    if not passed:
        raise AssertionError(name)


def loss_case(name, direction, gap):
    before = truth()
    e.pump(.8, direction*.15)
    check(name+' follows commands', math.dist(before[:2], truth()[:2]) > .07, snapshot())
    last_pub = e.last_input_wall
    loss_pose = truth()
    index = len(e.trace)
    e.pump(gap)
    events = [s for s in e.statuses if s['wall_s'] >= last_pub and s['expired']]
    row = {'name': name, 'requested_gap_s': gap, 'last_publish_wall_s': last_pub,
           'loss_pose': loss_pose, 'gap_end_pose': truth()}
    if gap < .5:
        check(name+' no watchdog expiry', not events, events)
        check(name+' continues across short gap', math.dist(loss_pose[:2], truth()[:2]) > .02, snapshot())
        e.pump(.5, direction*.15)
        e.pump(.7, 0.)
    else:
        check(name+' watchdog expires', bool(events), events[:1])
        expired = events[0]
        # A physical stop is <5 mm/s over a 0.20 s ground-truth interval,
        # sustained for the remainder of the gap (not inferred from /odom).
        samples = e.trace[index:]
        stable = None
        for i, a in enumerate(samples):
            if a['wall_s'] < expired['wall_s']:
                continue
            later = [b for b in samples[i+1:] if .20 <= b['truth_stamp_s']-a['truth_stamp_s'] <= .26]
            if later and all(math.dist(a['truth'][:2], b['truth'][:2])/(b['truth_stamp_s']-a['truth_stamp_s']) < .005 for b in later):
                if all(math.dist(a['truth'][:2], b['truth'][:2]) < .002 for b in samples[i:]):
                    stable = a
                    break
        check(name+' physical stop detected', stable is not None, stable)
        row.update({'watchdog_zero_after_last_valid_s': expired['wall_s']-expired['last_valid_wall_s'],
                    'watchdog_zero_after_last_publish_s': expired['wall_s']-last_pub,
                    'physical_stop_after_last_publish_s': stable['wall_s']-last_pub,
                    'physical_stop_distance_m': math.dist(loss_pose[:2], stable['truth'][:2]),
                    'distance_hypothesis_m': .15*.5+.15*.15/(2*.5), 'stop_pose': stable['truth']})
        check(name+' expiry bound', .5 <= row['watchdog_zero_after_last_valid_s'] <= .57, row)
        check(name+' braking bound', .5 <= row['physical_stop_after_last_publish_s'] < 1.15 and .07 < row['physical_stop_distance_m'] < .14, row)
        hold = truth()
        e.pump(1)
        check(name+' remains stopped without input', math.dist(hold[:2], truth()[:2]) < .002, snapshot())
        # Invalid commands must not re-arm or refresh the expiry clock.
        for invalid in ('nan', 'nonplanar'):
            e.pump(.25, .15, invalid=invalid)
        e.pump(.25, .31)
        e.pump(.3)
        check(name+' invalid commands do not resume', math.dist(hold[:2], truth()[:2]) < .002 and e.statuses[-1]['expired'], e.statuses[-1])
        e.pump(.65, -direction*.15)
        check(name+' resumes on fresh valid commands', math.dist(hold[:2], truth()[:2]) > .05, snapshot())
        e.pump(.7, 0.)
    report['cases'].append(row)


try:
    e.begin()
    hold = truth()
    e.pump(.6)
    check('startup stays stopped', math.dist(hold[:2], truth()[:2]) < .002, snapshot())
    loss_case('short gap', 1, .25)
    loss_case('long gap', -1, 1.6)
    loss_case('command source ends', 1, 2.)
except Exception as exc:
    report['pass'] = False
    report['error'] = str(exc)
    print('FAIL '+str(exc), flush=True)
finally:
    e.finish(report, 'watchdog')
raise SystemExit(0 if report['pass'] else 1)
