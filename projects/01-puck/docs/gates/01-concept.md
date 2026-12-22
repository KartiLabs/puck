# Gate 01 · Concept

*Can it be built?* Status: **open**. Ty passes this gate.

- [ ] PRD: `docs/requirements/PRD.md` (drafted; limits marked † await Ty)
- [x] Block diagram: `docs/architecture/block-diagram.md` (2026-12-21)
- [ ] Key parts with alternates: `docs/architecture/parts.md` (sensor and module drafted; holder, bulk capacitor and reverse protection wait on S2)
- [ ] Simulations S1–S4 and S6 run, with confidence before and after: `docs/simulation/`
  - [x] S1 battery life (2026-12-21: rerun 2026-12-22 for the nRF52832: typ 2.3 y, worst 1.07 y with the heater capped; confidence 55 → 70 %, [results](../simulation/s1/results.md)): ≥ 1 year on a CR2032 at 0 °C, including LED and heater duty; −21 °C case for the outdoor variant
  - [x] S2 supply droop (2026-12-21: rerun 2026-12-22 for the nRF52832: passes with 47 µF and rules P-7/P-8/P-9; no Schottky; confidence 50 → 70 %, [results](../simulation/s2/results.md)): above brown-out during radio and heater pulses, worn cell, 0 °C and −21 °C
  - [x] S3 measurement error budget (2026-12-21: passes on standoff mounts; pipe mounts need SHT45; flat back fails; confidence 50 → 65 %, [results](../simulation/s3/results.md))
  - [x] S4 thermal response and self-heating (2026-12-21: self-heat ≤ 0.003 °C; response 2.7 min typ / 24 min worst with a sensor pocket and thin neck, [results](../simulation/s4/results.md))
  - [x] S6 enclosure mechanics (2026-12-21: detent 8 × 1.0 mm arm at 1.41 % strain; bayonet clearance 0.45 mm; foam gasket on prints; screw hole; confidence 50 → 70 %, [results](../simulation/s6/results.md))
