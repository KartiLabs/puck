"""Turn the exported STLs to lie on the print bed, check them, and draw the 1:1 cutting templates.

    python3 tools/print_files.py           # after render_export.py. Standard library only.
Safe to run again: it marks the files it has turned.
"""
import json
import math
import struct
import sys
from pathlib import Path

EXP = Path(__file__).resolve().parent.parent / "export"
info = json.loads((EXP / "cut-outlines.json").read_text())
FLIP = {"front_shell"}                   # prints outside face down; the others keep their pose
fails = 0


def check(name, ok, note=""):
    global fails
    fails += not ok
    print("ok  " if ok else "FAIL", name, note)


for f in sorted((EXP / "stl").glob("*.stl")):
    raw = f.read_bytes()
    n = struct.unpack("<I", raw[80:84])[0]
    tris = [[struct.unpack_from("<3f", raw, 84 + 50 * i + 12 + 12 * k) for k in range(3)] for i in range(n)]
    if f.stem in FLIP and raw[:4] != b"Puck":                   # half turn about x: a rotation, so left and right stay correct
        tris = [[(x, -y, -z) for x, y, z in t] for t in tris]
    low = min(p[2] for t in tris for p in t)
    tris = [[(x, y, z - low) for x, y, z in t] for t in tris]
    out, vol, edges, thin = [], 0.0, {}, 0
    for a, b, c in tris:
        u, v = [b[i] - a[i] for i in range(3)], [c[i] - a[i] for i in range(3)]
        m = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
        L = math.sqrt(sum(q * q for q in m)) or 1
        vol += sum(a[i] * (b[(i + 1) % 3] * c[(i + 2) % 3] - b[(i + 2) % 3] * c[(i + 1) % 3]) for i in range(3)) / 6
        out.append(struct.pack("<12fH", *(q / L for q in m), *a, *b, *c, 0))
        for p, q in ((a, b), (b, c), (c, a)):
            edges[(p, q)] = edges.get((p, q), 0) + 1
    loose = sum(1 for (p, q), k in edges.items() if edges.get((q, p), 0) != k)
    size = [max(p[i] for t in tris for p in t) - min(p[i] for t in tris for p in t) for i in range(3)]
    want = info["volume_mm3"]["pcb" if f.stem == "board_dummy" else f.stem]
    check(f"{f.stem}: closed mesh, volume as the solid", loose == 0 and abs(vol / want - 1) < 0.005,
          f"{n} triangles, {loose} open edges, {vol:.0f} against {want:.0f} mm3, {size[0]:.2f} x {size[1]:.2f} x {size[2]:.2f} mm")
    f.write_bytes(b"Puck rev A, mm".ljust(80, b" ") + struct.pack("<I", n) + b"".join(out))

# ---- cutting templates: A4 and US letter both fit
K = 72 / 25.4
W, H = 595, 792
c = []


def text(x, y, s, size=9, bold=False):
    s = s.replace("(", r"\(").replace(")", r"\)")
    c.append(f"0 g BT /F{2 if bold else 1} {size} Tf {x:.1f} {y:.1f} Td ({s}) Tj ET")


def draw(name, cx, cy):
    for loop in info["outlines_mm"][name]:
        c.append("0.35 w 0 G " + " ".join(f"{cx + x * K:.2f} {cy + y * K:.2f} {'l' if i else 'm'}" for i, (x, y) in enumerate(loop)) + " h S")


text(40, 752, "Puck rev A: cutting templates, real size", 15, True)
text(40, 736, "Print at 100 % (not \"fit to page\"). The bar must measure 50.0 mm before you cut anything.")
c.append(f"1 w 0 G 40 712 m {40 + 50 * K:.2f} 712 l S 40 707 m 40 717 l S {40 + 50 * K:.2f} 707 m {40 + 50 * K:.2f} 717 l S")
text(40 + 50 * K + 8, 709, "50.0 mm")
text(40, 676, "1. Foam, one of each per Puck (1.6 mm closed-cell silicone sheet)", 11, True)
draw("foam_ring", 120, 600)
draw("foam_neck_lower", 185, 600)
draw("foam_neck_upper", 215, 600)
text(300, 640, "Ring: sits on the back cap's rim.")
text(300, 626, "The gap at the round end is for the cap's hook.")
text(300, 612, "Long strip: back cap, under the sensor neck.")
text(300, 598, "Short strip: front shell, over the neck.")
text(300, 584, "Measure the sheet first: 1.25 to 2.0 mm is usable.")
text(40, 510, "2. Vent membrane, one per Puck", 11, True)
draw("membrane", 60, 460)
text(300, 480, "Glue only the outer 1.1 mm, to the flat pad inside the front shell.")
text(300, 466, "Keep glue off the area over the vents.")
text(40, 390, "3. Board without its breakaway frame, for a paper fit check", 11, True)
draw("pcb", 120, 310)
text(300, 340, "Cut it out and drop it into the printed front shell.")
text(300, 326, "The board_dummy.stl print does the same job in 3D.")
body = "\n".join(c)
objs = ["<< /Type /Catalog /Pages 2 0 R >>", "<< /Type /Pages /Count 1 /Kids [5 0 R] >>",
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>", "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>",
        f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {W} {H}] /Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> /Contents 6 0 R >>",
        f"<< /Length {len(body)} >>\nstream\n{body}\nendstream"]
pdf, off = "%PDF-1.4\n", []
for i, o in enumerate(objs, 1):
    off.append(len(pdf))
    pdf += f"{i} 0 obj\n{o}\nendobj\n"
x = len(pdf)
pdf += f"xref\n0 7\n0000000000 65535 f \n" + "".join(f"{v:010d} 00000 n \n" for v in off) + f"trailer << /Size 7 /Root 1 0 R >>\nstartxref\n{x}\n%%EOF\n"
(EXP / "cutting-templates.pdf").write_text(pdf)
ring = [q for loop in info["outlines_mm"]["foam_ring"] for q in loop]
box = [(min(q[i] for q in ring), max(q[i] for q in ring)) for i in (0, 1)]
check("foam ring is 51 x 38 mm (1 mm inside the 53 x 40 outline)", all(abs(b - a - w) < 0.05 for (a, b), w in zip(box, (51, 38))), str(box))
sys.exit(1 if fails else 0)
