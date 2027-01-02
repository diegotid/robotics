# ros2-link

> **Current — 24 Dec 2026.** Reusable link tools and reproduction instructions; previous experiments are evidence, not new runtime or safety specifications. See [the Turtle Duo experiment plan](../../docs/software/turtle-duo-inference-experiments.md) for new E2 gates.

## TL;DR

Tools measure ROS 2 message latency and loss between the Raspberry Pi and Mac, reproduce the network setup and replay traces. Earlier tests do not establish current runtime reliability.

Reusable tools for the ROS 2 link between the Raspberry Pi and the edge host over Wi-Fi with `rmw_zenoh` (first measured under the historical variant T): measure latency and loss at 20 Hz, keep the Mac environment as an image, and run the zenoh router as a boot service on the Pi.

**Status:** the probe, the Mac image (built and run under Colima on an M1 Pro, rmw_zenoh 0.2.13 on both sides) and the router service on the Pi 4 have run on the real hardware. Measurements and findings (AWDL on the Mac, a degraded period on channel 112, proposed criteria) are in [`wifi-network.md`](../../docs/platform/wifi-network.md); they come from one home network and one pair of machines. **Verified since:** after the Pi rebooted by itself, the router service was running without anything started by hand, and the Mac container connected through it (the overnight runs received all their echoes). **Not verified here:** `replay/link_replay.py` with a real ROS 2 (it was tested only against a stand-in for `rclpy`, plus unit tests of the link model; the simulation spike in `apps/sim-env` reports a run in the container).

| Folder | Runs on | What |
| --- | --- | --- |
| [`pi/`](pi) | Pi | `robot-zenohd.service` (router at boot), installer, `wifi-snapshot.sh` |
| [`docker/`](docker) | Mac | Image (ROS 2 Jazzy, `rmw_zenoh`, probe), build and run scripts, version check |
| [`probe/`](probe) | Both | `latency_probe.py` (`echo` on the Pi, `ping` on the Mac), `probe_stats.py` and `analyze.py` |
| [`replay/`](replay) | Mac | `link_replay.py`: makes a topic behave like the measured Wi-Fi link, for the simulation; two recorded traces |
| [`tests/`](tests) | Mac | Unit tests of the statistics (no ROS needed) |
| `results/` | Mac | CSV and JSON of each run (the CSVs are not tracked by Git) |

## 1. Router as a service on the Pi

**Reproduction scope:** the setup/reboot commands below document the original bench service and remain reusable only within an explicitly authorized configuration task. This documentation update does not install, reboot or reconfigure anything. Later [E2 typed integration/timing](../../docs/software/turtle-duo-e2-authority-integration.md) keeps B OPEN / NO-GO. Generic RTT/loss/echo characterization is not a substitute for real valid-permit, lease, trust/recovery and resource qualification under [E2-FLOW-1](../../docs/software/turtle-duo-e2-flow-review.md).

Copy `pi/` and `probe/` to the Pi (`scp -r pi probe <user>@<pi>:~/ros2-link/`), stop any router running in an SSH terminal, then:

```sh
cd ~/ros2-link/pi
sudo ./install-router-service.sh
systemctl status robot-zenohd        # active (running)
ss -ltn 'sport = :7447'              # listening
```

Design choices, so they can be challenged:

- **No `network-online.target`.** The router listens on every address, so it can start before Wi-Fi is up; waiting would only slow the boot of a Wi-Fi-only Pi.
- **Always restarts, no start limit,** capped at 256 MB so a fault cannot starve the 2 GB board.
- **ROS logs go to RAM** (`/run`), not to the microSD card. Zenoh output is in the journal: `journalctl -u robot-zenohd`.
- **Throwaway user** (`DynamicUser`) with a read-only system. Settings that need a file (a custom router config, `ZENOH_CONFIG_OVERRIDE`) go in `/etc/default/robot-zenohd`.
- **IPv6.** The default router config listens on `tcp/[::]:7447`; on a system without IPv6 it crashes (documented upstream). Ubuntu has IPv6, so the default stays.

Acceptance: `sudo reboot` the Pi, wait, and from the Mac `./run.sh ros2 topic list` shows the Pi's topics with nothing started by hand. The first driver nodes should declare `After=robot-zenohd.service` the same way.

## 2. Mac environment as an image (Colima)

