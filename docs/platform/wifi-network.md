# Wi-Fi network for the robot: what was measured and what to configure

Why the home Wi-Fi gave latency spikes between the Mac and the Pi, what fixed it for the tests, and the checklist for the dedicated robot network. Complements the "Home router" row and open point 2 of [`compute-topology.md`](compute-topology.md) and the Network section of [`iphone-head-sensors.md`](../design/iphone-head-sensors.md#network).

**Status:** measured on 16–17 December 2026 on one home network, one Mac and one Pi. The cause is strongly supported for this setup (one measurement per condition, not repeated); the fix on the router is **not yet applied or tested**. No SSID, address or password appears here or should be added.

## Finding

Between the MacBook Pro (host) and the Raspberry Pi 4 (onboard computer), 20 Hz traffic showed a latency spike of about 100 ms **every 0.5 s**, with a good median (16 ms) and no loss. The cause was **AWDL** on the Mac, not the Pi, ROS 2, zenoh or Docker.

AWDL (Apple Wireless Direct Link) is the peer-to-peer Wi-Fi mode that AirDrop, Handoff, Universal Clipboard, AirPlay and Sidecar use. While it is active, the Mac leaves its home channel at regular intervals to visit the AWDL channels (the `Channel Sequence` of this Mac showed 149 and 44 on 5 GHz and 6 on 2.4 GHz). The radio is away from the access point for those windows, and packets wait. The home router was on 5 GHz channel 112 (a DFS channel, 80 MHz), so every hop was a real channel change. With the Mac and the router on the same channel as an AWDL channel, there is nothing to hop to (not yet tested, see the checklist).

How it was isolated, step by step, each with a ping every 50 ms (400 packets, `sudo ping -i 0.05 -c 400`):

| Path and condition | Mean | Max | Std dev |
| --- | --- | --- | --- |
| Mac → Pi, AWDL on | 20.7 ms | 122 ms | 22.9 ms |
| Mac → Pi, AWDL on, Pi Wi-Fi power save off | 20.7 ms | 152 ms | 23.5 ms |
| Mac → Pi, one `ifconfig awdl0 down` (macOS had re-enabled AWDL) | 22.5 ms | 186 ms | 30.8 ms |
| Pi → router | 6.4 ms | 38 ms | 3.8 ms |
| Mac → router | 14.8 ms | 110 ms | 22.0 ms |
| **Mac → Pi, AWDL held down in a loop** | **12.6 ms** | **67 ms** | **7.9 ms** |

Reading it: the same spikes appear with plain ICMP, so the software stack is not involved; the Pi to router path is clean and the Mac to router path is not, so the Mac side is the one; holding AWDL down is the only change that improved it. The Pi's power save made no difference at 20 Hz (it was not tested with sparse traffic). Radio quality was good on both sides (Mac: −53 dBm, noise −89 dBm; Pi: −60 dBm, 260–325 Mbit/s), so this is not a coverage problem.

The same comparison with the 20 Hz ROS 2 probe (`apps/ros2-link`, Mac container to Pi, `reliable`, 5 minutes each):

| | AWDL on | AWDL held down |
| --- | --- | --- |
| RTT p50 / p95 / p99 | 17 / 97 / 113 ms | 16 / **32** / 123 ms |
| Spikes of 60–250 ms | 728 (2.4 per second) | **53** (0.18 per second) |
| Stalls over 250 ms without an echo | 1 (1.4 s) | 3 (0.3 to 1.6 s; two over 500 ms) |
| Longest time without an echo | 1,422 ms | 569 ms |
| Lost round trips | 17 (0.28 %, queue overflow during the stall) | 0 |

AWDL explains the periodic spikes and most of the tail. It does **not** explain the rare stalls of several hundred milliseconds: they remain with AWDL held down (about one every two minutes in the second run, three events, so not a proven period). Two of them exceed the ~500 ms ESP32 watchdog, so with the real robot they would stop it.

A third 5-minute run with AWDL held down and the Mac left idle, with the probe that also records the time between pings on the Pi's clock, was much cleaner: RTT p50 / p95 / p99 of 16 / 28 / 44 ms, maximum 145 ms, no event over 250 ms, longest time without an echo 226 ms, no loss; every criterion passed. The few samples over 100 ms fall in two windows of about one second in which the **sender itself** paused (gaps of 90 to 141 ms between its own sends) and the Pi measured the same holes in the arrivals, so they come from the Mac or its container, not from the radio. The three stalls of the previous run did not recur. One run per condition is not enough to say which of the two is typical; see the open points.

A **1-hour run** (72,000 pings, AWDL held down, Mac idle, caffeinated) settled the picture. Baseline: RTT p50 / p95 / p99 of 16 / 34 / 53 ms, no loss, and about 25 samples over 60 ms per 10 minutes. On top of that baseline there were **two bad episodes**: about 5 minutes (minutes 26 to 31 of the run) with 11 of the 12 events over 250 ms and the longest stalls without an echo (508 and 431 ms), and a short one near minute 58 (five stalls of 240 to 380 ms). In every episode the sender stayed regular (at most 84 ms between its own sends), so the Mac was not the cause this time. The Pi-side gap shows both directions affected: most stalls with regular arrivals on the Pi (the way back, Pi to Mac) and one 549 ms hole in the arrivals (the way up). Both directions failing together points at the radio environment (interference, the router or the channel), not at the software of either machine. This is a hypothesis: the router log was not checked.

## Working around it during tests

AWDL cannot be turned off for good without losing functions, and macOS re-enables it by itself. Hold it down only while measuring or running the robot, and give the functions back afterwards:

```sh
# Terminal 1: keep AWDL down (macOS brings it back within seconds otherwise)
while true; do sudo ifconfig awdl0 down; sleep 1; done
# Stop with Ctrl+C, then:
sudo ifconfig awdl0 up
```

While it is down, AirDrop, Handoff, Universal Clipboard (not iCloud-based: it relies on Handoff), AirPlay between devices and Sidecar do not work. iCloud Drive, Photos, Messages and mail do, because they go over the normal Wi-Fi to the internet. Bluetooth is not affected. To check it from the Mac, `sudo wdutil info` lists a `Channel Sequence` with several channels when AWDL is hopping; it should show only the home channel when it is held down.

## To do when the dedicated robot network is configured

1. **Dedicated SSID on 5 GHz**, no client isolation, mDNS/Bonjour allowed (already required by `iphone-head-sensors.md`).
2. **Fixed channel 149 or 44**, not "auto" and not a DFS channel (52–144). Those two are the 5 GHz channels AWDL visits, so a Mac on one of them does not have to leave it. A DFS channel can also be vacated by the router at any time when it detects radar, which would drop the robot link without warning.
3. **Check the router supports the channel and width** (20, 40 or 80 MHz on 149; both iPhones are 802.11ac and handle 80 MHz). If it supports only one of the two channels, use it.
4. **Verify with AWDL left on** (the normal state): `sudo ping -i 0.05 -c 400` Mac → router and Mac → Pi; the standard deviation should be a few ms, like the AWDL-held-down case (7.9 ms). Run `sudo wdutil info` and confirm the channel sequence no longer leaves the home channel. If not, AWDL stays a risk for any Mac host.
5. **Repeat the 20 Hz probe matrix** in [`apps/ros2-link`](../../apps/ros2-link/README.md) and compare with the table above.
6. **Update the local setup note** (`docs/software/dev-environment.local.md`) with the channel and the date, not the SSID name.

## Open points

- **Bad episodes of a few minutes with stalls up to about 0.5 s (1 hour run), and rare stalls up to 1.6 s (earlier 5-minute runs).** Check the router log for channel changes, radar (DFS) events or scheduled tasks around the times of the episodes (the CSV file name is in UTC; local time is one hour later in winter). Then repeat the 1-hour run with the router on a fixed non-DFS channel (149 or 44) and compare episodes and baseline. If the episodes persist there, try the host on Ethernet, which takes the Mac's radio out of the path. Use `caffeinate -dims` during runs.
- **Whether the robot can live with it.** The pass criteria of the probe (p95 100 ms, p99 250 ms, longest time without an echo 250 ms) are proposals, not requirements. Derive the real limit from the behaviour of the robot: replay the measured traces in the phase 1 simulation ([`apps/ros2-link`](../../apps/ros2-link/README.md#replaying-the-real-link-in-the-simulation-phase-1)) and note the delay at which Nav2 degrades, then set the stop timeouts and the acceptable number of stops per hour from that. One 0.5 s stall per hour is at the edge of the ESP32 watchdog, and the design stops without automatic resume on any link loss ([`compute-topology.md`](compute-topology.md#end-to-end-paths)). Decide, with the numbers from the non-DFS run, whether that needs a longer watchdog on the body side, an automatic resume with limits, or only a better channel.
- Whether Wi-Fi power save on the Pi matters with sparse traffic (a stop command after seconds of silence). Test it with a packet every 2 s, not at 20 Hz, before leaving it on or off for good.
- Whether a wired host fixes all of this: if the host or a mini-PC is on Ethernet, the Mac's radio leaves the path and only the Pi's Wi-Fi hop remains (clean in these tests). Compare once with a USB-C Ethernet adapter.
- Behaviour with the iPhones on the same SSID (each adds its own Wi-Fi hop through the same access point).

## What carries over to work

- **Bisect the path before tuning the stack.** The same spike pattern in ICMP, ROS 2 and zenoh pointed at the radio in minutes; three pings (to the peer, to the gateway from each end) separate "my software" from "my network" without touching either.
- **Client radios share time.** A laptop is not a quiet endpoint: AWDL, Bluetooth and background scans take airtime from the link. A latency budget for a fleet of mobile devices has to include the host's other radio duties, not only the access point.
- **Report the tail, not the mean.** The mean was 12 to 21 ms in every case; the spikes and the standard deviation told the story. Pass criteria for control links belong on p95 and p99.
