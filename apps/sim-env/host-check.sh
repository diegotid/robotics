#!/usr/bin/env bash
# Read-only inventory of the Mac side: Colima, Docker, VM resources, images and running containers.
# It changes nothing. Run it on the Mac (not in a container) BEFORE deciding on a resize, so you can
# see which containers a restart would kill. Output is also saved to results/host-check.txt.
set -uo pipefail

here="$(cd "$(dirname "$0")" && pwd)"
mkdir -p "$here/results"
exec > >(tee "$here/results/host-check.txt") 2>&1

section() { printf '\n== %s ==\n' "$1"; }

section "tools"
for t in colima docker limactl; do
  printf '%s: ' "$t"; command -v "$t" || echo "not found"
done
colima version 2>&1 | head -3
docker --version 2>&1

section "colima"
colima list 2>&1
colima status 2>&1 | head -5

section "docker VM resources (what containers can use)"
docker info --format 'CPUs: {{.NCPU}}  memory: {{.MemTotal}} bytes  arch: {{.Architecture}}  os: {{.OperatingSystem}}' 2>&1
docker run --rm --entrypoint df robotics/ros2-mac:jazzy -h / 2>&1 | tail -2 \
  || echo "(df inside the base image failed: is robotics/ros2-mac:jazzy built?)"

section "docker disk use"
docker system df 2>&1

section "images"
docker image ls --format '{{.Repository}}:{{.Tag}}  {{.Size}}' 2>&1 | grep -E 'robotics/|^REPOSITORY' \
  || echo "no robotics/* image yet"

section "running containers (a Colima restart would kill these)"
docker ps --format '{{.Names}}  {{.Image}}  up {{.RunningFor}}' 2>&1
[[ -z "$(docker ps -q 2>/dev/null)" ]] && echo "none"

section "Mac free disk (the VM disk lives here)"
df -h / | tail -1

cat <<'EOF'

== proposal (NOT executed) ==
The VM is probably too small for Gazebo + Nav2 + a build: the image layers alone are several GB and
llvmpipe renders on the CPU. A resize restarts the VM and kills running containers, so do it only
when no link measurement is running:

  colima stop
  colima start --cpu 4 --memory 8 --disk 40

Check `colima start --help` first: depending on the Colima version the disk can only grow, never shrink.
EOF
