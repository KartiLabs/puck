#!/usr/bin/env python3
"""Puck floorplan: outline, neck, breakaway rails, keep-outs and every part placed. No routing.

Run with KiCad's own Python, with KiCad closed:
    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 tools/gen_floorplan.py
    ... tools/gen_floorplan.py --no-rails OUT.kicad_pcb     # the board as it goes in the case, for the fit check

This OVERWRITES puck.kicad_pcb. It is for the floorplan only: once routing starts, edit the board in KiCad.
Coordinates are the enclosure's: mm from the centre of the 34 mm board, x to the sensor, y up, seen from the front.
"""
import math
import re
import subprocess
import sys
import tempfile
from pathlib import Path
import pcbnew

HW = Path(__file__).resolve().parent.parent
APP = Path("/Applications/KiCad/KiCad.app/Contents")
LIB = APP / "SharedSupport/footprints"
RAILS = "--no-rails" not in sys.argv
OUT = HW / "puck.kicad_pcb" if RAILS else Path(sys.argv[sys.argv.index("--no-rails") + 1])
OX, OY = 100.0, 100.0

R = 17.0                      # board radius (S7)
FLAT = -16.17                 # antenna edge
STRIP = FLAT + 3.8            # Raytac: no metal between the antenna edge and here, full width, every layer
NECK, TONGUE, X0, X1 = 1.5, 2.5, 25.9, 29.4   # half widths; tongue from X0 to X1
SLOT, RAIL, BAR = 4.5, 7.0, 31.4              # rail inner and outer y, tip bar inner x
LED = (7.5, 0.0)              # centre of the light well

# ref: x, y, angle (KiCad, counter-clockwise), side, label position
PLACE = {
    # front: module on the flat, antenna out
    "U1": (FLAT + 8.0, 0, 90, "F", (-11.4, 7.2)),
    "C4": (-1.8, -7.4, 270, "F", (-1.8, -9.45)),         # 100 nF then 10 uF, below VDD pin 11
    "C2": (0.05, -7.6, 270, "F", (1.9, -8.6)),
    "L2": (-3.4, -7.4, 90, "F", (-3.4, -9.45)),          # DC-DC loop below pins 9 and 10
    "L3": (-4.96, -7.4, 270, "F", (-4.96, -9.45)),
    "C8": (-6.52, -7.4, 270, "F", (-6.52, -9.45)),
    "Y1": (1.65, -3.15, 270, "F", (3.6, -4.6)),            # next to pins 13 and 14
    "C5": (2.8, -6.3, 0, "F", (5.1, -6.3)),
    "C6": (1.25, 1.0, 90, "F", (1.25, 3.1)),
    # front: power path runs right to left: Q1, JR1, C1, then the module
    "Q1": (10.0, 9.0, 180, "F", (13.2, 8.6)),
    "JR1": (6.0, 9.0, 180, "F", (6.0, 10.7)),
    "C1": (1.6, 8.9, 180, "F", (1.6, 11.0)),
    # front: both LEDs inside the light well, resistors outside it
    "D1": (LED[0], 0.9, 0, "F", (10.3, 1.0)),
    "D2": (LED[0], -0.9, 0, "F", (10.3, -1.0)),
    "R3": (6.0, 5.9, 0, "F", (6.0, 7.35)),
    "R4": (9.2, 5.9, 0, "F", (12.0, 5.9)),
    # front: pull-ups where the bus enters the neck
    "R2": (14.2, 3.0, 270, "F", (12.3, 3.0)),
    "R1": (14.2, -3.0, 90, "F", (12.3, -3.0)),
    # tongue
    "U2": (27.65, 0.75, 0, "F", (24.0, 5.75)),
    "C7": (27.65, -1.25, 0, "F", (24.0, -5.75)),
    # back
    "BT1": (3.0, -3.0, 0, "B", (3.0, -14.2)),              # open side towards -y
    "J1": (1.4, 11.8, 90, "B", (6.0, 13.4)),              # long side along x: the ribbon plug clears the cell
    "SW1": (-8.4, 7.6, 0, "B", (-8.0, 4.5)),              # side push: the plunger faces the board edge
    # back: test points clear of the cell's exit path (x > -7)
    "TP1": (-11.0, 3.40, 0, "B", (-14.1, 3.4)), "TP2": (-11.0, 0.86, 0, "B", (-13.8, 0.86)),
    "TP7": (-11.0, -1.68, 0, "B", (-13.8, -1.68)), "TP8": (-11.0, -4.22, 0, "B", (-13.8, -4.22)),
    "TP3": (-11.0, -6.76, 0, "B", (-13.8, -6.76)), "TP6": (-11.0, -9.30, 0, "B", (-8.7, -11.0)),
    "TP4": (8.0, 10.2, 0, "B", (8.0, 8.4)), "TP5": (11.2, 8.2, 0, "B", (11.5, 6.4)),    # bus, on its way from the module to the neck
}

