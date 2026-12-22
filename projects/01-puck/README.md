# 01 · Puck

A battery-powered BLE temperature sensor. It is the first practice design in the ladder, and Ty will use it.

| | |
|---|---|
| Phase | **01 Concept** ([gate](docs/gates/01-concept.md)); 00 Ideation passed 2026-12-04 |
| Brief | [docs/requirements/brief.md](docs/requirements/brief.md) |
| Interview | [docs/requirements/interview.md](docs/requirements/interview.md) |
| **Order, print and build** | [docs/architecture/release-rev-a.md](docs/architecture/release-rev-a.md), [full BOM](bom/README.md) |
| Simulation plan | [docs/simulation/plan.md](docs/simulation/plan.md) |
| Scorecards | `records/` (one per gate: agent grade and confidence first, Ty's grade blind) |

**What it trains:** low-power design (sleep current, coin-cell droop), sensor placement and thermal
isolation, RF (module keep-outs, or a 50 Ω feed if the bare chip is chosen), simulation tied to bench
results, and a 3D-printed enclosure with a battery door.

**Constraint:** one board spin. Decisions that trade unit cost against respin risk go toward less risk.
