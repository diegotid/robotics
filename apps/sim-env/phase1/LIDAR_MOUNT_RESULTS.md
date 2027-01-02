# Lidar optical mounting experiment, 23 December 2026

> **Evidence — 24 Dec 2026.** Original-base lidar mounting experiment; lidar is not required in Turtle Duo V1. Preserve all results. See [the current project direction](../../../README.md).

## TL;DR

Historical lidar study proposes 190 mm optical height and a narrow unobstructed band; simulation exposes occlusion and low-obstacle limits. Turtle Duo V1 does not require lidar.

## Original dated record — preserved

The sections below retain their original scope, assumptions, instructions and results. “Current”, “first version”, “next” and any purchase/deployment gates refer to that earlier design or test date. They do not authorize a Turtle Duo task. Use the [current Turtle Duo baseline](../../../docs/platform/turtle-duo.md) and its canonical block references; preserve every historical FAIL and limitation.

The preferred **prototype** has a **190 mm optical height [H]**, a **185–195 mm open band [H]**, and two rear supports at **(−90, −70) and (−90, +70) mm** relative to the vertical base axis. Each support, cable and sleeve must fit within a **10 mm effective optical silhouette [H]**. This is a geometric candidate, not an accepted autonomous-navigation configuration or a validated STL-06N mechanical mount.

Every proposed acceptance limit below is marked **[H]**: a project hypothesis requiring hardware validation. Measured values are observations, not acceptance limits. Coordinates are +X forward, +Y left and Z above the nominal level floor. No pan is modeled, following the newer tilt-only decision.

## Verified starting point and isolation

The unchanged `urdf/base.urdf.xacro` has a scan origin at (90, 0, 210) mm; a chassis cylinder of radius 125 mm at z=60–180 mm; a head cylinder of radius 60 mm at z=220–400 mm; and a fixed head joint. It has neither pillars nor cables, and its minimum range is 80 mm. `docs/design/historical/multi-screen-head.md` and `head-frame-brief.md` supply the preliminary ±20° tilt range and 224 mm pivot. Their older pan/cable details are not a current tilt-only mechanical design. `docs/platform/historical/custom-base.md` describes an unvalidated platform and an attitude limitation, not measured hardware geometry. Mounting check 5 in the local budget decision explicitly requires revisiting the scan plane, supports and cables.

The retained narrow-route baseline is **0/3 timing-valid full-route arrivals**. Isolated edge crossing, dock planning and scripted exits succeeded. See [NARROW_RESULTS.md](NARROW_RESULTS.md) for the successes, failed alternatives and safety tradeoffs. Corridor navigation previously had successful retained trials; these are a different task from the narrow route.

The experiment uses the existing offline `robotics/sim-env:jazzy` image, ID `sha256:52e95701be7a1dd31e6917d550b330ea120ba6caa1b775d355f70ce8bf674616`, under Colima. It adds an opt-in expanded-URDF transformation; the default xacro, worlds, support setting, navigation YAML, watchdog and safety polygons are unchanged. Added support/cable geometry remains inside the synthetic chassis mass allocation; no new measured mass or structural stiffness is claimed.

The original result files and protected defaults were hashed before execution. The initial manifest contains **11,163 files**, including the pre-existing unrelated `bom.md`, untracked scope document and existing `.git/objects/maintenance.lock`. The lock was not removed. Results and generated models live only under ignored `results/`. No staging, commit or push was performed. Other working-tree edits are outside this experiment.

## Simulated optical measurements

`mount_scan_study.py` captured **159 static Gazebo configurations**, six raw scans each. Five frames after the first frame were analyzed: **795 analyzed scans**, with stable blocked-sample indices in every configuration. The main height sweep has nine fixed head attitudes, every 5° from −20° to +20°, at each of 150, 190, 195, 200 and 210 mm. This samples the tilt range; it is not a continuous moving-head scan test. A continuous analytical envelope check supplements it below.

Each controlled room has four opaque walls 4 m from the optical origin. A matching robot-free reference must return finite wall ranges for every sample. Differences greater than **10 mm [H]** count as altered visibility; nonfinite or out-of-range returns also count as unavailable, never as free space. The 10 mm comparison tolerance exceeds the observed primitive-rendering differences and is tiny compared with the roughly 3.8 m difference between a pillar and a reference wall. It is an analysis tolerance, not lidar accuracy.

