"""Narrow rigid-contact fixture. Odometry commands; independent physical judging."""
import json
import math
import sys
import time
from pathlib import Path
import experiment_support as e
import rclpy
from test_support import truth, snapshot, sim_time
from rclpy.action import ActionClient
from nav2_msgs.action import NavigateToPose, ComputePathToPose
from nav2_msgs.msg import CollisionMonitorState, Costmap
from nav_msgs.msg import Path as NavPath
from lifecycle_msgs.srv import GetState
from std_srvs.srv import Trigger
from geometry_msgs.msg import PoseWithCovarianceStamped, Twist

mode=sys.argv[1]
world=json.loads(Path('/results/narrow-world.json').read_text())
report={'pass':True,'mode':mode,'world':world,'segments':[],'checks':[]}
nav=mode in ('narrow-nav','narrow-plan','narrow-undock')
if nav:
    e.node.destroy_publisher(e.base.pub)
    e.base.pub=e.node.create_publisher(Twist,'/cmd_vel_raw',1)
paths=[]
command_requests=[]
localization=[]
collision=[]
costmaps={}

def costmap(name,msg):
    costmaps[name]=msg

subs=[e.node.create_subscription(PoseWithCovarianceStamped,'/amcl_pose',localization.append,10),
      e.node.create_subscription(CollisionMonitorState,'/collision_monitor_state',
        lambda m:collision.append({'wall_s':time.monotonic(),'action':m.action_type,'polygon':m.polygon_name}),10)]
for name in ('global_costmap','local_costmap'):
    subs.append(e.node.create_subscription(Costmap,'/'+name+'/costmap_raw',lambda m,n=name:costmap(n,m),1))
subs.append(e.node.create_subscription(NavPath,'/plan',lambda m:paths.append({'wall_s':time.monotonic(),
    'poses':[[p.pose.position.x,p.pose.position.y] for p in m.poses],
    'amcl':[localization[-1].pose.pose.position.x,localization[-1].pose.pose.position.y] if localization else None}),1))
subs.append(e.node.create_subscription(Twist,'/cmd_vel_raw',lambda m:command_requests.append({'wall_s':time.monotonic(),'v':m.linear.x,'w':m.angular.z}),10))
handle=None


def wait(predicate,seconds,description):
    deadline=time.monotonic()+seconds
    while not predicate():
        assert time.monotonic()<deadline, 'Timeout: '+description
        e.pump(.02)


def check(name,passed,**details):
    row={'name':name,'pass':bool(passed),**details}
    report['checks'].append(row)
    print(json.dumps(row),flush=True)
    assert passed,name


def timed(name,seconds,v=0.,w=0.):
    before=snapshot(); start=sim_time(); deadline=time.monotonic()+seconds*2+10
    index=len(e.trace)
    while sim_time()-start<seconds:
        assert time.monotonic()<deadline, 'Motion clock stalled'
        e.pump(.05,v,w)
    report['segments'].append({'name':name,'before':before,'after':snapshot(),
        'start_index':index,'end_index':len(e.trace),'duration_sim_s':sim_time()-start})


def exit_dock():
    # Fixed schedule from the arbitrary world, with odometry heading correction.
    # No physical pose is used by this command source.
    index=len(e.trace); start=sim_time()
    while sim_time()-start<10.7:
        q=e.latest['odom'].pose.pose.orientation
        angle=math.atan2(2*(q.w*q.z+q.x*q.y),1-2*(q.y*q.y+q.z*q.z))
        e.pump(.05,-.08,max(-.1,min(.1,-angle)))
    timed('reverse_settle',1)
    end=len(e.trace)
    report['dock_reverse_indices']=[index,end]
    check('reverse reaches turn area',-.99<truth()[0]<-.70 and abs(truth()[1])<.03,truth=truth())
    index=len(e.trace)
    timed('turn',math.pi/.5,0.,.25)
    timed('turn_settle',1)
    report['dock_turn_indices']=[index,len(e.trace)]
    check('turn outside bay',abs(math.remainder(truth()[2]-math.pi/2,2*math.pi))<.15,truth=truth())


def record_pose():
    if e.trace and 'truth' in e.latest:
        t=next(t for t in e.latest['truth'].transforms if t.child_frame_id=='quillo').transform
        q=t.rotation
        e.trace[-1]['quaternion']=[q.x,q.y,q.z,q.w]
        e.trace[-1]['z']=t.translation.z


e.base.observers.append(record_pose)


