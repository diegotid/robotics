"""Final gate Gazebo regression. Synthetic operator goals; ground truth judges only."""
import base64
import json
import math
import sys
import time
import experiment_support as e
import rclpy
from rclpy.serialization import serialize_message
from action_msgs.msg import GoalStatus, GoalStatusArray
from geometry_msgs.msg import Twist
from lifecycle_msgs.srv import GetState
from std_msgs.msg import String
from test_support import snapshot, truth, sim_time

case = sys.argv[1]
report = {'pass': True,'case':case,'checks':[],'segments':[]}
e.node.destroy_publisher(e.base.pub)
e.base.pub = e.node.create_publisher(Twist, '/host/cmd_vel', 1)
goals = e.node.create_publisher(GoalStatusArray, '/experiment/goal_status', 10)
injection = e.node.create_publisher(String, '/link/commands_tx', 10)
gate_output = []
sub = e.node.create_subscription(Twist, '/robot/cmd_vel_remote',
    lambda m:gate_output.append({'wall_s':time.monotonic(),'v':m.linear.x,'w':m.angular.z}),100)
number = 0
identifier = None


def wait(predicate, seconds=5):
    end = time.monotonic()+seconds
    while not predicate():
        assert time.monotonic()<end, 'Wait timeout in '+case
        e.pump(.01)


def status():
    return e.gate_statuses[-1]


def check(name, passed, **details):
    row = {'name':name,'pass':bool(passed),**details}
    report['checks'].append(row)
    print(json.dumps(row),flush=True)
    assert passed, name


def goal():
    global number, identifier
    number += 1
    identifier = number.to_bytes(16,'big')
    item = GoalStatus(status=2)
    item.goal_info.goal_id.uuid = list(identifier)
    item.goal_info.stamp.sec = 1000+number
    issued = time.monotonic()
    goals.publish(GoalStatusArray(status_list=[item]))
    wait(lambda:status()['goal_id']==identifier.hex())
    return issued


def one(v=.1):
    issued=time.monotonic()
    e.publish(v)
    e.pump(.065)
    wait(lambda:(status().get('last_input_wall_s') or 0)>=issued)


def segment(name, duration, v=0., w=0.):
    before=snapshot()
    start=sim_time()
    while sim_time()-start<duration:
        e.pump(.05,v,w)
    after=snapshot()
    report['segments'].append({'name':name,'before':before,'after':after,'duration_sim_s':sim_time()-start})
    return before,after


def drift_hold(seconds=1.):
    before=truth()
    e.pump(seconds)
    return math.dist(before[:2],truth()[:2])


def recovery():
    previous=status()['accepted']
    for i in range(4):
        one()
        check('recovery candidate '+str(i+1)+' held',status()['accepted']==previous,
              recovery=status()['recovery'])
    one()
    check('fifth candidate released',status()['accepted']>previous)


