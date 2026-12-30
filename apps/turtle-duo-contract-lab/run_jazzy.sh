#!/usr/bin/env bash
# No image pull, host network, devices, host Docker socket, host mounts other than read-only lab.
set -euo pipefail
cd "$(dirname "$0")"
image="${IMAGE:-robotics/ros2-mac:jazzy}"
if ! docker info >/dev/null 2>&1; then
  echo 'NOT RUN: Docker engine inaccessible; no VM or configuration changed.' >&2
  exit 69
fi
docker image inspect "$image" --format='Lab image ID: {{.Id}}' || {
  echo 'NOT RUN: existing image required; no pull/build performed.' >&2
  exit 69
}
docker run --rm --init --pull=never --network none --cap-drop ALL --security-opt no-new-privileges \
  --mount "type=bind,src=$PWD,dst=/lab,readonly" \
  --env QUILLO_ISOLATED_LAB=1 --env ROS_DOMAIN_ID=187 --env ROS_LOCALHOST_ONLY=1 \
  --env ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST --env RMW_IMPLEMENTATION=rmw_zenoh_cpp \
  --env PYTHONDONTWRITEBYTECODE=1 --entrypoint /bin/bash "$image" -c '
set -eo pipefail
source /opt/ros/jazzy/setup.bash
test "$(ls /sys/class/net)" = lo
dpkg-query -W ros-jazzy-rmw-zenoh-cpp ros-jazzy-ros-base ros-jazzy-rosidl-default-generators
for side in pi edge; do
  mkdir -p "/tmp/$side/src"
  cp -R /lab/ros/quillo_interfaces_v1 "/tmp/$side/src/"
  (cd "/tmp/$side"; colcon build --packages-select quillo_interfaces_v1
    source install/setup.bash
    (cd /lab; python3 ros_type_checks.py "$side")
    ros2 interface show quillo_interfaces_v1/action/ExecutePrimitive > /tmp/"$side"-action.txt
    ros2 interface show quillo_interfaces_v1/msg/MotionPermit > /tmp/"$side"-permit.txt
  )
done
(cd /lab; source /tmp/edge/install/setup.bash; python3 ros_type_checks.py compare)
cmp /tmp/pi-action.txt /tmp/edge-action.txt
cmp /tmp/pi-permit.txt /tmp/edge-permit.txt
# Isolated same-container router. No production Zenoh config copied.
ros2 run rmw_zenoh_cpp rmw_zenohd >/tmp/router.log 2>&1 &
router=$!
cleanup() {
  if [[ -n "${server:-}" ]]; then kill "$server" 2>/dev/null || true; fi
  kill "$router" 2>/dev/null || true
  wait || true
}
trap cleanup EXIT
sleep 1
export ZENOH_CONFIG_OVERRIDE="mode=\"client\";connect/endpoints=[\"tcp/127.0.0.1:7447\"]"
(cd /lab; python3 ros_lifecycle_checks.py 2>/tmp/lifecycle-stderr.log)
cat /tmp/lifecycle-stderr.log
if grep -Eq "Traceback|exception was never retrieved|cannot use Destroyable|Exception ignored" /tmp/lifecycle-stderr.log; then
  echo "FAIL: unclean concurrent executor teardown" >&2
  exit 1
fi
campaign_failed=0
for scenario in cancel complete expiry stop_service stop_topic unknown_stop qos_mismatch stop_false_complete fractional clock_bad_tag clock_wrong_session credential_revoked auth_profile; do
  scenario_failed=0
  echo "SCENARIO $scenario"
  (cd /lab; source /tmp/pi/install/setup.bash; exec python3 ros_roundtrip.py server "$scenario" >"/tmp/server-$scenario.out" 2>"/tmp/server-$scenario.log") &
  server=$!
  if ! (cd /lab; source /tmp/edge/install/setup.bash; python3 ros_roundtrip.py client "$scenario"); then
    scenario_failed=1
  fi
  if ! kill "$server"; then scenario_failed=1; fi
  if ! wait "$server"; then scenario_failed=1; fi
  cat "/tmp/server-$scenario.out"
  if [[ "$scenario" == auth_profile ]] && ! grep -Fq "\"test\": \"ros_legacy_permit\", \"pass\": true" "/tmp/server-$scenario.out"; then
    echo "FAIL: missing positive-control legacy permit receive/rejection"
    scenario_failed=1
  fi
  if [[ -s "/tmp/server-$scenario.log" ]]; then
    echo "SERVER STDERR $scenario"
    cat "/tmp/server-$scenario.log"
    if grep -Eq "Traceback|exception was never retrieved|cannot use Destroyable|Exception ignored" "/tmp/server-$scenario.log"; then
      echo "FAIL: unclean ROS teardown: $scenario" >&2
      scenario_failed=1
    fi
  fi
  if [[ "$scenario_failed" == 1 ]]; then
    campaign_failed=$((campaign_failed+1))
    echo "{\"test\":\"jazzy_scenario_status\",\"scenario\":\"$scenario\",\"pass\":false}"
  else
    echo "{\"test\":\"jazzy_scenario_status\",\"scenario\":\"$scenario\",\"pass\":true}"
  fi
  server=
done
echo "{\"test\":\"jazzy_campaign\",\"scenarios\":13,\"failed\":$campaign_failed}"
if [[ "$campaign_failed" != 0 ]]; then exit 1; fi
'