The complete URDF-derived robot geometry is rendered, except the opaque cylindrical lidar placeholder: its optical aperture is not known and must not be invented from the candidate's external dimensions. Cable routes are fixed vertical cylindrical envelopes through the scan band; the moving head is sampled at fixed attitudes. Service-loop motion, sag and flex are not simulated. Their required exclusion from the band remains a hardware-unverified design assumption. The fixtures are static at their nominal poses. They do not measure chassis settling, real optical materials, beam thickness, noise, reflectivity or hardware missing-return behavior. Dynamic regressions use the actual experimental robot with its retained sensor placeholder and physical settling.

The existing scan has 360 samples including duplicate −π/+π endpoints, giving 359 unique angular directions. The table reports angular coverage with the duplicate removed; raw sample counts still use all 360 samples. The listed candidate's approximately 500 measurements per revolution are not modeled as a hardware scan-density validation.

| Configuration | Blocked samples / 360 across tilt sweep | Angular coverage blocked | Contiguous sectors | Interpretation |
| --- | ---: | ---: | --- | --- |
| Retained 210 mm, fixed head, no pillars/cables, 80 mm minimum | 0 | 0% | 0 | Retained simplified baseline only |
| 150 mm, artificial 145–155 mm chassis cut | 0 | 0% | 0 | Removes a complete chassis band; supports start at 180 mm, so the upper chassis has no modeled load path across the cut; reject mechanically |
| 190 mm, two 10 mm rear silhouettes | 6 | 1.671% | 2 × 3.008° | Stable at all nine tilts |
| 195 mm, same supports | 6 | 1.671% | 2 × 3.008° | Same scan visibility, less vertical margin for a full clear band |
| 200 mm, same supports | 6 | 1.671% | 2 × 3.008° | Grazing geometry can be missed by the renderer; no adequate full-band margin |
| 210 mm, same supports and tilting head | 6–82 | 1.671–22.563% | 1–3, depending on tilt | Head creates large, changing rear shadows |
| 190 mm, support plus 14 mm sleeve envelope | 10 | 2.786% | 2 × 5.014° | Exceeds proposed optical obstruction budget [H] |
| 190 mm, separate 20 mm central cable bundle | 18 | 4.735% | 3; extra rear sector 11.031° | Cable adds a separate shadow; reject this route [H] |

At 190 mm the measured sectors are **−160.446° to −157.437°** and **+157.437° to +160.446°**. Removing the co-routed cables does not change those six blocked samples. The 14 mm sleeve case broadens them to approximately ±156.435°…±161.448°. A separate central bundle at (−25, 0) mm adds a sector spanning +174.485° through −180° to −174.485°.

At 210 mm, −20° tilt produces a merged rear sector of 45.125°; +20° produces 81.226°. At −15° there are three sectors; at +10° there are three. These are measurements from the experimental tilting geometry, not defects measured on the retained fixed-head robot.

### Minimum range and misleading visibility

Every robot case has a matched diagnostic scan with a **1 mm near clip**. This is a rendering probe, not a proposed usable range or an STL-06N setting. No invalid/missing return was observed in the static fixtures; that does not establish that the real sensor will return finite values behind near-field obstructions.

A 10 mm cable cylinder centered at (65, 0) mm lies 20–30 mm behind the optical origin. At a 30 mm near clip it adds **zero reported blocked samples**. The 1 mm probe exposes **24 additional raw samples**, or **23.064°** with the duplicate endpoint handled correctly. Gazebo has clipped away the physical occluder and still reports the reference wall. Thus even a finite reference-like return is insufficient evidence of visibility inside the minimum range.

A second negative control puts the optical origin at 150 mm inside the unchanged solid chassis. Both near clips report apparently clear walls. This is an inside-solid/backface rendering limitation: the analytical origin is inside opaque material, so the physical mount is impossible regardless of those scans. Neither negative control is classified as a viable clear optical configuration. No mask can repair either case.

### Low obstacles

Twelve 120 × 120 mm targets at 1 m range have heights 7, 15, 50, 100, 150, 180, 185, 190, 195, 200, 210 and 230 mm. All five optical heights were tested against matching unobstructed scans. These targets are separated from robot geometry to isolate height visibility.

At 190 mm, targets **7–180 mm** produced no target returns; targets at **190–230 mm** did. The 185 mm target also produced returns despite lying below the analytical scan plane. Similar 5 mm below-plane detections occurred at 195 and 200 mm. The resolved SDFormat vertical settings are one sample at zero minimum/maximum elevation. The near-edge detections are a rendering limitation, not evidence that a horizontal hardware lidar detects below-plane objects. At 210 mm, the 200 mm target was not detected. At 150 mm, the 100 mm target was not detected.

