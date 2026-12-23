# Bill of materials (BOM) of the custom base

Candidates and quantities for the platform of [`custom-base.md`](custom-base.md). Purchases are made by block and only once the gate in [`phases.md`](phases.md#purchase-gates) is met.

**Status:** nothing bought or validated. This list deliberately carries no prices or store links: both go stale quickly, especially for boards with a lot of RAM. Look up current prices before each order.

## Compute decision: three variants

The host (Mac or mini-PC) already runs voice, LLM and memory. The variant decides where Nav2, SLAM and perception run.

| Variant | What goes onboard | What the host does |
| --- | --- | --- |
| **T · Light robot** (recommended to start) | ESP32-S3 plus a small SBC that only runs drivers and transmits lidar, camera and audio | Nav2, SLAM, AprilTag, perception and agent, over WLAN |
| **M · Pi 5** | Nav2, SLAM and docking on an 8 GB Raspberry Pi 5 | Heavy perception and agent |
| **E · Jetson** | Everything above plus CUDA | Agent and training |

In all three, the microcontroller keeps the watchdog, the bumper, the edge sensors and the stop, and the robot can still play basic sounds stored locally if the host goes down. If the WLAN goes down, the robot stays stopped. The architecture is the same: the ROS 2 nodes can be moved from the host to the robot without redesigning anything.

## Block A · Base and control (phase 2)

| Ref | Item | Candidate | Qty | Verify on datasheet |
| --- | --- | --- | --- | --- |
| A1 | Chassis | Plates of aluminum, ABS or plywood, 4–6 mm; or a 2WD kit | 1 | Weight, battery space, ground clearance |
| A2 | Gearmotors | 12 V DC with encoder, about 60–100 rpm, able to give about 8 kg·cm at the wheel in short peaks ([`drive-torque.md`](drive-torque.md)). Candidate: Pololu 37D metal gearmotor 12 V, 100:1, 64 CPR encoder (100 rpm no load, 34 kg·cm extrapolated stall, 5.5 A). A JGB37-520 listing checked on 21 Dec 2026 (107 rpm, 12 V) gives only 3 kg·cm of stall torque, too little | 2 | Continuous torque (not the extrapolated stall), stall current against the driver, mass, shaft and mounting |
| A3 | Wheels | Ø 85–100 mm with rubber, and axle mounts | 2 | Shaft diameter, grip |
| A4 | Passive support | Caster wheel of Ø 50 mm or a ball caster of similar radius (the 7 mm rug edge of the survey; Ø 30 mm is not enough, see `drive-torque.md`) | 1–2 | Height relative to the drive wheels, keeping the chassis level |
| A5 | Driver | Dual H-bridge, ≥ 3 A continuous per channel, with current limit | 1 | Voltage, current, 3.3 V logic |
| A6 | Microcontroller | Freenove ESP32-S3 Development Board Kit (FNK0099A, 8 MB flash, 8 MB PSRAM), dual USB-C | 1 | Free pins for encoders and e-stop |
| A7 | Battery | 4S LiFePO4 pack (≈ 12.8 V), 6–10 Ah, with integrated BMS | 1 | BMS current, cutoff voltage, connector |
| A8 | Charger | Specific to 4S LiFePO4 (14.6 V), 2–3 A | 1 | Chemistry, charge cutoff, connector |
| A9 | Protection | Inline fuse and accessible physical cutoff switch | 1 | Fuse rated current |
| A10 | Conversion | DC-DC 12 V → 5 V (3–5 A) for the SBC | 1 | Peak current of the chosen SBC |
| A11 | Bumper | Soft front with 2–3 microswitches | 1 | Actuation force |
| A12 | Wiring and mechanics | XT30 connectors, hardware, heat-shrink tubing | — | — |

## Block B · Perception and navigation (phase 3)

### Common to the three variants

| Ref | Item | Candidate | Qty | Verify on datasheet |
| --- | --- | --- | --- | --- |
| B1 | 2D 360° lidar | LD19 class (for example youyeetoo FHL-LD19); alternative Hiwonder LD19 D500 or D500 from other sellers (more seller risk) | 1 | UART interface, 5 V, ROS 2 driver, mounting height |
| B2 | IMU | BNO085 or another with fusion | 1 | Mount away from motors |
| B3 | RGB camera | USB, wide angle, for AprilTag and close-range vision | 1 | Resolution, H.264 or MJPEG format |
| B4 | Edge sensors | ToF or IR pointing at the floor | 3–4 | Range, ambient light, dark floor |
| B5 | Storage | microSD 32–64 GB (A2) | 1 | Reliability |

### Compute by variant (choose one)

| Ref | Variant | Candidate | Notes |
| --- | --- | --- | --- |
| B6-T | **T · light** | Raspberry Pi Zero 2 W | 512 MB and 2.4 GHz WiFi only. Measure before depending on it |
| B6-T2 | T · alternative | 2 GB Raspberry Pi 4 | Dual-band WiFi and USB 3 |
| B6-M | **M · Pi 5** | 8 GB Raspberry Pi 5 | Plus active fan, 27 W power supply and NVMe SSD |
| B7-M | M · extras | Active cooling, 27 W power supply or suitable DC-DC, 256 GB NVMe SSD | — |
| B6-E | **E · Jetson** | NVIDIA Jetson Orin Nano Super Developer Kit | Check shipping and stock; availability varies by distributor |
| B7-E | E · extras | 256 GB NVMe SSD | — |

## Block C · Head and voice (phase 4)

Cleaned on 12 December 2026 after confirming the phones: audio and screens come from the two owned iPhones, so the microphone array, the speaker, the LED matrix and the alternative screens are out of the core list. The head now has tilt and pan ([`multi-screen-head.md`](../design/multi-screen-head.md#pan-horizontal-turn)); the cabling is in [`head-cabling.md`](../design/head-cabling.md).

| Ref | Item | Candidate | Qty | Verify on datasheet |
| --- | --- | --- | --- | --- |
| C3 | Screens | iPhone 7 (upper, eyes) and iPhone 6s (lower, mouth, rotated 180°), **already owned**, stacked in landscape (138 × 67 mm each; the 6s must first be released from its Apple Account and updated to iOS 15.8.x) | 2 (owned) | Roles and setup in [`iphone-head-sensors.md`](../design/iphone-head-sensors.md); battery health of both phones to check (replace batteries before mounting) |
| C4a | Tilt servo | Servo with enough torque for the head | 1 | ~5 kg·cm or more (E) against a head of ~0.35 kg; ±20° travel |
| C4b | Pan servo | Metal-gear servo of ~25 kg·cm, ball bearing, in the body under the lid | 1 | Choose by backlash and shaft strength, not torque (~8×10⁻⁴ kg·m² of inertia, E). **180° version is enough** (±90° is its full travel); check on the real unit that it reaches ±90° before the stops |
| C4c | Pan bearing | Thin-section or thrust bearing / small turntable at lid level | 1 | Takes the weight and the moment of the head so the servo shaft only turns it; bore ≥ 25 mm for the cables |
| C5 | Physical buttons | "Stop" and "Talk" | 2 | — |
| C7 | Head power | Dedicated 5 V step-down with 2–3 USB outputs (≈ 4–6 A in total with two phones), **Apple charge signaling** (or auto-detect) on each phone output, **one charge switch per phone** (MOSFET or load switch) commanded by the SBC to keep the batteries between 40 and 80 % | 1 | Real current (measure consumption), that the phones draw full current with the chosen signaling, switch rating, outside the Pi USB ports |
| C13 | Servo supply | Separate 5–6 V step-down, ≥ 3 A, for tilt and pan, behind the physical stop | 1 | Servo stall current of the chosen models; do not share it with the head supply (C7) |
| C8 | Head frame | Spine, two cradles with retention rails (one per phone), pan plate and ring, cable channel; printed by a service (PETG or ASA/ABS). Brief in [`head-frame-brief.md`](../design/head-frame-brief.md) | 1 set | Quote the same STL with several print services and add shipping. Plan for 2–3 iterations |
| C10 | Lightning cables | **Right-angle (90°) low-profile** Lightning, ~30 cm, flexible: 2 for the phones + 1 spare | 3 | Plug size against the 26 mm of free space behind each phone (not measured); flex life; power-only cables are enough in phase 4 (Wi-Fi link) |
| C11 | Detachable connectors | 2 inline USB-A couplers (one per phone cable) and a 3-pin servo connector for the tilt servo, at the neck bulkhead | 1 set | Contact retention under vibration; the connectors turn with the head |
| C12 | Cable protection | Spiral or braided sleeve, ties, grommets and printed plug clamps | 1 set | Sleeve diameter against the Ø20 mm channel |

The 12 V→5 V converter of A10 is sized for the SBC, not for the head. The printed clamp that holds each Lightning plug is part of C8.

### Contingency (not in the totals)

Buy only if the test says so.

| Ref | Item | Candidate | Qty | Condition |
| --- | --- | --- | --- | --- |
| C1 | Microphones | ReSpeaker XVF3800 USB 4-mic array | 1 | The H1 echo test fails (track H in [`phases.md`](phases.md)) |
| C2 | Speaker | USB or amplifier of ≥ 3 W | 1 | Only together with C1 (it needs the XVF3800 echo reference); also adds the front grille of the body |
| C9 | 3D printer | Bambu Lab A1 mini | 1 | Only if the print service becomes too slow or expensive; replaces C8's service. Print volume ~180 mm per side (verify): the largest part (~150 mm) fits |
| C14 | USB hub and micro-USB OTG adapter | Hub (ideally with per-port power switching) + OTG | 1 each | Phase 5 / variant T only, if the head link moves from Wi-Fi to USB (the Pi Zero 2 W has a single data port). Open risk: data and fast charging on one Lightning cable are not verified together (see [`head-cabling.md`](../design/head-cabling.md)) |

Removed from the list: the LED mouth (C6, discarded on 12 December 2026), the recycled-Android and 5–7" display alternatives of C3, and the navigation camera is **not** part of this block (it is B3 in block B).

## Block D · Dock (phase 5)

| Ref | Item | Candidate | Qty |
| --- | --- | --- | --- |
| D1 | Charging base | Plate with two spring contacts, power supply and protection | 1 |
| D2 | Dock marker | Printed AprilTag | 1 |

## Block E · Optional arm (phase 7)

SO-101 with LeRobot. Do not buy until there is a concrete task.

## Not included

Shipping, customs, the arm and a new host are outside this list. Do not buy a host until the prototype has been measured on the Mac, as [`microduck.md`](../earlier-options/microduck.md) indicates.

## Pending verifications

- Stock and availability of the Zero 2 W, the 2 GB Pi 4 and the Pi 3.
- Motor datasheets: torque, stall current and encoder resolution. Calculate the torque for the house thresholds.
- BMS compatibility, cutoff voltage and charger of the chosen LiFePO4 pack.
- Shipping and stock of the ReSpeaker and the Jetson.
- ROS 2 Jazzy compatibility with the chosen board (on Jetson, with JetPack 7.2) and with the LD19 lidar driver.
- iPhone head (see [`iphone-head-sensors.md`](../design/iphone-head-sensors.md)): real echo cancellation and volume of the iPhone 7 in a room (they decide whether C1 and C2 are bought), battery health of both phones, and measured weight and consumption of the phones.
- Datasheet of the head step-down (C7) and of the servo supply (C13); both are estimates without a datasheet.
- Pan servo (C4b): model, real travel (must reach ±90°), backlash and price; right-angle Lightning cable (C10): exact plug dimensions and price (no verified price yet).
- That the host can talk ROS 2 over the network: Docker on macOS does not expose the host network as Linux does, and multicast DDS discovery may fail over WiFi. Try rmw_zenoh, a DDS discovery server or a bridged-network VM before buying block B. **Tested on Dec 16th 2026:** rmw_zenoh with the router on the Pi and the Mac session in client mode delivers messages over Wi-Fi, from a Colima container; latency and loss are still to measure.

## References

- [Hugging Face SO-101 (Hackster)](https://www.hackster.io/news/hugging-face-launches-the-so-101-an-upgraded-low-cost-3d-printable-autonomous-robot-arm-532360f441eb)
