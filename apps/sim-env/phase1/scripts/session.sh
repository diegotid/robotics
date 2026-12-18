#!/usr/bin/env bash
set -euo pipefail
export ROS_LOG_DIR=/results/ros-log
export GZ_PARTITION=phase1
export LIBGL_ALWAYS_SOFTWARE=1 EGL_PLATFORM=surfaceless
pids=()
cleanup() { for pid in "${pids[@]}"; do kill "$pid" 2>/dev/null || true; done; sleep 0.2; for pid in "${pids[@]}"; do kill -KILL "$pid" 2>/dev/null || true; done; wait || true; }
trap cleanup EXIT INT TERM
xacro /phase1/urdf/base.urdf.xacro > /results/base.urdf
check_urdf /results/base.urdf | tee /results/urdf-check.log
gz sdf -p /results/base.urdf > /results/base.sdf
python3 /phase1/scripts/validate_model.py
[[ "$1" == model ]] && exit 0
python3 /phase1/worlds/make_world.py
gz sdf -k /results/corridor.sdf | tee /results/world-check.log
gz sim -s -r --headless-rendering /results/corridor.sdf > /results/gazebo.log 2>&1 & pids+=("$!")
if [[ "$1" == world ]]; then
  timeout 30 gz topic -e -t /world/corridor/stats -n 2 > /results/world-stats.txt
  timeout 30 gz topic -e -t /scan -n 1 > /results/world-scan.txt
  echo 'PASS world server stats and lidar received'
  exit 0
fi
ZENOH_CONFIG_OVERRIDE='listen/endpoints=["tcp/127.0.0.1:7447"]' ros2 run rmw_zenoh_cpp rmw_zenohd > /results/router.log 2>&1 & pids+=("$!")
ros2 run ros_gz_bridge parameter_bridge --ros-args -p config_file:=/phase1/config/bridge.yaml > /results/bridge.log 2>&1 & pids+=("$!")
ros2 run robot_state_publisher robot_state_publisher /results/base.urdf --ros-args -p use_sim_time:=true > /results/state-publisher.log 2>&1 & pids+=("$!")
case "$1" in
  test) python3 /phase1/scripts/teleop_test.py ;;
  yaw|route) python3 /phase1/scripts/motion_test.py "$1" ;;
  *) echo "Unknown mode: $1" >&2; exit 2 ;;
esac | tee /results/test.log
