"""Make Puck's work instructions and its dimensions sheet, from the CAD and board files.

    python3 mechanical/tools/build_docs.py        # needs numpy, Pillow, reportlab, pymupdf
Reads puck.glb, cut-outlines.json, the board's position file and its assembly drawing. Writes docs/build/*.pdf.
"""
import csv
import io
import json
import math
import re
import sys
from pathlib import Path

import pymupdf
from PIL import Image
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "mechanical/tools"))
import view3d as v3                                                            # noqa: E402

EXP, OUT = ROOT / "mechanical/export", ROOT / "docs/build"
G = v3.load(EXP / "puck.glb")
VOL = json.loads((EXP / "cut-outlines.json").read_text())["volume_mm3"]
POS = {r["Ref"]: (float(r["PosX"]), -float(r["PosY"]), float(r["Rot"]), r["Side"], r["Val"])
       for r in csv.DictReader(open(ROOT / "hardware/assembly/puck-rev-a-positions.csv"))}
K = 72 / 25.4
W, H = 792, 612
for name, files in (("Body", ("/System/Library/Fonts/Supplemental/Arial.ttf", "Vera.ttf")), ("Bold", ("/System/Library/Fonts/Supplemental/Arial Bold.ttf", "VeraBd.ttf"))):
    pdfmetrics.registerFont(TTFont(name, files[0] if Path(files[0]).exists() else files[1]))      # embedded, so every viewer shows the same
EMBER, INK, SOFT, LINE, WARN = (.76, .38, .17), (.13, .14, .16), (.42, .44, .47), (.82, .82, .80), (.98, .93, .88)
DATE = "2026-12-22"


class Doc:
    def __init__(self, name, title):
        OUT.mkdir(parents=True, exist_ok=True)
        self.c = canvas.Canvas(str(OUT / name), pagesize=(W, H), invariant=1)
        self.c.setTitle(title)
        self.c.setAuthor("Karti Labs")
        self.title, self.n = title, 0

    def text(self, x, y, s, size=10, bold=False, col=INK, anchor="l"):
        f = "Bold" if bold else "Body"
        self.c.setFont(f, size)
        self.c.setFillColorRGB(*col)
        {"l": self.c.drawString, "c": self.c.drawCentredString, "r": self.c.drawRightString}[anchor](x, y, s)

    def para(self, x, y, w, s, size=10.5, lead=None, col=INK):
        """Wrapped text; **bold** works. Returns the y below it."""
        lead = lead or size * 1.36
        words = [(t, b) for i, chunk in enumerate(s.split("**")) for b in [i % 2 == 1] for t in re.findall(r"\S+\s*|\s+", chunk)]
        cx = x
        for t, b in words:
            f = "Bold" if b else "Body"
            if cx + stringWidth(t.rstrip(), f, size) > x + w and cx > x:
                cx, y = x, y - lead
            self.c.setFont(f, size)
            self.c.setFillColorRGB(*col)
            self.c.drawString(cx, y, t)
            cx += stringWidth(t, f, size)
        return y - lead

    def pic(self, im, x, y, w=None, h=None):
        r = im.width / im.height
        w, h = (w, w / r) if w and (not h or w / r <= h) else (h * r, h)
        b = io.BytesIO()
        im.save(b, "PNG")
        b.seek(0)
        self.c.drawImage(ImageReader(b), x, y, w, h)
        return x, y, w, h

    def line(self, *pts, col=INK, w=.7, dash=None):
        self.c.setStrokeColorRGB(*col)
        self.c.setLineWidth(w)
        self.c.setDash(*(dash or ([],)))
        for (a, b), (d, e) in zip(pts, pts[1:]):
            self.c.line(a, b, d, e)
        self.c.setDash([])

    def box(self, x, y, w, h, fill=None, stroke=None, r=4):
        if fill:
            self.c.setFillColorRGB(*fill)
        if stroke:
            self.c.setStrokeColorRGB(*stroke)
            self.c.setLineWidth(.7)
        self.c.roundRect(x, y, w, h, r, stroke=bool(stroke), fill=bool(fill))

    def tag(self, box, frac, s, at, right=None):
        """Name something in a picture: at = label position, line to the point."""
        px, py = box[0] + frac[0] * box[2], box[1] + frac[1] * box[3]
        w = stringWidth(s, "Bold", 9)
        left = at[0] > px if right is None else right
        self.line((px, py), (at[0] - 3 if left else at[0] + w + 3, at[1] + 3), col=EMBER, w=.8)
        self.c.setFillColorRGB(*EMBER)
        self.c.circle(px, py, 1.8, stroke=0, fill=1)
        self.text(at[0], at[1], s, 9, True)

    def foot(self):
        self.n += 1
        self.line((36, 30), (W - 36, 30), col=LINE)
        self.text(36, 18, f"{self.title}  ·  {DATE}  ·  Karti Labs", 8, col=SOFT)
        self.text(W - 36, 18, str(self.n), 8, col=SOFT, anchor="r")
        self.c.showPage()


# ================================================================= work instructions
SIZE = {"C_0603": (3.1, 1.7), "R_0603": (3.1, 1.7), "L_0603": (3.1, 1.7), "LED_0603": (3.1, 1.7), "C_1206": (4.7, 2.3), "C_0805": (3.6, 1.9),
        "SOT-23": (3.9, 3.5), "Crystal": (4.0, 2.2), "Sensirion": (2.3, 2.3), "Raytac": (10.8, 16.6), "Pin": (6.4, 7.4), "Panasonic": (8.2, 6), "Battery": (23.5, 15.4)}
