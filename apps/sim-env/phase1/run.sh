#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
label="${2:-${PHASE1_RUN:-latest}}"
[[ "$label" =~ ^[a-zA-Z0-9_-]+$ ]] || exit 2
default_world=corridor
case "${1:-test}" in narrow-edge|narrow-dock|narrow-nav|narrow-plan|narrow-undock) default_world=narrow ;; esac
world="${PHASE1_WORLD:-$default_world}"
[[ "$world" == corridor || "$world" == narrow ]] || exit 2
[[ "$default_world" != narrow || "$world" == narrow ]] || { echo 'Narrow fixture modes require the narrow world' >&2; exit 2; }
if [[ "$world" == narrow ]]; then
  case "${1:-test}" in narrow-edge|narrow-dock|narrow-nav|narrow-plan|narrow-undock|world|model) ;; *) echo 'Use a narrow fixture mode for the narrow world' >&2; exit 2 ;; esac
  [[ ! -e "$here/results/$label" ]] || { echo 'Narrow results label already exists' >&2; exit 2; }
  [[ "${4:-clean}" == clean && "${PHASE1_GATE:-off}" == off && "${PHASE1_ONLINE_SLAM:-0}" == 0 ]] || { echo 'Narrow fixtures require clean, gate-off AMCL wiring without online SLAM' >&2; exit 2; }
fi
if [[ -n "${PHASE1_MOUNT_CONFIG:-}" ]]; then
  [[ "$PHASE1_MOUNT_CONFIG" == lidar-mount-study ]] || { echo 'Unknown mounting experiment' >&2; exit 2; }
  [[ ! -e "$here/results/$label" ]] || { echo 'Mounting results label already exists' >&2; exit 2; }
  [[ "${PHASE1_PROFILE:-${4:-clean}}" == clean && "${PHASE1_GATE:-off}" == off && "${PHASE1_ONLINE_SLAM:-0}" == 0 ]] || { echo 'Mounting fixtures require clean gate-off wiring' >&2; exit 2; }
  [[ "${PHASE1_MOUNT_MASK:-off}" == off || "${PHASE1_MOUNT_MASK:-off}" == measured ]] || exit 2
fi
mkdir -p "$here/results/$label"
extra=()
if [[ "${1:-test}" == navigate || "${1:-test}" == obstacle || "${1:-test}" == gate-regression ]]; then
  map_run="${3:-mapping-1}"
  [[ "$map_run" =~ ^[a-zA-Z0-9_-]+$ ]] || exit 2
  [[ -f "$here/results/$map_run/map.yaml" && ! -f "$here/results/$map_run/RTF_STOP" ]] || { echo 'A saved map without an RTF stop is required' >&2; exit 2; }
  extra=(-v "$here/results/$map_run:/map:ro")
fi
exec docker run --rm -e PHASE1_MOUNT_MASK="${PHASE1_MOUNT_MASK:-off}" -e PHASE1_MOUNT_CONFIG="${PHASE1_MOUNT_CONFIG:-}" -e PHASE1_FLAT_TIMING="${PHASE1_FLAT_TIMING:-0}" -e PHASE1_WORLD="$world" -e PHASE1_SUPPORT_RADIUS="${PHASE1_SUPPORT_RADIUS:-0.02}" -e PHASE1_NARROW_TUNING="${PHASE1_NARROW_TUNING:-nominal}" -e PHASE1_ONLINE_SLAM="${PHASE1_ONLINE_SLAM:-0}" -e PHASE1_GATE_CASE="${PHASE1_GATE_CASE:-teleop}" -e PHASE1_GATE_OBSERVE_S="${PHASE1_GATE_OBSERVE_S:-0}" -e PHASE1_GATE="${PHASE1_GATE:-off}" -e PHASE1_CLOCK_OFFSET_S="${PHASE1_CLOCK_OFFSET_S:-0}" -e PHASE1_PROFILE="${4:-clean}" -e PHASE1_SEED="${5:-1}" -e PHASE1_RTF_POLICY="${PHASE1_RTF_POLICY:-stop}" --init --network none --shm-size=1g \
  ${extra[@]+"${extra[@]}"} -v "$here/../../ros2-link/replay/traces:/traces:ro" -v "$here:/phase1:ro" -v "$here/results/$label:/results" \
  robotics/sim-env:jazzy bash -c 'cp /phase1/scripts/session.sh /results/session.sh; exec bash /results/session.sh "$1"' phase1 "${1:-test}"
