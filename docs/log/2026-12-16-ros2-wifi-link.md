# ROS 2 link between the Pi and the Mac over Wi-Fi (Dec 16th 2026)

> **Evidence — 24 Dec 2026.** Dated link experiment; not a Turtle Duo runtime or safety acceptance test. See [the current project direction](../../README.md).

[Index](README.md) · Previous: [Compute thermal and power check](2026-12-15-pi-case-power.md) · Next: [The base navigates in simulation on the Mac](2026-12-20-base-simulation.md)

**Variant:** T · **Hardware:** Raspberry Pi 4 Model B, 2 GB, Ubuntu Server 24.04 (64-bit), 32 GB microSD, and a MacBook Pro M1 Pro as the host · **Status:** done for discovery and message delivery; latency, loss and autostart not yet measured

## TL;DR

16 Dec milestone: ROS 2 messages successfully crossed the Pi–Mac Wi-Fi link using Zenoh; this initial connectivity check did not qualify latency, loss or autostart.

## Original dated record — preserved

This entry records that milestone, including the next steps known then. It is not a live implementation or acceptance checklist; consult the [current Turtle Duo roadmap](../platform/turtle-duo-roadmap.md) for present gates and status. Original observations and media below are unchanged.

## Goal

Check that the Mac can exchange ROS 2 messages with the Pi over Wi-Fi. The bill of materials lists this as an open risk before buying block B: Docker on macOS does not expose the host network as Linux does, and multicast DDS discovery may fail over Wi-Fi ([`bom.md`](../platform/historical/bom.md)). The test needs a topic published on the Pi to reach a listener running on the Mac.

## What was done

I installed Ubuntu Server 24.04 (64-bit) on the microSD with the Raspberry Pi Imager, with the hostname, user, Wi-Fi and SSH set in the imager, and worked from the Mac over SSH. After the update and a 2 GB swap file, I installed ROS 2 Jazzy (`ros-base`) and the demo nodes. With the two demo nodes running, the Pi used about 450 MiB of its 1.8 GiB, with 1.4 GiB available.

Instead of the default DDS multicast discovery, I used `rmw_zenoh_cpp` (version 0.2.13 on both sides). The Pi runs the zenoh router (`rmw_zenohd`) and a talker. The Mac side is a ROS 2 Jazzy container, started with Colima instead of Docker Desktop. It runs a listener whose zenoh session file points at the router on the Pi.

The first attempts failed in three separate ways, and I fixed each in turn:

1. The ROS 2 packages did not install, because the apt sources of the image contained only the `noble` and `noble-security` suites. A library installed from the missing updates suite blocked a development package. Adding the `noble-updates` suite fixed it.
2. With the default session mode (`peer`), the container connected to the router but listed only its own topics. Setting the session mode to `client` made `/chatter` appear.
3. The listener then printed a zenoh error about rejected timestamps. Zenoh drops messages whose timestamp differs by more than 500 ms from the local clock, and the Pi was about 1.4 s behind the Mac. The Pi was syncing with a local time server (stratum 10, jitter above 800 ms). Installing `chrony`, so the Pi syncs with internet time servers, fixed the offset.

## Result

After the three fixes, the listener on the Mac receives the "Hello World" messages that the talker publishes on the Pi, over Wi-Fi. The router showed two connections, one local and one from the Mac. This closes the discovery risk in [`bom.md`](../platform/historical/bom.md) for variant T: the Mac can act as the ROS 2 host of the Pi.

<p align="center">
  <img src="media/2026-12-16-ros2-listener.svg" alt="Terminal on the Mac inside the ROS 2 container, showing the listener receiving Hello World messages from the Pi" width="620">
</p>

*Reproduction of the listener output on the Mac (a drawn illustration, not a raw screenshot; the message numbers and times are illustrative).*

The setup that worked:

| Part | Choice |
| --- | --- |
| Middleware | `rmw_zenoh_cpp` 0.2.13, router on the Pi |
| Pi sessions | Default configuration, connected to the local router |
| Mac session | Container with `mode: "client"` and the router address of the Pi |
| Clocks | `chrony` on the Pi; the clocks must agree within 500 ms |

## Problems

The ROS 2 environment on the Mac is a throwaway container, so the packages and the session file are lost when it closes. The router and the talker run in two terminals and stop when the SSH session ends. A warning about a "scouted peer" with a loopback address appears in the logs; it did not affect delivery. I have not yet measured latency or message loss at the rate the base needs.

## Next step

Measure latency and message loss at about 20 Hz, the rate planned for `/cmd_vel`. Save the Mac environment as an image or a script. Run the router and the first driver nodes on the Pi as services that start at boot. Repeat the memory and power measurements with the lidar and the camera connected.

## References

- [`bom.md`](../platform/historical/bom.md): pending verifications of the host network
- [`compute-topology.md`](../platform/historical/compute-topology.md): where each function runs
- [`custom-base.md`](../platform/historical/custom-base.md): compute variants and architecture
