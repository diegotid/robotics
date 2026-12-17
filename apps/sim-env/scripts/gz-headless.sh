#!/usr/bin/env bash
# Task 3: does Gazebo (gz-sim, Harmonic) run in the arm64 container, and does a simulated lidar work
# without a GPU? Runs inside the container:  ./run.sh /opt/sim-env/scripts/gz-headless.sh
#
# Order, each step recorded with a RESULT line:
#   1. gz is installed (version).
#   2. Server only, no rendering (world without sensors): does it run, and at what real-time factor?
#   3. Lidar world, three rendering approaches in order; stop at the first that returns a correct scan:
#        A  EGL headless (--headless-rendering) with Mesa llvmpipe, ogre2
#        B  Xvfb virtual display + Mesa llvmpipe (software GL), ogre2
#        C  Xvfb + llvmpipe, ogre (1.x engine)
#      After three failures the problem is recorded and the script stops (time box).
#   4. With the working approach: real-time factor with the lidar running (target 1, and target 10 to
#      see the headroom), lidar rate, then lidar + camera: rate, and ROS bridge to PNG files.
set -uo pipefail
source "$(dirname "$0")/common.sh"

W="$SIM_ENV/worlds"; T="$SIM_ENV/scripts"; OUT="$SIM_RESULTS/gz"
mkdir -p "$OUT"
WINDOW="${RTF_WINDOW:-20}"; REPEAT="${RTF_REPEAT:-3}"

GZ_PGID=""
stop_gz() {
  if [[ -n "$GZ_PGID" ]]; then
    kill -TERM -- "-$GZ_PGID" 2>/dev/null; sleep 2; kill -KILL -- "-$GZ_PGID" 2>/dev/null
  fi
  GZ_PGID=""
}
trap 'stop_gz; stop_router' EXIT

# start_gz <approach A|B|C|N> <world.sdf>   N = no rendering at all
start_gz() {
  local approach="$1" world="$2" log="$OUT/server-$1.log"
  case "$approach" in
    A) setsid env LIBGL_ALWAYS_SOFTWARE=1 EGL_PLATFORM=surfaceless \
         gz sim -s -r --headless-rendering "$world" >"$log" 2>&1 & ;;
    B|C) setsid xvfb-run -a -s "-screen 0 1280x1024x24" env LIBGL_ALWAYS_SOFTWARE=1 \
         gz sim -s -r "$world" >"$log" 2>&1 & ;;
    N) setsid gz sim -s -r "$world" >"$log" 2>&1 & ;;
  esac
  GZ_PGID=$!
}

alive() { kill -0 "$GZ_PGID" 2>/dev/null; }

# wait_topic <gz topic> <seconds>: first message of a gz topic, saved to $OUT/first.txt
wait_topic() {
  local topic="$1" limit="$2" t0=$SECONDS
  while (( SECONDS - t0 < limit )); do
    alive || return 2
    timeout 15 gz topic -e -t "$topic" -n 1 >"$OUT/first.txt" 2>&1
    [[ -s "$OUT/first.txt" ]] && grep -q . "$OUT/first.txt" && return 0
    sleep 2
  done
  return 1
}

measure_rtf() { # label
  python3 "$T/gz_tools.py" rtf --world spike --window "$WINDOW" --repeat "$REPEAT" | tee "$OUT/rtf-$1.json"
}
rtf_summary() { python3 - "$1" <<'EOF'
import json, sys
runs = json.load(open(sys.argv[1]))["runs"]
f = lambda k: [r[k] for r in runs if r[k] is not None]
rtf, cores = f("rtf_sim_clocks"), f("container_cores_busy")
if not rtf:
    print("no RTF samples")
else:
    busy = f"{sum(cores)/len(cores):.1f}" if cores else "n/a"
    print(f"RTF {min(rtf):.2f}-{max(rtf):.2f} (mean {sum(rtf)/len(rtf):.2f}) over {len(runs)} x {runs[0]['window_s']:g} s; "
          f"container cores busy {busy}")
EOF
}

gen() { python3 "$W/make_world.py" "$@"; }

# ---------------------------------------------------------------- 1. install
say "1. gz installed?"
if ! command -v gz >/dev/null 2>&1; then
  result gz.install FAIL "gz not on PATH; see Dockerfile group 2 (try --build-arg ADD_OSRF_REPO=1)"; exit 1
fi
ver="$(gz sim --versions 2>&1 | head -1)"
result gz.install PASS "gz sim $ver; $(nproc) CPUs visible; arch $(uname -m)"

# ---------------------------------------------------------------- 2. server only
say "2. server only, no rendering (world without sensors)"
gen empty --rtf 1 >"$OUT/world-empty.sdf"
start_gz N "$OUT/world-empty.sdf"
if wait_topic /world/spike/stats 60; then
  measure_rtf empty >/dev/null
  result gz.server.empty PASS "$(rtf_summary "$OUT/rtf-empty.json")"
else
  result gz.server.empty FAIL "no stats within 60 s; tail of log: $(tail -n 3 "$OUT/server-N.log" | tr '\n' ' ')"
