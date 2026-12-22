#!/usr/bin/env python3
"""Routing checks DRC does not do. Run with KiCad's Python after route.py. Exit 1 on any failure."""
import math
import sys
from pathlib import Path
import pcbnew

b = pcbnew.LoadBoard(sys.argv[1] if len(sys.argv) > 1 else str(Path(__file__).resolve().parent.parent / "puck.kicad_pcb"))
mm = pcbnew.ToMM
at = lambda v: (mm(v.x) - 100, 100 - mm(v.y))
F, B = pcbnew.F_Cu, pcbnew.B_Cu
vias = [(t.GetNetname(), *at(t.GetPosition())) for t in b.GetTracks() if t.GetClass() == "PCB_VIA"]
tracks = [(t.GetNetname(), t.GetLayer(), mm(t.GetWidth()), at(t.GetStart()), at(t.GetEnd())) for t in b.GetTracks() if t.GetClass() == "PCB_TRACK"]
fills = {z.GetLayer(): z.GetFilledPolysList(z.GetLayer()) for z in b.Zones() if not z.GetIsRuleArea()}
fails = []


def check(name, value, ok):
    print(f"{'ok  ' if ok else 'FAIL'} {name}: {value}")
    if not ok:
        fails.append(name)


def along(a, c, step=0.05):
    n = max(1, int(math.dist(a, c) / step))
    return [(a[0] + (c[0] - a[0]) * i / n, a[1] + (c[1] - a[1]) * i / n) for i in range(n + 1)]


def solid(layer, x, y):
    return fills[layer].Contains(pcbnew.VECTOR2I(pcbnew.FromMM(100 + x), pcbnew.FromMM(100 - y)))


b.BuildConnectivity()
n = b.GetConnectivity().GetUnconnectedCount(False)
check("unrouted connections (limit 0)", n, n == 0)
cut = [t for t in tracks if min(t[3][0], t[4][0]) < 20 < max(t[3][0], t[4][0])]
nets = sorted(t[0] for t in cut)
check("nets crossing the neck", nets, nets == ["/SCL", "/SDA", "GND", "VDD"])
neck = [t for t in tracks if any(16.5 < x < 25.4 for x, _ in along(t[3], t[4]))]
check("neck copper on the front only, 0.127 mm wide", {(b.GetLayerName(t[1]), round(t[2], 3)) for t in neck},
      all(t[1] == F and abs(t[2] - 0.127) < 1e-4 for t in neck))
v = min(1.5 - abs(y) - t[2] / 2 for t in neck for x, y in along(t[3], t[4]) if 16.5 < x < 25.4)
check("neck copper to the edge, mm (limit 0.5)", round(v, 3), v >= 0.499)
heat = (0.8 * 3 * 1.6 + 390 * sum(t[2] for t in cut) * 0.035) / 10       # same model as docs/simulation/s7/neck.py
check("neck heat flow, mW/K (limit 1.2)", round(heat, 2), heat <= 1.2)
v = sum(15.5 < x < 25.9 for _, x, _ in vias)
check("vias in the neck (limit 0)", v, v == 0)
v = [x for x in vias if abs(x[1] - 27.65) < 1.7 and abs(x[2] - 0.75) < 1.7]
check("vias under or beside the sensor (limit 0)", len(v), not v)
lane = {t[0] for t in tracks if t[1] == B and t[0] not in ("GND", "Net-(BT1-+)") for x, y in along(t[3], t[4]) if -7 < x < 13 and y < -3}
lane |= {n for n, x, y in vias if n not in ("GND", "Net-(BT1-+)") and -7 < x < 13 and y < -3}
check("nets on the back in the cell's exit path, clip's own net aside (limit 0)", sorted(lane), not lane)
disc = {t[0] for t in tracks if t[1] == B and t[0] != "GND" and any(math.dist(p, (3, -3)) < 10 + t[2] / 2 for p in along(t[3], t[4]))
        and t[0] != "Net-(BT1-+)"} | {n for n, x, y in vias if n not in ("GND", "Net-(BT1-+)") and math.dist((x, y), (3, -3)) < 10.3}
