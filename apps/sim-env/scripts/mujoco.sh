#!/usr/bin/env bash
# Task 4 (plan B, run only if Gazebo is not viable): MuJoCo with a minimal differential-drive model and
# a ROS 2 node. Needs the image built with --build-arg WITH_MUJOCO=1.
# Runs inside the container:  ./run.sh /opt/sim-env/scripts/mujoco.sh
#
# Checks, in order: mujoco imports; the model loads; the node runs and drives; and for each thing Nav2
# needs from a simulator (lidar, odometry, tf, clock) whether it is present and at what rate. What Nav2
# still lacks after this (a map frame, costmap and Nav2 parameters, a URDF) is listed at the end.
set -uo pipefail
source "$(dirname "$0")/common.sh"

OUT="$SIM_RESULTS/mujoco"; mkdir -p "$OUT"
PY=/opt/venv/bin/python3
trap 'kill "${NODE_PID:-0}" 2>/dev/null; stop_router' EXIT

if [[ ! -x "$PY" ]] || ! "$PY" -c 'import mujoco' 2>"$OUT/import.log"; then
  result mujoco.install FAIL "mujoco not importable (image built without WITH_MUJOCO=1?): $(tail -n 1 "$OUT/import.log" 2>/dev/null)"; exit 1
fi
result mujoco.install PASS "mujoco $("$PY" -c 'import mujoco; print(mujoco.__version__)')"

if ! "$PY" -c "import mujoco; mujoco.MjModel.from_xml_path('$SIM_ENV/mujoco/spike_diffdrive.xml')" 2>"$OUT/model.log"; then
  result mujoco.model FAIL "$(tail -n 2 "$OUT/model.log" | tr '\n' ' ')"; exit 1
fi
result mujoco.model PASS "spike_diffdrive.xml compiles"

start_router || { result mujoco.node FAIL "zenoh router did not start"; exit 1; }
"$PY" "$SIM_ENV/mujoco/mujoco_node.py" >"$OUT/node.log" 2>&1 &
NODE_PID=$!
sleep 8
kill -0 "$NODE_PID" 2>/dev/null || { result mujoco.node FAIL "node exited: $(tail -n 3 "$OUT/node.log" | tr '\n' ' ')"; exit 1; }

say "drive 0.2 m/s for 5 s and compare the odometry"
timeout 15 ros2 topic pub -r 10 /cmd_vel geometry_msgs/msg/Twist '{linear: {x: 0.2}}' >/dev/null 2>&1 &
PUB=$!
sleep 6
kill "$PUB" 2>/dev/null
odom="$(timeout 10 ros2 topic echo --once --field pose.pose.position /odom 2>&1 | tr '\n' ' ')"
result mujoco.drive "$([[ "$odom" =~ x:\ ([0-9.]+) ]] && python3 -c "import sys; sys.exit(0 if 0.5 < float('${BASH_REMATCH[1]}') < 1.5 else 1)" && echo PASS || echo FAIL)" \
  "expected about 1.0 m forward after ~5 s at 0.2 m/s; odom: ${odom:-none}"

say "what Nav2 needs from a simulator"
check_rate() { # item topic expected_hz
  local out; out="$(timeout 15 ros2 topic hz "$2" --window 20 2>&1 | grep 'average rate' | tail -n 1)"
  result "mujoco.$1" "$([[ -n "$out" ]] && echo PASS || echo FAIL)" "$2 (expected about $3 Hz): ${out:-no messages}"
}
check_rate lidar /scan 10
check_rate odometry /odom 100
check_rate clock /clock 100
tfo="$(timeout 15 ros2 run tf2_ros tf2_echo odom base_link 2>&1 | grep -m1 -A1 Translation | tr '\n' ' ')"
result mujoco.tf_odom_base "$([[ -n "$tfo" ]] && echo PASS || echo FAIL)" "odom->base_link: ${tfo:-not available}"
tfl="$(timeout 15 ros2 run tf2_ros tf2_echo base_link laser 2>&1 | grep -m1 -A1 Translation | tr '\n' ' ')"
result mujoco.tf_base_laser "$([[ -n "$tfl" ]] && echo PASS || echo FAIL)" "base_link->laser: ${tfl:-not available}"

cat <<'EOF'

Still missing for Nav2 after this spike (by design, not written yet):
  - a URDF and robot_state_publisher (the node publishes only base_link->laser as a static tf)
  - map->odom (SLAM Toolbox or AMCL provides it once running)
  - Nav2 parameter file, costmap layers, behavior tree choice
  - use_sim_time wiring: nodes must run with use_sim_time:=true to follow /clock
  - odometry here is ground truth, with no noise or wheel slip
EOF
