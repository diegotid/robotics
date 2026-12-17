#!/usr/bin/env bash
# Compare the rmw_zenoh version in the Mac image with the one on the Pi. Both sides must match:
# a mismatch can fail silently (discovery works, data does not).
#
#   PI_SSH=<user>@<pi-hostname-or-ip> ./check-versions.sh
set -euo pipefail

image="${IMAGE:-robotics/ros2-mac:jazzy}"
: "${PI_SSH:?set PI_SSH, for example user@hostname}"

mac="$(docker run --rm --entrypoint cat "$image" /etc/rmw-zenoh-version | tr -s '[:space:]' ' ')"
pi="$(ssh "$PI_SSH" dpkg-query -W ros-jazzy-rmw-zenoh-cpp | tr -s '[:space:]' ' ')"
echo "image: $mac"
echo "pi:    $pi"
if [[ "$mac" == "$pi" ]]; then
  echo "OK: same package and version"
else
  echo "MISMATCH: rebuild with --build-arg RMW_ZENOH_VERSION='<version>-*' or upgrade the Pi" >&2
  exit 1
fi
