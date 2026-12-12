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
| A2 | Gearmotors | 12 V DC with Hall encoder, JGB37-520 class, 150–200 rpm | 2 | Ratio, torque (up to 21 kg·cm advertised for some variants), stall current, encoder resolution |
| A3 | Wheels | Ø 85–100 mm with rubber, and axle mounts | 2 | Shaft diameter, grip |
| A4 | Passive support | Caster wheel or ball caster | 1–2 | Height relative to the drive wheels |
| A5 | Driver | Dual H-bridge, ≥ 3 A continuous per channel, with current limit | 1 | Voltage, current, 3.3 V logic |
| A6 | Microcontroller | ESP32-S3-DevKitC-1 N16R8, dual USB-C | 1 | Free pins for encoders and e-stop |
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

| Ref | Item | Candidate | Qty | Verify on datasheet |
| --- | --- | --- | --- | --- |
| C1 | Microphones | ReSpeaker XVF3800 USB 4-mic array | 1 | Stock, Linux ARM compatibility. **Becomes optional**: audio goes through the iPhone 7 (see [`iphone-head-sensors.md`](../design/iphone-head-sensors.md)); buy only if the H1 echo test fails (track H in [`phases.md`](phases.md)) |
| C2 | Speaker | USB or amplifier of ≥ 3 W | 1 | Noise level, voltage. **Do not buy** until the iPhone 7 speaker has been tested: audio comes out of the phone and an external speaker breaks its echo reference unless the XVF3800 (C1) is used. Without it, the front grille of the body is not printed |
| C3 | Screen | iPhone 7 and iPhone 6s already owned (138 × 67 mm; the 6s must first be released from its Apple Account and updated to iOS 15.8.x), or a recycled Android (≥ 9, ≤ 250–300 g, no MDM); or a 5–7" display | 1–2 | Roles and setup in [`iphone-head-sensors.md`](../design/iphone-head-sensors.md); geometry in [`multi-screen-head.md`](../design/multi-screen-head.md); battery health of both phones to check (replace batteries before mounting) |
| C4 | Tilt (optional) | A tilt servo with enough torque for the head (≤ 300 g); the base provides horizontal rotation (see [`android-face.md`](../design/android-face.md)) | 1 | Torque of ~5 kg·cm or more (E) against a head of ~0.42 kg; ±20° travel (see [`multi-screen-head.md`](../design/multi-screen-head.md)) |
| C5 | Physical buttons | "Stop" and "Talk" | 2 | — |
| C6 | Mouth (optional) | 128 × 32 mm LED matrix (four 8 × 8 modules, 32 × 8 LEDs) with MAX7219 or similar; it needs that width to cover the Home buttons ([`multi-screen-head.md`](../design/multi-screen-head.md)) | 1 | Voltage, brightness, controller and power; 4-in-1 module of 128 × 32 mm |
| C7 | Head power | Dedicated 5 V step-down with 2–3 USB outputs (≈ 4–6 A in total with two phones and the mouth), **Apple charge signaling** (or auto-detect) on each phone output, **one charge switch per phone** (MOSFET or load switch) commanded by the SBC to keep the batteries between 40 and 80 %, and flexible angled low-profile Lightning cables with strain relief | 1 | Real current (measure consumption), that the phones draw full current with the chosen signaling, switch rating, cables suited to flexing, outside the Pi USB ports |
| C8 | Head frame | Spine with three branches and a half-tube cap with two slots and a 10 mm visor (or two visors), printed by a service (PETG or ASA/ABS), with a lower tray of two brackets per phone (leaves the Lightning port, speaker and microphone free) and a cable channel; plus a detachable connector | 1 | Quote the same STL with several print services and add shipping. Plan for 2–3 iterations |
| C9 | 3D printer (optional, alternative to C8) | Bambu Lab A1 mini | 1 | Print volume (~180 mm per side, verify), PETG yes; ASA/ABS need an enclosed chamber |

In the "two eyes and a mouth" architecture, C3 becomes 2 reused phones and C6 replaces a third phone. C4 and C6 are optional. If audio goes through the iPhone 7 (current design), C1 and C2 are not needed. The 12 V→5 V converter of A10 is sized for the SBC, not for the head.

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
- Controller and datasheet of the LED matrix (C6) and of the head step-down (C7); both are estimates without a datasheet.
- That the host can talk ROS 2 over the network: Docker on macOS does not expose the host network as Linux does, and multicast DDS discovery may fail over WiFi. Try rmw_zenoh, a DDS discovery server or a bridged-network VM before buying block B.

## References

- [Hugging Face SO-101 (Hackster)](https://www.hackster.io/news/hugging-face-launches-the-so-101-an-upgraded-low-cost-3d-printable-autonomous-robot-arm-532360f441eb)
