"""Noncomposed Nav2 nodes make command ownership and per-process CPU explicit."""
import json
import os
from pathlib import Path
from launch import LaunchDescription
from launch_ros.actions import Node


def generate_launch_description():
    params = '/results/nav2.yaml' if os.environ.get('PHASE1_WORLD') == 'narrow' else '/phase1/config/nav2.yaml'
    profile = json.loads(Path('/results/experiment.json').read_text())
    linked = profile['link']
    nodes = []
    specs = [
        ('nav2_map_server', 'map_server', []), ('nav2_amcl', 'amcl', []),
        ('nav2_controller', 'controller_server', [('cmd_vel', '/cmd_vel_raw')]),
        ('nav2_planner', 'planner_server', []), ('nav2_smoother', 'smoother_server', []),
        ('nav2_behaviors', 'behavior_server', [('cmd_vel', '/cmd_vel_raw')]),
        ('nav2_bt_navigator', 'bt_navigator', []),
        ('nav2_velocity_smoother', 'velocity_smoother', [('cmd_vel', '/cmd_vel_raw'), ('cmd_vel_smoothed', '/cmd_vel_smoothed')]),
        ('nav2_collision_monitor', 'collision_monitor', [])]
    if os.environ.get('PHASE1_ONLINE_SLAM', '0') == '1':
        # Online SLAM owns /map and map->odom; no AMCL or static map server.
        specs = [s for s in specs if s[1] not in ('map_server', 'amcl')]
    for package, executable, remaps in specs:
        if linked and executable == 'velocity_smoother':
            remaps = [('cmd_vel', '/cmd_vel_raw'), ('cmd_vel_smoothed', '/host/cmd_vel')]
        extra = [{'yaml_filename': '/results/map.yaml' if os.environ.get('PHASE1_WORLD') == 'narrow' else '/map/map.yaml'}] if executable == 'map_server' else []
        if linked and executable == 'collision_monitor':
            nodes.append(Node(package=package, executable=executable, name=executable,
                parameters=[{'use_sim_time':True, **json.loads(Path('/results/robot-monitor.json').read_text())}],
                remappings=[('/tf','/robot/tf'),('/tf_static','/robot/tf_static')], output='screen'))
        else:
            nodes.append(Node(package=package, executable=executable, name=executable,
                parameters=[params, {'use_sim_time': True}]+extra, remappings=remaps, output='screen'))
    nodes.append(Node(package='nav2_lifecycle_manager', executable='lifecycle_manager',
        name='lifecycle_manager_navigation', parameters=[{'use_sim_time': True, 'autostart': True,
            'node_names': [x[1] for x in specs]}], output='screen'))
    return LaunchDescription(nodes)
