"""Derive local phase1 configs from installed defaults; never alter installed files."""
from pathlib import Path
import hashlib
import yaml

root = Path('/opt/ros/jazzy/share')
source = root/'nav2_bringup/params/nav2_params.yaml'
nav = yaml.safe_load(source.read_text())
for block in nav.values():
    if 'ros__parameters' in block:
        block['ros__parameters']['use_sim_time'] = True

def params(name):
    return nav[name]['ros__parameters']

for name in ('bt_navigator', 'behavior_server'):
    params(name)['robot_base_frame'] = 'base_footprint'
params('amcl').update({'set_initial_pose': True, 'initial_pose': {'x': 0.0, 'y': 0.0, 'z': 0.0, 'yaw': 0.0},
                       'update_min_d': .05, 'update_min_a': .05, 'laser_max_range': 12.0})
controller = params('controller_server')
controller.update({'enable_stamped_cmd_vel': False, 'failure_tolerance': .5})
controller['progress_checker'].update({'required_movement_radius': .10, 'movement_time_allowance': 20.0})
controller['general_goal_checker'].update({'xy_goal_tolerance': .10, 'yaw_goal_tolerance': .10})
# Deterministic geometric controller; avoids the default MPPI's stochastic sampling.
controller['FollowPath'] = {
    'plugin': 'nav2_regulated_pure_pursuit_controller::RegulatedPurePursuitController',
    'desired_linear_vel': .18, 'lookahead_dist': .35, 'min_lookahead_dist': .20, 'max_lookahead_dist': .60,
    'lookahead_time': 1.5, 'rotate_to_heading_angular_vel': .5, 'transform_tolerance': .3,
    'use_velocity_scaled_lookahead_dist': True, 'min_approach_linear_velocity': .04,
    'approach_velocity_scaling_dist': .4, 'use_collision_detection': True,
    'max_allowed_time_to_collision_up_to_carrot': 1.0, 'use_regulated_linear_velocity_scaling': True,
    'use_cost_regulated_linear_velocity_scaling': True, 'cost_scaling_dist': .35,
    'cost_scaling_gain': 1.0, 'inflation_cost_scaling_factor': 4.0,
    'regulated_linear_scaling_min_radius': .5, 'regulated_linear_scaling_min_speed': .06,
    'use_rotate_to_heading': True, 'allow_reversing': False, 'rotate_to_heading_min_angle': .5,
    'max_angular_accel': .8}
for name in ('local_costmap', 'global_costmap'):
    cost = nav[name][name]['ros__parameters']
    cost.update({'use_sim_time': True, 'robot_base_frame': 'base_footprint', 'robot_radius': .17})
    cost['inflation_layer'].update({'cost_scaling_factor': 4.0, 'inflation_radius': .40})
    if name == 'local_costmap':
        cost['plugins'] = ['obstacle_layer', 'inflation_layer']
        cost['obstacle_layer'] = cost.pop('voxel_layer')
        cost['obstacle_layer']['plugin'] = 'nav2_costmap_2d::ObstacleLayer'
    cost['obstacle_layer']['scan'].update({'raytrace_max_range': 12.0, 'obstacle_max_range': 10.0})
params('planner_server')['GridBased'].update({'tolerance': .1, 'allow_unknown': False})
params('behavior_server').update({'enable_stamped_cmd_vel': False, 'max_rotational_vel': .5,
                                 'min_rotational_vel': .2, 'rotational_acc_lim': .8})
params('velocity_smoother').update({'enable_stamped_cmd_vel': False, 'max_velocity': [.2, 0., .5],
    'min_velocity': [-.2, 0., -.5], 'max_accel': [.5, 0., .8], 'max_decel': [-.5, 0., -.8],
    'velocity_timeout': .3})
monitor = params('collision_monitor')
monitor.update({'enable_stamped_cmd_vel': False, 'cmd_vel_in_topic': '/cmd_vel_smoothed',
                'cmd_vel_out_topic': '/cmd_vel_nav', 'source_timeout': .5,
                'stop_pub_timeout': 60.0, 'polygons': ['StopFront']})
monitor.pop('FootprintApproach', None)
monitor['StopFront'] = {'type': 'polygon', 'action_type': 'stop',
    'points': '[[-0.18, -0.19], [0.40, -0.19], [0.40, 0.19], [-0.18, 0.19]]',
    'min_points': 3, 'visualize': False, 'enabled': True}
# Keep all unused installed sections for provenance, but the launch starts only
# the nodes needed for NavigateToPose, localization and the local command chain.
Path('/phase1/config/nav2.yaml').write_text('# Derived from installed nav2_bringup/params/nav2_params.yaml\n# Original SHA256: '+hashlib.sha256(source.read_bytes()).hexdigest()+'\n'+yaml.safe_dump(nav, sort_keys=False))
source = root/'slam_toolbox/config/mapper_params_online_async.yaml'
slam = yaml.safe_load(source.read_text())
slam['slam_toolbox']['ros__parameters'].update({'use_sim_time': True, 'base_frame': 'base_footprint',
    'scan_topic': '/scan', 'min_laser_range': .08, 'max_laser_range': 12.0,
    'minimum_travel_distance': .10, 'minimum_travel_heading': .10,
    'minimum_time_interval': .10, 'map_update_interval': 1.0, 'enable_interactive_mode': False})
Path('/phase1/config/slam.yaml').write_text('# Derived from installed mapper_params_online_async.yaml\n# Original SHA256: '+hashlib.sha256(source.read_bytes()).hexdigest()+'\n'+yaml.safe_dump(slam, sort_keys=False))
