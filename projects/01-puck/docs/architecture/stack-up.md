# Board layout and the decisions behind it

*2026-12-22. Placed and routed. Not ordered: see [Before ordering](#before-ordering).*

| Front | Back |
|---|---|
| ![Front](img/board-top.png) | ![Back](img/board-bottom.png) |
| ![Front copper](img/copper-front.png) | ![Back copper, seen through the board from the front](img/copper-back.png) |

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
| Neck | Four 0.127 mm tracks. Pour stops at x = 15.5, 1.4 mm short of the neck | Keeps heat flow at 1.08 mW/K (H-5: ≤ 1.2) |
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

## How it is routed
- **Power** is 0.4 mm wide from the cell to JR1 and 0.3 mm after it. VDD goes C1, C2, C4, then the module.
- **The back** carries only short hops, the test-pad links and two power links at the right edge. Its ground is one
  unbroken piece, and 78 % of the area under the module is ground copper.
- **VDD crosses SCL behind R1**, just outside the battery clip. The two cannot pass each other on the front.
- **R1 and R2 swapped places, and C7 turned round,** so the four neck tracks run straight to the sensor without crossing.
- **Three module pins moved:** LED_TX to 26, LED_FAULT to 24, UART_TX to 44 ([pin map](block-diagram.md)).
- **I2C is 58 to 68 mm long** because it visits the test pads. That is short for 100 or 400 kHz with 10 kΩ pull-ups.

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
| Check | Floorplan | Routed |
|---|---|---|
| ERC, all severities | 0 | 0 |
| DRC errors, house rules | 0 | 0 |
| Unrouted connections | 60 | **0** |
| DRC warnings (the module's outline ink runs off the edge, by design) | 2 | 2 |
| Schematic against board | 0 differences | 0 differences |
| `check_floorplan.py`, placement | 12 of 12 | 12 of 12 |
| `check_routing.py`, the rules below | none yet | 19 of 19. A board with six planted faults fails 10 of them |
| Neck heat flow (H-5: ≤ 1.2 mW/K) | 1.06 estimated | 1.08 from the real track widths |
| Real board model in the Fusion enclosure | 0 collisions, cell slides out clear | Not rerun: no part outline moved |

The sensor is missing from the board model, so the fit check uses a simple block for it.

## Rules for routing
1. No +BATT, VDD or signal track or via on the back in the cell's exit path (x −7 to 13, y below −3). Only solder mask would
   separate them from the cell.
2. No vias under the sensor, and no parts behind it.
3. Neck: SDA, SCL, VDD and GND only, on the front, at least 0.5 mm from the edges.
4. Stitch the front ground to the back along the board edge, and with at least two vias beside each module ground pad group. **Exception:** pad 55 has
   one. Tracks run beside it and the antenna strip is behind it.

## Before ordering
1. Compare the Harwin M50-3600542 drawing (height and pads) with the KiCad footprint.
2. Check C1's DC-bias curve: at least 23 µF left in total at 3 V.
3. Confirm module stock. The MDBT50Q-1MV2 looked thin.
4. Print the board outline and enclosure, and try the fit by hand.
5. Ask the fab about the 0.8 mm labels and the breakaway frame.
6. Ty passes gate 01.

## Open
- The module's inner pads can only be soldered with hot air or a hot plate. Do the front first, then the back with an iron.
- LED brightness through the 0.6 mm wall is still untested.
- Radio range is an estimate until the DK test. A bad result could change the module or antenna position, and so the board.

## Regenerating
Three steps, in `hardware/tools/`: `gen_schematic.py`, then `gen_floorplan.py` and `route.py` with KiCad's Python. Each one
overwrites its file. **Once anyone edits the board by hand in KiCad, stop using them.**
