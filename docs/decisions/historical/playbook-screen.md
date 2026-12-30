# Assessment: BlackBerry PlayBook as the robot's face

> **Historical — 24 Dec 2026.** Screen alternative assessed before Turtle Duo; not its selected hardware. See [the current project direction](../../../README.md).

## TL;DR

Untested BlackBerry PlayBook screen assessment weighed display/control interfaces and integration risks; it was not selected for the two-iPhone Turtle Duo face.

## Original dated record — preserved

The sections below retain their original scope, assumptions, instructions and results. “Current”, “first version”, “next” and any purchase/deployment gates refer to that earlier design or test date. They do not authorize a Turtle Duo task. Use the [current Turtle Duo baseline](../../platform/turtle-duo.md) and its canonical block references; preserve every historical FAIL and limitation.

Status: preliminary assessment, **not tested on hardware**. Lookup date: 11 December 2026. It serves as input to compare other available screens with the same criteria. Context: [`custom-base.md`](../../platform/historical/custom-base.md) (block C, head and voice) and [`bom.md`](../../platform/historical/bom.md) (C3).

## Reason

The current face is a phone (~150 × 72 × 8 mm) and looks small next to a 25–30 cm base. A larger screen is wanted to balance proportions, and several unused PlayBooks are available.

## What was planned

Only the screen came from the phone (the face is a full-screen web page fed by rosbridge). The rest was independent:

| Function | Planned | Ref. |
| --- | --- | --- |
| Screen | Available phone or tablet | C3 |
| Microphone | ReSpeaker XVF3800 (4-mic array with echo cancellation) | C1 |
| Speaker | USB or amplified, ≥ 3 W | C2 |
| Camera | USB RGB on the body, for AprilTag and close-range perception | B3 |

Inconsistency to fix: `materials.md` draws the phone's camera as the front camera.

## PlayBook data

| Item | Value | Confidence |
| --- | --- | --- |
| Screen | 7", 1024 × 600, 16:9 | High (several sources) |
| Front camera | 3 MP, 1080p video | High |
| Weight | ~425 g (sources between 400 and 425 g) | Medium |
| Battery | 5300 mAh | Low (single source) |
| Browser | OS 2.0: WebSockets, HTML5 audio and video, SVG, WebGL | Medium; OS 2.1 unconfirmed |
| `getUserMedia` / WebRTC | Not found | — |
| App signing and installation today | No current information | — |
| Dimensions (~194 × 130 mm) | From memory, no source | Low; measure the unit |

## Verdict per interface

| Interface | Verdict | Reason |
| --- | --- | --- |
| Screen | **Yes** | Improves proportions; web over rosbridge is feasible in principle |
| Speaker | Supplement only | Immediate sound must come from the robot without depending on the WLAN (principle 5) |
| Microphone | **No** | A web page cannot access it without `getUserMedia`; the XVF3800 needs the output audio as an echo reference (to verify) |
| Front camera | **No** | Same access problem; the navigation camera must be on the body |

## Design risks

- **Weight on the head.** About 425 g against 150–200 g for a phone. The two €10–20 pan-tilt servos are not enough; stronger servos or tilt only are needed. It raises the centre of gravity (target: low, ≤ 5 kg in total, ≤ 40 cm tall).
- **Aged battery.** Possible swelling after years unused. Inspect before powering on or charging; if swollen, discard the unit.
- **Power.** Charging by microUSB from the robot; verify consumption and the original charger.
- **Unsupported software.** A 2011 browser: serve the face over HTTP on the local network, without modern TLS. The face depends on the WLAN.

## Minimal test (1 h, no purchases)

1. Power on one unit and note the OS version and battery condition.
2. From the Mac, open a page with animated eyes at 30 fps and an echo WebSocket (`ws://` on the LAN).
3. Measure smoothness, echo latency, and the delay of an `<audio>` element.
4. It passes if: ≥ 25 fps stable, average echo < 100 ms, and no annoying audio delay. If not, use another screen.

## Criteria to compare other screens

Score each candidate on the same points:

| Criterion | What to check |
| --- | --- |
| Size | Diagonal and proportion relative to the 25–30 cm base |
| Weight | Indicative target ≤ 300 g on the head; state the pan-tilt limit |
| Browser | WebSocket, canvas or WebGL, current TLS, full-screen or kiosk mode |
| Power | USB charging from the robot; battery condition |
| Safety | Healthy battery, no swelling |
| Friction | Effort to leave it as a web client with no account or external service |
| Extras | Only as a supplement: they do not replace the XVF3800 or the body camera |

## Next task

Inventory the available screens (model, diagonal, weight, system version, battery condition), score them with the table above, and propose one. Do not include serial numbers, accounts, or personal data.