TEXT = 0.8                    # label height, mm (exception to the 1.0 mm house rule: see puck.kicad_dru)
LABEL = {"SW1": "RESET", "BT1": "CR2032 + UP"}      # what it does, printed instead of the designator; test points take theirs from the net

mm = pcbnew.FromMM
V = lambda x, y: pcbnew.VECTOR2I(mm(OX + x), mm(OY - y))


def netlist():
    with tempfile.TemporaryDirectory() as t:
        out = Path(t) / "puck.net"
        subprocess.run([str(APP / "MacOS/kicad-cli"), "sch", "export", "netlist", "--format", "kicadsexpr", "-o", str(out),
                        str(HW / "puck.kicad_sch")], check=True, capture_output=True)
        text = out.read_text()
    comps, nets = {}, {}
    for m in re.finditer(r'\(comp\s*\(ref "([^"]+)"\)\s*\(value "([^"]*)"\)(.*?)(?=\(comp\s|\(libparts)', text, re.S):
        body = m[3]
        sheet = re.search(r'\(sheetpath\s*\(names "[^"]*"\)\s*\(tstamps "([^"]*)"', body)[1]
        stamp = re.findall(r'\(tstamps "([^"]*)"', body)[-1]
        comps[m[1]] = dict(value=m[2], fp=re.search(r'\(footprint "([^"]*)"', body)[1], path=sheet + stamp,
                           fields=dict(re.findall(r'\(field\s*\(name "([^"]+)"\)\s*"([^"]*)"\)', body)))
    for m in re.finditer(r'\(net\s*\(code "\d+"\)\s*\(name "([^"]+)"\)(.*?)(?=\(net\s*\(code|\Z)', text, re.S):
        for ref, pin in re.findall(r'\(ref "([^"]+)"\)\s*\(pin "([^"]+)"', m[2]):
            nets[ref, pin] = m[1]
    return comps, nets


board = pcbnew.CreateEmptyBoard()
board.SetCopperLayerCount(2)
board.GetDesignSettings().SetBoardThickness(mm(1.6))
tb = board.GetTitleBlock()
tb.SetTitle("Puck")
tb.SetRevision("A")
tb.SetCompany("Karti Labs")


# ---------------------------------------------------------------- outline
def shape(kind, layer=pcbnew.Edge_Cuts, w=0.1):
    s = pcbnew.PCB_SHAPE(board, kind)
    s.SetLayer(layer)
    s.SetWidth(mm(w))
    board.Add(s)
    return s


def line(a, b, layer=pcbnew.Edge_Cuts, w=0.1):
    s = shape(pcbnew.SHAPE_T_SEGMENT, layer, w)
    s.SetStart(V(*a)); s.SetEnd(V(*b))


def arc(a, m, b, layer=pcbnew.Edge_Cuts, w=0.1):
    s = shape(pcbnew.SHAPE_T_ARC, layer, w)
    s.SetArcGeometry(V(*a), V(*m), V(*b))


def mid(c, a, b):
    """Point on the short arc a-b about c."""
    r = math.dist(c, a)
    x, y = (a[0] + b[0]) / 2 - c[0], (a[1] + b[1]) / 2 - c[1]
    L = math.hypot(x, y)
    return (c[0] + x * r / L, c[1] + y * r / L)


