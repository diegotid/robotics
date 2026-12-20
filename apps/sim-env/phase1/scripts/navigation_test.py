"""NavigateToPose evaluation and a persistent-command obstacle-stop test."""
import json
import math
import os
import sys
import time
from pathlib import Path

import experiment_support as e
import rclpy
from rclpy.action import ActionClient
from nav2_msgs.action import NavigateToPose
from nav2_msgs.msg import CollisionMonitorState
from geometry_msgs.msg import PoseWithCovarianceStamped, Twist
from action_msgs.msg import GoalStatus, GoalStatusArray
from nav_msgs.msg import OccupancyGrid
from rclpy.qos import QoSProfile, DurabilityPolicy
from lifecycle_msgs.srv import GetState
from std_srvs.srv import Trigger
from test_support import snapshot, truth

mode = sys.argv[1]
profile = json.loads(Path('/results/experiment.json').read_text()) if Path('/results/experiment.json').exists() else {'name':'clean','link':False}
report = {'pass': True, 'mode': mode, 'experiment': profile}
online_slam = os.environ.get('PHASE1_ONLINE_SLAM', '0') == '1'
report['online_slam'] = online_slam
maps = []
localization = []
collision = []
subs = [e.node.create_subscription(PoseWithCovarianceStamped, '/amcl_pose', lambda m: localization.append(m), 10),
    e.node.create_subscription(CollisionMonitorState, '/collision_monitor_state',
        lambda m: collision.append({'wall_s': time.monotonic(), 'action_type': m.action_type,
                                    'polygon_name': m.polygon_name}), 10)]
map_sub = e.node.create_subscription(OccupancyGrid, '/map', lambda m: maps.append(m),
    QoSProfile(depth=1,durability=DurabilityPolicy.TRANSIENT_LOCAL))
fixture_goals = e.node.create_publisher(GoalStatusArray, '/experiment/goal_status', 10)
raw = e.node.create_publisher(Twist, '/cmd_vel_raw', 1)
action = ActionClient(e.node, NavigateToPose, '/navigate_to_pose')
handle = None


def wait_until(predicate, seconds, description):
    end = time.monotonic()+seconds
    while not predicate():
        if time.monotonic() > end:
            raise AssertionError('Timeout: '+description)
        e.pump(.05)


