# Turtle Duo ESP32-S3 isolated scope training fixture

**Proposed bench-only diagnostic; not production firmware, a safety watchdog,
E9/C/D qualification, or a motion-capable deployment.** No actuators, other
robot electronics, or external power supply may be attached. Use the existing
USB-UART connection only and the oscilloscope's high-impedance voltage probes
with a verified common ground; verify actual board markings before connection.
GPIO4 and GPIO5 are temporary training outputs, not a released pin assignment.

The `ScopeTiming` sketch produces two nominal 100 Hz, 50%-duty logic signals.
GPIO5 follows GPIO4 by approximately 2 ms on each edge. Software delay, overhead
and scheduling may affect measured values. No motor control, network interface,
remote authorization or safety mechanism is implemented. Do not retain this
firmware when integrating any robot hardware.

Build using a compatible installed Arduino ESP32 core, after verifying the actual
board/module configuration and the selected USB-UART port. Record the core and
compiler versions and actual upload result before claiming a successful flash.
Use the scope to measure amplitude, cycle period, duty and edge separation; record
settings, repetitions and uncertainty. This is training/characterization only.

At boot, the sketch prints its identity and detected flash/PSRAM sizes once at
115200 baud through UART0. It never waits for a serial monitor. This report is
an identification aid, not a timing measurement or safety indication.

## Manufacturer pin and configuration review

