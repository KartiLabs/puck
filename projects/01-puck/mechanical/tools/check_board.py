"""Check the real KiCad board (STEP, rails off) inside the active Puck enclosure. Set BOARD_STEP first.

Export it with: gen_floorplan.py --no-rails fit.kicad_pcb, then
kicad-cli pcb export step --user-origin 100x100mm --subst-models -o fit.step fit.kicad_pcb
Run after build_enclosure.py and check_enclosure.py (it uses their helpers). Removes the import when done.
"""
n0 = root.occurrences.count
app.importManager.importToTarget(app.importManager.createSTEPImportOptions(BOARD_STEP), root)
new = [root.occurrences.item(i) for i in range(n0, root.occurrences.count)]
parts = []


def walk(o, path):
    for b in o.bRepBodies:
        parts.append((path + "/" + o.name + "/" + b.name, b))
    for c in o.childOccurrences:
        walk(c, path + "/" + o.name)


for o in new:
    walk(o, "")
hits, tight = {}, {}
for name, b in parts:
    c = moved(b, dz=6.34)                      # KiCad puts the back of the board at z = 0
    for shell in ("front_shell", "back_cap", "membrane"):
        v = overlap(c, B[shell])
        if v[0]:
            hits[f"{name} x {shell}"] = v
    if "3034" not in name:
        v = max((overlap(moved(B["cell"], dy=-s), c) for s in range(0, 34, 3)), key=lambda q: q[0])
        if v[0] > 0.01:
            hits[f"{name} x cell sliding out"] = v
    q = c.boundingBox
    tight[name] = [round(v * 10, 2) for v in (*q.minPoint.asArray(), *q.maxPoint.asArray())]
result = {"bodies": len(parts), "hits": hits, "boxes": tight}
for o in new:
    o.deleteMe()
