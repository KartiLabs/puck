"""Join the board BOM (from the schematic) with other-parts.csv into one shopping list.

    python3 bom/make_bom.py        # after hardware/tools/export_fab.py
No prices or shop part numbers here: this repo is public.
"""
import csv
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
UNITS = 5
head, other = None, []
with (HERE / "other-parts.csv").open(encoding="utf-8") as f:
    r = csv.DictReader(f)
    head = r.fieldnames
    other = list(r)

STATUS = {   # what was checked by web search on 2026-12-22, from docs/architecture/paper-checks.md
    "U1": ("Hold: range test. Stock is thin", "One seller about two weeks out, others had none"),
    "U2": ("Listed in stock", "Hot air only. Keep dry until use"),
    "Y1": ("Listed in stock", ""), "Q1": ("Listed in stock", ""),
    "L2": ("In production", ""), "L3": ("In production", ""), "C8": ("In production", ""),
    "C1": ("In production, stock not checked", ""), "C2": ("In production", ""), "C4,C7": ("In production", ""),
    "C5,C6": ("Listed in stock", ""),
    "J1": ("Stock not checked", "Measure it before soldering: over 4.9 mm from feet to pin tips, stop"),
    "SW1": ("Stock not checked", ""), "BT1": ("Stock not checked", ""), "D1": ("Stock not checked", ""), "D2": ("Stock not checked", ""),
}
NAME = {"C": "Capacitor", "R": "Resistor", "JR": "Resistor (current-measuring link)", "L": "Inductor", "D": "LED", "Y": "Crystal",
        "Q": "P-channel MOSFET", "J": "Debug header", "SW": "Reset switch", "BT": "Coin-cell clip", "U1": "BLE module", "U2": "Temperature and humidity sensor"}
SIZE = {"0603": "0603", "0805": "0805", "1206": "1206", "3215": "3.2 x 1.5 mm", "SOT-23": "SOT-23"}
board = []
with (HERE.parent / "hardware/assembly/puck-rev-a-board-bom.csv").open(encoding="utf-8") as f:
    for r in csv.DictReader(f):
        ref, q = r["Designator"], int(r["Qty"])
        kind = re.match(r"[A-Z]+", ref).group()
        need = q * UNITS
        spare = max(5, need) if kind in ("C", "R", "L", "D", "JR") else 1 if ref == "U1" else 2
        size = next((v for k, v in SIZE.items() if k in r["Footprint"]), "")
        st, note = STATUS.get(ref, ("Common part, stock not checked", ""))
        value = {"BT1": "for CR2032", "SW1": "", "J1": "2 x 5, 1.27 mm"}.get(ref, r["Value"])
        rating = "" if ref == "BT1" else r["Rating"]
        board.append(dict(zip(head, ("On the board", ref, ", ".join(x for x in (NAME.get(ref, NAME.get(kind)), value, rating, size) if x),
                                     q, need + spare, r["Manufacturer"], r["MPN"], st, note))))
rows = board + other
assert all(r["Ref"] in {b["Ref"] for b in board} for r in [{"Ref": k} for k in STATUS]), "STATUS names a part that is not on the board"
with (HERE / "puck-rev-a-bom.csv").open("w", encoding="utf-8-sig", newline="") as f:      # the signature makes Excel read µ correctly
    w = csv.DictWriter(f, head)
    w.writeheader()
    w.writerows(rows)

md = ["# Puck rev A: everything to buy or make", "",
      f"*Made by `make_bom.py`; don't edit by hand. Quantities are for {UNITS} Pucks with spares. As a spreadsheet: [puck-rev-a-bom.csv](puck-rev-a-bom.csv).*", "",
      "Part status comes from web searches on 2026-12-22, not live quotes. No prices: this repo is public."]
group = None
for r in rows:
    if r["Group"] != group:
        group = r["Group"]
        md += ["", f"## {group}", "", "| Ref | What | Per Puck | Buy | Maker | Part number | Status | Notes |", "|---|---|---|---|---|---|---|---|"]
    pn = r["Part number"]
    pn = f"[{Path(pn).name}](../{pn})" if "/" in pn else pn
    md.append("| " + " | ".join(str(v) for v in (r["Ref"], r["Description"], r["Qty per Puck"], r["Buy for 5"], r["Maker"], pn, r["Status"], r["Notes"])) + " |")
(HERE / "README.md").write_text("\n".join(md) + "\n", encoding="utf-8")
print(len(board), "board lines,", len(other), "others;", sum(int(r["Qty per Puck"]) for r in board), "parts a board")
