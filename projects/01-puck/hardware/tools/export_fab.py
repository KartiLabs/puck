"""Write Puck's fab and assembly package from the board and schematic, then check it.

    python3 tools/export_fab.py            # from hardware/, KiCad closed or saved. Standard library only.

Stops if DRC or ERC is not clean. Output: fab/ (for the board maker), assembly/ (for the bench).
"""
import csv
import json
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

CLI = "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"
KIPY = "/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3"
HW = Path(__file__).resolve().parent.parent
PCB, SCH = HW / "puck.kicad_pcb", HW / "puck.kicad_sch"
FAB, ASM = HW / "fab", HW / "assembly"
LAYERS = "F.Cu,B.Cu,F.Mask,B.Mask,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,Edge.Cuts"
STEM = "puck-rev-a"


def cli(*a):
    p = subprocess.run([CLI, *map(str, a)], capture_output=True, text=True)
    if p.returncode:
        sys.exit(f"kicad-cli {' '.join(map(str, a))}\n{p.stderr[-800:]}")


tmp = Path(tempfile.mkdtemp())
cli("pcb", "drc", "--schematic-parity", "--severity-all", "--format", "json", "-o", tmp / "drc.json", PCB)
cli("sch", "erc", "--severity-all", "--format", "json", "-o", tmp / "erc.json", SCH)
drc, erc = (json.loads((tmp / f).read_text()) for f in ("drc.json", "erc.json"))
bad = [len(drc["violations"]), len(drc["unconnected_items"]), len(drc["schematic_parity"]), sum(len(s["violations"]) for s in erc["sheets"])]
print("DRC, unrouted, parity, ERC:", bad)
if any(bad):
    sys.exit("not clean: nothing exported")

for d in (FAB, ASM):
    shutil.rmtree(d, ignore_errors=True)
G = FAB / "gerbers"
G.mkdir(parents=True)
ASM.mkdir()
cli("pcb", "export", "gerbers", "-l", LAYERS, "--subtract-soldermask", "-o", f"{G}/", PCB)
cli("pcb", "export", "drill", "--excellon-separate-th", "-o", f"{G}/", PCB)
cli("pcb", "export", "drill", "--excellon-separate-th", "--generate-map", "--map-format", "pdf", "-o", f"{tmp}/", PCB)
for t in ("PTH", "NPTH"):
    shutil.copy(tmp / f"puck-{t}-drl_map.pdf", FAB / f"{STEM}-{t}-drill-map.pdf")
cli("pcb", "export", "ipcd356", "-o", FAB / f"{STEM}-netlist.ipc", PCB)
cli("pcb", "export", "pos", "--format", "csv", "--units", "mm", "-o", ASM / f"{STEM}-positions.csv", PCB)
cli("pcb", "export", "step", "--user-origin", "100x100mm", "--subst-models", "-f", "-o", ASM / f"{STEM}-board.step", PCB)
cli("sch", "export", "bom", "--fields", "Reference,QUANTITY,Value,Rating,Footprint,Manufacturer,MPN",
    "--labels", "Designator,Qty,Value,Rating,Footprint,Manufacturer,MPN", "--group-by", "Value,Footprint,MPN",
    "--sort-field", "Reference", "--exclude-dnp", "-o", ASM / f"{STEM}-board-bom.csv", SCH)
p = subprocess.run([KIPY, HW / "tools/draw_assembly.py", PCB, ASM / f"{STEM}-board-bom.csv", ASM / f"{STEM}-assembly-drawing.pdf"], capture_output=True, text=True)
if p.returncode:
    sys.exit(p.stderr[-1500:])
with zipfile.ZipFile(FAB / f"{STEM}-gerbers.zip", "w", zipfile.ZIP_DEFLATED) as z:
    for f in sorted(G.iterdir()):
        z.writestr(zipfile.ZipInfo(f.name, (2026, 1, 1, 0, 0, 0)), f.read_bytes(), zipfile.ZIP_DEFLATED)

