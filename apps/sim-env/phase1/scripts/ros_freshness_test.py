"""Scripted ROS checks through the unchanged replay; no Gazebo or Nav2 launched."""
import base64
import json
from pathlib import Path
import signal
import subprocess
import time
import rclpy
from rclpy.serialization import serialize_message
from action_msgs.msg import GoalStatus, GoalStatusArray
from geometry_msgs.msg import Twist
from std_msgs.msg import String, Float64

rclpy.init()
node = rclpy.create_node('scripted_freshness_source')
tx = node.create_publisher(String, '/link/commands_tx', 10)
goals = node.create_publisher(GoalStatusArray, '/navigate_to_pose/_action/status', 10)
clock = node.create_publisher(Float64, '/experiment/clock_offset', 10)
offset = 0.
node.create_timer(.02, lambda: clock.publish(Float64(data=offset)))
statuses, outputs, checks = [], [], []
node.create_subscription(String, '/velocity_gate/status', lambda m: statuses.append(json.loads(m.data)), 100)
node.create_subscription(Twist, '/robot/cmd_vel_remote', lambda m: outputs.append((time.monotonic(),m.linear.x)), 100)
seq = 0
goal_number = 0
current_goal = None


def pump(seconds):
    end = time.monotonic()+seconds
    while time.monotonic() < end:
        rclpy.spin_once(node, timeout_sec=.005)


def check(name, passed, detail=None):
    row = dict(name=name, passed=bool(passed), detail=detail)
    checks.append(row)
    print(json.dumps(row), flush=True)
    assert passed, name


def goal(status=2, new=True):
    global goal_number, current_goal
    if new:
        goal_number += 1
        current_goal = goal_number.to_bytes(16, 'big')
    item = GoalStatus(status=status)
    item.goal_info.goal_id.uuid = list(current_goal)
    item.goal_info.stamp.sec = goal_number
    for _ in range(3):
        goals.publish(GoalStatusArray(status_list=[item]))
        pump(.05)


def send(age=0., number=None):
    global seq
    seq += 1
    command = Twist()
    command.linear.x = .1
    source_wall = time.monotonic()
    tx.publish(String(data=json.dumps(dict(seq=seq if number is None else number,
        sent_wall_s=time.monotonic()+offset-age, goal_id=current_goal.hex(),
        data=base64.b64encode(serialize_message(command)).decode()))))
    pump(.065)
    deadline = time.monotonic()+2
    while not statuses or (statuses[-1].get('last_input_wall_s') or 0) < source_wall:
        assert time.monotonic() < deadline, 'Receipt acknowledgement timeout'
        pump(.01)


def recover():
    for _ in range(5):
        send()


processes = []
try:
    replay_log = Path('/results/ros-replay.log').open('w')
    replay = subprocess.Popen(['python3','/opt/replay/link_replay.py','--in-topic','/link/commands_tx',
        '--out-topic','/link/commands_rx','--type','std_msgs/msg/String','--delay-ms','5','--depth','1000'],
        stdout=replay_log,stderr=subprocess.STDOUT)
    processes.append(replay)
    for option in ('B', 'A'):
        gate_log = Path('/results/ros-gate-'+option+'.log').open('w')
        gate = subprocess.Popen(['python3','/phase1/scripts/velocity_gate.py','--ros-args','-p','resume_policy:='+option],
            stdout=gate_log,stderr=subprocess.STDOUT)
        processes.append(gate)
        statuses.clear()
        pump(1.5)
        check(option+' discovery', bool(statuses))
        goal()
        recover()
        check(option+' fresh pass through String replay', statuses[-1]['accepted'] >= 1)
        goal()
        check(option+' new goal zeroes old motion', statuses[-1]['stopped'] and outputs[-1][1] == 0.)
        recover()
        previous = statuses[-1]['accepted']
        send(age=.30)
        check(option+' stale rejected', statuses[-1]['stale'] == 1 and statuses[-1]['accepted'] == previous)
        send(number=seq-2)
        check(option+' out of order rejected', statuses[-1]['out_of_order'] == 1)
        # Last accepted sequence was from the fifth recovery command.
        send(number=seq-2)
        check(option+' duplicate rejected', statuses[-1]['duplicates'] == 1)
        tx.publish(String(data='[]'))
        pump(.1)
        check(option+' malformed envelope stops', statuses[-1]['invalid'] == 1 and statuses[-1]['needs_new_goal'])
        goal()
        recover()
        bad = Twist()
        bad.linear.y = .1
        seq += 1
        tx.publish(String(data=json.dumps(dict(seq=seq, sent_wall_s=time.monotonic(),
            goal_id=current_goal.hex(),data=base64.b64encode(serialize_message(bad)).decode()))))
        pump(.1)
        check(option+' invalid velocity stops', statuses[-1]['invalid'] == 2 and statuses[-1]['needs_new_goal'])
        for gap in (.3, 1., 1.9, 2.1):
            goal()
            recover()
            # send() already pumped .065 s since source publication.
            pump(max(0.,gap-.065))
            previous = statuses[-1]['accepted']
            for i in range(4):
                send()
                check(f'{option} gap {gap} recovery {i+1}/5 held', statuses[-1]['accepted'] == previous)
            send()
            expected = option == 'B' and gap <= 2.
            check(f'{option} gap {gap} resume', (statuses[-1]['accepted'] > previous) == expected,
                  dict(expected=expected, status=statuses[-1]))
        goal()
        recover()
        pump(.3)
        send()  # first recovery candidate
        send(number=seq)  # duplicate interrupts recovery
        pump(2.1)
        previous = statuses[-1]['accepted']
        recover()
        check(option+' interrupted recovery long gap stays latched',
              statuses[-1]['needs_new_goal'] and statuses[-1]['accepted'] == previous)
        goal()
        recover()
        goal(status=6,new=False)
        previous = statuses[-1]['accepted']
        recover()
        check(option+' aborted goal held', statuses[-1]['accepted'] == previous)
        goal()
        recover()
        check(option+' new goal rearmed', statuses[-1]['accepted'] > previous)
        # Boundary is inclusive, according to the policy text (fault above 50ms).
        for value in (-.05, .05, -.1, .1):
            offset = 0.
            pump(.1)
            goal()
            recover()
            offset = value
            pump(.1)
            previous = statuses[-1]['accepted']
            send()
            fault = abs(value) > .05
            check(f'{option} offset {value}', statuses[-1]['clock_fault'] == fault and
                  ((statuses[-1]['accepted'] == previous) if fault else (statuses[-1]['accepted'] > previous)),
                  statuses[-1])
        offset = 0.
        gate.send_signal(signal.SIGINT)
        gate.wait(timeout=5)
        processes.remove(gate)
        gate_log.close()
        # Preserve event records for each policy, rather than overwriting them.
        Path('/results/gate-events.jsonl').rename('/results/ros-gate-events-'+option+'.jsonl')
        pump(.3)
finally:
    for process in processes:
        process.send_signal(signal.SIGINT)
        process.wait(timeout=5)
    Path('/results/ros-checks.json').write_text(json.dumps(checks,indent=2)+'\n')
    node.destroy_node()
    rclpy.try_shutdown()
