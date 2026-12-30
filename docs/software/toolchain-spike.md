# Toolchain spike: can the MacBook Pro alone build and debug for iOS 15?

> **Evidence — 24 Dec 2026.** Historical toolchain test and decision; verify current availability separately. See [the current project direction](../../README.md).

## TL;DR

Toolchain evidence favored the Intel iMac with Xcode 26.3 for the legacy iPhones; installation, debugging and restart were tested, while alternate routes remained unverified.

## Original dated record — preserved

The sections below retain their original scope, assumptions, instructions and results. “Current”, “first version”, “next” and any purchase/deployment gates refer to that earlier design or test date. They do not authorize a Turtle Duo task. Use the [current Turtle Duo baseline](../platform/turtle-duo.md) and its canonical block references; preserve every historical FAIL and limitation.

The initial “nothing run” wording below is preparation history. The later results and H0 acceptance in the same record supersede it only for the tested configuration; current device/toolchain details must be obtained from an explicitly authorized local source.

Short test to decide whether the iMac can be dropped. Context and the four paths are in the private development setup note (section "Preference: drop the iMac…", local and ignored by Git); this file has the exact steps and a results table to fill in. The app under test is a throwaway: the real Xcode project waits for the result of this spike (the logic it will use is already in [`apps/head/HeadCore`](../../apps/head/HeadCore)).

**Rule:** do not change anything on the iMac until one path passes. It is the fallback that is known to work.

**Order:** path 1 → (only if it fails) path 2 → (only if both fail) path 3. If all three fail, keep the iMac; path 4 (second macOS volume) is not worth its risk to the main disk.

**Status of this guide:** written on 12 December 2026 from the documents of this repository and from memory of the tools. Nothing here has been run. Commands and menu names that I am less sure of are marked **(verify)**; if one differs on your machine, write the difference in the Notes column of the results table.

## Pass criterion

A throwaway iOS app with an **iOS 15.0** deployment target, built on the MacBook Pro, must meet every line that applies to the path:

| # | Check | Path 1 | Path 2 | Path 3 |
| --- | --- | :-: | :-: | :-: |
| a | The build tool starts and the iPhone is seen by it | yes | — | yes (inside the guest) |
| b | The app builds for iOS 15.0 | yes | yes | yes |
| c | It is installed on the iPhone 7 and on the iPhone 6s | yes | yes | yes |
| d | It opens, and still opens after unplugging the cable and after restarting the phone | yes | yes | yes |
| e | A breakpoint is hit on each phone | yes | no debugger | yes |
| f | Xcode 27.2 still starts and builds normally afterwards | yes | — | — |

If the iPhone 6s cannot be used because of its earlier Apple Account (see risk 9b in `iphone-head-sensors.md`), record "blocked by account" for it. Suggestion: treat the spike as passed for the iPhone 7 and repeat the 6s lines when it is released; the toolchain does not depend on that phone.

## Before starting (15 min)

1. **Time Machine backup** of the MacBook Pro. Path 1 may install older device components system-wide.
2. **Free disk:** about 40 GB for Xcode 26.6 and its iOS platform (estimate); about 100 GB more for path 3.
3. **iPhones:** both on iOS 15.8.8, unlocked, Auto-Lock set to Never for the test, on the same Wi-Fi as the Mac, connected by Lightning cable. Tap **Trust** when asked.
4. **Developer account:** signed in to the paid team in Xcode 27.2 (*Settings > Accounts*).
5. **Register both iPhones in the developer portal** (Certificates, Identifiers & Profiles > Devices). Get each UDID from Finder: select the iPhone, click the text under its name until the UDID appears, right-click > Copy. Paste it only into the portal, **never into this repository**. Xcode registers a device by itself during automatic signing only if it can see the phone; with Xcode 27.2 and iOS 15 it may not, so do it by hand.
6. Create the throwaway projects **outside the repository** (for example `~/Desktop/HeadSpike`), so that nothing from them reaches Git.

## The throwaway app

The same app is used on every path.

**Swift (paths 1, 2 and 3).** *File > New > Project > iOS > App*. Product name `HeadSpike`, Interface SwiftUI, Language Swift, your paid team, bundle identifier of your own (for example `com.example.headspike`). Then:

