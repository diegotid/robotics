#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
mkdir -p "$here/results"
exec docker run --rm --init --network none --shm-size=1g \
  -v "$here:/phase1:ro" -v "$here/results:/results" \
  robotics/sim-env:jazzy bash /phase1/scripts/session.sh "${@:-test}"
