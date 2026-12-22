#!/usr/bin/env python3
"""Route the Puck floorplan. Run with KiCad's Python after gen_floorplan.py, with KiCad closed. Needs clang++.

The neck, the tongue and the two hidden module pads are drawn by hand below; router.cpp does the rest under these rules.
Then the ground is poured on both sides and stitched. OVERWRITES the tracks in puck.kicad_pcb: once the board has been
edited by hand in KiCad, do not run it again.
"""
import math
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import pcbnew

HW = Path(__file__).resolve().parent.parent
PCB = Path(sys.argv[1]) if len(sys.argv) > 1 else HW / "puck.kicad_pcb"
mm, tomm = pcbnew.FromMM, pcbnew.ToMM
V = lambda x, y: pcbnew.VECTOR2I(mm(100 + x), mm(100 - y))
board = pcbnew.LoadBoard(str(PCB))
for t in list(board.GetTracks()):
    board.Delete(t)
for z in [z for z in board.Zones() if not z.GetIsRuleArea()]:
    board.Delete(z)
F, B = pcbnew.F_Cu, pcbnew.B_Cu
nets = {str(k): v for k, v in board.GetNetsByName().items()}
shapes = []                                                     # copper drawn by hand, passed to the router as obstacles


def track(net, layer, w, *pts, keep=True):
    for a, b in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(V(*a)); t.SetEnd(V(*b)); t.SetWidth(mm(w)); t.SetLayer(layer); t.SetNet(nets[net])
        board.Add(t)
        if keep:
            shapes.append((net, int(layer == B), *a, *b, w / 2))


def via(net, x, y, keep=True):
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(V(x, y)); v.SetWidth(mm(0.6)); v.SetDrill(mm(0.3)); v.SetNet(nets[net])
    board.Add(v)
    if keep:
        shapes.extend((net, l, x, y, x, y, 0.3) for l in (0, 1))


# ---- the neck: four 0.127 mm tracks, front only (H-5), GND, SDA, SCL, VDD from the top
N = 0.127
track("GND", F, N, (15.0, 1.5), (15.3, 0.93), (25.7, 0.93), (26.45, 1.72), (28.35, 1.72), (28.5, 1.57), (28.5, 1.15))
track("/SDA", F, N, (14.2, 2.17), (14.2, 0.8), (14.69, 0.31), (25.45, 0.31), (26.29, 1.15), (26.95, 1.15))
track("/SCL", F, N, (14.2, -2.17), (14.2, -0.8), (14.69, -0.31), (25.75, -0.31), (26.41, 0.35), (26.95, 0.35))
track("VDD", F, N, (14.2, -3.83), (15.1, -2.93), (15.1, -1.1), (15.27, -0.93), (26.6, -0.93))
track("VDD", F, N, (27.1, -1.0), (27.6, -0.35), (28.35, -0.35), (28.5, -0.2), (28.5, 0.35))
track("GND", F, N, (28.5, 1.15), (28.6, 1.15), (28.83, 0.92), (28.83, -0.85), (28.43, -1.25))
via("GND", 15.0, 1.5)
# ---- module pads 40 and 47 sit behind the edge row: thin escapes between the edge pads
track("/nRESET", F, N, (-5.07, 3.75), (-5.07, 5.4))
track("/SWO", F, N, (-8.27, 3.75), (-8.27, 5.4))

# ---- the crystal: short, direct, front only
track("/XL1", F, 0.15, (-1.27, -3.2), (-0.6, -3.2), (0.35, -4.15), (1.25, -4.15))
track("/XL1", F, 0.15, (0.67, -4.15), (0.67, -5.9))
track("/XL2", F, 0.15, (-1.27, -2.4), (-0.4, -2.4), (0.35, -1.65), (1.25, -1.65))
track("/XL2", F, 0.15, (0.67, -1.65), (0.67, 0))

