# Turtle Duo V1 — electrical detail proposal (ED-1)

**2 January 2027 · Proposed/calculated, NOT RELEASED for wiring, procurement, energizing, construction or movement.** This is the Phase 1 electrical design candidate, not an as-built schematic, PCB layout, safety-rated controller or physical result. The [Rev A baseline](../platform/turtle-duo.md), [S01–S14](../platform/turtle-duo-safety.md), [roadmap](../platform/turtle-duo-roadmap.md) and [boundary contracts](../software/turtle-duo-ros2-contracts.md) prevail. A is accepted only for its isolated profile; B is OPEN/NO-GO, C/D OPEN. No safety criterion is changed. The earlier [functional drawing](electrical.svg) remains a conceptual view. These connection-level sheets and component designators establish a candidate for review and quotation; connector footprints, final pin-number ERC, thermal/load proof, competent assembly and circuit release are separate gates. Do not construct from them yet.

## 1. Design decisions and rails

- Separate traction, compute and stationary charging positive rails. No parallel power sources, mains construction, phone-battery modification, bank pass-through or GPIO power for phones. The only shared reference in the robot is the deliberately routed logic/motor common; the external AV charger is galvanically isolated from that reference by optocouplers. No chassis current return. The motor-battery negative and USB logic GND join at the driver star, with separate heavy motor and signal return paths. No motor current through the Pi/ESP header.
- Keep four matched AA NiMH cells (4.8 V nominal; measured maximum must be below 6 V), dedicated 5 V/3 A Pi bank, both front-facing phones, four sonars, two encoders, four NC zones, separate OFF and ARM and accessible green NO. Drive cap is independent of host inference. All movement remains prohibited.
- Prefer independent two-pole physical OFF with a position-monitoring auxiliary changeover contact. The primary candidate is a traceable DPDT switch (NKK S6A, ON-ON, one throw deliberately insulated/unconnected on the power pole). Its listed 20 A/30 VDC **resistive** rating is not a motor-load interruption rating. Verify minimum auxiliary contact load, DC interruption with actual inrush/regeneration, mechanical mounting, terminal insulation and accessible positive OFF. Existing SPST alternatives cannot be promoted merely by their resistive rating. A single-pole alternative needs independent position/inhibit and zero-bus sensing and proof of no latch retention during a brief OFF–ON; see decision ED-D2. Not an E-stop certification. No added second switch purchase until decision.

### Sheet A — power and distribution

```mermaid
flowchart LR
  B[4 matched AA NiMH] --> F[F1 fuse near holder positive]
  F --> S[S0a physical OFF power pole]
  S --> VIN[VIN on Pololu U1]
  VIN --> Q[Carrier reverse-polarity Q1]
  Q --> VM[VMM / driver VM]
  VM --> D[U1 H bridges]
  VM --- P[C1 100uF + C2 100nF + TVS1 + R1 bleeder to GND]
  D --> ML[Left motor]
  D --> MR[Right motor]
  PB[Dedicated 5V 3A power bank] --> PI[Pi USB-C power]
  PI -->|USB-A data/power| ESP[Freenove ESP32-S3 USB-UART]
  PI -->|separate USB-A port| E[U2 protected 5V sensor branch]
  E --> S5[S5: sonar + encoders + level translator]
  ESP -->|3V3 header; verify regulator| L3[L3: gate logic and receiver buffers]
  B --- G[Motor / logic GND star]
  ESP --- G
  E --- G
```

