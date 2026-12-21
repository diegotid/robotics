#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
label="${2:-${PHASE1_RUN:-latest}}"
[[ "$label" =~ ^[a-zA-Z0-9_-]+$ ]] || exit 2
mkdir -p "$here/results/$label"
extra=()
if [[ "${1:-test}" == navigate || "${1:-test}" == obstacle || "${1:-test}" == gate-regression ]]; then
  map_run="${3:-mapping-1}"
  [[ "$map_run" =~ ^[a-zA-Z0-9_-]+$ ]] || exit 2
  [[ -f "$here/results/$map_run/map.yaml" && ! -f "$here/results/$map_run/RTF_STOP" ]] || { echo 'A saved map without an RTF stop is required' >&2; exit 2; }
  extra=(-v "$here/results/$map_run:/map:ro")
fi
exec docker run --rm -e PHASE1_ONLINE_SLAM="${PHASE1_ONLINE_SLAM:-0}" -e PHASE1_GATE_CASE="${PHASE1_GATE_CASE:-teleop}" -e PHASE1_GATE_OBSERVE_S="${PHASE1_GATE_OBSERVE_S:-0}" -e PHASE1_GATE="${PHASE1_GATE:-off}" -e PHASE1_CLOCK_OFFSET_S="${PHASE1_CLOCK_OFFSET_S:-0}" -e PHASE1_PROFILE="${4:-clean}" -e PHASE1_SEED="${5:-1}" -e PHASE1_RTF_POLICY="${PHASE1_RTF_POLICY:-stop}" --init --network none --shm-size=1g \
  ${extra[@]+"${extra[@]}"} -v "$here/../../ros2-link/replay/traces:/traces:ro" -v "$here:/phase1:ro" -v "$here/results/$label:/results" \
  robotics/sim-env:jazzy bash -c 'cp /phase1/scripts/session.sh /results/session.sh; exec bash /results/session.sh "$1"' phase1 "${1:-test}"
