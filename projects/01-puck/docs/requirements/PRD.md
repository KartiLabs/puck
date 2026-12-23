# Puck · Product requirements

Source: [brief](brief.md) (gate 00 passed 2026-12-04). Every requirement has a pass limit and a verification
method. **S** means simulation (see [plan](../simulation/plan.md)); **B** means bench test at EVT.
Limits marked † were proposed by the agent, not stated by Ty. Confirm or change them at this gate.

## Measurement
| ID | Requirement | Pass limit | Verify |
|---|---|---|---|
| M-1 | Temperature accuracy, 0–40 °C | ±0.5 °C vs reference, 95 % of units | S3, B: 24 h beside reference |
| M-2 | Humidity | Sensor datasheet accuracy, 20–80 % RH; reads to 100 % RH | B: beside reference |
| M-3 | Measurement interval | 60 s ± 1 s | B: log timestamps |
| M-4 | Self-heating | Board heat moves the reading < 0.1 °C† | S4, B: radio on vs off |
| M-5 | Response | Within 0.5 °C of a step change in ≤ 15 min, in the enclosure† | S4, B: cold-to-warm step |
| M-6 | Condensation recovery | Reading back within M-2 limits ≤ 30 min after condensation† clears, heater used | B: breath/steam test with and without heater |

## Radio and data
| ID | Requirement | Pass limit | Verify |
|---|---|---|---|
| R-1 | Advertising | BTHome v2-compatible payload, temperature, RH, battery; Home Assistant discovers it with no setup | B |
| R-2 | Advertising interval | ≤ 3 s, same reading repeated between measurements | B: phone scanner |
| R-3 | Payload documented | Format and GATT service written down for the app project | review |
| R-4 | Range | Received by a phone one floor up from the basement, RSSI logged | B: dev kit before layout, then Puck |
| R-5 | Configuration service | GATT service: interval, LED enable, heater policy, history download | B |
| R-6 *(nice)* | BLE OTA | Dual-image update over BLE; both images fit the module's 512 KB (was ≥ 1 MB; eased with the module change, 2026-12-22) | B |
| R-7 *(Open)* | History on device | 7 days of 60 s readings kept and downloadable | B |

## Power
| ID | Requirement | Pass limit | Verify |
|---|---|---|---|
| P-1 | Battery | One replaceable CR2032 | review |
| P-2 | Life | ≥ 1 year at 0 °C (stretch 2), LEDs and heater included | S1, B: per-state current × duty |
| P-3 | Brown-out | No reset during radio or heater pulses with a worn cell at 0 °C | S2, B: supply + series resistor emulating the cell |
| P-4 | Reverse insertion | A reversed cell damages nothing | review, B |
| P-6 | Heater duty | Firmware caps the heater at one 20 mW, 1 s pulse per 4 h (configurable, never above 1 per hour) | S1, review |
| P-7 | No radio during heater | Firmware never advertises during a heater pulse | S2, review, B: forced-overlap test build |
| P-8 | Heater gated on battery | Heater skipped if VDD at the end of an advertising event is < 2.3 V; RH reported as "condensed" | S2, B |
| P-9 | Transmit power | +4 dBm while VDD at the end of an advertising event is ≥ 2.3 V, 0 dBm below that | S2, B |
| P-5 | Measurable | Series jumper in the battery line; test points for supply and ground | review |

## Hardware, assembly, mechanical
| ID | Requirement | Pass limit | Verify |
|---|---|---|---|
| H-1 | Module | Regulatory-certified BLE module, integrated antenna | review |
| H-2 | Hand assembly | Hot air and iron only; passives 0603 | B: build log |
| H-3 | Debug | SWD reachable from the nRF52840 DK's debug-out (J-Link); 10-pin 1.27 mm Cortex header or pads; UART pads for the FTDI | B |
| H-4 | Controls | Internal reset button; LEDs, seen as a hidden glow through a thinned wall (Ty, 2026-12-22), blink on transmit for 5 min after reset, then off (configurable) | B |
| H-5 | Board | 2-layer, 34 mm round (S7; was about 30 mm†); sensor on a tongue in its own vented pocket, joined by a neck ≤ 1.2 mW/K, 3 mm wide, with breakaway rails for shipping and soldering (S7b; was ≤ 0.5) | S4, S7b, review |
| E-1 | Mounting | Body held ≥ 5 mm off the surface with room air behind it, on a floating wall disc (Ty, 2026-12-21). Adhesive and zip-tie groove on the disc. The disc locks to the back cap. Never a flat back, and no sealed air gap (S3) | S3, S4, B |
| E-2 | Vent | Hydrophobic membrane behind the front vents, plus the sensor's own (-AD1F). The tip opening has no membrane: it is the drain and airflow path, so Puck mounts tip down (2026-12-22) | review, B |
| E-3 | Battery access | Body twists off the wall disc (3 detents, 50–150 mN·m), then the back cap comes off (2 × M2.5 screws and a hook; Ty, 2026-12-22; was a coin-slot door) with a foam gasket (O-ring in production); survives 50 openings† | S6, B: 200-cycle coupon |
| E-5 | Wall fixing | Adhesive pad on the disc, plus one M3 / #4 screw hole for masonry; screw head clear of the back cap | S6, B |
| E-4 | Environment | 0–40 °C operating, to 100 % RH condensing; no conformal coat. No bare copper on the tongue except the sensor's pads | B: condensation test |

## Later variant (not v1)
| ID | Requirement | Note |
|---|---|---|
| O-1 | Outdoor to −21 °C (−5 °F) | Lithium AA/AAA, sealed enclosure; S1/S2 −21 °C case informs it now |