fi
stop_gz

# ---------------------------------------------------------------- 3. lidar, three approaches
say "3. gpu_lidar without a GPU"
winner=""; engine=""
for approach in A B C; do
  engine=ogre2; [[ "$approach" == C ]] && engine=ogre
  say "approach $approach (engine $engine)"
  gen lidar --engine "$engine" --rtf 1 >"$OUT/world-lidar-$approach.sdf"
  start_gz "$approach" "$OUT/world-lidar-$approach.sdf"
  if wait_topic /lidar 90; then
    if python3 "$T/gz_tools.py" scan <"$OUT/first.txt" | tee "$OUT/scan-check-$approach.txt"; then
      result "gz.lidar.$approach" PASS "$(cat "$OUT/scan-check-$approach.txt")"
      winner="$approach"
      break
    fi
    result "gz.lidar.$approach" FAIL "scan arrived but is wrong: $(cat "$OUT/scan-check-$approach.txt")"
  else
    result "gz.lidar.$approach" FAIL "no scan within 90 s (server alive: $(alive && echo yes || echo no)); log: $(grep -i -E 'error|fail|cannot|unable' "$OUT/server-$approach.log" | head -n 3 | tr '\n' ' ')"
  fi
  stop_gz
done
if [[ -z "$winner" ]]; then
  result gz.lidar.summary FAIL "A, B and C failed: stop here and try plan B (mujoco.sh); logs in $OUT"
  exit 1
fi

# ---------------------------------------------------------------- 4. measurements with the winner
say "4a. real-time factor with the lidar running (target 1)"
measure_rtf lidar >/dev/null
result gz.rtf.lidar PASS "approach $winner, 360 beams at 10 Hz: $(rtf_summary "$OUT/rtf-lidar.json")"

say "4b. lidar rate"
cnt="$(python3 "$T/gz_tools.py" count --topic /lidar --seconds 10)"; rc=$?
result gz.lidar.rate "$([[ $rc -eq 0 ]] && echo PASS || echo FAIL)" "$cnt"
stop_gz

say "4c. headroom: same world, target RTF 10 (how fast can it go on this VM)"
gen lidar --engine "$engine" --rtf 10 >"$OUT/world-lidar-fast.sdf"
start_gz "$winner" "$OUT/world-lidar-fast.sdf"
if wait_topic /world/spike/stats 90; then
  measure_rtf lidar-max >/dev/null
  result gz.rtf.lidar_max PASS "target 10: $(rtf_summary "$OUT/rtf-lidar-max.json")"
else
  result gz.rtf.lidar_max FAIL "no stats"
fi
stop_gz

say "4d. lidar + camera (what can be seen)"
gen lidar_camera --engine "$engine" --rtf 1 >"$OUT/world-lidar-camera.sdf"
start_gz "$winner" "$OUT/world-lidar-camera.sdf"
if wait_topic /camera 90; then
  measure_rtf lidar-camera >/dev/null
  result gz.rtf.lidar_camera PASS "$(rtf_summary "$OUT/rtf-lidar-camera.json")"
  cnt="$(python3 "$T/gz_tools.py" count --topic /camera --seconds 10)"; rc=$?
  result gz.camera.rate "$([[ $rc -eq 0 ]] && echo PASS || echo FAIL)" "$cnt"
else
  result gz.rtf.lidar_camera FAIL "no camera image within 90 s; log: $(tail -n 3 "$OUT/server-$winner.log" | tr '\n' ' ')"
fi

say "4e. ROS 2 bridge: images and scans as PNG files, /clock"
if start_router; then
  ros2 run ros_gz_bridge parameter_bridge \
    /camera@sensor_msgs/msg/Image[gz.msgs.Image \
    /lidar@sensor_msgs/msg/LaserScan[gz.msgs.LaserScan \
    /clock@rosgraph_msgs/msg/Clock[gz.msgs.Clock >"$OUT/bridge.log" 2>&1 &
  bridge=$!
  sleep 5
  img="$(python3 "$T/ros_png.py" image /camera "$OUT/camera.png" 2>&1)"; rc=$?
  result gz.bridge.image "$([[ $rc -eq 0 ]] && echo PASS || echo FAIL)" "$img"
  sc="$(python3 "$T/ros_png.py" scan /lidar "$OUT/scan.png" 2>&1)"; rc=$?
  result gz.bridge.scan "$([[ $rc -eq 0 ]] && echo PASS || echo FAIL)" "$sc"
  clk="$(timeout 20 ros2 topic echo --once /clock 2>&1 | head -n 4 | tr '\n' ' ')"
  result gz.bridge.clock "$([[ -n "$clk" && "$clk" != *rror* ]] && echo PASS || echo FAIL)" "${clk:-nothing within 20 s}"
  kill "$bridge" 2>/dev/null
else
  result gz.bridge FAIL "zenoh router did not start"
fi
stop_gz
echo; echo "Look at $SIM_RESULTS/gz/camera.png and scan.png on the Mac (apps/sim-env/results/gz/)."
