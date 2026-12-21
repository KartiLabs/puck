"""S3: Puck temperature error budget, Monte Carlo. Standard library only: `python3 error_budget.py`.

Pass limit (M-1): |error| <= 0.5 °C for 95 % of readings across units and conditions.
Error sources per reading (sources in brackets):
  sensor      SHT41 accuracy. Two readings of the datasheet [SHT v7.3]:
                "typ as 2 sigma": normal, sigma 0.1 °C (±0.2 typical)
                "worst": uniform ±0.4 °C. The max is given only as a plot; ±0.4 is a pessimistic read [EST]
  noise       repeatability at high repeatability, sigma 0.02 °C [SHT]
  self-heat   board heat at the sensor, normal operation: S4, 0-0.003 °C
  lag         a ramping room read through a first-order lag: rate x tau_eff. tau_eff from S4's design case
              (time to 0.5 °C / ln 10): 1.2 min typ, 10.5 min worst. Basement drift 0-2 °C/h either way [EST]
  mount       the mounting surface pulls the reading: f x (surface - air), f from S4 per mount, x0.5-x3
              for uncertainty. Surface offsets: basement wall -4..0 °C, cold water pipe -12..0 °C [EST]
"""
from __future__ import annotations

import random
import sys

N = 200_000
LIMIT = 0.5
random.seed(1)

# S4 design case (tongue in a vented pocket, thin neck): fraction of (surface - air) in the reading
F_MOUNT = {"standoff": 0.004, "foam": 0.030, "flat": 0.081, "pipe_standoff": 0.007, "pipe_flat": 0.052,
           "two_feet": 0.003, "boss": 0.010, "sealed_gap": 0.047, "pipe_boss": 0.005}
TAU_MIN = (1.2, 10.5)   # typ, worst

SCENARIOS = {
    "shelf / hanging": (None, 0, 0),
    "wall, standoff feet": ("standoff", -4, 0),
    "wall, two feet": ("two_feet", -4, 0),
    "wall, floating back (central boss)": ("boss", -4, 0),
    "wall, flat back + sealed air gap": ("sealed_gap", -4, 0),
    "wall, foam tape": ("foam", -4, 0),
    "wall, flat back adhesive": ("flat", -4, 0),
    "cold pipe, standoff": ("pipe_standoff", -12, 0),
    "cold pipe, floating boss": ("pipe_boss", -12, 0),
    "cold pipe, flat back + sealed air gap": ("sealed_gap", -12, 0),
    "cold pipe, flat back": ("pipe_flat", -12, 0),
}


SENSORS = {  # (typ sigma, worst uniform half-width)
    "SHT41": (0.1, 0.4),     # ±0.2 typ [SHT]; max read pessimistically off the plot [EST]
    "SHT45": (0.05, 0.2),    # ±0.1 typ [SHT]; max ~±0.2 per the research read, UNVERIFIED
}
SENSOR = "SHT41"


def sample(sensor_model: str, mount, lo, hi) -> float:
    sig, half = SENSORS[SENSOR]
    e = random.gauss(0, sig) if sensor_model == "typ" else random.uniform(-half, half)
    e += random.gauss(0, 0.02)
    e += random.uniform(0, 0.003)
    tau_h = random.uniform(*TAU_MIN) / 60
    e += random.choice((-1, 1)) * random.uniform(0, 2.0) * tau_h
    if mount:
        f = F_MOUNT[mount] * random.uniform(0.5, 3.0)
        e += f * random.uniform(lo, hi)
    return e


def p95(xs):
    xs = sorted(abs(x) for x in xs)
    return xs[int(0.95 * len(xs))]


def main() -> int:
    global SENSOR
    ok = True
    for SENSOR in SENSORS:
        print(f"\n== {SENSOR} ==")
        ok = run() and ok if SENSOR == "SHT41" else (run() or True) and ok
    print("\nPASS (supported mounts, SHT41)" if ok else "\nFAIL on a supported mount (SHT41)")
    return 0 if ok else 1


def run() -> bool:
    ok = True
    print(f"{'mount':38s} {'sensor typ (2σ)':>16s} {'sensor worst':>13s}   (95th percentile |error|, °C; limit {LIMIT})")
    for name, (mount, lo, hi) in SCENARIOS.items():
        r = [p95([sample(m, mount, lo, hi) for _ in range(N)]) for m in ("typ", "worst")]
        flag = "" if r[1] <= LIMIT else "  FAIL (worst)"
        if r[0] > LIMIT:
            flag = "  FAIL"
        if name in ("shelf / hanging", "wall, standoff feet", "cold pipe, standoff") and flag:
            ok = False
        print(f"{name:38s} {r[0]:16.3f} {r[1]:13.3f}{flag}")
    return ok


if __name__ == "__main__":
    sys.exit(main())
