"""Build Puck's enclosure concept in Fusion. Run through the KartiFusion bridge:

    exec(open("<repo>/projects/01-puck/mechanical/tools/build_enclosure.py").read())

Always builds a NEW document. Millimetres here, centimetres in the API.
x: antenna end (-) to sensor tip (+). z: 0 = back of the body, 12 = front face, -5 = wall.
Heights are user parameters. The 2D outlines come from this script: change them here and rerun.
"""
import math
import adsk.core
import adsk.fusion

HOLDER = ("/Applications/KiCad/KiCad.app/Contents/SharedSupport/3dmodels/Battery.3dshapes/"
          "BatteryHolder_Keystone_3034_1x20mm.step")
PARAMS = [  # name, value, comment
    ("body_t", "12 mm", "Body thickness, signed off 2026-12-22"),
    ("wall", "1.5 mm", "Nominal wall"),
    ("split_z", "6.5 mm", "Parting line: just behind the board's back face, so the cell can slide out over the rim"),
    ("pcb_back", "6.34 mm", "Back face of the board"),
    ("pcb_t", "1.6 mm", "Board thickness (S7b)"),
    ("rim_h", "2 mm", "Height of the thick sealing rim on the front shell"),
    ("foam_gap", "1 mm", "1.5 mm foam squeezed 33 % (S6: 20-50 %)"),
    ("light_skin", "0.6 mm", "Wall left over the status LED"),
    ("disc_base", "1.5 mm", "Wall disc plate"),
    ("gap", "5 mm", "Room air behind the body (E-1)"),
]
CELL = (3.0, -3.0)
J1, SW1 = (1.4, 11.8, 7.36, 8.58, 5.13), (-8.4, 8.1, 7.8, 5.5, 1.65)     # x, y, dx, dy, height off the back. J1: Harwin drawing 4.68 +/- 0.45, tallest
BOSS = [(19.9, 6.6), (19.9, -6.6)]
INSERT_HOLE = 3.2                        # for an M2.5 heat-set insert 3.5 mm across: 0.3 mm smaller than the knurl
SUPPORT = [(16.2 * math.cos(math.radians(a)), 16.2 * math.sin(math.radians(a))) for a in (50, 130, 230, 300)]   # 300: clear of the clip's tab
LED = (7.5, 0.0)
VENTS = [(3.9, 25.35, 21.45), (2.7, 27.15, 24.45), (1.5, 28.95, 27.45)]   # arm height, arm end x, apex x
VENT_W = 1.2


def pocket(x0, d, r_boss=None):
    """Sensor pocket outline inside the drop, from x0 to the tip, d mm in from the outer face (r_boss: go round the bosses)."""
    k = 11 / 24
    n = math.sqrt(1 - k * k)
    r = 9 - d
    side = lambda x: (20 - d - x * k) / n
    arc = [(24 + r * math.cos(a), r * math.sin(a)) for a in (math.radians(62.7 - i * 62.7 / 8) for i in range(9))]
    up = [(x0, 0.0)]
    if r_boss:
        # keep between the bosses, then step out past them
        xb = 19.9 + r_boss
        up = [(x0, 6.6 - r_boss)] + [(19.9 + r_boss * math.sin(math.radians(q)), 6.6 - r_boss * math.cos(math.radians(q)))
                                     for q in (0, 30, 60, 90)] + [(xb, side(xb))]
    else:
        up = [(x0, side(x0))]
    top = up + arc
    return top + [(x, -y) for x, y in reversed(top[:-1])]


MM = 0.1

doc = app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
doc.name = "Puck enclosure concept"
design = adsk.fusion.Design.cast(app.activeProduct)
root = design.rootComponent
for n, v, c in PARAMS:
    design.userParameters.add(n, adsk.core.ValueInput.createByString(v), "mm", c)
P3 = lambda x, y, z=0: adsk.core.Point3D.create(x * MM, y * MM, z * MM)
VS = adsk.core.ValueInput.createByString
OPS = adsk.fusion.FeatureOperations
NEW, JOIN, CUT = OPS.NewBodyFeatureOperation, OPS.JoinFeatureOperation, OPS.CutFeatureOperation


def component(name):
    occ = root.occurrences.addNewComponent(adsk.core.Matrix3D.create())
    occ.component.name = name
    return occ.component


