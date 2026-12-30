# Drive torque for the home: rug edges, not thresholds

> **Historical — 24 Dec 2026.** Original wheel, payload and rug assumptions are superseded. Retain the calculations and results; remeasure and size the actual commercial chassis separately. See [the current project direction](../../../README.md).

## TL;DR

Original rug-edge torque analysis and rigid-contact simulation estimate wheel/motor requirements; real traction was not validated and Turtle Duo targets qualified hard floors instead.

## Original dated record — preserved

The sections below retain their original scope, assumptions, instructions and results. “Current”, “first version”, “next” and any purchase/deployment gates refer to that earlier design or test date. They do not authorize a Turtle Duo task. Use the [current Turtle Duo baseline](../turtle-duo.md) and its canonical block references; preserve every historical FAIL and limitation.

First calculation for the purchase gate of block A in [`phases.md`](phases.md) ("motor datasheets reviewed, torque computed for the tallest threshold"). The house has no level changes except rugs, so the obstacle is the **edge of a rug** and the **pile** it adds to rolling resistance. The measured heights come from [`home-route-survey.md`](home-route-survey.md); this document gives the numbers to compare them with.

**Status:** quasi-static estimate with assumed values, supplemented by rigid-contact geometry simulation. No motor datasheet or real traction measurement has been validated. Values marked **[H]** are hypotheses. It is a first filter for choosing parts, not a proof that the robot crosses a rug.

**Update of 23 December 2026.** The first version never crosses a rug (rugs are keep-out zones, and the ESP32 stops the base on a stall), so the 7 mm rug-edge case below is no longer the design case. On flat floor, for a 5 kg base with Ø 90 mm wheels, an assumed rolling resistance of 0.03 and 0.5 m/s², each wheel needs about 0.9 to 1 kg·cm, against 5 kg·cm for the rug edge. A 66 rpm motor is enough on that basis (its rated torque and stall current are still to be measured), and the caster can be small. The rug-edge analysis stays as the case to use if rug crossing returns (`v1-scope.md` (23 Dec scope, pending publication)).

## Assumptions

| Item | Value | Source |
| --- | --- | --- |
| Mass | 5 kg (the limit in [`custom-base.md`](custom-base.md)); the simulated base is 4.6 kg | design target |
| Load on the two drive wheels | 70 %, 17.2 N each **[H]** | placement of battery and head still open |
| Load on one caster | 30 %, 14.7 N **[H]** | same |
| Drive wheel | Ø 90 or 100 mm | `bom.md` A3 |
| Caster | Ø 30 mm (design minimum) or Ø 50 mm | [`tip-over-stability.md`](../../design/historical/tip-over-stability.md) |
| Speed and acceleration | 0.3 m/s, 0.3 m/s² | `custom-base.md` |
| Rolling resistance coefficient | 0.02 hard floor, 0.05 to 0.08 on a rug **[H]** | typical values, to measure |
| Grip of rubber on the floor | 0.6 to 0.8 **[H]** | to measure |

## Climbing an edge

For a wheel of radius `r` and load `W` that meets an edge of height `h` (< `r`), the horizontal force at the axle needed to start lifting it is

`F = W · sqrt(2·r·h − h²) / (r − h)`

and the torque at the wheel is about `F · r`. It is a static balance about the corner of the edge: it ignores the speed, the squashing of the rug and the grip at the corner, so it is an order of magnitude and should be read together with the test below.

### Drive wheel (load 17.2 N)

| Edge height | Force per wheel, Ø 90 | Torque per wheel, Ø 90 | Force per wheel, Ø 100 | Torque per wheel, Ø 100 |
| --- | --- | --- | --- | --- |
| 5 mm | 8.8 N | 0.40 N·m (4.1 kg·cm) | 8.3 N | 0.42 N·m (4.2 kg·cm) |
| 10 mm | 13.9 N | 0.62 N·m (6.4 kg·cm) | 12.9 N | 0.64 N·m (6.6 kg·cm) |
| 15 mm | 19.2 N | 0.86 N·m (8.8 kg·cm) | 17.5 N | 0.88 N·m (8.9 kg·cm) |
| 20 mm | 25.7 N | 1.16 N·m (11.8 kg·cm) | 22.9 N | 1.14 N·m (11.7 kg·cm) |

