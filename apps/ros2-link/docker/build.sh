#!/usr/bin/env bash
# Build the Mac-side ROS 2 image. Run on the Mac, with Colima started (see ../README.md).
# Extra arguments go to `docker build`, e.g.: ./build.sh --build-arg RMW_ZENOH_VERSION='0.2.13-*'
set -euo pipefail

here="$(cd "$(dirname "$0")" && pwd)"
context="$(dirname "$here")"
image="${IMAGE:-robotics/ros2-mac:jazzy}"

if ! docker info >/dev/null 2>&1; then
  echo "Docker is not reachable. Start the VM first:  colima start --cpu 2 --memory 4 --disk 20" >&2
  exit 1
fi

docker build -t "$image" -f "$here/Dockerfile" "$@" "$context"
echo
echo "built $image"
docker run --rm --entrypoint cat "$image" /etc/rmw-zenoh-version
