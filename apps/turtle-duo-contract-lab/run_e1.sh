#!/usr/bin/env bash
# Existing image only, fresh virtual PTYs, loopback-only domain; no real devices.
set -euo pipefail
cd "$(dirname "$0")"
image="${IMAGE:-robotics/ros2-mac:jazzy}"
docker image inspect "$image" --format='Lab image ID: {{.Id}}'
docker run --rm --init --pull=never --network none --cap-drop ALL --security-opt no-new-privileges \
  --mount "type=bind,src=$PWD,dst=/lab,readonly" \
  --env QUILLO_ISOLATED_LAB=1 --env ROS_DOMAIN_ID=187 --env ROS_LOCALHOST_ONLY=1 \
  --env E1_DEBUG --env E1_CASE --env E1_CASES --env E1_REPEATS --env PYTHONDONTWRITEBYTECODE=1 --entrypoint /bin/bash "$image" -c '
set -euo pipefail
cd /lab
python3 -m unittest discover -s tests -p test_e1.py -v
python3 -m unittest discover -s tests -p test_timing.py -v
python3 -m unittest discover -s tests -p test_semantic_closure.py -v
python3 -m unittest discover -s tests -p test_clock_loss_review.py -v
python3 -m unittest discover -s tests -p test_clock_routes.py -v
c++ -std=c++17 -Wall -Wextra -Werror canonical_oracle.cpp -lcrypto -o /tmp/canonical_oracle
/tmp/canonical_oracle > /tmp/canonical_vectors.json
python3 check_canonical.py /tmp/canonical_vectors.json
python3 test_private_linux.py -v
c++ -std=c++17 -O2 -Wall -Wextra -Werror virtual_watchdog.cpp -o /tmp/quillo_watchdog
python3 process_lab.py
'