1. In the target, *General > Minimum Deployments*: set **iOS 15.0**. In *Build Settings* check that `IPHONEOS_DEPLOYMENT_TARGET` reads `15.0`.
2. Replace the contents of `ContentView.swift` with:

   ```swift
   import SwiftUI

   struct ContentView: View {
       @State private var taps = 0

       var body: some View {
           VStack(spacing: 16) {
               Text("HeadSpike").font(.largeTitle)
               Text("Taps: \(taps)")
               Button("Tap") { tap() }
           }
       }

       private func tap() {
           taps += 1                 // put the breakpoint on this line
           print("tap \(taps)")
       }
   }
   ```

3. Keep the generated `HeadSpikeApp.swift`. Leave signing on *Automatically manage signing*.

**Objective-C (path 2, only if the Swift app crashes at launch).** *File > New > Project > iOS > App*, Interface Storyboard, Language **Objective-C**, deployment target iOS 15.0. No code changes: an empty app that opens is enough.

**Per-phone checks (the "d" and "e" lines).** On each iPhone: run the app, tap the button (the breakpoint stops the app on paths 1 and 3), stop, unplug the cable, open the app from the home screen, restart the phone, and open it again.

**Profile expiry (needed for H0).** After a signed build, read the expiry date without copying any device identifier:

```sh
security cms -D -i /path/to/HeadSpike.app/embedded.mobileprovision > /tmp/profile.plist
plutil -extract ExpirationDate raw /tmp/profile.plist
rm /tmp/profile.plist
```

Write only the date in the private development setup note. The `.app` is in `~/Library/Developer/Xcode/DerivedData/HeadSpike-…/Build/Products/Debug-iphoneos/`.

## Path 1 · Xcode 26.6 next to Xcode 27.2 (1–2 h, most of it downloading)

1. Download **Xcode 26.6** (`.xip`) from developer.apple.com/download/all with the developer account.
2. Expand it (`xip --expand Xcode_26.6.xip` or double-click) and move it to `/Applications/Xcode-26.6.app`. Do not touch `/Applications/Xcode.app` (27.2).
3. Do **not** run `xcode-select -s` with 26.6: Xcode 27.2 stays the default.
4. Launch it from Terminal, which skips the Finder version check:

   ```sh
   /Applications/Xcode-26.6.app/Contents/MacOS/Xcode &
   ```

   - If it refuses to start, try the command line only: `DEVELOPER_DIR=/Applications/Xcode-26.6.app/Contents/Developer xcrun xcodebuild -version`. If both fail, path 1 fails.
   - If it asks to install additional components, note the message in the results. Accept only after the Time Machine backup; afterwards check that Xcode 27.2 still works (step 10).
5. In Xcode 26.6: *Settings > Accounts* (paid team) and *Settings > Components*: download the iOS platform if it is missing.
6. *Window > Devices and Simulators*: wait for the iPhone 7 to appear and finish "Preparing" or "Copying shared cache symbols" (it can take several minutes). Note if it never appears or shows "iPhone is busy" for more than about 15 min. From the command line, `DEVELOPER_DIR=/Applications/Xcode-26.6.app/Contents/Developer xcrun xctrace list devices` should list it **(verify)**.
7. Create the throwaway app (section above) **with Xcode 26.6**, so the project is in the classic format.
8. Run on the iPhone 7: the app opens, tap the button, the breakpoint is hit. Repeat on the iPhone 6s.
9. Restart each iPhone and open the app from the home screen: it must open.
10. Quit Xcode 26.6, open Xcode 27.2 normally and build any project (an iOS 17+ simulator app is enough): it must still work. If it does not, run `xcodebuild -runFirstLaunch` with Xcode 27.2 selected and try again; note it in the results either way.
11. Optional, for later automation: build from the command line with

    ```sh
    DEVELOPER_DIR=/Applications/Xcode-26.6.app/Contents/Developer \
      xcodebuild -project HeadSpike.xcodeproj -scheme HeadSpike -destination 'generic/platform=iOS' build
    ```

12. Optional, to check the package against the toolchain that would build the app: `DEVELOPER_DIR=/Applications/Xcode-26.6.app/Contents/Developer swift test` in `apps/head/HeadCore`.

