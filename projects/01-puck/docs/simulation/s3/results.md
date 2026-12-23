# S3 · Temperature error budget: results (2026-12-21)

Run: `python3 error_budget.py` (Monte Carlo, 200,000 readings per case, standard library). Raw output:
[results.txt](results.txt).

Error sources, each with its source in the script header:
- sensor accuracy (two readings of the datasheet)
- noise
- self-heating (S4)
- lag behind a drifting room (S4 time constant × 0–2 °C/h)
- **pull from the mounting surface** (S4 fraction × a wall 0–4 °C colder, or a cold pipe 0–12 °C colder)

The S4 design case is assumed: sensor pocket with a thin neck.

## Claim
**M-1 (±0.5 °C, 95 % of readings) holds on shelves, hangers and walls on standoff feet with either
sensor. On a cold pipe it holds only with the SHT45. A flat-backed mount fails with any sensor.**

| Mount | SHT41: typ / worst | SHT45: typ / worst |
|---|---|---|
| Shelf or hanging | 0.32 / 0.48 | 0.27 / 0.33 |
| Wall, standoff feet | 0.32 / 0.48 | 0.27 / 0.33 |
| Wall, foam tape | 0.41 / **0.55** | 0.37 / 0.42 |
| Wall, flat back adhesive | **0.77 / 0.87** | **0.75 / 0.77** |
| Cold pipe, standoff | 0.36 / **0.52** | 0.32 / 0.38 |
| Cold pipe, flat back | **1.38 / 1.44** | **1.38 / 1.39** |

95th-percentile |error| in °C. Values in bold exceed the 0.5 °C limit. "Typ" reads the datasheet's typical
figure as 2σ. "Worst" takes a uniform spread at the maximum: ±0.4 °C for the SHT41 (read pessimistically
off the plot) and ±0.2 °C for the SHT45 (*unverified*).

## What it means
- **The mount matters more than the sensor.** A flat back stuck to a basement wall reads 0.8 °C off even
  with the better sensor. The wall is colder than the air, and a flat back conducts that into the reading.
  Basements are exactly where walls and pipes are cold: the condensation Ty wants to catch happens on them.
- **With the SHT41, the worst case leaves little margin** (0.48 on a wall, 0.52 on a pipe). **The SHT45**
  is the same package and footprint with ±0.1 °C typical, and it passes everywhere the mount is right.
- **On a good mount, lag is the next-largest term.** A slow worst-case enclosure (10.5 min) reading a room
  that drifts 2 °C/h is 0.35 °C behind. That is the reason for the S4 pocket and thin neck.

## Design rules this sets
1. **Mounting is on standoff feet only** (≥ 5 mm air gap, adhesive and zip-tie slots on the feet). No
   flat-back mounting and no foam tape on the back. E-1 is updated.
2. **Sensor: SHT45-AD1F preferred** if pipe mounts are in scope (Ty decides). SHT41-AD1F stays the
   alternate. The footprint is shared, so the choice can wait until the BOM.
3. Documentation for the user: "on a pipe, the reading is the air beside the pipe, not the pipe."

## Not covered
- The SHT45 and SHT41 maximum errors are read from plots or unverified. Read them off the v7.3 figures
  before ordering.
- The S4 conductances are estimates, and they set both the lag and the mounting pull.
- Humidity error is not budgeted here. A 1 °C error at 90 % RH is about 5 % RH (Sensirion design guide),
  so the temperature budget protects RH as well.

## Confidence in M-1
| | Confidence | Why |
|---|---|---|
| Before S3 | 50 % | Sensor ±0.2 °C typical, everything else unknown |
| **After S3** | **65 %** | Passes with margin on the supported mounts with the SHT45. The mounting and lag terms rest on S4's estimated conductances |
| After EVT | n/a | 24 h beside the reference: hanging, on wall feet and on a pipe. Compare each with this table |

## Addendum, 2026-12-21: mounting options for a cleaner back

Ty asked for two feet instead of three, or an air gap built into the body. Rerun with three more mounts:

| Mount | SHT41 typ / worst | SHT45 typ / worst |
|---|---|---|
| Wall, two feet | 0.32 / 0.48 | 0.27 / 0.33 |
| **Wall, floating wall disc** | 0.33 / 0.49 | **0.28 / 0.34** |
| Wall, flat back with a sealed air gap inside | **0.51 / 0.64** | 0.48 / **0.52** |
| **Cold pipe, floating wall disc** | 0.34 / 0.50 | **0.30 / 0.35** |
| Cold pipe, flat back with a sealed air gap | **1.26 / 1.31** | **1.25 / 1.27** |

- **Two feet read the same as three.** The choice between them is only about looks.
- **A sealed air gap inside a flat back fails.** Still air, radiation across the gap and the rim joining the
  walls conduct about 25 mW/K.
- **The floating wall disc passes** with the SHT45: a ring stuck to the wall that holds the body by three
  tabs, inset 6 mm so it is hidden from the front, with room air around it.
- If the disc pressed on the battery door, the wall pull would rise from 1.0 % to 2.3 %. The disc must touch
  only the shell.