check("nets on the back under the 20 mm cell (limit 0)", sorted(disc), not disc)
low = min([min(t[3][0], t[4][0]) - t[2] / 2 for t in tracks] + [x - 0.3 for _, x, _ in vias]
          + [mm(p.BBox().GetLeft()) - 100 for p in fills.values()])
check("copper into the antenna strip, mm clear (limit 0)", round(low + 12.37, 3), low >= -12.371)
grid = [(-12.2 + i * 0.1, -5.2 + j * 0.1) for i in range(116) for j in range(105)]
gnd = [p for f in b.GetFootprints() for p in f.Pads() if p.GetNetname() == "GND" and p.IsOnLayer(B)]    # ground pads are ground copper too
on = lambda x, y: any(p.HitTest(pcbnew.VECTOR2I(pcbnew.FromMM(100 + x), pcbnew.FromMM(100 - y))) for p in gnd)
v = sum(solid(B, *p) or on(*p) for p in grid) / len(grid)
check("ground on the back under the module, share of area (limit 0.60)", round(v, 2), v >= 0.60)    # was 0.70 for the MDBT50Q, see stack-up.md
v = sum(solid(B, *p) or on(*p) or solid(F, *p) for p in grid) / len(grid)
check("ground on either side under the module, share of area (limit 0.80)", round(v, 2), v >= 0.80)
a = sorted((fills[B].Outline(i).Area() / 1e12 for i in range(fills[B].OutlineCount())), reverse=True)
check("B.Cu ground: pieces, and share in the largest (limit 0.8)", (len(a), round(a[0] / sum(a), 2)), a[0] / sum(a) >= 0.8)
loose = []                                                      # the front is cut up by tracks: each piece must be tied to the back
for i in range(fills[F].OutlineCount()):
    o = pcbnew.SHAPE_POLY_SET(fills[F].Outline(i))
    n = sum(net == "GND" and o.Collide(pcbnew.VECTOR2I(pcbnew.FromMM(100 + x), pcbnew.FromMM(100 - y)), pcbnew.FromMM(0.31)) for net, x, y in vias)
    area = fills[F].Outline(i).Area() / 1e12
    if n < (2 if area > 10 else 1):
        loose.append((round(area, 1), n))
check("front ground pieces short of vias, (mm2, vias) (limit: 2 vias, or 1 under 10 mm2)", loose, not loose)
for name, x, y in (("1", -11.97, -4.6), ("12", -0.57, -4.2), ("24", -0.57, 4.2), ("39", -11.97, 4.6)):
    v = sum(n == "GND" and math.dist((x, y), (a, c)) < 2.5 for n, a, c in vias)
    check(f"ground vias within 2.5 mm of module pad {name} (limit 2)", v, v >= 2)
bad = []
for f in b.GetFootprints():
    for p in f.Pads():
        q = p.GetBoundingBox()
        if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH or (f.GetReference(), p.GetNumber()) == ("BT1", "2"):
            continue
        for n, x, y in vias:
            (l, t), (r, d) = at(q.GetPosition()), at(q.GetEnd())
            gap = math.dist((x, y), at(p.GetPosition())) - (r - l) / 2 if p.GetShape() == pcbnew.PAD_SHAPE_CIRCLE else \
                math.hypot(max(l - x, x - r, 0), max(d - y, y - t, 0))
            if gap < 0.15 - 1e-6:   # the drill itself in the pad
                bad.append(f"{f.GetReference()}.{p.GetNumber()}")
check("via holes in soldered pads (limit 0)", bad, not bad)
thin = {(t[0], round(t[2], 3)) for t in tracks if t[0] in ("VDD", "+BATT", "Net-(BT1-+)") and t[2] < 0.299 and max(t[3][0], t[4][0]) < 14}
check("power tracks under 0.3 mm away from the neck (limit 0)", sorted(thin), not thin)
print("track length, mm:", {n: round(sum(math.dist(t[3], t[4]) for t in tracks if t[0] == n), 1) for n in ("/XL1", "/XL2", "/SDA", "/SCL")})
sys.exit(bool(fails))