def fillet_to_board(y, r, away):
    """Concave fillet between the board circle and a horizontal edge at y. Returns centre, point on circle, point on edge."""
    cy = y + away * r
    c = (math.sqrt((R + r) ** 2 - cy * cy), cy)
    return c, (c[0] * R / (R + r), c[1] * R / (R + r)), (c[0], y)


flat_y = math.sqrt(R * R - FLAT * FLAT)
line((FLAT, -flat_y), (FLAT, flat_y))
HOLES = []
nf = fillet_to_board(NECK, 1.5, 1)
for s in (1, -1):
    m = lambda p: (p[0], s * p[1])
    if RAILS:
        of = fillet_to_board(RAIL, 1.0, 1)
        arc(m((FLAT, flat_y)), m((0, R)), m(of[1]))
        arc(m(of[1]), m(mid(of[0], of[1], of[2])), m(of[2]))
        line(m(of[2]), m((BAR + 1.5, RAIL)))
        arc(m((BAR + 1.5, RAIL)), m(mid((BAR + 1.5, RAIL - 1), (BAR + 1.5, RAIL), (BAR + 2.5, RAIL - 1))), m((BAR + 2.5, RAIL - 1)))
        # slot: board circle, neck, tongue, round the tip tab, rail
        sf = fillet_to_board(SLOT, 1.0, -1)
        arc(m(sf[1]), m(mid((0, 0), sf[1], nf[1])), m(nf[1]))
        arc(m((X1, TONGUE)), m((X1 + 1, TONGUE - 1)), m((BAR, TONGUE)))
        line(m((BAR, TONGUE)), m((BAR, SLOT - 1)))
        arc(m((BAR, SLOT - 1)), m(mid((BAR - 1, SLOT - 1), (BAR, SLOT - 1), (BAR - 1, SLOT))), m((BAR - 1, SLOT)))
        line(m((BAR - 1, SLOT)), m(sf[2]))
        arc(m(sf[2]), m(mid(sf[0], sf[2], sf[1])), m(sf[1]))
        a0, a1 = math.atan2(sf[1][1], sf[1][0]), math.atan2(of[1][1], of[1][0])
        n = 4
        for i in range(n):
            a = a0 + (a1 - a0) * (i + 0.5) / n
            HOLES.append(m((R * math.cos(a), R * math.sin(a))))
    else:
        arc(m((FLAT, flat_y)), m((0, R)), m(nf[1]))
        line(m((X1, TONGUE)), (X1, 0))
    arc(m(nf[1]), m(mid(nf[0], nf[1], nf[2])), m(nf[2]))
    line(m(nf[2]), m((X0 - 1, NECK)))
    arc(m((X0 - 1, NECK)), m(mid((X0 - 1, NECK + 1), (X0 - 1, NECK), (X0, NECK + 1))), m((X0, NECK + 1)))
    line(m((X0, TONGUE)), m((X1, TONGUE)))
if RAILS:
    line((BAR + 2.5, RAIL - 1), (BAR + 2.5, 1 - RAIL))
    HOLES += [(X1 + 0.25, y) for y in (-1, 0, 1)]
for i, p in enumerate(HOLES):                               # mouse bites: 0.5 mm unplated
    f = pcbnew.FOOTPRINT(board)
    f.SetReference(f"MB{i + 1}")
    f.Reference().SetVisible(False)
    f.Value().SetVisible(False)
    f.SetAttributes(pcbnew.FP_BOARD_ONLY | pcbnew.FP_EXCLUDE_FROM_BOM | pcbnew.FP_EXCLUDE_FROM_POS_FILES)
    pad = pcbnew.PAD(f)
    pad.SetAttribute(pcbnew.PAD_ATTRIB_NPTH)
    pad.SetShape(pcbnew.PAD_SHAPE_CIRCLE)
    pad.SetSize(pcbnew.VECTOR2I(mm(0.5), mm(0.5)))
    pad.SetDrillSize(pcbnew.VECTOR2I(mm(0.5), mm(0.5)))
    pad.SetLayerSet(pad.UnplatedHoleMask())
    f.Add(pad)
    board.Add(f)
    f.SetPosition(V(*p))


