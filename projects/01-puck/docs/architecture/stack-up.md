# Board floorplan and layout decisions

*2026-12-22. Parts placed, nothing routed. Decisions to settle before routing starts.*

| Front | Back |
|---|---|
| ![Front](img/floorplan-top.png) | ![Back](img/floorplan-bottom.png) |

The strip on the right is the breakaway frame that protects the sensor neck. It is cut off before the board goes in
the case. KiCad has no 3D model for the sensor (U2), so only its pads show.

## Decisions
| Decision | Choice | Why |
|---|---|---|
| Layers | 2, 1.6 mm | The radio and its matching are inside the module, and there is no switching regulator. The fastest net on the board is the debug clock. The house default is 4 layers with a radio; the exception holds only if the ground rule below does |
| Size | 34 mm round, flat at the antenna | Smallest that fits the back with routing room (S7) |
| Parts on both sides | Yes | The cell, header and switch need the back, the module and the light need the front. Boards are hand-assembled, so a second side costs no setup fee |
| Ground | Back layer solid, front poured. The cell's − contact is part of it | Route on the front. Any back track stays short and never cuts the ground under the module |
| Antenna | No metal in the 3.8 mm strip, full width, both layers | Raytac spec Ver. K §2.3 |
| Neck | Four 0.127 mm tracks. Pour stops at x = 15.5, 1.4 mm short of the neck | Keeps heat flow near 1.06 mW/K (H-5: ≤ 1.2) |
| Impedance or length matching | None | No RF or USB nets leave the module |

## Where things are, and why
- **Power** runs right to left along the top: Q1 (reverse protection), JR1 (current-measuring link), C1, then the module.
- **C4** sits 1.3 mm from the module's VDD pin and **C7** 1.0 mm from the sensor's.
- **The crystal** is 1.3 mm from its two pins, with C5 and C6 on either side.
- **Both LEDs** are inside the light well, their resistors outside it.
- **The debug header** lies along x, so the ribbon plug clears the cell by 2.4 mm ([paper checks](paper-checks.md)).
- **The reset switch is pressed from the side.** Its plunger faces the board edge, so a fingernail or pen reaches it
  with the back off. The KiCad footprint does not say this; Panasonic lists the EVQPU as side push.
- **Test points** are all on the back, away from the cell's exit path. The cell's underside is bare metal at battery −, so
  a bare +BATT or VDD pad there could short as the cell slides past.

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

## Checks
| Check | Result |
|---|---|
| DRC, house rules, all severities | 0 errors apart from the 60 unrouted connections. 2 warnings: the module's outline ink runs off the edge, by design |
| Schematic against board | 0 differences |
| `check_floorplan.py` (what DRC can't see) | 12 of 12 pass |
| Real board model in the Fusion enclosure (`check_board.py`) | 0 collisions, cell slides out clear. Proven to fail when the board is shifted 0.6 mm either way |

The sensor is missing from the board model, so the fit check uses a simple block for it.

## Rules for routing
1. No +BATT, VDD or signal track or via on the back in the cell's exit path (x −7 to 13, y below −3). Only solder mask would
   separate them from the cell.
2. No vias under the sensor, and no parts behind it.
3. Neck: SDA, SCL, VDD and GND only, on the front, at least 0.5 mm from the edges.
4. Stitch the front ground to the back along the board edge, and with at least two vias beside each module ground pad group.

## Open
- **Ease of routing is a judgement, not a result.** The two LED tracks and the power feed cross near the module's right side.
- The module's inner pads can only be soldered with hot air or a hot plate. Do the front first, then the back with an iron.
- LED brightness through the 0.6 mm wall is still untested.

## Regenerating
`tools/gen_floorplan.py` writes `puck.kicad_pcb` from the schematic and overwrites it. **Stop using it once routing starts.**