The Freenove [Lite pinout](https://github.com/Freenove/Freenove_ESP32_S3_WROOM_Board_Lite/blob/main/ESP32S3_Lite_Pinout.png)
exposes GPIO4 and GPIO5 as general-purpose I/O. They are not strapping pins,
UART0 programming pins (GPIO43/44), native USB pins (GPIO19/20), the onboard
LED (GPIO2), or the RGB LED (GPIO48). They are suitable for these isolated,
high-impedance logic measurements when the actual board matches that pinout.
Their ADC/touch functions are unused. This is not a production pin allocation.

For later manual measurements, use **CH1 tip → GPIO4**, **CH2 tip → GPIO5**,
and both probe ground clips → **board GND**. Identify the printed GPIO labels,
not connector position numbers. With the antenna at the top and USB connectors
at the bottom, GPIO4 and GPIO5 are the third and fourth pins down the left
header in the manufacturer's top-view drawing. GND is at the bottom of the
right header. Probe grounds are common: never attach them to a signal or a
positive supply rail. Use compensated ×10 probes and matching scope settings;
these are nominal 3.3 V logic outputs, not the board's 5 V rail.

Freenove's [configuration guide](https://docs.freenove.com/projects/fnk0099/en/latest/fnk0099/codes/C/Preface.html)
documents Arduino-ESP32 **3.0.4**, **ESP32-S3 Dev Module**, and two memory
variants: N8R8 (8 MB flash / 8 MB PSRAM) and N16R8 (16 MB / 8 MB).
Verify actual flash size and module markings; do not identify memory from the
kit number alone. The manufacturer's [USB-UART configuration](https://github.com/Freenove/Freenove_ESP32_S3_WROOM_Board_Lite/blob/main/Arduino_Configuration_USB_UART.png)
uses QIO flash at 80 MHz, OPI PSRAM, hardware CDC/JTAG USB mode, CDC/DFU/MSC on
boot disabled, UART0 upload, CPU at 240 MHz, loop/events on core 1, and
**Erase All Flash Before Sketch Upload disabled**. Select the partition scheme
for the verified memory variant. No additional Arduino libraries are required.

The stock core package includes its declared tool dependencies for several ESP
targets; installing it does not require the Arduino IDE or separate sensor,
motor, networking or watchdog libraries. Keep tool caches, compiler logs, real
serial identifiers and any original-flash backup private and outside tracked
files. A normal upload replaces the necessary boot/partition/application sectors;
do not upload a full-flash merged image or run `erase_flash` for this fixture.

The retained loop includes a FreeRTOS `delay(3)` in the final low interval.
Tick alignment, scheduling and GPIO overhead can therefore alter the period,
duty and edge separation. The nominal values are targets to characterize,
not verified outputs. Physical measurements, repeats and uncertainty remain
pending; a successful compile, upload or memory report does not qualify C or D.

## 2 January 2027 — isolated preparation and upload record

**Software preparation/upload PASS; scope measurements NOT RUN. C and D remain
OPEN.** The owner authorized replacing the factory firmware and confirmed no
peripherals were connected before connecting USB-UART. The actual board was
identified from owner-provided photographs as Freenove ESP32-S3 WROOM Lite,
PCB V1.1, ESP32-S3-WROOM-1 with an N8R8 marking. Electronic identification
reported ESP32-S3 revision v0.2, a 40 MHz crystal and 8 MiB Quad flash.

| Item | Recorded configuration/result |
| --- | --- |
| Arduino CLI | 1.6.1, Homebrew build dated 17 December 2026 |
| Arduino core | `esp32:esp32@3.0.4`; no additional sketch libraries |
| Compiler | `xtensa-esp32s3-elf-g++` 12.2.0, crosstool-NG `esp-12.2.0_20230208` |
| Programmer | Bundled esptool 4.6; existing USB-UART interface worked without installing another driver |
| Board | `esp32:esp32:esp32s3` (ESP32-S3 Dev Module) |
| Flash / partitions | QIO 80 MHz selected, 8 MB, `default_8MB` (3 MB application / 1.5 MB SPIFFS) |
| PSRAM | OPI enabled; boot report detected 8,388,608 bytes |
| CPU / task cores | 240 MHz; loop and events on core 1 |
| USB / upload | Hardware CDC/JTAG; CDC, MSC and DFU on boot disabled; UART0 at 115200 baud |
| Other options | Debug none; JTAG adapter disabled; Zigbee default; `EraseFlash=none` |
| Build | PASS with `--warnings all`; zero compiler warnings; 307,649 bytes program storage, 18,616 bytes globals |
| Factory backup | One complete 8,388,608-byte read at 115200 baud; separate pre-write `verify_flash` reported digest matched |
| Upload | PASS at 115200 baud; bootloader, partition table, boot application metadata and diagnostic application hashes verified; normal reset completed |
| Boot identification | Diagnostic banner received; flash 8,388,608 bytes and PSRAM 8,388,608 bytes; one captured boot, not an endurance test |
| Host disk | About 10.1 GiB initially, 5.8 GiB after core installation, and 14.4 GiB observed at session close; host free space varied during the session |

The first backup attempts at 921600 and 460800 baud failed with serial packet
errors; no flash was written by those attempts. The full copy and its digest
verification succeeded at 115200. The factory image, its checksum, real serial
port, photographs, full commands and logs are retained only in local ignored
storage. No full-flash erase or merged-image upload was performed. No commit,
push, external supply, actuator, sensor, ROS contract change or watchdog
implementation was part of this work.

The only sketch change during preparation was the one-time boot memory report;
the existing GPIO timing loop was retained. Scope amplitude, frequency, duty,
edge separation, repeats and measurement uncertainty remain pending. The nominal
100 Hz / 50% / 2 ms values have no measured PASS from this session.

References: [Freenove FNK0099 documentation](https://docs.freenove.com/projects/fnk0099/en/latest/),
[Espressif Arduino core installation](https://docs.espressif.com/projects/arduino-esp32/en/latest/installing.html),
[ESP32-S3 GPIO restrictions](https://docs.espressif.com/projects/esp-idf/en/v5.2/esp32s3/api-reference/peripherals/gpio.html).

## 2 January 2027 — owner-reported scope training observations

**Functional training completed; characterization only.** This is a new human
observation following the upload record, not a retroactive change to its NOT RUN
status. The Hantek DSO5102P and two compensated passive ×10 probes were used on
the isolated USB-UART-powered board, with DC coupling, nominal 1 V/div and
2 ms/div, CH1 edge triggering, and one shared board GND reference via CH1.
CH2's unused ground clip was isolated from the circuit. Only GPIO4/5 were
probed; no actuator, sensor, or external supply was connected.

| Observation | Owner-reported result |
| --- | --- |
| Scope reference, CH1 and CH2 | Both 1.000 kHz, 1.000 ms, 5.28 V peak-to-peak after probe compensation; one reported check per probe/channel |
| GPIO4 frequency and period | Approximately nominal 100 Hz and 10 ms; exact display digits not recorded |
| GPIO4 peak-to-peak and positive duty | 3.6 V peak-to-peak and 50%; not a measured high-level voltage |
| GPIO4 to GPIO5 rising-edge delay | 2.000 ms displayed |
| GPIO4 to GPIO5 falling-edge delay | 2.000 ms displayed; occasional brief 2.010 ms display changes, then return to 2.000 ms |

Automatic scope readings were observed interactively, not exported as raw traces.
There was one reported reading per nominal quantity and an uncounted number of
brief falling-edge changes; no registered repeat campaign, calibrated amplitude
or timebase uncertainty, worst-case bound, or statistical distribution. The
observed 10 us difference is 0.5% of the nominal delay; its cause is not
established. Training objective met, but not a timing acceptance verdict.
C/D, production safety firmware, current limiting, and all real traction tests
remain unqualified. No purchase or physical release follows.