PKG = {r["Ref"]: r["Package"] for r in csv.DictReader(open(ROOT / "hardware/assembly/puck-rev-a-positions.csv"))}
SCALE = 4.6 * K                                                                # draw_assembly.py: 4.6 times real size


def board(back, refs, extra=()):
    """The assembly drawing's board, with the parts of this step in colour."""
    pdf = pymupdf.open(ROOT / "hardware/assembly/puck-rev-a-assembly-drawing.pdf")      # fresh each time: no colour left over
    pg = pdf[1 if back else 0]

    def at(x, y):                                                              # board mm to page points, y down
        m = x - 106.6
        return W / 2 + (-m if back else m) * SCALE, H / 2 + 16 + (y - 100) * SCALE

    sh = pg.new_shape()
    for r in refs:
        x, y, rot = POS[r][:3]
        w, h = next(s for k, s in SIZE.items() if PKG[r].startswith(k))
        if r != "U1" and round(rot) % 180:
            w, h = h, w
        if r == "U1":
            w, h = h, w
        cx, cy = at(x, y)
        sh.draw_rect(pymupdf.Rect(cx - w / 2 * SCALE, cy - h / 2 * SCALE, cx + w / 2 * SCALE, cy + h / 2 * SCALE), radius=.08)
    if refs:
        sh.finish(color=EMBER, fill=EMBER, fill_opacity=.30, width=1.4)
    for x0, y0, x1, y1 in extra:
        a, b = at(x0, y0), at(x1, y1)
        sh.draw_line(a, b)
        sh.finish(color=EMBER, width=3, dashes="[6 4]")
    sh.commit()
    a, b = at(82.6 if not back else 135, 81.8), at(135 if not back else 82.6, 118.2)
    pm = pg.get_pixmap(dpi=200, clip=pymupdf.Rect(a[0], a[1], b[0], b[1]))
    return Image.frombytes("RGB", (pm.width, pm.height), pm.samples)


def scene(names, cam, px=15, off=None, spin=None, tint=None):
    off, spin, tint = off or {}, spin or {}, tint or {}
    return v3.View([(n, G[n], off.get(n, (0, 0, 0)), spin.get(n, 0), tint.get(n)) for n in names], v3.turn(*cam), px)


d = Doc("puck-rev-a-work-instructions.pdf", "Puck rev A: work instructions")
FX, FW, TX, TW = 36, 408, 468, 288


def step(num, title, todo, check=None, warn=None, size=10.5):
    d.c.setFillColorRGB(*EMBER)
    d.c.circle(52, H - 50, 16, stroke=0, fill=1)
    d.text(52, H - 55.5, str(num), 15 if num < 10 else 13, True, (1, 1, 1), "c")
    d.text(78, H - 56, title, 18, True)
    y = H - 94
    for i, s in enumerate(todo, 1):
        d.text(TX, y, f"{i}.", size, True, EMBER)
        y = d.para(TX + 17, y, TW - 17, s, size) - 4.5
    for s, fill, head in ((warn, WARN, "Watch out"), (check, (.92, .95, .92), "Good if")):
        if not s:
            continue
        lines, cx = 1, 0
        for t in re.findall(r"\S+\s*", s.replace("**", "")):
            tw = stringWidth(t, "Body", 10)
            if cx + stringWidth(t.rstrip(), "Body", 10) > TW - 26:
                lines, cx = lines + 1, 0
            cx += tw
        h = 27 + lines * 13.6
        y -= 6
        d.box(TX, y - h + 12, TW, h, fill)
        d.text(TX + 10, y - 3, head, 10, True, EMBER if head == "Watch out" else (.18, .42, .24))
        d.para(TX + 10, y - 18, TW - 20, s, 10)
        y -= h + 2
    if y < 34:
        raise SystemExit(f"step {num} runs off the page: {y:.0f}")


def figure(im, h=440, top=H - 88):
    r = im.width / im.height
    w = min(FW, h * r)
    hh = w / r
    return d.pic(im, FX + (FW - w) / 2, top - (h + hh) / 2, w)


# ---- cover
gap = {"front_shell": 40, "membrane": 27, "inserts": 17, "foam_neck_upper": 14, "board": 4, "cell": -8, "foam_ring": -17, "back_cap": -29, "wall_disc": -45, "screws": -58}
ex = scene(list(gap), (118, 18), 13, {k: (0, 0, z) for k, z in gap.items()})
d.text(36, H - 58, "Puck rev A: how to build one", 24, True)
d.para(36, H - 80, 700, "A battery sensor that reports a room's temperature and humidity over Bluetooth. 14 steps, three printed parts, one board, two screws.", 11, col=SOFT)
b = d.pic(ex.image, 76, 140, 640, 345)
for s, p, at in (("Front shell", (0, 20, 46), (40, 128)), ("Vent membrane", (0, -20, 30.8), (150, 128)), ("Threaded inserts", (-6.6, -13.4, 16), (262, 128)),
                 ("Board", (0, 23, 5), (296, 500)), ("Coin cell", (4, 10, -11), (440, 128)), ("Foam ring", (0, 25.4, -17), (384, 500)),
                 ("Back cap", (0, 26, -32), (500, 500)), ("Wall disc", (0, 20, -55), (640, 500)), ("Screws", (-6.6, -13.4, -62), (690, 128))):
    d.tag(b, ex.at(p), s, at)
d.box(36, 42, 720, 62, WARN)
d.text(48, 88, "Where this stands", 10.5, True, EMBER)
d.para(48, 73, 696, "**Nobody has built one yet.** These steps come from the design files, so some will change after the first Puck. Write on the pages as you go. "
       "**There is no firmware yet either:** you can build one, power it and check that a debugger finds the chip, but it will not report anything.", 10)
