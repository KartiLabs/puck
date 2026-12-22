# S7 · Part fit for the industrial design: results (2026-12-22)

Run: `python3 fit.py` (standard library, about 13 s). Raw output: [results.txt](results.txt). It packs the
real KiCad courtyards onto a board outline and keeps the antenna strip free of metal (3.8 mm, full width,
every layer: Raytac MDBT42Q spec Ver. I, section 2.3; rerun 2026-12-22 for that module, same 34 mm board). It is a packing check, not a placement.

## Claim
**A 34 mm round board holds the parts, which gives a 53 × 40 × 12 mm body.** The 30 mm in H-5 was an
assumption, and it is too small once the reset button and debug header share the back with the cell.

| Question | Result |
|---|---|
| Smallest round board: cell only / + reset / + reset and header | 28 / 31 / 32 mm |
| Chosen board | 34 mm, for routing room |
| Cell to antenna strip | 8.0 mm, with the cell 5.6 mm below the board centre |
| Thickness with the header on the front / on the back / left off | 14.3 / 12.5 / 11.8 mm (nominal header, no cap pocket) |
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

> **2026-12-22:** the enclosure concept moved the cell, header and reset switch so the cell can slide out sideways.
> Current positions: [enclosure-concept.md](../../architecture/enclosure-concept.md). The 34 mm board is unchanged.

## S7b · The sensor neck in shipping and handling (Ty's question, 2026-12-22)

Run: `python3 neck.py`. Raw output: [neck-results.txt](neck-results.txt). Hand calculation with typical FR4
values (300 MPa) and a factor of 2 for the neck roots.

| Neck, 10 mm long, 1.6 mm board | Push at the tip that breaks it | Stress at 1500 g / 5000 g | Heat flow | Typical settling (M-5: ≤ 15 min) |
|---|---|---|---|---|
| S4 rule: 2 mm, 0.1 mm traces, 0.5 oz copper | 11 N | 43 / 143 MPa | 0.53 mW/K | 3.3 min |
| **Chosen: 3 mm, 0.127 mm traces, 1 oz copper** | **16 N** | **33 / 109 MPa** | **1.08 mW/K** | **11.7 min** |

- **Shipping shock is not the problem.** The tongue weighs a fraction of a gram, so even 5000 g stays well under
  the strength.
- **Hands and assembly are.** 16 N is a firm thumb push (about 1.6 kg). A partition that holds the neck 0.3 mm
  out of line would load it to about 290 MPa all the time, which is at the breaking point.
- **S4's neck rule was not buildable at a standard fab:** 2-layer boards normally finish at 1 oz outer copper.
  Copper carries most of the heat, so going from 2 to 3 mm costs little.
- Wall pull rises from 1.0 to 1.7 %, and pipe pull from 0.5 to 0.9 %. At S3's extremes that adds about
  0.03 °C on a wall and 0.05 °C on a pipe. S3 itself was not rerun.

**Rules for layout and enclosure**
1. 1.6 mm board, neck 3 mm wide, fillets of at least 1.5 mm at both ends, no vias or holes in the neck.
2. **Breakaway rails** each side of the neck, joined to the tongue's tip. They stay on through shipping and
   soldering. Cut them with flush cutters, never snap them, just before the board goes in the case.
3. The partition seals on the neck with soft foam and never clamps it. Nothing hard touches the tongue.

Settling confidence (M-5) drops from 60 to 50 %: the typical case still passes, with less margin.
EVT check: break two spare tongues with a luggage scale, and drop the assembled Puck from 1 m on each face.
