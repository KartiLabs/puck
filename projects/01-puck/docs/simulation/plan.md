# Puck · simulation plan

Simulation raises confidence *before* money is spent. It does not replace the bench. Every simulation
here records four things:

1. **Claim:** what it shows, as a number with a pass limit.
2. **Not covered:** what it does not show.
3. **Confidence:** the confidence for that requirement before and after the simulation (see
   `rubric/README.md#confidence`).
4. **EVT check:** the bench measurement that confirms or refutes it. The gap between simulation and
   measurement is a calibration record of its own: it tells us how far to trust the next simulation.

**Fixed by round 1:** certified module, so S5 is skipped (kept for the bare-chip variant). No power
profiler, so S1 is checked state by state with a multimeter and a scope across a shunt resistor, and the
board carries a series jumper in the battery line. S2 is also a bench test: the variable supply with a
series resistor emulates a worn, cold coin cell.

Simulations run at gate 01 (Concept), after the parts are chosen, and are rerun when a part changes.

## The simulations, in order of how much risk they remove

| # | Simulation | Claim (pass limit) | Tool | Why it matters for a battery BLE sensor |
|---|---|---|---|---|
| S1 | **Battery life** ([results](s1/results.md): typ 2.4 y, worst 1.15 y) | ≥ 1 year on a CR2032 at 0 °C, including LED and heater duty; plus a −21 °C case comparing CR2032 and lithium AA for the outdoor variant | Python: current profile per state × time, battery capacity derated for temperature and pulse load | The requirement Ty will notice first. Datasheet "sleep current" numbers leave out leakage, the sensor, pull-ups and regulator quiescent current, so every one of them is listed. |
| S2 | **Supply droop during a radio burst** ([results](s2/results.md): 47 µF, P-7, P-8) | Supply stays above brown-out with margin during TX and the sensor heater pulse, at end of life, at 0 °C and at −21 °C | ngspice transient: battery internal resistance (rises in the cold and with age) + bulk capacitor + the radio's current pulse | The classic coin-cell failure. The device works on the bench with a fresh cell and resets in the fridge in month 8. This simulation sizes the bulk capacitor. |
| S3 | **Measurement error budget** ([results](s3/results.md)) | Total error within the accuracy target, 95 % of units | Python Monte Carlo: sensor tolerance, self-heating from the MCU and regulator, ADC/I²C quantisation | A sensor rated ±0.1 °C reads 0.5 °C high if it sits next to the radio. This sets the layout keep-outs. |
| S4 | **Thermal response** ([results](s4/results.md)) | Time to settle within the accuracy target after the temperature changes, and board self-heating in °C | Python lumped thermal RC network (board, sensor, enclosure, air); Fusion FEA only if the lumped model leaves doubt | Decides the slot or cut-out that isolates the sensor and the vent area in the enclosure. |
| S5 | **RF feed** *(bare chip only)* | Feed line impedance 50 Ω ± 10 % on the chosen stack-up; matching network lands in the antenna's specified range | Analytic coplanar-waveguide impedance (Wadell); matching network in ngspice or scikit-rf with the antenna vendor's S-parameters | Skipped if Ty picks a certified module: the module's layout guide replaces it. Full EM (openEMS) only as a stretch. |
| S6 | **Enclosure** ([results](s6/results.md)) | Snap-fit strain below the material limit (PLA/PETG); battery door survives 50 openings; tolerance stack closes | Analytic snap-fit strain and tolerance stack, then a printed coupon | Cheap to print, but a coupon still costs a day. The calculation picks the first coupon. |
| S7 | **Part fit** ([results](s7/results.md): 34 mm board, 53 × 40 × 12 mm body) | Real part outlines pack on the board with the antenna strip free of metal; the wall disc stays hidden | Python packing search on KiCad courtyards | The silhouette is only worth choosing at a size the parts can meet. |

## What simulation cannot cover here, and the cheap test that does

| Risk | Cheapest real check |
|---|---|
| Radio range through walls | Advertise from the dev kit or module eval board in the real rooms before layout, and log RSSI on a phone |
| Real sleep current | Multimeter in µA range across the battery jumper, and a scope across a 10 Ω shunt for the radio bursts (no power profiler) |
| Sensor accuracy in the enclosure | Side by side with a reference thermometer for 24 h, including one cold-to-warm step |
| Antenna detuning by the enclosure and the surface it is stuck to | RSSI check, mounted, on the real surface (metal fridge door vs wall) |

## Tools to install at gate 01

- `ngspice` (Homebrew). KiCad 10 bundles libngspice for its GUI simulator, but `kicad-cli` has no
  simulation command, so batch runs use the standalone binary.
- A Python venv with `numpy`, `scipy`, `matplotlib` and, for S5 only, `scikit-rf`.
- Every simulation is a script in `docs/simulation/` with its inputs cited to a datasheet section, so a
  rerun after a part change takes one command.