# ---------------------------------------------------------------- keep-outs
def keepout(name, pts, tracks=True):
    z = pcbnew.ZONE(board)
    z.SetIsRuleArea(True)
    z.SetZoneName(name)
    ls = pcbnew.LSET()
    ls.AddLayer(pcbnew.F_Cu); ls.AddLayer(pcbnew.B_Cu)
    z.SetLayerSet(ls)
    z.SetDoNotAllowZoneFills(True)
    z.SetDoNotAllowVias(True)
    z.SetDoNotAllowTracks(tracks)
    z.SetDoNotAllowPads(False)
    z.SetDoNotAllowFootprints(False)
    o = z.Outline()
    o.NewOutline()
    for p in pts:
        o.Append(V(*p))
    board.Add(z)


rect = lambda a, b, c, d: [(a, b), (c, b), (c, d), (a, d)]
keepout("ANTENNA: no metal, every layer", rect(-17.5, -13, STRIP, 13))
keepout("NECK: four thin traces only, no pour, no vias", rect(15.5, -NECK - 1.5, X0, NECK + 1.5), tracks=False)
if RAILS:
    for s in (1, -1):
        keepout("RAIL: breaks off, no copper", rect(17.7, s * SLOT, 34.5, s * 7.5))
    keepout("TIP BAR: breaks off, no copper", rect(X1, -SLOT, 34.5, SLOT))
for a in (50, 130, 230, 300):                               # enclosure posts, both sides
    x, y = 16.2 * math.cos(math.radians(a)), 16.2 * math.sin(math.radians(a))
    keepout(f"POST {a}", [(x + 1.5 * math.cos(t * math.pi / 8), y + 1.5 * math.sin(t * math.pi / 8)) for t in range(16)])



def silk(txt, x, y, h, w, back=False, left=False):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(txt)
    t.SetLayer(pcbnew.B_SilkS if back else pcbnew.F_SilkS)
    t.SetMirrored(back)
    t.SetTextSize(pcbnew.VECTOR2I(mm(h), mm(h)))
    t.SetTextThickness(mm(w))
    if left:
        t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_LEFT)
    t.SetPosition(V(x, y))
    board.Add(t)


# ---------------------------------------------------------------- brand and board name, front
def mark(cx, cy, width):
    """The Karti Labs mark (karti.co public/brand/karti-labs-mark.svg) in one colour."""
    k = width / 56.4
    at = lambda x, y: (cx + (x - 32) * k, cy - (y - 32.6) * k)
    ridge = [(8, 43), (12, 43), (24, 31), (30, 37), (42, 25), (48, 31), (56, 31)]
    for i, (a, c) in enumerate(zip(ridge, ridge[1:])):
        a = (a[0] + 4.2, a[1]) if i == 0 else a             # stop at the end rings, keep their centres open
        c = (c[0] - 4.2, c[1]) if i == len(ridge) - 2 else c
        if a != c:
            if a[0] < c[0]:
                line(at(*a), at(*c), pcbnew.F_SilkS, 4 * k)
    for x, y, r, w, fill in ((30, 24, 6, 0, True), (8, 43, 2.95, 2.5, False), (56, 31, 2.95, 2.5, False)):
        s = shape(pcbnew.SHAPE_T_CIRCLE, pcbnew.F_SilkS, w * k)
        s.SetCenter(V(*at(x, y)))
        s.SetEnd(V(*at(x + r, y)))
        s.SetFilled(fill)


mark(-5.2, -11.8, 6.0)
silk("KartiLabs", -1.0, -11.0, 1.5, 0.22, left=True)
silk("Puck rev A", -1.0, -12.9, 1.0, 0.16, left=True)

# ---------------------------------------------------------------- parts
comps, nets = netlist()
missing = set(comps) ^ set(PLACE)
if missing:
    sys.exit(f"schematic and floorplan disagree: {sorted(missing)}")
