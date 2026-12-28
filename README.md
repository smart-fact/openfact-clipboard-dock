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

## Connect to a server

Without a server the dock works as described above. Any server that speaks the [OpenFACT station protocol](https://github.com/smart-fact/openfact-core/tree/main/station) can take the place of the sample jobs in dock.h. The M5Paper host does not connect.

**On the Raspberry Pi,** with Python 3.11 or later, install `python3-cryptography`. Then give the program the address, and once the code that was made at the server for this station:

```sh
sudo apt install python3-cryptography
python3 display.py --bays 3 --server https://factory.example --code XXXX-XXXX-XXXX
```

The display shows a fingerprint. Compare it with the one at the server and approve the station there. From then on leave `--code` out. The key and the events are in `~/.openfact/clipboard-dock`, or in the folder that `--store` names. One program at a time uses that folder. `--panel` works as before.

**On the browser page** choose **Connect to a server** under it and enter the same two things. The boards and the readers stay simulated: enter the tag of the board in each bay.

A connected bay shows its job, HOLD or READY as the server says, and the server's words. Text that is too long is cut before it reaches the status. HOLD is white on black as before. NOT CONFIRMED is hatched.

What the dock records:

- `job.presented` once, when a tag comes into a bay and has been read for a second. It is not recorded again while the board stays, when the tag flickers, or when the program restarts. The same tag counts as new after the reader has reported NONE for ten seconds, or after it was in another bay.
- Nothing for NONE, CHECK or silence, and nothing while two bays report the same tag.
- `station.fault` when a reader reports FAULT, and `station.cleared` when it has worked again for five seconds.

### When the connection goes

- Each bay says NOT CONFIRMED as soon as its last answer is no longer valid, with what that answer was and its time. READY never stays.
- A hold stays HOLD, white on black, with NOT CONFIRMED beside it, until the server confirms something else or the board leaves. After a restart without the server the bay says NOT CONFIRMED.
- OFFLINE, NO TAG, CHECK TAG, CHECK BOTH and READER FAULT are the readers' own and stay as they are.
- Every event is written to the store first and sent when the server answers again. The top of the display says how many wait.
- The display says NOT CONFIRMED for every bay when the program starts and after it ends. A power cut can leave the last picture on e-paper. The foot of the display says so.

`python3 display.py --server https://factory.example --refused` lists the events that the server refused, with the reason. `--clear-refused` lists them and takes them off. Stop the dock first.

### Drive it from a test

**The connected program** accepts D1 only from the local computer on UDP port 47832. It refuses the standalone broadcast option. See [receiver security](Pi/SECURITY.md). Example readings include `D1 2 01020306`, `D1 2 NONE`, `D1 2 FAULT`. Send each bay every half second. It prints a line of JSON for each change of what it shows, and one with `recorded` for each event. `dock.png` in the folder it was started in is the picture on the display. To pull the network, stop what answers at the server's address, or put a relay of your own between them.

**The page** has an object `openfact`. Each call returns a promise.

| Call | What it does |
| --- | --- |
| `connect({server, code})`, `disconnect()` | Joins a server, or goes back to one without a code; leaves it |
| `put(bay, tag)`, `lift(bay)` | Puts a board with this tag into a bay; takes it out |
| `reader(bay, condition)` | `Normal`, `Silent`, `Fault`, `Unstable` or `No read` |
| `look()`, `look(bay)` | What the page shows: `state`, `fingerprint`, `waiting`, `refused`, `sent`, and for each bay `status`, `unsure`, `name`, `words`, `answer`, `confirmed` and `job` |
| `network(false)`, `network(true)` | Pulls this page's network cable, and puts it back |
| `waiting()`, `refused()`, `clear_refused(id)` | The events themselves |

### Tests

`OPENFACT_CORE` is the folder of openfact-core, if it is not beside this repository. Compile dock.so and build the page first. The Python tests need `python3-cryptography`.

```sh
node test-same.cjs
node bench/test-bays.cjs
python3 Pi/test_bays.py
python3 Pi/test_connected.py
CHROME=/path/to/chrome node bench/test-page.cjs
node ../openfact-core/station/check.cjs --driver "python3 Pi/drive.py" \
  --leave-out "a tag put on a job, refused while it is in use, and replaced" \
  --leave-out "work by a person, and a finish without one never sent"
CHROME=/path/to/chrome node ../openfact-core/station/check.cjs --driver "node bench/drive.cjs" \
  --leave-out "a tag put on a job, refused while it is in use, and replaced" \
  --leave-out "work by a person, and a finish without one never sent"
```

The last two run the protocol's connection tests. They leave out two cases, because nobody signs in at a dock. `bays.json` holds the cases for what is recorded, for the program and the page alike. client.cjs and client.py are copies of those in openfact-core. connect.py is the same in the box station, and connect.cjs and browser.cjs are the same in the three station repositories.

## Acceptance checks

Use the three.png and five.png examples as visual references. With three nodes and five rows the last two should stay OFFLINE. Move the held board from bay 2 to bay 1. Check that the hold follows it, then disconnect power to one Nano and verify only that bay goes offline. Repeat with both hosts running. A retained e-paper image may outlive power or software failure. Always verify a live change before relying on the display.

Host tests cover both sizes, malformed data, timeout and clock wrap, moving a held job, duplicate tags, faults, unknown tags and mock panel refresh calls. The firmware was compiled and the Pi receiver tested on macOS with simulated UDP. Physical reading, power, RF spacing, Wi-Fi delivery, display orientation and refresh remain unverified.

## Licence

Software is under the Apache License 2.0 and hardware designs under CERN-OHL-P-2.0. [LICENSING.md](LICENSING.md) says which covers what, and whose the other parts are. This is experimental work and comes without a warranty. [OpenFACT project guide](https://openfact.co.uk/)
