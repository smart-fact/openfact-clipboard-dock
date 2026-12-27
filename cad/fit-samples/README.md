# OpenFACT clipboard dock | Fit samples 01

All dimensions in mm. These original parts are mechanical fit samples. No physical fit or electrical test has been performed. The preview shows the rear of both pieces.

Print RFID2-slide and Inky-rear first. Use PLA, 0.4 mm nozzle, 0.2 mm layers, three walls, 100% scale, supplied orientation (flat face down), no supports. Inspect first-layer spread and clear rough edges before inserting hardware. Use a cardboard blank first for the screen.

## RFID 2 U031-B

Keep the factory casing. Outside size 27.9 wide × 49.6 long × 12 deep. The open end is at Y = -24. Slide in the non-connector end first. The face with the red waves points against the 1.2 mm floor. The reader fits between rails 24.7 apart with 8.5 clear depth before the retaining slopes. The opposite end is a stop. Attach a cable after insertion. Keep room for the plug and removal. Tape the opening temporarily if pointing down. Do not rely on the cable to retain the reader. The loose option is 28.3 × 49.6 × 12.2 with 25.1 rail separation and 8.7 depth before the slopes.

For a narrower fold, merge the carrier floor with the dock's wall rather than stacking two walls. Keep the opening accessible. Test all neighbouring tag positions before fixing the design. Use one carrier in each bay in turn, then repeat with three active readers.

## Inky pHAT

The Pi header faces the open rear. Inky-rear is 69.4 × 34.4 × 11 with a 65.8 × 30.8 pocket, 9.4 deep and a 61 × 30.8 window. Inky-tabs adds ears for two 3.5 diameter clearance holes on 78.4 centres, 88.4 overall width. The holes attach the frame to the dock. They do not align with PCB holes. Keep the rear clear for wiring.

Check that the two narrow front ledges bear only on safe board edges and clear the glass and flex. Never force the panel or tighten screws against it. This is an open fit frame, with no back retainer. Use low-tack tape on safe PCB edges for a temporary fit, then design rear supports around the actual board, plug and cable. Avoid loading the display. The nominal module dimensions include the header but exclude mating wires.

## CAD

Import STEP solids for modelling or STL for slicing. To regenerate with different clearances edit mounts.py and run with CadQuery 2.6.1. The script writes beside itself. No vendor meshes are included.

Manufacturer references
- https://shop.pimoroni.com/products/inky-phat
- https://docs.m5stack.com/en/unit/Unit_RFID2
- https://github.com/m5stack/M5_Hardware/tree/master/Products/U031-B_Unit_RFID2/Structures
