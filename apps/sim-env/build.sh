#!/usr/bin/env bash
# Build the simulation image (robotics/sim-env:jazzy) on top of robotics/ros2-mac:jazzy.
# Builds the base with apps/ros2-link/docker/build.sh first if it is missing.
# Extra arguments go to `docker build`, e.g.:
#   ./build.sh --build-arg ADD_OSRF_REPO=1      fallback source for Gazebo
#   ./build.sh --build-arg WITH_MUJOCO=1        also install MuJoCo (plan B)
# Do not run it while a link measurement is in progress: the build is CPU, disk and network heavy.
set -euo pipefail

here="$(cd "$(dirname "$0")" && pwd)"
base="${BASE:-robotics/ros2-mac:jazzy}"
image="${IMAGE:-robotics/sim-env:jazzy}"

if ! docker info >/dev/null 2>&1; then
  echo "Docker is not reachable. Start the VM first (see ../ros2-link/README.md, section 2)." >&2
  exit 1
fi

if ! docker image inspect "$base" >/dev/null 2>&1; then
  echo "base image $base is missing: building it with apps/ros2-link/docker/build.sh" >&2
  "$here/../ros2-link/docker/build.sh"
fi

docker build -t "$image" --build-arg "BASE=$base" -f "$here/Dockerfile" "$@" "$here"
echo
echo "built $image"
docker image ls "$image" --format 'size: {{.Size}}'
