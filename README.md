# OpenFACT | Clipboard dock

[Build OpenFACT Core](https://openfact.co.uk/core/) and run diagnostics first. The [combined download](https://openfact.co.uk/assets/downloads/openfact-core-pico.zip) includes the dock in lib/clipboard.py. Select the clipboard-dock profile and power cycle after wiring the three readers. The standalone Pico directory below starts the dock directly.

**Single Pico 2 W build** · [Wiring, CircuitPython firmware and tests](Pico/) · [Try the shared display](https://openfact.co.uk/displays/). Three RFID2 readers share a PaHub. One Chain RGB and a landscape 2.9-inch panel show the results. Software tested with simulated peripherals. The combined hardware awaits bench testing.

[Mechanical fit samples](cad/fit-samples/) include two RFID2 carriers and earlier Inky pHAT frames. The Inky frames do not fit the Waveshare module.

New to the hardware? Start with [one clipboard on an original M5Paper](M5Paper/README.md) for a local test without Wi-Fi. The rest of this guide covers the distributed rack. See the [illustrated guide](https://openfact.co.uk/clipboard-dock/) for the proposed enclosure.


One numbered rack, one shared e-paper readout, three bays initially and room for five. Each bay reports the tag it can see. The M5Paper V1.1 and Raspberry Pi OS hosts can listen together or separately. Both use the same job rules in dock.h. This is an isolated bench experiment with synthetic jobs. No production decisions, job updates, authentication or tag writes.

## Try the three- and five-bay demo

[Read the article and run the local UDP replay](article/feature.md) · [Connections](article/connection.svg) · [Print a test record](article/record.html) · [Open the browser version](https://openfact.co.uk/assets/lab/dock.html)

The browser illustrates settled readings in a stepped rack numbered front to back. The adjustable side-by-side rig below is an alternative for measuring isolation. Both use the same bay numbers. The browser starts with 14283 at the front. The static Pi --demo snapshot starts with it in the middle. The interactive replay uses the browser order. Raw reports may briefly overlap when a board moves.

From the repository root, install Node.js and Python 3, then run

```sh
npm install --prefix bench --no-save three@0.180.0 esbuild@0.25.10
python3 bench/build.py
```

Open `bench/dist/index.html` in a recent WebGL 2 browser. The demo embeds both models and works offline. A rack size change resets the scenario. Export the current simulated readings before switching. Run `python3 test_replay.py` inside Pi after compiling dock.so to check the replay against the native receiver.

The [three-bay](cad/renders/dock-3.png) and [five-bay](cad/renders/dock-5.png) studies include STEP solids and GLB previews in `cad/models`. The module envelopes, front screen and ports are illustrative. These assemblies have no validated fits, panel mount, power distribution or wiring. Do not fabricate directly. To regenerate the models run `python3 cad/source/model.py` with CadQuery 2.6.1 and ReportLab, then `python3 cad/source/studio.py 1800 dock-3 dock-5` using bpy 4.3 with macOS Arial font paths adjusted if required.

## Make the rack adjustable first

Stand the clipboards upright like books, with the narrow edges facing the operator. Number bays left to right to match rows from top to bottom. Put the display on a separate stand at the end so it stays visible with all boards loaded. Make a base with removable non-metallic dividers and a common back stop. Leave two positions spare. Use the thickest loaded board to check clearance, including the clip, fingers and papers.

| Per bay | Three bays | Five bays |
| --- | --- | --- |
| NanoC6, RFID 2 U031-B, short Grove lead | 3 sets | 5 sets |
| USB-C power feed and verified NFC-A test tag | 3 of each | 5 of each |
| Divider faces including the two ends | 4 total | 6 total |

1. Start with the readers spread out on the bench. Power down before connecting each [RFID 2](https://docs.m5stack.com/en/unit/Unit_RFID2) to its own [NanoC6](https://docs.m5stack.com/en/core/NanoC6) by the keyed cable. Yellow is SDA G2, white SCL G1. Each reader has address 0x28 on a separate bus. Supply each Nano by USB-C. No Pi GPIO connections to readers.
2. Test the tags individually first. Tape a known readable tag to the same lower corner on the back of every board, clear of the metal clip. Use a paper template so boards are interchangeable. Keep the reader parallel to the tag, symbol facing it. Fit a guide to bring the board gently against that face. Route cables away from the insertion path. A tag left behind on the rack defeats the test.
3. Try 80, 65 and 50 mm centre spacing, stopping if clearance or reading suffers. These are trial values. Use sliding dividers and temporary fixings. Five positions span four pitches between reader centres. Allow the end bays and walls in addition. Keep all readers powered during the trial.
4. At each spacing put one board in each possible bay in turn, then fill all bays. Move the middle board to both ends. Repeat with a thick file and a thin one. Watch serial output for wrong-bay reads, intermittent loss and collisions. A single adjacent read fails that spacing. Increase separation before committing to an enclosure. A repeated UID raises CHECK BOTH only if both readers report it. A lone wrong-bay read cannot be inferred from software.
5. Run 20 insertions per bay and leave the rack loaded for 30 minutes. Record spacing, missed reads, adjacent reads and time to settle. Require zero wrong assignments before adding two more bays. If physical occupancy matters, add a separate presence switch per bay in a future revision.

## Reader setup

The Pi listens on loopback by default. For standalone broadcast tests only, add `--isolated-lan` to the Pi command. See [receiver security](Pi/SECURITY.md). Use a private 2.4 GHz test LAN that allows client broadcasts. Copy network.example.h to Nano/dock_wifi.h and Paper/src/dock_wifi.h and set local Wi-Fi details. Without these files the firmware builds for serial or offline use. Keep credentials and flashed binaries private. Back up any existing projects and firmware before replacing them.

Build Nano/Nano.ino for ESP32C6 Dev Module with USB CDC on boot enabled, Espressif Arduino core 3.2.1. Set bay to a unique number from 1 to 3 or 5 before uploading each board. Label the physical node with that number. The build used M5Unit-RFID 0.2.1, M5Unit-NFC 0.2.0, M5UnitUnified 0.6.5, M5Utility 0.3.2 and M5HAL 0.1.4. With those libraries installed, compile from this directory using:

```sh
arduino-cli compile --fqbn esp32:esp32:esp32c6:CDCOnBoot=cdc Nano
```

Observe serial at 115200. Replace the five sample UIDs in dock.h with distinct test values from serial and rebuild both hosts. Job 14283 is deliberately held in the table. Moving its tag carries the hold. Changing the table requires a rebuild. An unlisted tag displays UNPAIRED.

Every half second the node broadcasts ASCII such as `D1 2 01020305` on UDP 47832, with no line ending. Alternatives are NONE after 1.2 seconds without detection, CHECK for unstable or ambiguous reads and FAULT for failed reader setup or lost I²C acknowledgement. Restart a failed node after checking its cable. Two consecutive matching reads establish identity. After five seconds of silence the host marks that bay OFFLINE. Allow for additional e-paper refresh time. Only use one dock on this subnet. Packets are unauthenticated, expose raw test UIDs and can be lost, reordered or spoofed. Duplicate bay numbers overwrite each other. No event history is inferred.

## M5Paper host

Use the original ESP32 M5Paper V1.1 with 16 MB flash and PSRAM. Keep USB power connected. Set countBays in Paper/src/main.cpp to 3 or 5. From Paper run `pio run` or use the Mac helper `bash bench.sh build`. For a deliberate install, connect only the verified M5Paper, run `bash bench.sh ports`, then `bash bench.sh install`. The helper asks for PAPER, saves a private flash backup and replaces the installed program. It cannot verify the exact model. The single-reader source remains separate. Do not use this helper with a NanoC6 or PaperS3.

## Raspberry Pi OS host

From Pi on a Linux Raspberry Pi with Wi-Fi or Ethernet on the same subnet, use the following commands. The default receiver writes dock.png on change. The demo uses synthetic input and exits.

```sh
sudo apt install g++ python3-pil fonts-dejavu-core
g++ -std=c++11 -O2 -shared -fPIC bridge.cpp -o dock.so
python3 test_dock.py
python3 display.py --demo --bays 5
python3 display.py --bays 3
```

For physical output the example targets a monochrome Waveshare 7.5 inch V2 800 × 480 panel supporting partial refresh. Confirm the actual panel revision first. Enable SPI, install the [vendor driver and dependencies](https://www.waveshare.com/wiki/7.5inch_e-Paper_HAT_Manual) and verify the [V2 example](https://github.com/waveshareteam/e-Paper/blob/master/RaspberryPi_JetsonNano/python/examples/epd_7in5_V2_test.py) on the Pi. With waveshare_epd on PYTHONPATH, stop the PNG receiver and run `python3 display.py --panel --bays 5`. The panel uses one full refresh followed by up to nine partial updates. Check the refresh limits of your panel. Use Ctrl+C to exit cleanly. Port other panels by replacing Panel and adjusting render dimensions. This host requires Linux, not a Pico.

## Acceptance checks

Use the three.png and five.png examples as visual references. With three nodes and five rows the last two should stay OFFLINE. Move the held board from bay 2 to bay 1. Check that the hold follows it, then disconnect power to one Nano and verify only that bay goes offline. Repeat with both hosts running. A retained e-paper image may outlive power or software failure. Always verify a live change before relying on the display.

Host tests cover both sizes, malformed data, timeout and clock wrap, moving a held job, duplicate tags, faults, unknown tags and mock panel refresh calls. The firmware was compiled and the Pi receiver tested on macOS with simulated UDP. Physical reading, power, RF spacing, Wi-Fi delivery, display orientation and refresh remain unverified.

## Release status

Local development material. No open licence has been assigned yet. [OpenFACT project guide](https://openfact.co.uk/)
