# Can a clipboard carry a hold?

Put three clipboards in a rack. One job is waiting for an inspection. Swap the front and rear boards. If the warning stays at the front, the next operator could pick up the wrong job.

The tabletop factory used buttons to report arrivals. This experiment asks a different question. Which tagged job can each reader see right now?

## Move the warning

Open the 3D dock and select **Move held job**. Job 14283 moves to the rear. Look at the number on the front sheet and the last row of the display. The hold belongs to the job record. The tag carries an identifier, so moving it changes the reported location without rewriting the tag.

Choose **Duplicate read**. Two readers now report the same identifier. Both rows show CHECK BOTH. The software cannot tell which reader is right. Clear the duplicate before the next experiment.

Set bay 2 to **Silent** and leave the board where it is. For five seconds the receiver retains the last report. Then the row becomes OFFLINE. Choose **No read** instead and it says NO TAG. The reader is talking again, but it cannot identify the board. There is still a clipboard in the slot.

## Recreate the experiment on Raspberry Pi OS

Use a Linux Raspberry Pi with Python 3 on an isolated test network. Leave any physical readers disconnected for the replay. From the Pi folder run the following commands.

```sh
sudo apt install g++ python3-pil fonts-dejavu-core
g++ -std=c++11 -O2 -shared -fPIC bridge.cpp -o dock.so
python3 test_dock.py
python3 display.py --bays 3
```

Open a second terminal in the same folder and run `python3 replay.py --bays 3`. Watch the first terminal and reopen dock.png after each change. The replay sends example messages only to the same computer. It runs for about 24 seconds. Five seconds after it finishes, all rows should go offline. Stop the receiver with Ctrl+C. Repeat with 5 in both terminals.

The browser simulation is separate. It runs offline and illustrates settled readings. The replay exercises the real receiver, including timeouts and PNG generation. Neither test measures antenna range or e-paper refresh speed.

## Fit one reader per bay

For three bays use three NanoC6 boards, three RFID 2 U031-B readers, three Grove leads, three USB-C power feeds, three compatible NFC-A test tags and three A4 clipboards. Add a Raspberry Pi with storage and its own suitable supply. Start with PNG output. The optional physical example uses a monochrome Waveshare 7.5 inch V2 panel with a separate mount. The narrow front panel in the render is illustrative.

With power off, connect one RFID 2 to each NanoC6 by Grove. Each reader has its own I²C bus. The controllers send their observations to the Pi over the test network. Follow the [reader setup](../README.md) to set unique bay numbers and replace the synthetic identifiers on the host. Never publish credentials or real tag IDs.

Print [14283](14283.svg), [14284](14284.svg) and [14285](14285.svg) at A4 size. Mount each tag in the same lower corner, clear of the clip. The printed barcode helps identify the paperwork visually. This build reads the tag. Place each reader parallel to the tag and use a temporary stop to make positioning repeatable.

## Try to fool it

Start at 80 mm between reader centres. Put one board into each slot in turn with all readers powered. Fill the rack and move the middle board to each end. Repeat at 65 mm and 50 mm only if the boards remain accessible and the reads are reliable. The illustrated stepped stand uses 65 mm pitch and a 51 mm rise per step. The three boards are identical in size.

A duplicate is easy to spot. A single confident report from the wrong bay is much harder. Watch the actual board and record the reported location independently. Stop at the first wrong assignment. Try thicker paperwork, repeat 20 insertions per bay and leave the loaded rack for 30 minutes. Use the [bench record](record.html). Add two more bays only after the three-bay trial passes, then repeat the checks.

A retained e-paper warning can survive a power cut. Make a known change and check that the display follows before trusting it. This bench experiment cannot authorise a job, infer completion or control machinery.
