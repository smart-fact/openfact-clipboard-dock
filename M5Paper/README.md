# OpenFACT | One clipboard on M5Paper V1.1

The first test answers one question. Can the dock recognise the same clipboard after it leaves and comes back, while keeping a simulated cancellation attached to its job? No Wi-Fi, SmartFACT account, soldering or printed parts are needed. This is read-only for tags. It never authorises production.

## 1. Assemble the bench

1. Check the rear label. Use the original **M5Paper V1.1** (ESP32, 16 MB flash), not PaperS3. Charge it by USB-C. If the battery is swollen, damaged or unusually hot, stop. Confirm the existing device powers up before changing it. Hold the side wheel in to switch on.
2. With power off, connect **one RFID2 U031-B** to **Port A** using its short, straight four-wire Grove cable. Match the keyed plugs. Black is ground, red 5 V, yellow SDA (GPIO25), white SCL (GPIO32). Do not put the 5 V wire on a GPIO. Leave B and C empty.
3. Find a 13.56 MHz ISO 14443-A test tag, ideally a known NTAG or MIFARE Classic. The AZ9662 labels and black UHF strips need a different reader. Keep extra tags and the metal clip away. Use a second compatible tag later to check identification.
4. Connect USB-C to the Mac with a **data** cable. Keep it connected during testing. Disconnect other USB serial development boards.

## 2. Load the local demo

This replaces the installed firmware. The Mac helper creates an isolated PlatformIO environment, compiles the source and stops for confirmation. It checks for ESP32 and 16 MB flash, reads the original flash into a private local folder, checks the byte count and saves a checksum before upload. It cannot identify the exact board from flash size alone. Backups can contain credentials. Keep them private. Restore has not been tested on your hardware.

In Terminal, from this folder, run the following. The first run needs Python 3.9 or later and internet access to fetch development tools.

```sh
bash bench.sh ports
bash bench.sh install
```

Check the printed port belongs to the M5Paper by comparing the ports list with it unplugged and plugged in. Type **PAPER** only when sure. Allow time for the 16 MB read. Do not disconnect until upload finishes. If multiple ports appear, append the actual port to the install command, for example `bash bench.sh install /dev/cu.usbserial-1234`. If the display does not change after upload, briefly press reset. To compile without touching hardware use `bash bench.sh build`.

Backups live under `~/Library/Application Support/SmartFACT-Paper/backups/`. Keep the original folder even after later uploads. For recovery on the **same device** close the monitor, select the original backup folder in Terminal, then verify and restore with the correct port. This overwrites the entire flash.

```sh
base="$HOME/Library/Application Support/SmartFACT-Paper"
shasum -a 256 -c original.sha256 && "$base/venv/bin/python" "$base/core/packages/tool-esptoolpy/esptool.py" --chip esp32 --port /dev/cu.usbserial-1234 write_flash 0x0 original.bin
```

## 3. Try a cancelled job

The upper portion of the portrait screen shows the current test. Press the wheel **inwards**, then release. Allow each screen to settle before pressing again.

| Action | Expected result |
|---|---|
| Start with no tag nearby | NO TAG |
| Lay a single tag flat against the reader | READING, then UNPAIRED and the tag ID |
| Press once | JOB 14283. This stands in for scanning the ticket at cutting. |
| Press again with the same tag present | CHECK 14283. This stands in for a cancellation from SmartFACT. |
| Lift the tag for two seconds | NO TAG. This alone cannot prove departure. |
| Present another compatible tag | UNPAIRED. The second clipboard should never inherit 14283. |
| Return the first tag | CHECK 14283 again. Lifting the clipboard has not cleared the hold. |

Only one demonstration pairing is held in RAM. Reset or power loss erases it. E-ink can retain a stale image after power loss. Never treat the image as current permission to work. No real order is queried or changed.

Optional serial diagnostics at 115200 baud use `bash bench.sh monitor`. Opening the monitor may reset the board, so open it before pairing. Send lower-case single characters. **p** pairs the visible tag, **h** places its paired job on hold, **x** clears the test pairing, **s** enables switch mode until reset. Exit with Ctrl+C. The display and console show test tag IDs, so use dedicated test tags.

## 4. Test the actual clipboard

Tape the tag loosely to the back of the clipboard near a bottom corner. Tape the reader to a temporary cardboard stop facing it, parallel and as close as possible. Aim for a few millimetres. Published range is under 20 mm. Test both reader faces before fixing its position. Avoid metal and keep adjacent boards clear.

Run 20 insertions with the normal paperwork. Record missed reads, wrong IDs and delay. Leave a board seated for ten minutes and watch for false losses. Repeat with the next bay occupied. Treat any wrong identity as a reason to change positioning before printing. Do not infer working time from occupancy.

### Optional presence switch

Power off. Use a Grove breakout on **Port B**. Connect a normally open dry contact between yellow GPIO26 and black ground. Insulate unused white and red separately. Never connect the red 5 V lead to the switch. A breadboard push-button can stand in for a lever switch. Reboot, open the monitor and send **s**. The demo uses the ESP32 internal pull-up.

| Test | Expected result |
|---|---|
| Switch released, no tag | EMPTY after the read timeout |
| Switch pressed, notebook without tag | CHECK, occupied with no readable tag |
| Switch pressed, paired tag | Job or its existing hold |
| Switch released, tag still visible | CHECK, tag but switch open |

## 5. What to build after the test

1. Test each of the three readers individually on Port A. Keep the same tag and fixture. Record each result before combining them.
2. Use an I²C multiplexer with independently selectable channels for the three readers at 0x28. A passive splitter will not work. Verify module power and logic levels first. Channel selection isolates I²C traffic, not RF fields. Test for adjacent reads and control the RF fields if required. The supplied firmware supports one reader only.
3. Mock up a three-slot rail in card. Number the slots and match the display order. Add one switch per slot. Print a short adjustable bracket on the A1 mini only after measuring the holder, clipboard thickness and repeatable read gap.
4. Replace the test button with a real ticket scan at cutting and explicit release at packing. Have SmartFACT own the pairing, queue and holds. Send bay, tag, event ID and timestamp. Reconcile current state after restart, suppress duplicate events and show CHECK on an uncertain or stale response. Require an authorised resolution before clearing a hold. Never let removal or a scan alone clear it.
5. Test cancellation while seated, in transit and offline. Keep USB power for this trial. Measure connected battery runtime separately. RTC-only sleep cannot receive immediate Wi-Fi updates.

## Troubleshooting and references

- No serial port: try another data cable and check the [M5Paper USB driver guidance](https://docs.m5stack.com/en/core/Paper_v1.1). Close any other serial monitor before uploading.
- READER ERROR: power down, check Port A and the model label, reseat the cable and reset. Swap in a second reader before changing software.
- NO TAG with an object present: try a known Type A tag directly on the reader, away from the clipboard. The [RFID2 specifications](https://docs.m5stack.com/en/unit/Unit_RFID2) cover the physical interface. This demo uses only the Type A detection path.
- Firmware references include [M5EPD](https://github.com/m5stack/M5EPD) and [M5Unit-RFID](https://github.com/m5stack/M5Unit-RFID). Touch, SD and internal I²C are intentionally disabled for this bench test.
