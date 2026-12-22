# Gate 00 · Ideation

Status: **PASSED** (Ty, 2026-12-04: "Passed, start concept"). The 0–40 °C indoor range was accepted with the gate.

- [x] Problem, user and where it lives: `docs/requirements/brief.md` (v1 0–40 °C, condensing)
- [x] Measurement spec: ±0.5 °C plus humidity, every minute, BTHome-format advertising for phone, fleet software and Home Assistant
- [x] Power: replaceable coin cell, ≥ 1 year (stretch 2); outdoor variant on lithium AA/AAA
- [x] Must / nice / not: in the brief
- [x] Prototype budget: one build of 3–5 boards, hand-assembled (amount private)
- [x] Bench tools: oscilloscope, multimeter, variable supply, reference temperature sensors, hot air and iron, ST-Link, FTDI; no power profiler
- [x] Success criteria, including what "useful" means after a month of real use: in the brief
- [x] Interview record: `docs/requirements/interview.md` (rounds 0–2)

## Changes
- 2026-12-03: project started. Puck is redefined from "USB-C environment sensor" to a battery BLE
  temperature sensor, because Ty will use it. Round 1 of the interview is open.
- 2026-12-03: round 1 answered. Brief drafted. Round 2 asks about the app and history, battery-life
  target, condensation, outdoor cold, hot air vs iron, debug probe, button and LED.
- 2026-12-04: round 2 answered. Brief complete, with gate 01 decisions listed (module family, sensor,
  history depth).