If path 1 passes, the head app is built with Xcode 26.6 on the MacBook Pro and written with the same compatibility rules (classic project format, Swift 6.2, iOS 15). Path 1 is unsupported: re-run steps 8–10 after every macOS or Xcode update.

**To undo path 1:** quit Xcode 26.6 and move `/Applications/Xcode-26.6.app` to the Trash. Components it installed system-wide stay; they should not affect Xcode 27.2.

## Path 2 · Xcode 27.2 build, installed without Xcode (1 h; no debugger)

Only if path 1 fails.

1. In Xcode 27.2 create the throwaway app (iOS 15.0 target, paid team).
2. *Product > Archive*, then *Distribute App > Release Testing* (Ad Hoc) or *Debugging*, and export the `.ipa`. The profile must include both registered iPhones. From the command line the equivalent is `xcodebuild archive` followed by `xcodebuild -exportArchive` with an options file whose `method` is `release-testing` **(verify the value name in Xcode 27.2)**.
3. Install it, either way:
   - **Apple Configurator** (Mac App Store): select the iPhone > *Add > Apps* > choose the `.ipa`.
   - **ideviceinstaller**: `brew install libimobiledevice ideviceinstaller`, then `idevice_id -l` (the phone must be listed; if not, `idevicepair pair` and tap Trust), then `ideviceinstaller install HeadSpike.ipa`.
4. Open the app on each iPhone and restart them to repeat.
5. If it **closes immediately**, get the crash report (*Settings > Privacy > Analytics & Improvements > Analytics Data*, or `idevicecrashreport` from the same Homebrew packages) and look for `Symbol not found` in `libswiftCore`. That is the known Xcode 27 problem on iOS < 17.
6. If it crashes, repeat steps 1–4 with an **Objective-C** app. If only Objective-C works, note it: writing the whole app in Objective-C would be possible but slower and less transferable.

## Path 3 · macOS 26 virtual machine with Xcode 26.6 (2–3 h)

Only if paths 1 and 2 fail.

1. Install UTM or VirtualBuddy and create a **macOS Tahoe 26** guest (80–100 GB disk). Both use Apple's Virtualization framework and need a macOS 26 restore image, which the app can download.
2. **Check USB first, before installing Xcode in the guest:** with the guest running, look for a USB device option (capture, sharing or passthrough) and try to attach the iPhone 7. Whether macOS 27 lets a macOS guest take an iPhone is unverified; the design document notes that the new USB support for virtual machines is presented for accessories such as drives. If the app offers no USB option for macOS guests, or the iPhone does not appear inside the guest (Finder > Locations), path 3 fails: stop here.
3. If the iPhone appears in the guest, install Xcode 26.6 there and repeat steps 5–9 of path 1 inside the guest. Keep the project in a shared folder or in Git so the code stays on the host.

## Results

Fill in one row per path tried. No UDIDs, serial numbers or account names.

| Date | Path | macOS / Xcode versions | iPhone 7 | iPhone 6s | Breakpoint hit | Opens after restart | Xcode 27.2 still OK | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| | 1 | | | | | | | |
| | 2 (Swift) | | | | — | | — | |
| | 2 (Objective-C) | | | | — | | — | |
| | 3 | | | | | | | |
| 13 Dec 2026 | Keep the iMac (Xcode 26.3 on the Intel iMac) | macOS 15.8.3 / Xcode 26.3 | Installed, runs, opens after unplugging and after restart | Same result (breakpoint, unplugged, restart) | Yes, on both | Yes, on both | — | Real project `HeadApp`, target iOS 15.6. Profile expires 13 Dec 2027 15:42 UTC (about one year, paid team); Xcode regenerated it when the iPhone 6s was added, so the earlier 00:06 UTC date no longer applies. The first run looked blank until the breakpoint was released; the phone was in the app's landscape-only orientation |

Path 2 failed earlier: Xcode 27.2 offers iOS 17 as its lowest deployment target. Paths 1 and 3 were not tried.

**Decision (13 Dec 2026):** keep the iMac as the iOS 15 build station. The host (bridge, STT, LLM, TTS) runs on the MacBook Pro, which is a proposal still to confirm after the iMac benchmark. Still to update: the private development setup note (done for the iPhone 7), the Toolchain row and section 6 of `iphone-head-sensors.md`, and H0 in `phases.md`, and create the Xcode project with the toolchain that passed.