A horizontal plane cannot intersect a level object whose top is strictly below that plane. Equality is grazing, not a robust detection guarantee. For validation, require targets at least **10 mm above the nominal plane [H]**, as a provisional margin against grazing, mounting error and these rendering artifacts; actual beam divergence and chassis attitude still need measurements. The 190 mm recommendation knowingly leaves low toys, feet below the plane, rug edges and thresholds outside 2D-lidar coverage. The retained physical-stop, watchdog and stall/bumper requirements remain necessary; this experiment does not validate their hardware implementation or permit driving over excluded rugs.

### Static narrow-passage visibility

The exact existing `make_narrow.py` world was sampled at the bay, turn and seven passage centers, with the sensor raised by the local synthetic floor height. Each pose has a robot-free reference, retained 210 mm baseline, and 190 mm candidate at −20°, 0° and +20° head tilt: **45 configurations**. The candidate adds exactly the same six pillar-blocked samples at every pose and tilt; no additional missing samples appear. Wall observations outside those sectors match the reference within the analysis tolerance. Widths include the 400 mm bay and 650–1400 mm passage/turn fixtures.

These are static, level-chassis visibility samples. They establish neither successful travel through the passages nor correct scan projection while the base pitches on supports or edges. The retained navigation failure cannot be closed by observing both passage walls.

## Analytical checks and mechanical interpretation

These calculations supplement, rather than replace, Gazebo measurements:

- A circular 10 mm silhouette at (−90, ±70) mm is about 193.1 mm from the lidar. Its angular width is `2 asin(5 / 193.1) = 2.967°`, centered at approximately ±158.749°. Rasterization explains the approximately 3.008° measured bin coverage. The rear placement leaves forward and lateral views open and uses a longer optical distance than central/forward supports. A 140 mm support separation is only a provisional mechanical layout, not a stiffness proof.
- The tilted placeholder's continuous lowest point is `224 − 4 cos(tilt) − 60 abs(sin(tilt))` mm. Over ±20° its minimum is **199.720 mm**. A 185–195 mm band therefore has **4.720 mm** nominal head clearance at its upper edge. A 190–200 mm band would intersect the swept envelope by 0.280 mm; a 195–205 mm band by 5.280 mm. This rejects the higher full-band options despite some apparently clean scan planes.
- The 150 mm low-band option requires a circumferential structural/electronics redesign inside the solid chassis. No load path, electronics packaging or support geometry for that cut was supplied. It is not justified by a zero-shadow rendering result.
- The documents' real head has phone outlines, a spine, tilt hub and service loops absent from the cylinder placeholder. The hub, horn, brackets, covers and fabric must all fit the swept clearance, including gravity sag. No tilt servo or frame CAD was validated.

## Proposed acceptance hypotheses

| Proposed requirement | Rationale and limits |
| --- | --- |
| **Optical center 190 mm; assembly error within ±1 mm [H]** | Lowest tested height above the uncut chassis with a practical clear-band margin; improves low-object coverage relative to 210 mm without cutting the chassis ring. The tolerance reserves some of the 4.720 mm geometric head margin. |
| **At least 10 mm open vertical band, z=185–195 mm [H]**, except the two measured supports | Gives ±5 mm around the optical plane for unknown aperture geometry, assembly variation and local flex. It is not a beam-divergence specification. Increase the band if the actual optical window requires it, then repeat the clearance study. |
| **At least 3 mm clearance from that band to the complete swept head/cable envelope [H]** | Provisional fabrication/sag allowance; nominal placeholder clearance is 4.720 mm. Verify with a physical tilt sweep and real cable loops. |
| **At most two raw obstruction sectors, each ≤3.5°, total ≤7° [H]** | Small rear visibility budget around the observed 3.008° sectors, under 2% of a circle. No separate head, cable or fabric shadow is allowed. This is a design tradeoff, not a demonstrated safety bound. |
| **Effective width ≤10 mm per support including cables, clamps and sleeves [H]** | The tested 10 mm envelope fits that angular budget; the tested 14 mm envelope does not. Effective width is the complete silhouette as seen from the optical center, not just the bare structural member's caliper width. |
| **Rear positions (−90, ±70) mm, with cable envelopes co-routed inside the same silhouettes [H]** | Keeps side/forward views open. Do not infer tolerance for a different position from the current sector mask; measure the final geometry again. Strength, fastener edge distance and cable packing remain unverified. |
| **No component in a physically blocked near-field ray, even when Gazebo reports a wall [H]** | Required by the near-clip and inside-solid negative controls; reject geometry intersecting the optical aperture or enclosing its origin. |
| **No unexplained repeatable missing sector in the unobstructed bench reference [H]** | A missing return is not evidence of free space. Repeat with actual materials, lighting, cable motion and tilt. |