```sh
brew install colima docker
colima start --cpu 2 --memory 4 --disk 20      # once; Apple Silicon runs an arm64 VM
cd apps/ros2-link/docker
./build.sh                                      # image robotics/ros2-mac:jazzy
PI_SSH=<user>@<pi> ./check-versions.sh          # rmw_zenoh must be the same on both sides
ROBOT_HOST=<pi-hostname-or-ip> ./run.sh         # shell with ROS 2 already pointing at the Pi
```

- **No address in the image.** `ROBOT_HOST` is given at run time. `run.sh` resolves a `.local` name on the Mac and passes the IP, because the Colima VM does not resolve mDNS names.
- **Client mode is set by the entrypoint** (`ZENOH_CONFIG_OVERRIDE='mode="client";connect/endpoints=[…]'`). It replaces the hand-edited session file of the first test.
- **Version pin.** `./build.sh --build-arg RMW_ZENOH_VERSION='0.2.13-*'` forces the version the Pi has (0.2.13 at the time of the first test). Without it the build takes what the ROS repository offers today.
- **Keep or move the image:** `docker save robotics/ros2-mac:jazzy | gzip > ros2-mac-jazzy.tar.gz`, and `docker load < …` on another Mac. The Dockerfile is the source of truth; the tarball is only a snapshot.

## 3. Latency and loss at 20 Hz

