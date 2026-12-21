"""S1: Puck battery life. Standard library only, so it runs anywhere: `python3 battery_life.py`.

Every input lives in inputs.py with a low / typ / high value and its source. The model is:
    average current = sleep + advertising + measurement + LED + heater + leakage
    life = usable capacity (derated for temperature and pulse load, minus self-discharge) / average current
"Low" life uses every input's worst value together, which is pessimistic on purpose: the requirement
must hold there, not only at typical.
"""
from __future__ import annotations

import sys

from inputs import BATTERIES, LOADS, SCENARIOS

HOURS_PER_YEAR = 8766.0


def average_current_ua(case: str, sc: dict) -> dict[str, float]:
    """Per-load average current in µA for 'low' (best), 'typ' or 'high' (worst) loads."""
    pick = {"best": 0, "typ": 1, "worst": 2}[case]
    out = {}
    for name, L in LOADS.items():
        v = L["value"][pick]
        if L["kind"] == "continuous_ua":
            out[name] = v
        elif L["kind"] == "charge_uc_per_event":
            period = sc[L["period_key"]]
            dur = sc.get(L.get("active_key", ""), None)
            frac = 1.0 if dur is None else min(1.0, dur / sc["lifetime_s"])
            out[name] = v / period * frac if period else 0.0
    return out


def life_years(batt: dict, temp_c: float, i_avg_ua: float, case: str) -> float:
    pick = {"best": 0, "typ": 1, "worst": 2}[case]
    cap = batt["capacity_mah"][pick] * batt["temp_factor"](temp_c)[pick] * batt["pulse_factor"][pick]
    sd = batt["self_discharge_per_year"][pick]
    # self-discharge removes a fraction of the remaining capacity each year; solve for the crossing
    years, rem, step = 0.0, cap, 1 / 365
    while rem > 0 and years < 20:          # 20 y = shelf-life ceiling; printed as 20.00
        rem -= i_avg_ua / 1000 * HOURS_PER_YEAR * step + cap * sd * step
        years += step
    return years


def main() -> int:
    ok = True
    rows = []
    for sc_name, sc in SCENARIOS.items():
        for case in ("best", "typ", "worst"):
            loads = average_current_ua(case, sc)
            i = sum(loads.values())
            yrs = life_years(BATTERIES[sc["battery"]], sc["temp_c"], i, case)
            rows.append((sc_name, case, i, yrs, loads))
            if case == "worst" and sc.get("limit_years") and yrs < sc["limit_years"]:
                ok = False
    print(f"{'scenario':38s} {'case':6s} {'I avg µA':>9s} {'life y':>7s}   largest loads")
    for sc_name, case, i, yrs, loads in rows:
        top = sorted(loads.items(), key=lambda kv: -kv[1])[:3]
        print(f"{sc_name:38s} {case:6s} {i:9.2f} {yrs:7.2f}   " + ", ".join(f"{k} {v:.2f}" for k, v in top))
    print("\nPASS" if ok else "\nFAIL: a scenario with a limit falls short in the worst case")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
