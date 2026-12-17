#!/usr/bin/env bash
# Start the simulation container. No robot and no network are needed: nodes talk to a zenoh router
# started inside the container by the scripts (ZENOH_ROUTER stays unset, so the entrypoint adds none).
#
#   ./run.sh                                   interactive shell
#   ./run.sh /opt/sim-env/scripts/run-all.sh   every check, one summary at the end
#   ./run.sh /opt/sim-env/scripts/gz-headless.sh
#
# IMAGE     image tag (default robotics/sim-env:jazzy).
# RESULTS_DIR  host folder for logs and PNGs (default apps/sim-env/results, ignored by Git).
set -euo pipefail

here="$(cd "$(dirname "$0")" && pwd)"
image="${IMAGE:-robotics/sim-env:jazzy}"
results="${RESULTS_DIR:-$here/results}"

if ! docker info >/dev/null 2>&1; then
  echo "Docker is not reachable. Start the VM first (see ../ros2-link/README.md, section 2)." >&2
  exit 1
fi

mkdir -p "$results"
tty_flags=()
[[ -t 0 && -t 1 ]] && tty_flags=(-it)

# --init reaps the child processes of the simulators; a larger /dev/shm avoids Xvfb and Gazebo
# crashes on big frames.
exec docker run --rm --init --shm-size=1g ${tty_flags[@]+"${tty_flags[@]}"} \
  -v "$results":/results \
  "$image" "${@:-bash}"