Two separate phone-power branches should descend behind the rear supports; the tilt lead shares a branch only if the **complete 10 mm optical envelope [H]** and electrical/mechanical requirements can be met. The historical central Ø20–25 mm bundle/bore proposal is incompatible with this optical assumption at scan height. Keep the service-loop low point above **198 mm [H]**, consistent with the band-plus-3 mm clearance. Remove pan-specific twist requirements from the eventual tilt-only CAD, rather than assuming an old pan assembly already fits.

If the cables cannot fit, do not silently widen the supports or thresholds. Redesign the cross-section/routing, move the supports with a new study, or explicitly revisit the optical budget. A radially deeper profile may improve strength, but its full projected silhouette must be tested. The study does not establish that a 10 mm printed post can safely carry the cantilevered head.

## Scan handling and regression evidence

Raw pillar returns fall inside the retained collision-monitor polygon. The explicit **unmasked** `narrow-undock` test found a valid dock plan, then failed the reverse exit with continuous collision STOP and almost no travel; RTF was 0.997249 and its complete 10 s window was 0.999599. This is retained as a behavioral failure.

Only after retaining that evidence and the unmasked optical sweep was `PHASE1_MOUNT_MASK=measured` selected. It sets two sensor-frame sectors, **[−160.8°, −156.7°] and [+156.7°, +160.8°]**. The approximately 0.6° geometric edge allowance is **[H]** for rasterization/alignment; total configured mask width is 8.2°. Allow at most **5° per masked sector and 10° total [H]** to bound filtering beyond the physical shadows. At 360 samples this implementation excludes eight samples, six actually obstructed and two adjacent samples. Different geometry or calibration requires new measurements; guards reject unsupported geometry when the measured mask is enabled.

The bridge publishes `/mount/raw_scan`; the opt-in recorder flushes every original scan, timestamps and mask indices to `mount-raw-scans.jsonl` **before** publishing `/scan`. Masked samples become NaN, explicitly unavailable. They never become invented long-range/free-space returns. Unmasked raw evidence and `mount-mask.json` remain available for every dynamic experiment. The mask is off by default, is unsuitable as an automatic hardware mask, and does not restore the blocked view.

The selected regressions keep the existing gate-off clean wiring. They do not repeat the separate WLAN replay/freshness-gate campaign. Narrow navigation retains the previously documented final candidate: Ø50 mm supports, radius 0.17 m, padding 0.01 m, inflation 0.4 m, grids 0.015 m, front stop extent 0.25 m, marking range 3.5 m. Dock planning uses the retained successful `front28-grid15` diagnostic. No new threshold, polygon, footprint or Nav2 relaxation was introduced.

Motion acceptance keeps the existing overall and every complete 10 s window RTF requirement of at least 0.95. A timing-invalid attempt remains recorded and can be retried at most three times; a valid behavioral failure consumes its repetition. Short diagnostics without a complete window are not long-window timing evidence.

| New masked regression | Outcome | Overall RTF / minimum complete 10 s window | Comparison with retained evidence |
| --- | --- | --- | --- |
| Flat forward/reverse/turn/stop | Pass, 10 checks | 0.999741 / 0.999794 | Preserves retained flat success |
| Isolated 7 mm first edge, Ø50 mm supports | Pass | 0.999030 / 0.999798 | Preserves isolated edge success; second edge not traversed |
| Scripted dock reverse and turn | Pass | 0.998350 / 0.999569 | Preserves scripted exit success; not autonomous docking |
| Dock ComputePathToPose diagnostic | Pass | 0.965315 / no complete window | Preserves successful finer-grid planning; short timing diagnostic |
| Corridor autonomous arrival | Pass, 111.969 mm goal error | 0.992688 / 0.992147 | One new success against retained successful corridor trials; not three new repetitions |
| Corridor arrival and obstacle STOP | Pass; 233.553 mm conservative body clearance, zero final-second drift | 0.993134 / 0.987390 | Preserves retained obstacle-stop behavior on this fixture |
| Narrow autonomous route, repetition 1 | Fail, action abort / error 208; 4.968 m goal error | 0.992581 / 0.991595 | Dock plan and scripted exit passed; full route failed |
| Narrow autonomous route, repetition 2 | Fail, action abort / error 208; 5.125 m goal error | 0.989639 / 0.974494 | Dock plan and scripted exit passed; full route failed |
| Narrow autonomous route, repetition 3 | Fail, action abort / error 208; 4.979 m goal error | 0.989437 / 0.977689 | Dock plan and scripted exit passed; full route failed |

