"""S4: Puck thermal network. Standard library only: `python3 thermal.py`.

A lumped RC network (heat capacities in J/K, conductances in W/K). Nodes:
  S  sensor + its board tongue       B  main board + module        T  coin cell
  E  enclosure shell                 I  air inside the enclosure
  A  room air (boundary)             W  mounting surface: wall or pipe (boundary)
Every value is an estimate [EST] from geometry and textbook coefficients, given as (best, typ, worst)
for response time. The point is not the exact minutes but which design choices dominate. EVT measures
the real response (cold-to-warm step beside the reference) and recalibrates this file.

Geometry assumed: 30 mm round 1.6 mm FR4, CR2032, PETG shell ~40 mm x 12 mm, 1.5 mm wall (~8 g).
"""
from __future__ import annotations

import math
import sys

C = {  # heat capacity, J/K
    "S": 0.15,   # sensor + ~6 x 6 mm FR4 tongue (~0.1 g) [EST]
    "B": 3.0,    # 2.1 g FR4 + ~1 g module/parts [EST]
    "T": 2.4,    # CR2032 ~3 g at ~800 J/kgK [EST]
    "E": 9.6,    # ~8 g PETG at 1200 J/kgK [EST]
    "I": 0.016,  # ~13 cm3 of air
}
# conductances, W/K, (best, typ, worst) where "worst" = slowest response
G = {
    ("E", "A"): (0.040, 0.025, 0.015),   # h_out 5-10 W/m2K x exposed area 3-4e-3 m2
    ("I", "E"): (0.015, 0.010, 0.006),   # h_in ~3 x 3.5e-3 m2
    ("I", "A"): (0.003, 0.001, 0.0003),  # exchange through the membrane vent (most uncertain value)
    ("S", "A"): (0.003, 0.001, 0.0003),  # sensor sits directly behind the vent
    ("S", "I"): (0.0005, 0.00035, 0.0002),
    ("B", "I"): (0.006, 0.004, 0.002),
    ("B", "E"): (0.008, 0.005, 0.003),   # clips / standoffs
    ("T", "B"): (0.015, 0.010, 0.006),   # holder
    ("T", "I"): (0.004, 0.003, 0.002),
}
# Sensor pocket: the tongue reaches into its own vented compartment, walled off from the main cavity, with
# two membrane vents so room air reaches it directly [EST].
POCKET = {("S", "A"): (0.010, 0.005, 0.002), ("S", "I"): (0.0002, 0.0001, 0.00005)}
# S-B conductance: copper traces + FR4 neck.
#   slot: 4 traces 0.2 mm x 35 µm x 5 mm + 3 mm FR4 neck            ~2.5 mW/K
#   thin neck (design case): 4 traces 0.1 mm x 17.5 µm (0.5 oz) x 10 mm + 2 mm x 10 mm FR4  ~0.4-0.5 mW/K
NECK = {"isolated tongue (slot)": 0.0025, "on main board, no slot": 0.05, "thin neck": 0.0005}
MOUNT = {  # E-W conductance, W/K
    "shelf / hanging (no surface)": 0.0,
    "standoff feet, 5 mm air gap": 0.001,
    "foam tape, 1 mm": 0.012,
    "flat back, direct adhesive": 0.13,
    "two feet, 5 mm air gap": 0.0007,                 # two PETG feet instead of three
    # Floating back: the body sits on one hollow central boss, inset >= 10 mm from the edge so it is hidden
    # from the front. Boss Ø20 mm, 1.2 mm wall, 5 mm tall, PETG k~0.2: 0.2 x 7.5e-5 m2 / 5e-3 m [EST]
    "floating back, central boss": 0.003,
    # Sealed air layer inside a flat back: still air 4 mm (0.026 W/mK x 1.5e-3 m2 / 4e-3 m ~0.010),
    # radiation across it (~5.5 W/m2K x 1.5e-3 ~0.008), and the PETG rim joining the two walls (~0.007)
    "flat back, sealed internal air gap": 0.025,
    "zip-tied to pipe, standoff": 0.002,
    "zip-tied to pipe, floating boss": 0.0015,        # pipe touches the boss on a V-notch: line contact
    "zip-tied to pipe, flat back": 0.03,
}
P_NORMAL = 25e-6     # S1 typical average: ~8 µA x 3 V
P_STUCK = 10e-3      # firmware bug: CPU stuck awake, 3.3 mA x 3 V
NODES = list(C)


