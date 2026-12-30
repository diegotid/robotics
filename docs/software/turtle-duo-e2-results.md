# Turtle Duo V1 — Phase 3 / E2 runtime and availability lab

**27–28 December 2026 · Matched preflight and available disconnected diagnostic campaign complete · B OPEN / NO-GO.** This is a partial bench-evidence and reproducibility record, not runtime acceptance. [Roadmap](../platform/turtle-duo-roadmap.md), [E2 experiment plan](turtle-duo-inference-experiments.md#3-e0e2-link-runtime-and-pi-resource-qualification), [E1 independent review](turtle-duo-e1-independent-review.md), [safety matrix](../platform/turtle-duo-safety.md), [measurement kit and runbook](../../apps/turtle-duo-e2-lab/README.md).

## TL;DR

Disconnected tests on the real Raspberry Pi and edge computer produced partial resource and network measurements. Delays, failures under load and incomplete authenticated integration mean reliable distributed operation is not yet accepted.

**Later evidence pointer — reviewed 30 December 2026:** this original campaign is preserved below. [RCA](turtle-duo-e2-root-cause-analysis.md), [E2-FLOW-1 adoption/results](turtle-duo-e2-flow-results.md) and [typed integration with v10 timing](turtle-duo-e2-authority-integration.md) subsequently add disconnected work. The initial missing-adapter/access statements below describe their date, not absence of all later implementation. B remains OPEN / NO-GO; A is accepted only for its isolated reference scope, C/D remain OPEN.

## 1. Scope and actual preflight

I authorized disconnected Phase 3/E2 activity, with no actuator serial path, traction or production credentials. The following table records the **initial preparation attempt**, before the continuation below. At that time, physical isolation/compute supply still required my confirmation. No SSH login, remote writes, router/network changes, new packages, VM replacement, phone/charge use, or device/actuator access was performed. No E1 source or evidence was altered. All new code is in a separate E2 preparation directory.

| Check | Observation | Result / limit |
| --- | --- | --- |
| Host | Local ARM64 Darwin; Python 3.9.6; existing Colima/Docker commands present | Observed, not runtime qualification |
| VM/runtime access | `colima status`: not running; Docker API access denied in the current execution context | BLOCKED, no verified image/package version or new ROS graph |
| Host storage | `df -h .`: approximately 16 GiB available, displayed 97% used on data volume | Single observation; avoid new images/downloads; verify VM and host space before long runs |
| Pi physical and access precondition | My confirmation requested for physically isolated, healthy compute-only Pi; existing authorized maintenance endpoint to be confirmed | NOT RUN; no Pi reachability, current OS/RAM/disk/router, temperature or credentials measured |
| Power | My assistance requested for existing USB-C meter | NOT RUN |

The local sandbox also prevents Python's default external bytecode-cache write and direct Docker socket use. Python AST parsing passed for all five preparation modules instead; no permissions changed. Existing link `pytest` suite was not run because pytest is absent from the selected Python; no installation attempted. Dedicated E2 Python standard-library fixture tests: **8/8 PASS** (one local run, Python 3.9.6). This validates limited diagnostic code paths, not ROS delivery or Pi performance.

### Continuation preflight — 27 December 2026

Before any target command, I explicitly confirmed a healthy Pi with case/fans, compute-only power, no ESP/actuator serial connection, no connected or energized traction circuit, continued physical isolation and the already-authorized isolated bench LAN. I supplied the existing maintenance SSH endpoint. These are operator assertions, not sensor measurements. The USB-C meter is **not connected**; current power, minimum voltage, peak and energy measurements remain **PENDING**, without extrapolating earlier power results.

| Check | Observed continuation evidence | Result / limit |
| --- | --- | --- |
| Colima / Docker | Colima active using Virtualization.Framework, aarch64, Docker 29.5.2; current VM has 4 CPUs and 8,308,363,264 bytes RAM | PASS for local access only; no VM/profile change |
| Existing image | `robotics/ros2-mac:jazzy`, Linux arm64; image ID `sha256:2102f8aa1587be1d181a2c841e583be1d1b7126c16bb81b2fb623a1a56f3b117` | Inspected and executed with `--pull=never`; no build, pull or download |
| Image runtime | Ubuntu 24.04.5 LTS, aarch64; ROS Jazzy package prefix available | Host-side runtime observed; exact Pi matches subsequently verified below |
| Image package builds | `ros-jazzy-ros-base` = `0.11.0-1noble.20261106.065144`; `ros-jazzy-rmw-zenoh-cpp` = `0.2.13-1noble.20261105.104459`; `ros-jazzy-rclpy` = `7.1.13-1noble.20261105.191212` | Exact installed versions retained for the required Pi comparison; no assumption from version family alone |
| Storage | Host approximately 14 GiB available, 97% used; container filesystem approximately 85 GiB available | Snapshot only; host and guest figures are distinct; subsequent Pi inventory below observed approximately 22 GiB free |
| E2 local checks | 8/8 fixture unit tests PASS in native Python and 8/8 PASS in the existing Jazzy image; `rclpy` and `std_msgs/String` imports succeed | Two executions per environment, with one saved transcript per environment; Docker checks used `--network none`, read-only source mount and no devices; no ROS link/permit or control-loop qualification |
| Pi maintenance authentication | Two noninteractive `BatchMode=yes`, 10 s connection-timeout preflight attempts, including the retry I requested after enabling the key, returned exit 255, `Permission denied (publickey,password)`. A separate authentication-only diagnostic also returned 255: agent reachable, one key offered, no server acceptance or signing error | Initial **BLOCKED** attempts retained. Access subsequently succeeded after I reported adding the public key to the Pi. The campaign performed no account/authentication provisioning |
| Actual Pi inventory | Raspberry Pi 4 Model B Rev 1.1, aarch64, Ubuntu 24.04.5 LTS; 1,838 MiB MemTotal, about 1,440 MiB available and 22 GiB free disk at preflight; configured 2 GiB swap unused | Read-only inventory snapshot, not sustained resource acceptance |
| Exact Pi package comparison | ROS Base, `rmw_zenoh_cpp` and `rclpy` installed package versions all exactly match the three image builds listed above; Jazzy RMW prefix present | PASS for checked package compatibility, not transport/security acceptance; no installation or upgrade |
| Actual router and compute flags | Router active, `NRestarts=0`, `DynamicUser=yes`, `ProtectSystem=strict`, `MemoryMax=268435456`; existing listener on port 7447 at all interfaces; firmware flags `0x0` | Existing configuration observed on the operator-confirmed isolated bench LAN; no router restart, binding change or ACL qualification |

An initial sandboxed continuation check again reported Colima not running; the authorized check outside that sandbox verified the active runtime. Retain both observations as execution-context evidence, not a VM outage or a Pi runtime FAIL. The earlier preparation's blocked observation is unchanged.

Reproduction: follow the kit's host preflight, add explicit `--pull=never --network none` for image-only package/import checks, then use the explicitly authorized maintenance login for the unchanged read-only Pi checklist. Compare the actual installed package builds before connecting a graph; mismatch or missing runtime is a blocker requiring my review, not permission to install/upgrade. The existing version-check helper's remediation text is not an authorization to rebuild or upgrade. Private run records retain command arguments, exit codes, stdout/stderr, frozen E2/link source copies and SHA-256 manifests, including an E1 preservation snapshot. This continuation performed no E1 edits; the preservation check detected a concurrent E1 README change, retained without reverting it, while the other 60 checked files matched. No private endpoint, identity, raw SSH log or private artifact link is published here.

The first successful SSH preflight stopped at ROS environment setup because the diagnostic script enabled shell `nounset` and the existing setup reads optional unset variables. That partial attempt (exit 1) is retained. Removing `nounset` from the temporary diagnostic script allowed the complete read-only preflight to exit 0; no installed ROS file or runtime configuration changed. Authentication failure and this diagnostic-shell error are not measured resource/link acceptance results. Every earlier FAIL remains intact.

Three router-only 300 s resource repetitions, each after 10 s warmup, completed with exit 0 and exactly 300 samples each. No router stop or OS-only condition is authorized. Transport and surrogate cells follow with the existing image, isolated domain 188, frozen source, current radio settings and synthetic identities only. Incomplete cells remain incomplete; no gate is accepted from a smoke test. The existing link statistics/model regression suite also passed **20/20** using an already-installed Python 3.12.16 / pytest 9.2.0 environment, with no installation or pytest cache writes; this supersedes only the earlier inability to run that suite with the default interpreter.

### Router-only resource baseline

**Observed bench evidence, not B acceptance.** Condition: existing OS/services and router, no deliberately added ROS graph or inference/AV load; operator-confirmed compute-only Pi; one read-only sampler at 1 Hz streamed over SSH. Router service remained running throughout; no reboot or network/power change. Each repetition has a separate 10 s warmup followed by 300 s measurement. Missing router PSS is `null` because the maintenance user cannot read the protected process mapping; no elevated reader was provisioned.

| Repetition | Samples | Min available MiB | Aggregate CPU p95 / max % | Max core CPU % | Max CPU °C | Min disk GiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 300 | 1460.61 | 1.25 / 2.24 | 4.95 | 35.54 | 21.6735 |
| 2 | 300 | 1457.91 | 1.00 / 2.51 | 6.00 | 36.02 | 21.6735 |
| 3 | 300 | 1464.30 | 1.00 / 2.51 | 5.10 | 35.54 | 21.6735 |

All 900 firmware-flag readings were observed and zero; start/end flags were zero, boot identity remained unchanged and router restart count stayed zero. Swap-in, swap-out and OOM-kill counters had zero observed delta in every cell. Sampler scheduling lateness was at most 0.188 ms in these windows. These are 1 s CPU/resource deltas and uncalibrated kernel temperature readings, not a hard-real-time/control-deadline measurement or an externally calibrated thermal bound. Ambient and meter uncertainty are not measured. The baseline does not qualify the lean typed control graph, serial stub, mixed workload, deployed security or one-hour representative soak.

### Transport startup and short smoke evidence

Both runtime interpreters are Python 3.12.3. All traffic below uses the existing router, domain 188 and current radio settings; AWDL was observed active and was not changed. Before/after snapshots across the two awake normal matrices observed Pi Wi-Fi at 5220 MHz, power save on, signal -61 to -56 dBm and reported transmit PHY rates 325–433.3 Mbit/s. These are endpoint snapshots, not continuous RF, packet-capture or throughput measurements; AP/peer identifiers remain private. The 5 s measured smokes, each after 10 s warmup, are diagnostic startup evidence only and do not count as required 300 s repetitions.

| Diagnostic | Retained observation | Disposition |
| --- | --- | --- |
| Original 40 B, 20 Hz BE1 probe | 100 sent, 93 received, loss 7%; RTT p95 48.60 ms / p99 53.15 ms; max no-echo gap 170.29 ms, max reported Pi-arrival gap 161.64 ms | Original verdict **FAIL** on loss >1%; no inference that RTT/2 measures origin age |
| Echo shutdown after intentional timeout | Existing probe raised `RCLError: rcl_shutdown already called` while tearing down the pinned rclpy context; timeout status 124 retained | Teardown defect retained separately from measured traffic; no clean-termination claim or source fix in this campaign |
| Initial synthetic fixture startup | Unshared temporary key source became a directory through the Docker `-v` bind; strict mode-0600 check rejected it before ROS initialization | **BLOCKED / no fixture samples**. No key material was read by that rejected process; criterion not weakened |
| Synthetic BE1 fixture retry | Temporary mode-0600 key outside the repository in the existing shared home, read-only `--mount`; fresh session/key, later deleted. In 5 s: 99 arrivals, 93 valid, six clock rejections; max valid gap 269.70 ms, max admitted age upper 93.68 ms, max observed mapping half-width 8.63 ms; retirement latched; Pi/edge/sampler exit 0 | **FAIL** on valid gap >150 ms. Diagnostic 10 ms timer max gap 12.46 ms is not the integrated control loop. Restored diagnostic validity does not clear retirement |

The failed startup, key-path correction and original verdicts remain in private records. No VM mount/profile change, credential provisioning or timer adjustment was made. Source and temporary key paths remain separate; no production key is used. Normal repetitions subsequently completed as recorded below, with order balanced using seed `20261227`.

### First normal transport windows and host interruption

Two 300 s probe windows completed before the host interruption, with 10 s warmup, current radio settings and no power assertion. Both retain their original **FAIL** verdicts:

| QoS / first window | Sent / received | RTT p95 / p99 ms | Echo loss % | Max no-echo gap ms | Max Pi-arrival gap ms | Sender p99 / max gap ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| R1 | 6000 / 5695 | 49.85 / 107.12 | 5.0833 | 897.62 | 174.11 | 64.07 / 95.23 |
| BE1 | 5980 / 5669 | 47.60 / 97.70 | 5.2007 | 990.87 | 478.04 | 67.42 / 576.63 |

Both meet RTT percentile targets but fail loss, burst and no-echo limits. The BE1 transmitter itself stalled for 576.63 ms, so the end-to-end failure cannot be attributed entirely to Wi-Fi. These are application echo observations, not packet-capture loss or authenticated permit gaps. Keep original generator-cadence metrics and the teardown exception; do not treat imperfect cadence as a qualified constant-rate generator.

The following R10 window crossed a confirmed **host clamshell sleep**, followed by repeated sleep/dark-wake events. Runner UTC progressed by hours while its monotonic elapsed counter advanced only about 30 s at successive wakeups. The controller exceeded its wait bound and an SSH cleanup attempt timed out. Its original probe CSV/JSON remains unchanged, including **FAIL**, 5970 sent / 4606 received, 22.8476% echo loss and 1908.09 ms reported Pi-arrival maximum. It is additionally classified **INCOMPLETE / interrupted**, excluded from stable normal-repetition counts. Its reported monotonic gaps do not bound silence over the wall-clock suspension interval.

After I requested resumption, read-only re-preflight succeeded: same image digest, same Pi boot identity, matching package builds and no active campaign containers. The stale source directory created by this run was removed only after confirming no associated worker remained. I then explicitly authorized temporary `caffeinate` during the tests. A new measurement series now repeats all three 300 s windows per QoS under a process-bound `caffeinate -i` assertion, recorded separately from the earlier unasserted windows; no permanent power setting changed. The assertion ends with the campaign process. A wall-versus-monotonic discontinuity guard classifies a newly interrupted cell as incomplete; it changes no lease, expiry or acceptance criterion. No automatic motion or authority recovery exists in this fixture.

### Normal 40 B probe matrix — temporary-awake series

**Nine complete 300 s measurements after 10 s warmup, three per QoS; original probe verdicts: 9/9 FAIL.** Domain 188, 20 Hz target, five-int64 (40 B) payload excluding serialization/transport overhead, existing current radio settings, paired QoS endpoints, frozen source and image, one 1 Hz resource sampler over SSH. Order per repetition: R1/BE1/R10, R10/R1/BE1, R1/R10/BE1 (seed `20261227`). The temporary explicitly authorized idle-sleep assertion covers this series. It is not pooled with the earlier unasserted windows.

| QoS / repetition | Sent / received | RTT p95 / p99 ms | Echo loss % | Max no-echo gap ms | Max Pi-arrival gap ms | Max sender gap ms | Original verdict |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| BE1 / 1 | 5991 / 5653 | 52.19 / 100.55 | 5.6418 | 772.09 | 401.45 | 153.80 | FAIL |
| BE1 / 2 | 5998 / 5706 | 46.47 / 97.60 | 4.8683 | 395.34 | 168.08 | 148.59 | FAIL |
| BE1 / 3 | 5996 / 5727 | 45.15 / 95.64 | 4.4863 | 183.72 | 168.86 | 114.32 | FAIL |
| R1 / 1 | 5992 / 5653 | 49.51 / 104.55 | 5.6575 | 863.55 | 251.29 | 249.30 | FAIL |
| R1 / 2 | 5999 / 5683 | 48.15 / 102.22 | 5.2675 | 474.45 | 181.05 | 99.30 | FAIL |
| R1 / 3 | 5996 / 5678 | 45.67 / 98.02 | 5.3035 | 1468.80 | 178.46 | 122.29 | FAIL |
| R10 / 1 | 5998 / 5994 | 85.73 / 129.55 | 0.0667 | 630.73 | 315.63 | 103.18 | FAIL |
| R10 / 2 | 5999 / 5911 | 103.21 / 606.08 | 1.4669 | 3540.70 | 1553.27 | 98.97 | FAIL |
| R10 / 3 | 5999 / 5999 | 75.68 / 109.05 | 0.0000 | 629.43 | 262.98 | 113.80 | FAIL |

Across these nine windows: 53,968 actual sends and 52,004 echoes; no replacement denominator of 54,000 assumed. The worst no-echo gap was 3540.70 ms. R10 reduced observed echo loss in two windows, including one with no missing echoes, but all three R10 windows still failed the 250 ms historical no-echo criterion; the second also failed RTT/loss/burst criteria. These observations do not measure authenticated origin age or a physical stop time. Other existing host applications were not stopped or controlled; retained process snapshots describe the observed bench condition, not a qualified idle or repeatable mixed workload. Generator p99 intervals ranged approximately 64.7–69.9 ms, with a worst sender gap of 249.30 ms; retain that cadence limitation rather than attributing the entire end-to-end tail to radio delivery.

The host wall/monotonic wait-duration discrepancy never exceeded 2.83 ms in these cells, so none was classified as a new suspend interruption. All nine echo terminations retained the rclpy double-shutdown exception after the intentional timeout; original traffic statistics are retained without claiming clean process teardown. Resource traces include setup/warmup/tail around each measured probe window: minimum available memory 1418.53 MiB, maximum aggregate 1 s CPU 23.919%, maximum CPU temperature 36.024°C, no nonzero firmware flag samples. These low-rate resource observations do not qualify control deadlines or the absent typed graph. Full raw counters, per-core/PSI/cgroup observations and missing PSS are retained privately.

### Normal signed diagnostic fixture — temporary-awake series

**Nine complete 300 s measurements after 10 s warmup, three per QoS: 9/9 FAIL.** Same balanced order and unchanged topology as the probe matrix, with one fresh disposable session/key per cell. The fixture uses HMAC-authenticated synthetic `std_msgs/String` and four-timestamp clock intervals; it is not the E1 grant/permit profile. The 250 ms origin lifetime, 150 ms valid-silence ceiling and 50 ms mapping-half-width limit were unchanged. The combined 100 ppm clock-drift allowance remains an unqualified assumption. Mapping half-widths below are for accepted clock mappings; rejected mappings and messages remain in the logs.

| QoS / repetition | Arrivals / valid | Clock / age rejects | Max valid gap ms | Max admitted age upper ms | Max map half-width ms | First retirement s | Verdict |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| BE1 / 1 | 5795 / 5697 | 98 / 0 | 936.87 | 179.88 | 49.81 | 33.644 | FAIL |
| BE1 / 2 | 5777 / 5663 | 114 / 0 | 1202.74 | 220.33 | 49.84 | 8.504 (warmup) | FAIL |
| BE1 / 3 | 5787 / 5631 | 156 / 0 | 3395.23 | 178.12 | 49.98 | 1.614 (warmup) | FAIL |
| R1 / 1 | 5762 / 5640 | 122 / 0 | 1294.08 | 122.95 | 49.81 | 2.613 (warmup) | FAIL |
| R1 / 2 | 5779 / 5685 | 94 / 0 | 750.88 | 165.86 | 49.70 | 7.203 (warmup) | FAIL |
| R1 / 3 | 5792 / 5642 | 150 / 0 | 2264.16 | 173.15 | 49.30 | 4.614 (warmup) | FAIL |
| R10 / 1 | 5983 / 5821 | 162 / 0 | 2801.48 | 153.12 | 49.92 | 14.883 | FAIL |
| R10 / 2 | 5956 / 5792 | 164 / 0 | 3633.08 | 156.85 | 49.50 | 1.614 (warmup) | FAIL |
| R10 / 3 | 5997 / 5787 | 207 / 3 | 1950.40 | 219.62 | 49.46 | 37.446 | FAIL |

Across the nine measured windows: 52,628 arrivals, 51,358 diagnostically valid, 1,267 clock rejections and three age rejections. All final retirement latches were set. Six cells retired during warmup; the other three first retired at 14.883–37.446 s from receiver start. The table retains that distinction: warmup does not reset retirement, and valid arrivals after retirement never restore authority. These are not nine stable usable authority sessions.

Worst valid gap was 3633.08 ms. Maximum admitted age upper bound was 220.33 ms; rejecting an over-age or unqualified-clock arrival does not erase the resulting valid-silence failure. Edge sender maximum gap reached 459.37 ms, so the valid-gap tail cannot be attributed entirely to Wi-Fi. Receiver stdout was about 11.45–11.57 kB/s over each full process lifetime, excluding stderr and edge output; this is emitted log volume, not network wire traffic. Its timing overhead remains unqualified. Actual serialized fixture wire size was not measured, so this does not discharge actual-permit-size or competing-payload requirements.

The 10 ms diagnostic timer's worst observed interval was 14.01 ms; it is neither the integrated 50 ms loop nor a physical cutoff measurement. Maximum host wall/monotonic wait-duration discrepancy was 3.22 ms, with no new suspend classification. Pi, edge and resource-sampler processes exited 0 in all nine cells; those exits do not change the metric FAILs.

Resource traces include setup/warmup/tail: 2,808 samples, minimum available memory 1419.59 MiB, minimum disk 21.6729 GiB, maximum aggregate 1 s CPU 25.564%, maximum core 99.01%, maximum CPU temperature 36.998°C and maximum sampler lateness 1.783 ms. The >=95% core observations occurred in the first sampled second of four cells; no control-core affinity or integrated deadline evidence was measured. All firmware flag samples were present and zero; observed swap-in/out and OOM-kill counter deltas were zero in every cell, with no sampled boot change. Retain the startup spikes and missing protected PSS; do not convert aggregate headroom into a control-core acceptance claim.

### Observer comparison — one BE1 window per diagnostic

One additional 300 s probe and one 300 s signed-fixture window, each after 10 s warmup, ran without the 1 Hz resource sampler. Per-message stdout, SSH, Docker and the existing host workload remained. These single diagnostic repetitions are not a qualified overhead bound or an additional three-repeat matrix.

| Without resource sampler | Retained result | Verdict |
| --- | --- | --- |
| 40 B probe | 5996 sent / 5734 received; loss 4.3696%; RTT p95 44.89 / p99 96.98 ms; max no-echo 181.12 ms, Pi-arrival 173.70 ms and sender 167.61 ms | Original **FAIL** on loss |
| Signed diagnostic fixture | 5792 arrivals / 5685 valid, 107 clock rejects; max valid gap 1596.24 ms, admitted age upper 122.10 ms and mapping half-width 49.05 ms; first retirement 5.773 s into warmup, final latch retained; Pi/edge exit 0 | **FAIL** on valid silence |

Removing the sampler did not eliminate the observed availability failure. Different repetitions and uncontrolled host/radio variation prevent attributing a numeric latency or CPU difference to that sampler. Logging overhead remains open; no resource samples were fabricated for these two windows. The probe's timeout teardown exception is also retained.

### Ten synthetic send-pause diagnostics

Ten independent BE1 fixture sessions, each with a fresh disposable identity, completed 40 s measured receiver windows after 10 s warmup. Edge coverage was 70 s plus 10 s warmup. The requested injection suppressed synthetic sends for 500 ms at edge process time 30 s; the following table records the actual interval between sends, not the requested duration alone. The 1 Hz resource sampler remained enabled. This is one synthetic send-interruption condition, not a cable/radio disconnect, restart, replay, asymmetric-delay, deployed recovery or credential-replacement campaign.

| Repetition | Observed send gap ms | Eligible at injection | Retired beforehand | Retirement log after last valid ms | Restored valid arrivals, still retired | Max valid gap ms |
| --- | ---: | --- | --- | ---: | ---: | ---: |
| 1 | 549.59 | yes | no | 157.01 | 415 | 550.09 |
| 2 | 551.67 | no | yes | n/a | 371 | 2223.31 |
| 3 | 549.32 | no | yes | n/a | 440 | 555.64 |
| 4 | 550.51 | no | yes | n/a | 456 | 461.29 |
| 5 | 549.34 | no | yes | n/a | 446 | 548.99 |
| 6 | 550.18 | no | yes | n/a | 447 | 542.93 |
| 7 | 559.88 | yes | no | 155.41 | 459 | 557.69 |
| 8 | 549.73 | no | yes | n/a | 442 | 522.02 |
| 9 | 546.28 | no | yes | n/a | 451 | 547.18 |
| 10 | 550.79 | no | yes | n/a | 429 | 889.11 |

All ten interruptions were observed, all ten gap/age-only verdicts remain **FAIL**, and all final latches were retired. Only **2/10** injections had the eligible positive control at injection; the other **8/10** had already retired and cannot prove that the injection caused retirement. No replacement denominator or automatic session reset is used. Across all ten cases, 4,356 diagnostically valid arrivals after restoration retained retirement; every observed post-restoration arrival was still marked retired.

In the two eligible cases, the retirement event was logged 157.01 and 155.41 ms after the last valid receiver arrival. Both observed intervals exceed 150 ms. Retain them without a timer/logging tolerance or backdated event. The fixture has no numeric actuator output or integrated gate, so these logs neither demonstrate a physical cutoff nor discharge the unchanged <=150 ms temporal requirement. They are partial diagnostic retirement/no-rearm evidence, **not two qualified S05 PASSes**, and do not satisfy the required ten eligible fault repetitions.

The 520 resource samples recorded minimum available memory 1415.25 MiB, maximum aggregate 1 s CPU 25.5%, maximum core 99.01%, maximum CPU temperature 36.998°C and no observed nonzero firmware flags, swap/OOM counter delta or boot change. Pi, edge and sampler exited 0 in all ten cells. The pause-series maxima include natural tails as well as the injection, including the 2223.31 ms valid gap in the ineligible second session; do not attribute every maximum to the planned pause.

### One-hour concurrent diagnostic — BE1

The final available-kit stage ran on 28 December, 00:57:58–01:58:59 UTC. The probe and signed fixture each completed their own 10 s warmup and 3600 s measured window; edge fixture coverage was 3630 s plus warmup. They started independently in this order: edge fixture, Pi receiver, resource sampler, Pi echo, Mac ping. Their measured windows are not exactly aligned, so no complete 3600 s representative integrated overlap is claimed. This is a concurrent transport/resource diagnostic without the typed graph, serial stub, inference/AV or 1 KiB/64 KiB competing traffic. It does **not** close the required representative soak.

| Diagnostic | Retained one-hour measurement | Verdict |
| --- | --- | --- |
| Original 40 B, 20 Hz probe | 71,990 sent / 69,175 received; loss 3.9103%; RTT p95 43.43 / p99 95.15 ms; max no-echo 1230.69 ms; max burst 21; max Pi-arrival 333.92 ms; max sender 149.16 ms | Original **FAIL** on loss, burst and no-echo |
| Signed diagnostic fixture | 70,112 arrivals / 69,143 valid; 968 clock rejects and 1 age rejection; max valid gap 1750.59 ms; max admitted age upper 172.56 ms; max accepted mapping half-width 49.97 ms | **FAIL** on valid silence |

First fixture retirement occurred at 31.624 s from receiver start, after warmup, and remained terminal. Later valid arrivals are diagnostic. Maximum edge-fixture sender gap was 158.40 ms. The 10 ms diagnostic timer's maximum interval was 14.40 ms, with 360,000 measured timer records; this is not an integrated control deadline or physical cutoff result. Pi stdout emitted 41,994,021 bytes over its full process lifetime, approximately 11.63 kB/s, excluding edge/stderr and transport overhead. Observer cost remains unqualified.

The resource sampler recorded 3,612 samples over 3612.000 s, including warmup and a small tail around the Pi receiver window. Minimum available memory was 1385.71 MiB; minimum disk 21.6726 GiB; aggregate 1 s CPU p95 15.561% / max 50.500%; maximum core 98.99% (first sampled second); maximum CPU temperature 36.998°C; maximum sampler lateness 1.715 ms. All firmware flag samples were present and zero. Observed swap-in/out and OOM-kill counter deltas were zero, with no sampled boot change. These resource observations do not qualify the missing control core, PSS or actual mixed workload.

Pi, edge and sampler exited 0; ping exited 1 with its original FAIL; echo timed out with 124 and retained the known rclpy teardown exception. The host wait-duration wall/monotonic discrepancy was at most 15.05 ms, with no new suspend classification. Both active container image IDs were read during this stage and matched the preflight image. Source, radio settings and acceptance limits were unchanged.

### Closure and retained evidence

All available-kit stages completed at **01:58:59 UTC on 28 December**. A later read-only postflight at **07:20 UTC** observed the same image, matching Pi package builds, the same Pi boot identity, router PID and activation time, router restart count zero and firmware flags zero. This postflight is a later observation, not continuous monitoring of the intervening hours.

No campaign containers, workers, recorded Pi source directories, recorded local key paths or maintenance-user lab-prefix key entries remained. Each completed fixture explicitly deleted its exact remote key. The campaign's recorded `caffeinate` assertion was absent; no other task's process or power assertion was stopped. No persistent VM, router, radio, clock, account, package or power preference change was made by the campaign. No actuator, physical serial, traction or production credential was used. No commit/push was performed.

This task made no E1 edits. The final preservation snapshot compared 61 initially recorded E1 files and found 3 differences; they were retained without attribution or revert. The earlier 60-of-61 match statement describes its own initial checkpoint, not a claim that concurrent E1 work stayed unchanged throughout.

## 2. Earlier bench evidence (not E2 measurements)

[Pi case/power](../log/2026-12-15-pi-case-power.md): CPU-only idle 3.19 W, peak about 5.8 W, case max 45°C, minimum 4.99 V, no flags; bare board 83°C/throttling. Three-minute stress only, no E2 mixed load. No uncertainty beyond meter readings documented in that record; no current extrapolation to this runtime.

[Wi-Fi evidence](../platform/wifi-network.md): four previous one-hour retained probe summaries re-read, reliable 20 Hz, AWDL held down (historical test condition, **not** changed here). Rounded values from existing summary JSONs:

| Historical run | Sent | RTT p95 / p99 ms | Loss % | Max gap without echo ms | Max Pi-arrival gap ms |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 | 71,978 | 33.5 / 53.3 | 0 | 507.7 | 548.9 |
| 2 | 71,996 | 28.7 / 44.4 | 0.025 | 2066.6 | 943.1 |
| 3 | 71,996 | 32.1 / 48.9 | 0 | 750.2 | 305.9 |
| 4 | 71,992 | 22.9 / 43.4 | 0 | 994.5 | 556.6 |

All four satisfy the E2 historical-comparison RTT/loss targets, but fail the original 250 ms no-echo criterion. Arrival gaps exceed 150 ms; this is evidence of a major availability risk, **not measured E2 authenticated permit gaps**. Reliable TCP may delay rather than lose messages. RTT uses one endpoint monotonic clock; one-way age cannot be derived as RTT/2. Keep the original runs and verdicts unchanged. Those four runs remain historical comparison, separate from the new campaign above.

## 3. Measurement method and remaining coverage

The independent [kit](../../apps/turtle-duo-e2-lab/README.md) provides a read-only Linux resource sampler, synthetic HMAC/clock interval receiver, ROS 2 probe adapter, summaries and finite local regressions. Original lifetime 250 ms and silence 150 ms remain strict; diagnostic receiver retirement never clears on restored packets. The surrogate does not implement E1's actual versioned grant/permit, gate, sensor/MCU adapter or private serial command/ACK path. Its ROS adapter has now run in the short smoke and normal repetitions above, retaining the availability FAILs. It has no motion message vocabulary, devices or actuator outputs. Unqualified drift bound, stdout observer overhead and finite tests are explicit limitations.

| E2 evidence | Status | Closure evidence required |
| --- | --- | --- |
| Actual Pi inventory/ROS Base/router/image versions | PREFLIGHT VERIFIED | Matching installed Base/RMW/rclpy builds, actual inventory and existing service configuration observed above; deployed ACL/security enforcement remains open |
| OS/router/lean runtime and resources | ROUTER BASELINE 3 × 300 s AND CONCURRENT 3600 s DIAGNOSTIC OBSERVED; LEAN GRAPH / REPRESENTATIVE SOAK PENDING | Observed partial conditions above; require >=3 warm 5-min repetitions per remaining cell and representative 1 h; MemAvailable >=400 MiB sustained, disk >=5 GiB, aggregate CPU <=70% sustained, no saturated control core, OOM/sustained swap or missed 50 ms control period; PSS/cgroups/pressure, temperatures <=70°C candidate, no undervoltage/throttle/reboot; meter data where possible |
| Actual RTT, jitter/loss, upper age and valid gap | PROBE 9/9 FAIL; SIGNED DIAGNOSTIC FIXTURE 9/9 FAIL | 20 Hz, p95 <=100 ms, p99 <=250 ms, loss <=1%; valid gap <=150 ms, age upper <=250 ms, <=50 ms uncertainty; BE1/R1/R10, payloads and mixed workload, maximum and failures |
| Remotely computed and synthetic AV contention | NOT RUN | Observed workloads and queue depths; media directly to edge, not Pi; representative soak with resource shedding; use healthy phones only in approved E3/E7 scope |
| Disconnect, overload, delayed/old/replay and reconnect | TEN SYNTHETIC PAUSES OBSERVED; 2/10 ELIGIBLE, NO QUALIFIED S05 PASS; FULL MATRIX PENDING | Actual ROS/IPC traces, eligible positive controls, observed injections (including historical trace replay and synthetic asymmetric stalls), no stale renewals, terminal retirement, replacement reaches parked usable session without rearm; >=10 repeats where S05 applies |
| Real timing of serial-stub, command metadata and backpressure | NOT RUN | Original proposal/enqueue/write/ACK/processing gaps, 50/45 ms cadence hypothesis and 20 ms challenge/two-hop reserve; no timer relaxation |
| Identity/authentication, credential/IPC boundaries | NOT RUN | See next section; no deployed enforcement claimed |

For every cell retain private log+manifest, exact source/image versions, configuration, warmup/repeats, observed samples/denominators, tails and uncertainty; publish only sanitized aggregate measurements. The [unrounded machine-readable bench aggregates](turtle-duo-e2-bench-20261227.json) contain the awake series and router baseline without maintenance endpoints, identities, keys or private paths. Earlier smokes, unasserted windows and interrupted FAIL remain recorded above and are not pooled with it. No qualification based on short smoke tests alone.

### Frozen source and reproduction

The controller checked the existing local image ID against the preflight table before each transport stage and used `--pull=never`; runtime commands use that local tag rather than an image-ID argument. The following SHA-256 values identify the exact Python sources copied before the campaign; documentation may continue to change. Recompute with `shasum -a 256` on the listed repository files before reproducing. No source was changed between the normal cells. The runbook gives endpoint commands; use the recorded durations, paired QoS, order, warmup and observer conditions above. Allocate a fresh disposable identity for every fixture cell and retain all outputs and exit codes. The private controller automates only those commands and their bounded cleanup; it is not deployed robot software.

| Repository source | SHA-256 |
| --- | --- |
| `apps/ros2-link/probe/analyze.py` | `66c31c191688a406d8acc35e4c7e03e2925097d51ca441f20e390783e5cfac4d` |
| `apps/ros2-link/probe/latency_probe.py` | `ac921c489f2988d9be8fa3ba5a9d12f9587a06493f346e7c85986f1522c3f6a2` |
| `apps/ros2-link/probe/probe_stats.py` | `8e9213d87443c765fc0717cefecbb42703083c2ccbc02ec734bb43aa40261cea` |
| `apps/turtle-duo-e2-lab/permit_fixture.py` | `876b3ce8acafec6c531da775a84fb9f2d21cad163a31faefef126ef942023627` |
| `apps/turtle-duo-e2-lab/pi_resources.py` | `fad7b5e1840e07099dd4944829a06aafde65224e12c09b398c53aff802fd1155` |
| `apps/turtle-duo-e2-lab/ros_fixture.py` | `aaa020f51f5cb722df7c5aff5b7ccc8d1c9f4e811b43fd2548e00fdc5fbd5c5a` |
| `apps/turtle-duo-e2-lab/summarize.py` | `5ab20ba44f885156f7ccd511d712bf2f9af5761d4ac5122eb384074453e770af` |
| `apps/turtle-duo-e2-lab/test_fixture.py` | `471ef25f28ce11d64aa2ba5591a50c742f4d3663315a58204e5c8c793bb7ca91` |

Raw SSH/system inventories, exact local command arguments, process timing records and source/result manifests are retained privately. They contain private endpoints and are deliberately not linked here. The published aggregates retain actual denominators and original FAILs. Maintenance endpoints, identities and credentials are omitted.

## 4. Deployment trust preparation and later acceptance

| Boundary / proposed principal | Qualification still required on actual deployed configuration |
| --- | --- |
| Edge caregiver gateway vs inference/head | Separate authenticated identity and ACL; grant/permit only from authorized gateway, inference cannot sign/renew; deny unauthenticated/incorrect principal, wrong endpoint, old session |
| Pi gate vs raw network participants | Actual graph actions/services/topics ACL and verified application profile; namespace/domain are not security; test denied publisher/subscriber/action/service, wrong epoch/profile, downgrade and replay |
| Pi gateway stub / local IPC | Separate service UIDs/groups, restrictive Unix socket permissions and peer credentials, exclusive private writer/queue envelope, denied peer and blocked/partial transport; no access to physical serial device in E2 |
| Credential custody and lifecycle | Synthetic keys only during E2; restricted read/store privileges, revocation delivery and expiry, explicit local trusted maintenance, caregiver-confirmed fresh replacement/boot order, rollback and recovery; verify denied secret reader; no automatic recovery of authority |

The existing router's `DynamicUser`, `MemoryMax` and `ProtectSystem` properties were observed in the continuation preflight; this does not establish application principal isolation or middleware ACL enforcement. Real middleware ACL support/endpoint reachability must be qualified; do not assume signed messages isolate a ROS graph. New principals, system configuration, secret installation/rotation and production authority must not be silently provisioned. The test HMAC in the preparation kit is an unrelated disposable identity, not a decision on IR-S1.

Integrate and qualify the corrected E1 reference profile on the actual disconnected deployment: typed authenticated grant/permit, clock and renewal across pair/epoch changes (IR-S1), immutable min deadlines through enqueue/write including credential and evidence ages (IR-S2), actual semantic adapter veto and stale/absent contradictions (IR-S3), terminal transport handling and late ACK (IR-S4), eligible positive controls/causal fault injections. Rerun the affected normal load and one-hour combined cell with corrected graph and disconnected stub; the generic fixture only diagnoses transport availability and resource shape.

## 5. Recommendation and gate disposition

- **A separate:** the current [canonical E1 decision](turtle-duo-phase2-results.md#27-december-2026--clock-a2-validation-and-dimension-a-acceptance) accepts the isolated reference scope. This E2 campaign does not modify or reassess that decision, and reference acceptance does not close deployed B/C/D obligations.
- **B OPEN / NO-GO for accepted runtime:** matching package builds and router/probe resource observations support continued disconnected investigation on the existing Pi. All nine normal probe windows failed; the signed diagnostic fixture also observes valid gaps above 150 ms. These measurements do not qualify the missing typed graph, serial stub, representative mixed load or deployed security. Retain the Pi and Mac for that work; no purchase, hardware upgrade, lease expansion or optional Pi model assumed.
- **C OPEN:** E9 must independently measure real ESP local lease and hardware watchdog electrical cutoff <=150 ms with uncertainty; Linux/ROS observed timing cannot discharge it. Preserve all earlier failures.
- **D OPEN:** no physical verification. E3/early E7 parked AV, actual serial stub integration, identity lifecycle and full E2 availability characterization remain pending within Phase 3; later charging/physical gates are out of scope.

Available-kit campaign complete: matched preflight, three router baselines, nine probe and nine signed-fixture normal windows, two observer comparisons, ten synthetic pause diagnostics and the one-hour concurrent diagnostic are retained. Normal matrices and both long diagnostics fail availability; B remains OPEN / NO-GO. The actual typed graph/stub, deployed trust, full causal fault/recovery matrix and representative mixed-load qualification remain pending; do not silently substitute this fixture for them. Physical isolation was operator-confirmed. USB-C power measurement remains PENDING until safe hookup by me. No traction, purchase, configuration replacement, commit or push is authorized by these results.