The wheel diameter hardly changes the torque: a bigger wheel needs less force but applies it on a longer arm.

### Caster (load 14.7 N, pushed by the drive wheels)

| Edge height | Ø 30 mm | Ø 50 mm |
| --- | --- | --- |
| 5 mm | 16.5 N | 11.0 N |
| 10 mm | 41.6 N | 19.6 N |
| 15 mm | cannot climb (h ≥ radius) | 33.7 N |
| 20 mm | cannot climb | 72.1 N |

The drive wheels can push at most `μ · load` before they slip: **about 21 to 27 N in total** for μ 0.6 to 0.8. A Ø 30 mm caster is at that limit at 5 to 7 mm and beyond it at 10 mm; a Ø 50 mm caster reaches it at about 10 mm.

### On the flat

| Surface | Total force at 0.3 m/s² | Torque per wheel, Ø 90 | Torque per wheel, Ø 100 |
| --- | --- | --- | --- |
| Hard floor, 0.02 | 2.5 N | 0.056 N·m (0.6 kg·cm) | 0.062 N·m (0.6 kg·cm) |
| Rug, 0.05 | 4.0 N | 0.089 N·m (0.9 kg·cm) | 0.099 N·m (1.0 kg·cm) |
| Thick rug, 0.08 | 5.4 N | 0.122 N·m (1.2 kg·cm) | 0.136 N·m (1.4 kg·cm) |

## What it says

1. **The caster, not the motor, limits the rugs.** A small caster stops against an edge that the drive wheels would cross. For edges of 5 mm or more, choose a ball or a Ø 50 mm caster, or fix the edge (a rug tape, a small wedge, or a rug without a raised border). This changes `bom.md` A4, which only mentions "caster wheel or ball caster".
2. **Torque is a second question, and it is moderate.** On the flat each wheel needs about 1 kg·cm. Crossing a 10 mm edge needs about 6.5 kg·cm at the wheel for a short moment, and a 20 mm edge about 12 kg·cm. Compare these with the **continuous** torque on the datasheet, not the stall torque, and with the stall current the battery and the driver can give.
3. **The speed leaves a margin.** At 0.3 m/s, Ø 90 to 100 mm wheels turn at 57 to 64 rpm. A 150 to 200 rpm motor of the JGB37-520 class would reach 0.8 to 1.0 m/s, so a lower-speed variant (about 60 to 100 rpm) of the same family gives two to three times the torque at the wheel for the same motor. Look for those variants first.
4. **Traction is part of the answer.** About 70 % of the weight on the drive wheels, soft rubber and a low centre of mass help at the same time. This also fits the tip-over analysis.

## Decision rules to confirm **[H]**

| Tallest rug edge in the survey | Action |
| --- | --- |
| Up to 5 mm | A Ø 50 mm caster or a ball caster is enough; the motor torque in point 2 is not a constraint |
| 5 to 10 mm | A ball or Ø 50 mm caster plus a motor that can give about 4 to 6.5 kg·cm at the wheel for a short moment, after the gear loss; at 10 mm the Ø 50 mm caster is already close to the grip limit, so check it on the real robot |
| 10 to 20 mm | Fix the edge or avoid it in the route; or a larger wheel and caster and a lower-speed motor; the model asks for 7 to 12 kg·cm at the wheel |
| Above 20 mm | Not a rug: treat it as a threshold and use a ramp |

## Result with the measured route (21 Dec 2026)

The survey ([`home-route-survey.md`](home-route-survey.md); detail kept in the local file) found two rug edges, the tallest **7 mm** and the other 5 mm, rug pile up to 3 mm, no drops and no slopes other than those edges. The route also has a narrow charging spot and doors; private geometry stays in the local survey and numeric synthetic-world parameters. Numbers from the same model as above, for 7 mm:

