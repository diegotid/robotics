#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
label="${2:-${PHASE1_RUN:-latest}}"
[[ "$label" =~ ^[a-zA-Z0-9_-]+$ ]] || exit 2
mkdir -p "$here/results/$label"
extra=()
if [[ "${1:-test}" == navigate || "${1:-test}" == obstacle ]]; then
  map_run="${3:-mapping-1}"
  [[ "$map_run" =~ ^[a-zA-Z0-9_-]+$ ]] || exit 2
  [[ -f "$here/results/$map_run/map.yaml" && ! -f "$here/results/$map_run/RTF_STOP" ]] || { echo 'A saved map without an RTF stop is required' >&2; exit 2; }
  extra=(-v "$here/results/$map_run:/map:ro")
fi
exec docker run --rm --init --network none --shm-size=1g \
  "${extra[@]}" -v "$here:/phase1:ro" -v "$here/results/$label:/results" \
  robotics/sim-env:jazzy bash /phase1/scripts/session.sh "${1:-test}"