| Designator | Net connections / initial parts | Why / qualification |
|---|---|---|
| J1, F1 | Closed four-AA screw-lid holder; polarized removable XT30 candidate; F1 MTA UNIVAL 1 A screening candidate (2 A alternative only after curve and full wiring analysis), compatible SCI R3-47A holder. F1 before S0, shortest protected unfused run. | Fuse protects wiring, not torque or fast motor fault. Verify exact part, DC breaking capacity vs available cell short current, ambient/temperature and time-current curve. No deliberate battery short. Do not size based on nominal stall only. Rated holder contacts including springs, actual wiring and terminals must withstand fault-clearing energy. |
| S0a/S0b | Power pole common to F1, ON throw to U1 VIN, OFF throw isolated; auxiliary pole common to logic GND, ON throw to `ON_N`, OFF to `OFF_N` (separate circuits, no battery-to-logic connection). | Second pole gives affirmative position evidence, not proof power contact is unwelded; both positions identical/absent invalid. S0 OFF physically interrupts independent of rest of circuit. |
| U1 | Pololu #2130 JP2 VIN/GND; carrier VMM accessible JP1 per [schematic](https://www.pololu.com/picture/view/0J3872); verify actual board silkscreen/revision. C1 Panasonic EEU-FR1C101 (100 uF, 16 V), C2 100 nF/50 V X7R, TVS1 Diodes Inc SMAJ6.0A cathode VMM, anode GND; R1 1 kΩ 0.25 W across VMM. | TVS standoff 6 V, clamp listed 10.3 V at rated pulse, near driver; below 10.8 V operating max only on paper, parasitic overshoot and repetitive regenerated energy unqualified. C1 stores 1.8 mJ at 6 V; bleeder 36 mW at 6 V, nominal 100 ms RC (about 249 ms from 6 to 0.5 V ignoring other paths). S0 interrupts battery but stored/regenerated energy and coast require measurement; not part of 150 ms electrical-inhibit proof. Clamp placement must be on VMM side of Q1, not only VIN. If insufficient, redesign energy absorption, never move TVS threshold above driver rating. |
| U2 | TI TPS2553DBVR, Pi USB-A VBUS to IN, OUT to S5, GND common, EN biased to IN through 10 kΩ, ILIM 60.4 kΩ 1% to GND, FLT open-drain 10 kΩ pullup to S5 (or input rail if S5 falls), 1 uF/10 uF X7R IN/OUT provision, follow datasheet. | 0.5 A upper-limit target, ~0.387–0.491 A calculated for 60.4 kΩ ±1% using TI equations; not a USB PD supply. 4× sonar ~60 mA + 2× encoder <40 mA + logic/translator allowance 30 mA ≈130 mA proposed. Independent fuse/current switch, not ESP 5V pin feed. USB total Pi peripheral limit and actual supply current/rail drop must be measured, including board and outages. U2 FLT or UV inhibits through S5_OK. |
| U3, U4 | TPS3809K33DBVR on L3, TPS3809I50DBVR on S5; 100 nF each; active-low RESET signals become `POR_OK`, `S5_OK` (the latter via 5V-tolerant buffer U8). | Supervisor K33 nominal 2.93 V, I50 nominal 4.55 V, actual threshold/hold and recovery per data sheet. At low/zero supply downstream pulldowns/motor buffer maintain fail-low. Not a substitute for rail tolerance/ESP brownout checks. |
| Harness | Traction flexible 0.5 mm² copper min candidate, 1 m round trip ≈35 mΩ / 35 mV at 1 A; sensor and logic 0.22–0.35 mm² as suitable; twisted motor pair, guarded terminations and strain relief. | Use actual rated terminal/wire/holder pair, derating and fuse. Existing oversized wire/XT30 only if compatible, never force into perfboard/small contacts. No loose Dupont in final robot. Measure ground bounce, no reverse feed via USB, inputs or OFF monitor. |

Power budget: previous Pi CPU-only peak ~5.8 W (~1.16 A at 5 V) is not combined runtime. Proposed ESP 0.2–0.5 A + S5 0.13 A + margin 0.2 A gives roughly 1.7–2.0 A before actual AV/network/CPU peaks and losses. Bank 3 A aggregate, dedicated single output, short 3 A USB-C lead; do not assume port sharing or pass-through. Keep Pi load and power tests separate from traction; no GPIO injection into Pi 5 V. Pi USB peripheral aggregate 1.2 A for Pi 4; qualify actual ESP + sensor current/cables and bank mode. Verify min 5 V rails within manufacturer tolerances, no Pi undervoltage flags/throttling/reboot, temperature in specified limits, and 30 min representative mixed lab load when authorized. A failing bank or rail requires a revised quote, not an extra unprotected supply.

## 2. Motor/driver conflict and current limits (ED-D1)

