# OpenFACT | Three-bay clipboard dock

USB-powered CircuitPython bench build for the Pico 2 W, three RFID2 readers, PaHub v2.1, Chain RGB and a landscape monochrome Waveshare. Uses local sample jobs by default. This build reads public tag IDs only. It does not write tags, change job records or connect to SmartFACT Floor. Never use the sample statuses to authorise production work.

## Core profile or standalone

Use the [Core package](https://openfact.co.uk/core/) for diagnostics and profile selection. Set OPENFACT_PROFILE to "clipboard-dock" after testing the display. This directory also works independently with its own code.py. Both use lib/clipboard.py. Do not overlay both packages.

The table below assumes OPENFACT_CARRIER = "breadboard". For the optional WuKong trial, move Chain J1 RX to GP0 (1) and TX to GP1 (2), then set OPENFACT_CARRIER = "wukong". Its onboard buzzer occupies GP9. [Verify the carrier power path first](https://github.com/smart-fact/openfact-core/tree/main/hardware).

## Shared display

This standalone build includes the drivers from [OpenFACT Core at 7832c08](https://github.com/smart-fact/openfact-core/tree/7832c0874068c5a31a3f419480da486982988364/display). Edit the shared drivers in Core first. Use its check-copy.py to compare both copies. The renderer and job handling live here. [Try the visual simulation](https://openfact.co.uk/displays/).

## Fit and wire with USB disconnected

Use a Pico 2 W with headers on a breadboard. Use one USB source, common ground and separate VBUS and 3V3 rails. Confirm the connector labels and orientation before powering up. Never connect 5 V to GPIO. Two A096 male-ended leads connect the hub and matrix separately. Three ordinary straight Grove leads connect the readers. The supplied eight-wire Waveshare cable needs eight male jumper ends at the breadboard.

| Module | Connection to Pico 2 W (physical pin in brackets) |
| --- | --- |
| U040-B-V21 PaHub Port A, default 0x70 | 5 V to VBUS (40), GND, SDA GP16 (21), SCL GP17 (22) |
| U031-B RFID2 ×3, 0x28 | Front to back on PaHub CH0, CH1 and CH2 |
| U218 Chain RGB input J1 | VCC to VBUS (40), GND, IO1 / U1_RX to GP8 TX (11), IO2 / U1_TX to GP9 RX (12). Leave OUT empty. |
| WAV-12956 monochrome, 4-wire SPI | VCC to 3V3 OUT (36), GND, CLK GP2 (4), DIN GP3 (5), DC GP4 (6), CS GP5 (7), RST GP6 (9), BUSY GP7 (10) |

Pin numbers assume the Pico pinout. Verify the input connector against the U218 schematic. Check the hub's idle SDA/SCL levels are 3.3 V before connecting the Pico. The Chain uses its own 3.3 V UART and 5 V power. Do not substitute the Puzzle, connect the Chain to I2C or use the WuKong's occupied pins. Use an adequately rated USB source and verify total draw with Wi-Fi and display active. 15% matrix brightness is a starting point. Stop on heating, resets or rail sag.

## Install

1. Back up any existing CIRCUITPY files. Install the matching stable Pico 2 W UF2 from https://circuitpython.org/board/raspberry_pi_pico2_w/ using BOOTSEL if necessary. A Pico WH needs the Pico W build. The test interpreter used 11.0.1.
2. Verify that the display has the monochrome 2.9-inch V2-compatible controller. This code loads V2 waveforms. Do not use it with a colour or unverified panel. Leave the panel disconnected if uncertain.
3. Copy the **contents** of pico/ to CIRCUITPY, with code.py last. Merge settings.toml if you have existing settings. No library bundle or host scripts are needed on the Pico. No Wi-Fi credentials are required by default.
4. Open USB serial at 115200. Expect a Chain acknowledgement with frame verification and three EMPTY bays. The green corner pixel may only flash briefly. If the matrix is missing, the code retries. If BUSY fails, the panel is disabled until reset. FAULT means check that bay's reader, cable and hub.
5. Test one 13.56 MHz ISO 14443-A tag per bay. Note the uppercase serial UID and edit lib/jobs.py to replace a sample ID. Test the held job 14283 first. An unknown tag shows UNPAIRED. Remove the tag for over 1.2 seconds, then move it to another bay. Verify its job follows it. Duplicate IDs should show CHECK. Test three loaded clipboards, including adjacent slots, before fixing reader positions. One tag per RF field is assumed. Overlapping tags cannot always be distinguished.
6. Check all three matrix lanes match the screen and that the brief symbol and job detail revert to the overview. Local lookups deliberately animate for 0.65 s. The last completed result gets focus for about six seconds after display update. Faults and duplicate reads take priority. Matrix settings are volatile. The e-paper can retain a stale image with power removed. Verify ghosting, orientation and timing with the real panel before extended use.

## Optional network tests

Use synthetic or disposable test IDs on a private isolated network only. Both UDP protocols are unauthenticated and reveal tag identifiers. Copy your sample mappings to both ends.

* For real lookups, run `python3 server.py 192.168.1.20` on a desktop, substituting its LAN IPv4. Enable the Wi-Fi entries and DOCK_SERVER in settings.toml using the same address and reboot. This companion demo listens on UDP 47833. The dock asks again ten seconds after a reply. A three-second timeout withdraws READY and shows OFFLINE. A known HOLD stays red for the same uninterrupted reading until a new response. E-paper can lag or retain an old picture without power. These sample responses are never authority to start work. No local READY fallback is used when the server is configured.
* Independently enable D1_RECEIVER and Wi-Fi to send existing OpenFACT D1 reports every half second to a Pi host on UDP 47832. The existing host applies its own dock.h rules. D1 is unidirectional and does not answer the new demo lookup protocol.
* Keep credentials off Git and do not distribute your configured settings file.

## Verification

See results.txt. CircuitPython Unix tests inject simulated I2C, UART, pins and SPI. The entry point test advances a simulated clock. Desktop tests compare the vendor SPI stream, compile the upstream UART encoder and exercise UDP on loopback. No physical reader, radio, panel, Pico or power test was performed. The busy loop services the readers and LEDs, although individual peripheral operations can still block briefly. Full refresh on wake and after four partial updates. Panel sleeps after 25 idle seconds. Bench-test update frequency and ghosting before continuous deployment.

Run from this directory, substituting your CircuitPython Unix executable and checkout path.

    circuitpython-unix run.py
    circuitpython-unix boot_test.py
    python3 reference.py
    python3 chain_reference.py /path/to/M5Chain
    python3 network_test.py

## References

* https://github.com/m5stack/M5Chain/tree/43d439deac4a39a773511c219c467939918403e4
* https://github.com/m5stack/M5Chain-Series-Internal-FW/tree/421e922663bb4d3aad535cf8f24bd4e009fa608c/Chain-RGB
* https://docs.m5stack.com/en/chain/Chain_RGB
* https://m5stack-doc.oss-cn-shenzhen.aliyuncs.com/1252/SCH_Chain_RGB_2026_04_02_10_35_51.pdf
* https://docs.m5stack.com/en/unit/Unit_RFID2
* https://github.com/m5stack/M5Unit-RFID
* https://github.com/waveshareteam/e-Paper/blob/master/RaspberryPi_JetsonNano/python/lib/waveshare_epd/epd2in9_V2.py
* https://www.waveshare.com/wiki/2.9inch_e-Paper_Module_Manual

Waveshare's licence accompanies its driver and adaptation. M5Chain licence included.