- [x] Schematic, rev C (`lint_schematic` 0): ERC clean (or each item explained), `lint_schematic` all zero, every capacitor rated with margin
  - 2026-12-21, rev A: ERC 0 (proven to fire). Lint: overlap 9 and signal_flow 2, all false positives (see the scorecard); every other check 0. With the fixed lint in KartiLabs/scott#6 every check reads 0 (rerun 2026-12-21). Ticked 2026-12-22: scott#6 is merged
  - 2026-12-21, rev B: BT1 drawn as the Keystone 3034 retainer (project symbol `Puck:CoinCell_Holder`), crystal block retitled, notes 2 and 9 added. ERC 0; lint (scott#6) 0 on every check; netlist unchanged from rev A
- [ ] Schematic graded: agent scorecard (FN, RD, with confidence) in `records/`, then Ty's blind grade
  - Agent: `records/schematic-rev-a-agent.yml` (FN 3, RD 4). Ty: `records/schematic-rev-a-ty.yml` (FN 2, RD 4.5), both within one point; FN bias +1 (agent too kind), lessons L-007 and L-008. Not fully blind. Rev B fixes both (2026-12-21); Ty to look again
- [x] Hand-assembly check: every part placeable with hot air or an iron, passives 0603 (2026-12-22, [paper checks](../architecture/paper-checks.md))
- [ ] BOM line count and part availability. Cost is private (Karti Ops); none here
  - 2026-12-22: 16 lines plus the cell, every line has a part number. With the MDBT42Q: 19 lines plus the cell. Confirm stock before ticking
- [x] Industrial design concept: `docs/architecture/id-concept.html` (drafted 2026-12-21; second version 2026-12-22: three shapes at real size, drop recommended). **Ty signed off the appearance** (2026-12-22): drop, 53 × 40 × 12 mm, Mist, floating wall disc, hidden glow
- [ ] Enclosure concept: `docs/architecture/enclosure-concept.md` (drafted 2026-12-22 with a Fusion model, exports and fit check; Ty accepted the back cap 2026-12-22, and the board floorplan fits it. Tick when Ty has looked at both)
- [ ] Radio range check: the nRF52840 DK advertising from the basement at +4 dBm (the new module's maximum), RSSI logged on a phone (Ty orders the DK). Estimate: likely through a wood floor, doubtful through concrete ([paper checks](../architecture/paper-checks.md))
- [ ] Release package, asked for by Ty (2026-12-22): [what to order, print and build](../architecture/release-rev-a.md)
  - [x] Board fab files: Gerbers, drills, netlist (2026-12-22: ERC 0, DRC 0, 0 unrouted; file checks pass)
  - [x] Board assembly files: drawing, board BOM, positions, STEP
  - [x] Mechanical files: STEP and STL per printed part, assembly STEP, cutting templates
  - [x] Full hardware BOM: 19 board lines and 22 others, with quantities for 5 ([list](../../bom/README.md))
  - [x] Work instructions and a dimensions and weight sheet (2026-12-22, asked for by Ty): `docs/build/`. Not tried on a real build
  - [ ] One printed set checked by hand with `board_dummy`
  - [x] Vent membrane and tape: Pall Emflon PTF045LH0P with 3M 468MP (Ty, 2026-12-22). Grip is untested
  - [ ] Stock checked on the lines marked so in the BOM

## Changes
- 2026-12-22: Repo renamed from scott-training to **puck** (Ty). Work instructions and dimensions sheet added. Worked-out weight is about 20 g in the hand; S6 used 17 g, which leaves the wall pad at about 7× instead of 8×.
- 2026-12-22: **Ty is ordering the rev A boards** before the range test and the printed fit check: "we can always build a gateway for the sensor if it isn't strong connectivity - and additionally we can iterate on the fit up while we wait for the parts". Both checks stay open above; neither holds the order now. The gate itself is still open.
- 2026-12-22: Release package made at Ty's request. Insert holes in the case 3.6 → 3.7 mm, to suit real M2.5 inserts. Foam gasket drawn. Board title block no longer says "not routed"; ENIG finish set. Copper, parts and nets unchanged.
- 2026-12-22: **Module changed to the MDBT42Q-512KV2 (nRF52832)** at Ty's request, so it can be soldered with an iron ([why](../architecture/parts.md)). Board redone: DRC 0 errors and 0 warnings (was 2), ERC 0, 0 unrouted. S1, S2, S7 and the enclosure fit rerun: P-2 worst case 1.15 → 1.07 y, new rule P-9 (transmit power), 0.36 mm over the module. R-6 flash limit eased from 1 MB to 512 KB. `lint_schematic` 0.
- 2026-12-22: Part checks before ordering. L2 was a discontinued part: replaced. The debug header can be 5.13 mm tall in a 4.84 mm space: 0.6 mm pocket added to the cap. DC-bias curves of C1 and C2 read: pass (S2). C2, C4, C5, C6 and C7 were being retired by Murata: replaced, same values and sizes.
- 2026-12-22: Board routed at Ty's request, ahead of this gate ([layout](../architecture/stack-up.md)). 60 unrouted → 0, DRC 0 errors, ERC 0. LED and UART TX pins moved. Not ordered; the gate stays open.
- 2026-12-04: gate 00 passed. Concept started: module and sensor research.
- 2026-12-04: PRD drafted. Sensor: SHT41-AD1F (alt HDC3022). Module: MDBT50Q-1MV2 (alt BL54L15). The ST-Link cannot
  recover a protected nRF52, so the probe is a decision for Ty.
- 2026-12-21: Ty chose the nRF52840 DK as the debug probe. It also does the range check and the firmware bring-up.
- 2026-12-21: S1 run. P-2 passes only if the heater is capped at once per 4 h (new P-6). Outdoor needs lithium AA.
- 2026-12-21: S2 run (ngspice). Heater plus radio together fail at 0 °C, so P-7 and P-8 were added. Bulk 47 µF, no Schottky.
- 2026-12-21: S3 and S4 run. The sensor gets its own vented pocket and a thin neck. Mounting is on standoff feet only. SHT45 preferred for pipe mounts.
- 2026-12-21: ID concept sheet drafted: round body with a vented sensor lobe, standoff feet, sealed body, Ember light pipe. Appearance sign-off added to the Concept, EVT and DVT gates (scott#5, karti.co#13).
- 2026-12-21: Ty chose the floating wall disc over feet ("Floating disc"). Still open in the ID concept: silhouette, colourway, status light, size.
- 2026-12-21: S6 run. All five simulations done. Printed O-ring grooves can't hold squeeze, so the prototype uses a foam gasket. Bayonet clearance widened to 0.45 mm.
- 2026-12-21: Schematic rev A generated (`hardware/tools/gen_schematic.py`), with the block diagram. UART pads added for H-3.
- 2026-12-22: [Paper checks](../architecture/paper-checks.md) done. Two faults found and fixed: the debug plug hit the cell, and the usual header is too tall for the case. SDA moved to an edge pad. Part numbers added.
- 2026-12-22: Silkscreen revised after Ty's review: brand and board name on the front, function names on the test points and switch, 0.8 mm labels.
- 2026-12-22: Board floorplan placed in KiCad, not routed ([decisions](../architecture/stack-up.md)). DRC clean apart from unrouted nets; the real board model fits the enclosure. LEDs and light well moved 1.5 mm, tongue 0.6 mm longer. Test points taken off the BOM in the schematic (netlist unchanged).
- 2026-12-22: Ty accepted the two-screw back cap and asked about moisture at the vents. Added a membrane behind the front vents; the tip stays open as a drain, so Puck mounts tip down (E-2). Estimated typical settling 11.7 → 13 min.
- 2026-12-22: Enclosure concept modelled in Fusion. The cell loads sideways, so the whole back cap comes off instead of a coin-slot door. Cell, header and reset switch moved.
- 2026-12-22: **Ty signed off the appearance**: the drop, 53 × 40 × 12 mm, Mist, hidden glow.
- 2026-12-22: Sensor neck checked for shipping and handling after Ty raised it (S7b): 3 mm wide, breakaway rails, soft partition seal. H-5 heat limit moved from 0.5 to 1.2 mW/K.
- 2026-12-22: ID concept, second version. S7 fits the real parts: 34 mm board, 53 × 40 × 12 mm body, wall disc centred on the cell ([results](../simulation/s7/results.md)). New open item for the enclosure concept: how the cell loads into the Keystone 3034.
- 2026-12-21: Schematic rev B after Ty's grade: battery drawn as its holder, no "optional" in block titles (L-007, L-008).
