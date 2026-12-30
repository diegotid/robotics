#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python="${PYTHON:-python3}"
"$python" -m lab.manifest
"$python" -m unittest discover -s tests -v
"$python" -m lab.replay_evidence
"$python" -m py_compile ros_roundtrip.py ros_type_checks.py ros_qos_checks.py ros_lifecycle_checks.py process_lab.py atomic_fixture.py private_transport.py check_canonical.py test_private_linux.py
bash -n run_jazzy.sh run_e1.sh
