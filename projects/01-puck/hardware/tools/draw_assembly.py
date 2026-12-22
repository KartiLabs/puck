"""Assembly drawing as a PDF: front, back and parts table. Run by export_fab.py with KiCad's Python.

    draw_assembly.py BOARD.kicad_pcb BOM.csv OUT.pdf
KiCad's own Fab plot prints the part names on top of each other at this size, so this draws its own.
"""
import csv
import math
import sys

import pcbnew

PCB, BOM, OUT = sys.argv[1:4]
board = pcbnew.LoadBoard(PCB)
W, H, K = 792, 612, 72 / 25.4            # US letter, landscape; points per mm
S = 4.6                                  # times real size
FUNCTION = {"TP1": "+BATT", "TP2": "VDD", "TP3": "GND", "TP4": "SCL", "TP5": "SDA", "TP6": "GND", "TP7": "TX (out)", "TP8": "RX (in)"}
pages = []


class Page:
    def __init__(self, title, note):
        self.o = []
        self.text(36, H - 40, title, 15, bold=True)
        self.text(36, H - 56, note, 9)

    def text(self, x, y, s, size, bold=False, rot=0, centre=False, grey=0):
        w = sum({"i": .25, "l": .25, "1": .55, " ": .28, "W": .94, "M": .83}.get(c, .56) for c in s) * size
        a = math.radians(rot)
        if centre:
            x -= math.cos(a) * w / 2 - math.sin(a) * size * .35
            y -= math.sin(a) * w / 2 + math.cos(a) * size * .35
        esc = s.replace("\\", r"\\").replace("(", r"\(").replace(")", r"\)")
        self.o.append(f"{grey} g BT /F{2 if bold else 1} {size} Tf {math.cos(a):.4f} {math.sin(a):.4f} {-math.sin(a):.4f} {math.cos(a):.4f} {x:.2f} {y:.2f} Tm ({esc}) Tj ET")

    def poly(self, pts, fill=None, line=0.6, close=True):
        d = " ".join(f"{x:.2f} {y:.2f} {'l' if i else 'm'}" for i, (x, y) in enumerate(pts)) + (" h" if close else "")
        self.o.append(f"{line} w {'' if fill is None else f'{fill} g '}0 G {d} {'S' if fill is None else 'B' if line else 'f'}")

    def dot(self, x, y, r):
        self.poly([(x + r * math.cos(i * math.pi / 8), y + r * math.sin(i * math.pi / 8)) for i in range(16)], 0, 0)


def outline(ps):
    for i in range(ps.OutlineCount()):
        yield ps.Outline(i)
        for h in range(ps.HoleCount(i)):
            yield ps.Hole(i, h)


def points(chain):
    return [(chain.CPoint(i).x, chain.CPoint(i).y) for i in range(chain.PointCount())]


