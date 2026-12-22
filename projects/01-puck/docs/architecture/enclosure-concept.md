# Enclosure concept

*2026-12-22. Drafted for Ty's review. Concept model, not yet printed.*

Three printed parts, two screws, one foam gasket. It holds the signed-off look: the drop, 53 × 40 × 12 mm, Mist,
floating wall disc, hidden glow.

| Front | Back, on its disc |
|---|---|
| ![Front](../../mechanical/export/img/front.png) | ![Back](../../mechanical/export/img/back.png) |
| **Cap off, cell and clip visible** | **Inside of the back cap** |
| ![Open](../../mechanical/export/img/open.png) | ![Cap](../../mechanical/export/img/cap.png) |

## Changing the battery
1. Twist the body off the wall disc.
2. Undo two M2.5 screws at the sensor end.
3. Tilt the back cap off. It hooks in at the round end.
4. Slide the cell out sideways and slide the new one in, + side facing you.

**This replaces the coin-slot door (E-3).** The Keystone 3034 clip loads from the side, so the cell needs about
20 mm of free space beside it. A round door over the cell can't give that. Every top-loading holder in KiCad's
library is 32 to 34 mm long and most are about 5 mm tall, which doesn't fit a 34 mm board that also carries the header and reset
switch. The whole back coming off also exposes the header and the reset switch with no extra openings.

The cost: two small screws and a screwdriver at each battery change, about every 2 years (S1 typical).

## The stack (12 mm body + 5 mm air gap)
| From the back | mm |
|---|---|
| Wall disc and air gap | 5.0 |
| Cap wall | 1.5 |
| Space behind the board: clip 4.0, header 4.5 | 4.84 |
| Board | 1.6 |
| Module 2.06, clearance 0.5 | 2.56 |
| Front wall (0.6 over the status light) | 1.5 |

## Joints
| Joint | How |
|---|---|
| Body to disc | 3-lug bayonet, 0.45 mm clearance a side (S6), about a 45° turn, detent arm 1.0 mm thick |
| Cap to shell | Hook at the antenna end, two M2.5 × 8 countersunk screws into heat-set inserts. No metal near the antenna |
| Weather seal | 1.5 mm closed-cell foam, squeezed to 1.0 mm (33 %, S6 asks for 20 to 50 %) |
| Sensor pocket | Partition with foam above and below the neck. Nothing hard touches the neck or tongue (S7b) |
| Board | Four pairs of posts, 0.2 mm loose, 0.4 mm side play |

## Checks
`check_enclosure.py` tests the solids directly, not through Fusion's interference dialog. Results:
[fit-check.json](../../mechanical/export/fit-check.json).

| Check | Result |
|---|---|
| Overlaps between parts | None, except the clip's springs in the cell. Expected: the library models them unpressed |
| Cell slides out sideways | Clear of shell, board, header and switch |
| Cap tilts out on its hook | Clear to 12° |
| Bayonet | Goes on 60° off, turns home, holds when pulled |
| Outline | Nothing crosses the signed-off drop |
| Tightest gaps | Header to cap 0.37 mm, module to shell 0.5 mm, switch to cap 0.56 mm |

It caught six faults on the way: the switch under the clip's folded corner, a post on the clip's tab, a straight
hook in a curved wall, the partition poking through the side wall, 0.1 mm at the tongue's corners, and 0.23 mm
between the board and the hook. The fourth showed only in a render, so it now has its own check.

## What the board layout must follow
Origin at the centre of the 34 mm board, x towards the sensor, seen from the front.

| Item | Position (mm) |
|---|---|
| Module, front side | antenna edge on the flat at x = −16.17 |
| Coin cell and clip, back side | centre (3, −3), open side towards −y |
| Debug header J1, back side | centre (0, 11.5) |
| Reset SW1, back side | centre (−8.4, 7.9), long side along x |
| Status LED, front side | (6, 0), under the light well |
| Neck and tongue | 3 mm wide; tongue 5 × 2.9 mm, ends at x = 29.4; sensor at (27.95, 0) |
| Support posts, keep clear 1.5 mm radius both sides | radius 16.2 at 50°, 130°, 230°, 300° |

These replace the positions in S7. **The cell is now 5.4 mm from the antenna strip instead of 8.0, and the clip's
tabs 3.7 mm.** That still meets Raytac's keep-out, but metal this close can cost range, so the range check matters more.

## Open
- **Range** with the cell at 5.4 mm: unknown until measured on a real board. The DK check covers the basement, not this antenna.
- **Header clearance 0.37 mm** is about one print tolerance. Leave J1 off sealed units, or use pads.
- Seal around the two screws: they sit on the partition, so they need foam or a washer.
- Membrane: needs a flat glue ring inside the front vents, and there is a second vent at the tip.
- Detent ramps (S6: 30° and 45°) are not modelled; the bump is round for now.
- Wall tabs went from 1.5 to 1.2 mm to fit the clearance. Scaling S6's stress gives about 14 MPa against 40.
- S3, S4 and S6 have not been rerun on this geometry. Mold draft and drawings come at EVT.

## Confidence
**60 %** that the first print fits together without a change to a part. The solids fit, but nothing is printed, the
clip is a library model, and the foam and the hook are the least certain parts.

## Rebuild
Run `build_enclosure.py`, `check_enclosure.py`, then `render_export.py` in `mechanical/tools/` through the KartiFusion
bridge (about 8 s). Exports are in `mechanical/export/`: assembly STEP, Fusion archive, and a 3MF per printed part.