try:
    e.begin()
    wait_until(lambda: action.server_is_ready() and bool(maps if online_slam else localization) and ('map', 'odom') in e.base.transforms,
               45, 'Nav2 action server, AMCL pose and map->odom')
    # Discovery alone is not activation. Require every managed lifecycle node
    # active in two complete polls before submitting a goal.
    managed = ('map_server', 'amcl', 'controller_server', 'planner_server',
               'smoother_server', 'behavior_server', 'bt_navigator',
               'velocity_smoother', 'collision_monitor')
    if online_slam:
        managed = tuple(n for n in managed if n not in ('map_server','amcl'))+('slam_toolbox',)
    clients = {name: e.node.create_client(GetState, '/'+name+'/get_state') for name in managed}
    wait_until(lambda: all(c.service_is_ready() for c in clients.values()), 45, 'all lifecycle services')
    active_polls = []
    deadline = time.monotonic()+45
    while len(active_polls) < 2:
        requests = {name: client.call_async(GetState.Request()) for name, client in clients.items()}
        wait_until(lambda: all(f.done() for f in requests.values()), 5, 'lifecycle replies')
        states = {name: f.result().current_state.id for name, f in requests.items()}
        if all(state == 3 for state in states.values()):
            active_polls.append({'wall_s': time.monotonic(), 'states': states})
        else:
            active_polls.clear()
        assert time.monotonic() < deadline, 'Nav2 activation timeout: '+str(states)
        e.pump(.1)
    manager = e.node.create_client(Trigger, '/lifecycle_manager_navigation/is_active')
    wait_until(manager.service_is_ready, 20, 'lifecycle manager active service')
    deadline = time.monotonic()+45
    while True:
        ready = manager.call_async(Trigger.Request())
        wait_until(ready.done, 5, 'lifecycle manager reply')
        if ready.result().success:
            break
        assert time.monotonic()<deadline, 'Lifecycle manager never confirmed active bringup'
        e.pump(.1)
    report['manager_confirmed_active'] = True
    report['startup_active_polls'] = active_polls
    report['startup_ready_wall_s'] = time.monotonic()
    publishers = e.node.get_publishers_info_by_topic('/cmd_vel')
    report['base_command_publishers'] = [p.node_name for p in publishers]
    assert report['base_command_publishers'] == ['command_watchdog'], report['base_command_publishers']
    if profile['link']:
        report['host_scan_publishers'] = [p.node_name for p in e.node.get_publishers_info_by_topic('/scan')]
        report['host_odom_publishers'] = [p.node_name for p in e.node.get_publishers_info_by_topic('/odom')]
        report['host_tf_publishers'] = [p.node_name for p in e.node.get_publishers_info_by_topic('/tf')]
        report['watchdog_input_publishers'] = [p.node_name for p in e.node.get_publishers_info_by_topic('/cmd_vel_nav')]
        assert set(report['host_tf_publishers']) <= ({'slam_toolbox','link_host_io'} if online_slam else {'amcl','link_host_io'}) and 'link_host_io' in report['host_tf_publishers'], report['host_tf_publishers']
        assert report['watchdog_input_publishers'] == ['collision_monitor'], report['watchdog_input_publishers']
        assert report['host_scan_publishers'] == ['link_host_io'], report['host_scan_publishers']
        assert report['host_odom_publishers'] == ['link_host_io'], report['host_odom_publishers']
    if online_slam:
        report['map_publishers'] = [p.node_name for p in e.node.get_publishers_info_by_topic('/map')]
        report['active_node_names'] = e.node.get_node_names()
        assert report['map_publishers'] == ['slam_toolbox'], report['map_publishers']
        assert 'amcl' not in report['active_node_names'] and 'map_server' not in report['active_node_names']
        report['initial_map'] = {'width':maps[-1].info.width,'height':maps[-1].info.height,
            'origin':[maps[-1].info.origin.position.x,maps[-1].info.origin.position.y],
            'resolution':maps[-1].info.resolution,'known_cells':sum(v>=0 for v in maps[-1].data)}
    fixture = mode == 'obstacle' and profile.get('outage_s',0) >= 2
    report['obstacle_preposition_link_ms'] = 50 if fixture else None
    e.reset_link('fixture' if fixture else 'navigation')
    goal = NavigateToPose.Goal()
    goal.pose.header.frame_id = 'map'
    goal.pose.header.stamp = e.latest['clock'].clock
    goal.pose.pose.position.x, goal.pose.pose.position.y = 2.12, 1.0
    goal.pose.pose.orientation.z, goal.pose.pose.orientation.w = math.sin(math.pi/4), math.cos(math.pi/4)
    report['navigation_wall_start_s'] = time.monotonic()
    if online_slam:
        # A fresh online map cannot see the occluded corner at spawn. Use an
        # autonomous staging goal in the initially visible corridor; no prior
        # map, AMCL, ground-truth steering or SLAM/Nav2 retuning is introduced.
        from copy import deepcopy
        staging = deepcopy(goal)
        staging.pose.pose.position.x, staging.pose.pose.position.y = 1.6, 0.
        staging.pose.pose.orientation.z, staging.pose.pose.orientation.w = 0., 1.
        stage_start = time.monotonic()
        first = action.send_goal_async(staging)
        wait_until(first.done, 10, 'staging goal acceptance')
        handle = first.result()
        assert handle.accepted, 'Staging goal rejected'
        stage_result = handle.get_result_async()
        wait_until(stage_result.done, 90, 'staging navigation result')
        stage_end = time.monotonic()
        report['navigation_intervals'] = [{'start':stage_start,'end':stage_end,'goal':'visible-corridor'}]
        report['staging'] = {'action_status':stage_result.result().status,'truth':truth(),
            'distance_m':math.dist(truth()[:2],(1.6,0.))}
        assert stage_result.result().status == 4 and report['staging']['distance_m'] < .20, 'Staging arrival failed'
        map_count = len(maps)
        wait_until(lambda:len(maps)>map_count, 5, 'updated online map after staging')
        goal.pose.header.stamp = e.latest['clock'].clock
        report['corner_wall_start_s'] = time.monotonic()
    request = action.send_goal_async(goal)
    wait_until(request.done, 10, 'goal acceptance')
    handle = request.result()
    report['goal_accepted'] = handle.accepted
    assert handle.accepted, 'NavigateToPose goal rejected'
    result = handle.get_result_async()
    # A latched gate requires an external new goal. Observe it for a bounded
    # interval, then cancel this blocked action instead of measuring a timeout
    # as a time-to-goal. Enabled only for the step-4 comparison runner.
    observe_latch_s = float(os.environ.get('PHASE1_GATE_OBSERVE_S', '0'))
    deadline = time.monotonic()+120
    latched_since = None
    latch_truth = None
    while not result.done():
        assert time.monotonic() < deadline, 'Timeout: NavigateToPose result'
        e.pump(.05)
        status = e.gate_statuses[-1] if e.gate_statuses else {}
        latched = status.get('needs_new_goal') and status.get('active')
        if observe_latch_s and latched and time.monotonic()-report['navigation_wall_start_s'] > 2:
            if latched_since is None:
                latched_since, latch_truth = time.monotonic(), truth()
            if time.monotonic()-latched_since >= observe_latch_s:
                report['policy_latch_observation'] = {'seconds':time.monotonic()-latched_since,
                    'truth_before':latch_truth,'truth_after':truth(),
                    'displacement_m':math.dist(latch_truth[:2],truth()[:2])}
                report['cancelled_after_policy_latch'] = True
                cancellation = handle.cancel_goal_async()
                wait_until(cancellation.done, 10, 'cancel blocked goal')
                wait_until(result.done, 10, 'blocked action cancellation result')
                break
        else:
            latched_since = None
    report['action_status'] = result.result().status
    report['action_error_code'] = getattr(result.result().result, 'error_code', None)
    report['action_error_message'] = getattr(result.result().result, 'error_msg', None)
    report['navigation_wall_end_s'] = time.monotonic()
    if online_slam:
        report['navigation_intervals'].append({'start':report['corner_wall_start_s'],
            'end':report['navigation_wall_end_s'],'goal':'corner'})
    e.pump(2)
    if profile.get('freshness_release'):
        phase = next((p for p in reversed(e.link_states) if p['phase']=='navigation'), None)
        if phase:
            e.pump(max(0., phase['wall_s']+10+profile['outage_s']+3-time.monotonic()))
    end = snapshot()
    report['arrival'] = end
    p = end['truth']
    report['goal_distance_m'] = math.dist(p[:2], (2.12, 1.0))
    report['goal_heading_error_rad'] = math.remainder(p[2]-math.pi/2, 2*math.pi)
    print('ARRIVAL '+json.dumps({k:report[k] for k in ('action_status', 'arrival', 'goal_distance_m', 'goal_heading_error_rad')}), flush=True)
    assert report['action_status'] == GoalStatus.STATUS_SUCCEEDED, 'NavigateToPose did not succeed'
    assert report['goal_distance_m'] < .20 and abs(report['goal_heading_error_rad']) < .15, 'Physical arrival failed'
    if mode == 'obstacle':
        # Same static obstacle at (2.1, 2.0), south face y=1.825. Continually
        # request forward velocity upstream of the smoother and collision monitor.
        # This distinguishes a proximity stop from goal completion or watchdog loss.
        if profile.get('gate', 'off') != 'off':
            # Explicit new synthetic approach goal, after the Nav2 positioning goal
            # completed. It authorizes only this persistent-command stop fixture.
            item = GoalStatus(status=2)
            item.goal_info.goal_id.uuid = [255]*16
            item.goal_info.stamp.sec = 2000000000
            fixture_goals.publish(GoalStatusArray(status_list=[item]))
            e.pump(.3)
        e.reset_link('obstacle')
        report['obstacle_wall_start_s'] = time.monotonic()
        before = truth()
        index = len(e.trace)
        stop_index = len(collision)
        # Preserve ten seconds of opportunity to approach even when the link
        # holds commands for five seconds; the obstacle and gate are unchanged.
        approach_seconds = 10+profile.get('outage_s',0)
        report['obstacle_command_window_s'] = approach_seconds
        finish_wall = time.monotonic()+approach_seconds
        next_pub = time.monotonic()
        while time.monotonic() < finish_wall:
            if time.monotonic() >= next_pub:
                msg = Twist()
                msg.linear.x = .10
                raw.publish(msg)
                next_pub += .05
            e.pump(.005)
        p = truth()
        recent = [r for r in e.trace[index:] if r['wall_s'] > time.monotonic()-1.0]
        drift = max(math.dist(p[:2], r['truth'][:2]) for r in recent)
        monitor_events = collision[stop_index:]
        report['obstacle'] = {'before': before, 'stopped_truth': p,
            'center_to_south_face_m': 1.825-p[1],
            'conservative_body_clearance_m': 1.825-p[1]-.17,
            'final_one_second_drift_m': drift, 'collision_states': monitor_events,
            'watchdog_expired_at_stop': e.statuses[-1]['expired']}
        print('OBSTACLE '+json.dumps(report['obstacle']), flush=True)
        assert math.dist(before[:2], p[:2]) > .1, 'No approach motion'
        assert monitor_events and any(v['action_type'] == 1 for v in monitor_events), 'No collision-monitor STOP state'
        assert .05 < report['obstacle']['conservative_body_clearance_m'] < .4, 'Unsafe or unexplained obstacle stop distance'
        assert drift < .002 and not e.statuses[-1]['expired'], 'Did not hold still under continued valid commands'
        report['obstacle_wall_end_s'] = time.monotonic()
        raw.publish(Twist())
        e.pump(1)
