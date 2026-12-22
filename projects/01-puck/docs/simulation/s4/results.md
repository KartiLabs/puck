# S4 · Thermal response and self-heating: results (2026-12-21)

Run: `python3 thermal.py` (standard library only). Raw output: [results.txt](results.txt).

The model is a lumped RC network with seven nodes: sensor, board, cell, shell, inside air, room, and
mounting surface. **Every capacity and conductance is an estimate** from geometry and textbook
coefficients. The model shows which design choices dominate. It does not give the minutes to trust.

## Claims
- **M-4, self-heating < 0.1 °C: passes by a wide margin.** Normal operation puts about 25 µW into the
  board, which raises the sensor 0.000–0.003 °C. Even firmware stuck awake (10 mW) gives only 0.14 °C in
  the design case.
- **M-5, response ≤ 15 min (†): passes in the typical case (2.7 min) but not the worst (24 min).** It only
  gets close with the design below. The original layout, with the sensor on a slotted tongue in the main
  cavity, takes 32 min typical.

## What the model found
| Layout (5 °C room step) | Minutes to within 0.5 °C: best / typ / worst | Self-heat if firmware is stuck awake (10 mW) |
|---|---|---|
| Sensor on the main board, no slot | 19.5 / 34.9 / 63.5 | 1.24 °C |
| Slotted tongue in the main cavity | 15.6 / 31.9 / 61.5 | 0.92 °C |
| Tongue in its own vented pocket | 7.7 / 18.6 / 42.1 | 0.40 °C |
| **Design: pocket and thin neck (≤ 0.5 mW/K)** | **0.7 / 2.7 / 24.1** | **0.14 °C** |

- **A slot alone barely helps.** The battery and shell (about 12 J/K) dominate, and a sensor in the same
  cavity follows them.
- The sensor needs **its own air**, and **a neck thin enough** that the board cannot pull it back.

**Mounting surface pull** is the fraction of (surface − air) that shows up in the reading. It feeds S3.

| Mount | Slotted tongue | Pocket | **Design** |
|---|---|---|---|
| Standoff feet, 5 mm air gap | 0.024 | 0.010 | **0.004** |
| Foam tape, 1 mm | 0.206 | 0.085 | 0.030 |
| Flat back, direct adhesive | 0.549 | 0.230 | 0.081 |
| Zip-tied to a pipe, standoff | 0.046 | 0.019 | **0.007** |
| Zip-tied to a pipe, flat back | 0.351 | 0.146 | 0.052 |

## Design rules this sets
1. **The sensor sits in its own pocket**, walled off from the battery and board cavity, with two membrane
   vents (in and out) on the side away from the mounting surface.
2. **Thin neck, ≤ 0.5 mW/K.** *Superseded 2026-12-22 by [S7b](../s7/results.md): 3 mm wide with 1 oz copper, about
   1.1 mW/K, because 0.5 oz outer copper is not standard. Typical settling becomes 11.7 min.* The original rule:
   - an FR4 neck 2 mm wide and 10 mm long
   - four 0.1 mm traces (VDD, GND, SDA, SCL) in 0.5 oz copper
   - no pour on the neck or tongue
   - the sensor's thermal pad on a floating pad with no vias (TI SNAA297A)
3. **Standoff feet, ≥ 5 mm.** The adhesive goes on the feet and the zip-tie slots are in the feet.
   **Never a flat back** (see S3).

## Not covered
- All conductances are estimates. The vent exchange is the least certain, which is why best and worst
  are ten times apart.
- Radiation, drafts and sunlight are not modelled. Puck is indoor-only for v1.
- The heater's own settling after a pulse is handled by firmware (readings skipped), not this model.

## Confidence
| Requirement | Before | After S4 | Why |
|---|---|---|---|
| M-4 self-heating | 70 % | **95 %** | Orders of magnitude under the limit, even with a firmware fault |
| M-5 response | 40 % | **60 %** | Typical passes easily. The worst case misses 15 min, and every parameter is estimated |

## EVT check
- Cold-to-warm step: Puck and the reference sensor together from the fridge to the room. Log both.
  Fit the time constant and put it back in `thermal.py` (scale the vent conductance to match).
- Self-heating: radio forced on continuously against the reference.
- Mounting: stick it to the basement wall on its feet and log the reading against the reference
  hanging 10 cm away.