d.foot()

# ---- kit
d.text(36, H - 58, "Before you start", 20, True)
y = H - 84
d.text(36, y, "Parts for one Puck", 12, True)
KIT = [("Board, with its breakaway frame", "1"), ("Board parts: 23, see steps 2 to 4", "23"), ("Front shell, back cap, wall disc (printed, PETG)", "1 each"),
       ("Insert, M2.5, 4.0 mm wide, 4 mm long", "2"), ("Flat-head screw, M2.5 x 8", "2"), ("Foam ring, long strip, short strip (cut from 1.6 mm sheet)", "1 each"),
       ("Vent membrane, and tape to hold it", "1"), ("CR2032 coin cell", "1"), ("Double-sided foam pad, 32 mm disc", "1")]
for a, q in KIT:
    y -= 17
    d.c.setStrokeColorRGB(*SOFT)
    d.c.rect(36, y - 1, 8, 8)
    d.text(50, y, a, 10)
    d.text(376, y, q, 10, col=SOFT, anchor="r")
y -= 30
d.text(36, y, "Tools", 12, True)
for a in ("Hot air station and a soldering iron with a fine tip", "Solder paste, thin solder, no-clean flux, tweezers, a magnifier", "Multimeter and calipers",
          "Flush cutters, a fine file, scissors or a scalpel", "Phillips no. 1 screwdriver", "nRF52840 DK and the 10-pin ribbon cable (step 7)"):
    y -= 17
    d.c.setStrokeColorRGB(*SOFT)
    d.c.rect(36, y - 1, 8, 8)
    d.text(50, y, a, 10)
y -= 30
d.text(36, y, "Print these first, at 100 %", 12, True)
y = d.para(36, y - 17, 340, "Cutting templates for the foam and membrane (cutting-templates.pdf), and the assembly drawing, which has every part number (puck-rev-a-assembly-drawing.pdf).", 10)
d.text(420, H - 84, "Six rules that protect the parts", 12, True)
y = H - 104
for i, s in enumerate(("**Never wash the board** and never spray cleaner near it. It ruins the humidity sensor.",
                       "**The sensor goes on with hot air only.** Keep it in its sealed bag until step 2.",
                       "**The cell goes in last.** No cell while you solder, cut or probe for shorts.",
                       "**Don't bend the thin neck** that carries the sensor. Hold the board by its round part.",
                       "**Nothing metal near the flat end of the board.** That is the antenna.",
                       "**The serial adapter must be 3.3 V, never 5 V,** with 1 kOhm in series with its TX wire. Connect it only after Puck has power."), 1):
    d.text(420, y, f"{i}.", 10.5, True, EMBER)
    y = d.para(437, y, 319, s, 10.5) - 5
y -= 8
d.text(420, y, "How long it takes", 12, True)
d.para(420, y - 17, 336, "Not measured. Do one Puck all the way to step 14 before you start the other four, so a mistake costs one board and not five.", 10.5)
d.foot()

# ---- 1
G["dummy"] = [p for p in G["board"] if v3.volume([p]) > 400]                     # the bare board, as board_dummy.stl
v = scene(["front_shell", "dummy"], (180, 0), 14, tint={"dummy": (.62, .66, .70)})
step(1, "Check the fit before you solder anything",
     ["Drop the **printed stand-in board** (board_dummy) into the front shell, flat end at the round end. It should fall in and rest on four posts without force.",
      "Hook the back cap on at the round end and close it. It should sit flush all the way round.",
      "Twist the back cap onto the wall disc and off again. It should click and hold.",
      "**Measure the debug header J1**, from the bottom of its feet to the tips of its pins.",
      "**Measure the foam sheet.** It must be 1.25 to 2.0 mm thick."],
     "Everything goes together by hand, J1 is 4.9 mm or less, and the foam is in range.",
     "If J1 is taller than 4.9 mm, stop: it will press on the cap. If the case does not fit, the case can still change. The board cannot.")
b = figure(v.image)
d.tag(b, v.at((0, 23, 0)), "Flat end of the board", (60, 480))
d.tag(b, v.at((0, -20.5, 0)), "Neck goes in the pocket", (318, 96))
d.foot()

# ---- 2
FRONT = ["U2", "Y1", "Q1", "D1", "D2", "JR1"] + ["C1", "C2", "C4", "C5", "C6", "C7", "C8", "R1", "R2", "R3", "R4", "L2", "L3"]
step(2, "Front side: small parts, with hot air",
     ["Put paste on every pad of the coloured parts. **Leave out the module, U1.**",
      "Place the parts from the table. Resistors, capacitors, L2 and L3 can go either way round.",
      "**Direction matters on four:** U2, pin 1 at the dot. Q1 only fits one way. D1 and D2, the K end at the K mark.",
      "Heat gently until the paste flows. Follow the paste maker's profile and stay under 260 °C at the sensor.",
      "Let it cool by itself. No air can, no cleaner."],
     "Every joint is shiny, no part stands on end, and no solder joins two pads. Look closely at U2 and Q1.", size=10)
im = board(False, FRONT)
r = im.width / im.height
d.pic(im, FX, H - 88 - FW / r, FW)
y = H - 88 - FW / r - 16
ROWS = [("U2", "Sensor SHT45"), ("Y1", "Crystal 32.768 kHz"), ("Q1", "DMG2301L"), ("D1", "Amber LED"), ("D2", "Red LED"), ("JR1", "0 ohm link"), ("R1, R2", "10k"),
        ("R3, R4", "1k"), ("C1", "47 µF, 1206"), ("C2", "10 µF, 0805"), ("C4, C7", "100 nF"), ("C5, C6", "12 pF"), ("C8", "1 µF"), ("L2", "10 µH"), ("L3", "15 nH")]
