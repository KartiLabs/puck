# Board layout and the decisions behind it

*2026-12-22. Placed and routed around the MDBT42Q-512KV2 module. Not ordered: see [Before ordering](#before-ordering).*

| Front | Back |
|---|---|
| ![Front](img/board-top.png) | ![Back](img/board-bottom.png) |
| ![Front copper](img/copper-front.png) | ![Back copper, seen through the board from the front](img/copper-back.png) |

The strip on the right is the breakaway frame that protects the sensor neck. It is cut off before the board goes in
the case. KiCad has no 3D model for the sensor (U2) or the module (U1), so only their pads show.

## Decisions
| Decision | Choice | Why |
|---|---|---|
| Layers | 2, 1.6 mm | The radio and its matching are inside the module, and the only switching loop, the module's DC-DC, is three parts beside its pins. The fastest net on the board is the debug clock. The house default is 4 layers with a radio; the exception holds only if the ground rule below does |
| Size | 34 mm round, flat at the antenna | Smallest that fits the back with routing room (S7) |
| Parts on both sides | Yes | The cell, header and switch need the back, the module and the light need the front. Boards are hand-assembled, so a second side costs no setup fee |
| Ground | Back layer solid, front poured. The cell's − contact is part of it | Route on the front. Any back track stays short and never cuts the ground under the module |
| Antenna | No metal in the 3.8 mm strip, full width, both layers | Raytac MDBT42Q spec Ver. I §2.3 |
| Neck | Four 0.127 mm tracks. Pour stops at x = 15.5, 1.4 mm short of the neck | Keeps heat flow at 1.08 mW/K (H-5: ≤ 1.2) |
| Impedance or length matching | None | No RF or USB nets leave the module |

## Where things are, and why
- **Power** runs right to left along the top: Q1 (reverse protection), JR1 (current-measuring link), C1, then the module.
- **C4** sits 0.9 mm from the module's VDD pin, with C2 behind it at 2.0 mm. **C7** is 1.25 mm from the sensor's.
- **The DC-DC parts** (L2, L3, C8) stand in a row right below module pins 9 and 10, so the switching loop stays small.
- **The crystal** is 0.65 mm from its two pins, with C5 and C6 at its ends.
- **Both LEDs** are inside the light well, their resistors outside it.
- **The debug header** lies along x, so the ribbon plug clears the cell by 2.4 mm ([paper checks](paper-checks.md)).
- **The reset switch is pressed from the side.** Its plunger faces the board edge, so a fingernail or pen reaches it
  with the back off. The KiCad footprint does not say this; Panasonic lists the EVQPU as side push.
- **Test points** are all on the back, away from the cell's exit path. The cell's underside is bare metal at battery −, so
  a bare +BATT or VDD pad there could short as the cell slides past.

## How it is routed
- **Power** is 0.4 mm wide from the cell to JR1 and 0.3 mm after it. VDD goes C1, round the right side, C2, C4, then the module.
- **The back** carries only short hops, the test-pad links and the power links to the clip. Its ground is one
  unbroken piece.
- **Under the module,** 64 % of the back is ground, down from 78 % with the old module: tracks to the four test pads
  run there. The front now has ground under the module too, and at least one side is ground over 81 % of the area.
  My limit for the back was 0.70 and is now 0.60, with a new 0.80 limit for either side. Raytac gives no number.
- **VDD crosses SCL behind R1**, just outside the battery clip. The two cannot pass each other on the front.
- **R1 and R2 swapped places, and C7 turned round,** so the four neck tracks run straight to the sensor without crossing.
- **Every signal has a new module pin** ([pin map](block-diagram.md)).
- **SCL and SDA test pads swapped places with RX and TX.** The bus pads now sit between the module and the neck, so
  I2C is about 40 mm long (it was 58 to 68).
- **Front ground is cut into pieces by tracks.** Each piece over 10 mm² has at least two vias to the back.

## Silkscreen (Ty, 2026-12-22)
- **Brand and board name** on the front: the KartiLabs mark, "KartiLabs" and "Puck rev A".
- **Test points and the switch say what they do:** +BATT, VDD, GND, SCL, SDA, TX, RX and RESET. TX is Puck's output.
  Their designators stay on the Fab layer, for the assembly drawing.
- **Labels are 0.8 mm tall, not the house 1.0 mm.** The stroke stays at 0.15 mm. JLCPCB calls 0.8 mm its high-precision
  minimum, so confirm it when ordering. The exception is in `puck.kicad_dru`.

## The breakaway frame
Two 2.5 mm rails and a tip bar, joined to the board by 0.5 mm holes: four at each rail, three at the tongue's tip.
Solder everything first, then cut with flush cutters at the holes, **tip first**, so the neck never carries the frame.
File the tip smooth: it has 1.1 mm of room in the case.

The neck's fillets are 1.5 mm at the board and 1.0 mm at the tongue. S7b asked for 1.5 at both, but the tongue is only
1 mm wider than the neck on each side. The board end carries the most load.

## Changes to the enclosure
| Change | Why |
|---|---|
| Light well and LEDs moved 1.5 mm towards the sensor, to (7.5, 0) | The well's rim was over the crystal |
| Tongue lengthened from 2.9 to 3.5 mm, towards the board | Room for C7 beside the sensor |
| None for the MDBT42Q | It is 0.5 mm longer and up to 0.14 mm taller. Its gap to the front shell is now 0.36 mm |

## Checks
| Check | MDBT50Q board | MDBT42Q board |
|---|---|---|
| ERC, all severities | 0 | 0 |
| DRC errors, house rules | 0 | 0 |
| DRC warnings | 2 (module outline ink over the edge) | **0** |
| Unrouted connections | 0 | 0 |
| Schematic against board | 0 differences | 0 differences |
| `check_floorplan.py`, placement | 12 of 12 | 16 of 16 |
| `check_routing.py`, the rules below | 19 of 19 | 20 of 20. A board with ground vias removed and a via in a test pad fails 3 of them |
| Track length, all nets the router drew | not recorded | 359 mm |
| Neck heat flow (H-5: ≤ 1.2 mW/K) | 1.08 | 1.08 |
| Real board model in the Fusion enclosure | 0 collisions, cell slides out clear | 0 collisions, cell slides out clear |

The sensor and module are missing from the board model, so the fit check uses simple blocks for them.

## Rules for routing
1. No +BATT, VDD or signal track or via on the back in the cell's exit path (x −7 to 13, y below −3). Only solder mask would
   separate them from the cell.
2. No vias under the sensor, and no parts behind it.
3. Neck: SDA, SCL, VDD and GND only, on the front, at least 0.5 mm from the edges.
4. Stitch the front ground to the back along the board edge, and with at least two vias beside each module ground pad. No exceptions now.

## Before ordering
Order files and settings: [release-rev-a.md](release-rev-a.md).

1. ~~Header drawing.~~ Done: the footprint suits it. It can be 5.13 mm tall, so the cap got a pocket.
2. ~~DC-bias curves of C1 and C2.~~ Done: about 37 µF left at 3 V and 0 °C, 31 µF at the low end of tolerance; 29 needed ([S2](../simulation/s2/results.md)).
3. Buy the module early (MDBT42Q-512KV2): most listings found were out of stock. L2, L3 and C8 are checked; L2 was discontinued and is replaced.
4. Print the board outline and enclosure, and try the fit by hand.
5. Ask the fab about the 0.8 mm labels and the breakaway frame.
6. Do the basement range test at +4 dBm, this module's maximum.
7. Ty passes gate 01.

## Open
- Every module pad reaches past its edge, so an iron works. The footprint leaves off the two unused inner pads (`puck.pretty`), which Raytac allows. The sensor still needs hot air.
- LED brightness through the 0.6 mm wall is still untested.
- Radio range is an estimate until the DK test. A bad result could change the module or antenna position, and so the board.

## Regenerating
Three steps, in `hardware/tools/`: `gen_schematic.py`, then `gen_floorplan.py` and `route.py` with KiCad's Python. Each one
overwrites its file. **Once anyone edits the board by hand in KiCad, stop using them.**