except Exception as exc:
    report['pass'] = False
    report['error'] = str(exc)
    print('FAIL '+str(exc), flush=True)
    if handle is not None:
        handle.cancel_goal_async()
    if mode == 'navigate' and (profile.get('outage_s',0) >= 5 or profile.get('freshness_release')) and 'navigation_wall_start_s' in report:
        # Observe the entire held outage even if Nav2 aborts before it ends.
        # Explicit zero still travels through the same replay boundary.
        raw.publish(Twist())
        before_failure_observation = truth()
        phase = next((p for p in reversed(e.link_states) if p['phase']=='navigation'), None)
        until = phase['wall_s']+10+profile['outage_s']+3 if phase else time.monotonic()
        e.pump(max(0, until-time.monotonic()))
        report['failure_observation_end_wall_s'] = time.monotonic()
        report['failure_observation_displacement_m'] = math.dist(before_failure_observation[:2],truth()[:2])
finally:
    if 'navigation_wall_start_s' in report and 'navigation_wall_end_s' not in report:
        report['navigation_wall_end_s'] = time.monotonic()
    if 'truth' in e.latest:
        report['final_truth'] = truth()
        report.setdefault('goal_distance_m', math.dist(truth()[:2], (2.12,1.0)))
    if online_slam and maps:
        report['final_map'] = {'messages':len(maps),'width':maps[-1].info.width,'height':maps[-1].info.height,
            'known_cells':sum(v>=0 for v in maps[-1].data)}
    raw.publish(Twist())
    e.finish(report, mode)
raise SystemExit(0 if report['pass'] else 1)
