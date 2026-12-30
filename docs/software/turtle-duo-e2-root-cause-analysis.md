# Turtle Duo V1 — E2 communication root cause analysis

**28 December 2026 · Disconnected diagnostic bench evidence; B remains OPEN / NO-GO.** This investigation separates causes rather than repeating E2 acceptance. The [previous E2 results](turtle-duo-e2-results.md) and [original bench aggregates](turtle-duo-e2-bench-20261227.json) remain unchanged, including every FAIL. [E1 acceptance](turtle-duo-phase2-results.md#27-december-2026--clock-a2-validation-and-dimension-a-acceptance) and its criteria are outside this task. ROS 2 remains mandatory and distributed inference remains the project objective. No robot verification, physical release or production-security acceptance follows.

## TL;DR

Diagnostics distinguish delays from operating-system scheduling, clock invalidation, measurement overhead and ROS message loss during bursts. Ethernet improved one test condition but reliable distributed operation under load remains unverified.

**Later evidence pointer — reviewed 30 December 2026:** [E2-FLOW-1](turtle-duo-e2-flow-review.md) was subsequently adopted for new flow decisions, and [typed Pi/edge integration/v10 timing](turtle-duo-e2-authority-integration.md) added scoped measurements. No deployment replacement recommended in this RCA is implicitly adopted. Original observations, confounders and FAILs below remain unchanged; B is still OPEN / NO-GO.

## Scope and controls

I reconfirmed a healthy, ventilated, compute-only Pi, without ESP/actuator serial or connected traction, on the authorized bench LAN. The initial stage used current Wi-Fi only, without cable/interface changes. The later Ethernet stage that I prepared is recorded separately below. No purchase, installation, reboot, router restart, clock/radio/VM/profile/account change, physical device access, commit or push was performed. Pi additions are temporary diagnostic source/processes and ordinary runtime logs; no service is installed. Temporary idle-sleep assertions are process-bound. No production credentials or motion vocabulary are used by the new probe. Existing maintenance authentication is used only for the authorized diagnostic shell.

The existing Linux ARM64 image is `robotics/ros2-mac:jazzy`, digest `sha256:2102f8aa1587be1d181a2c841e583be1d1b7126c16bb81b2fb623a1a56f3b117`, always run with `--pull=never`. The tag/digest was observed in preflight and inventory; the Wi-Fi launchers used the existing tag rather than recording an immutable image ID for every individual container. The existing Colima Virtualization.Framework guest has Linux 6.8.0-117-generic; guest and container Python are 3.12.3, native macOS Python is 3.12.16. Thus native versus guest compares the **whole execution environment**, including Python build and OS; it cannot isolate virtualization from the kernel or interpreter. Guest versus container shares the guest kernel and Python version, but not the complete userspace/build. No claim of an intrinsic Docker or Linux penalty follows from a single maximum.

All new messages are synthetic. Socket tests use 40-byte frames, 20 Hz, an absolute monotonic release grid, no catch-up bursts, a two-second warmup, ten-second measurement and one-second echo drain. There are three repetitions per condition; repetition 2 reverses the order. The Pi receiver is the same code, host and interface for native and container senders; TCP uses `TCP_NODELAY`. Changing UDP/TCP is a separate comparison. Receiver timestamps precede unpacking and the reply timestamp precedes sending. Buffered samples are emitted after measurement, avoiding a live SSH log stream in the baseline. Streaming changes only output mode. No resource sampler runs in the socket baseline. The server and client start separately: matched receive statistics must select the sequence numbers actually sent during the client's measurement window, rather than pool the server's different warmup window.

Local generator tests have three eight-second measurements after two-second warmup, 50 ms target period. Native, guest and container run the same standard-library code. The container also runs a ROS 2/rclpy timer with the pinned Zenoh RMW and external networking disabled. That timer test has no publisher/subscriber traffic and cannot qualify Zenoh forwarding. Its expected missing-router warning is retained: external networking was disabled and no router was started for that timer control. Buffered versus streamed stdout and added native compute versus no deliberately added compute are separate comparisons. The compute treatment is one bounded SHA-256 worker on the eight-logical-CPU Mac, not an inference workload or full host saturation. Existing applications are preserved, so “baseline” does not mean an idle machine.

Commands, raw samples, source snapshots, hashes, process exits, private inventory and failed startup attempts are retained locally and privately. Public records omit endpoints, identities, private paths and raw system inventories. These brief windows are diagnostics, not the three warm five-minute cells or one-hour representative soak required for acceptance. New timer/socket percentiles use nearest ranks; the reused ROS probe retains its original interpolated percentiles; an individual 160–200-sample p99 has only a few tail observations. Repetition ranges and actual counts are more informative than a confidence claim about rare stalls. Clock resolution is not calibrated timing accuracy. RTT/2 is never used as one-way age.

## Hypotheses and discriminating tests

| Hypothesis | Controlled comparison / observation | Attribution limit |
| --- | --- | --- |
| H1: the home network alone has disruptive jitter or loss | Native UDP/TCP to the Pi, without ROS, VM or per-message baseline logging | Still includes endpoint socket scheduling, both Wi-Fi endpoints and AP; no RF packet capture or one-way clock proof |
| H2: VM/container introduce substantial stalls | Identical local absolute generator on native/guest/container; native versus container socket senders to the same receiver | Native/guest OS and Python differ; short windows cannot exclude rare VM stalls |
| H3: ROS/Zenoh adds queue loss or delayed delivery | Existing ROS probe at matched 40 B/20 Hz and BE1 versus R1 (reliability only), then R1 versus R10 (history depth only); compare raw TCP as stack context | ROS adds serialization, executor, middleware, queues and its own timer; cannot name a Zenoh implementation defect without callback/queue traces |
| H4: periodic generation or polling causes misses | Absolute versus relative generator; rclpy local intervals; historical sender/arrival alignment; deterministic polling-phase sweep | Local timer is not an integrated gate; original producer was already a ROS timer, not the relative-sleep control |
| H5: the observer causes the failures | Buffered versus streaming output with identical probe; prior sampler-removal evidence | 20 Hz or timer-only logging does not bound the combined signed fixture's 100 Hz logging/SSH/resource costs |
| H6: Pi reception/processing is the bottleneck | Receiver-local gaps, unpack/reply duration, Pi-only absolute and rclpy timers; before/after flags and service identity | User-space timestamps cannot separate NIC/kernel/wakeup; no fine-grained scheduler or electrical/power-meter trace |
| H7: concurrent Mac work causes the tails | Three paired no-added-work / one-worker local ROS timer trials, reversing order in repetition 2 | Only this workload; background activity and power management remain unqualified |

## Reconstruction of previous failures

### The signed fixture has a separate clock-validation failure path

The existing `ros_fixture.py` replaces its clock map on every accepted clock reply. If `ClockInterval` raises `ValueError`, `on_reply` clears the map and immediately latches `receiver.retired` when a deadline exists. Subsequent probe arrivals are rejected as `clock` until another mapping succeeds. Restored valid messages remain diagnostic and cannot clear retirement. This is fail-closed behavior, not evidence that authentication was bypassed or that a motion controller failed.

Reanalysis of all nine original normal signed-fixture receiver streams found **142 `clock_invalid` events, 137 after warmup**. Of **1,267 measured clock-rejected arrivals**, **1,113 (87.85%)** followed a map invalidation without a subsequent accepted map; the remaining **154** followed an accepted map whose age or expanded uncertainty was no longer usable. The old logs do not distinguish age from expanded uncertainty within that second class. Startup arrivals without any map are excluded from these measured counts.

In **five of nine** sessions the first retirement marker follows the first relevant invalid-clock event by **2.395–6.990 ms**. The preceding accepted arrival was still marked unretired, only **3.740–72.223 ms** earlier; reconstruction of the logged silence/origin/map bounds leaves approximately **77.8–139.9 ms** before the previous deadline. This supports a causal **invalid mapping → retirement** route rather than attributing those first retirements to 150 ms of lost probe traffic. Timestamped log events are slightly later than callback entry, so these reconstructions are not new nanosecond-accurate deadlines.

The old `clock_invalid` record omits the rejected four timestamps and exception reason. It therefore does **not** prove which exact invalidity occurred or whether radio, VM scheduling, edge callback delay or return-path queuing produced it. A width above 100 ms is one code-defined invalidity (50 ms half-width); it is not retrospectively assigned to all 142 events. The four other first retirements do not have this nearby invalidation pattern and remain separate availability failures. The mapping route also does not explain losses in the unsigned echo probe.

Recommendation: add rejected-exchange reason, original timestamps, map generation and immutable deadline-selection provenance in a **separate diagnostic adapter**, with bounded recording. Preserve authentication, drift/uncertainty bounds, original expiry, retirement and no rearm. This investigation changes neither the fixture's policy nor E1. Selecting a different mapping policy requires review and targeted semantic proof; simply retaining an invalid map or increasing the threshold is not a remedy.

### Some delivery stalls occur after an adequately spaced send

The nine original awake echo CSVs were joined by consecutive sequence and receiver-count increments. This restricted join avoids calling a missing echo a missing outbound packet. In the three R10 windows there are **28** returned consecutive pairs with Pi arrival spacing above 150 ms although sender spacing is below 75 ms. One pair has **73.599 ms** sender spacing and **1,553.266 ms** arrival spacing; another has **50.883 ms** sender spacing and **1,199.454 ms** arrival spacing. Differences of endpoint-local intervals do not require a shared clock offset, but are approximate under oscillator-rate uncertainty.

These demonstrate stalls between send timestamp and receiver callback that cannot be explained entirely by producer cadence. That interval includes publish processing, middleware queues, VM/network transport and Pi callback scheduling. It does not isolate Wi-Fi. The original maximum **249.30 ms** sender gap independently demonstrates that some failures begin before transport. Both contributions must be retained. No qualifying pairs in BE1/R1 under this restrictive join does not establish their absence: discarded messages remove the very pairs needed for the comparison.

### Polling at the deadline is structurally later than the deadline

The fixture checks `Receiver.tick` in a nominal 10 ms control timer and on arrivals. A deterministic phase sweep using the unchanged receiver and silence deadline, with no scheduler delay at all, produces **0–9 ms** late polling for ten 1 ms arrival phases. Continuous phase can approach 10 ms; real wakeup and logging delays add to it. This explains why a 10 ms timer cannot guarantee that its retirement **event** is recorded by 150 ms from an arbitrary last arrival. It is consistent with the earlier eligible pause records at **155.41 and 157.01 ms**, without proving the exact scheduling contribution to either trace.

This is a demonstrated diagnostic observation/design limitation, not measured electrical cutoff and not an E1 change. Future actual gate/stub work must account for detection and dispatch **inside** the existing ceiling and measure actual events. An independent MCU lease and hardware watchdog remain essential; neither another VM process nor a faster average callback is that protection. No tolerance is added to the 150 ms limit.

## New local timing results

Each value below is a repetition result, not a pooled percentile. Baselines contain no deliberately added load.

| Condition, target 50 ms | Measured intervals per repetition | Interval p99, ms (1 / 2 / 3) | Maximum interval, ms (1 / 2 / 3) |
| --- | --- | --- | --- |
| Native absolute, buffered | 160 / 160 / 160 | 61.11 / 53.87 / 60.88 | 61.44 / 54.48 / 65.16 |
| Guest absolute, buffered | 160 / 160 / 160 | 57.86 / 61.79 / 58.69 | 68.73 / 64.36 / 61.13 |
| Container absolute, buffered | 160 / 160 / 160 | 59.71 / 55.74 / 70.12 | 63.73 / 56.18 / 72.24 |
| Container rclpy, buffered | 160 / 160 / 160 | 65.99 / 66.82 / 59.40 | 83.41 / 68.63 / 61.11 |
| Native relative sleep, buffered | 150 / 148 / 149 | 57.20 / 60.49 / 60.78 | 57.78 / 60.63 / 65.17 |
| Container rclpy, streaming | 161 / 161 / 159 | 66.73 / 65.57 / 60.90 | 67.39 / 67.86 / 101.81 |

Relative sleep accumulates wakeup/work time: only **447** measured intervals versus **480** for the absolute control, about **6.9% fewer**. It is a useful diagnostic control, not the algorithm used by the old ROS publisher. Absolute generation has zero skipped releases in these baseline windows, yet its intervals still vary. No environment guarantees a 50 ms deadline, and these short local windows do not reproduce the historical multi-second stalls. Virtualization is therefore a contributor to investigate, **not an established sole root cause**.

The timer-only rclpy process uses **1,445–1,556 ms** process CPU over approximately ten seconds, versus **54–191 ms** for the container standard-library generator. These totals include imports, middleware initialization and warmup and are not steady-state executor CPU overhead or a real control-loop budget. Streaming yields a worse single maximum but overlapping repetition p99 ranges; three short runs do not establish logging as the dominant cause.

The paired added-compute comparison gives baseline rclpy maxima **120.53 / 62.34 / 74.47 ms**, versus **52.00 / 51.73 / 56.36 ms** with the native worker; p99 is **64.69 / 57.59 / 67.41** versus **51.87 / 51.44 / 52.93 ms**. This workload does **not** reproduce overload degradation. A possible power/scheduling interaction is only a hypothesis; keeping a busy loop running is not a proposed production fix. GPU/Metal inference, memory contention, multiple cores, thermal throttling and the real concurrent application mix remain untested.

Diagnostic correction: initial local timer records contain ROS `late_ms` and `missed_releases` relative to a process-start grid that is not the ROS timer's release phase. Those fields are **invalid for ROS and excluded** from every conclusion; callback intervals/counts remain valid. The diagnostic source was corrected before the Pi series to omit those fields for ROS. Both source versions and the initial sandbox-access failure are preserved privately. No prior E2 code or evidence was changed.

## New transport, middleware and Pi results

The sequence-matched [public aggregates](turtle-duo-e2-rca-bench-20261228.json) retain each repetition. All four raw baseline conditions delivered **600/600 measured echoes** each. Delivery completeness did not prevent long RTT tails. Each table entry is repetition 1 / 2 / 3.

| Wi-Fi, no ROS | RTT p99, ms | RTT maximum, ms | Pi receive maximum gap, ms |
| --- | --- | --- | --- |
| Native UDP | 485.25 / 80.34 / 97.58 | 584.20 / 111.98 / 101.48 | 139.65 / 110.87 / 138.71 |
| Container UDP | 98.66 / 100.36 / 88.68 | 103.57 / 102.13 / 104.36 | 139.09 / 136.02 / 129.25 |
| Native TCP | 97.89 / 95.71 / 71.03 | 105.10 / 120.58 / 111.33 | 146.36 / 134.52 / 106.33 |
| Container TCP | 82.42 / 89.20 / 704.51 | 92.93 / 90.25 / 798.61 | 122.05 / 128.70 / 139.35 |

During the **584.20 ms native UDP echo**, the sender issued **11 further measured sends**; Pi receive gaps in the window were at most 139.65 ms and unpack/reply timestamp work was at most 0.061 ms. Thus there was no 584 ms producer-wide freeze, and ROS/Colima were absent. This demonstrates a tail in the network/socket/endpoint path independent of ROS and VM. It does not identify an RF transmitter, Wi-Fi power-save cause, kernel queue or exact outbound/return allocation: the reply timestamp precedes the send system call and user-space instrumentation does not capture the entire kernel path. The container TCP tail similarly does not establish a Docker-only cause. Two outlying cells in different environments argue against choosing an architecture from a single favorable run.

With **20 Hz receiver streaming** instead of buffering, native UDP again delivered **600/600 echoes**, but maximum matched Pi receive gaps were **151.29 / 165.42 / 159.86 ms**, one gap above 150 ms in each repetition. Baseline native UDP maxima were 110.87–139.65 ms. Receiver process CPU was approximately **114–116 ms** across each full streamed window versus **78–80 ms** buffered; this includes warmup and the idle tail, and excludes buffered serialization after the measured CPU snapshot. The observer demonstrably consumes additional work. These are separate time blocks, not interleaved paired RF samples, so the gap difference alone is not proof that logging caused those three misses. The original signed fixture's 100 Hz logging and combined sampler still need their own bounded-buffer comparison. The earlier sampler-off tests already show that removing the 1 Hz observer is insufficient.

Pi-only timer maxima at 50 ms target were **50.066 / 50.073 / 50.049 ms** for absolute sleeps and **50.190 / 50.195 / 50.151 ms** for rclpy; every repetition has 160 measured intervals. The simple socket frame work remains far below a millisecond in these tests. This supplies no evidence of a Pi-wide scheduling or decode bottleneck in the tested light condition, whereas the Mac/guest timer windows have much larger variability. It does not qualify an integrated graph, signed admission, serial processing, inference load or a hard timing bound. Start/end observations retain the same Pi boot and router process with zero restart count and zero firmware flags; these are endpoint snapshots, not continuous power/thermal measurements. No USB-C meter result is inferred.

An initial raw series completed four cells, then failed one TCP startup with client connection refused and server accept timeout. The original launcher assumed a fixed two-second startup wait; the new version waits for an explicit bound/listening event before starting the client. The failed cell has no measurement summary and is **INCOMPLETE**, not packet loss. Its precise startup ordering was not traced. Those first four complete cells and the failure remain private evidence outside the matched series above. No service or network setting was changed to correct the launcher.

The initial socket probe's raw RTT summary used receive-time warmup flags; a late warmup echo could therefore contaminate it (one raw summary had 201 RTT samples for 200 measured sends). All published RTT and receiver statistics are recomputed by measured-send sequence, including the echo drain. The final probe source also corrects the RTT phase selection. Earlier raw outputs are preserved unchanged.

### ROS/Zenoh and queue-depth controls

The existing probe was run for three ten-second windows per QoS on the unchanged Wi-Fi route. BE1/R10 order is reversed in repetition 2; R1 is a subsequent diagnostic block, so radio variation across blocks is not eliminated. Both endpoints use the same policy. Compare **BE1 → R1** to change reliability only at depth 1, and **R1 → R10** to change history depth only at reliable delivery. Do not treat BE1 versus R10 as a one-factor causal contrast.

| QoS | Measured sends / echoes (three repetitions) | Loss %, 1 / 2 / 3 | RTT p99, ms, 1 / 2 / 3 | Maximum no-echo gap, ms, 1 / 2 / 3 |
| --- | --- | --- | --- | --- |
| BE1 | 600 / 572 | 5.0 / 5.5 / 3.5 | 53.95 / 65.57 / 104.64 | 137.90 / 158.07 / 148.64 |
| R1 | 600 / 551 | 4.0 / 2.5 / 18.0 | 107.12 / 102.55 / 498.79 | 199.20 / 141.18 / 1092.95 |
| R10 | 600 / 600 | 0 / 0 / 0 | 512.13 / 108.12 / 186.36 | 556.40 / 162.45 / 290.21 |

BE1 and R1 both lose application echoes. Reliable depth 10 preserves this short series' echoes but two cells still fail the original 250 ms no-echo criterion. Its one favorable diagnostic does not establish permit availability. Source cadence maxima are below 88 ms in these nine short windows, so the R1 1,092.95 ms no-echo interval is not a matching producer-wide suspension. Pi-arrival maxima include 199.64 ms for R1 and 154.18 ms for R10. These are echo diagnostics, not authenticated valid-permit measurements.

Every raw baseline also contains compressed arrivals: **5–10** receiver gaps below **1 ms per 200 measured messages**, despite a nominal 50 ms source interval. A queue/dispatch interaction with these batches is therefore a concrete hypothesis. A further **Pi-local-only causal control** uses the unchanged existing router on loopback and two ROS processes on the Pi: (a) regular 20 Hz reliable/depth 1, (b) pairs every 100 ms reliable/depth 1, (c) the identical pairs reliable/depth 10. Only the generation pattern changes from (a) to (b), and only depth from (b) to (c). The average offered rate remains 20 Hz. Each condition has three six-second measured windows after two-second warmup, reversing condition order in repetition 2.

The burst publisher is a temporary copy of the existing probe with exactly `node.create_timer(period, send)` replaced by `node.create_timer(period * 2, lambda: (send(), send()))`. No original probe or E1 source is edited. Runtime and temporary recording remain identical. Exact publisher bytes and hash are retained; the public aggregates record the hash. These deliberately short bursts are a reproducer, not a model of every historical radio event.

All nine local cells completed. Regular R1 delivered **120/120 in each repetition (360/360)**. Burst R1 delivered **60/120 in each (180/360; exactly 50% missing echoes)**. Keeping the same bursts and changing only history to R10 restored **120/120 each (360/360)**. Maximum observed RTT was below 9.6 ms across all nine local cells. This is a repeatable, controlled **burst × depth** availability mechanism with neither radio nor VM in its message path. It demonstrates that “reliable” does not guarantee every application echo under this depth-1 setup. It does not show a cryptographic failure or an E1 semantic defect, and does not by itself allocate every historical loss to this mechanism.

| Pi-local condition | Generation / queue | Echoes per 120 sends, repetitions 1 / 2 / 3 |
| --- | --- | --- |
| Regular R1 | One per 50 ms; reliable depth 1 | 120 / 120 / 120 |
| Burst R1 | Two per 100 ms; reliable depth 1 | 60 / 60 / 60 |
| Burst R10 | Same two per 100 ms; reliable depth 10 | 120 / 120 / 120 |

 A missing application echo does not locate a dropped frame at the publisher, RMW, router or subscription queue; those queues need instrumentation to distinguish the exact stage. The test can demonstrate a depth-sensitive burst mechanism without claiming a particular Zenoh implementation bug. Larger history must never turn a stale queued packet into a fresh permit: all original authentication, monotonic origin expiry, epoch, sequence and immutable deadline guards remain mandatory. The reused tool's legacy RTT/2 estimates are excluded from published aggregates; its RTT-based “stale” counter is not origin-age validation. Echo workers are bounded by the intentional timeout (124); their retained shutdown exceptions are distinguished below from measured traffic. Metric failures remain their original exit 1 and verdicts.

## Architectural options and recommendations

These are **proposals**, not selected deployment replacements. My review remains required under [R07](../platform/turtle-duo-review.md). Prioritize existing equipment and software; do not make useful movement depend on a new purchase.

| Option | Expected benefit and remaining risk | Required diagnostic before selection |
| --- | --- | --- |
| Keep current topology; separate timing-critical gateway callbacks from inference, media and recording | Lowest integration change. Small dedicated process, bounded nonblocking queues, absolute releases, immutable origin timestamps and deadlines, bounded in-memory recording. Python/native inference stays separate; lean Pi ROS 2 control and separate serial gateway remain. Cannot eliminate a radio stall or make general-purpose Linux real time. | Trace callback ready/entry, publish entry/return, queue depths and receiver admission with and without representative inference; affected semantic/security regressions and targeted B cells |
| Keep ROS 2 on Pi and move the Mac's critical authenticated application gateway to native macOS; retain VM ROS gateway for noncritical tools | Removes VM scheduling/NAT from the critical Mac path while keeping native acceleration and distributed inference. A Pi ingress adapter must validate and expose the existing typed ROS contracts. Native socket tails already show that this alone cannot fix all availability failures. This changes the proposed deployment and needs explicit review. | Synthetic native bridge compared against existing ROS route; exact profile/epoch/authentication, immutable deadlines, replay/expiry/ACL denial and no restoration of authority; no new authority minted by the adapter |
| Co-locate the control-facing ROS graph on the Pi; leave models/AV and caregiver interaction on Mac through a bounded authenticated application boundary | Reduces the remote ROS graph and separates inference from control scheduling. Pi budget must support the lean graph and ingress. The live edge permit remains required; Pi must never synthesize renewals from cached intent or continue on lost edge. No model or adapter can authorize motion. | Actual lean graph plus disconnected serial stub, accepted E1 profile, process ownership/ACLs, queued/stale traffic, deliberate fresh replacement and representative resource/timing tests |
| Existing Ethernet for bench/parked operation | Isolates one or both RF legs at zero purchase cost if the actual cable/ports exist. A Pi-only cable leaves Mac Wi-Fi in the route. A tether is a bench diagnostic, not a released mobile-robot deployment. | Coordinated by me A–B–A with unchanged sender/receiver/protocol/workload and measured actual route; do not infer full wired performance from a Pi-only wired leg |

Do not select reliable depth 10 just because it reduces missing echoes: it can trade loss for queued stale delivery and long gaps. A dedicated native gateway, C++ implementation or different middleware is a candidate only after measuring where time is spent. Native ROS installation, alternative RMW/router versions, kernel tuning, radio power-save/AWDL changes and VM resource changes are **not executed** here. No new host or adapter is justified by these data.

For a subsequent Ethernet comparison, first end all Wi-Fi cells. I connect only existing safe compute/network cabling with traction still absent. Read interface carrier, chosen route and address locally; preserve identities privately. Use exactly the same raw UDP/TCP and selected ROS cells, three short repetitions, then restore and repeat Wi-Fi if I agree. Keep Mac interface and background workload fixed. Label a Pi-only wired leg accurately and retain all failures. If connection changes anything else or the baseline cannot be restored, report it as a different configuration rather than a paired RF experiment.

The first measured deployment candidate is an explicit, bounded ingress/dispatch policy that handles compressed arrivals while preserving original freshness; it needs the actual typed profile and review before selection. Add bounded **diagnostic provenance** to verify the exact queue stage before changing production behavior. Record, without blocking the critical callback: expected release, callback entry, message creation, publish return, receiver entry, authentication/map decision, immutable selected deadline, enqueue/write/ACK and retirement cause. Keep sequence/session association and rejected-clock reason; do not substitute a receipt timestamp for original creation. Use bounded buffers/drop counters and explicit observer-off controls. No unbounded log queue or online disk/SSH write should become part of a future safety callback.

Before restarting acceptance, require a causal trace that identifies the limiting stage, a reviewed concrete correction, and three targeted short repeated controls showing the intended improvement **without** changing the 150 ms valid-silence ceiling, 250 ms origin TTL, clock uncertainty, independent local leases or authentication. Then qualify the actual typed authenticated graph and disconnected serial stub, deployed trust/ACL/credential lifecycle and representative load. Only after that technical justification should the remaining E2 acceptance campaign resume. These diagnostics cannot close B, C or D. No full E2 acceptance matrix was repeated.

## Evidence disposition and next gate

The completed matched Wi-Fi/local investigation contains **63 short diagnostic cells**: 24 Mac/guest/container timer cells, six Pi timer cells, 15 raw socket cells, nine cross-host ROS cells and nine Pi-local ROS cells. Additional initial complete samples, sandbox restrictions and the failed TCP startup are retained separately. Five diagnostic-code correctness tests pass, including warmup-phase accounting and fragmented/coalesced TCP framing. None of these counts is an acceptance denominator.

| Cause family | Demonstrated result | What remains uncertain |
| --- | --- | --- |
| Network independent of ROS | Native UDP RTT up to 584.20 ms; compressed arrivals with complete echo delivery | RF versus kernel/socket path, individual RF leg, rare-event probability and Ethernet comparison |
| macOS / VM / container | Same-code local interval distributions measured separately; no exclusive VM explanation for native tails | Native Python/OS versus virtualization cost, rare VM stalls and representative loaded behavior |
| ROS / Zenoh | Pi-local bursts lose exactly 50% of echoes at reliable depth 1 in 3/3 runs; unchanged bursts lose none at depth 10 | Exact publisher/RMW/router/subscription queue stage and fraction of historical losses attributable to it |
| Generation / timers | Historical sender stalls; relative-sleep rate drift; deterministic 0–9 ms polling overrun | Integrated typed gate/stub scheduling and independently qualified physical temporal safety |
| Instrumentation | Streaming adds measured CPU work; some streamed gaps exceed 150 ms; sampler removal previously did not cure failure | Causal tail contribution of combined 100 Hz signed logging, SSH and resource sampling |
| Pi receive / process | Lightweight frame work and local timers show no broad resource/scheduler bottleneck in these cells; depth-sensitive processing behavior separately reproduced | Signed admission, full graph, serial queues, fine-grained scheduling and actual power/thermal envelope |
| Concurrent Mac work | The one-worker treatment improved local timer tails in all three pairs | Real inference/AV, memory/GPU/thermal contention and power-management mechanism |

**Earlier Ethernet disposition, before the continuation below:** I confirmed that a connection with existing material can be coordinated. All Wi-Fi/local cells have ended, and I need to connect the Pi to the same router while preserving Wi-Fi/Mac configuration and physical isolation. Connection and actual wired route are **not yet confirmed or measured**. No wired result is invented. The finite comparison is prepared; it must wait for that physical confirmation. A Pi-only cable will not be called an entirely wired Mac–Pi route. Any later result belongs in a dated continuation of this record.

The evidence supports multiple contributing mechanisms, not a single “bad Wi-Fi”, “bad Pi” or “bad Colima” diagnosis. Retain the current hardware and prioritize bounded, observable queue/dispatch behavior and clock-exchange diagnostics. **B stays OPEN / NO-GO. A/E1 is unchanged; C and D remain open.** No acceptance rerun, production deployment, persistent configuration change or motion is authorized by this report. At the close of the initial Wi-Fi/local stage, all finite diagnostic workers had ended; temporary Pi source trees were removed after their workers exited, and a read-only container check found no running containers. Ordinary existing runtime/service logs remain private. No commit or push was performed.


<a id="owner-connected-ethernet-continuation--28-december-2026"></a>

## Ethernet continuation — 28 December 2026

**Completed disconnected diagnostic evidence, not acceptance.** After the initial record, I connected the Pi by Ethernet and disabled its Wi-Fi, then confirmed that compute power had been disconnected and reconnected during preparation. This explains the different boot identity; it is **not an observed spontaneous reboot during a test**. Read-only preflight confirmed the selected Pi route and its reply route to the Mac use Ethernet, physical carrier is present, and the Wi-Fi interface is administratively down. The Mac route still uses its Wi-Fi interface. This is **Pi Ethernet / Mac Wi-Fi**, not a fully wired link. The diagnostic tools made no interface, radio, router, account or persistent configuration changes and did not restore Wi-Fi.

The Pi kernel, Python and exact ROS Base/RMW/rclpy package builds match the earlier Wi-Fi preflight. The ROS containers use the existing image's immutable ID `sha256:2102f8aa1587be1d181a2c841e583be1d1b7126c16bb81b2fb623a1a56f3b117` with `--pull=never`; no image/package was installed or replaced. Source hashes match the preceding record. Raw tests use diagnostic revision 5, whose post-window RTT accounting and ROS-domain validation corrections are already documented; frame generation, buffering and socket traffic are unchanged. Both series are compared using the same sequence-matched summarizer.

Six native socket cells and nine ROS cells repeated the previous short protocol: 40-byte payloads, 20 Hz, two-second warmup, ten-second measurement and one-second drain, three repetitions per condition, reversing order in repetition 2. Raw traffic ran approximately **19:37–19:39 UTC**; ROS results were saved approximately **19:40–19:44 UTC**. The pre-ROS state snapshot was at **19:40 UTC**. A later postflight at **20:11 UTC** observed the same Ethernet/up and Wi-Fi/down state, unchanged boot and router process relative to that wired pre-ROS snapshot, router restart count zero and firmware flags zero. These snapshots are not continuous observation of the intervening interval, and flags after my power cycle cannot establish earlier power history. Existing Mac applications were preserved; no deliberate added load was used.

This continuation is a **configuration comparison**, not an isolated RF causal estimate: the Pi link medium, its Wi-Fi administrative state and its boot/router lifetime changed, and the earlier block ran roughly two hours before these measurements. There is no restored Wi-Fi A2 block or matched repeatable background workload. Consequently, lower RTT observations cannot be assigned numerically to Ethernet alone, nor can this run rule out rare tails. Physical isolation, synthetic traffic and all safety limits remain unchanged.

### Native socket results with the Pi on Ethernet

Every cell returned **200/200 measured echoes**, hence **600/600 per transport** and **1,200/1,200 overall**. Each entry below gives repetitions 1 / 2 / 3.

| Transport | RTT p50, ms | RTT p99, ms | RTT maximum, ms | Pi receive maximum gap, ms |
| --- | --- | --- | --- | --- |
| UDP | 4.97 / 5.03 / 4.90 | 93.48 / 61.67 / 56.93 | 95.90 / 67.29 / 62.07 | 143.59 / 108.02 / 103.26 |
| TCP | 5.14 / 5.06 / 4.89 | 84.26 / 55.85 / 92.15 | 85.83 / 99.14 / 93.81 | 131.66 / 136.60 / 138.34 |

Observed medians are around 5 ms, lower than the earlier native Wi-Fi medians around 11–12 ms. However, compressed arrivals remain: UDP has **6 / 7 / 5** receive gaps below 1 ms and TCP **9 / 3 / 5**, per 200 measured messages. The Pi's radio is therefore **not required** for this batching symptom. The remaining Mac radio/socket path is a candidate, while user-space timestamps still cannot locate the exact queue or RF contribution. A source-rate average of 20 Hz does not imply evenly spaced reception. Maximum simple frame-processing timestamp intervals were below 0.22 ms; this is not authenticated gate or serial processing.

### ROS/Zenoh results with the Pi on Ethernet

| QoS | Measured sends / echoes (three repetitions) | Loss %, 1 / 2 / 3 | RTT p99, ms, 1 / 2 / 3 | Maximum no-echo gap, ms, 1 / 2 / 3 |
| --- | --- | --- | --- | --- |
| BE1 | 600 / 578 | 4.0 / 4.5 / 2.5 | 101.55 / 47.85 / 56.44 | 159.63 / 139.38 / 138.36 |
| R1 | 600 / 574 | 4.0 / 4.0 / 5.0 | 59.46 / 83.07 / 36.56 | 142.89 / 149.41 / 128.18 |
| R10 | 600 / 600 | 0 / 0 / 0 | 94.07 / 91.69 / 78.83 | 135.31 / 133.96 / 119.84 |

All six depth-1 cells retain their original loss-criterion **FAIL**. All three R10 cells satisfy the reused echo probe's short-window criteria, but are **not E2 PASS**: no actual signed permit origin-age/valid-silence result, typed grant/gate/serial stub, deployed trust, representative load or long-duration qualification is supplied here. Echo completeness and a no-echo gap are not authenticated authority. Pi arrival maxima were **110.77 / 136.06 / 135.04 ms** (BE1), **145.02 / 141.07 / 126.04 ms** (R1), and **135.21 / 133.15 / 119.95 ms** (R10). The maximum sender interval across these nine cells was below 81 ms. Do not equate any of these observations with electrical disable or apply them to relax the 150 ms ceiling.

The depth-sensitive availability problem **persists with the Pi radio disabled**, both with best-effort and reliable depth 1. Together with the earlier controlled Pi-local burst reproducer, this strengthens the queue/dispatch hypothesis and rejects “the Pi Wi-Fi alone explains everything.” It does not prove that the Mac Wi-Fi alone is responsible or identify a particular middleware queue. Depth 10's better short result is useful diagnostic evidence, not authorization to change the canonical QoS or admit stale queued authority.

### Updated disposition

The RCA now retains **78 completed short diagnostic cells**, including these **15 additional** Ethernet-configuration controls. Earlier failed/partial attempts and all prior E2 acceptance failures remain unchanged. The public aggregates include both network conditions, actual denominators, source hashes and sanitized pre/postflight facts; endpoints, boot identifiers, network inventories and raw logs stay private.

The next zero-purchase work remains: instrument publisher/transport/subscription ready and dispatch points with bounded recording; then test a reviewed ingress/queue policy against compressed arrivals using the actual typed authenticated profile and disconnected serial stub, preserving immutable original deadlines and terminal retirement. If an already available Mac Ethernet connection can be coordinated later, a fully wired control would help isolate the remaining RF leg; no adapter purchase or interface change is assumed. Do not restart the complete E2 acceptance campaign merely because R10 passed three ten-second echo windows.

**B remains OPEN / NO-GO; A/E1 and every acceptance limit are unchanged; C/D remain open.** No inference, physical motion, actuator connection, production provisioning, persistent configuration change, commit or push was performed by this continuation. The Ethernet/Wi-Fi state I selected is left as found. Temporary source trees were removed after finite workers exited; final process checks are recorded privately.


### Retained probe teardown defect

Final stderr review confirms the existing `rcl_shutdown already called` exception after intentional SIGINT timeout in **all nine wired echo terminations**. The earlier RCA Wi-Fi ROS and Pi-local ROS cells retain the same exception in nine terminations each (**27/27 RCA ROS echo workers**); the older E2 campaign already records this defect. Timeout exit 124 alone masks this teardown failure, so this report does **not** claim clean ROS echo termination. Raw stderr and exception flags are retained, and the original source is unchanged.

For these controls the client measurement and drain finish before the bounded echo timeout, so this later shutdown exception cannot explain their earlier missing echoes. It is a separate reproducibility/cleanup defect to correct and verify before future qualification, not an excuse to relabel an availability FAIL or a reason to repeat the unchanged acceptance matrix. All bounded processes nevertheless exited and the temporary source trees were removed. The 78 count denotes completed traffic/timer measurement windows with their recorded defects, not 78 successfully qualified process runs.
