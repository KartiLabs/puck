# Puck · Ideation brief

Source: [`interview.md`](interview.md) (rounds 0–2, 2026-12-03/04). Gate: **00 · Ideation**. Items
marked **Open** are decided at gate 01.

## Problem
Ty wants to know the temperature and humidity in the basement, where condensation is the thing to catch,
and around the house, on his phone, without wiring anything. Later the same sensors should cover outdoor spots and run as a fleet.

## Who it's for
Ty first. He is the user, and he decides after a month of real use whether it is useful. After that,
anyone running several sensors who wants to read them from a phone or fleet software and Home Assistant.

## What it is
A coin-cell BLE sensor, small enough to stick on a wall or zip-tie to a pipe. It measures temperature
(±0.5 °C) and humidity once a minute and advertises the reading, so a phone app, fleet software and
Home Assistant can all read it without pairing. Our own phone app and fleet software are a separate
project. Puck owns the interface they read: the advertising payload and a GATT service.

## Must / nice / not
| Must (v1) | Nice (v1 if cheap) | Not (v1) |
|---|---|---|
| Temperature ±0.5 °C, humidity, a reading every minute | History on the device, synced to the app (**Open** for gate 01: proposed 7 days) | Outdoor rating (later variant, lithium AA/AAA) |
| Readable by our app and Home Assistant without pairing (BTHome-format advertising), documented payload | BLE OTA (≥ 1 MB flash) | Own RF design (later rung: bare chip) |
| Runs on one coin cell for ≥ 1 year (stretch 2 years) | | Display, external button |
| Survives condensation: membrane vent, sensor with built-in heater, sensor isolated on a board slot | | Conformal coating, USB, rechargeable battery |
| Stick-on back and zip-tie slots, with the vent clear of the mounting surface | | The phone app and fleet software (own project) |
| Internal reset button; internal LEDs that blink on transmit for 5 min after reset | | |
| Certified BLE module | | |
| 3–5 boards that can be assembled by hand, built once | | |
| Current measurable with a multimeter and scope (series jumper, test points), SWD for the ST-Link, UART for the FTDI | | |

## Environment
- v1 operating 0–40 °C, up to 100 % RH **condensing**.
- Outdoor variant, later: down to −21 °C (−5 °F). It reuses the electronics with a lithium AA/AAA and a
  sealed enclosure. S1 and S2 run a −21 °C case now, so the battery decision rests on numbers.

## Battery life, first estimate (before S1)
A CR2032 gives about 180 mAh usable under pulse loads, so one year allows an average of about 20 µA.

| State | Assumption | Average |
|---|---|---|
| Sleep | module and sensor | ~3 µA |
| Heater | only after RH has stayed near 100 %; duty to be set in S1 | **unknown** |
| Advertising | one event every 3 s | ~7 µA |
| Measurement | once a minute | < 1 µA |
| **Total** | | **≈ 10 µA, about 2 years, before the heater** |

This is the agent's arithmetic, not a measurement, with **confidence 55 %**. S1 replaces it with
datasheet numbers derated for cold and age. S2 checks that the cell can deliver the radio's pulses at
end of life.

## How it is verified without a power profiler
| Requirement | Check |
|---|---|
| Sleep current | Multimeter in µA range across the battery jumper (burden voltage noted) |
| Radio pulses and droop | Scope across a 10 Ω shunt in the jumper; variable supply + series resistor emulating a worn cell |
| Accuracy | 24 h beside Ty's reference sensors, including one cold-to-warm step |
| Condensation recovery | Breathe or steam on it beside a reference, and time how long the reading takes to recover with and without the heater |
| Range | Phone RSSI from the basement to where the phone or gateway sits |

## Success criteria
- All 3–5 boards from the single build work, with no rework wire.
- After a month in the basement, the readings agree with the reference within ±0.5 °C. The extrapolated
  battery life meets the target.
- Ty still checks it on his phone after a month. This is what "useful" means.
- Every simulation is within its stated tolerance of the bench measurement, or the miss is a recorded lesson.

## Price
Not a product at this stage, so there is no retail target. The only budget is one build of 3–5 boards.
Amounts stay private.

## Decisions for gate 01 (inputs to parts selection)
- **Module family:** STM32WB/WBA (native ST-Link) or Nordic (best low-power BLE ecosystem; recovering a
  locked part may need a CMSIS-DAP probe). Both need a coin-cell current budget and ≥ 1 MB flash for OTA.
- **Sensor:** a combined T/RH sensor with ±0.2 °C typical accuracy, a built-in heater and a filter or
  cover option.
- **History depth** on the device.