def bounds(row):
    # Exact support functions of all projected rigid collision primitives.
    x,y,z,w=row['quaternion']
    rot=((1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)),
         (2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)))
    radius=world['support_radius']
    shapes=[((0,0,.12),.125,.06,2),((0,.135,.05),.05,.01,1),
            ((0,-.135,.05),.05,.01,1),((0,0,.31),.06,.09,2),
            ((.09,0,.21),.025,.01,2)]
    limits=[]
    for axis,r in enumerate(rot):
        projections=[]
        for center,rad,half,along in shapes:
            middle=sum(a*b for a,b in zip(r,center))
            extent=half*abs(r[along])+rad*math.sqrt(max(0,1-r[along]**2))
            projections.extend((middle-extent,middle+extent))
        for sx in (-.09,.09):
            middle=r[0]*sx+r[2]*(radius+.005)
            projections.extend((middle-radius,middle+radius))
        limits.append((row['truth'][axis]+min(projections),row['truth'][axis]+max(projections)))
    return limits


def clearance(indices):
    rows=e.trace[indices[0]:indices[1]]
    boxes=[(r,bounds(r)) for r in rows]
    result={'sampled_projected_aabb_wall_margin_m':min(
        math.hypot(max(b[0]-p[0][1],0,p[0][0]-b[2]),
                   max(b[1]-p[1][1],0,p[1][0]-b[3]))
        for _,p in boxes for b in world['walls'])}
    bay=[(r,p) for r,p in boxes if p[0][0]>=world['bay']['exit_x']]
    if bay:
        result['bay_left_m']=min(world['bay']['half_width']-p[1][1] for _,p in bay)
        result['bay_right_m']=min(world['bay']['half_width']+p[1][0] for _,p in bay)
    turn=[p for r,p in boxes if -.99<r['truth'][0]<-.70]
    if turn:
        result['turn_left_m']=min(p[0][0]-world['turn']['left_x'] for p in turn)
        result['turn_right_m']=min(world['turn']['right_x']-p[0][1] for p in turn)
    return result


def pose_goal(cls):
    goal=cls.Goal()
    pose=goal.goal if cls==ComputePathToPose else goal.pose
    pose.header.frame_id='map';pose.header.stamp=e.latest['clock'].clock
    pose.pose.position.x,pose.pose.position.y=world['goal'][:2]
    pose.pose.orientation.z=math.sin(world['goal'][2]/2)
    pose.pose.orientation.w=math.cos(world['goal'][2]/2)
    return goal