# ---- 2D shapes: each draws closed loops in a sketch
def drop(d=0.0):
    b = 11 / 24
    a = math.sqrt(1 - b * b)
    R, r = 20 - d, 9 - d

    def f(s):
        c = s.sketchCurves
        big = c.sketchArcs.addByThreePoints(P3(R * b, R * a), P3(-R, 0), P3(R * b, -R * a))
        small = c.sketchArcs.addByThreePoints(P3(24 + r * b, -r * a), P3(24 + r, 0), P3(24 + r * b, r * a))
        c.sketchLines.addByTwoPoints(P3(R * b, -R * a), P3(24 + r * b, -r * a))
        c.sketchLines.addByTwoPoints(P3(24 + r * b, r * a), P3(R * b, R * a))
    return f


def poly(pts):
    def f(s):
        for i, p in enumerate(pts):
            s.sketchCurves.sketchLines.addByTwoPoints(P3(*p), P3(*pts[(i + 1) % len(pts)]))
    return f


def box(cx, cy, dx, dy):
    return poly([(cx - dx / 2, cy - dy / 2), (cx + dx / 2, cy - dy / 2), (cx + dx / 2, cy + dy / 2), (cx - dx / 2, cy + dy / 2)])


def circle(cx, cy, r):
    return lambda s: s.sketchCurves.sketchCircles.addByCenterRadius(P3(cx, cy), r * MM)


def sector(r1, r2, a1, a2):
    q = lambda r, a: P3(r * math.cos(math.radians(a)), r * math.sin(math.radians(a)))

    def f(s):
        c, m = s.sketchCurves, (a1 + a2) / 2
        c.sketchArcs.addByThreePoints(q(r1, a1), q(r1, m), q(r1, a2))
        c.sketchArcs.addByThreePoints(q(r2, a1), q(r2, m), q(r2, a2))
        c.sketchLines.addByTwoPoints(q(r1, a1), q(r2, a1))
        c.sketchLines.addByTwoPoints(q(r1, a2), q(r2, a2))
    return f


def slot(x1, y1, x2, y2, w):
    L = math.hypot(x2 - x1, y2 - y1)
    u, v = (x2 - x1) / L * w / 2, (y2 - y1) / L * w / 2
    return poly([(x1 - v - u, y1 + u - v), (x2 - v + u, y2 + u + v), (x2 + v + u, y2 - u + v), (x1 + v - u, y1 - u - v)])


def ext(comp, shape, z0, h, op, body=None, taper=None, name=None):
    """Extrude from z0 upwards by h (both expressions). All closed regions are used."""
    s = comp.sketches.add(comp.xYConstructionPlane)
    s.isComputeDeferred = True
    shape(s)
    s.isComputeDeferred = False
    prof = adsk.core.ObjectCollection.create()
    for p in s.profiles:
        prof.add(p)
    if not prof.count:
        raise RuntimeError(f"no closed profile: {name} {z0}")
    i = comp.features.extrudeFeatures.createInput(prof, op)
    i.startExtent = adsk.fusion.OffsetStartDefinition.create(VS(z0))
    i.setOneSideExtent(adsk.fusion.DistanceExtentDefinition.create(VS(h)),
                       adsk.fusion.ExtentDirections.PositiveExtentDirection, *([VS(taper)] if taper else []))
    if body and op != NEW:
        i.participantBodies = [body]
    f = comp.features.extrudeFeatures.add(i)
    s.isVisible = False
    if op == NEW:
        f.bodies.item(0).name = name or comp.name
        return f.bodies.item(0)
    return f


def round_face(comp, body, z, r):
    """Fillet the outer loop of the largest flat face at height z."""
    faces = [f for f in body.faces if f.geometry.objectType == adsk.core.Plane.classType()
             and abs(f.boundingBox.minPoint.z - z * MM) < 1e-5 and abs(f.boundingBox.maxPoint.z - z * MM) < 1e-5]
    face = max(faces, key=lambda f: f.area)
    edges = adsk.core.ObjectCollection.create()
    for loop in face.loops:
        if loop.isOuter:
            for e in loop.edges:
                edges.add(e)
    i = comp.features.filletFeatures.createInput()
    i.addConstantRadiusEdgeSet(edges, VS(f"{r} mm"), True)
    comp.features.filletFeatures.add(i)