# ---- power crosses SCL behind R1, outside the battery clip; the clip's own net comes up beside it
via("VDD", 13.9, 3.1)
track("VDD", F, 0.3, (14.2, 3.83), (13.9, 3.53), (13.9, 3.1))
track("VDD", B, 0.3, (13.9, 3.1), (14.1, 2.9), (14.1, 1.5), (15.1, 0.5), (15.1, -3.5))
via("VDD", 15.1, -3.5)
track("VDD", F, 0.3, (15.1, -3.5), (14.77, -3.83), (14.2, -3.83))
via("Net-(BT1-+)", 13.2, 5.0)
track("Net-(BT1-+)", B, 0.4, (13.2, 5.0), (13.2, -0.4), (13.6, -0.8))

# ---- the router's rules
WIDTH = {"VDD": 0.3, "+BATT": 0.4, "Net-(BT1-+)": 0.4}
STUB = {"/nRESET": (-5.07, 3.75), "/SWO": (-8.27, 3.75)}
lines, padlines, gnd = [], [], 0
order = ["Net-(D1-A)", "Net-(D2-A)", "Net-(BT1-+)", "+BATT", "VDD", "/LED_TX", "/LED_FAULT", "/SWDIO", "/SWDCLK",
         "/SWO", "/nRESET", "/UART_TX", "/UART_RX", "/SCL", "/SDA"]
for n in order:
    lines.append(f"NET {n} {WIDTH.get(n, 0.2) / 2} 0")
allpads = [(f.GetReference(), p) for f in board.GetFootprints() for p in f.Pads()]
for ref, p in allpads:
    q = p.GetBoundingBox()
    r = (tomm(q.GetLeft()) - 100, 100 - tomm(q.GetBottom()), tomm(q.GetRight()) - 100, 100 - tomm(q.GetTop()))
    c = ((r[0] + r[2]) / 2, (r[1] + r[3]) / 2)
    net = p.GetNetname() or "-"
    if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:   # unplated hole: both layers; 0.5 mm from any via hole
        for l in (0, 1):
            padlines.append(f"S - {l} {c[0]} {c[1]} {c[0]} {c[1]} {(r[2] - r[0]) / 2 + 0.2}")
        continue
    l = int(p.IsOnLayer(B))
    name = net if net in order else ("GND" if net == "GND" else "-")
    if net == "GND" and not l and c[0] < 15:                     # each front ground pad gets its own way down
        gnd += 1
        name = f"GND{gnd}"
        lines.append(f"NET {name} 0.125 1")
        padlines.append(f"PAD {name} 0 {r[0] + .1} {r[1] + .1} {r[2] - .1} {r[3] - .1}")
    elif net in order and c[0] < 15 and (ref, p.GetNumber()) != ("R1", "1"):
        if net in STUB and ref == "U1":
            x = STUB[net][0]
            padlines.append(f"PAD {net} 0 {x - .05} 5.35 {x + .05} 5.45")
        else:
            m = 0.15 * (r[2] - r[0]) if p.GetShape() == pcbnew.PAD_SHAPE_CIRCLE else 0.1   # stay on a round pad's copper
            padlines.append(f"PAD {net} {l} {r[0] + m} {r[1] + m} {r[2] - m} {r[3] - m}")
            if (ref, p.GetNumber()) == ("R2", "1"):
                padlines.append("MORE VDD 0 13.8 -4.1 14.6 -3.6")
            if ref == "BT1" and c[0] > 0:
                padlines.append(f"MORE {net} 0 13.1 4.9 13.3 5.1")
    if (ref, p.GetNumber()) == ("BT1", "2"):                     # the cell's bare contact: ground vias may land in it
        continue
    if p.GetShape() == pcbnew.PAD_SHAPE_CIRCLE:
        padlines.append(f"S {name} {l} {c[0]} {c[1]} {c[0]} {c[1]} {(r[2] - r[0]) / 2}")
    else:
        padlines.append(f"S {name} {l} {r[0]} {r[1]} {r[2]} {r[3]} 0")