def simulate(pick, neck, g_wall, t_air, t_wall, p_board, t_end, t0=None, dt=0.05, sample=None, pocket=False):
    g = {k: v[pick] for k, v in G.items()}
    if pocket:
        g.update({k: v[pick] for k, v in POCKET.items()})
    g[("S", "B")] = neck
    g[("E", "W")] = g_wall
    temp = dict(t0 or {n: 20.0 for n in NODES})
    bound = {"A": t_air, "W": t_wall}
    out, t = [], 0.0
    while t < t_end:
        q = {n: 0.0 for n in NODES}
        q["B"] += p_board
        for (a, b), gv in g.items():
            ta = temp.get(a, bound.get(a)); tb = temp.get(b, bound.get(b))
            flow = gv * (ta - tb)
            if a in q: q[a] -= flow
            if b in q: q[b] += flow
        for n in NODES:
            temp[n] += q[n] / C[n] * dt
        t += dt
        if sample and abs(t / sample - round(t / sample)) < dt / sample / 2:
            out.append((t, temp["S"]))
    return temp, out


def steady(pick, neck, g_wall, t_air, t_wall, p_board, pocket=False):
    temp, _ = simulate(pick, neck, g_wall, t_air, t_wall, p_board, t_end=6 * 3600, dt=0.05, pocket=pocket)
    return temp["S"]


def response_minutes(pick, neck, pocket=False):
    """5 °C room step on a hanging unit: minutes until the sensor is within 0.5 °C, and the 63 % time."""
    _, trace = simulate(pick, neck, 0.0, 25.0, 25.0, P_NORMAL, t_end=3 * 3600, sample=5.0, pocket=pocket)
    t50 = next((t for t, s in trace if s >= 24.5), float("inf")) / 60
    t63 = next((t for t, s in trace if s >= 20 + 5 * 0.632), float("inf")) / 60
    return t50, t63


def wall_fraction(neck, g_wall, pocket=False):
    """Fraction of a wall-to-air temperature difference that appears in the reading (typ conductances)."""
    s = steady(1, neck, g_wall, 20.0, 10.0, 0.0, pocket)
    return (20.0 - s) / 10.0


def main():
    res = {"response": {}, "self_heat": {}, "wall": {}}
    print("Response to a 5 °C room step (hanging unit): minutes to within 0.5 °C (63 % time)")
    configs = [(n, v, False) for n, v in NECK.items() if n != "thin neck"] + [
        ("tongue in vented pocket", NECK["isolated tongue (slot)"], True),
        ("DESIGN: pocket + thin neck", NECK["thin neck"], True)]
    for neck_name, neck, pocket in configs:
        cells = []
        for pick, name in ((0, "best"), (1, "typ"), (2, "worst")):
            t50, t63 = response_minutes(pick, neck, pocket)
            res["response"][(neck_name, name)] = (t50, t63)
            cells.append(f"{name} {t50:5.1f} ({t63:4.1f})")
        print(f"  {neck_name:26s} " + "  ".join(cells))
    print("\nSelf-heating at steady state, typ conductances (sensor minus room air)")
    for neck_name, neck, pocket in configs:
        for pname, p in (("normal ~25 µW", P_NORMAL), ("CPU stuck awake 10 mW", P_STUCK)):
            dT = steady(1, neck, 0.0, 20.0, 20.0, p, pocket) - 20.0
            res["self_heat"][(neck_name, pname)] = dT
            print(f"  {neck_name:26s} {pname:22s} {dT:7.3f} °C")
    print("\nMounting surface pull: fraction of (surface - air) that shows up in the reading")
    print(f"  {'':32s} {'tongue':>8s} {'pocket':>8s} {'DESIGN':>8s}")
    for mname, gw in MOUNT.items():
        f = wall_fraction(NECK["isolated tongue (slot)"], gw)
        fp = wall_fraction(NECK["isolated tongue (slot)"], gw, True)
        fd = wall_fraction(NECK["thin neck"], gw, True)
        res["wall"][mname] = (f, fp, fd)
        print(f"  {mname:32s} {f:8.3f} {fp:8.3f} {fd:8.3f}")
    return res


if __name__ == "__main__":
    main()
