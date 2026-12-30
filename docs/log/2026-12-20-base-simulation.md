# The base navigates in simulation on the Mac (Dec 20th 2026)

> **Evidence — 24 Dec 2026.** Dated original-base experiment. Short-outage recovery is historical evidence, not permission for Turtle Duo to resume motion automatically. See [the current project direction](../../README.md).

[Index](README.md) · Previous: [ROS 2 link between the Pi and the Mac](2026-12-16-ros2-wifi-link.md) · Next: [From the custom base to Turtle Duo](2026-12-24-turtle-duo-redesign.md)

**Hardware:** none; MacBook Pro M1 Pro with a Colima VM of 4 vCPUs and 8 GiB · **Status:** done for the acceptance criterion, with the limits listed below; everything is synthetic and nothing was measured on a robot

## TL;DR

20 Dec synthetic original-base simulation demonstrated route navigation, obstacle stop and command-loss handling. Old short-outage resume behavior is not permitted in Turtle Duo.

## Original dated record — preserved

This entry records that milestone, including the next steps known then. It is not a live implementation or acceptance checklist; consult the [current Turtle Duo roadmap](../platform/turtle-duo-roadmap.md) for present gates and status. Original observations and media below are unchanged.

## Goal

Show that the Mac can run the simulation of the base and the route, and that the simulated robot reaches the play corner, stops in front of an obstacle and stops if the command link drops, even with delay. The acceptance criterion also asks for the CPU load of Nav2 and SLAM, which decides between the compute variants T, M and E.

## What was done

I extended the ROS 2 image from the previous entry with Gazebo Harmonic (gz-sim 8.15.0), Nav2 and SLAM Toolbox. The first question was whether the simulated lidar works without a GPU: it does, headless, with software rendering through EGL, and its ranges matched the known walls of a test world (3.000 m and 2.000 m).

On top of that I built, step by step:

1. **The base.** A differential-drive model of 4.6 kg, 250 mm in diameter and 290 mm wide with its tires, in a synthetic corridor with a threshold, an obstacle and a play corner. The numbers are allocations inside the design targets, not hardware.
2. **Calibration.** At first the wheel odometry read 7.3 % less than the real turn. The cause was the effective wheel separation of the contact model (0.250 m, not the 0.270 m between wheel centres). After correcting it, the error fell below 0.1 % over 36 turns. The route to the corner failed three times because the fixed supports unloaded the drive wheels at the ramp; raising them 5 mm fixed it, and the route then worked 3 times out of 3.
3. **Safety.** A simulated command watchdog (0.5 s) stops the base about 0.77 s and 96 mm after the commands cease, at 0.15 m/s.
4. **Mapping and navigation.** SLAM Toolbox mapped the route by teleoperation, and Nav2 reached the corner goal 3 times out of 3, 111 to 127 mm from it, judged on ground truth. The local collision monitor stopped the robot 0.23 m in front of the obstacle while forward commands kept arriving.
5. **The link.** I put the measured Wi-Fi between Nav2 and the base with the replay tool from the previous work: constant delays of 50, 100 and 200 ms each way, the recorded traces, and outages of 1 to 5 s.
6. **A gate for old commands.** Outages revealed that a command created long ago still counted as new when it arrived late. A simulated velocity gate now rejects commands by age and order and resumes the same goal only after a short outage.

<p align="center">
  <img src="media/2026-12-20-nav2-route.svg" alt="Animated top-down replay of the simulated robot driving from the corridor, over the threshold, to the goal in the play corner" width="620">
</p>

*Replay of a Nav2 run (`nav-2`): the line is the physical path of the robot, drawn as it moves. It plays by itself and repeats. It is drawn from the recorded poses, not rendered by Gazebo. [An interactive version](media/2026-12-20-nav2-route.html) with a time slider and the odometry error is available as an HTML file; open it in a browser.*

## Result

| Check | Result |
| --- | --- |
| Reaches the corner | 3 of 3 runs, 111 to 127 mm from the goal |
| Stops in front of the obstacle | 0.23 to 0.25 m of clearance in every trial, including with the link impaired |
| Constant delay, 50 / 100 / 200 ms each way | 3 of 3 arrivals each, no watchdog expiry while moving |
| Outage of 1 to 1.75 s | 3 of 3 arrivals, but the 0.5 s watchdog expires while moving |
| Outage of 2 s | 1 of 3 without the gate (Nav2 refuses transform data about 1 s old); 0 of 3 with it, because 2 s equals the resume window |
| Outage of 5 s | 0 of 3 |
| After a 5 s release | 0 mm of motion with the gate, 0.85 to 4.11 mm without it |
| Nav2 CPU while navigating | About 0.8 cores |
| Nav2 and SLAM active together | 0.73 to 0.81 mean cores, 0.91 at the 1 s peak, with 3 valid arrivals |

The CPU figures do not include voice, the language model or the transport, and they come from a Mac VM: they cannot be converted into Pi or Jetson cores. They support keeping variant T as the design candidate, conditional on the real link and the full host workload. They do not justify choosing M or E.

The decision that came out of the outage tests: after a short outage the robot resumes the **same goal** if the gap was at most about 2 s and Nav2 has not aborted; otherwise it waits for a new goal. I updated the stop wording in the platform documents ([`custom-base.md`](../platform/historical/custom-base.md), [`compute-topology.md`](../platform/historical/compute-topology.md) and the acceptance criteria of the base) accordingly, and wrote the policy in [`command-freshness.md`](../platform/historical/command-freshness.md).

## Problems

- **The real-time factor.** The simulation has to run at real time because the replay delays are wall-clock. In the first link matrix 9 of 36 trials missed that, and 19 of 78 attempts of the gate tests did; in the last combined Nav2 and SLAM test, 3 of 6 attempts did. I kept every invalid attempt and repeated them, but I did not find the cause.
- **A deterministic, synthetic model.** The repeats give almost the same numbers, so they say nothing about the repeatability of a real robot. The calibrated wheel separation is specific to this contact solver, and the 5 mm support clearance is a modelling assumption.
- **The real link is close to the simulated limit.** In the four 1-hour runs of [`wifi-network.md`](../platform/wifi-network.md), channel 44 had four to five stalls over 250 ms per hour (longest gaps 750 and 994 ms), and channel 112 had one of 2.07 s. The simulation recovers from outages up to 1.75 s and fails at 2 s, so on this network the watchdog will stop the robot several times an hour, and the worst stall measured is at the simulated failure point. Changing the channel did not remove the stalls.
- **Not tested.** Asymmetric links, real clocks, real casters, thresholds and rugs, the ESP32 deadlines, a stamped command type with the Nav2 version of the real robot, and AMCL and SLAM publishing the map frame at the same time.

## Next step

Close the purchase gate of block A: measure the real home route ([`home-route-survey.md`](../platform/historical/home-route-survey.md)), review the motor datasheets and calculate the torque for the tallest threshold. In parallel, look for the cause of the Wi-Fi stalls, since fixing the channel did not remove them: a long timestamped ping from the Pi to the router, and a wired host as a comparison. The watchdog and resume window have to be set against those stalls. The simulated values to replace on the robot are [listed here](../platform/historical/phase1-to-phase2.md).

## References

- [`apps/sim-env`](../../apps/sim-env/README.md): environment, commands and every result with its limits
- [`command-freshness.md`](../platform/historical/command-freshness.md): stale-command policy and its simulated results
- [Simulation hand-over list](../platform/historical/phase1-to-phase2.md): what is closed, what is deferred and what to measure on the robot
- [`wifi-network.md`](../platform/wifi-network.md): the measured link that was replayed