for s in shapes:
    padlines.append("S " + (s[0] if s[0] in order else "GND1" if s[0] == "GND" else "-") + " " + " ".join(map(str, s[1:])))
padlines = [x.replace("S GND ", "S GND1 ") for x in padlines]
rules = [
    "BAN 7 -17.5 -17.5 -12.37 17.5",                            # antenna strip
    "BAN 7 15.5 -17.5 17.5 17.5",                               # neck
    "BAN 1 -16.2 -4.3 -1.62 3.35",                              # front, under the module: nothing but its pads
    "BAN 4 -16.2 -5.3 -0.7 3.35",
    "BAN 1 -0.6 -4.6 2.4 -1.1",                                 # front, under the crystal
    "BAN 1 -3.4 3.35 -1.62 5.3",
    "BAN 4 -16.2 3.35 -0.7 5.3",
    "DISC 1 3 -3 10.2",                                         # back, under the cell: ground only
    "BAN 8 -7.9 -14.5 13.9 2.5", "BAN 8 -5.8 2.5 11.8 4.7", "BAN 8 -8.9 -5.6 14.7 -0.2",   # back, under the clip's metal
    "COST 1 -12.4 -5.3 -0.7 5.3",                               # back, under the module: keep the ground whole
    "COST 1 -7 -17 13 -3",
]
for a in (50, 130, 230, 300):
    rules.append(f"DISC 0 {16.2 * math.cos(math.radians(a))} {16.2 * math.sin(math.radians(a))} 1.5")
