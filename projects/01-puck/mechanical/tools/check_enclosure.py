"""Fit checks on the active Puck enclosure. Uses solid booleans and sampled motion,
not Fusion's interference dialog. Run through the KartiFusion bridge like build_enclosure.py."""
import math
import adsk.core
import adsk.fusion

design = adsk.fusion.Design.cast(app.activeProduct)
root = design.rootComponent
T = adsk.fusion.TemporaryBRepManager.get()
INT = adsk.fusion.BooleanTypes.IntersectionBooleanType
B = {}
for o in root.allOccurrences:
    for b in o.bRepBodies:
        B["holder" if o.component.name == "holder" else b.name] = b


def moved(b, dx=0, dy=0, dz=0, rot=0):
    c = T.copy(b)
    m = adsk.core.Matrix3D.create()
    m.setToRotation(math.radians(rot), adsk.core.Vector3D.create(0, 0, 1), adsk.core.Point3D.create(0, 0, 0))
    m.translation = adsk.core.Vector3D.create(dx / 10, dy / 10, dz / 10)
    T.transform(c, m)
    return c


def overlap(a, b):
    """Shared volume in mm3, and where."""
    c = T.copy(a)
    try:
        ok = T.booleanOperation(c, T.copy(b), INT)
    except RuntimeError:
        return 0.0, None
    if not ok or c.volume < 1e-7:
        return 0.0, None
    q = c.boundingBox
    return round(c.volume * 1000, 3), [round(v * 10, 2) for v in (*q.minPoint.asArray(), *q.maxPoint.asArray())]


def gap(a, b):
    return round(app.measureManager.measureMinimumDistance(a, b).value * 10, 2)


def outside(b):
    """Furthest any vertex or edge midpoint sits outside the signed-off drop outline, mm (hull of r20 and r9, 24 apart)."""
    k = 11 / 24
    n = math.sqrt(1 - k * k)

    def sdf(p):
        x, y = p.x * 10, abs(p.y * 10)
        t = max(0.0, min(1.0, (x * n - y * k) / (24 * n)))
        # distance to the straight side, else to the nearer circle
        if t <= 0:
            return math.hypot(x, y) - 20
        if t >= 1:
            return math.hypot(x - 24, y) - 9
        return x * k + y * n - 20
    pts = [v.geometry for v in b.vertices] + [e.pointOnEdge for e in b.edges]
    return round(max(sdf(p) for p in pts), 3)


names = list(B)
out = {"overlaps": {}, "gaps": {}, "motion": {}}
for i, a in enumerate(names):
    for b in names[i + 1:]:
        v = overlap(B[a], B[b])
        if v[0]:
            out["overlaps"][f"{a} x {b}"] = v
for a, b in (("front_shell", "module"), ("front_shell", "led"), ("front_shell", "sensor"), ("front_shell", "pcb"),
             ("back_cap", "pcb"), ("back_cap", "holder"), ("back_cap", "cell"), ("back_cap", "header"),
             ("back_cap", "reset"), ("back_cap", "sensor"), ("front_shell", "back_cap"), ("back_cap", "wall_disc"),
             ("membrane", "sensor"), ("membrane", "pcb"), ("membrane", "front_shell")):
    out["gaps"][f"{a} - {b}"] = gap(B[a], B[b])
# side play: shift the board 0.4 mm each way; it must stay clear of both shells
out["motion"]["board shifted 0.4 mm (must be 0)"] = {
    s: max(overlap(moved(B["pcb"], dx=0.4 * x, dy=0.4 * y), B[s])[0] for x, y in ((1, 0), (-1, 0), (0, 1), (0, -1)))
    for s in ("front_shell", "back_cap")}
# cell leaves sideways, towards -y, with the back cap and disc off
for tag, obs in (("cell out", ("front_shell", "pcb", "header", "reset")),):
    out["motion"][tag] = {o: max(overlap(moved(B["cell"], dy=-s), B[o]) for s in range(0, 34, 3)) for o in obs}
# bayonet: 45 deg off, push on 4 mm, then turn home; and the locked disc must not pull straight off
D = B["wall_disc"]
out["motion"]["disc lifts on, 60 deg off"] = max(overlap(moved(D, dz=-z / 2, rot=60), B["back_cap"]) for z in range(0, 9))
out["motion"]["disc turns -"] = [overlap(moved(D, rot=-a), B["back_cap"])[0] for a in range(0, 61, 5)]
out["motion"]["disc turns +"] = [overlap(moved(D, rot=a), B["back_cap"])[0] for a in range(0, 61, 5)]
out["motion"]["disc pulled 0.6 mm while locked (must be > 0)"] = overlap(moved(D, dz=-0.6), B["back_cap"])[0]
# cap comes straight off, or tilts out on the hook
def tilted(b, deg, dx, dz):
    c = T.copy(b)
    m = adsk.core.Matrix3D.create()
    m.setToRotation(math.radians(deg), adsk.core.Vector3D.create(0, 1, 0), adsk.core.Point3D.create(-1.75, 0, 0.85))
    m2 = adsk.core.Matrix3D.create()
    m2.translation = adsk.core.Vector3D.create(dx / 10, 0, dz / 10)
    m.transformBy(m2)
    T.transform(c, m)
    return c


out["motion"]["cap tilts out: deg, least overlap mm3, dx, dz, sensor end z shift"] = [
    (d, *min((overlap(tilted(B["back_cap"], d, dx / 5, -dz / 5), B["front_shell"])[0], dx / 5, -dz / 5)
             for dx in range(0, 6) for dz in range(0, 4)),
     round((tilted(B["back_cap"], d, 0, 0).boundingBox.minPoint.z - B["back_cap"].boundingBox.minPoint.z) * 10, 1))
    for d in range(0, 15, 2)]
out["motion"]["cap pulled 1.5 mm straight back"] = overlap(moved(B["back_cap"], dz=-1.5), B["front_shell"])
out["groups"] = {n: [round(B[n].boundingBox.minPoint.z * 10, 2), round(B[n].boundingBox.maxPoint.z * 10, 2)] for n in names}
out["sticks out of the outline (must be <= 0)"] = {n: outside(B[n]) for n in ("front_shell", "back_cap", "wall_disc")}
out["lumps"] = {n: B[n].lumps.count for n in names}
out["timeline"] = [(design.timeline.item(i).name, design.timeline.item(i).isGroup, design.timeline.item(i).healthState)
                   for i in range(design.timeline.count) if design.timeline.item(i).healthState != 0]
result = out
