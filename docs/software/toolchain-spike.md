# Toolchain spike: can the MacBook Pro alone build and debug for iOS 15?

Short test to decide whether the iMac can be dropped. Context and the four paths are in `dev-environment.local.md` (section "Preference: drop the iMac…"); this file has the exact steps and a results table to fill in.

**Rule:** do not change anything on the iMac until one path passes. It is the fallback that is known to work.

**Pass criterion (all paths):** a throwaway iOS app with an iOS 15.0 deployment target, built on the MacBook Pro, is installed on **both** iPhones, opens after the phone is restarted and, for paths 1 and 3, stops at a breakpoint. Afterwards Xcode 27.2 must still work normally.

**Order:** path 1 → (only if it fails) path 2 → (only if both fail) path 3. If all three fail, keep the iMac; path 4 (second macOS volume) is not worth its risk to the main disk.

## Before starting (15 min)

1. **Time Machine backup** of the MacBook Pro. Path 1 may install older device components system-wide.
2. **Free disk:** ~40 GB for Xcode 26.6 and its iOS platform (estimate); ~100 GB more for path 3.
3. **iPhones:** both on iOS 15.8.8, unlocked, Auto-Lock set to Never for the test, on the same Wi-Fi as the Mac, connected by Lightning cable. Tap **Trust** when asked.
4. **Developer account:** signed in to the paid team in Xcode 27.2 (*Settings > Accounts*).
5. **Register both iPhones in the developer portal** (Certificates, Identifiers & Profiles > Devices). Get each UDID from Finder: select the iPhone, click the text under its name until the UDID appears, right-click > Copy. Paste it only into the portal, **never into this repository**.
6. Create the throwaway projects **outside the repository** (for example `~/Desktop/HeadSpike`).

## Path 1 · Xcode 26.6 next to Xcode 27.2 (1–2 h, most of it downloading)

1. Download **Xcode 26.6** (`.xip`) from developer.apple.com/download/all with the developer account.
2. Expand it (`xip -x Xcode_26.6.xip` or double-click) and move it to `/Applications/Xcode-26.6.app`. Do not touch `/Applications/Xcode.app` (27.2).
3. Do **not** run `xcode-select -s` with 26.6: Xcode 27.2 stays the default.
4. Launch it from Terminal, which skips the Finder version check:
   ```sh
   /Applications/Xcode-26.6.app/Contents/MacOS/Xcode &
   ```
   - If it refuses to start, try the command line only: `DEVELOPER_DIR=/Applications/Xcode-26.6.app/Contents/Developer xcrun xcodebuild -version`. If both fail, path 1 fails.
   - If it asks to install additional components, note the message in the results. Accept only after the Time Machine backup; afterwards check that Xcode 27.2 still works (step 10).
5. In Xcode 26.6: *Settings > Accounts* (paid team) and *Settings > Components*: download the iOS platform if it is missing.
6. *Window > Devices and Simulators*: wait for the iPhone 7 to appear and finish "Preparing" or "Copying shared cache symbols" (it can take several minutes). Note if it never appears or shows "iPhone is busy" for more than ~15 min.
7. *File > New > Project > iOS > App*: SwiftUI, Swift, deployment target **iOS 15.0**, your paid team, automatic signing. Add a button whose action prints a line, and put a breakpoint on it.
8. Run on the iPhone 7: the app opens, tap the button, the breakpoint is hit. Repeat on the iPhone 6s.
9. Restart each iPhone and open the app from the home screen: it must open.
10. Quit Xcode 26.6, open Xcode 27.2 normally and build any project (an iOS 17+ simulator app is enough): it must still work.
11. Optional, for later automation: build from the command line with
    ```sh
    DEVELOPER_DIR=/Applications/Xcode-26.6.app/Contents/Developer \
      xcodebuild -project HeadSpike.xcodeproj -scheme HeadSpike -destination 'generic/platform=iOS' build
    ```

If path 1 passes, the head app is built with Xcode 26.6 on the MacBook Pro and written with the same compatibility rules (classic project format, Swift 6.2, iOS 15). Path 1 is unsupported: re-run steps 8–10 after every macOS or Xcode update.

## Path 2 · Xcode 27.2 build, installed without Xcode (1 h; no debugger)

Only if path 1 fails.

1. In Xcode 27.2 create the same throwaway app (iOS 15.0 target, paid team).
2. *Product > Archive*, then *Distribute App > Release Testing* (Ad Hoc) or *Debugging*, and export the `.ipa`. The profile must include both registered iPhones.
3. Install it, either way:
   - **Apple Configurator** (Mac App Store): select the iPhone > *Add > Apps* > choose the `.ipa`.
   - **ideviceinstaller**: `brew install ideviceinstaller`, then `ideviceinstaller install HeadSpike.ipa`.
4. Open the app on each iPhone and restart them to repeat.
5. If it **closes immediately**, get the crash report (*Settings > Privacy > Analytics & Improvements > Analytics Data*, or `idevicecrashreport` from the same Homebrew packages) and look for `Symbol not found` in `libswiftCore`. That is the known Xcode 27 problem on iOS < 17.
6. If it crashes, repeat steps 1–4 with an **Objective-C** app (*iOS > App*, Language: Objective-C). If only Objective-C works, note it: writing the whole app in Objective-C would be possible but slower and less transferable.

## Path 3 · macOS 26 virtual machine with Xcode 26.6 (2–3 h)

Only if paths 1 and 2 fail.

1. Install UTM or VirtualBuddy and create a **macOS Tahoe 26** guest (80–100 GB disk).
2. **Check USB first, before installing Xcode in the guest:** with the guest running, look for a USB device option (capture, sharing or passthrough) and try to attach the iPhone 7. If the app offers no USB option for macOS guests, or the iPhone does not appear inside the guest (Finder > Locations), path 3 fails: stop here.
3. If the iPhone appears in the guest, install Xcode 26.6 there and repeat steps 5–9 of path 1 inside the guest.

## Results

Fill in one row per path tried. No UDIDs, serial numbers or account names.

| Date | Path | macOS / Xcode versions | iPhone 7 | iPhone 6s | Breakpoint hit | Opens after restart | Xcode 27.2 still OK | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| | 1 | | | | | | | |
| | 2 (Swift) | | | | — | | — | |
| | 2 (Objective-C) | | | | — | | — | |
| | 3 | | | | | | | |

**Decision:** _(path chosen, or "keep the iMac")_. Then update `dev-environment.local.md`, the Toolchain row and section 6 of `iphone-head-sensors.md`, and H0 in `phases.md`.
