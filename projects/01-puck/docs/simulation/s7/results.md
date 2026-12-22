# S7 · Part fit for the industrial design: results (2026-12-22)

Run: `python3 fit.py` (standard library, about 13 s). Raw output: [results.txt](results.txt). It packs the
real KiCad courtyards onto a board outline and keeps the antenna strip free of metal (3.8 mm, full width,
every layer: Raytac MDBT50Q spec Ver. K, section 2.3). It is a packing check, not a placement.

## Claim
**A 34 mm round board holds the parts, which gives a 53 × 40 × 12 mm body.** The 30 mm in H-5 was an
assumption, and it is too small once the reset button and debug header share the back with the cell.

| Question | Result |
|---|---|
| Smallest round board: cell only / + reset / + reset and header | 28 / 31 / 32 mm |
| Chosen board | 34 mm, for routing room |
| Cell to antenna strip | 8.0 mm, with the cell 5.6 mm below the board centre |
| Thickness with the header on the front / on the back / left off | 14.1 / 12.1 / 11.7 mm |
| 32 mm wall disc centred on the cell | Hidden behind the drop (1.4 mm inset); shows by 0.7 mm beside the round + lobe |

Body width is the board plus 3 mm a side: 0.5 clearance, 1.5 wall and 1.0 for the seal and joint (estimate).
The sensor sits about 29 mm from the centre because S4's neck is 10 mm long.

## What it means for the design
- **The disc centres on the cell, not on the body.** The battery door then fits inside the disc's ring, as
  E-1 requires. Centring the cell on the body instead needs a 36 mm board and leaves about 3 mm to the
  antenna strip.
- **The header goes on the back**, beside the cell.
- **The reset button is not under the battery door.** For the user, taking the cell out and back in restarts
  the 5 min LED window. The button is for bench work.

## Not covered
- **Loading the cell.** The Keystone 3034 is loaded from one side, so a door barely larger than the cell may
  not be enough. The enclosure concept must show the cell going in.
- The cell's effect on radio range: EVT measurement.
- Routing, and small parts on the front.
- S3, S4 and S6 were run on the 44 mm concept and not rerun. The disc and neck they depend on are unchanged.

## Confidence that the 53 × 40 × 12 mm body holds
70 %. The parts fit with margin, but the cell loading and the seal width are not designed yet.
