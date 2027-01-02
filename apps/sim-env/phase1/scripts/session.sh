#!/usr/bin/env bash
set -euo pipefail
export ROS_LOG_DIR=/results/ros-log
export GZ_PARTITION=phase1
export LIBGL_ALWAYS_SOFTWARE=1 EGL_PLATFORM=surfaceless
pids=()
cleanup() { for pid in "${pids[@]}"; do kill "$pid" 2>/dev/null || true; done; sleep 0.2; for pid in "${pids[@]}"; do kill -KILL "$pid" 2>/dev/null || true; done; wait || true; }
trap cleanup EXIT INT TERM
xacro /phase1/urdf/base.urdf.xacro support_radius:="${PHASE1_SUPPORT_RADIUS:-0.02}" > /results/base.urdf
if [[ -n "${PHASE1_MOUNT_CONFIG:-}" ]]; then
  python3 /phase1/scripts/mount_geometry.py /phase1/config/lidar-mount-study.json /results/base.urdf
  cp /phase1/config/lidar-mount-study.json /results/mount-config.json
fi
check_urdf /results/base.urdf | tee /results/urdf-check.log
gz sdf -p /results/base.urdf > /results/base.sdf
python3 /phase1/scripts/validate_model.py
[[ "$1" == model ]] && exit 0
python3 /phase1/scripts/prepare_experiment.py
if [[ -n "${PHASE1_MOUNT_CONFIG:-}" ]]; then
  python3 /phase1/scripts/mount_scan_filter.py prepare
fi
world_name=corridor
world_file=/results/corridor.sdf
if [[ "${PHASE1_WORLD:-corridor}" == narrow ]]; then
  world_name=narrow
  world_file=/results/narrow.sdf
  python3 /phase1/worlds/make_narrow.py "$1"
else
  python3 /phase1/worlds/make_world.py
fi
gz sdf -k "$world_file" | tee /results/world-check.log
gz sim -s -r --headless-rendering "$world_file" > /results/gazebo.log 2>&1 & pids+=("$!")
if [[ "$1" == world ]]; then
  timeout 30 gz topic -e -t /world/$world_name/stats -n 2 > /results/world-stats.txt
  scan_topic=/scan
  [[ -n "${PHASE1_MOUNT_CONFIG:-}" ]] && scan_topic=/mount/raw_scan
  timeout 30 gz topic -e -t "$scan_topic" -n 1 > /results/world-scan.txt
  echo 'PASS world server stats and lidar received'
  exit 0
fi
ZENOH_CONFIG_OVERRIDE='listen/endpoints=["tcp/127.0.0.1:7447"]' ros2 run rmw_zenoh_cpp rmw_zenohd > /results/router.log 2>&1 & pids+=("$!")
ros2 run ros_gz_bridge parameter_bridge --ros-args -p config_file:=/results/bridge.yaml > /results/bridge.log 2>&1 & pids+=("$!")
if [[ -n "${PHASE1_MOUNT_CONFIG:-}" ]]; then
  python3 /phase1/scripts/mount_scan_filter.py record > /results/mount-filter.log 2>&1 & pids+=("$!")
fi
linked=$(python3 -c 'import json; print(int(json.load(open("/results/experiment.json"))["link"]))')
rsp_remaps=()
if [[ "$linked" == 1 ]]; then
  rsp_remaps=(-r /tf:=/robot/raw/tf -r /tf_static:=/robot/raw/tf_static)
fi
ros2 run robot_state_publisher robot_state_publisher /results/base.urdf --ros-args -p use_sim_time:=true "${rsp_remaps[@]}" > /results/state-publisher.log 2>&1 & pids+=("$!")
if [[ "$linked" == 1 ]]; then
  if [[ "${PHASE1_GATE:-off}" != off ]]; then
    python3 /phase1/scripts/velocity_gate.py --ros-args --params-file /phase1/config/velocity_gate.yaml -p resume_policy:="$PHASE1_GATE" > /results/velocity-gate.log 2>&1 & pids+=("$!")
  fi
  python3 /phase1/scripts/link_io.py host > /results/host-io.log 2>&1 & pids+=("$!")
  python3 /phase1/scripts/link_io.py robot > /results/robot-io.log 2>&1 & pids+=("$!")
  python3 /phase1/scripts/link_supervisor.py > /results/link-supervisor.log 2>&1 & pids+=("$!")
fi
if [[ "${PHASE1_PROFILE:-clean}" != clean ]]; then
  python3 /phase1/scripts/sensor_adapter.py > /results/sensor-adapter.log 2>&1 & pids+=("$!")
fi
if [[ "$1" == narrow-edge || "$1" == narrow-dock || "$1" == watchdog || "$1" == mapping || "$1" == navigate || "$1" == obstacle || "$1" == gate-regression || "$1" == narrow-nav || "$1" == narrow-plan || "$1" == narrow-undock ]]; then
  python3 /phase1/scripts/command_watchdog.py --ros-args --params-file /phase1/config/watchdog.yaml > /results/watchdog-node.log 2>&1 & pids+=("$!")
fi
if [[ "$1" == mapping || "$1" == navigate || "$1" == obstacle || "$1" == gate-regression || "$1" == narrow-nav || "$1" == narrow-plan || "$1" == narrow-undock ]]; then
  python3 /phase1/scripts/resource_monitor.py > /results/resource-monitor.log 2>&1 & pids+=("$!")
fi
if [[ "$1" == mapping ]]; then
  ros2 launch slam_toolbox online_async_launch.py use_sim_time:=true slam_params_file:=/phase1/config/slam.yaml > /results/slam.log 2>&1 & pids+=("$!")
fi
if [[ "$1" == navigate || "$1" == obstacle || "$1" == gate-regression || "$1" == narrow-nav || "$1" == narrow-plan || "$1" == narrow-undock ]]; then
  ros2 launch /phase1/scripts/navigation.launch.py > /results/navigation.log 2>&1 & pids+=("$!")
fi
if [[ "${PHASE1_ONLINE_SLAM:-0}" == 1 ]]; then
  ros2 launch slam_toolbox online_async_launch.py use_sim_time:=true slam_params_file:=/phase1/config/slam.yaml > /results/slam.log 2>&1 & pids+=("$!")
fi
case "$1" in
  narrow-edge|narrow-dock|narrow-nav|narrow-plan|narrow-undock) python3 /phase1/scripts/narrow_test.py "$1" ;;
  gate-regression) python3 /phase1/scripts/gate_regression.py "$PHASE1_GATE_CASE" ;;
  navigate|obstacle) python3 /phase1/scripts/navigation_test.py "$1" ;;
  mapping) python3 /phase1/scripts/mapping_test.py ;;
  watchdog) python3 /phase1/scripts/watchdog_test.py ;;
  test) if [[ "${PHASE1_FLAT_TIMING:-0}" == 1 ]]; then
    python3 /phase1/scripts/flat_timing_test.py
  else
    python3 /phase1/scripts/teleop_test.py
  fi ;;
  yaw|route) python3 /phase1/scripts/motion_test.py "$1" ;;
  *) echo "Unknown mode: $1" >&2; exit 2 ;;
esac | tee /results/test.log
