#!/usr/bin/env bash
# Task 6: link_replay.py with a real ROS 2 (rmw_zenoh) between two dummy topics, compared with the delay
# the link model predicts. Runs inside the container:  ./run.sh /opt/sim-env/scripts/link-replay.sh
#
# Three cases, about 1 minute each:
#   constant   100 ms one way (the envelope in phases.md)
#   baseline   wifi-ch112-baseline.csv, 30 s window, looped twice
#   bad        wifi-ch112-bad-episode.csv, 30 s window centred on its largest RTT, looped twice
# Needs a zenoh router: one is started inside the container (no robot, no network).
set -uo pipefail
source "$(dirname "$0")/common.sh"

T="$SIM_ENV/scripts"; OUT="$SIM_RESULTS/replay"; mkdir -p "$OUT"
TRACES=/opt/replay/traces
trap 'stop_router' EXIT

say "router"
start_router || { result replay.router FAIL "zenoh router did not start; see zenohd*.log"; exit 1; }

run_case() { # item args...
  local item="$1"; shift
  local out rc
  out="$(python3 "$T/replay_check.py" --json "$OUT/$item.json" "$@" 2>&1)"; rc=$?
  echo "$out" | tail -n 3
  result "$item" "$([[ $rc -eq 0 ]] && echo PASS || echo FAIL)" "$(echo "$out" | grep -E '^(PASS|FAIL)' | head -n 1 || true)${out:+ }$([[ $rc -ne 0 && $rc -ne 1 ]] && echo "exit $rc: $(echo "$out" | tail -n 2 | tr '\n' ' ')")"
}

say "constant delay, 100 ms"
run_case replay.constant constant --delay-ms 100 --duration 60
say "trace: baseline"
run_case replay.trace_baseline trace "$TRACES/wifi-ch112-baseline.csv" --window-s 30
say "trace: bad episode (window around the largest RTT)"
run_case replay.trace_bad trace "$TRACES/wifi-ch112-bad-episode.csv" --window-s 30 --worst-window
