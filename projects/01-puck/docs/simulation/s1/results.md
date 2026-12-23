# S1 · Battery life: results (2026-12-21, rerun 2026-12-22 for the nRF52832)

Run: `python3 battery_life.py` (standard library only). Raw output: [results.txt](results.txt).
Inputs and their sources: [inputs.py](inputs.py).

## Claim
**P-2 holds: ≥ 1 year on a CR2032 at 0 °C, with LEDs and heater included.**
- Typical: **2.3 years** (2.4 with the nRF52840 at 0 dBm).
- Worst case: **1.07 years** (was 1.15), with every input at its worst value at once.

This holds only with the firmware rule below.

## What the model found
| Scenario (0 °C, CR2032 unless noted) | Typical | Worst | Note |
|---|---|---|---|
| **Design case: heater at most once per 4 h** | **2.30 y** | **1.07 y** | Passes P-2 |
| Heater every hour, all year | 2.22 y | **0.92 y** | **Fails P-2 in the worst case**: the heater alone is 2.8 µA |
| LEDs left on (not the default) | 1.86 y | 0.76 y | Why the LEDs time out after 5 min |
| Advertise every 1 s instead of 3 s | 0.99 y | 0.48 y | The advertising interval is the biggest lever |
| Indoor 23 °C | 2.60 y | 1.27 y | |
| Outdoor −21 °C, CR2032 | 1.65 y | **0.63 y** | Capacity extrapolated with no data (low confidence) |
| Outdoor −21 °C, lithium AA (L91) | > 20 y | 10.2 y | Capacity unverified. The case for AA outdoors stands either way |

Average current, typical: **≈ 8 µA**. That is advertising 5.4 µA at +4 dBm (Nordic Online Power Profiler for the nRF52840, 31 B data
every 3 s, scaled to the nRF52832), sleep 2.2 µA, and the rest under 1 µA.

## Design rules this sets
1. **Firmware caps the heater at one 20 mW, 1 s pulse per 4 h** (configurable, never above once an hour).
   Added to the PRD as P-6.
2. **The advertising interval stays at 3 s or longer.** A 1 s interval halves the battery life.
3. **The LEDs time out** (H-4 already says so). Left on, they cost a quarter of the battery life.
4. **The bulk capacitor must be ceramic or low leakage.** The worst-case leakage budget (1 µA) is
   already a tenth of the total.
5. **Outdoor variant: lithium AA.** The CR2032 at −21 °C is below a year in the worst case even before
   data exists for it.

## Not covered
- Radio current with Zephyr instead of the SoftDevice the profiler models (+30 % assumed in the worst case).
- The profiler was not rerun for the nRF52832: its advertising charge is scaled by the two chips' currents.
- I²C transfer current: estimated.
- Coin-cell capacity at 0 °C (interpolated from −10 °C and 20 °C curves) and at −21 °C (no data).
- Whether the cell can supply the pulses at end of life. That is S2.

## Confidence in P-2
| | Confidence | Why |
|---|---|---|
| Before S1 (brief, arithmetic) | 55 % | Rough numbers, no heater |
| After S1, nRF52840 | 75 % | Passes with every input at its worst, but sleep, measurement, Zephyr overhead and cold capacity are estimates |
| **Rerun, nRF52832** | **70 %** | Still passes at the worst of everything, with less margin and a scaled advertising figure |
| After EVT | n/a | Measure per-state current with the multimeter and a scope across a shunt, then rerun S1 with the measured values |

## EVT check
- Measure sleep current (µA range, through the battery jumper).
- Measure charge per advertising event (scope across a 10 Ω shunt: integrate one event).
- Measure charge per measurement and per heater pulse.
- Put the measured values in `inputs.py`, rerun, and record the difference from this run as a
  calibration item.