All nine masked attempts had valid timing on their first attempts; no retries or failed runs were discarded. **New full-route arrivals: 0/3**, compared with the retained **0/3**. Maximum route progress Y was 0.272, 0.117 and 0.259 m. Neither edge was reached in those full-route runs. The newer reports contain navigation error 208; the older final reports recorded error 105. Different terminal errors do not establish an isolated cause or a navigation improvement. No navigation/safety retune was made to obtain a pass.

The independent actual-geometry clearance audit found positive conservative sampled wall margins in all seven narrow fixtures, including the unmasked failure. Whole-trace minima in the three full-route failures were 55.000, 52.864 and 55.000 mm. These margins do not turn an aborted action into a successful route. The historical clearances and navigation limitations remain relevant.

All **3,362 dynamic raw scans** were readable, had 360 samples and strictly increasing timestamps. Masked runs recorded eight excluded indices per scan; the unmasked run recorded zero. No raw nonfinite sample was observed. This audit is recorded separately as `raw-evidence-audit.json`.

`mount_collision_audit.py` separately recomputes conservative wall margins from all actual experimental URDF collision primitives and sampled 3D attitudes. This avoids treating the legacy narrow test's hard-coded 210 mm lidar bounds as the candidate geometry. Its reports are `mount-clearance.json`; they are sampled projected AABB bounds, not continuous-time contact guarantees. The default model was also regenerated through the unchanged nominal path and compared byte-for-byte with the initial expanded URDF.

## Mechanical inputs still required

The listed **38.59 × 38.59 × 33.50 mm** dimensions describe only an external envelope. The optical-center offset and mounting-hole positions are unknown. If `d_opt` is the measured optical-center height above the mounting face, the required mounting-face height is:

```text
z_mounting_face = 190 mm − d_opt
```

Do not infer `d_opt`, an aperture position or a hole pattern from the total height. If the resulting mounting face lies below the 180 mm chassis lid, a local sensor recess may be needed. That recess, the sensor body above/below the aperture, cable connector and screw access must be checked against the actual drawing and swept head volume. The original sensor placeholder is not evidence of fit.

Obtain the exact revision's mechanical drawing, optical-center height above the mounting face, mounting-hole pattern with diameters/depths, cable/connector exit direction and bend/strain-relief envelope. Also unresolved are optical-window dimensions, actual minimum-range behavior, missing-return encoding, material/light response, mounting tilt, support strength, cable flex/sag and a successful narrow autonomous route. The experiment does not close electrical/driver bench validation or authorize wiring from another sensor model's assumptions.

## Reproduction and local artifacts

**Source availability:** the reproduction commands below describe the retained experimental implementation. Its opt-in runner changes, study configuration and mounting-study scripts remain separate software work and are not included in this documentation snapshot. This snapshot alone cannot rerun that study. The measured results and their original criteria below are preserved; the current Turtle Duo design does not depend on reproducing this historical lidar configuration.

Run from the repository root with the existing image and Colima. Choose a fresh label. The scripts reject existing scan folders, regression journals and mounting run labels.

```sh
python3 apps/sim-env/phase1/scripts/run_mount_study.py NEW_LABEL init
python3 apps/sim-env/phase1/scripts/run_mount_study.py NEW_LABEL scans
# Inspect the unmasked raw scans and derived sectors before enabling filtering.
PHASE1_MOUNT_CONFIG=lidar-mount-study PHASE1_MOUNT_MASK=off \
  PHASE1_SUPPORT_RADIUS=.025 PHASE1_NARROW_TUNING=front25-grid15-range35 \
  PHASE1_RTF_POLICY=report \
  bash apps/sim-env/phase1/run.sh narrow-undock NEW_LABEL-unmasked
PHASE1_MOUNT_MASK=measured \
  python3 apps/sim-env/phase1/scripts/run_mount_study.py NEW_LABEL regress
python3 apps/sim-env/phase1/scripts/run_mount_study.py NEW_LABEL verify
```

Recorded label: `mount-study-20261223-a1`. Its `pilot/` retains the initial fixture calibration; `scans/batch00` through `batch19` retain generated worlds, URDFs, conversion logs and raw scans; `scan-summary.json` contains every case, frame stability, indices, invalid counts, angular sectors and low-target outcomes. `regression-journal.json` and sibling prefixed run folders retain all dynamic attempts. `retained-sha256.json` and `retained-verification.json` protect earlier evidence. The final retained-manifest verification found **zero changed or missing protected files**. None of those generated results is tracked.

The proposed change groups the experimental configuration, model/scan tools, opt-in runner hooks and this technical record together. Existing default simulation modes continue to use their original model and sensor topic.
