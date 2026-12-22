# Puck rev A: what to order, print and build

*2026-12-22. Files are ready, and **Ty decided to order the boards** without waiting for the range test or the printed fit check.*

| For | File |
|---|---|
| **Board maker** | [puck-rev-a-gerbers.zip](../../hardware/fab/puck-rev-a-gerbers.zip): upload this one file |
| Board maker, if asked | [drill maps](../../hardware/fab/), [netlist](../../hardware/fab/puck-rev-a-netlist.ipc) for the electrical test |
| **Your bench** | [assembly drawing](../../hardware/assembly/puck-rev-a-assembly-drawing.pdf): front, back and parts table |
| An assembly house, if ever used | [board BOM](../../hardware/assembly/puck-rev-a-board-bom.csv), [positions](../../hardware/assembly/puck-rev-a-positions.csv) |
| **3D printer** | [STL files](../../mechanical/export/stl/), or the 3MF files beside them |
| CAD or a machine shop | STEP per part: [front shell](../../mechanical/export/front_shell.step), [back cap](../../mechanical/export/back_cap.step), [wall disc](../../mechanical/export/wall_disc.step); [whole assembly](../../mechanical/export/puck-enclosure-concept.step); [board](../../hardware/assembly/puck-rev-a-board.step) |
| Foam and membrane | [cutting templates](../../mechanical/export/cutting-templates.pdf), real size |
| **Shopping** | [full BOM](../../bom/README.md), also as a [spreadsheet](../../bom/puck-rev-a-bom.csv) |

## Order in this sequence
1. **Now:** print one front shell, back cap, wall disc and `board_dummy`. Buy the inserts and screws. Check the fit by hand.
2. **Now too (Ty, 2026-12-22):** order the module first, since stock is thin, then the boards and the rest.
3. **When the DK arrives:** basement range test at +4 dBm. If it is marginal, the answer is a gateway near the basement, not a new board.

**The risk taken:** the case can still change while parts ship, but the board outline, the neck and the part positions cannot.

## Board order settings
| Setting | Value |
|---|---|
| Layers, thickness | 2 layers, FR-4, 1.6 mm |
| Size | 50.2 × 34.1 mm, breakaway frame included |
| Copper | 1 oz (35 µm) both sides |
| Finish | **ENIG (gold).** The coin cell presses straight onto a bare pad on the back; gold stays flat and doesn't tarnish. Our choice, not read from a Keystone drawing |
| Solder mask, print | Green, white |
| Smallest track and gap | 0.127 mm (5 mil) |
| Smallest hole | 0.3 mm in a 0.6 mm pad |
| Impedance control, via filling | None |
| Quantity | 5 |

**Note to paste into the order:**
> One design, not a panel. The outline has two inner slots and 11 unplated 0.5 mm breakaway holes beside a frame that we remove
> ourselves. Please keep the frame and the holes. Silkscreen text is 0.8 mm tall with a 0.15 mm stroke; please confirm you can print it.

Check the maker's preview before paying: two inner slots, 11 breakaway holes, two 0.75 mm switch holes, and no copper on the
flat (antenna) side of the round part.

## Printing
| Part | How it lies | Supports |
|---|---|---|
| Front shell | Outside face down | None expected; check the vent slots |
| Back cap | As in the file, lugs down | Yes, under the outside face, which sits 3 mm up on the lugs |
| Wall disc | Flat side down | Check the three thin tabs near the top |

PETG, because S6 used its strength. 0.4 mm nozzle, 0.2 mm layers or finer: my starting point, not tested. Plastic is about 12 g per Puck
before supports. The STLs are already turned to lie this way.

## Assembly
1. **Front, hot air:** paste, then U2 (sensor), Y1, Q1, LEDs and the small parts. Follow the pin 1 and K marks on the drawing.
2. **Front, iron and flux:** the module, U1. Tack two corners, check the alignment, then run each side.
3. **Back, iron:** clip BT1, switch SW1, header J1. **Measure J1 first:** over 4.9 mm from feet to pin tips, stop.
4. **No washing.** It harms the sensor.
5. **Cut the frame off with flush cutters, tip first.** File the tip smooth.
6. **Before fitting a cell:** check for a short between +BATT and GND, then between VDD and GND.
7. **Case:** press the inserts in flush with the iron. Glue the membrane over the vents and the foam on the cap and shell.
8. Program it with the cap off, fit the cell + side facing you, hook the cap on, then two screws.

## What was checked
| Check | Result |
|---|---|
| ERC, DRC, unrouted, schematic against board | 0, 0, 0, 0. The export script stops if any is not zero |
| Gerber set | 9 layers, one of each; no draft text |
| Drill files | 81 plated holes = 81 vias; 11 breakaway and 2 switch holes |
| Parts | All 23 are in the BOM, the position file and the copper |
| Printed parts | Closed meshes, volumes within 0.1 % of the CAD solids |
| Case fit with the foam and new insert holes | No new collisions; every gap as before |

**Not checked:** the Gerbers have not been opened in a second viewer, no board maker has reviewed them, and nothing has been printed.
Position-file angles follow KiCad; an assembly house may need some turned.

## Found while preparing this
- **Insert holes were 3.6 mm: too tight.** M2.5 inserts need 3.7 mm (4.0 mm wide type) or 4.0 mm (4.6 mm wide type:
  [SPIROL 19](https://shop.spirol.com/item/series-19-20-short-heat-ultrasonic-insert-metric/series-19-short-heat-ultrasonic-insert-metric/151054),
  [PEM IUTB](https://www.pemnet.com/products/product-finder/iutb-m2-5/)). Now 3.7 mm. The 6 mm boss suits the narrow type, whose minimum is 5.5 mm
  ([chart](https://www.albanycountyfasteners.com/media/64/3d/5a/1764619189/heat-set-insert-specs.pdf)).
- **The board file still said "floorplan, not routed"** in its title block, and that text goes into the Gerbers. Fixed.
- **The foam had never been drawn.** It is now in the model. Beside each screw boss the ring narrows to about 0.7 mm: the weakest spot in the seal.
- **Foam sheet varies more than S6 assumed:** 1.6 ± 0.5 mm ([Rogers](https://www.stockwell.com/data-sheets/ht-800.pdf)). At 1.0 mm squeezed, 1.25 to 2.0 mm
  stays inside S6's 20 to 50 %, so measure the sheet.

## Rebuilding the files
`python3 hardware/tools/export_fab.py`, then `python3 bom/make_bom.py`. For the case: the Fusion steps in
[enclosure-concept.md](enclosure-concept.md), then `python3 mechanical/tools/print_files.py`.

Injection-mold draft and dimensioned drawings are EVT work and not in this package.
