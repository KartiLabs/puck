# Puck rev A: everything to buy or make

*Made by `make_bom.py`; don't edit by hand. Quantities are for 5 Pucks with spares. As a spreadsheet: [puck-rev-a-bom.csv](puck-rev-a-bom.csv).*

Part status comes from web searches on 2026-12-22, not live quotes. No prices: this repo is public.

## On the board

| Ref | What | Per Puck | Buy | Maker | Part number | Status | Notes |
|---|---|---|---|---|---|---|---|
| BT1 | Coin-cell clip, for CR2032 | 1 | 7 | Keystone | 3034 | Stock not checked |  |
| C1 | Capacitor, 47µF, 10V X5R, 1206 | 1 | 10 | Murata | GRM31CR61A476KE15L | In production, stock not checked |  |
| C2 | Capacitor, 10µF, 16V X5R, 0805 | 1 | 10 | Murata | GRM21BR61C106KE15L | In production |  |
| C4,C7 | Capacitor, 100nF, 50V X7R, 0603 | 2 | 20 | Murata | GCM188R71H104KA57D | In production |  |
| C5,C6 | Capacitor, 12pF, 50V C0G, 0603 | 2 | 20 | KEMET | C0603C120J5GACTU | Listed in stock |  |
| C8 | Capacitor, 1µF, 16V X5R, 0603 | 1 | 10 | Murata | GRM188R61C105KA12D | In production |  |
| D1 | LED, Amber, 1 mA, 0603 | 1 | 10 | Vishay | TLMO1000-GS15 | Stock not checked |  |
| D2 | LED, Red, 1 mA, 0603 | 1 | 10 | Vishay | TLMS1000-GS15 | Stock not checked |  |
| J1 | Debug header, 2 x 5, 1.27 mm | 1 | 7 | Harwin | M50-3600542 | Stock not checked | Measure it before soldering: over 4.9 mm from feet to pin tips, stop |
| JR1 | Resistor (current-measuring link), 0R, 0603 | 1 | 10 | Yageo | RC0603JR-070RL | Common part, stock not checked |  |
| L2 | Inductor, 10µH, 100 mA, 0603 | 1 | 10 | Murata | LQM18DN100M70L | In production |  |
| L3 | Inductor, 15nH, RF, 0603 | 1 | 10 | Murata | LQG18HN15NJ00D | In production |  |
| Q1 | P-channel MOSFET, DMG2301L, 20V P-ch, SOT-23 | 1 | 7 | Diodes Inc. | DMG2301L-7 | Listed in stock |  |
| R1,R2 | Resistor, 10k, 0603 | 2 | 20 | Yageo | RC0603FR-0710KL | Common part, stock not checked |  |
| R3,R4 | Resistor, 1k, 0603 | 2 | 20 | Yageo | RC0603FR-071KL | Common part, stock not checked |  |
| SW1 | Reset switch | 1 | 7 | Panasonic | EVQPUL02K | Stock not checked |  |
| U1 | BLE module, MDBT42Q-512KV2, nRF52832, 512 KB | 1 | 6 | Raytac | MDBT42Q-512KV2 | Order first. Stock is thin | One seller about two weeks out, others had none |
| U2 | Temperature and humidity sensor, SHT45-AD1F, I2C 0x44 | 1 | 7 | Sensirion | SHT45-AD1F-R2 | Listed in stock | Hot air only. Keep dry until use |
| Y1 | Crystal, 32.768kHz, CL 9 pF, 3.2 x 1.5 mm | 1 | 7 | Seiko Instruments | SC32S-9PF20PPM | Listed in stock |  |

## Boards

| Ref | What | Per Puck | Buy | Maker | Part number | Status | Notes |
|---|---|---|---|---|---|---|---|
| PCB | Puck rev A bare board, 2 layers, 1.6 mm, ENIG | 1 | 5 | your board maker | [puck-rev-a-gerbers.zip](../hardware/fab/puck-rev-a-gerbers.zip) | Ty is ordering (2026-12-22) | Order settings are in the package guide |

## Printed parts

| Ref | What | Per Puck | Buy | Maker | Part number | Status | Notes |
|---|---|---|---|---|---|---|---|
| front_shell | Front shell, PETG, warm white | 1 | 5 | print | [front_shell.stl](../mechanical/export/stl/front_shell.stl) | Print one set first | Outside face down |
| back_cap | Back cap, PETG, warm white | 1 | 5 | print | [back_cap.stl](../mechanical/export/stl/back_cap.stl) | Print one set first | Needs supports under the outside face |
| wall_disc | Wall disc, PETG, warm white | 1 | 5 | print | [wall_disc.stl](../mechanical/export/stl/wall_disc.stl) | Print one set first | Flat side down |
| board_dummy | Plastic stand-in for the board | 0 | 1 | print | [board_dummy.stl](../mechanical/export/stl/board_dummy.stl) | Print with the first set | For the fit check before ordering boards |

