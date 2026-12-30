# Wi-Fi network for the robot: what was measured and what to configure

> **Evidence — 24 Dec 2026.** Measured link baseline; reuse the methods, not an assumption that Turtle Duo meets its link or safety targets. See [the current project direction](../../README.md).

## TL;DR

Historical Wi-Fi tests strongly implicate the Mac's wireless peer-to-peer technology (AWDL) in periodic latency spikes. Rare stalls persisted; current distributed-runtime reliability requires new tests.

## Original dated record — preserved

The sections below retain their original scope, assumptions, instructions and results. “Current”, “first version”, “next” and any purchase/deployment gates refer to that earlier design or test date. They do not authorize a Turtle Duo task. Use the [current Turtle Duo baseline](turtle-duo.md) and its canonical block references; preserve every historical FAIL and limitation.

Later [E2 root-cause analysis](../software/turtle-duo-e2-root-cause-analysis.md) and [typed Pi/edge timing evidence](../software/turtle-duo-e2-authority-integration.md) distinguish additional queue, clock and runtime mechanisms. The earlier AWDL attribution, watchdog assumptions and proposed network checklist below are retained observations/proposals for their original setup, not a current guarantee or configuration instruction.

Why the home Wi-Fi gave latency spikes between the Mac and the Pi, what fixed it for the tests, and the checklist for the dedicated robot network. Complements the "Home router" row and open point 2 of [`compute-topology.md`](historical/compute-topology.md) and the Network section of [`iphone-head-sensors.md`](../design/historical/iphone-head-sensors.md#network).

**Status:** measured on 16–17 December 2026 on one home network, one Mac and one Pi. The cause is strongly supported for this setup (one measurement per condition, not repeated); the fix on the router is **not yet applied or tested**. No SSID, address or password appears here or should be added.

## Finding

Between the MacBook Pro (host) and the Raspberry Pi 4 (onboard computer), 20 Hz traffic showed a latency spike of about 100 ms **every 0.5 s**, with a good median (16 ms) and no loss. The cause was **AWDL** on the Mac, not the Pi, ROS 2, zenoh or Docker.

AWDL (Apple Wireless Direct Link) is the peer-to-peer Wi-Fi mode that AirDrop, Handoff, Universal Clipboard, AirPlay and Sidecar use. While it is active, the Mac leaves its home channel at regular intervals to visit the AWDL channels (the `Channel Sequence` of this Mac showed 149 and 44 on 5 GHz and 6 on 2.4 GHz). The radio is away from the access point for those windows, and packets wait. The home router was on 5 GHz channel 112 (a DFS channel, 80 MHz), so every hop was a real channel change. Moving the router to one of those channels was expected to reduce the effect; a first 20-second test on channel 44 did not remove it (see the table). The reason is in `wdutil`: with the router on channel 44, the `Channel Sequence` of AWDL still had slots on channels 149 and 6 (and 44), so the Mac keeps leaving the home channel. The channel of the router cannot stop those visits.

How it was isolated, step by step, each with a ping every 50 ms (400 packets, `sudo ping -i 0.05 -c 400`):

| Path and condition | Mean | Max | Std dev |
| --- | --- | --- | --- |
| Mac → Pi, AWDL on | 20.7 ms | 122 ms | 22.9 ms |
| Mac → Pi, AWDL on, Pi Wi-Fi power save off | 20.7 ms | 152 ms | 23.5 ms |
| Mac → Pi, one `ifconfig awdl0 down` (macOS had re-enabled AWDL) | 22.5 ms | 186 ms | 30.8 ms |
| Pi → router | 6.4 ms | 38 ms | 3.8 ms |
| Mac → router | 14.8 ms | 110 ms | 22.0 ms |
| **Mac → Pi, AWDL held down in a loop** | **12.6 ms** | **67 ms** | **7.9 ms** |
| Mac → Pi, router on channel 44, AWDL on (one run) | 18.4 ms | 112 ms | 18.7 ms |
| Mac → Pi, router on channel 44, AWDL held down (one run) | 10.8 ms | 55.5 ms | 5.1 ms |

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

A **second 1-hour run under the same conditions** (channel 112, AWDL held down, Mac idle, the next night) reproduced the structure but not the timing. Baseline again good: RTT p50 / p95 / p99 of 15 / 29 / 44 ms. Two bad episodes, both in the second quarter of the run (local time about 01:22 and 01:33; the first run's were about 01:55 to 02:00 and 02:27, so they are not at a fixed time of the night): a stall of about 2.1 s with 13 lost round trips (the Pi saw a 943 ms hole in the arrivals, so the way up was affected) and one of about 1.7 s with 5 lost (the Pi saw regular arrivals, so the way back). The sender stayed regular (at most 60 ms between sends) in both. Totals: 18 lost round trips (0.03 %, longest burst 7), longest time without an echo 2,067 ms. Across the two hours, every hour of channel 112 had one or two degraded episodes of 0.5 to 2 s, in both directions, with a clean baseline between them; the baseline is not the problem, the episodes are, and they do not depend on the Mac sender.

Two **1-hour runs on channel 44** (router fixed on it, AWDL held down, Mac idle; Mac and Pi confirmed on channel 44 at the start and the Pi again at the end) gave the same baseline as channel 112: RTT p95 of 32 and 23 ms, p99 of 49 and 43 ms, and no lost round trips. They still had **four to five stalls over 250 ms per hour** (echoes delayed by 0.3 to 1.0 s for a fraction of a second to a second), with the longest time without an echo at 750 and 994 ms, against 508 and 2,067 ms on channel 112. The 2 s stall and the lost round trips of the second channel-112 hour did not appear. In some stalls the Pi measured holes of 300 to 560 ms in the arrivals (the way up) and in others regular arrivals (the way back), and the sender stayed regular (at most 63 ms between sends). With two hours per channel, the lower worst stall on channel 44 is within what two hours can vary; the safe reading is that **the channel does not remove the episodes**, not that it makes them smaller. The proposed criterion of 250 ms without an echo fails in all four hours.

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
2. **Fixed channel 149 or 44**, not "auto" and not a DFS channel (52–144). Those two are the 5 GHz channels AWDL visits; do not count on that to make AWDL harmless (a first test on channel 44 with AWDL on still showed a standard deviation of 18.7 ms against 7.9 ms with AWDL held down). A DFS channel can also be vacated by the router at any time when it detects radar, which would drop the robot link without warning. Two 1-hour runs on channel 44 still showed four to five stalls over 250 ms per hour, so the channel alone did not remove them.
3. **Check the router supports the channel and width** (20, 40 or 80 MHz on 149; both iPhones are 802.11ac and handle 80 MHz). If it supports only one of the two channels, use it.
4. **Verify with AWDL left on** (the normal state): `sudo ping -i 0.05 -c 400` Mac → router and Mac → Pi; the AWDL-held-down case is the reference (standard deviation 7.9 ms). First result on channel 44: 18.7 ms, so moving the router did not make AWDL harmless. `sudo wdutil info` shows the channels AWDL follows (`Channel Sequence`); with the router on channel 44 it still included 149 and 6, so the Mac keeps leaving the home channel. AWDL stays a risk for any Mac host: hold it down during robot tests, or use a host that does not run it (a wired mini-PC).
5. **Repeat the 20 Hz probe matrix** in [`apps/ros2-link`](../../apps/ros2-link/README.md) and compare with the table above.
6. **Update the local setup note** (the private development setup note) with the channel and the date, not the SSID name.

## Open points

- **Bad episodes of a few minutes with stalls up to about 0.5 s (1 hour run), and rare stalls up to 1.6 s (earlier 5-minute runs).** The episodes did not repeat at the same clock time in two nights, which makes a fixed nightly task of the router less likely. Check the router log for channel changes, radar (DFS) events or scheduled tasks around the times of the episodes (the CSV file name is in UTC; local time is one hour later in winter). The 1-hour run on a fixed non-DFS channel (44) was done twice and the episodes persisted, so the DFS channel is not their cause, or not the only one. A scan of the surroundings with the Mac's Wireless Diagnostics (19 December) found no other network on channel 44 (it recommended 161), so co-channel interference from neighbouring networks does not explain the stalls there. The remaining candidates are the radio of the Pi, the access point and the radio of the Mac. A host on Ethernet takes the Mac out of the path; a long ping from the Pi to the router, logged with timestamps and compared in time with the probe's stalls, shows whether the Pi side alone has them. Use `caffeinate -dims` during runs.
- **Whether the robot can live with it.** The pass criteria of the probe (p95 100 ms, p99 250 ms, longest time without an echo 250 ms) are proposals, not requirements. Derive the real limit from the behaviour of the robot: replay the measured traces in the phase 1 simulation ([`apps/ros2-link`](../../apps/ros2-link/README.md#replaying-the-real-link-in-the-simulation-phase-1)) and note the delay at which Nav2 degrades, then set the stop timeouts and the acceptable number of stops per hour from that. One 0.5 s stall per hour is at the edge of the ESP32 watchdog, and the design stops without automatic resume on any link loss ([`compute-topology.md`](historical/compute-topology.md#end-to-end-paths)). Decide, with the numbers from the non-DFS run, whether that needs a longer watchdog on the body side, an automatic resume with limits, or only a better channel.
- Whether Wi-Fi power save on the Pi matters with sparse traffic (a stop command after seconds of silence). Test it with a packet every 2 s, not at 20 Hz, before leaving it on or off for good.
- Whether a wired host fixes all of this: if the host or a mini-PC is on Ethernet, the Mac's radio leaves the path and only the Pi's Wi-Fi hop remains (clean in these tests). Compare once with a USB-C Ethernet adapter.
- Behaviour with the iPhones on the same SSID (each adds its own Wi-Fi hop through the same access point).

## Applicability to industrial Physical AI

- **Bisect the path before tuning the stack.** The same spike pattern in ICMP, ROS 2 and zenoh pointed at the radio in minutes; three pings (to the peer, to the gateway from each end) separate "my software" from "my network" without touching either.
- **Client radios share time.** A laptop is not a quiet endpoint: AWDL, Bluetooth and background scans take airtime from the link. A latency budget for a fleet of mobile devices has to include the host's other radio duties, not only the access point.
- **Report the tail, not the mean.** The mean was 12 to 21 ms in every case; the spikes and the standard deviation told the story. Pass criteria for control links belong on p95 and p99.
