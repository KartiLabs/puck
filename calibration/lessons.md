# Calibration lessons

A lesson stays **open** until its fix line links a commit in scott.

## Round 1 result (2026-12-03): Sage schematics, `RD`

| Example | Agent | Ty | Agent confidence |
|---|---|---|---|
| sage-01 import | 2 | 3 | 50 % |
| sage-02 first redraw | 1 | 1 | 80 % |
| sage-03 first generator | 1 | 2 | 75 % |
| sage-04 blocks (PR #3) | 2 | 3 | 65 % |
| sage-05 Ty's hand pass | 2 | 3 | 50 % |
| sage-06 today | 2 | 2 | 70 % |

- **Agreement within one point: 6/6.** No grade differed by more than one point.
- **Bias −0.67.** The agent graded harsher than Ty on four of six. **Ty prefers it that way**, so harsh
  grading is now house policy (see [rubric/README.md](../rubric/README.md#bias-policy)).
- **Underconfident.** The agent stated 65 % on average and was within one point every time. With six
  items this is not yet significant; it only becomes meaningful at 10 or more.
- **The ranking matched,** with one exception. Ty ranked his hand pass (sage-05) as the best so far.
  The agent graded it level with its neighbours. See L-006.

The grades agreed, but Ty's notes named defects that the agent's evidence never mentioned. Those
defects are the lessons below. A grade can land in the right place for the wrong reasons, and an
agent grading that way will miss the same defect when it is the only one on the sheet.

---

## L-001: Power symbols drawn into wires and boxes

- **Seen in:** sage-04, sage-05 (Ty's notes)
- **What happened:** Power flags and rail symbols point upward into the wires and borders of the
  `PWR_FLAG` strip, and collide with traces there. Ty called it "tough to read".
- **Why the agent missed it:** It counted overlaps as one total, without breaking them down by class, so it never looked at
  the power and flag symbols on their own. `sch_metrics.py` does not measure overlaps at all.
- **The fix in scott:** `karti-schematic` rule 1 under "Rules from calibration round 1"; `lint_schematic` check `overlap`, class border/content (Sage today: 20). [KartiLabs/scott#4](https://github.com/KartiLabs/scott/pull/4) (`e13c95e`)
- **Status:** closed. scott#4 merged as `3078823` (2026-12-03)

## L-002: Polarity must be readable at print size

- **Seen in:** sage-04 ("diode orientation on EPD PMIC" was Ty's worst item), sage-06
- **What happened:** Diodes and LEDs were rotated so that their direction could not be read at a
  glance, and text crossed the LED body (`STATUS` struck through D-symbol on sheet 3).
- **Why the agent missed it:** No rule or metric covers polarity. The agent read diodes only for
  connectivity.
- **The fix in scott:** `karti-schematic` rule 2; checks `polarity` (D5 and the charge LED, drawn right to left) and `overlap`, class symbol/text (56 on Sage today, many caused by KiCad flipping field text on 180-degree symbols). **Ty's "diode orientation on EPD PMIC" note is reproduced** by `overlap` class wire/symbol: the wires enter D1, D2 and LED1 halfway along the body and run over it to the pin, so the direction cannot be read even though the parts point the right way. [KartiLabs/scott#4](https://github.com/KartiLabs/scott/pull/4) (`e13c95e`, `44e278f`)
- **Status:** closed. scott#4 merged as `3078823` (2026-12-03)

## L-003: A part in the wrong block

- **Seen in:** sage-06. Ty's worst item: "R8 ... is on the USB-C circuit block which doesn't make
  sense and is impossible to read how it is connected."
- **What happened:** R8 is the 1 MΩ low side of the battery-sense divider (`VBATT` → `ADC_BATT`),
  but it is drawn inside `USB-C INPUT`. Ty read it as an LED resistor. **That misreading is the
  defect**: a part drawn in the wrong block gets mistaken for something else.
- **Why the agent missed it:** "Parts not inside a titled block" counts parts outside every block.
  A part inside the *wrong* block passes that check.
- **The fix in scott:** `karti-schematic` rule 3; check `wrong_block`. It finds R8 in `USB-C INPUT`, plus LED2 in `USB ESD` and C8 in `BULK DECOUPLING`. [KartiLabs/scott#4](https://github.com/KartiLabs/scott/pull/4) (`e13c95e`)
- **Status:** closed. scott#4 merged as `3078823` (2026-12-03)

## L-004: Rotate a part when it reads better horizontally

- **Seen in:** sage-04: "vertical parts where they can be horizontal and much more readable"
- **What happened:** Series parts in horizontal runs were drawn vertical, which adds elbows and stubs.
- **Why the agent missed it:** `karti-schematic` already says "Parts may be rotated", but nothing
  measures it, so the grade ignored it.
- **The fix in scott:** `karti-schematic` rule 4; check `rotation`. [KartiLabs/scott#4](https://github.com/KartiLabs/scott/pull/4) (`e13c95e`)
- **Status:** closed. scott#4 merged as `3078823` (2026-12-03)

## L-005: Missing ratings count as missing values

- **Seen in:** sage-01: "C2: capacitance and voltage rating, no value"
- **What happened:** A capacitor had no value or voltage rating on the drawing.
- **Why the agent missed it:** The rubric checked "designator or value" only. The house style
  (`C21 / 100V / 100nF`) asks for the rating as well, but nothing measured it.
- **The fix in scott:** `karti-schematic` rule 5; checks `missing_value` (finds C2 and R18 on the import) and `missing_rating` (judged on what is visible, so a rating in a hidden field does not count). [KartiLabs/scott#4](https://github.com/KartiLabs/scott/pull/4) (`e13c95e`)
- **Status:** closed. scott#4 merged as `3078823` (2026-12-03)

## L-006: Organisation is worth more than the overlap count says

- **Seen in:** sage-05. Ty: "Best one so far, parts are organized well and easy to read." Agent: 2,
  level with sage-04 and sage-06.
- **What happened:** The agent read Ty's hand pass as "six borders widened" (which is what the commit
  measured) and gave it no credit. Ty valued what those changes did: R7 and LED31 drawn into the module
  block and wired, and blocks sized to their contents.
- **Why the agent missed it:** The overlap cap (> 5 → 2) dominated, and the agent's judgement inside
  the cap did not separate a well-organised sheet with overlaps from a poorly organised one with
  overlaps.
- **The fix:** none to the cap. Ty endorsed harsh grading. The fix is in how evidence is written:
  within a cap, the agent ranks sheets on organisation and says which one is better and why, even when
  they share a grade. Added to `rubric/schematic.md` grading procedure. *Closed in this repo; no scott
  change needed.*
- **Status:** closed

---

## Puck schematic rev A (2026-12-21): `FN` and `RD`

| Dim | Agent | Ty | Agent confidence |
|---|---|---|---|
| `FN` | 3 | 2 | 55 % |
| `RD` | 4 | 4.5 | 50 % |

Both within one point. `FN` bias **+1**: the first time the agent graded itself kinder than Ty, which
the bias policy treats as a failure. Records: [projects/01-puck/records](../projects/01-puck/records/).

## L-007: Draw the part that goes on the board, not the thing the user inserts

- **Seen in:** Puck schematic rev A. Ty (FN 2): "There is no connector or electrode for the battery
  connection to the board." And: "How will a user use this product? What is field replaceable? How
  will the product be manufactured?"
- **What happened:** BT1 was drawn as `Device:Battery_Cell` with value `CR2032`. Its footprint was the
  Keystone 3034 holder, but nothing on the sheet says so. A reader sees a battery soldered to the
  board; a BOM built from the sheet orders a coin cell and no holder, and the board cannot take a
  battery.
- **Why the agent missed it:** It checked the electrical path (cell → Q1 → VDD) net by net and stopped
  there. It never asked what a person installs, replaces, or assembles. The holder lived only in
  `parts.md`.
- **The fix in scott:** `karti-schematic` rule: a field-replaceable item (cell, fuse, SIM, sensor on a
  cable) is drawn as the board part that receives it (holder, connector, socket), with that part's MPN
  as the value. The item itself goes in the BOM as a non-board line and in a design note. Before
  grading `FN`, walk the product's life: what the user touches, replaces, and what the factory loads.
  Lint candidate: a `Battery*` symbol whose value is a cell type and whose footprint is a holder.
  Rule 7 in [KartiLabs/scott#7](https://github.com/KartiLabs/scott/pull/7) (`2ba9685`). Applied in Puck
  schematic rev B (`Puck:CoinCell_Holder`).
- **Status:** open until scott#7 merges

## L-008: "Optional" belongs in the BOM, not the block title

- **Seen in:** Puck schematic rev A, block `32.768 kHz CRYSTAL (OPTIONAL)`. Ty (RD): leave what is
  left out to the BOM, or put it in a design note.
- **What happened:** Fitting is a build decision and changes between builds. A title that says
  optional is wrong for the build that fits it, and the sheet cannot say which build you are holding.
- **The fix in scott:** `karti-schematic` rule: block titles name the function only. Parts that may
  be left off carry KiCad's DNP attribute (or a `Config` field) so the BOM decides, and the reason
  goes in a design note. Rule 8 in [KartiLabs/scott#7](https://github.com/KartiLabs/scott/pull/7)
  (`2ba9685`). Applied in Puck schematic rev B.
- **Status:** open until scott#7 merges

---

## Puck floorplan (2026-12-22): silkscreen review

Ty: "I love it"; "the layout looks great". No grades given yet, so there is no calibration point.

## L-009: Label a test point or control with what it is, not its designator

- **Seen in:** Puck floorplan. Ty: test points and the switch "should have labels as to what they are rather
  than TPX designators".
- **What happened:** The silkscreen said TP1 to TP8 and SW1. Someone holding a probe would need the schematic
  open to find ground.
- **The fix in scott:** `karti-pcb-dfm` rule: test points, switches and jumpers print their net or function.
  The designator goes on the Fab layer. Check that the label nearest each test point is its own net
  (`check_floorplan.py` does this for Puck).
- **Status:** open, not yet in scott

## L-010: Every board carries its name, revision and brand, and labels are sized to the board

- **Seen in:** Puck floorplan. Ty asked for a board label and a KartiLabs brand label on the same side, and
  smaller designators, to make it "less overwhelming".
- **What happened:** `karti-pcb-dfm` already asks for a board name and revision, and the agent missed it. It
  doesn't mention the brand. The agent used the house 1.0 mm text on a 34 mm board, where it dominated.
- **The fix in scott:** make board name, revision and brand a checked item, not a line in a list. Allow 0.8 mm
  text with a 0.15 mm stroke on small boards, confirmed with the fab.
- **Status:** open, not yet in scott

---

## L-011: Fit-check the mating part, not just the part on the board

- **Seen in:** Puck paper checks, found by the agent before routing.
- **What happened:** The floorplan passed DRC, nine placement checks and a 3D collision check. The debug header's
  ribbon plug still sat over the coin cell, and the header most people would buy was 0.7 mm too tall for the case. The model used KiCad's
  generic header, and no check knew about the plug.
- **The fix in scott:** `karti-pcb-dfm` rule: for each connector, model the plug at its real size, and pick the part number
  before the 3D fit check. A generic library model has nobody's real height.
- **Status:** open, not yet in scott
