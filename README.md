# Puck

A small battery sensor that sits on a wall and tells you a room's temperature and humidity over
Bluetooth. One coin cell should last about two years.

![Puck, front](projects/01-puck/mechanical/export/img/front.png)

**The point of this project is a useful device.** It was also used to train
[scott](https://github.com/KartiLabs/scott), the Karti design agent: scott drew it, the work was
graded, and every mistake that turned up became a rule. The training record is kept here too, because
it explains why some things are the way they are.

**Status:** design finished on paper, boards being ordered. Nothing has been built yet.

| I want to | Go to |
|---|---|
| **Build one** | [Work instructions](projects/01-puck/docs/build/puck-rev-a-work-instructions.pdf) |
| **See how big it is and what it weighs** | [Dimensions and weight](projects/01-puck/docs/build/puck-rev-a-dimensions.pdf) |
| Order the parts | [Order, print and build](projects/01-puck/docs/architecture/release-rev-a.md), [parts list](projects/01-puck/bom/README.md) |
| Look at the design | [Board](projects/01-puck/docs/architecture/stack-up.md), [case](projects/01-puck/docs/architecture/enclosure-concept.md), [simulations](projects/01-puck/docs/simulation/) |

*This repo was called scott-training until 2026-12-22. Old links still work.*

# How it trains scott

Real products are the wrong place for an agent to make its first mistakes. A mistake here gets scored,
written down, and turned into a rule in scott so it does not happen again.

This repo holds two things:

1. **Practice projects**: small, complete designs chosen to exercise one set of skills each. They
   run through the same lifecycle as a product (Concept → EVT) with the same checks.
2. **The record**: rubrics, scorecards, calibration grades and lessons. Every lesson points to the
   commit in scott that turned it into a rule.

Why it exists: *Agent building is not as easy as it seemed*, in the
[scott journal](https://karti.co/projects/scott/) (2026-12-03). The agent was good at datasheets and ERC. It was bad at drawing for the person at the
bench. Readability, layout judgement and mechanical sense are learned by doing small things
completely, so that is what this repo is for.

## How it works

```
 rubric/            what "good" means, per dimension, in numbers where possible
 calibration/       the same work graded by the agent and by Ty, blind; the gap is the measure
 projects/NN-name/  one practice design each, with its own karti.yml, hardware/, mechanical/, docs/
   └─ records/      a scorecard per gate, lessons.md
 templates/         scorecard and lesson templates
 tools/             checks shared by every project (lint, renders, scorecard roll-up)
```

The loop, for every project and every gate:

1. **Design** following the scott skills.
2. **Look.** Render every sheet, board view and model to PNG, and review the pictures, not the files.
   Most of what went wrong on Sage was visible in a picture and invisible in the text.
3. **Score** against the rubric: objective metrics first, then a 1–5 grade and a confidence per
   dimension, written by the agent *before* Ty sees it.
4. **Ty grades** the same dimensions without seeing the agent's scores.
5. **Record the gap.** Where the grades differ by more than one point, write a lesson. A lesson is
   closed only when it has become a rule, a check or a template in scott (link the commit).

Confidence is earned, not declared. An agent's confidence in its own work means nothing until its
grades agree with Ty's. [`calibration/`](calibration/) tracks that agreement per dimension over time.

## The ladder

| # | Project | Power | Serial | MCU | Differential pairs | Board | Enclosure process | Status |
|---|---|---|---|---|---|---|---|---|
| 0 | [Calibration](calibration/) | – | – | – | – | – | – | round 1 done |
| 1 | [**Puck**](projects/01-puck/): battery BLE temperature sensor | CR2032, droop under radio and heater pulses; outdoor variant on lithium AA | I²C T/RH sensor, SWD, UART | Certified BLE module | none (module); 50 Ω feed on the later bare-chip variant | 2-layer, ~30 mm | FDM print: battery door, sensor vent, snap fit | **concept** |
| 2 | **Node**: 24 V industrial sensor node | 9–36 V in, reverse polarity, TVS, buck | CAN-FD + RS-485, switchable termination | STM32G0B1 | CAN, RS-485 | 4-layer (justify vs 2) | Injection-mold ready: draft, ribs, gussets, DIN clip, IP54 | planned |
| 3 | **Pack**: USB-PD battery / power module | PD, 2S charger, buck-boost, power path | SMBus fuel gauge, display | STM32 | USB | 4-layer, high-current, thermal, Kelvin | CNC aluminium extrusion, case as heatsink | planned |
| 4 | **Bridge**: Ethernet ↔ CAN/RS-485 gateway | PoE (stretch) | RMII PHY, CAN, RS-485 | STM32H5 | 100 Ω Ethernet, length-matched | 4–6 layer, impedance-controlled | Sheet metal: bent 5052, PEM nuts, louvers, chassis ground | planned |
| 5 | Capstone: Sage, with what was learned | | | | | | | |

Each project adds at least one rule category to scott, drawn from what went wrong on it. Puck and
Node get built and brought up. USB D+/D− routing, dropped from Puck when it became battery
powered, moves to Pack. Bench readability can only really be graded at the bench.

## Rules

- Same rules as a product repo (see `karti-lifecycle` in scott): branch → PR, before/after numbers,
  Ty merges and passes gates.
- Each project folder is self-contained. Point the karti-hw tools at `projects/NN-name/`, not the
  repo root.
- Public repo: no supplier prices, distributor part numbers or quotes.

## Licence

Hardware and mechanical files: CERN-OHL-S-2.0. Tools: MIT. Docs, records and media: CC-BY-SA-4.0.
See [LICENSE](LICENSE).
