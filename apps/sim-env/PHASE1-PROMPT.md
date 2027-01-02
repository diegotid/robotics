# Prompt for the next session: first part of phase 1

> **Historical — 24 Dec 2026.** Completed historical task brief; do not execute as a new Turtle Duo task. See [the current project direction](../../README.md).

## TL;DR

Historical work brief for the first custom-base simulation phase, retained as evidence of the original plan; it is not a new Turtle Duo assignment.

## Original dated record — preserved

The sections below retain their original scope, assumptions, instructions and results. “Current”, “first version”, “next” and any purchase/deployment gates refer to that earlier design or test date. They do not authorize a Turtle Duo task. Use the [current Turtle Duo baseline](../../docs/platform/turtle-duo.md) and its canonical block references; preserve every historical FAIL and limitation.

Paste this into a coding agent that has a shell on the Mac, opened in the root of this repo. The environment spike is finished; this starts the real phase 1 work.

```text
Read README.md, docs/platform/historical/phases.md (Phase 1), docs/platform/historical/custom-base.md and
apps/sim-env/README.md first. The environment spike is done and committed: Gazebo Harmonic
(gz-sim 8.15.0) runs headless in the arm64 container robotics/sim-env:jazzy under Colima, with
software-rendered gpu_lidar (approach A), Nav2 and SLAM Toolbox installed, and link_replay.py
verified. Do not redo it.

Task: implement only the first part of Phase 1, in this order, checking each step by running it:
1. URDF of the differential base using the dimensions and masses in custom-base.md.
2. A minimal world: corridor to play corner, with one obstacle and one threshold.
3. The ros_gz bridge for /cmd_vel, /odom, /tf, /scan and /clock, plus a teleoperation test.
Stop there and report. Do not configure Nav2 or SLAM yet.

Rules: write only in this repo (new work under apps/sim-env/ or a new apps/ folder), never in
unrelated repositories or directories. Everything in English, synthetic data only, no
hardware, no secrets, no personal data. Internet only to download packages at build time. Use the
existing image; if it needs changes, extend it, do not edit apps/ros2-link/docker/Dockerfile. The
simulation must run in real time (link delays are wall-clock; the measured real-time factor is
0.94). Time-box each problem: after three failed approaches, stop, record what was tried, and move
on. Do not commit or push without asking. Do not claim anything you did not run. Leave the
uncommitted files that are not yours alone (apps/head-bridge/examples/audio_check.py and the
JSON files in apps/ros2-link/results/).
```

Before starting: the Colima VM must be running (`colima start`). Known gaps from the spike (see the "Unverified" section of `README.md`): only `/camera`, `/lidar` and `/clock` have been bridged, and Nav2 and SLAM have only been started idle.
