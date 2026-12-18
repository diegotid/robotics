"""Noncomposed Nav2 nodes make command ownership and per-process CPU explicit."""
from launch import LaunchDescription
from launch_ros.actions import Node


def generate_launch_description():
    params = '/phase1/config/nav2.yaml'
    nodes = []
    specs = [
        ('nav2_map_server', 'map_server', []), ('nav2_amcl', 'amcl', []),
        ('nav2_controller', 'controller_server', [('cmd_vel', '/cmd_vel_raw')]),
        ('nav2_planner', 'planner_server', []), ('nav2_smoother', 'smoother_server', []),
        ('nav2_behaviors', 'behavior_server', [('cmd_vel', '/cmd_vel_raw')]),
        ('nav2_bt_navigator', 'bt_navigator', []),
        ('nav2_velocity_smoother', 'velocity_smoother', [('cmd_vel', '/cmd_vel_raw'), ('cmd_vel_smoothed', '/cmd_vel_smoothed')]),
        ('nav2_collision_monitor', 'collision_monitor', [])]
    for package, executable, remaps in specs:
        extra = [{'yaml_filename': '/map/map.yaml'}] if executable == 'map_server' else []
        nodes.append(Node(package=package, executable=executable, name=executable,
            parameters=[params, {'use_sim_time': True}]+extra, remappings=remaps, output='screen'))
    nodes.append(Node(package='nav2_lifecycle_manager', executable='lifecycle_manager',
        name='lifecycle_manager_navigation', parameters=[{'use_sim_time': True, 'autostart': True,
            'node_names': [x[1] for x in specs]}], output='screen'))
    return LaunchDescription(nodes)
