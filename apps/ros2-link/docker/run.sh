#!/usr/bin/env bash
# Start the Mac-side ROS 2 container, connected to the zenoh router on the Pi.
#
#   ROBOT_HOST=<pi-hostname-or-ip> ./run.sh                    interactive shell
#   ROBOT_HOST=<pi-hostname-or-ip> ./run.sh ros2 topic list
#   ROBOT_HOST=<pi-hostname-or-ip> ./run.sh ros2 run demo_nodes_cpp listener
#   ROBOT_HOST=<pi-hostname-or-ip> ./run.sh probe ping --duration 300
#
# ROBOT_HOST  name or IP of the Pi. A .local name is resolved here, on the Mac, because the
#             Colima VM does not resolve mDNS names. Nothing is stored: no address in the image.
# ZENOH_PORT  router port (default 7447).   IMAGE  image tag (default robotics/ros2-mac:jazzy).
# RESULTS_DIR host folder for probe results (default apps/ros2-link/results).
set -euo pipefail

here="$(cd "$(dirname "$0")" && pwd)"
image="${IMAGE:-robotics/ros2-mac:jazzy}"
port="${ZENOH_PORT:-7447}"
results="${RESULTS_DIR:-$(dirname "$here")/results}"
: "${ROBOT_HOST:?set ROBOT_HOST to the hostname or IP address of the Pi}"

if ! docker info >/dev/null 2>&1; then
  echo "Docker is not reachable. Start the VM first:  colima start --cpu 2 --memory 4 --disk 20" >&2
  exit 1
fi

if [[ "$ROBOT_HOST" =~ ^[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+$ ]]; then
  ip="$ROBOT_HOST"
else
  # dscacheutil goes through the system resolver, so it also handles mDNS (.local) names.
  ip="$(dscacheutil -q host -a name "$ROBOT_HOST" | awk '/^ip_address:/ {print $2; exit}')"
fi
if [[ -z "${ip:-}" ]]; then
  echo "Cannot resolve '$ROBOT_HOST' on this Mac. Is the Pi on the same Wi-Fi? Try its IP address." >&2
  exit 1
fi

mkdir -p "$results"
tty_flags=()
[[ -t 0 && -t 1 ]] && tty_flags=(-it)

# The ${arr[@]+...} form keeps an empty array valid under `set -u` in the bash 3.2 that macOS ships.
exec docker run --rm ${tty_flags[@]+"${tty_flags[@]}"} \
  -e ZENOH_ROUTER="${ip}:${port}" \
  -v "$results":/results \
  "$image" "${@:-bash}"