try:
    e.begin()
    wait(lambda:bool(e.gate_statuses) and not status()['clock_fault'],30)
    client=e.node.create_client(GetState,'/collision_monitor/get_state')
    wait(client.service_is_ready,45)
    end=time.monotonic()+45
    while True:
        reply=client.call_async(GetState.Request())
        wait(reply.done)
        if reply.result().current_state.id==3:break
        assert time.monotonic()<end, 'Collision monitor not active'
        e.pump(.1)
    owners={topic:[p.node_name for p in e.node.get_publishers_info_by_topic(topic)]
            for topic in ('/cmd_vel','/cmd_vel_nav','/robot/cmd_vel_remote')}
    check('exclusive safety chain ownership',owners=={'/cmd_vel':['command_watchdog'],
        '/cmd_vel_nav':['collision_monitor'],'/robot/cmd_vel_remote':['velocity_gate']},owners=owners)
    goal()
    e.pump(.5,0.)
    if case=='teleop':
        scan=e.latest['scan']
        left=scan.ranges[round((math.pi/2-scan.angle_min)/scan.angle_increment)]
        check('flat start lidar geometry',len(scan.ranges)==360 and abs(left-.6)<.04,left_wall_m=left)
        segment('real-time zero hold',20)
        a,b=segment('forward',2,.2)
        check('physical forward travel',.30<b['truth'][0]-a['truth'][0]<.45,
              displacement_m=b['truth'][0]-a['truth'][0])
        segment('stop forward',1)
        a,b=segment('reverse',2,-.2)
        check('physical reverse travel',-.45<b['truth'][0]-a['truth'][0]<-.30,
              displacement_m=b['truth'][0]-a['truth'][0])
        segment('stop reverse',1)
        a,b=segment('turn left',2,0.,.5)
        angle=math.remainder(b['truth'][2]-a['truth'][2],2*math.pi)
        check('physical turn',.8<angle<1.2,yaw_change_rad=angle)
        segment('stop turn',1)
        a,b=segment('zero hold',2)
        drift=math.dist(a['truth'][:2],b['truth'][:2])
        check('physical zero hold',drift<.002,drift_m=drift)
    elif case=='newgoal':
        segment('old goal motion',1.5,.1)
        before=truth()
        issued=goal()
        e.pump(.8)
        zero=[v for v in gate_output if v['wall_s']>=issued and v['v']==0 and v['w']==0]
        check('new goal sends zero',bool(zero),zero_latency_s=zero[0]['wall_s']-issued if zero else None)
        check('new goal needs fresh recovery',status()['stopped'] and status()['recovery']==0)
        drift=drift_hold()
        check('physical rest before new-goal recovery',drift<.002,drift_m=drift,
              braking_displacement_m=math.dist(before[:2],truth()[:2]))
        recovery()
        before=truth()
        e.pump(1.,.1)
        check('new goal physically resumes',math.dist(before[:2],truth()[:2])>.06,
              displacement_m=math.dist(before[:2],truth()[:2]))
    elif case=='interrupted':
        segment('motion before expiry',1.5,.1)
        e.pump(.65)
        check('expiry stopped gate',status()['stopped'] and status()['expiries']>=1)
        one()
        one()
        check('partial recovery count',status()['stopped'] and status()['recovery']==2)
        command=Twist();command.linear.x=.1
        injection.publish(String(data=json.dumps({'seq':status()['last_input_seq'],
            'sent_wall_s':time.monotonic(),'goal_id':identifier.hex(),
            'data':base64.b64encode(serialize_message(command)).decode()})))
        wait(lambda:status()['duplicates']>=1)
        check('duplicate interrupted recovery',status()['recovery']==0)
        e.pump(2.1)
        previous=status()['accepted']
        e.pump(.6,.1)
        drift=drift_hold()
        check('long-gap recovery remains latched physically',status()['needs_new_goal'] and
              status()['accepted']==previous and drift<.002,drift_m=drift)
        goal()
        recovery()
        before=truth();e.pump(1.,.1)
        check('explicit new goal physically rearmed',math.dist(before[:2],truth()[:2])>.06,
              displacement_m=math.dist(before[:2],truth()[:2]))
    elif case=='invalid':
        for invalid in ('nonplanar','nan','overlimit','envelope'):
            if number>1 or status()['needs_new_goal']:goal()
            e.pump(.7,.08)
            before=status()['invalid']
            if invalid=='envelope':injection.publish(String(data='[]'))
            elif invalid=='overlimit':e.publish(.31)
            else:e.publish(.08,invalid=invalid)
            wait(lambda:status()['invalid']>before)
            e.pump(.8)
            drift=drift_hold(.6)
            check('invalid '+invalid+' physically stops and latches',status()['needs_new_goal'] and
                  status()['stopped'] and drift<.002,drift_m=drift)
            goal()
        e.pump(1.,.08)
        check('valid commands rearm after explicit goal',not status()['stopped'])
    else:raise ValueError(case)
    e.pump(1.,0.)
except Exception as exc:
    report['pass']=False;report['error']=str(exc)
    print('FAIL '+str(exc),flush=True)
finally:
    report['final_truth']=truth() if 'truth' in e.latest else None
    report['gate_output']=gate_output
    e.finish(report,'gate-regression')
raise SystemExit(0 if report['pass'] else 1)
