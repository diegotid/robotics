# Compute thermal and power check (Dec 15th 2026)

> **Evidence — 24 Dec 2026.** Dated CPU-only baseline; not validation of the new integrated workload. See [the current project direction](../../README.md).

[Index](README.md) · Previous: [Two-phone face](2026-12-14-two-phone-face.md) · Next: [ROS 2 link between the Pi and the Mac](2026-12-16-ros2-wifi-link.md)

**Variant:** T (2 GB Raspberry Pi 4, the alternative in [`bom.md`](../platform/historical/bom.md)) · **Hardware:** Raspberry Pi 4 Model B, 2 GB, in an aluminium case with two fans, USB-C power meter, 32 GB microSD · **Status:** done for power and temperature under CPU load; peripherals not yet measured

## TL;DR

15 Dec CPU-only test: the ventilated Pi 4 reached 45 °C and about 5.8 W peak without throttling; integrated peripherals and runtime still need measurement.

## Original dated record — preserved

This entry records that milestone, including the next steps known then. It is not a live implementation or acceptance checklist; consult the [current Turtle Duo roadmap](../platform/turtle-duo-roadmap.md) for present gates and status. Original observations and media below are unchanged.

## Goal

Decide whether the Pi 4 can be the onboard computer of variant T, where the Pi runs only the drivers and the Mac runs navigation and perception ([`custom-base.md`](../platform/historical/custom-base.md)). The bill of materials asks for the board's maximum power draw and a temperature check before relying on it ([`bom.md`](../platform/historical/bom.md)).

## What was done

I kept variant T because the design keeps the heavy processing on the Mac at the start. I chose the 2 GB Pi 4 over the Pi Zero 2 W because it has 64-bit Linux, gigabit Ethernet and dual-band Wi-Fi.

I first tested the bare board. A four-worker CPU stress test for three minutes reached 83 °C, and the firmware reported throttling flags (`throttled=0x80008`). The board needed a case.

I fitted it in an aluminium case with two fans, powered from the 5 V GPIO pins. I placed thermal pads on the CPU and the RAM on the upper face. I could not confirm the placement of the pad on the lower face against a manual, so I left it as the case layout suggests. Both fans spin.

<p align="center">
  <img src="media/2026-12-15-pi-case-power.jpg" alt="Raspberry Pi 4 in a black aluminium case with two fans, connected through a USB power meter that reads 5.06 V and 0.60 A" width="420">
</p>

I placed the USB-C power meter between the supply and the board. With the case mounted and the fans turning, the meter read 5.06 V and 0.60 A. A later reading showed 5.05 V, 0.63 A and 3.19 W, with the meter at 24 °C.

I then ran the same stress script for three minutes, sampling the temperature and the throttling flags every 10 seconds while I watched the meter.

## Result

With the case, the maximum temperature was 45 °C, against 83 °C without it, and the throttling flags stayed at `0x0` the whole time. The lowest supply voltage was 4.99 V, above the 4.75 V minimum. The maximum current was 1.159 A, about 5.8 W at 5 V, under CPU load alone.

For variant T, the 2 GB Pi 4 passes the thermal and power checks, and the 32 GB microSD card is large enough.

## Problems

The 1.16 A figure covers only the CPU. The lidar, the camera and Wi-Fi will add to it, so I need to repeat the measurement with them connected. The lower thermal pad is unverified, which matters if the case is removed or refitted.

## Next step

Add a 2 GB swap file, install ROS 2 Jazzy, measure free memory with the drivers running, and repeat the power measurement with the peripherals connected. The first ROS 2 test between the Pi and the Mac over Wi-Fi is still open, so I am tracking it as a separate step.

## References

- [`custom-base.md`](../platform/historical/custom-base.md): compute variants and architecture
- [`bom.md`](../platform/historical/bom.md): bill of materials and pending checks
- [`compute-topology.md`](../platform/historical/compute-topology.md): where each function runs
