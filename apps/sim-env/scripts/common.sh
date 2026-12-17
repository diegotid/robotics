#!/usr/bin/env bash
# Shared helpers, sourced by the other scripts. Runs inside the container.
#
# Every check ends with one machine-readable line:   RESULT<TAB>item<TAB>PASS|FAIL|SKIP<TAB>detail
# so run-all.sh can collect them and the README table can be filled from real output.

SIM_RESULTS="${SIM_RESULTS:-/results}"
SIM_ENV="${SIM_ENV:-/opt/sim-env}"
mkdir -p "$SIM_RESULTS"

result() { # item status detail
  printf 'RESULT\t%s\t%s\t%s\n' "$1" "$2" "$3" | tee -a "$SIM_RESULTS/summary.tsv"
}

say() { printf '\n--- %s\n' "$*"; }

port_open() { (echo > /dev/tcp/127.0.0.1/7447) 2>/dev/null; }

# Start a zenoh router inside the container. rmw_zenoh nodes in client mode (the default session
# config connects to tcp/localhost:7447) need one; the entrypoint adds none when ZENOH_ROUTER is unset.
# Approach 1: listen on IPv4 loopback only (the default config also binds [::], which fails where IPv6
# is off). Approach 2: the default config.
ROUTER_PID=""
start_router() {
  if port_open; then echo "router already listening on 7447"; return 0; fi
  ZENOH_CONFIG_OVERRIDE='listen/endpoints=["tcp/127.0.0.1:7447"]' \
    ros2 run rmw_zenoh_cpp rmw_zenohd >"$SIM_RESULTS/zenohd.log" 2>&1 &
  ROUTER_PID=$!
  for _ in $(seq 1 50); do port_open && { echo "router up (IPv4 loopback listen override)"; return 0; }; sleep 0.2; done
  kill "$ROUTER_PID" 2>/dev/null || true
  echo "approach 1 failed (see zenohd.log); trying the default router config"
  ros2 run rmw_zenoh_cpp rmw_zenohd >"$SIM_RESULTS/zenohd-default.log" 2>&1 &
  ROUTER_PID=$!
  for _ in $(seq 1 50); do port_open && { echo "router up (default config)"; return 0; }; sleep 0.2; done
  echo "router did not start; see $SIM_RESULTS/zenohd*.log" >&2
  return 1
}
stop_router() { [[ -n "$ROUTER_PID" ]] && kill "$ROUTER_PID" 2>/dev/null; ROUTER_PID=""; }

# CPU time used by the whole container, in microseconds (cgroup v2, then v1). Two readings and the wall
# time between them give "cores busy" without needing top.
cpu_usec() {
  if [[ -r /sys/fs/cgroup/cpu.stat ]]; then awk '/^usage_usec/ {print $2}' /sys/fs/cgroup/cpu.stat
  elif [[ -r /sys/fs/cgroup/cpuacct/cpuacct.usage ]]; then echo $(( $(cat /sys/fs/cgroup/cpuacct/cpuacct.usage) / 1000 ))
  else echo 0; fi
}
now_us() { python3 -c 'import time; print(int(time.monotonic()*1e6))'; }