| Manufacturer source | 6 V motor data | Consequence |
|---|---|---|
| [ROB0005 wiki](https://wiki.dfrobot.com/rob0005/) | 200 rpm no-load, 470 mA locked rotor | Legacy kit specification; not evidence of shipped motor. |
| [FIT0016 product](https://www.dfrobot.com/product-100.html) | 160 rpm no-load, 170 mA max no-load current, 2.8 A max stall, rated load 0.2 kgf·cm, maximum torque 0.8 kgf·cm, 3–7.5 V, 120:1 | Linked replacement/current catalogue; 5.96× legacy stall current, 5.6 A combined at 6 V. The two sources must not be averaged. |
| [Pololu #2130](https://www.pololu.com/product/2130) / [TI DRV8833](https://www.ti.com/lit/ds/symlink/drv8833.pdf) | 2.7–10.8 V operating; carrier ~1.2 A continuous per channel in manufacturer tests, 2 A brief; 160–240 mV current trip, 3.75 μs typical blanking | Stock carrier sense shorted, nSLEEP pulled high. Not acceptable as delivered or as unrestricted 2.8 A/motor driver. |

At 4.8 V, simple cold-resistance scaling of the two maximum stalls yields 0.376 A vs 2.24 A per motor (not measured resistance); even at 4.4 V high case ~2.05 A. At 65 mm tyre, 0.25 m/s corresponds to 73.46 rpm. No-load 160 rpm at 6 V is only a kinematic indication. The high-case motor's nominal resistance estimate 6/2.8 ≈2.14 Ω (legacy ~12.77 Ω), gear friction and loaded torque differ; a current cap may prevent starting or reaching target. No force estimate or speed waiver claimed. Obtain supplier's exact motor SKU/revision/lot, current, no-load/rated load speed, safe continuous load/shaft and payload before kit commitment. Compare actual markings on receipt; if datasheet remains contradictory, competent low-energy resistance/current characterization only after specific bench approval. Never hard-stall on a battery.

**Proposed cap:** use two Bourns CRM1206-FX-R510ELF 0.51 Ω ±1%, 0.5 W low-inductance current-sense resistors R2/R3 at carrier pads R4/R5. At 0.2 V nominal, ~0.392 A/ch; data-sheet trip extremes and resistance tolerance give 0.311–0.476 A/ch (0.160/0.5151, 0.240/0.5049). Compare earlier 0.39 Ω nominal 0.513 A, upper ~0.622 A—above the intended initial 0.5 A. The 0.51 Ω value is a conservative proposed change, not qualified current or peak limit. Worst trip resistor power ~0.115 W, below 0.5 W before pulses/thermal derating. Current during blanking may exceed comparator trip; PWM/freewheel means pack and winding currents differ. Require scope/shunt/current-limited dummy characterization before motor testing. If measured usable torque is inadequate, change matched driver/motor and re-cost with owner review; no increase or bypass by software. Fuse must not be used as a winding current limit.

### Sheet B — driver connection design (carrier modification requires competent help and separate authorization)

```text
ESP raw PWM[4] ── U9 powered-off buffer / gated OE ── 220R ── AIN1/2, BIN1/2
                                                            | 10k each to GND
DRIVE_EN ─────── U9 second channel group ─────────── 220R ── SLP  | 10k to GND
                                               REMOVE actual carrier R3 47k to VMM
nFAULT (FLT, open drain) ── 10k to L3 ── FAULT_OK (hardware + ESP)
AISEN ── R2 0.51R ── GND          BISEN ── R3 0.51R ── GND
         open factory short pads on actual carrier ONLY after approval
AOUT1/2 ── paired twisted wires ── left motor,  100nF/50V ceramic across terminals candidate
BOUT1/2 ── paired twisted wires ── right motor, same (not a single flyback diode)
```

The published #2130 schematic shows carrier R3=47 kΩ to VMM, not a removable logic jumper; an external 10 kΩ pulldown alone could leave ~1.05 V at 6 V with R3 fitted (not guaranteed LOW). Remove/isolate only that verified path, inspect shorts/continuity with no power, install R2/R3 after verifying sense-break location and actual assembly. Never improvise cuts or solder with battery attached. The logic buffer is TI SN74LVC244APWR (Ioff), powered by L3. Group 1 `/OE = !DRIVE_EN`; group 2 `/OE = !H`, one active signal `DRIVE_EN` to SLP, unused inputs tied low; all exposed driver inputs pulled down at carrier. Driver `nFAULT` low clears latch; confirm fault state in actual sleep and missing VM (cannot mask an asserted fault just to wake). Logic when VM off: groups disabled by H; both dark logic and motor-only power orders must show no residual enable/backfeed. SLP high ≥2.5 V, low ≤0.5 V (data sheet); if U9/pulldown or modification cannot satisfy these measured conditions, reject candidate. U1 driver truth table: both IN low/coast; both high/brake (only if validated), opposite inputs drive direction; hardware inhibit coasts. Do not scope floating motor output using a grounded probe clip. Motor electrical/physical stop and rest independently measured in E9; no real traction now.

## 3. Independent gate and monitored OFF

`NC_OK` means continuity only, not detection of every contact fault. All four NC rollers separately wired to logic ground, not series across motor supply; direct hardware AND clears latch on any opening and MCU sees each. At connector: 4.7 kΩ to L3, 220 Ω series into U5/U6 SN74LVC14ADR Schmitt, 1 nF to GND near input; ESD clamp PESD3V3S1UL candidate at each exposed line, short cable, verify min wetting current (~0.7 mA), shield/strain relief and actual contact ratings. Closed-to-ground yields Schmitt high=healthy; open or disconnected yields low=fault. Short-to-ground/stuck closed is not intrinsically detectable: independent proof-test each zone before operation; review if minimum load not met or short detection required. Green/ARM NO to GND use separate 4.7 kΩ pullups, 220 Ω and Schmitt; green pressed clears H through `GREEN_OK` inversion, still a local interaction/stop event, never ARM. Green LED disconnected (no 12 V). ARM is recessed rear physical button; 47 kΩ / 1 µF release debounce candidate with 1 kΩ contact path and Schmitt, measure bounce/held cases (only ARM can be delayed; no deliberate long filtering on fault inputs).

**Off-position/rail sense:** U10 TLV3012BIDBVR comparator powered by L3, REF=1.242 V to IN−, IN+ from independent VMM divider 25.5 kΩ / 10 kΩ (1%), initial threshold 4.41 V typical; allow reference/offset/resistor tolerance and hysteresis, conservative measured threshold, pack total not individual health. Divider ratio 0.282, TVS clamp 10.3 V → 2.90 V. U11 second TLV3012B, independent same divider to IN−, IN+ from its REF 82 kΩ/10 kΩ (~0.135 V), gives `VM_LOW` threshold ~0.48 V typical; do not infer physical OFF from loss of VM or voltage alone. Use B suffix fail-safe inputs; verify powered-off behavior and input limits under transients; separate sense leads to reduce common faults. U12 TMUX1511PWR powered by L3, one switch between a third divider (25.5k/10k, 100 nF to GND) and ADC1 GPIO1, control POR_OK, 100 kΩ ADC pulldown accounted in calibration; unused channels safely terminated. Powered-off protection up to 3.6 V on signal path; divider at 10.3 V clamp <3 V; if real peak exceeds bounds, reject transient design. Use calibrated ADC attenuation, measure compared with meter at multiple voltages, report post-cut VMM not individual cell state. These comparators are not two-channel safety certification. Add supervisor / wire breaks / false-ON to fault analysis; confirmed OFF position AND low VMM required for parked charging.

### Sheet C — discrete logic and local ARM sequence

```mermaid
flowchart TD
  NC[Four NC Schmitt healthy signals] --> H[H: all independent conditions true]
  S0[Aux ON valid + VMM above threshold] --> H
  POR[L3 supervisor + S5 OK / no branch fault] --> H
  G[Green released + run-link present] --> H
  F[U1 nFAULT high + MCU_OK] --> H
  HB[ESP safety-loop rising edges] --> W[U13 LTC6993-2 watchdog, LIVE]
  W --> H
  H -->|asynchronous CLEAR both FFs when low| A[U14A press-seen FF]
  H -->|asynchronous CLEAR both FFs when low| L[U14B arm latch FF]
  P[Physical ARM debounced PRESS edge] --> A
  Z[Raw motor PWM all zero] --> A
  A --> L
  Z --> L
  R[Physical ARM RELEASE edge] --> L
  L --> AND[H AND ARMED = DRIVE_EN]
  H --> AND
  AND --> U9[Default-low SLP and PWM gate]
```

| Logic signal / IC | Exact proposed relation / connections |
|---|---|
| U5/U6 SN74LVC14ADR + U15 SN74HC14N | Four NCs, green, ARM, ON_N, OFF_N, RUN_N, PARK_N receive Schmitt inversion (closed = high); extra inverter gives ARM_RELEASE, GREEN_OK, !ON, !OFF, !RUN, !PARK, PWM_ZERO, !H, !DRIVE_EN as required (use second HC14N if count exceeds six; BOM includes two). Tie all unused inputs to defined state. |
| U16–U20 SN74HC08N (five quad AND) | `NC_ALL = NC1 & NC2 & NC3 & NC4`; `ON_VALID = ON & !OFF`; `OFF_VALID = OFF & !ON`; `RUN_VALID = RUN & !PARK`; `PARK_VALID = PARK & !RUN`; `H = POR_OK & S5_OK & S5_FAULT_OK & M_OK & ON_VALID & NC_ALL & RUN_VALID & GREEN_OK & FAULT_OK & MCU_OK & LIVE`; implement as cascaded 2-input gates, no firmware dependency for direct vetoes. `STOP_OK = ON_VALID & M_OK` status to MCU; use one extra quad AND U21 to cover all intermediates including PARK_OK, PRESS_D, ARM_D, DRIVE_EN and output gating. `PARK_OK = OFF_VALID & VM_LOW & PARK_VALID & POR_OK`; logically exclusive with RUN_VALID. Treat asynchronous fault low as clear, not a temporary mask. |
| U22 SN74HC32N | Three OR gates combine raw PWM[4] → invert using U15 to `PWM_ZERO`; raw PWM inputs 10 kΩ to GND at logic source. Raw zero evaluated at both ARM edges. No software-only claim of zero. |
| U13 LTC6993CS6-2#TRMPBF | Precision rising-edge **retriggerable** timer; TRIG from dedicated heartbeat GPIO via 220 Ω, 10 kΩ to GND. Pin names per manufacturer: TRIG=1, GND=2, SET=3, DIV=4, V+=5 (L3), OUT=6 (`LIVE`). RSET=154 kΩ 1% to GND; DIV Rtop=1 MΩ, Rbottom=523 kΩ (1%, ratio ~0.3434 → DIVCODE 5, NDIV=32768, POL=0). 100 nF at supply. [Evaluation guide Fig 10](https://www.analog.com/media/en/technical-documentation/user-guides/dc1562bfa.pdf) uses these values; t=32768×154k/50k×1 μs ≈100.93 ms. Allocate design target ≤120 ms last qualifying edge→SLP low inclusive uncertainty, retaining ≤150 ms actual S03 ceiling. Datasheet ΔtOUT maximum ±3.0% for NDIV ≥512 over its stated conditions; with 1% R tolerance upper screening ~105.0 ms before temperature coefficient, noise, propagation and measurement uncertainty. Verify actual grade/conditions and divider before using margin; initial transient/noise/power cycling and wiring delay included in release margin; no timing PASS from specification alone. Heartbeat rising each ~10 ms only after safety-loop checks, not PWM/timer interrupt or valid network arrival alone; static high/low expire. Watchdog output low before valid trigger, POR prevents power-up pulse from arming. LTC6993-1/-3 nonretrigger or different edge not equivalent. |
| U14 SN74HC74N dual DFF | Both /PRE tied high, both /CLR = H. FF1 D=`PWM_ZERO`, CLK=`ARM_PRESS`, Q=`PRESS_SEEN`; FF2 D=`PRESS_SEEN & PWM_ZERO`, CLK=`ARM_RELEASE`, Q=`ARMED`. `DRIVE_EN=H&ARMED`. This is a press-then-release **proposal**: physical press recorded only while healthy and raw outputs zero; release also must see healthy zero. Held through reset/fault cannot latch on release without a prior post-fault press. A new complete gesture required; test bounce, near-simultaneous invalidation, metastability, reset release and all power orders. The MCU observes latch rising, creates new arm epoch and waits for fresh grant/permit; ARM never supplies raw drive. If release timing or implementation conflicts with contract, solicit owner approval before adoption. Normal goal completion, timeout, green, fault, stop or cancel MCU_OK low clears both FFs; no auto resume. |
| J_PARK | One captive/keyed six-position socket (Phoenix Contact 1757284 / two plugs 1757051 candidate), 1 GND, 2 RUN_N, 3 PARK_N, 4/5 isolated park opto LED pair, 6 reserved insulated. RUN plug bridges 1–2 only; stationary plug bridges 1–3 only and carries the LED pair to station board. Neither/both/shorted inputs invalid. No second parallel socket; cover/run plug restraint and physical separation/labels tested. Station cable insertion removes RUN link even if station is unpowered. PARK link cannot self-arm. Exact enclosure, latching/pilot sequence and fit pending; never substitute a permanent run jumper with a connected charge tether. |

`H` deliberately includes S5_Fault and supply proof, NC chain, OFF and link selection; an open in any qualified input prevents or clears arm. In an unpowered state default via U9 Ioff and output pulldowns, and S0 independently cuts energy. Add 10 kΩ on logic outputs entering a dark stage where appropriate, test all rail orders. Dry contact low-current compatibility, fault polarity, F1 ratings, pin-level wiring/ESD, actual PCB layout/earth, proof against output clamped high and isolated supply faults remain open. No safety-certified single-fault tolerance is implied (logic IC or output stuck high may defeat that path; independent S0 and verified operator controls remain required). B/C/D gate still mandatory.

## 4. Sensors and GPIO schedule

DFRobot [SEN0038](https://wiki.dfrobot.com/sen0038/) catalogue: 5 V, <20 mA, 20 PPR; actual output topology, shaft/disc, pulses/wheel rev and open-collector vs push-pull unverified. Connect S5/GND and signal to U8, Ioff LVC244 at L3, inputs tolerated to 5.5 V. Fit 10 kΩ to S5 on each encoder signal *only* for confirmed compatible open collector (verify push-pull/no backfeed first), 220 Ω series, 100 nF at sensor supply. A single channel does not measure direction/slip; local invalid rate, stale/no-progress, no inferred reverse. Verify ticks per physical wheel turn later, not catalogue PPR as wheel count.

Four HC-SR04-class modules, exact vendor SKU and signal levels pending. 5 V S5/GND; independent outputs ECHO1..4 through U8 SN74LVC244APWR L3 with 220 Ω, 100 kΩ input pulldown (absent=low, not clearance), each 100 nF bypass. U8 both /OE low, translate 4 echoes + 2 encoder outputs + S5_OK + S5 fault status. U23 SN74AHC238PWR at L3, A0/A1 from ESP, A2 low, active-high strobe from GPIO2, two active-low enables low; active outputs only Y0–Y3; strobe low before changing address. U24 SN74LVC8T245PWR VCCA=L3, VCCB=S5, DIR=A→B, /OE low when both rails valid (pull up with POR-driven inversion on L3; isolated when rail off); A1–4 from U23 Y0–3, B1–4 to TRIG through 220 Ω and 10 kΩ pulldowns to GND; spare inputs tied low. S5 fault signal pulled up to Pi USB VBUS and translated through U8 (no pullup to rail that disappears). Supervisor/level compatibility and leakage test required even on reset. Use 100 nF per IC power pin and 10 uF each local rail; sequence start all pings invalid, ~60 ms slot, 10 μs trigger candidate, wait/match selected echo only, age ≤300 ms and invalid/missing/other beam never clearance. Detect unexpected echo edges on nonselected channels, command inhibit on stale/blocked/crosstalk; fixed beam mapping and real target matrix required. One decoder saves a pin without losing independent echo capture, but wrong addressing could create false sector attribution; assert selected trigger electrically and verify with scope, test address/strobe stuck and cross-coupled. If unsafe ambiguity not detectable, redesign pin map/trigger control before motion.

| GPIO (actual WROOM Lite header label, not physical pin index) | Direction | Net / default / interface |
|---|---|---|
| 1 (ADC1) | analog in | VMM_DIV through U12; post-cut voltage only; calibrated |
| 4,5,6,7 | out | AIN1, AIN2, BIN1, BIN2 raw; low at reset; U9 gates. Training firmware formerly used 4/5; never deploy it with a driver. |
| 8,9 | in | ENC_L, ENC_R from U8 |
| 10,11 | out | sonar address A0,A1 (00 front centre, 01 front-left, 10 front-right, 11 rear), pulldown |
| 2 | out | SON_STROBE; onboard GPIO2 LED shares this line! Proposed use *only* for benign sensor strobe; no safety/drive signal. Confirm actual schematic, load and reset waveforms; hold sensing invalid until startup qualified. If incompatible, use separate trigger/echo mux or reordered map subject to review; no strap reuse. |
| 12,13,14,15 | in | ECHO centre, FL, FR, rear; U8 direct |
| 16,17,18,21 | in | NC zone FL, FR, LR, RR healthy high, after independent Schmitt logic |
| 38 | in | STOP_OK (aux ON valid & M_OK) |
| 39 | in | ARMED hardware state (also direct latch to gate, not software surrogate) |
| 40 | in | GREEN_PRESSED, local event/direct H veto |
| 41 | out | HB rising edge only from qualified safety task; pulldown |
| 42 | out | MCU_OK logic level; pulldown, explicitly low on boot/fault/cancel/lease expiry |
| 47 | in | FAULT_OK from U1 FLT; independent H veto |

24 unique GPIO incl ADC (23 digital), excluding strap GPIO0/3/45/46; GPIO35–37 reserved due OPI PSRAM, native USB 19/20, UART0 RX/TX 44/43 (CH343 USB-UART exclusive wire), RGB LED GPIO48. Do not use JTAG on 39–42 while assigned. Verify [Freenove board documentation photo](https://docs.freenove.com/projects/fnk0099/en/latest/fnk0099/codes/C/Preface.html) and exact Lite V1.1/N8R8 pinout, actual rails/regulator and boot behavior; no production firmware changes in ED-1. GPIO2 conditional, not a safety output. ADC input at rail-off isolated by analog switch; no unprotected 5 V into ESP. Sensor supply/fault direct hardware gate, MCU learns failure via stale samples/ARM dropped and reports conservative unknown (no additional falsely inferred health channel). Check ROS/serial reason code mapping: if separate rail metric is mandatory, add diagnostic I/O by reviewed redesign before deployment, not a change to contract. Actual production safety firmware must preserve original authenticated grant/permit/clock/lease/cancel/replay and single-writer rules, no raw remote motor control. Disarmed heartbeat can prove the local task is live while no goal; no PWM may issue until fresh live authority after physical arm. Loss/expiry lowers MCU_OK and ends the epoch; external watchdog is independent of network. Hardware and lease timing are measured separately and together under E9, not summed estimates.

## 5. Stationary two-channel iPhone supply — separate sheet D

Candidate: reuse an intact, label-verified certified USB-A 5 V charger, never use mains-connected improvised source. One charger port with verified capacity for controller + one phone. Keep both Lightning ends attached; stationary USB-A source-side connections only, no Pi USB phone power, no battery bypass. Both channels independently normally OFF, one at a time, independently leased. Physical PARK plug excludes RUN; S0 OFF with affirmative auxiliary contact and independently measured VMM low. No charging or connection to a moving robot. If the single charger's actual ID/current is inadequate, no automatic solution until review; preserved data lines retain the original charger identification instead of advertising unsupported current. The controller does not change iOS charging limits. No test on a suspect battery; dummy USB load first.

```mermaid
flowchart LR
  A[Certified isolated 5V USB-A charger] --> CP[5V_AV controller + protected input]
  CP --> K[K1 break-before-make SPDT selector]
  K -->|A| UA[U31 TPS2553 enable A + current limit]
  K -->|B| UB[U32 TPS2553 enable B + current limit]
  UA --> JA[USB-A output A / existing Lightning]
  UB --> JB[USB-A output B / existing Lightning]
  A -->|D+ D- only| M[U33 TMUX1511 4 switches]
  M --> JA
  M --> JB
  P[Pi GPIO requests A/B + heartbeat] -->|opto isolation| L[AV POR + hardware finite lease + one-hot + local reset latch]
  S[Physical PARK_OK and S0 OFF and VMM low] -->|opto isolation| L
  L --> K
  L --> UA
  L --> UB
  L --> M
  UA -->|VBUS presence / fault| FB[Opto feedback to Pi]
  UB --> FB
```

| Element | Candidate circuit / gating |
|---|---|
| Input & rail | Separate charger USB-A VBUS/GND/D+/D− via guarded connector. Protected 5V_AV input fuse (F2, candidate 1 A, sized to actual charger and leads) and U30 TPS2553 active-high master load switch to K1 common; current limit ≤0.8 A initial, charger capability verified including controller current/coil. Controller on fused AV input; 100 nF and 10 uF local; TPS3809I50 supervisor. No common Pi ground. |
| Selector K1 | Omron G5V-1-DC5 SPDT (candidate 1 A resistive contact, 5 V coil; confirm actual contact break-before-make, inrush and endurance). NC branch A, NO branch B; coil driven by B_SELECT via 2N3904 (4.7 kΩ base series, 10 kΩ base pulldown), reverse 1N4148 flyback diode across coil (cathode +5 V). Never apply raw coil to GPIO. Physical break-before-make avoids simultaneous VBUS even if independent channel enables overlap momentarily; welded contact still fault, not redundancy certification. Both switches/master OFF before any change, ≥100 ms deadtime candidate; bench test actual switching/bounce and no overlap. |
| U31/U32 | TPS2553DBVR each, VIN from selected relay throw, EN=EA/EB with 10 kΩ pulldown, ILIM=39.2 kΩ 1% initial per channel (see below), OUT VBUS_A/B, 1 μF input and 10 μF output, 10 kΩ discharge resistor across output. FLT open-drain to 5V_AV via 10 kΩ, active low; qualify EN/FLT when VIN off (no reverse feed, no phantom voltage) and connector VBUS max/min. U30 same 39.2k setting, shared limit. Current limit is not a constant charge current; phone negotiation may reject/drop out. |
| U33 | TMUX1511PWR supplied by 5V_AV, four SPST switches: charger D+ / D− → selected pair A or B. SEL_A both control EA, SEL_B both EB, pulldown. Unselected / dark isolated, no D-line phantom charging; confirm actual Apple resistor/BC1.2 levels within powered-off protection, ID and VBUS behavior. GND_AV common to both ports, isolated from Pi. No USB data to Pi. |
| Requests / feedback | Pi BCM17 request A, BCM27 B, BCM22 heartbeat; BCM23 VBUS_A_PRESENT, BCM24 VBUS_B_PRESENT, BCM25 AV_FAULT (candidate BCM header mapping, audit existing use). Every cross-boundary signal uses Lite-On LTV-817C opto, LED current resistor from signal (330 Ω ~6 mA at 3.3 V, verify GPIO total and CTR; use 680 Ω at 5 V), collector 4.7 kΩ pullup to receiver rail, Schmitt inversion as appropriate. PARK_OK from robot U21 via 2N3904 current driver + 330 Ω LED resistor, through J_PARK isolated pair. VBUS opto reports presence only (not calibrated current/voltage, prove threshold); combined active-low fault via opto, Pi inputs pull up only to Pi 3.3 V. No Pi power into AV. Loss of signal or invalid feedback => both OFF. |
| U34 lease | second LTC6993-2, same pin wiring as U13, DIV 1 MΩ/681 kΩ (DIVCODE 6, NDIV=262144), RSET=191 kΩ 1% → ~1.001 s nominal. Pi rising heartbeat ~100 ms only with fresh valid phone telemetry, qualified parked state and policy; after last edge timeout target ≤1.2 s incl tolerance. Telemetry age >3 s or missing feedback drops requests/heartbeat earlier. Static high/low cannot extend. Watchdog/rail restore does not resurrect charge request. |
| U35/U36 logic | 5V_AV HC14 Schmitt, HC08 AND gates (five packages), HC32 OR and HC74 latch with independent station NO `AV_RESET`. `AV_H = AV_POR & PARK_OK & AV_LIVE & !FAULT_ANY & !(RA & RB)`; both FFs async clear if AV_H low. Press-and-release local reset with both RA/RB low sets AV_READY (same two-FF scheme as drive); `EA=AV_H&AV_READY&RA&!RB`, `EB=AV_H&AV_READY&RB&!RA`, `MASTER=EA|EB`, `B_SELECT=RB&!RA`. U30 enable MASTER. Fault/timeout/reset/station unplug clears AV_READY; both channels normally off until deliberately reset with new fresh policy. Station must not require user to connect/disconnect phone-side Lightning. Local reset adds a stationary caregiver action after fault; owner decision ED-D4. Confirm no fault feedback deadlock with unpowered branch; if active low cannot be meaningfully read with branch off, require qualified powered-off fault interface before release; do not mask faults indiscriminately. |

TPS2553 current-limit equations (TI Rev G, R in kΩ): Imax=22980/R^0.94 mA, Imin=25230/R^1.016 mA. At 39.2 kΩ ±1%, ~0.60–0.74 A (calculate worst corners using exact datasheet before release); 60.4 kΩ sensor ~0.387–0.491 A. Use 5 V charger rated ≥1 A with sufficient headroom for logic and coil, then actual dummy loads and healthy phone; if the phone asks more than limit and drops/restarts, redesign power/charge ID with confirmed charger and re-cost, not repeatedly cycle it. F2 time-current and charger protection require actual label/spec. Feedback cannot infer SoC from current; Pi telemetry/voltage presence and measured dummy/phone current required. Multiple sources never tied together. AV heat, charge-identification, reset/stale, output collapse, backfeed, pack-removed and station-connected inhibit are separate S13 tests. An AV fault shall not energize traction. No phone charge testing now.

## 6. Review and verification boundary

| ED decision | Remaining evidence / owner decision | No-go until |
|---|---|---|
| ED-D1 | Supplier exact ROB0005 motors, SEN0038 fit and ratings; approve 0.51 Ω proposal and modification only later with competent assembly. Alternative current-limited carrier only after voltage, torque, cap, fail-low, regeneration and re-cost review. | D1/D2/D3 purchase and any traction circuit release; no physical motor tests now. |
| ED-D2 | Choose traceable DPDT OFF proposal vs already available SPST redesign; mechanical switch/aux min load, DC interruption/terminal rating and fit; J_PARK run/park pilot as proposed. | Independent physical OFF and charge park proof. |
| ED-D3 | Approve press–release ARM semantics and use of GPIO2 benign strobe; actual boot, latch, Ioff, supply, safety timing, component worst corner review. | Production firmware and power/control PCB release. |
| ED-D4 | Locate certified charger(s), actual output ratings/condition, approve local charge reset/station interlock; source ID/headroom and circuit/health test. | Charge circuit and real phones. |
| ED-D5 | Qualified isolated current-limited DC source, competent help, proper probes/shunt/dummy and full cost/availability; timing parts availability. | Authorized disconnected circuits and subsequent E9/E8 tests. |

Before any supported bench engagement, make a manufacturer-pin numbered netlist / schematic in ECAD (final exact suffix and footprints, no power pin omitted; duplicate grounds/decoupling, ERC, no floating inputs), have competent reviewer validate it and the test fixture, and obtain specific owner authorization. These sheets are connection-level proposal rather than ERC-cleared wiring or manufacturing files. Measure only safe low-voltage DC using appropriate instruments; no scope ground clip on H-bridge output or positive rail, no earth defeat or improvised mains PSU. Keep actual physical hazards absent during isolated training and dummy tests. E9 real authority/traction needs relevant A/B and Phase 1/4 readiness; C and D are conclusions from later actual physical evidence, not declared here. Record configuration, method, repeat counts, uncertainty, raw results and FAIL; no energized test executed by this task.

### Manufacturer references

- [Freenove FNK0099 Lite](https://docs.freenove.com/projects/fnk0099/en/latest/fnk0099/codes/C/Preface.html) · [ESP32-S3 GPIO restrictions](https://docs.espressif.com/projects/esp-idf/en/v5.2/esp32s3/api-reference/peripherals/gpio.html) · [Pi power](https://www.raspberrypi.com/documentation/computers/getting-started.html) · [Xiaomi P16ZM](https://www.mi.com/es/product/xiaomi-power-bank-10000mah-22w-lite/specs/).
- [Pololu #2130](https://www.pololu.com/product/2130) · [carrier schematic](https://www.pololu.com/picture/view/0J3872) · [DRV8833](https://www.ti.com/lit/ds/symlink/drv8833.pdf) · [DFRobot FIT0016](https://www.dfrobot.com/product-100.html) · [ROB0005](https://wiki.dfrobot.com/rob0005/) · [SEN0038](https://wiki.dfrobot.com/sen0038/) · [SMAJ6.0A](https://www.diodes.com/part/view/SMAJ6.0A).
- [LTC6993 datasheet](https://www.analog.com/media/en/technical-documentation/data-sheets/LTC6993-6993-1-6993-2-6993-3-6993-4.pdf) · [DC1562B-H example](https://www.analog.com/media/en/technical-documentation/user-guides/dc1562bfa.pdf) · [TPS3809](https://www.ti.com/lit/ds/symlink/tps3809.pdf) · [TLV3012B](https://www.ti.com/lit/ds/symlink/tlv3012.pdf) · [TPS2553](https://www.ti.com/lit/ds/symlink/tps2553.pdf) · [TMUX1511](https://www.ti.com/product/TMUX1511) · [SN74LVC244A](https://www.ti.com/product/SN74LVC244A) · [SN74LVC14A](https://www.ti.com/product/SN74LVC14A) · [SN74LVC8T245](https://www.ti.com/product/SN74LVC8T245) · [SN74AHC238](https://www.ti.com/product/SN74AHC238) · [SN74HC74](https://www.ti.com/product/SN74HC74) · [SN74HC08](https://www.ti.com/product/SN74HC08) · [SN74HC32](https://www.ti.com/product/SN74HC32) · [SN74HC14](https://www.ti.com/product/SN74HC14) · [Phoenix 1757284](https://www.phoenixcontact.com/es-es/productos/carcasa-base-placa-de-circuito-impreso-mstba-25-6-g-508-1757284) / [1757051](https://www.phoenixcontact.com/es-es/productos/conector-de-placa-de-circuito-impreso-mstb-25-6-st-508-1757051).

Sources consulted for candidate screening on 2 Jan 2027; supplier revision/stock and as-built verification remain open. No private inventory or pricing is included.