## Case hardware

| Ref | What | Per Puck | Buy | Maker | Part number | Status | Notes |
|---|---|---|---|---|---|---|---|
| Insert | Heat-set insert, brass, M2.5 x 0.45, 4.0 mm across the knurl, 4 mm long | 2 | 15 | any | M2.5 x 4 x 4.0 mm | Ready to buy | The case hole is 3.7 mm. Do not buy the 4.6 mm wide type (SPIROL and PEM M2.5, for example): it needs a 4.0 mm hole and could split the boss |
| Screw | Flat-head machine screw, M2.5 x 8, stainless A2, Phillips no. 1 | 2 | 15 | any | ISO 7046-1 M2.5 x 8 A2 | Ready to buy | 90 degree head |
| Foam | Silicone foam sheet, closed cell, 1.6 mm, adhesive on one side, about 200 x 150 mm | 1 set | 1 | Rogers | BISCO HT-800 0.062 in with adhesive | Confirm with seller | Maker allows 1.09 to 2.11 mm. Use pieces that measure 1.25 to 2.0 mm. Cut with cutting-templates.pdf |
| Membrane | PTFE vent membrane on polyester, 0.45 um, 0.20 to 0.27 mm, 8 x 10 in sheet | 1 | 1 | Cytiva (Pall) | PTF045LH0P-SAMP | Chosen by Ty 2026-12-22. Stock not checked | One sheet makes far more than 5. Has no adhesive of its own |
| Membrane tape | Adhesive transfer tape, 0.13 mm | 1 | 1 roll | 3M | 468MP | Chosen by Ty 2026-12-22. Stock not checked | Ring 1.1 mm wide round the membrane. Grip on the membrane and on PETG is untested |

## Mounting

| Ref | What | Per Puck | Buy | Maker | Part number | Status | Notes |
|---|---|---|---|---|---|---|---|
| Wall pad | Double-sided foam tape, 1.1 mm, cut to a 32 mm disc | 1 | 1 roll | 3M | VHB 5952 | Ready to buy | At least 32 mm wide, or use two strips |
| Wall screw | Pan-head screw, M3 or #4, head no taller than 2.5 mm, plus a wall plug | 0 or 1 | as needed | any | - | Optional | Only for masonry or poor paint. The hole is 3.4 mm with no countersink |
| Zip tie | Zip tie, up to 4.8 mm wide | 0 or 1 | as needed | any | - | Optional | For pipes. Slots are 5.5 x 2.0 mm |

## Battery

| Ref | What | Per Puck | Buy | Maker | Part number | Status | Notes |
|---|---|---|---|---|---|---|---|
| Cell | CR2032 lithium coin cell, 3 V | 1 | 7 | Energizer or Panasonic | CR2032 | Ready to buy | The battery-life estimate used these makers' data. Not a rechargeable LIR2032 |

## Bench

| Ref | What | Per Puck | Buy | Maker | Part number | Status | Notes |
|---|---|---|---|---|---|---|---|
| Debug board | Nordic nRF52840 DK | - | 1 | Nordic | nRF52840-DK | Ordered by Ty | Programs Puck and runs the range test |
| Debug cable | Ribbon cable, 2 x 5 sockets, 1.27 mm pitch, 150 mm | - | 1 | Samtec | FFSD-05-D-06.00-01-N | Check: not confirmed ordered | If pin 7 is plugged, cut J1 pin 7 |
| Serial resistor | 1 kOhm, through-hole, 1/4 W | - | 1 | any | - | Check your bench | In series with the FTDI's TXD lead |
| FTDI adapter | 3.3 V logic | - | 1 | - | - | Ty has one | Never 5 V |
| Flux and solder | No-clean flux, solder paste and thin solder wire | - | 1 each | any | - | Check your bench | No board wash: it harms the sensor |
| Flush cutters and fine file | For the breakaway frame | - | 1 each | any | - | Check your bench | Cut the tip first |
| Insert tip | Soldering-iron tip for M2.5 inserts | - | 1 | any | - | Optional | A clean conical tip also works |
| Paste stencil | Laser-cut stencil, front only | - | 1 | your board maker | [puck-F_Paste.gtp](../hardware/fab/gerbers/puck-F_Paste.gtp) | Optional | Helps most with the sensor. Dabbing paste by hand also works |