| Part | Result at 7 mm | Reading |
| --- | --- | --- |
| Drive wheel Ø 90 / Ø 100 | 10.9 N and 5.0 kg·cm / 10.2 N and 5.2 kg·cm per wheel | Peak, short moment; about 4.2 kg·cm at the other edge (5 mm) |
| Caster Ø 25 mm | 30.0 N total | Above the 21 to 27 N of grip: it would stall |
| Caster Ø 30 mm | 23.3 N | Inside the grip range only at the higher friction values: not enough margin |
| Caster Ø 35 mm | 19.6 N | Barely inside |
| Caster Ø 50 mm | 14.2 N | Comfortable |

So the design case is a **7 mm rug edge crossed squarely**, and it decides three things: a caster of **Ø 50 mm or a ball caster of similar radius** (not the 30 mm minimum), wheels of Ø 90 to 100 mm, and a gearmotor that can give **about 8 kg·cm at the wheel in short peaks** (5 kg·cm of the model with a margin of 1.5 for the gear loss, the squashing of the rug and the 20 % extra load of the head **[H]**), at about 60 to 100 rpm. Compare with the continuous torque on the datasheet, not the stall torque.

Two risks the numbers do not cover:

- **Dock clearance:** the synthetic reverse exit measured 55 mm on each side of the tires, followed by a turn outside the bay. This checks an arbitrary rigid bay, not the real dock. On 21 Dec 2026 I decided to move the charging zone to a wider spot ([`wider-dock-zone.md`](../../decisions/historical/wider-dock-zone.md)), so this tight bay stops being the design case for the dock. The planner also has a default 10 mm footprint padding beyond its 0.17 m radius; grid resolution matters in this tight space.
- **Narrow-passage planning:** the new synthetic world tests this geometry separately from the retained corridor. The 0.4 m inflation radius is a graded cost field, not a hard half-width requirement. See the [narrow-route results](../../../apps/sim-env/phase1/NARROW_RESULTS.md) for the failed nominal dock plan, tested grid alternatives and full-route outcome.

## Rigid-contact follow-up (21 Dec 2026)

Parameterized fixed supports of Ø30 mm and Ø50 mm both crossed the first square edge in timing-valid isolated runs, keeping 5 mm nominal support clearance and the original contact coefficients. This verifies geometry in this solver only. It does **not** validate the traction assumptions above, rug friction or rolling resistance, a real rolling/swivelling caster, or available motor torque. It does not justify reducing the physical caster recommendation.

The nominal planner radius and inflation were retained in the finer-grid dock-plan candidate. The original front stop polygon blocked the exit turn; shrinking it spends forward stopping margin and has not produced a validated full-route configuration. Door traversal, the second edge, the real lidar and the real dock remain unverified. Every attempt, timing rejection, CPU measurement and parameter cost is in the [simulation report](../../../apps/sim-env/phase1/NARROW_RESULTS.md).

## Cheap checks before buying anything

- **Pile and edge:** add to the survey table the edge height, whether it curls or lies flat, and the pile height of each rug on the route.
- **Rolling resistance:** pull a loaded cart or a box of about 5 kg with a kitchen scale over a rug and over the hard floor; the reading in newtons divided by 49 gives the coefficient.
- **Edge pull:** pull a Ø 50 mm caster or the wheel candidate loaded to 15 N over a rug edge with the same scale and read the peak force. Compare it with the tables above and with the 21 to 27 N of traction.
- Use a test with a spare wheel and a weight, not the robot, for the first run.

## What is missing

- The datasheet of each motor candidate: continuous torque, stall current, rpm at 12 V, and the encoder.
- The real placement of the battery and the head, which sets the load on the drive wheels and the caster.
- Rug friction, deformation and rolling resistance measurements; measured edge geometry alone does not establish traction.
- The effect of the rug on odometry (slip) and on the lidar plane height; both are tested in phase 2.
