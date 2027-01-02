#!/usr/bin/env bash
# One new container/internal router only. No existing VM/router restart or ports.
set -eo pipefail
repo="$(cd "$(dirname "$0")/../../.." && pwd)"
checks="${1:-all}"
if [[ "$checks" != all && "$checks" != followup && "$checks" != typed ]]; then exit 64; fi
docker run --rm --init --pull=never --network none --cap-drop ALL \
  --security-opt no-new-privileges --pids-limit 128 --memory 1536m \
  --mount "type=bind,src=$repo/apps/turtle-duo-contract-lab,dst=/src/turtle-duo-contract-lab,readonly" \
  --mount "type=bind,src=$repo/apps/turtle-duo-e2-lab,dst=/src/turtle-duo-e2-lab,readonly" \
  --env QUILLO_E2_PHYSICALLY_ISOLATED=1 --env ROS_DOMAIN_ID=188 \
  --env ROS_LOCALHOST_ONLY=1 --env ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST \
  --env RMW_IMPLEMENTATION=rmw_zenoh_cpp --env PYTHONDONTWRITEBYTECODE=1 \
  --env NATIVE_E2_CHECK_SET="$checks" \
  --entrypoint /bin/bash robotics/ros2-mac:jazzy -c '
set -eo pipefail
umask 077
source /opt/ros/jazzy/setup.bash
test "$(ls /sys/class/net)" = lo
mkdir -p /tmp/native-e2/src
cp -R /src/turtle-duo-contract-lab/ros/quillo_interfaces_v1 /tmp/native-e2/src/
cd /tmp/native-e2
colcon build --packages-select quillo_interfaces_v1 > /tmp/native-build.log 2>&1 || { cat /tmp/native-build.log; exit 1; }
source install/setup.bash
ros2 run rmw_zenoh_cpp rmw_zenohd > /tmp/native-router.log 2>&1 &
router=$!
cleanup() { kill "$router" 2>/dev/null || true; wait "$router" 2>/dev/null || true; }
trap cleanup EXIT
export ZENOH_CONFIG_OVERRIDE="mode=\"client\";connect/endpoints=[\"tcp/127.0.0.1:7447\"]"
cd /src/turtle-duo-e2-lab
if [[ "$NATIVE_E2_CHECK_SET" == typed ]]; then
  python3 -m unittest -v native_gateway.test_isolated.Isolation.test_02_strict_parser_widths_and_float_bits native_gateway.test_ros.GeneratedAndGraph.test_01_all_endpoint_fields_cdr_and_bits
else
  python3 -m native_gateway.test_isolated
  python3 -m native_gateway.test_ros
fi
if [[ "$NATIVE_E2_CHECK_SET" == all ]]; then python3 -m unittest -v test_summarize_flow_authority; fi
'
