"""Colour, render and export the active Puck enclosure. Run after build_enclosure.py; set OUT first."""
import os
import adsk.core
import adsk.fusion

design = adsk.fusion.Design.cast(app.activeProduct)
root = design.rootComponent
os.makedirs(OUT + "img", exist_ok=True)


def find(name):
    for lib in app.materialLibraries:
        try:                        # some libraries raise instead of returning None
            a = lib.appearances.itemByName(name)
        except RuntimeError:
            continue
        if a:
            return a
    raise RuntimeError(f"appearance not found: {name}")


base = find("Plastic - Matte (White)")
look = {}
for n, v in {"mist": (242, 238, 230), "pcb": (47, 90, 58), "metal": (190, 190, 185), "dark": (40, 42, 46), "ember": (194, 96, 44), "white": (205, 222, 235)}.items():
    look[n] = design.appearances.addByCopy(base, "puck_" + n)
    for p in look[n].appearanceProperties:
        if p.objectType.endswith("ColorProperty") and p.name == "Color":
            p.value = adsk.core.Color.create(*v, 255)
use = {"front_shell": "mist", "back_cap": "mist", "wall_disc": "mist", "pcb": "pcb", "sensor": "dark", "led": "ember", "header": "dark", "reset": "dark", "membrane": "white"}
for o in root.allOccurrences:
    for b in o.bRepBodies:
        b.appearance = look[use.get(b.name, "metal")]
occ = {o.component.name: o for o in root.occurrences}
grid = ui.commandDefinitions.itemById("ViewLayoutGridCommand").controlDefinition.listItems.item(0)
was = grid.isSelected
grid.isSelected = False
vp = app.activeViewport
for name, eye, vis in (("front", (-60, -90, 200), set(occ)), ("back", (-60, -90, -200), set(occ)),
                       ("open", (-40, -60, -200), {"front_shell", "pcb", "holder", "membrane"}),
                       ("vents", (-40, -60, -200), {"front_shell", "membrane"}), ("cap", (-60, -90, 200), {"back_cap"})):
    for k, o in occ.items():
        o.isLightBulbOn = k in vis
    c = vp.camera
    c.isSmoothTransition = False
    c.target = adsk.core.Point3D.create(0.65, 0, 0.35)
    c.eye = adsk.core.Point3D.create(0.65 + eye[0] / 10, eye[1] / 10, 0.35 + eye[2] / 10)
    c.upVector = adsk.core.Vector3D.create(0, 1, 0)
    c.viewExtents = 4.9
    vp.camera = c
    vp.refresh()
    adsk.doEvents()
    vp.saveAsImageFile(f"{OUT}img/{name}.png", 1100, 800)
for o in occ.values():
    o.isLightBulbOn = True
grid.isSelected = was
em = design.exportManager
result = [em.execute(em.createSTEPExportOptions(OUT + "puck-enclosure-concept.step", root)),
          em.execute(em.createFusionArchiveExportOptions(OUT + "puck-enclosure-concept.f3d", root))]
result += [em.execute(em.createC3MFExportOptions(occ[n], f"{OUT}{n}.3mf")) for n in ("front_shell", "back_cap", "wall_disc")]
