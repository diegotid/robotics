#!/usr/bin/env bash
# Container entrypoint: source ROS 2 and point the zenoh session at the router on the Pi.
#
# ZENOH_ROUTER  host:port of the router on the Pi, with an IP address (run.sh resolves the name
#               on the Mac, because .local names do not resolve inside the Colima VM).
#               Empty or "none": no router configured (build and offline checks only).
set -eo pipefail

# shellcheck disable=SC1091
source /opt/ros/jazzy/setup.bash

if [[ -n "${ZENOH_ROUTER:-}" && "${ZENOH_ROUTER}" != "none" ]]; then
  host="${ZENOH_ROUTER%:*}"
  if [[ ! "$host" =~ ^[0-9.]+$ && ! "$host" =~ : ]] && ! getent hosts "$host" >/dev/null; then
    echo "entrypoint: cannot resolve '$host' inside the container." >&2
    echo "            Pass an IP address, or use run.sh, which resolves the name on the Mac." >&2
    exit 64
  fi
  # Client mode is required: in peer mode the container (behind the VM's NAT) connects but
  # only sees its own topics, because the router does not forward between peers.
  override="mode=\"client\";connect/endpoints=[\"tcp/${ZENOH_ROUTER}\"]"
  export ZENOH_CONFIG_OVERRIDE="${override}${ZENOH_CONFIG_OVERRIDE:+;${ZENOH_CONFIG_OVERRIDE}}"
  # One router check at start is the default; keep it, the node still connects if the router
  # comes up later.
  echo "entrypoint: zenoh client -> tcp/${ZENOH_ROUTER}  (rmw_zenoh: $(cut -f2 /etc/rmw-zenoh-version))" >&2
else
  echo "entrypoint: ZENOH_ROUTER not set; no router configured" >&2
fi

exec "$@"