try:
    e.begin()
    if nav:
        action=ActionClient(e.node,NavigateToPose,'/navigate_to_pose')
        planner=ActionClient(e.node,ComputePathToPose,'/compute_path_to_pose')
        managed=('map_server','amcl','controller_server','planner_server','smoother_server',
                 'behavior_server','bt_navigator','velocity_smoother','collision_monitor')
        clients={n:e.node.create_client(GetState,'/'+n+'/get_state') for n in managed}
        wait(lambda:all(c.service_is_ready() for c in clients.values()) and localization and action.server_is_ready() and planner.server_is_ready(),60,'Nav2 discovery and AMCL')
        polls=[]; deadline=time.monotonic()+45
        while len(polls)<2:
            requests={n:c.call_async(GetState.Request()) for n,c in clients.items()}
            wait(lambda:all(f.done() for f in requests.values()),5,'lifecycle replies')
            states={n:f.result().current_state.id for n,f in requests.items()}
            if all(v==3 for v in states.values()):polls.append(states)
            else:polls.clear()
            assert time.monotonic()<deadline,'Activation timeout'
            e.pump(.1)
        manager=e.node.create_client(Trigger,'/lifecycle_manager_navigation/is_active')
        wait(manager.service_is_ready,20,'lifecycle manager')
        reply=manager.call_async(Trigger.Request());wait(reply.done,10,'manager reply')
        check('lifecycle manager active',reply.result().success,states=polls)
        report['owners']={t:[p.node_name for p in e.node.get_publishers_info_by_topic(t)] for t in ('/cmd_vel','/cmd_vel_nav','/cmd_vel_raw')}
        check('watchdog and collision ownership',report['owners']['/cmd_vel']==['command_watchdog'] and report['owners']['/cmd_vel_nav']==['collision_monitor'],owners=report['owners'])
        request=planner.send_goal_async(pose_goal(ComputePathToPose))
        wait(request.done,10,'dock plan acceptance')
        plan_handle=request.result(); assert plan_handle.accepted,'Dock plan rejected'
        result=plan_handle.get_result_async();wait(result.done,20,'dock plan result')
        for name,m in costmaps.items():
            Path('/results/'+name+'.json').write_text(json.dumps({'resolution':m.metadata.resolution,
                'size_x':m.metadata.size_x,'size_y':m.metadata.size_y,
                'origin':[m.metadata.origin.position.x,m.metadata.origin.position.y], 'data':list(m.data)}))
        report['dock_plan']={'status':result.result().status,'poses':len(result.result().result.path.poses),
                             'error_code':getattr(result.result().result,'error_code',None)}
        print('DOCK_PLAN '+json.dumps(report['dock_plan']),flush=True)
    if nav and mode!='narrow-plan':
        report['fixture_wall_start_s']=time.monotonic()
    if mode=='narrow-plan':
        check('dock plan available',report['dock_plan']['status']==4 and report['dock_plan']['poses']>0,plan=report['dock_plan'])
    elif mode=='narrow-edge':
        timed('edge_approach_and_cross',16.,.08)
        timed('edge_settle',2.)
        report['edge_final_truth']=truth()
        report['edge_progress_m']=truth()[1]-world['spawn'][1]
        check('rear support clears first edge',truth()[1]>world['edges'][0][0]+.20 and abs(truth()[0]-world['spawn'][0])<.15,truth=truth())
    else:
        exit_dock()
        report['reverse_clearance']=clearance(report['dock_reverse_indices'])
        report['turn_clearance']=clearance(report['dock_turn_indices'])
        check('dock exit wall clearance',report['reverse_clearance']['sampled_projected_aabb_wall_margin_m']>0 and report['turn_clearance']['sampled_projected_aabb_wall_margin_m']>0,
              reverse=report['reverse_clearance'],turn=report['turn_clearance'])
        if nav and mode!='narrow-undock':
            goal=pose_goal(NavigateToPose)
            report['navigation_wall_start_s']=time.monotonic()
            request=action.send_goal_async(goal);wait(request.done,10,'goal acceptance')
            handle=request.result();check('goal accepted',handle.accepted)
            result=handle.get_result_async();wait(result.done,150,'navigation result')
            report['navigation_wall_end_s']=time.monotonic()
            report['action_status']=result.result().status
            report['action_error_code']=getattr(result.result().result,'error_code',None)
            e.pump(2)
            report['goal_distance_m']=math.dist(truth()[:2],world['goal'][:2])
            report['goal_heading_error_rad']=math.remainder(truth()[2]-world['goal'][2],2*math.pi)
            check('physical Nav2 arrival',report['action_status']==4 and report['goal_distance_m']<.2 and abs(report['goal_heading_error_rad'])<.15,
                  status=report['action_status'],distance=report['goal_distance_m'],heading=report['goal_heading_error_rad'],truth=truth())
            report['route_clearance']=clearance([0,len(e.trace)])
            check('route wall clearance',report['route_clearance']['sampled_projected_aabb_wall_margin_m']>0,clearance=report['route_clearance'])
            report['passages']=[]
            for section in world['sections']:
                rows=[r for r in e.trace if section['y0']+.17<r['truth'][1]<section['y1']-.17]
                box=[bounds(r) for r in rows]
                half=section['width']/2
                left=min((p[0][0]-(world['goal'][0]-half) for p in box),default=None)
                right=min((world['goal'][0]+half-p[0][1] for p in box),default=None)
                report['passages'].append({'index':section['index'],'samples':len(rows),'left_m':left,'right_m':right})
            check('every passage traversed',all(r['samples'] and min(r['left_m'],r['right_m'])>0 for r in report['passages']),passages=report['passages'])
except Exception as exc:
    report['pass']=False;report['error']=str(exc)
    print('FAIL '+str(exc),flush=True)
    if handle is not None:handle.cancel_goal_async()
finally:
    if 'navigation_wall_start_s' in report:report.setdefault('navigation_wall_end_s',time.monotonic())
    if 'truth' in e.latest:report['final_truth']=truth()
    report['collision_states']=collision
    Path('/results/plans.json').write_text(json.dumps(paths)+'\n')
    Path('/results/requested-commands.json').write_text(json.dumps(command_requests)+'\n')
    if e.trace:
        report['maximum_route_y_m']=max(r['truth'][1] for r in e.trace)
        report['edge_centres_passed']=[report['maximum_route_y_m']>edge[0]+.20 for edge in world['edges']]
        report['all_trace_clearance']=clearance([0,len(e.trace)])
        report['output_nonzero_samples']=sum(abs(v['v'])>.005 or abs(v['w'])>.02 for v in e.output)
        report['last_commands']=e.output[-30:]
    for name,m in costmaps.items():
        Path('/results/'+name+'-final.json').write_text(json.dumps({'resolution':m.metadata.resolution,
            'size_x':m.metadata.size_x,'size_y':m.metadata.size_y,
            'origin':[m.metadata.origin.position.x,m.metadata.origin.position.y],'data':list(m.data)}))
    if 'scan' in e.latest:
        m=e.latest['scan']
        report['last_scan']={'angle_min':m.angle_min,'angle_increment':m.angle_increment,'ranges':list(m.ranges)}
    if 'fixture_wall_start_s' in report:report['fixture_wall_end_s']=time.monotonic()
    e.finish(report,'narrow')
raise SystemExit(0 if report['pass'] else 1)
