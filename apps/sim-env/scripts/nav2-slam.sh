#!/usr/bin/env bash
# Task 5: do Nav2 and SLAM Toolbox install and start in the image? No map, no robot, no config written:
# only that the packages and launch files resolve and that the nodes come up and stay up for a while.
# Runs inside the container:  ./run.sh /opt/sim-env/scripts/nav2-slam.sh
set -uo pipefail
source "$(dirname "$0")/common.sh"

OUT="$SIM_RESULTS/nav2"; mkdir -p "$OUT"
LAUNCH_SECONDS="${LAUNCH_SECONDS:-15}"
trap 'stop_router' EXIT

say "1. packages resolve"
missing=()
for pkg in nav2_bringup nav2_bt_navigator nav2_collision_monitor opennav_docking slam_toolbox robot_localization tf2_ros_py; do
  ros2 pkg prefix "$pkg" >/dev/null 2>&1 || missing+=("$pkg")
done
if ((${#missing[@]})); then
  result nav2.packages FAIL "missing: ${missing[*]}"
else
  result nav2.packages PASS "$(dpkg-query -W -f='nav2_bringup ${Version}; ' ros-jazzy-nav2-bringup) $(dpkg-query -W -f='slam_toolbox ${Version}' ros-jazzy-slam-toolbox)"
fi

say "2. launch files resolve (--show-args)"
ok=1
ros2 launch nav2_bringup navigation_launch.py --show-args >"$OUT/nav2-args.txt" 2>&1 || ok=0
ros2 launch slam_toolbox online_async_launch.py --show-args >"$OUT/slam-args.txt" 2>&1 || ok=0
result nav2.launch_files "$([[ $ok -eq 1 ]] && echo PASS || echo FAIL)" \
  "navigation_launch.py args: $(grep -c "'" "$OUT/nav2-args.txt") lines; online_async_launch.py args: $(grep -c "'" "$OUT/slam-args.txt") lines"

say "3. nodes start and stay up"
start_router || { result nav2.start FAIL "zenoh router did not start"; exit 1; }

# launch_and_list <name> <expected node names...> -- <launch command...>
launch_and_list() {
  local name="$1"; shift
  local expected=(); while [[ "$1" != "--" ]]; do expected+=("$1"); shift; done; shift
  local c0 t0 c1 t1 alive nodes missing_nodes=()
  "$@" >"$OUT/$name-launch.log" 2>&1 &
  local pid=$!
  c0=$(cpu_usec); t0=$(now_us)
  sleep "$LAUNCH_SECONDS"
  c1=$(cpu_usec); t1=$(now_us)
  kill -0 "$pid" 2>/dev/null && alive=yes || alive=no
  nodes="$(timeout 20 ros2 node list 2>/dev/null | sort | tr '\n' ' ')"
  for n in "${expected[@]}"; do [[ "$nodes" == */"$n "* ]] || missing_nodes+=("$n"); done
  kill -INT "$pid" 2>/dev/null; sleep 3; kill -KILL "$pid" 2>/dev/null
  # Child processes of the launch may linger: make sure the next step starts clean.
  pkill -f "nav2_|opennav_|slam_toolbox|lifecycle_manager|component_container|parameter_bridge|ros_gz" 2>/dev/null; sleep 2
  local cores; cores=$(python3 -c "print(round(($c1-$c0)/($t1-$t0),2))")
  if [[ "$alive" == yes && ${#missing_nodes[@]} -eq 0 ]]; then
    result "nav2.$name" PASS "launch alive after ${LAUNCH_SECONDS}s; nodes: ${nodes}; idle container cores busy ${cores}"
  else
    result "nav2.$name" FAIL "launch alive: $alive; missing nodes: ${missing_nodes[*]:-none}; seen: ${nodes:-none}; tail: $(tail -n 3 "$OUT/$name-launch.log" | tr '\n' ' ')"
  fi
}

# Nav2 with its own default parameter file and no map or robot: lifecycle nodes come up and wait.
launch_and_list nav2_start controller_server planner_server bt_navigator behavior_server smoother_server \
  -- ros2 launch nav2_bringup navigation_launch.py use_sim_time:=false autostart:=false
launch_and_list slam_start slam_toolbox \
  -- ros2 launch slam_toolbox online_async_launch.py use_sim_time:=false autostart:=false
echo "Note: nodes are launched with autostart:=false, so they are not activated (no tf, no scan, no map)."
