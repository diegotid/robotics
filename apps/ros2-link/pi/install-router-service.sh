#!/usr/bin/env bash
# Install (or remove) the zenoh router as a boot service on the Pi.
#
#   sudo ./install-router-service.sh            install, enable and start
#   sudo ./install-router-service.sh --remove   stop, disable and delete
set -euo pipefail

if [[ $EUID -ne 0 ]]; then
  echo "Run with sudo." >&2
  exit 1
fi

here="$(cd "$(dirname "$0")" && pwd)"
unit=robot-zenohd.service

if [[ "${1:-}" == "--remove" ]]; then
  systemctl disable --now "$unit" 2>/dev/null || true
  rm -f "/etc/systemd/system/$unit" /usr/local/bin/robot-zenohd
  systemctl daemon-reload
  echo "removed $unit"
  exit 0
fi

if [[ ! -r /opt/ros/jazzy/setup.bash ]]; then
  echo "ROS 2 Jazzy not found in /opt/ros/jazzy." >&2
  exit 1
fi

# A router started by hand (the earlier SSH terminal) would hold port 7447.
if pgrep -x rmw_zenohd >/dev/null && ! systemctl is-active --quiet "$unit"; then
  echo "A rmw_zenohd is already running outside systemd. Stop it first (Ctrl+C in its terminal)." >&2
  exit 1
fi

install -m 0755 "$here/robot-zenohd" /usr/local/bin/robot-zenohd
install -m 0644 "$here/$unit" "/etc/systemd/system/$unit"
systemd-analyze verify "/etc/systemd/system/$unit"
systemctl daemon-reload
systemctl enable --now "$unit"

sleep 3
systemctl --no-pager --lines=15 status "$unit" || true
echo
echo "listening sockets on 7447:"
ss -ltn 'sport = :7447' || true