# ---------------------------------------------------------------- front shell
fs = component("front_shell")
front = ext(fs, drop(), "split_z", "body_t - split_z", NEW)
round_face(fs, front, 12, 3)
ext(fs, drop(1.5), "split_z + rim_h", "body_t - wall - split_z - rim_h", CUT, front)
round_face(fs, front, 10.5, 1.5)
ext(fs, drop(2.5), "split_z", "rim_h", CUT, front)
ext(fs, box(-16.825, 0, 1.65, 6.0), "split_z", "rim_h", CUT, front)                       # notch for the cap's hook
for b in BOSS:                                              # M2.5 heat-set inserts
    ext(fs, circle(*b, 3.0), "3 mm", "body_t - wall - 3 mm", JOIN, front)
# partition between the sealed cavity and the sensor pocket; the neck passes under the short middle piece
for y in (1, -1):
    ext(fs, box(18.7, y * 6.95, 1.4, 9.9), "split_z", "body_t - wall - split_z", JOIN, front)
ext(fs, box(18.7, 0, 1.4, 4.2), "pcb_back + pcb_t + foam_gap", "body_t - wall - pcb_back - pcb_t - foam_gap", JOIN, front)
for p in SUPPORT:
    ext(fs, circle(*p, 1.2), "pcb_back + pcb_t", "body_t - wall - pcb_back - pcb_t", JOIN, front)
ext(fs, circle(*LED, 4.5), "pcb_back + pcb_t + 1 mm", "body_t - wall - pcb_back - pcb_t - 1 mm", JOIN, front)   # light well
ext(fs, circle(*LED, 3.5), "pcb_back + pcb_t + 1 mm", "body_t - light_skin - pcb_back - pcb_t - 1 mm", CUT, front)
for b in BOSS:
    ext(fs, circle(*b, INSERT_HOLE / 2), "3 mm", "6 mm", CUT, front)          # insert up to 5.5 long
ext(fs, poly(pocket(19.0, 1.3)), "body_t - wall - 0.6 mm", "0.6 mm", JOIN, front)              # flat pad: glue face for the membrane
for w, a, c in VENTS:                                                                  # ridge vents
    for y in (1, -1):
        ext(fs, slot(a, y * w, c, 0, VENT_W), "body_t - wall - 0.7 mm", "wall + 0.8 mm", CUT, front)
ext(fs, box(32, 0, 4, 6), "split_z + 1.5 mm", "1.6 mm", CUT, front)                        # tip opening: drain and airflow, no membrane

mb = component("membrane")
MEMBRANE = pocket(19.45, 1.9, 3.3)
ext(mb, poly(MEMBRANE), "body_t - wall - 0.9 mm", "0.3 mm", NEW)