for i, (a, t) in enumerate(ROWS):
    x, yy = FX + (i // 5) * 137, y - (i % 5) * 16
    d.text(x, yy, a, 9.5, True)
    d.text(x + 40, yy, t, 9.5)
d.foot()

# ---- 3
step(3, "Front side: the radio module, with an iron",
     ["Flux the module's pads on the board.",
      "Lay U1 on its pads. **Its antenna end goes to the flat edge of the board**, and its pin 1 to the dot.",
      "Tack one corner. Check all three sides line up, then tack the opposite corner.",
      "Solder each side, one pad at a time. The pads stick out 0.3 mm past the module, so the tip can reach every one.",
      "Look along each side under the magnifier for bridges."],
     "The module lies flat, every pad has a small ramp of solder up its side, and there are no bridges.",
     "Nothing metal on the bare strip at the flat edge: no solder, no wire, no flux residue you can see.")
figure(board(False, ["U1"]), 380)
d.foot()

# ---- 4
step(4, "Back side: switch, header and battery clip",
     ["Turn the board over. Support it so nothing presses on the sensor.",
      "**SW1, reset switch.** The plunger faces the edge of the board.",
      "**J1, debug header.** Its pin 1 goes at the 1 printed on the board. Tack one pin, check it stands straight, then do the rest. If your cable's pin 7 hole is plugged, cut J1's pin 7 off.",
      "**BT1, battery clip.** The open side faces the \"CR2032 + UP\" text. Use plenty of heat on the two big tabs.",
      "**Leave the big round pad under the clip bare.** The cell presses straight onto it."],
     "The clip is flat on the board and does not move, and the round gold pad has no solder or flux on it.",
     "Do this with the iron only. Hot air from this side can loosen the parts on the front.")
figure(board(True, ["SW1", "J1", "BT1"]), 380)
d.foot()

# ---- 5
step(5, "Check for shorts, before any power",
     ["**No cell in the clip.** Set the meter to resistance.",
      "Measure from **+BATT to GND**.",
      "Measure from **VDD to GND**.",
      "Measure from **VDD to SCL**, then **VDD to SDA**. Expect about 10 kOhm on each: that is R1 and R2."],
     "The first two climb as the capacitors charge and do not stay near zero. SCL and SDA read about 10 kOhm, or a little less.",
     "If +BATT or VDD stays near zero, stop and find the short. Look first at U1's pads, then Q1 and C1.")
v = scene(["board"], (180, 0), 15)
b = figure(v.image, 420)
d.foot()

# ---- 6
CUT = [(115.3, 92.3, 117.0, 96.7), (115.3, 107.7, 117.0, 103.3), (129.65, 98.2, 129.65, 101.8)]
step(6, "Cut the frame off",
     ["Hold the board by its round part, sensor side up.",
      "**Cut at the tip first**, past the sensor, through the three small holes.",
      "Then cut the two rails where they meet the round part, four holes each.",
      "File the tip smooth. File away from the sensor, and wipe the dust off dry.",
      "File the two stubs on the round edge flat."],
     "The board is 45.6 mm long and 34.0 mm wide, with nothing sticking out past the round edge.",
     "Tip first, always. If you cut the rails first, the frame hangs from the thin neck and can crack it.")
figure(board(False, [], CUT), 380)
d.text(FX + FW / 2, 150, "Cut along the three dashed lines", 10, True, EMBER, "c")
d.foot()

# ---- 7
step(7, "First power, outside the case",
     ["Slide a fresh CR2032 into the clip from the open side, **+ facing you**.",
      "Measure **VDD to GND**. It should be close to the cell's own voltage, about 3 V.",
      "Plug the ribbon cable into J1, red wire at the 1, and the other end into the DK's **debug out** header, P19. **Leave the DK's bridge SB47 open.**",
      "Connect the DK to a computer with J-Link software and ask it to find the chip.",
      "Unplug the cable and **take the cell out again**."],
     "VDD reads about 3 V, nothing gets warm, and the debugger finds an nRF52832.",
     "There is no firmware yet, so the lights stay dark. That is normal. When firmware exists, load it here, before the case goes on.")
v = scene(["board", "cell"], (180, 0), 15, {"cell": (-13, 0, 0)})
b = figure(v.image, 420)
d.tag(b, v.at((-19, 4, 0)), "Cell slides in here", (346, 200))
d.tag(b, v.at((11.8, 5.1, 0)), "J1", (54, 300))
d.foot()

# ---- 8
v = scene(["front_shell", "inserts"], (212, 34), 15, {"inserts": (0, 0, -9)})
step(8, "Press the two inserts into the front shell",
     ["Lay the front shell face down on something soft.",
      "Set the iron to about 230 °C. PETG softens quickly, so start low.",
      "Stand an insert on each post and push it down slowly with the tip. Let the heat do the work.",
      "Stop when it is level with the top of the post. Press something flat and cold on it for a few seconds.",
      "Let it cool, then run a screw in and out by hand."],
     "Both inserts are level with the post or just under, straight, and a screw turns freely.",
     "The insert must be the 4.0 mm wide kind. The common 4.6 mm kind can split the post. The temperature is a starting point: try it on a spare print.")
b = figure(v.image, 400)
d.tag(b, v.at((-6.6, -13.4, -10)), "Inserts", (62, 130))
d.foot()

# ---- 9
v = scene(["front_shell", "membrane", "foam_neck_upper"], (205, 30), 12, {"membrane": (0, 0, -9), "foam_neck_upper": (0, 0, -9)}, tint={"foam_neck_upper": EMBER, "membrane": (.62, .78, .90)})
v2 = scene(["back_cap", "foam_ring"], (-25, 30), 12, {"foam_ring": (0, 0, 9)}, tint={"foam_ring": EMBER})
step(9, "Stick in the membrane and the foam",
     ["Cut the membrane and the three foam pieces with the printed templates.",
      "**Membrane:** put tape only round its outer 1.1 mm. Press it over the vents inside the front shell.",
      "**Short strip:** on the front shell, on the small ledge where the neck passes.",
      "**Ring:** on the back cap's rim, with its gap at the hook.",
      "**Long strip:** on the back cap's cross wall, between the two screw posts."],
     "No light shows round the membrane's edge, and the ring lies flat with no gap except at the hook.",
     "Keep tape and fingers off the middle of the membrane. That is where the air goes through.")
a = d.pic(v.image, FX, 292, 330, 232)
d.tag(a, v.at((-5, -20, -5.6)), "Membrane", (FX + 330, 330))
d.tag(a, v.at((0, -12.2, -6.5)), "Short strip", (FX + 330, 440))
a = d.pic(v2.image, FX, 48, 330, 232)
d.tag(a, v2.at((-13, 22, 9)), "Foam ring", (FX + 330, 240))
d.tag(a, v2.at((-2, -12.2, 8.5)), "Long strip", (FX + 330, 110))
d.foot()

# ---- 10
v = scene(["front_shell", "membrane", "inserts", "board"], (212, 34), 14, {"board": (0, 0, -15)})
step(10, "Put the board in the front shell",
     ["Hold the board with the **module side down, towards the shell**, and the flat end at the round end.",
      "Lower the sensor end into the pocket first, between the two screw posts.",
      "Let the round part drop onto the four posts. No glue and no force.",
      "Check that the neck lies on its foam strip and touches no plastic."],
     "The board rests flat and can move a hair, about 0.2 mm. That is on purpose: nothing should press on the sensor.",
     "Never push on the neck or the sensor end.")
b = figure(v.image, 420)
d.foot()

# ---- 11
v = scene(["front_shell", "membrane", "inserts", "board", "cell"], (180, 0), 14, {"cell": (-19, 0, 0)})
step(11, "Fit the cell",
     ["Slide a fresh CR2032 in from the open side of the clip, **+ facing you**.",
      "Push until it stops under the clip. The clip's springs hold it.",
      "If firmware is loaded, press reset, on the side of SW1, with a fingernail or a pen."],
     "The cell sits level and does not slide out when you turn the shell on its side.",
     "The clip does not stop you putting it in upside down. The board is protected, but the cell may short inside the clip. Check for the + before you push.")
b = figure(v.image, 420)
d.tag(b, v.at((-25, 4, 0)), "+ side facing you", (356, 190))
d.foot()

# ---- 12
v = scene(["front_shell", "board", "cell", "inserts", "back_cap", "foam_ring", "screws"], (212, 30), 13, {"back_cap": (0, 0, -16), "foam_ring": (0, 0, -9), "screws": (0, 0, -26)}, tint={"foam_ring": EMBER})
step(12, "Close the case",
     ["Hook the back cap in at the **round end** first, tilted.",
      "Lower the pointed end. The foam will push back a little.",
      "Put in both screws and turn them in by turns, a bit at a time.",
      "**Stop as soon as the cap stops moving.** The threads sit in plastic, so tight is not better."],
     "The seam is even all the way round, the screw heads are level with the surface, and nothing rattles.",
     "If the cap needs force, open it again. Look for J1 touching the cap, foam out of place, or a cell that is not all the way in.")
figure(v.image, 420)
d.foot()

# ---- 13
v = scene(["wall_disc"], (0, 0), 11)
v2 = scene(["front_shell"], (0, 0), 11, spin={"front_shell": 60}, tint={"front_shell": (.94, .92, .87)})
v3b = scene(["front_shell"], (0, 0), 11, tint={"front_shell": (.94, .92, .87)})
step(13, "Hang it up",
     ["Stick the foam pad to the flat side of the wall disc. Clean and dry the wall.",
      "Turn the disc so **one of its three tabs points straight down**, as drawn. Press it on for 30 seconds. On bare masonry, use a screw through the middle as well.",
      "Hold Puck against the disc with its tip about 60 degrees to the **right of straight down**.",
      "Turn it clockwise until it clicks, with the **tip pointing straight down**.",
      "On a pipe, use a zip tie through the two slots instead of the pad."],
     "It holds when you tug it, and there is an even 5 mm gap behind it.",
     "The tip must point down. That is where water runs out. The disc also lets it lock in two other positions.")
a = d.pic(v.image, 50, 318, 180, 180)
d.tag(a, v.at((0, -7, -9)), "Tab at the bottom", (95, 300))
d.text(140, 508, "1. Disc on the wall, from the front", 9.5, True, SOFT, "c")
a = d.pic(v2.image, 262, 318, 190, 180)
d.text(350, 508, "2. Hold it like this", 9.5, True, SOFT, "c")
a = d.pic(v3b.image, 178, 48, 150, 214)
d.text(247, 272, "3. Turn clockwise until it clicks", 9.5, True, SOFT, "c")
d.foot()

# ---- 14
d.c.setFillColorRGB(*EMBER)
d.c.circle(52, H - 50, 16, stroke=0, fill=1)
d.text(52, H - 55, "14", 13, True, (1, 1, 1), "c")
d.text(78, H - 56, "Write down what you found", 18, True)
d.para(36, H - 90, 720, "One column per Puck. The weights and sizes replace the estimates in the dimensions sheet. Anything that surprised you goes in the notes.", 10.5)
rows = ["Built by, and date", "Case fits by hand before soldering (step 1)", "J1 height, 4.9 mm at most", "+BATT to GND, no cell", "VDD to GND, no cell", "VDD with a cell, about 3 V",
        "Debugger finds an nRF52832", "Board length after cutting, 45.6 mm", "Board weight, no cell", "Finished weight, with cell, no wall disc", "Body thickness, 12.0 mm", "Clicks onto the disc and holds", "Notes"]
x0, x1, y = 36, 756, H - 124
cw = 90
d.text(x0, y + 6, "Check", 10, True)
for i in range(5):
    d.text(x1 - (4.5 - i) * cw, y + 6, f"Puck {i + 1}", 10, True, anchor="c")
top = y
for r in rows:
    h = 60 if r == "Notes" else 27
    d.line((x0, y), (x1, y), col=LINE)
    d.text(x0, y - 17, r, 10)
    y -= h
d.line((x0, y), (x1, y), col=LINE)
for i in range(6):
    d.line((x1 - i * cw, top + 18), (x1 - i * cw, y), col=LINE)
d.text(36, y - 20, "Changing the cell later: twist Puck off the disc, undo the two screws, tilt the cap off, slide the old cell out sideways, slide the new one in with + facing you.", 9.5, col=SOFT)
d.foot()
d.c.save()

# ================================================================= dimensions
d = Doc("puck-rev-a-dimensions.pdf", "Puck rev A: dimensions and weight")


def dim(p, q, s, off, vert=False, size=10):
    """Dimension line between two page points, moved off by `off` points."""
    c = d.c
    if vert:
        x = p[0] + off
        for r in (p, q):
            d.line((r[0] + math.copysign(3, x - r[0]), r[1]), (x + math.copysign(4, off), r[1]), col=SOFT, w=.45)
        a, b = (x, p[1]), (x, q[1])
    else:
        y = p[1] + off
        for r in (p, q):
            d.line((r[0], r[1] + math.copysign(3, y - r[1])), (r[0], y + math.copysign(4, off)), col=SOFT, w=.45)
        a, b = (p[0], y), (q[0], y)
    d.line(a, b, col=INK, w=.6)
    L = math.dist(a, b)
    ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
    inside = L > 26
    c.setFillColorRGB(*INK)
    for (x, y), k in ((a, 1), (b, -1)):
        k = k if inside else -k
        pth = c.beginPath()
        pth.moveTo(x, y)
        pth.lineTo(x + k * (6 * ux) - 1.8 * uy, y + k * (6 * uy) + 1.8 * ux)
        pth.lineTo(x + k * (6 * ux) + 1.8 * uy, y + k * (6 * uy) - 1.8 * ux)
        c.drawPath(pth, stroke=0, fill=1)
    w = stringWidth(s, "Bold", size)
    mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    if vert:
        c.saveState()
        c.translate(mx, my)
        c.rotate(90)
        c.setFillColorRGB(1, 1, 1)
        c.rect(-w / 2 - 2, -5, w + 4, 11, stroke=0, fill=1)
        c.setFillColorRGB(*INK)
        c.setFont("Bold", size)
        c.drawCentredString(0, -3.4, s)
        c.restoreState()
    else:
        yy = my
        if L < w + 18:
            yy = my + math.copysign(10, off)
        c.setFillColorRGB(1, 1, 1)
        c.rect(mx - w / 2 - 2, yy - 5, w + 4, 11, stroke=0, fill=1)
        d.text(mx, yy - 3.4, s, size, True, anchor="c")


def head(t, sub):
    d.text(36, H - 52, t, 18, True)
    d.text(36, H - 68, sub, 10, col=SOFT)


def note(x, y, w, h, title, lines):
    d.box(x, y, w, h, stroke=LINE)
    d.text(x + 10, y + h - 16, title, 10, True, EMBER)
    yy = y + h - 31
    for s in lines:
        yy = d.para(x + 10, yy, w - 20, s, 9.3) - 1.5


CASE = ["front_shell", "back_cap", "wall_disc", "screws", "board", "membrane"]
Z = 1.45 * K                                                                   # drawing scale: points per mm


def place(view, x, y):
    """Draw at true scale with the model point (0, 0, 0) at x, y. Returns model point -> page."""
    w, h = view.size * Z
    f = view.at((0, 0, 0))
    ox, oy = x - f[0] * w, y - f[1] * h
    d.pic(view.image, ox, oy, w)
    return lambda *p: (ox + view.at(p)[0] * w, oy + view.at(p)[1] * h)


# ---- sheet 1
head("Puck: outside", "Millimetres. Drawn 1.45 times real size. Sizes are from the CAD model; printed parts can be 0.3 mm either way.")
WHITE = {"front_shell": (.95, .93, .89), "back_cap": (.95, .93, .89), "wall_disc": (.95, .93, .89)}
f = place(scene(CASE, (0, 0), 20, tint=WHITE), 150, 330)
dim(f(-20, 6.5, 0), f(20, 6.5, 0), "40.0", 104)
dim(f(-20, 26.5, 0), f(-20, -26.5, 0), "53.0", -26, True)
d.text(150, 190, "Front", 10.5, True, SOFT, "c")
p = f(0, -1, 6)
d.line(p, (222, 262), col=EMBER)
d.text(216, 250, "Status light", 8.5)
d.text(216, 240, "shows here", 8.5)
p = f(3, -21, 6)
d.line(p, (213, 224), col=EMBER)
d.text(216, 219, "Vents", 8.5)
s = place(scene(CASE, (90, 0), 20, tint=WHITE), 352, 330)
yb = 26.5
dim(s(0, yb, 6), s(0, yb, -6), "12.0", 22)
dim(s(0, yb, 6), s(0, yb, -11), "17.0 from the wall", 50)
dim(s(0, -26.5, -6), s(0, -26.5, -11), "5.0 gap", -16)
d.text(334, 190, "Side", 10.5, True, SOFT, "c")
wx = s(0, 0, -11)[0]
d.line((wx, 228), (wx, 440), col=SOFT, w=1.6)
d.text(wx + 6, 330, "wall", 9, col=SOFT)
b = place(scene(CASE, (180, 0), 20, tint=WHITE), 560, 330)
dim(b(16, 6.5, -11), b(-16, 6.5, -11), "Ø32.0 disc", 104)
dim(b(-20, 26.5, 0), b(-20, 6.5, 0), "20.0", 24, True)
dim(b(-20, 6.5, 0), b(-20, -26.5, 0), "33.0", 24, True)
dim(b(6.6, -13.4, -6), b(-6.6, -13.4, -6), "13.2 between screws", -58)
d.text(560, 190, "Back", 10.5, True, SOFT, "c")
note(36, 44, 350, 128, "Good to know",
     ["**The tip points down**, so water can run out.", "**Leave 60 degrees of turning room** round Puck: it twists on and off the disc. Nothing within 34 mm of the disc's centre.",
      "**Wall fixing:** 32 mm foam pad, one hole for an M3 or no. 4 screw, 3.4 mm wide, and two slots for zip ties up to 4.8 mm.", "**Two M2.5 x 8 screws** hold the back on. Leave space for a screwdriver, or twist Puck off first."])
g_case = 0

# weights, g. Volumes from the CAD; densities and small-part weights are typical values.
PETG = 1.27
wt = [("Front shell", VOL["front_shell"] * PETG / 1000, "CAD volume, solid PETG at 1.27 g/cm3"), ("Back cap", VOL["back_cap"] * PETG / 1000, "same"),
      ("Bare board, frame removed", VOL["pcb"] * 1.85 / 1000 + .4, "CAD volume, FR-4 at 1.85 g/cm3, plus copper"),
      ("Parts on the board", 1.1 + .6 + .4 + .5, "guess: clip 1.1, module 0.6, header 0.4, the rest 0.5"), ("CR2032 cell", 3.0, "typical for the big makers"),
      ("Two screws, two inserts", v3.volume(G["screws"]) * 7.9 / 1000 + v3.volume(G["inserts"]) * 8.5 / 1000, "CAD volume, steel and brass"), ("Foam and membrane", .2, "guess")]
body = sum(w for _, w, _ in wt)
disc = VOL["wall_disc"] * PETG / 1000
pad = math.pi * 16 ** 2 * 1.1 * .6 / 1000
note(402, 44, 354, 128, "Size and weight in one place",
     ["**Body:** 53.0 x 40.0 x 12.0 mm.", "**On the wall:** 53.0 x 40.0 x 17.0 mm, plus about 1 mm for the foam pad.",
      f"**Weight on the wall:** about {body + disc + pad:.0f} g with its cell, disc and pad. Estimated, see sheet 3.",
      f"**Weight in the hand:** about {body:.0f} g with its cell.", "**Board:** 45.6 x 34.0 x 1.6 mm, sheet 2."])
d.foot()

# ---- sheet 2
head("Puck: the board", "Millimetres. Drawn twice real size. Outline and part positions are read from the board file.")
S2 = 2.0 * K


def brd(back, ox, oy):
    """Board outline from the KiCad edges, front or back. Origin at the round part's centre."""
    m = lambda x, y: (ox + (-1 if back else 1) * x * S2, oy + y * S2)
    o = json.loads((EXP / "cut-outlines.json").read_text())["outlines_mm"]["pcb"][0]
    c = d.c
    pth = c.beginPath()
    for i, q in enumerate(o):
        (pth.lineTo if i else pth.moveTo)(*m(*q))
    pth.close()
    c.setFillColorRGB(.90, .94, .90)
    c.setStrokeColorRGB(*INK)
    c.setLineWidth(1)
    c.drawPath(pth, fill=1, stroke=1)
    for r, (x, y, rot, side, val) in POS.items():
        if (side == "bottom") != back or r[0] in "CRL" and r not in ("L0",):
            continue
        w, h = next(s for k, s in SIZE.items() if PKG[r].startswith(k))
        if (r == "U1") != bool(round(rot) % 180):
            w, h = h, w
        if r == "U1":
            w, h = 16, 10
        px, py = m(x - 100, 100 - y)
        d.c.setFillColorRGB(.80, .82, .84)
        d.c.setStrokeColorRGB(*SOFT)
        d.c.rect(px - w * S2 / 2, py - h * S2 / 2, w * S2, h * S2, fill=1, stroke=1)
        if min(w, h) > 2.2 or r == "U2":
            d.text(px, py - 3, r, 8, True, anchor="c")
    return m


m = brd(False, 170, 380)
fr = [(16.12, 7.0), (32.9, 7.0), (33.9, 6.0), (33.9, -6.0), (32.9, -7.0), (16.12, -7.0)]
d.line(*[m(*q) for q in fr], col=EMBER, w=.9, dash=([4, 3],))
d.line(m(17.7, 4.5), m(30.4, 4.5), m(31.4, 3.5), m(31.4, -3.5), m(30.4, -4.5), m(17.7, -4.5), col=EMBER, w=.9, dash=([4, 3],))
dim(m(-16.17, 17), m(29.4, 17), "45.6 finished", 20)
dim(m(-16.17, 17), m(33.9, 17), "50.1 with the breakaway frame", 42)
dim(m(-16.17, 17), m(-16.17, -17), "34.0", -24, True)
dim(m(29.4, 2.5), m(29.4, -2.5), "5.0", 42, True)
dim(m(16.93, -1.5), m(25.9, -1.5), "9.0 neck", -72)
dim(m(33.9, 7), m(33.9, -7), "14.0", 46, True)
d.text(200, 232, "Front. Orange: frame, cut off after soldering", 10, True, SOFT, "c")
m = brd(True, 640, 380)
dim(m(29.4, 0), m(0, 0), "29.4", -118)
dim(m(-16.17, 0), m(0, 0), "16.2", -118)
d.text(610, 232, "Back. BT1 holds the cell", 10, True, SOFT, "c")
note(36, 44, 230, 158, "Board", ["**2 layers, FR-4, 1.6 mm thick**, 1 oz copper, gold (ENIG) finish.", "Round part 34.0 mm across, with one flat at the antenna.", "Neck 3.0 mm wide. Sensor end 5.0 x 3.5 mm.",
     "11 unplated breakaway holes, 0.5 mm. Smallest via 0.3 mm in a 0.6 mm pad."])
note(281, 44, 230, 158, "Heights", ["**Front:** 2.2 mm at most, the radio module U1.", "**Back:** 5.1 mm at most, the debug header J1 (4.68 ± 0.45). The clip and its cell are 4.0 mm.",
     "**Whole board, thickest point:** 1.6 + 2.2 + 5.1 = 8.9 mm. The case leaves room for that and little more."])
note(526, 44, 230, 158, "Keep clear", ["**Antenna:** no metal in the 3.8 mm strip along the flat end, both sides, and none close to it in the finished product.",
     "**Cell:** needs about 20 mm beside the board to slide out, on the side away from J1.", "**Neck:** carries the sensor only. Nothing hard may touch it."])
d.foot()

# ---- sheet 3
head("Puck: weight and printed parts", "The weight is worked out, not weighed. Expect it to be right to about 3 g either way until the first one is on a scale.")
y = H - 100
for x, t, a in ((36, "Part", "l"), (270, "Grams", "r"), (290, "Where the number comes from", "l")):
    d.text(x, y, t, 10, True, anchor=a)
for n, w, why in wt:
    y -= 19
    d.line((36, y + 13), (560, y + 13), col=LINE)
    d.text(36, y, n, 10)
    d.text(270, y, f"{w:.1f}", 10, anchor="r")
    d.text(290, y, why, 9.5, col=SOFT)
for n, w, why in (("Puck, in the hand", body, "without the wall disc"), ("Wall disc", disc, "CAD volume, solid PETG"), ("Foam pad", pad, "32 mm disc, 1.1 mm thick, about 0.6 g/cm3"), ("On the wall, all of it", body + disc + pad, "")):
    y -= 21
    bold = n.startswith(("Puck", "On"))
    d.line((36, y + 14), (560, y + 14), col=INK if bold else LINE, w=.8)
    d.text(36, y, n, 10.5, bold)
    d.text(270, y, f"{w:.1f}", 10.5, bold, anchor="r")
    d.text(290, y, why, 9.5, col=SOFT)
y -= 44
d.text(36, y, "Printed parts, one of each", 12, True)
y -= 22
for x, t, a in ((36, "Part", "l"), (270, "Size, mm", "r"), (350, "Plastic, g", "r"), (370, "How it lies on the printer", "l")):
    d.text(x, y, t, 10, True, anchor=a)


def stl(n):
    import numpy as np
    raw = (EXP / f"stl/{n}.stl").read_bytes()
    a = np.frombuffer(raw[84:], np.dtype([("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")]))["v"].reshape(-1, 3)
    return a.max(0) - a.min(0)


for n, t, how in (("front_shell", "Front shell", "Outside face down"), ("back_cap", "Back cap", "Lugs down, supports under the outside face"), ("wall_disc", "Wall disc", "Flat side down")):
    y -= 19
    s = stl(n)
    d.line((36, y + 13), (560, y + 13), col=LINE)
    d.text(36, y, t, 10)
    d.text(270, y, f"{s[0]:.1f} x {s[1]:.1f} x {s[2]:.1f}", 10, anchor="r")
    d.text(350, y, f"{VOL[n] * PETG / 1000:.1f}", 10, anchor="r")
    d.text(370, y, how, 9.5, col=SOFT)
y -= 34
d.para(36, y, 524, "**Not a manufacturing drawing.** For making parts use the STEP and STL files. Tolerances: printed parts ± 0.3 mm. Dimensioned drawings for "
       "injection molding come at EVT.", 10)
v = scene(["wall_disc", "back_cap", "front_shell", "board"], (128, 16), 12, {"wall_disc": (0, 0, -16), "back_cap": (0, 0, -7), "front_shell": (0, 0, 9)}, tint=WHITE)
d.pic(v.image, 575, 300, 185, 190)
d.foot()
d.c.save()
print(f"body {body:.1f} g, on the wall {body + disc + pad:.1f} g")