items = {}
for name in sorted(set(nets.values())):
    items[name] = pcbnew.NETINFO_ITEM(board, name)
    board.Add(items[name])
for ref, (x, y, rot, side, text) in PLACE.items():
    c = comps[ref]
    lib, name = c["fp"].split(":")
    f = pcbnew.FootprintLoad(str(HW / "puck.pretty" if lib == "Puck" else LIB / f"{lib}.pretty"), name)
    f.SetFPID(pcbnew.LIB_ID(lib, name))
    f.SetReference(ref)
    f.SetValue(c["value"])
    f.SetPath(pcbnew.KIID_PATH(c["path"]))
    board.Add(f)
    f.SetPosition(V(x, y))
    f.SetOrientationDegrees(rot)
    if side == "B":                                         # after the angle: KiCad stores a left-right flip as 180 degrees
        f.Flip(V(x, y), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    for pad in f.Pads():
        if (ref, pad.GetNumber()) in nets:
            pad.SetNet(items[nets[ref, pad.GetNumber()]])
    f.Reference().SetTextSize(pcbnew.VECTOR2I(mm(TEXT), mm(TEXT)))
    f.Reference().SetTextThickness(mm(0.15))
    f.Reference().SetPosition(V(*text))
    f.Reference().SetTextAngleDegrees(0)
    if ref.startswith("TP"):
        LABEL[ref] = nets[ref, "1"].lstrip("/").replace("UART_", "")
    if ref in LABEL:                                        # the designator stays on the Fab layer for assembly
        silk(LABEL[ref], *text, TEXT, 0.15, back=side == "B")
        f.Reference().SetLayer(pcbnew.B_Fab if side == "B" else pcbnew.F_Fab)
        f.Reference().SetPosition(V(x, y))
    for k, v in c["fields"].items():
        if k not in ("Reference", "Value", "Footprint", "Datasheet", "Description"):
            f.SetField(k, v)
            f.GetField(k).SetVisible(False)

p1 = next(p for p in board.FindFootprintByReference("J1").Pads() if p.GetNumber() == "1")
px, py = pcbnew.ToMM(p1.GetPosition().x) - OX, OY - pcbnew.ToMM(p1.GetPosition().y)
silk("1", px + math.copysign(1.4, px - 1.4), py, TEXT, 0.15, back=True)

# drawing aids, on a user layer that is never fabricated
for r in (3.5, 4.5):
    s = shape(pcbnew.SHAPE_T_CIRCLE, pcbnew.Cmts_User, 0.1)
    s.SetCenter(V(*LED)); s.SetEnd(V(LED[0] + r, LED[1]))
for x in (-7.0, 13.0):                                       # path of the cell as it slides out
    line((x, -3), (x, -17), pcbnew.Cmts_User, 0.1)

pcbnew.SaveBoard(str(OUT), board)
# KiCad's Python cannot set the stackup, so it goes in as text: gold (ENIG) finish, because the cell presses on a bare pad
STACKUP = """		(stackup
			(layer "F.SilkS" (type "Top Silk Screen") (color "White"))
			(layer "F.Paste" (type "Top Solder Paste"))
			(layer "F.Mask" (type "Top Solder Mask") (color "Green") (thickness 0.01))
			(layer "F.Cu" (type "copper") (thickness 0.035))
			(layer "dielectric 1" (type "core") (thickness 1.51) (material "FR4") (epsilon_r 4.5) (loss_tangent 0.02))
			(layer "B.Cu" (type "copper") (thickness 0.035))
			(layer "B.Mask" (type "Bottom Solder Mask") (color "Green") (thickness 0.01))
			(layer "B.Paste" (type "Bottom Solder Paste"))
			(layer "B.SilkS" (type "Bottom Silk Screen") (color "White"))
			(copper_finish "ENIG")
			(dielectric_constraints no)
		)
"""
OUT.write_text(OUT.read_text().replace("\t(setup\n", "\t(setup\n" + STACKUP, 1))
print(f"{OUT.name}: {len(PLACE)} parts, {len(HOLES)} mouse bites, {len(items)} nets")
