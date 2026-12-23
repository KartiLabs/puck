# Paper checks before the concept gate

*2026-12-22. Datasheets, arithmetic and one small simulation. No hardware yet. Updated the same day for the MDBT42Q-512KV2 (nRF52832).*
Numbers: [`calc.py`](../simulation/paper-checks/calc.py), [`reversed.py`](../simulation/paper-checks/reversed.py).

| Check | Result | Changed |
|---|---|---|
| Debug cable pinout | Pass: matches the DK's P19 pin for pin | none |
| Debug cable fit | **Failed, fixed:** the plug sat over the edge of the cell | J1 turned 90° and moved to (1.4, 11.8); 2.4 mm clear |
| Debug header height | **Failed, fixed:** the usual Samtec FTSH-105-01 is 5.6 mm tall and the case has 4.84 mm | J1 is now a Harwin M50-3600542: 4.68 ± 0.45 mm. The tallest would press on the cap by 0.29 mm, so the cap has a 0.6 mm pocket |
| Crystal | Pass: 12 pF is Raytac's value. The 10× start-up margin was measured on an nRF52840, not the nRF52832 | Y1 is a Seiko SC-32S, 9 pF |
| Reversed cell | Board safe on paper. The cell may short in the clip | "CR2032 + UP" printed beside it |
| LEDs | Pass at 1 mA with typical parts; faint on a worn cell | Low-current LEDs chosen |
| Radio range | Likely through a wood floor, doubtful through concrete | none; measure with the DK |
| Hand assembly | Pass. An iron reaches every module pad; only the sensor needs hot air | Module changed to the MDBT42Q-512KV2 |
| Parts list | 19 lines on the board plus the cell, 23 parts, all with part numbers | Fields added to the schematic |

## Debug cable
P19 pins 1 to 6 and 10 match J1. Pin 3 to ground selects the external board, and J1 grounds it
([Nordic guide](https://docs.nordicsemi.com/r/bundle/ug_nrf52840_dk/page/ug/dk/ext_programming_support_p19.html)).

**Rules at the bench**
1. **Leave the DK's solder bridge SB47 open.** Closed, it feeds 3 V into Puck, and into the cell through Q1.
2. **Debug with at least 2.7 V on Puck.** The DK runs at 3 V, and an nRF52832 pin may not exceed VDD + 0.3 V.
3. **FTDI: 3.3 V logic, 1 kΩ in series with its TXD lead, connected after Puck has power.** Otherwise it feeds the
   module through the RX pin.
4. **J1 has no key.** Match the red wire to the "1" on the board. If the cable's pin 7 hole is plugged (Arm calls it
   KEY), cut J1 pin 7; it isn't connected.

The plug size is from Samtec's FFSD sheet (10.5 × 3.05 × 5.1 mm). Its key is assumed to add 0.9 mm.
The Harwin height is a distributor's body (1.0 mm) plus pin length (3.0 mm). Check its drawing, and its solder pads against the
KiCad footprint, before ordering.

## Crystal
Seiko measured the SC-32S on an nRF52840: 9 pF crystal, 12 pF each side, 10× oscillation margin (5× is the
guideline) ([report](https://www.sii.co.jp/hubfs/nRF52_E.pdf)). ESR is 70 kΩ against Nordic's 100 kΩ limit. By arithmetic the
load is 8.0 to 9.0 pF, depending on track capacitance.

## Reversed cell (P-4)
- **Board:** Q1 stays off. If a reversed cell goes in while the capacitors are still charged, VDD falls but never goes negative
  (lowest +0.04 V), and up to 125 mA flows briefly. This uses a simple model over Q1's full threshold range.
- **Cell:** the clip is one piece of metal. Upside down, its springs press on the − face while its sides may touch the + can, which would
  short the cell. No Keystone document we could read covers this. Test it at EVT with a used cell.

## LEDs
Vishay TLMO1000 (orange, 605 nm) and TLMS1000 (red), specified at 2 mA. With 1 kΩ:

| Supply | Typical LED | Highest-voltage LED |
|---|---|---|
| 3.0 V | 1.0 mA, about 3.8 mcd | 0.3 mA |
| 2.6 V | 0.7 mA | off |

The glow through 0.6 mm of plastic is still untested. If it is too faint, fit 470 Ω and use the pin's high-drive mode.

## Bulk capacitor
S2 needs about 29 µF to remain at 3 V at 0 dBm on a worn-out cell. C1 and C2 total 57 µF, so 51 % must survive DC bias.
+4 dBm would need 38 µF, so firmware drops to 0 dBm on a weak cell (P-9).

**Pass, without much to spare.** From Murata's curves, about 37 µF is left at 3 V and 0 °C, and 31 µF if both parts are 10 % low.
With the real curve (`docs/simulation/s2/bias.py`), a worn-out cell stays at or above 1.89 V at 0 dBm even with 10 % ageing added [estimate].

## Radio range (R-4)
An estimate from ITU-R P.1238 with 13 dB of guessed antenna, case and fading loss. Margin above −96 dBm, at 0 / +4 dBm:

| Distance, one floor | Wood | Concrete |
|---|---|---|
| 5 m | +20 / +24 dB | +4 / +8 dB |
| 10 m | +11 / +15 dB | −5 / −1 dB |
| 15 m | +6 / +10 dB | −10 / −6 dB |

This does not pass R-4: only the DK test can. +4 dBm is this module's maximum, and it has no
long-range mode. The nRF52840 module could send at +8 dBm. A Bluetooth proxy in the basement also solves it.

## Hand assembly (H-2)
- **Module:** every pad in use is on the edge, 1.4 mm long at 0.7 mm pitch, and sticks out 0.3 mm. An iron with flux works.
- **Sensor:** hot air only. Don't wash the board: Sensirion warns about board wash and cleaning for the membrane version. Use no-clean flux.
- **Order:** front with hot air, then the back with an iron, then the breakaway frame.
- Everything else is 0603 or larger.

## Parts to watch
Checked by web search, not a live quote.

| Part | Status |
|---|---|
| Module MDBT42Q-512KV2 | **Thin.** Undated listings: one seller had it, about two weeks out; several others had none. Buy it before the boards. The PCB-antenna version, MDBT42Q-P512KV2, has the same pads and size with less range |
| L2, L3, C8 (DC-DC) | All in production on Murata's site. L2 is LQM18DN100M70L (100 mA before the inductance drops, 1.37 Ω at most): my first pick, LQM18FN100M00D, ended production in September 2025. L3: 15 nH, 600 mA. C8: 1 µF, 16 V, X5R |
| Sensor, crystal, Q1 | Active and in stock at several sellers |
| C2, C4, C5, C6, C7 | Murata is retiring the first picks. Now C2 GRM21BR61C106KE15L (16 V), C4/C7 GCM188R71H104KA57D (50 V), both in production; C5/C6 KEMET C0603C120J5GACTU, same value and rating, listed active and widely stocked |
| Switch, header, LEDs, clip, C1 | Not checked for stock. C1 is in production |

## Confidence
| | Before | After | Why |
|---|---|---|---|
| Board can be programmed and debugged | 60 % | 85 % | Pinout confirmed, plug and header fit; header pads checked against Harwin's drawing (2.62 × 0.80 mm pads there, 2.40 × 0.74 in KiCad, same spacing within 0.01 mm) |
| P-4 reversed cell | 60 % | 75 % | Board side simulated; clip behaviour unknown |
| R-4 range | not set | 60 % | Wood floor likely; the house is unknown |