def seg(p, a, b):
    L = (b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2
    t = max(0, min(1, ((p[0] - a[0]) * (b[0] - a[0]) + (p[1] - a[1]) * (b[1] - a[1])) / L))
    return math.hypot(a[0] + t * (b[0] - a[0]) - p[0], a[1] + t * (b[1] - a[1]) - p[1])


def slot_corners(x1, y1, x2, y2, w):
    L = math.hypot(x2 - x1, y2 - y1)
    u, v = (x2 - x1) / L * w / 2, (y2 - y1) / L * w / 2
    return [(x1 - v - u, y1 + u - v), (x2 - v + u, y2 + u + v), (x2 + v + u, y2 - u + v), (x1 + v - u, y1 - u - v)]


GLUE = min(seg(p, MEMBRANE[i - 1], MEMBRANE[i]) for w, a, c in VENTS for p in slot_corners(a, w, c, 0, VENT_W)
           for i in range(len(MEMBRANE)))

# ---------------------------------------------------------------- back cap
bc = component("back_cap")
cap = ext(bc, drop(), "0 mm", "split_z", NEW)
round_face(bc, cap, 0, 1)
ext(bc, drop(2.5), "wall", "split_z - wall", CUT, cap)
for b in BOSS:
    ext(bc, circle(*b, 3.9), "0.5 mm", "2.5 mm - 0.05 mm", JOIN, cap)
for y in (1, -1):
    ext(bc, box(18.7, y * 6.95, 1.4, 9.9), "wall", "split_z - foam_gap - wall", JOIN, cap)
ext(bc, box(18.7, 0, 1.4, 4.2), "wall", "pcb_back - foam_gap - wall", JOIN, cap)
ext(bc, drop(1.0), "split_z - foam_gap", "foam_gap", CUT, cap)                            # foam seat
for b in BOSS:
    ext(bc, circle(*b, 3.3), "2.95 mm", "split_z", CUT, cap)                             # room for the front bosses
    ext(bc, circle(*b, 1.45), "-1 mm", "6 mm", CUT, cap)
    ext(bc, circle(*b, 2.6), "0 mm", "1.2 mm", CUT, cap, taper="-44 deg")                 # countersink
for p in SUPPORT:
    ext(bc, circle(*p, 1.2), "wall", "pcb_back - wall - 0.2 mm", JOIN, cap)
ext(bc, box(-17.075, 0, 0.75, 5.0), "wall", "split_z + rim_h + 1.1 mm - wall", JOIN, cap)     # hook, inside the seal
ext(bc, box(-17.45, 0, 1.5, 5.0), "split_z + rim_h + 0.1 mm", "1 mm", JOIN, cap)
ext(bc, box(J1[0], J1[1], 7.6, 3.6), "wall - 0.6 mm", "0.6 mm", CUT, cap)                  # pocket over J1's pins: 0.9 mm wall left
for a in (0, 120, 240):                                                                   # bayonet lugs
    ext(bc, sector(10.5, 12.55, a - 18, a + 18), "-3.05 mm", "3.15 mm", JOIN, cap)
    ext(bc, sector(12.5, 14.15, a - 18, a + 18), "-3.05 mm", "1.1 mm", JOIN, cap)

# ---------------------------------------------------------------- foam, drawn squeezed to foam_gap. Cut from 1.6 mm sheet.
def without_bosses(comp, body, z, h):
    for b in BOSS:
        ext(comp, circle(*b, 3.3), z, h, CUT, body)


fo = component("foam_ring")                          # on the cap's rim, with a stub each side along the partition
ring = ext(fo, drop(1.0), "split_z - foam_gap", "foam_gap", NEW)
ext(fo, drop(2.5), "split_z - foam_gap", "foam_gap", CUT, ring)
for y in (1, -1):
    ext(fo, box(18.7, y * 10.6, 1.4, 1.6), "split_z - foam_gap", "foam_gap", JOIN, ring)
without_bosses(fo, ring, "split_z - foam_gap", "foam_gap")
ext(fo, box(-16.9, 0, 1.6, 5.6), "split_z - foam_gap", "foam_gap", CUT, ring)               # clear of the cap's hook
fl = component("foam_neck_lower")                    # cap side of the neck, between the bosses
lower = ext(fl, box(18.7, 0, 1.4, 8.0), "pcb_back - foam_gap + 0.16 mm", "foam_gap - 0.16 mm", NEW)
ext(fl, box(18.7, 0, 1.4, 4.0), "pcb_back - foam_gap", "0.16 mm", JOIN, lower)
without_bosses(fl, lower, "pcb_back - foam_gap", "foam_gap")
fu = component("foam_neck_upper")                    # shell side of the neck
ext(fu, box(18.7, 0, 1.4, 4.0), "pcb_back + pcb_t", "foam_gap", NEW)

# ---------------------------------------------------------------- wall disc
wd = component("wall_disc")
disc = ext(wd, circle(0, 0, 16), "-gap", "gap - 0.3 mm", NEW)
ext(wd, circle(0, 0, 14.6), "-gap + disc_base", "gap", CUT, disc)
for a in (0, 120, 240):
    ext(wd, sector(13.0, 14.7, a - 20, a + 20), "-1.5 mm", "1.2 mm", JOIN, disc)           # tabs over the lugs
    ext(wd, sector(12.9, 14.7, a - 23, a - 20), "-gap + disc_base", "3.2 mm", JOIN, disc)  # end stop
    ext(wd, sector(15.6, 16.5, a + 21, a + 55), "-gap + disc_base", "5 mm", CUT, disc)     # detent arm: 1.0 mm thick
    ext(wd, sector(14.3, 16.5, a + 20.2, a + 22), "-gap + disc_base", "5 mm", CUT, disc)
    ext(wd, sector(14.3, 16.5, a + 21, a + 52), "-gap + disc_base", "0.4 mm", CUT, disc)
    q = math.radians(a + 26)
    ext(wd, circle(14.75 * math.cos(q), 14.75 * math.sin(q), 1.2), "-gap + disc_base + 0.4 mm", "2.8 mm", JOIN, disc)
    ext(wd, sector(15.6, 17.5, a + 21, a + 55), "-gap + disc_base", "5 mm", CUT, disc)
ext(wd, circle(0, 0, 1.7), "-gap - 1 mm", "4 mm", CUT, disc)                               # M3 / #4 wall screw
for y in (1, -1):
    ext(wd, box(0, y * 8, 5.5, 2.0), "-gap - 1 mm", "4 mm", CUT, disc)                     # zip-tie slots

# ---------------------------------------------------------------- board and parts, for fit
pc = component("pcb")
R = 17.0
xe = -math.sqrt(R * R - 5.25 ** 2)


def board(s):
    c = s.sketchCurves
    yn = 1.5
    xn = math.sqrt(R * R - yn * yn)
    c.sketchLines.addByTwoPoints(P3(xe, -5.25), P3(xe, 5.25))
    up, dn = math.radians(100), math.radians(-100)
    c.sketchArcs.addByThreePoints(P3(xe, 5.25), P3(R * math.cos(up), R * math.sin(up)), P3(xn, yn))
    c.sketchArcs.addByThreePoints(P3(xe, -5.25), P3(R * math.cos(dn), R * math.sin(dn)), P3(xn, -yn))
    pts = [(xn, yn), (25.9, yn), (25.9, 2.5), (29.4, 2.5), (29.4, -2.5), (25.9, -2.5), (25.9, -yn), (xn, -yn)]
    for p, q in zip(pts, pts[1:]):
        c.sketchLines.addByTwoPoints(P3(*p), P3(*q))


ext(pc, board, "pcb_back", "pcb_t", NEW, name="pcb")
TOP = "pcb_back + pcb_t"
ext(pc, box(xe + 8.0, 0, 16.0, 10.0), TOP, "2.2 mm", NEW, name="module")       # MDBT42Q-512KV2, tallest per its spec
ext(pc, box(27.65, 0.75, 1.5, 1.5), TOP, "0.55 mm", NEW, name="sensor")
ext(pc, box(*LED, 1.6, 2.6), TOP, "0.7 mm", NEW, name="led")
ext(pc, box(*SW1[:4]), f"pcb_back - {SW1[4]} mm", f"{SW1[4]} mm", NEW, name="reset")
hd = ext(pc, box(*J1[:2], 6.85, 5.8), "pcb_back - 1.93 mm", "1.93 mm", NEW, name="header")            # body and tails, largest
ext(pc, box(*J1[:2], 5.7, 1.7), f"pcb_back - {J1[4]} mm", f"{J1[4]} mm - 1.93 mm", JOIN, hd)          # pins
ext(pc, circle(*CELL, 10.0), "pcb_back - 3.4 mm", "3.2 mm", NEW, name="cell")
app.importManager.importToTarget(app.importManager.createSTEPImportOptions(HOLDER), root)
hold = root.occurrences.item(root.occurrences.count - 1)
hold.component.name = "holder"
m = adsk.core.Matrix3D.create()
m.setToRotation(math.pi, adsk.core.Vector3D.create(1, 0, 0), adsk.core.Point3D.create(0, 0, 0))   # onto the back
# the turn puts the open side at +y; a half turn brings it back to -y, the side with a clear path
m2 = adsk.core.Matrix3D.create()
m2.setToRotation(math.pi, adsk.core.Vector3D.create(0, 0, 1), adsk.core.Point3D.create(0, 0, 0))
m.transformBy(m2)
m.translation = adsk.core.Vector3D.create(CELL[0] * MM, CELL[1] * MM, 6.34 * MM)
hold.transform2 = m
if design.snapshots.hasPendingSnapshot:
    design.snapshots.add()

result = {"glue_ring_mm": round(GLUE, 2), "features": design.timeline.count,
          "unhealthy": [design.timeline.item(i).name for i in range(design.timeline.count)
                        if design.timeline.item(i).healthState != 0],
          "bodies": {f"{o.component.name}/{b.name}": [round(v * 10, 2) for v in (*b.boundingBox.minPoint.asArray(), *b.boundingBox.maxPoint.asArray(), b.volume * 100)]
                     for o in root.allOccurrences for b in o.bRepBodies}}