edges = pcbnew.SHAPE_POLY_SET()
board.GetBoardPolygonOutlines(edges, True)
for back in (False, True):
    pg = Page(f"Puck rev A: {'back' if back else 'front'} assembly, {S} x real size",
              ("Seen from the back. " if back else "Seen from the front. ") +
              ("Fit after the front. The cell goes in last, + side facing you. J1 pin 1 is at the dot." if back else
               "Dot = pin 1. K = cathode (LED). Resistors, capacitors, L2 and L3 have no polarity. Right-hand frame is cut off after soldering."))

    def at(x, y, back=back):
        mx = pcbnew.ToMM(x) - 106.6
        return W / 2 + (-mx if back else mx) * S * K, H / 2 - 16 - (pcbnew.ToMM(y) - 100) * S * K

    for c in outline(edges):
        pg.poly([at(*p) for p in points(c)], line=1.1)
    layer = pcbnew.B_Cu if back else pcbnew.F_Cu
    fab = pcbnew.B_Fab if back else pcbnew.F_Fab
    todo = []
    for f in board.GetFootprints():
        ref = f.GetReference()
        if f.IsFlipped() != back or ref.startswith("MB"):
            continue
        for p in f.Pads():
            if p.IsOnLayer(layer):
                for c in outline(p.GetEffectivePolygon(layer)):
                    pg.poly([at(*q) for q in points(c)], 0.94 if ref == "BT1" else 0.78, 0.3)
        body = []
        for g in f.GraphicalItems():
            if g.GetLayer() != fab or not isinstance(g, pcbnew.PCB_SHAPE):
                continue
            a, b = g.GetStart(), g.GetEnd()
            if g.GetShape() == pcbnew.SHAPE_T_RECT:
                pts = [(a.x, a.y), (b.x, a.y), (b.x, b.y), (a.x, b.y), (a.x, a.y)]
            elif g.GetShape() == pcbnew.SHAPE_T_POLY:
                pts = [q for c in outline(g.GetPolyShape()) for q in points(c)]
                pts.append(pts[0])
            elif g.GetShape() == pcbnew.SHAPE_T_ARC:
                c, r = g.GetCenter(), g.GetRadius()
                a0, sw = g.GetArcAngleStart().AsRadians(), g.GetArcAngle().AsRadians()
                pts = [(c.x + r * math.cos(a0 + sw * i / 24), c.y + r * math.sin(a0 + sw * i / 24)) for i in range(25)]
            elif g.GetShape() == pcbnew.SHAPE_T_CIRCLE:
                c, r = g.GetCenter(), g.GetRadius()
                pts = [(c.x + r * math.cos(i * math.pi / 24), c.y + r * math.sin(i * math.pi / 24)) for i in range(49)]
            else:
                pts = [(a.x, a.y), (b.x, b.y)]
            pg.poly([at(*q) for q in pts], line=0.7, close=False)
            body += pts
        todo.append((ref, f, body))
    for ref, f, body in todo:
        if ref in FUNCTION:
            x, y = at(f.GetPosition().x, f.GetPosition().y)
            pg.text(x, y, ref, 6.5, True, centre=True)
            left = f.GetPosition().x > pcbnew.FromMM(105)       # labels sit outside the row of pads
            if left:
                pg.text(x, y + 17, FUNCTION[ref], 8, centre=True)
            else:
                pg.text(x + 13, y - 3, FUNCTION[ref], 7.5)
            continue
        xs, ys = [p[0] for p in body], [p[1] for p in body]
        (x0, y0), (x1, y1) = at(min(xs), min(ys)), at(max(xs), max(ys))
        w, h = abs(x1 - x0), abs(y1 - y0)
        size = min(20, 1.35 * max(w, h) / len(ref), 0.8 * min(w, h))
        x, y = (x0 + x1) / 2, (y0 + y1) / 2
        if ref == "BT1":
            size, y = 20, y - 8
        rot = 90 if h > w * 1.2 else 0
        pw = 0.6 * size * len(ref) / 2
        box = [(-pw, -size * .5), (pw, -size * .5), (pw, size * .5), (-pw, size * .5)]
        pg.poly([(x + (-v if rot else u), y + (u if rot else v)) for u, v in box], 0.94 if ref == "BT1" else 1, 0)
        pg.text(x, y, ref, round(size, 1), True, rot, True)
        one = next((p for p in f.Pads() if p.GetNumber() == "1"), None)
        px, py = at(one.GetPosition().x, one.GetPosition().y)
        d = math.hypot(px - x, py - y) or 1
        if ref in ("D1", "D2"):
            pg.text(px + (px - x) / d * 14, py, "K", 10, True, centre=True)
        elif ref in ("Q1", "J1", "U1", "U2"):
            q = one.GetEffectivePolygon(layer).BBox()
            ax, ay = at(q.GetLeft(), q.GetTop())
            bx, by = at(q.GetRight(), q.GetBottom())
            hw, hh = abs(ax - bx) / 2, abs(ay - by) / 2
            # beyond the pad's end, along its long side, away from the body
            pg.dot(*((px + math.copysign(hw + 5, px - x), py) if hw >= hh else (px, py + math.copysign(hh + 5, py - y))), 2.6)
    pages.append(pg)

pg = Page("Puck rev A: parts on the board", "One board. Same data as the board BOM (CSV).")
cols = (36, 110, 145, 260, 380, 500)
y = H - 86
for x, t in zip(cols, ("Ref", "Qty", "Value", "Rating", "Maker", "Part number")):
    pg.text(x, y, t, 10, True)
for r in csv.DictReader(open(BOM, encoding="utf-8")):
    y -= 19
    pg.poly([(36, y + 13), (W - 36, y + 13)], line=0.3, close=False)
    for x, k in zip(cols, ("Designator", "Qty", "Value", "Rating", "Manufacturer", "MPN")):
        pg.text(x, y, r[k], 10)
pages.append(pg)

objs = ["<< /Type /Catalog /Pages 2 0 R >>",
        f"<< /Type /Pages /Count {len(pages)} /Kids [{' '.join(f'{5 + 2 * i} 0 R' for i in range(len(pages)))}] >>",
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>"]
for i, p in enumerate(pages):
    c = "\n".join(p.o)
    objs += [f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {W} {H}] /Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> /Contents {6 + 2 * i} 0 R >>",
             f"<< /Length {len(c.encode('cp1252'))} >>\nstream\n{c}\nendstream"]
out, off = b"%PDF-1.4\n", []
for i, o in enumerate(objs, 1):
    off.append(len(out))
    out += f"{i} 0 obj\n{o}\nendobj\n".encode("cp1252")
x = len(out)
out += (f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n" + "".join(f"{v:010d} 00000 n \n" for v in off)
        + f"trailer << /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{x}\n%%EOF\n").encode()
open(OUT, "wb").write(out)
