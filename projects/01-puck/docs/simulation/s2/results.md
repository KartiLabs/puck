# S2 · Supply droop: results (2026-12-21, rerun 2026-12-22 for the nRF52832)

Run: `python3 droop.py` (ngspice 47). Raw output and the full sweep: [results.txt](results.txt).
The sweep is 5 cell states × 3 protection options × 5 capacitors × 4 load cases, 300 runs in all.

## Claim
**P-3 holds** (VDD ≥ 1.8 V during every pulse, with a worn cell at 0 °C) **with three firmware rules and a
47 µF bulk capacitor. A Schottky diode is ruled out.**

## What the model found
The worn cell is S1's worst-case usable capacity: 175 mAh, about 70 Ω at 0 °C.

| Case at 0 °C, worn cell, no series part | No capacitor | 47 µF | 220 µF |
|---|---|---|---|
| Advertising event at +4 dBm (11.8 mA, 3.7 ms) | 1.92 V, passes | 2.05 V, passes | passes |
| Heater, 10 mA max for 1 s | 2.05 V, passes | 2.05 V (too long for a capacitor to help) | same |
| **Heater and advertising together** | **1.22 V, fails** | **fails** | **1.78 V, fails** |
| Past end of life (240 Ω), advertising at +4 dBm | **fails** | **1.55 V, fails** | passes |
| Same, at 0 dBm (9.6 mA), with C1 and C2 (57 µF) | not run | 1.91 V, passes | not run |
| Past end of life (240 Ω), heater | **fails** | fails | fails |

- **A Schottky diode for reverse protection leaves no margin** on the 10 mA heater pulse at 0 °C: VDD bottoms
  at 1.799 V against the 1.8 V limit. Its 0.25–0.3 V drop uses up the margin, and the diode model's
  parameters are generic, so a 1 mV result is no margin either way. A P-MOSFET (about 0.15 Ω) behaves like no series part at all.
- **The heater cannot run on a cell near the end of its life.** No capacitor carries a 1 s pulse.
- **At −21 °C a CR2032 cannot run the heater,** which is one more reason for the lithium AA outdoors.

## Design rules this sets
1. **P-7: no radio during a heater pulse.** Firmware schedules the heater between advertising events and
   holds advertising for 1 s. The overlap is the only case that fails with a cell of usable age.
2. **P-8: the heater is gated on battery health.** Firmware measures VDD at the end of an advertising event
   (the nRF52832's SAADC reads VDD directly). If it is below 2.3 V, the heater is skipped. That leaves the
   reading invalid while condensed, and firmware reports "condensed" rather than a wrong RH value.
3. **Bulk capacitor: 47 µF ceramic, X5R, rated 10 V, 1206.**
   - With C2 it carries 0 dBm advertising pulses past the end of the cell's rated life.
   - The 10 V rating keeps our own 2× rule for 3.3 V and reduces DC-bias loss. The model already assumes
     only 60 % of nominal capacitance survives.
   - Ceramic means no measurable leakage (S1 rule 4).
4. **P-9: +4 dBm only on a healthy cell.** Below 2.3 V at the end of an advertising event, firmware drops to 0 dBm.
   At least 29 µF of C1 + C2 must then survive DC bias.
5. **Reverse protection: a P-MOSFET, or a holder that only accepts the cell one way round.** No Schottky.
   Choosing between them is a gate 01 parts decision.

## Not covered
- The cell is a pure resistance, which overstates droop on short pulses, so the advertising results are
  pessimistic.
- Internal resistance at 0 °C (×2) and −21 °C (×3) is an estimate. No CR2032 datasheet gives it.
- A Zephyr advertising event may be longer than the profiler's 3.7 ms. The capacitor results are
  insensitive to this up to about 10 ms.
- The DC-bias derating in `droop.py` is a generic 60 %. The chosen parts keep 65 % (Murata's curves, read by eye): see [bias.txt](bias.txt),
  run `python3 bias.py`. At 0 dBm every case passes, lowest 1.89 V. At +4 dBm past end of life the low-tolerance parts fail (1.79 V),
  so P-9 is needed.

## Confidence in P-3
| | Confidence | Why |
|---|---|---|
| Before S2 | 50 % | Known coin-cell failure mode, nothing sized |
| **After S2, and after the rerun** | **70 %** | Every case passes with margin under the rules above. The cold resistance is an estimate, and the model is pessimistic on short pulses |
| After EVT | n/a | Emulate the cell with the bench supply and a series resistor (70 Ω and 240 Ω), then scope VDD through an advertising event and a heater pulse |

## EVT check
- Bench supply at 2.75 V, through 70 Ω, then 240 Ω, into the battery jumper.
- Scope VDD and trigger on the advertising event. Measure the minimum during advertising, during a heater
  pulse, and with a forced overlap (firmware test build).
- Then freeze a real used cell (reference thermometer beside it) and repeat. That measures the cold
  resistance this model had to estimate.