The probe measures **round trips with the Mac's own monotonic clock**, so it does not depend on the Pi's clock being in sync (the chrony fix is still needed for zenoh's 500 ms timestamp check, but it cannot distort the result). One-way figures are reported only as RTT/2, an estimate that assumes a symmetric path. The RTT includes the Python and `rclpy` time on both ends (a few ms).

On the Pi (terminal 1, or over SSH):

```sh
source /opt/ros/jazzy/setup.bash
export RMW_IMPLEMENTATION=rmw_zenoh_cpp
python3 ~/ros2-link/probe/latency_probe.py echo --reliability reliable
```

On the Mac:

```sh
cd apps/ros2-link/docker
ROBOT_HOST=<pi-hostname-or-ip> ./run.sh probe ping --rate 20 --duration 300 --label "desk, line of sight"
```

Whenever `probe/` changes, copy it to the Pi again (`scp -r probe <user>@<pi>:~/ros2-link/`) and restart the echo there, and rebuild the Mac image (`docker/build.sh`): the probe in the container is a copy. An older echo node still works, but the Pi-side gap in the report then reads `n/a`. Run the echo inside `tmux` so a dropped SSH session does not end a 5-minute measurement.

The `--reliability` option must match on both sides. Each run writes `results/probe-<time>-<reliability>-<bytes>B.csv` (one row per ping) and `.json` (summary and verdict), and exits with 1 if a criterion fails.

Suggested matrix, 5 minutes each after a 5 s warm-up:

| Run | Reliability | Payload | Why |
| --- | --- | --- | --- |
| A | `reliable` | 32 B (header only) | Nav2's default for `/cmd_vel` |
| B | `best_effort` | 32 B | Does dropping instead of waiting help the tail? |
| C | `reliable` | `--payload-bytes 1500` | Size of a lidar scan, flow ⑧ in [`compute-topology.md`](../../docs/platform/historical/compute-topology.md) |
| D | `reliable` | 32 B, **while** the Mac streams something heavy (a video call) | Contention on the same Wi-Fi |
| E | `reliable` | 32 B, 1 hour, `--duration 3600` | Soak: slow degradation, router restarts, power-save effects |

Run `pi/wifi-snapshot.sh` on the Pi before and after each run and keep the output with the results (do not commit it: it holds the SSID). Repeat run A once with Wi-Fi power save off (`sudo iw dev <iface> set power_save off`, not persistent) to see whether it is the cause of any tail; decide on a persistent setting only if it is.

**Unattended runs.** `docker/overnight.sh` chains several long runs (default two of one hour) with AWDL held down on the Mac, `caffeinate` on, and the Mac's Wi-Fi channel written to the label of each run, so a channel change by the router during the night shows. It asks for the sudo password once and, on exit or Ctrl+C, stops the loop and brings AWDL back up. The echo must already be running on the Pi; watch the first minute for `echoes` going up.

```sh
cd apps/ros2-link/docker
ROBOT_HOST=<pi-hostname-or-ip> ./overnight.sh        # HOURS=1 or DURATION=1800 to change it
```

**Proposed pass criteria** (assumptions from `compute-topology.md`, not measured requirements): RTT p95 ≤ 100 ms, p99 ≤ 250 ms, loss ≤ 1 %, no more than 5 consecutive lost pings, and no more than 250 ms without any echo arriving (half the 500 ms ESP32 watchdog). Change them in `DEFAULT_CRITERIA` in `probe/probe_stats.py` and in the topology document together.

**Reading the numbers.** Zenoh runs over TCP here, so with `reliable` a lost Wi-Fi frame shows up as a **latency spike**, not as a missing message; judge the link on p99, max and the **longest time without an echo**, not on loss alone. A stall of more than about a second also makes the QoS queue (depth 10) drop the oldest messages, so a "lost" count in a `reliable` run is usually queue overflow after one stall, not lost packets: look at when the lost pings are, not only at how many. The sender-interval line shows whether the Mac held 20 Hz: if its p99 is well above 50 ms, the generator, not the link, is the bottleneck and the run is not valid. The uplink and downlink loss split is an estimate from the Pi's gap counter.

**Before blaming the stack.** A latency spike every ~0.5 s with a good median was traced to AWDL on the Mac, not to ROS 2 or zenoh. Hold AWDL down while measuring and compare plain `ping` first; the method, the numbers and the fix are in [`wifi-network.md`](../../docs/platform/wifi-network.md).

## Replaying the real link in the simulation (phase 1)

`replay/link_replay.py` sits between two topics and makes them behave as if they crossed the measured Wi-Fi: it delays, drops and holds messages following a trace of the probe's round trips (half the RTT as the one-way delay), or synthetic settings (constant delay, periodic outages). Use it to find, by watching the navigation, how much of this link the robot tolerates, instead of guessing a limit.

| Trace | What it is |
| --- | --- |
| [`replay/traces/wifi-ch112-baseline.csv`](replay/traces/wifi-ch112-baseline.csv) | 5 minutes of the normal behaviour of the 1-hour run (AWDL held down, router on channel 112): p95 28 ms, max 112 ms |
| [`replay/traces/wifi-ch112-bad-episode.csv`](replay/traces/wifi-ch112-bad-episode.csv) | 400 s that contain the degraded period of the same run: stalls up to 549 ms |
| [`replay/traces/wifi-ch112-2s-stall.csv`](replay/traces/wifi-ch112-2s-stall.csv) | 180 s around the worst stall of a second 1-hour run: about 2 s without an echo, 13 round trips lost, the Pi saw a 943 ms hole in the arrivals |
| [`replay/traces/wifi-ch44-1s-stall.csv`](replay/traces/wifi-ch44-1s-stall.csv) | 180 s around the worst stall of a 1-hour run on channel 44: echoes delayed by up to 1.0 s, no loss, the Pi saw a 557 ms hole in the arrivals |

```sh
# Inside the container (probe and link-replay are on the PATH), one instance per direction.
# Commands, host to robot: Nav2 publishes /cmd_vel_nav, the simulated base listens on /cmd_vel
link-replay --in-topic /cmd_vel_nav --out-topic /cmd_vel --trace /opt/replay/traces/wifi-ch112-bad-episode.csv
# Sensors, robot to host (best_effort like a lidar); a second name avoids a clash
link-replay --name link_replay_scan --in-topic /scan_sim --out-topic /scan \
  --type sensor_msgs/msg/LaserScan --best-effort --trace /opt/replay/traces/wifi-ch112-bad-episode.csv
# Synthetic: 100 ms each way and a 2 s outage every minute (the envelope in phases.md)
link-replay --in-topic /cmd_vel_nav --out-topic /cmd_vel --delay-ms 100 --outage-period-s 60 --outage-s 2
```

Useful options: `--start-s` and `--window-s` pick a part of a long trace, `--extra-delay-ms` adds a fixed delay on top, `--outage-mode drop` drops what is sent during an outage instead of holding it, and `--no-loop` holds the last sample instead of repeating the trace. A full list is in `link-replay --help`.

Limits to keep in mind: the delays are wall-clock, so the simulation has to run in real time; half the RTT assumes the way up and the way back are equal (the probe's Pi-side gap showed a stall can be one-sided); and the traces come from a desk measurement, not from the robot on its route, so phase 2 still has to measure the real link. Traces from your own runs can be cut with the same two columns (`t_s,rtt_ms`), or used directly: the loader reads a probe CSV as it is.

## Re-analysing recorded runs

`probe/analyze.py` recomputes the summary and verdict of any CSV (no ROS, runs on the Mac directly) and lists every stall with its time in the run:

```sh
python3 probe/analyze.py results/probe-*.csv
```

## Tests

```sh
cd apps/ros2-link && python3 -m pytest tests
```

They cover the sequence tracker, percentiles, loss bursts, the uplink/downlink split and the verdict, with no ROS install.
