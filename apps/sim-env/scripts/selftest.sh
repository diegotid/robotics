#!/usr/bin/env bash
# Fast checks of the helper code itself, with no simulator and no ROS (standard library only).
# They show that the parsers and generators behave on synthetic input; they say nothing about
# Gazebo, MuJoCo, Nav2 or link_replay.py with a real ROS 2. Works on any machine with Python 3:
#   apps/sim-env/scripts/selftest.sh
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
root="$(dirname "$here")"
tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"' EXIT

echo "worlds: every variant is well-formed XML"
for v in empty lidar lidar_camera; do
  for e in ogre2 ogre; do
    python3 "$root/worlds/make_world.py" "$v" --engine "$e" >"$tmp/w.sdf"
    python3 -c "import sys, xml.etree.ElementTree as E; E.parse(sys.argv[1])" "$tmp/w.sdf"
    ! grep -q '@' "$tmp/w.sdf" || { echo "unfilled marker in $v/$e"; exit 1; }
  done
done
python3 "$root/worlds/make_world.py" empty | grep -q 'type="gpu_lidar"' && { echo "empty has a lidar"; exit 1; }
python3 "$root/worlds/make_world.py" lidar | grep -q 'type="camera"' && { echo "lidar has a camera"; exit 1; }
python3 "$root/worlds/make_world.py" lidar_camera | grep -q 'type="camera"'
echo "  ok"

echo "gz_tools scan: synthetic LaserScan dump with walls at 3.0 m ahead and 2.0 m to the left"
python3 - "$tmp/scan.txt" <<'EOF'
import math, sys
n, amin = 360, -3.14159
step = 2 * 3.14159 / n
lines = [f"angle_min: {amin}", f"angle_step: {step}"]
for i in range(n):
    a = amin + i * step
    r = float("inf")
    if math.cos(a) > 1e-6: r = min(r, 3.0 / math.cos(a))
    if math.sin(a) > 1e-6: r = min(r, 2.0 / math.sin(a))
    lines.append(f"ranges: {r if math.isfinite(r) and r < 12 else 'inf'}")
open(sys.argv[1], "w").write("\n".join(lines) + "\n")
EOF
python3 "$here/gz_tools.py" scan <"$tmp/scan.txt"
sed -i 's/^ranges: 3\.0.*/ranges: 5.0/' "$tmp/scan.txt"
if python3 "$here/gz_tools.py" scan <"$tmp/scan.txt" >/dev/null; then echo "  a wrong scan was accepted"; exit 1; fi
echo "  ok (and a wrong scan is rejected)"

echo "ros_png: PNG writer produces a valid file"
python3 - "$here" "$tmp/t.png" <<'EOF'
import sys, struct, zlib
sys.path.insert(0, sys.argv[1])
import ros_png
ros_png.write_png(sys.argv[2], 4, 2, bytes([255, 0, 0] * 4 + [0, 0, 255] * 4))
d = open(sys.argv[2], "rb").read()
assert d[:8] == b"\x89PNG\r\n\x1a\n"
w, h = struct.unpack(">II", d[16:24]); assert (w, h) == (4, 2)
i = d.index(b"IDAT"); n = struct.unpack(">I", d[i - 4:i])[0]
raw = zlib.decompress(d[i + 4:i + 4 + n]); assert len(raw) == 2 * (1 + 12)
EOF
echo "  ok"

echo "replay_check: expected-delay maths against link_model (constant 100 ms; baseline trace)"
replay_dir="$root/../ros2-link/replay"; [[ -d /opt/replay ]] && replay_dir=/opt/replay  # in the image
python3 - "$replay_dir" <<'EOF'
import sys
sys.path.insert(0, sys.argv[1])
from link_model import Constant, LinkModel, Trace
m = LinkModel(Constant(100))
assert all(abs((m.schedule(k / 20) - k / 20) - 0.1) < 1e-9 for k in range(100))
t = Trace.load(sys.argv[1] + "/traces/wifi-ch112-baseline.csv", start_s=0, window_s=30)
m = LinkModel(t)
d = sorted((m.schedule(k / 20) - k / 20) * 1000 for k in range(int(2 * t.loop_len_s * 20)))
print(f"  baseline window 30 s: loop {t.loop_len_s:.2f} s, expected one-way p50 {d[len(d)//2]:.1f} ms, max {d[-1]:.1f} ms")
EOF
echo "all self-tests passed"