exe = HW / "tools" / ".router"
subprocess.run(["clang++", "-O2", "-std=c++17", "-o", str(exe), str(HW / "tools/router.cpp")], check=True)
text = "\n".join(lines + padlines + rules)
tries = [subprocess.Popen([str(exe), str(h), str(m)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
         for h, m in ((1.5, 4), (0.8, 3), (3, 6), (2, 5))]      # four settings side by side; keep the shortest clean result
with ThreadPoolExecutor() as pool:
    outs = list(pool.map(lambda t: t.communicate(text), tries))


def score(k):
    out, err = outs[k]
    last = err.strip().splitlines()[-1] if err.strip() else ""
    clean = tries[k].returncode == 0 and ": 0 clashes" in last
    rows = [l.split() for l in out.splitlines()]
    return (not clean, sum(math.dist([float(x) for x in r[3:5]], [float(x) for x in r[5:7]]) if r[0] == "T" else 3 for r in rows))


best = min(range(4), key=score)
for k in range(4):
    print("picked" if k == best else "      ", outs[k][1].strip().splitlines()[-1][:200], f"length {score(k)[1]:.0f}")
class job: stdout, stderr, returncode = outs[best][0], outs[best][1], tries[best].returncode
exe.unlink()
if job.returncode:
    sys.exit(1)
for l in job.stdout.splitlines():
    k, n, *v = l.split()
    n = "GND" if n.startswith("GND") else n
    v = [float(x) for x in v]
    if k == "T":
        track(n, B if v[0] else F, v[5], (v[1], v[2]), (v[3], v[4]))
    else:
        via(n, *v)

# ---- ground on both sides, stitched
for layer in (F, B):
    z = pcbnew.ZONE(board)
    z.SetLayer(layer); z.SetNet(nets["GND"]); z.SetZoneName("GND front" if layer == F else "GND back")
    z.SetLocalClearance(mm(0.2)); z.SetMinThickness(mm(0.2))
    z.SetThermalReliefGap(mm(0.25)); z.SetThermalReliefSpokeWidth(mm(0.3))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    o = z.Outline(); o.NewOutline()
    for i in range(120):
        a = i * math.pi / 60
        o.Append(V(max(-12.37, min(15.5, 16.5 * math.cos(a))), 16.5 * math.sin(a)))
    board.Add(z)
filler = pcbnew.ZONE_FILLER(board)
filler.Fill(board.Zones())
zones = {z.GetLayer(): z for z in board.Zones() if not z.GetIsRuleArea()}
holes = [(tomm(t.GetPosition().x) - 100, 100 - tomm(t.GetPosition().y)) for t in board.GetTracks() if t.GetClass() == "PCB_VIA"]
holes += [(tomm(p.GetPosition().x) - 100, 100 - tomm(p.GetPosition().y)) for r, p in allpads if p.GetDrillSize().x]
gv = [(tomm(t.GetPosition().x) - 100, 100 - tomm(t.GetPosition().y)) for t in board.GetTracks()
      if t.GetClass() == "PCB_VIA" and t.GetNetname() == "GND"]
padboxes = [p.GetBoundingBox() for r, p in allpads if (r, p.GetNumber()) != ("BT1", "2")]
added = 0
contact = lambda l, x, y: l == B and math.dist((x, y), (3, -3)) < 8.4       # the cell's ground contact is copper too
solid = lambda x, y: all(contact(l, x, y) or z.GetFilledPolysList(l).Contains(V(x + d * 0.32 * math.cos(k * math.pi / 6), y + d * 0.32 * math.sin(k * math.pi / 6)))
                         for l, z in zones.items() for k in range(12) for d in (0, 1)) and \
    not any(q.Contains(V(x + 0.32 * math.cos(k * math.pi / 6), y + 0.32 * math.sin(k * math.pi / 6))) for q in padboxes for k in range(12))
for gx, gy in ((-11.6, -4.65), (-1.27, -4.8), (-1.27, 4.4), (-12.17, 4.65)):   # two vias beside each module ground pad group
    spots = sorted((math.dist((gx, gy), (gx + i / 10, gy + j / 10)), gx + i / 10, gy + j / 10) for i in range(-25, 26) for j in range(-25, 26))
    for d, x, y in spots:
        if sum(math.dist((gx, gy), h) < 2.5 for h in gv) >= 2:
            break
        if d < 2.5 and not (-16.2 < x < -0.7 and abs(y) < 5.35) and all(math.dist((x, y), h) >= 0.8 for h in holes) and solid(x, y):
            via("GND", x, y); holes.append((x, y)); gv.append((x, y)); added += 1
for iy in range(-32, 33):                                       # a via wherever both pours are solid and none is within 2.6 mm
    for ix in range(-25, 31):
        x, y = ix * 0.5, iy * 0.5
        if -16.2 < x < -0.4 and abs(y) < 5.6 or any(math.dist((x, y), h) < 2.6 for h in holes):
            continue
        ring = [(x + 0.42 * math.cos(k * math.pi / 6), y + 0.42 * math.sin(k * math.pi / 6)) for k in range(12)] + [(x, y)]
        if all(z.GetFilledPolysList(l).Contains(V(*p)) for l, z in zones.items() for p in ring) and \
                not any(q.Contains(V(*p)) for q in padboxes for p in ring):
            via("GND", x, y); holes.append((x, y)); added += 1
board.BuildConnectivity()
left = lambda: board.GetConnectivity().GetUnconnectedCount(False)
base = left()
for t in [t for t in board.GetTracks() if t.GetClass() == "PCB_TRACK" and tomm(t.GetLength()) < 0.3]:
    board.Remove(t)                                             # a stub this short that joins nothing goes
    board.BuildConnectivity()
    if left() > base:
        board.Add(t)
filler.Fill(board.Zones())
board.BuildConnectivity()
pcbnew.SaveBoard(str(PCB), board)
tr = [t for t in board.GetTracks()]
print(f"{sum(t.GetClass() == 'PCB_TRACK' for t in tr)} track segments, {sum(t.GetClass() == 'PCB_VIA' for t in tr)} vias "
      f"({added} stitching), {board.GetConnectivity().GetUnconnectedCount(False)} connections left")
