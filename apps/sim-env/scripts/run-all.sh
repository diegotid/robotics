#!/usr/bin/env bash
# All checks in order, one summary at the end. Runs inside the container:
#   ./run.sh /opt/sim-env/scripts/run-all.sh
# Heavy: it runs Gazebo with software rendering for several minutes. Do not start it during a link
# measurement. MuJoCo (plan B) runs only if the Gazebo lidar failed, or with FORCE_MUJOCO=1.
set -uo pipefail
source "$(dirname "$0")/common.sh"
S="$SIM_ENV/scripts"

: >"$SIM_RESULTS/summary.tsv"
{
  echo "image: $(cat /etc/rmw-zenoh-version | tr '\t' ' ')"
  echo "cpus: $(nproc)  mem_total_kb: $(awk '/MemTotal/ {print $2}' /proc/meminfo)  arch: $(uname -m)"
} | tee "$SIM_RESULTS/env.txt"

"$S/gz-headless.sh"; gz_rc=$?
if [[ $gz_rc -ne 0 || "${FORCE_MUJOCO:-0}" == 1 ]]; then
  "$S/mujoco.sh"
else
  result mujoco.all SKIP "Gazebo lidar worked; plan B not needed (FORCE_MUJOCO=1 to run it anyway)"
fi
"$S/nav2-slam.sh"
"$S/link-replay.sh"

echo; echo "===== SUMMARY ====="
column -t -s "$(printf '\t')" "$SIM_RESULTS/summary.tsv" 2>/dev/null || cat "$SIM_RESULTS/summary.tsv"
