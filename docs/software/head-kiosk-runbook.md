# Head kiosk runbook: Single App Mode on the iPhones

> **Historical — 24 Dec 2026.** Earlier integration procedure; verify device configuration and maintenance access before using it on Turtle Duo. See [the current project direction](../../README.md).

## TL;DR

Historical kiosk runbook proposes Guided Access for bench work and supervised Single App Mode for mounted phones; the procedure was not executed or qualified for Turtle Duo.

## Original dated record — preserved

The sections below retain their original scope, assumptions, instructions and results. “Current”, “first version”, “next” and any purchase/deployment gates refer to that earlier design or test date. They do not authorize a Turtle Duo task. Use the [current Turtle Duo baseline](../platform/turtle-duo.md) and its canonical block references; preserve every historical FAIL and limitation.

Operating procedure to lock each head iPhone to the project app, administer it, and put it back into service. It implements the kiosk decision of [`iphone-head-sensors.md`](../design/historical/iphone-head-sensors.md#kiosk-mode) and [`multi-screen-head.md`](../design/historical/multi-screen-head.md#home-buttons-and-kiosk): **Guided Access on the bench, supervised Single App Mode on the robot**.

**Status:** procedure written, not yet executed on the phones. **Date:** 12 December 2026. Marks as in the design document: **[F]** fact with a source, **[A]** assumption, **[?]** not verified, test before relying on it. No device identifiers, passcodes or identity files go in this repository; the state of each phone is tracked in the private development setup note (local, ignored by Git).

## What the kiosk guarantees

| Guarantee | Source |
| --- | --- |
| Single App Mode forces the selected app to open on a supervised device and prevents the use of other apps | [F] Apple |
| The app reopens immediately after the device restarts | [F] Apple |
| By default it disables touch, auto-rotation, volume buttons, side switch, Sleep/Wake button (the phone cannot be put to sleep or turned off) and Auto-Lock | [F] Apple, Single App Mode features |
| There is no on-device gesture to leave the mode; it is stopped from Apple Configurator on a Mac connected by cable | [F/?] third-party guide; confirm on the first run |
| The app is relaunched if it crashes | [?] test in step B9 |

**What it does not guarantee:**

- System alerts (low battery, "Trust This Computer", update prompts) may still appear over the app [?].
- If the signing profile expires, the app does not launch and the eyes stay dark. The kiosk does not fix this; the [yearly renewal](#e--yearly-signing-renewal) does.
- Anyone with physical access and a cable can erase the phone in recovery mode. That destroys the setup but does not give access to another app.

## One-time decisions (before supervising)

Changing either of these later requires erasing, preparing and supervising the phone again [F].

### D1 · Supervision identity

Apple Configurator creates an **organization** (only the name is required) and a **supervision identity**. Only a Mac holding that identity can stop Single App Mode or change the supervised phone.

- Export the identity as an encrypted `.p12` with a passphrase and store it in a password manager. **Never in Git**, never in the repository folders.
- Optionally import the organization on a second Mac (for example the MacBook Pro) as a fallback station. Exporting the organization is the supported way to let more than one Mac configure the devices [F].
- If the identity is lost, the only way back is to erase the phone and supervise it again.

### D2 · "Allow devices to pair with other computers"

| Option | Effect | Problem |
| --- | --- | --- |
| Off | Only the Mac with the supervision identity can pair | The onboard SBC (Linux, `usbmuxd` / libimobiledevice) probably cannot pair, which breaks the USB link of phase 5, variant T [?]. It would only work if libimobiledevice can pair using the supervision identity, which is not verified |
| **On** [R] | Any computer can pair, but pairing requires tapping "Trust" on the phone | With touch disabled by Single App Mode, nobody can tap "Trust", so new pairings should be impossible in service [?] |

**Decision proposed:** **on**, pair the iMac and (when it exists) the SBC **before** starting Single App Mode, and verify in step B9 that an unknown Mac cannot pair. If the SBC does not exist yet when the phones are supervised, it can be paired later during a maintenance window ([procedure C](#c--maintenance-window)) by stopping Single App Mode first.

## A · Bench: Guided Access (track H)

For development on the bench, before the head is mounted. It does not survive a restart [A] and is exited with a triple click on Home, so it is not used on the robot.

1. *Settings > Accessibility > Guided Access*: on.
2. *Passcode Settings > Set Guided Access Passcode*: set a bench passcode (not stored in the repository).
3. Open the app, triple-click Home, *Start*.
4. To leave: triple-click Home, enter the passcode, *End*.

## B · Robot: supervise and start Single App Mode

Done on the **iMac** (macOS 15.8.3; Apple Configurator 2.20 or 2.21 requires macOS 15.7 or later [F]). Once per phone.

| Step | Action | Check |
| --- | --- | --- |
| B1 | Prerequisites: no Apple Account and no Activation Lock on the phone; battery health checked and battery replaced if degraded | iPhone 7 meets it. The iPhone 6s must be released first (risk 9b in the design); if it cannot be released legitimately, it is not supervised |
| B2 | Apple Configurator > Settings > Organizations: create the organization and its supervision identity; export it as `.p12` ([D1](#d1--supervision-identity)) | Backup stored outside the repository |
| B3 | Connect the phone by USB. *Prepare* > manual configuration > do not enroll in MDM > **Supervise devices** > pairing option per [D2](#d2--allow-devices-to-pair-with-other-computers) > choose the organization > skip every Setup Assistant step | **This erases the phone.** It reboots supervised |
| B4 | Apply the system settings of [`iphone-head-sensors.md`](../design/historical/iphone-head-sensors.md#system-settings-r): fixed brightness, Night Shift off, Do Not Disturb on, Siri off, automatic updates off, Bluetooth and location off, analytics off | — |
| B5 | Install the app: Xcode 26.3 (development profile) or Configurator *Add > Apps* with the Ad Hoc `.ipa` | The app opens |
| B6 | Open the app **with touch still available** and accept the camera, microphone and local network prompts. Connect `head_bridge` once | `hello` received with the expected `capabilities`; heartbeat arriving |
| B7 | Pair every computer that will talk to the phone over USB: the iMac (already paired) and, in phase 5, the SBC (`idevicepair pair`, then tap "Trust") | `idevicepair validate` succeeds on the SBC [?] |
| B8 | *Actions > Advanced > Start Single App Mode* > select the app > *Options*: keep the defaults (touch, motion, volume buttons, side switch, Sleep/Wake button and Auto-Lock disabled; accessibility shortcuts off) > *Apply* > *Select App* | The phone shows only the app |
| B9 | Verification, all must pass: (a) Home, Sleep/Wake and volume do nothing; (b) *Actions > Restart* from Configurator → the app reopens on its own; (c) kill the app from Xcode or force a crash in a debug build → the app comes back [?]; (d) connect an unpaired Mac → no pairing is possible [?]; (e) cut the bridge for 3 s → eyes go to safe state; (f) record the date and the profile expiry in the private development setup note | Log results; if (c) or (d) fail, write it down in the design risks before mounting |

## C · Maintenance window

Administration happens **only** with the robot out of service. There is no way to do it from the phone itself, which is the point.

1. Put the robot in maintenance: physical cut-off of the base, `safe_state` to the head, nobody playing with it.
2. Open the service lid of the body and move the phone's USB plug from the head power board to the iMac (see [service access](#service-access)).
3. Apple Configurator: *Actions > Advanced > Stop Single App Mode* [F/?].
4. Do the work: update the app (Xcode or *Add > Apps*), renew the profile, change settings, pair the SBC, read logs.
5. Start Single App Mode again (step B8) and run checks B9 (a), (b) and (e).
6. Move the plug back to the head power board, close the lid, release the cut-off.

**Weekly restart** [A]: *Actions > Restart* from Configurator during a maintenance window. Cutting the charge does not restart the phone, and the Sleep/Wake button is disabled.

### Service access

Today each phone's Lightning cable ends at the 5 V head power board (C7 in [`bom.md`](../platform/historical/bom.md)), which carries power only. To administer without opening the head:

- Route the USB end of each Lightning cable to a point reachable behind a **screwed service lid in the body**, so it can be unplugged from the power board and plugged into the iMac.
- In phase 5 (variant T) the same cable carries data to the SBC; the maintenance step then moves it from the SBC to the iMac.
- Each phone can be slid out of its retention rails for battery inspection and emergencies (see `multi-screen-head.md`); the Home buttons are at the short ends of the head, so Guided Access on the bench can be started and exited without opening anything.

## D · Recovery

| Situation | Action |
| --- | --- |
| The app does not open (black screen, app keeps closing) | Maintenance window; stop Single App Mode; check the profile expiry and the crash logs in Xcode; reinstall |
| Supervision identity lost | Erase the phone and repeat procedure B. Restore the `.p12` backup instead, if it exists |
| The Mac does not see the phone | Check the data cable (the power-only path does not carry data); try *Revive* in Configurator before *Restore* |
| The phone is stuck in a dialog over the app | Maintenance window; stop Single App Mode, dismiss it, find the cause (update prompt, low battery) and fix it before restarting the mode |

## E · Yearly signing renewal

1. Calendar reminder one month before the profile expiry; the app also reports `profile_expires` in `hello`, so the bridge warns from 30 days before.
2. Rebuild on the iMac with Xcode 26.3 (keep the iMac on macOS 15 or 26).
3. Install in a maintenance window (procedure C).

## Open checks

1. Exact menu path to stop Single App Mode in Apple Configurator 2.21 (only a third-party guide was found).
2. Whether the app is relaunched after a crash in Single App Mode on iOS 15.
3. Whether an unknown computer can pair while Single App Mode is active with touch disabled.
4. Whether libimobiledevice on Linux can pair with a phone that disallows pairing with other computers (only relevant if D2 is changed to off).
5. Which system alerts can still appear over the app on iOS 15.

## Sources

- [Apple: Set Single App Mode in Apple Configurator for Mac](https://support.apple.com/guide/apple-configurator-mac/set-single-app-mode-cadbf9c172/mac)
- [Apple: Single App Mode features](https://support.apple.com/guide/apple-configurator-mac/single-app-mode-features-cadb1d640325/2.21/mac/15.7)
- [Apple: Organization settings in Apple Configurator](https://support.apple.com/guide/apple-configurator-mac/cade65abdcd)
- [Apple: Prepare an iPhone, iPad, or Apple TV manually](https://support.apple.com/guide/apple-configurator-mac/cad99bc2a859/mac)
- [Apple: Supervise devices with Apple Configurator](https://support.apple.com/en-gb/guide/apple-configurator-mac/apd9e4f64088/mac)
- [RealCom: Configure an iOS device into Single App Mode](https://docs.real.com/guides/safrdocs/Configure_an_iOS_Device_into_Single_App_Mode.html) (third party; stop procedure)