# ---- checks on what was written, against the board file
fails = []


def check(name, ok, note=""):
    print("ok  " if ok else "FAIL", name, note)
    if not ok:
        fails.append(name)


board = PCB.read_text()
PLOTS = [f for f in G.glob("*.g*") if f.suffix != ".gbrjob"]
funcs = {}
for f in PLOTS:
    m = re.search(r"TF\.FileFunction,([^*]+)\*", f.read_text())
    funcs[f.name] = m.group(1) if m else None
want = {"Copper,L1,Top", "Copper,L2,Bot", "Soldermask,Top", "Soldermask,Bot", "Paste,Top", "Paste,Bot", "Legend,Top", "Legend,Bot", "Profile,NP"}
check("nine layers, one of each", sorted(funcs.values()) == sorted(want), str(len(funcs)))

copper = {s: next(f for f in PLOTS if f"Copper,L{s}," in f.read_text()[:2000]).read_text() for s in (1, 2)}
nets = set(re.findall(r"%TO\.N,([^*,]+)\*%", "".join(copper.values())))
pads = set(re.findall(r"%TO\.P,([^,*]+),([^,*]+)", "".join(copper.values())))
refs = {r for r, _ in pads}
rows = list(csv.DictReader((ASM / f"{STEM}-board-bom.csv").open()))
bom = {r.strip() for row in rows for r in row["Designator"].split(",")}
pos = {r["Ref"]: r for r in csv.DictReader((ASM / f"{STEM}-positions.csv").open())}
check("every BOM part has copper pads", bom <= refs, f"{len(bom)} parts, {len(pads)} pads, {len(nets)} nets")
check("BOM and position file list the same parts", bom == set(pos), str(sorted(bom ^ set(pos))))
check("every BOM line has a maker and part number", all(r["Manufacturer"] and r["MPN"] for r in rows), f"{len(rows)} lines")
check("test points in copper, not in the BOM", {f"TP{i}" for i in range(1, 9)} <= refs - bom)

vias = len(re.findall(r"^\t\(via\b", board, re.M))
holes = {}
for t in ("PTH", "NPTH"):
    txt = (G / f"puck-{t}.drl").read_text()
    tools = dict(re.findall(r"^T(\d+)C([\d.]+)", txt, re.M))
    cur = None
    for line in txt.splitlines():
        if m := re.fullmatch(r"T(\d+)", line):
            cur = m.group(1)
        elif line.startswith("X"):
            holes.setdefault(t, {}).setdefault(float(tools[cur]), 0)
            holes[t][float(tools[cur])] += 1
check("plated holes = vias on the board", sum(holes["PTH"].values()) == vias, f"{holes['PTH']} against {vias}")
check("unplated holes: 11 breakaway at 0.5 mm, 2 for the switch pegs at 0.75", holes["NPTH"] == {0.5: 11, 0.75: 2}, str(holes["NPTH"]))

check("no draft wording in any file", not any(re.search(r"not routed|floorplan|draft", f.read_text(), re.I) for f in G.iterdir()))
prof = next(f for f in PLOTS if "Profile" in f.read_text()[:2000]).read_text()
xy = [(int(a) / 1e6, int(b) / 1e6) for a, b in re.findall(r"^X(-?\d+)Y(-?\d+)", prof, re.M)]
x, y = zip(*xy)
print(f"     outline runs x {min(x):.2f} to {max(x):.2f}, y {min(y):.2f} to {max(y):.2f} (line ends; arcs reach further)")
inside = all(min(x) - 5 < float(p["PosX"]) < max(x) + 5 and min(y) - 5 < float(p["PosY"]) < max(y) + 5 for p in pos.values())
check("positions share the Gerber origin", inside)
with zipfile.ZipFile(FAB / f"{STEM}-gerbers.zip") as z:
    check("zip holds every Gerber and drill file", sorted(z.namelist()) == sorted(f.name for f in G.iterdir()), f"{len(z.namelist())} files")
sys.exit(f"{len(fails)} failed" if fails else 0)
