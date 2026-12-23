"""S2: supply droop on a CR2032 during radio and heater pulses. Needs ngspice on PATH: `python3 droop.py`.

Model (deliberately pessimistic):
  cell      = open-circuit voltage Voc behind a pure internal resistance R. A real cell also has a
              double-layer capacitance that helps on short pulses, so a pure R overstates the droop.
  protect   = optional series reverse-polarity part: a Schottky diode, or a P-MOSFET as a resistor.
  bulk      = ceramic capacitor, effective value after DC-bias derating, with ESR.
  load      = rectangular current pulses: one whole advertising event at the compounded CPU + TX peak,
              and the SHT41 heater pulse, alone and overlapping an advertising event.
Pass limit: VDD never below 1.8 V (nRF52832 minimum 1.7 V + 0.1 V margin; SHT41 runs to 1.08 V).

Sources:
  [PS]  nRF52832 PS v1.0, IS0: CPU from flash + TX 0 dBm, DC/DC = 9.6 mA; + 2.2 mA for +4 dBm (7.5 against 5.3 mA).
        VDD min 1.7 V.
  [OPP] Nordic Online Power Profiler: advertising event 3.71 ms (31 B data).
  [SHT] SHT4x datasheet v7.3: heater 20 mW, 1 s: 6 mA typ, 10 mA max.
  [ENR] Energizer CR2032 pulse-resistance graph at 21 °C (read off a graph): ~13 Ω fresh, ~35 Ω at
        175 mAh (S1's worst-case usable capacity), 120+ Ω at 225 mAh.
  [TI]  TI SWRA349: internal resistance "increases with lowering temperatures" (no numbers).
  [EST] agent's estimate: x2 resistance at 0 °C, x3 at -21 °C; Voc 2.75 V near end of life.
"""
from __future__ import annotations

import itertools
import re
import subprocess
import sys
import tempfile
from pathlib import Path

V_LIMIT = 1.8
VOC = 2.75                        # [EST] near end of life; a fresh cell is ~3.0-3.2 V
ADV_I, ADV_T = 11.8e-3, 3.71e-3   # [PS] IS0 at +4 dBm, [OPP] event length (whole event at peak: pessimistic)
HEAT_I = {"typ": 6e-3, "max": 10e-3}   # [SHT]
HEAT_T = 1.0
DCBIAS = 0.6                      # [EST] X5R at 3 V keeps ~60 % of nominal; check the vendor curve
ESR = 0.01

CELLS = {  # name: internal resistance in ohms [ENR] x temperature factor [EST]
    "fresh, 21 °C": 13,
    "175 mAh, 21 °C": 35,
    "175 mAh, 0 °C": 70,
    "175 mAh, -21 °C": 105,
    "225 mAh (past end), 0 °C": 240,
}
PROTECT = {  # name: (diode?, series resistance)
    "none (keyed holder)": (False, 0.0),
    "P-MOSFET": (False, 0.15),          # [EST] Rds(on) at ~2.5 V gate drive, low-threshold part
    "Schottky": (True, 0.0),
}
CAPS_UF = [0, 10, 47, 100, 220]


def netlist(r_cell, protect, cap_uf, pulses) -> str:
    diode, r_ser = protect
    lines = [
        "* Puck S2",
        f"Vcell bat 0 DC {VOC}",
        f"Rint bat n1 {r_cell}",
    ]
    if diode:
        # BAT54-class Schottky (generic parameters [EST]): ~0.25-0.3 V at a few mA
        lines += ["D1 n1 vdd DS", ".model DS D(IS=2u N=1.05 RS=2 BV=30)"]
    else:
        lines += [f"Rser n1 vdd {max(r_ser, 1e-3)}"]
    if cap_uf:
        lines += [f"Cbulk vdd c1 {cap_uf * DCBIAS}u IC={VOC}", f"Resr c1 0 {ESR}"]
    lines += ["Rsleep vdd 0 1Meg"]
    t = max(start + dur for start, dur, _ in pulses) + 0.05
    for k, (start, dur, amp) in enumerate(pulses):     # one source per pulse, so overlaps add
        lines.append(f"I{k} vdd 0 PWL(0 0 {start:.6f} 0 {start + 1e-6:.6f} {amp} "
                     f"{start + dur:.6f} {amp} {start + dur + 1e-6:.6f} 0)")
    lines += [f".tran 10u {t:.4f} uic", ".meas tran vmin MIN v(vdd)", ".end"]
    return "\n".join(lines)


def vmin(net: str) -> float:
    with tempfile.NamedTemporaryFile("w", suffix=".cir", delete=False) as f:
        f.write(net)
    out = subprocess.run(["ngspice", "-b", f.name], capture_output=True, text=True).stdout
    m = re.search(r"vmin\s*=\s*([-\d.eE+]+)", out)
    if not m:
        raise RuntimeError(out[-2000:])
    return float(m.group(1))


LOADCASES = {
    "advertising event": [(0.01, ADV_T, ADV_I)],
    "heater 6 mA": [(0.01, HEAT_T, HEAT_I["typ"])],
    "heater 10 mA max": [(0.01, HEAT_T, HEAT_I["max"])],
    "heater 10 mA + advertising": [(0.01, HEAT_T, HEAT_I["max"]), (0.5, ADV_T, ADV_I)],
}


def main() -> int:
    rows = []
    for (cell, r), (pname, p), cap, (lname, pulses) in itertools.product(
            CELLS.items(), PROTECT.items(), CAPS_UF, LOADCASES.items()):
        v = vmin(netlist(r, p, cap, pulses))
        rows.append((cell, pname, cap, lname, v))
    # summary: smallest capacitor that passes each load, per cell and protection
    print("Smallest bulk capacitor (nominal µF) that keeps VDD >= 1.8 V; '-' = none of", CAPS_UF)
    for (cell, _), (pname, _) in itertools.product(CELLS.items(), PROTECT.items()):
        cells = []
        for lname in LOADCASES:
            ok = [c for (ce, pn, c, ln, v) in rows if ce == cell and pn == pname and ln == lname and v >= V_LIMIT]
            cells.append(f"{lname}: {min(ok) if ok else '-'}")
        print(f"  {cell:26s} {pname:20s} " + " | ".join(cells))
    print()
    print(f"{'cell':26s} {'protection':20s} {'C µF':>5s} {'load':28s} {'Vmin':>6s}")
    for cell, pname, cap, lname, v in rows:
        flag = "" if v >= V_LIMIT else "  FAIL"
        print(f"{cell:26s} {pname:20s} {cap:5d} {lname:28s} {v:6.3f}{flag}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
