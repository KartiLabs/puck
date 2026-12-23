#!/usr/bin/env python3
"""Placement checks DRC does not do. Run with KiCad's Python after gen_floorplan.py. Exit 1 on any failure."""
import math
import sys
from pathlib import Path
import pcbnew

b = pcbnew.LoadBoard(str(Path(__file__).resolve().parent.parent / "puck.kicad_pcb"))
mm = pcbnew.ToMM
P = {(f.GetReference(), p.GetNumber(), i): p for f in b.GetFootprints() for i, p in enumerate(f.Pads())}
fails = []


def box(p):
    q = p.GetBoundingBox()
    return mm(q.GetLeft()) - 100, 100 - mm(q.GetBottom()), mm(q.GetRight()) - 100, 100 - mm(q.GetTop())


def pads(ref, num):
    return [box(p) for (r, n, _), p in P.items() if r == ref and n == num]


def gap(a, c):
    return min(math.hypot(max(x[0] - y[2], y[0] - x[2], 0), max(x[1] - y[3], y[1] - x[3], 0)) for x in a for y in c)


def edge(x, y):
    """Distance inside the finished board, rails removed (negative = outside)."""
    disc = min(17 - math.hypot(x, y), x + 16.17)
    neck = min(1.5 - abs(y), 25.9 - x) if x > 16 else -9
    tongue = min(2.5 - abs(y), 29.4 - x, x - 25.9 if abs(y) > 1.5 else 9)
    return max(disc, neck, tongue)


def check(name, value, ok, unit="mm"):
    print(f"{'ok  ' if ok else 'FAIL'} {name}: {value:.2f} {unit}")
    if not ok:
        fails.append(name)


for name, part, num, pin in (("C4 to module VDD", "C4", "1", "11"), ("C2 to module VDD", "C2", "1", "11"), ("L2 to module DCC", "L2", "2", "10"),
                             ("L3 to module DEC4", "L3", "1", "9"), ("C8 to module DEC4", "C8", "1", "9")):
    lim = 3 if part == "C2" else 2                              # 10 uF bulk stands behind the 100 nF
    v = gap(pads(part, num), pads("U1", pin))
    check(f"{name} pin {pin} (limit {lim})", v, v <= lim)
check("C7 to sensor VDD pin 3 (limit 2)", gap(pads("C7", "1"), pads("U2", "3")), gap(pads("C7", "1"), pads("U2", "3")) <= 2)
for pin, num in (("13", "1"), ("14", "2")):
    v = gap(pads("Y1", num), pads("U1", pin))
    check(f"crystal to pin {pin} (limit 3)", v, v <= 3)
real = {k: p for k, p in P.items() if not k[0].startswith("MB")}
v, k = min((min(edge(x, y) for x in (q[0], q[2]) for y in (q[1], q[3])) if p.GetShape() != pcbnew.PAD_SHAPE_CIRCLE
            else edge((q[0] + q[2]) / 2, (q[1] + q[3]) / 2) - (q[2] - q[0]) / 2, k) for k, p in real.items() for q in [box(p)])
check(f"closest pad to the finished edge, {k[0]} pad {k[1]} (limit 0.5)", v, v >= 0.499)
v, k = min((box(p)[0] + 12.37, k) for k, p in real.items())
check(f"closest pad to the antenna strip, {k[0]} pad {k[1]} (limit 0)", v, v >= -1e-3)
lane = [(k[0], k[1]) for k, p in real.items() if p.IsOnLayer(pcbnew.B_Cu) and k[0] != "BT1"
        and box(p)[2] > -7 and box(p)[0] < 13 and box(p)[1] < -3]
check("bare pads in the cell's exit path (limit 0)", len(lane), not lane, "pads")
well = [f.GetReference() for f in b.GetFootprints() if f.GetReference() in ("D1", "D2")
        and math.hypot(mm(f.GetPosition().x) - 107.5, mm(f.GetPosition().y) - 100) + 0.8 > 3.5]
check("LEDs outside the light well (limit 0)", len(well), not well, "LEDs")
texts = [(t.GetText(), mm(t.GetPosition().x) - 100, 100 - mm(t.GetPosition().y), t.GetLayer()) for t in b.GetDrawings()
         if t.GetClass() == "PCB_TEXT"]
wrong = []
for f in b.GetFootprints():
    if f.GetReference().startswith("TP"):
        want = f.Pads()[0].GetNetname().lstrip("/").replace("UART_", "")
        x, y = mm(f.GetPosition().x) - 100, 100 - mm(f.GetPosition().y)
        near = min((t for t in texts if t[3] == pcbnew.B_SilkS), key=lambda t: math.hypot(t[1] - x, t[2] - y))
        if near[0] != want:
            wrong.append(f.GetReference())
check(f"test points whose nearest label is not their net {wrong} (limit 0)", len(wrong), not wrong, "labels")
# the 10-pin ribbon plug, Samtec FFSD: 5 x 1.27 + 4.19 long, 3.05 wide, plus 0.9 mm for the key on either side (estimate)
j = {p.GetNumber(): p for p in b.FindFootprintByReference("J1").Pads()}
at = lambda n: (mm(j[n].GetPosition().x) - 100, 100 - mm(j[n].GetPosition().y))
cx, cy = (at("1")[0] + at("10")[0]) / 2, (at("1")[1] + at("10")[1]) / 2
hx, hy = (5.27, 2.43) if abs(at("1")[0] - at("9")[0]) > 1 else (2.43, 5.27)
v = math.hypot(max(abs(3 - cx) - hx, 0), max(abs(-3 - cy) - hy, 0)) - 10
check("ribbon plug to the cell (limit 0.5)", v, v >= 0.5)
others = [(f.GetReference(), f.GetCourtyard(pcbnew.B_CrtYd).BBox()) for f in b.GetFootprints()
          if f.GetReference() in ("SW1",)]
v, k = min((math.hypot(max(mm(q.GetLeft()) - 100 - cx - hx, cx - hx - mm(q.GetRight()) + 100, 0),
                       max(100 - mm(q.GetBottom()) - cy - hy, cy - hy - 100 + mm(q.GetTop()), 0)), r) for r, q in others)
check(f"ribbon plug to {k}'s courtyard (limit 0.1)", v, v >= 0.1)
under = sorted({k[1] for k, p in P.items() if k[0] == "U1" and p.GetNetname() and not p.GetNetname().startswith("unconnected")
                and max(box(p)[2] + 0.17, max(abs(box(p)[1]), abs(box(p)[3])) - 5) < 0.25})
check(f"module pads in use that an iron can't reach {under} (limit 0)", len(under), not under, "pads")
sys.exit(bool(fails))
