#!/usr/bin/env python3
"""Generate Puck's schematic (hardware/puck.kicad_sch) from the composition below.

The composition is the reviewable source: every block, part, wire and label is listed here with its
coordinates, and the generator only renders it. Hand edits to the .kicad_sch are lost on the next run,
so change this file instead (karti-schematic: "formatting lives in a table").

    python3 tools/gen_schematic.py          # from projects/01-puck/hardware

Coordinates are in mm, y down, on the 1.27 mm grid. Output is byte-reproducible: uuids derive from the
project and a counter, and the title block carries no date.
"""
from __future__ import annotations

import math
import os
import re
import sys
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent          # projects/01-puck/hardware
PROJECT = "puck"
# Keeps the repo's old name on purpose: changing it would change every ID in the schematic.
NS = uuid.uuid5(uuid.NAMESPACE_URL, "kartilabs/scott-training/puck/schematic")
_n = 0


def uid() -> str:
    global _n
    _n += 1
    return str(uuid.uuid5(NS, str(_n)))


ROOT = str(uuid.uuid5(NS, "root"))


def kicad_share() -> Path:
    tried = []
    for env in ("KICAD10_SYMBOL_DIR", "KICAD9_SYMBOL_DIR", "KICAD_SYMBOL_DIR"):
        if os.environ.get(env):
            p = Path(os.environ[env])
            tried.append(str(p))
            if (p / "Device.kicad_sym").exists():
                return p
    for p in ("/Applications/KiCad/KiCad.app/Contents/SharedSupport/symbols",
              "/usr/share/kicad/symbols", "/usr/local/share/kicad/symbols",
              "C:/Program Files/KiCad/10.0/share/kicad/symbols"):
        tried.append(p)
        if Path(p, "Device.kicad_sym").exists():
            return Path(p)
    sys.exit("KiCad symbol libraries not found; tried: " + ", ".join(tried))


# ---------------------------------------------------------------- library symbols
def _block(text: str, start: int) -> str:
    depth = 0
    i = start
    in_str = False
    while i < len(text):
        c = text[i]
        if in_str:
            if c == "\\":
                i += 1
            elif c == '"':
                in_str = False
        elif c == '"':
            in_str = True
        elif c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
            if depth == 0:
                return text[start:i + 1]
        i += 1
    raise ValueError("unbalanced")


_libcache: dict[str, str] = {}
# Project symbols, listed in hardware/sym-lib-table as well so KiCad finds them.
PROJECT_LIBS = {"Puck": Path(__file__).resolve().parent.parent / "puck.kicad_sym"}


def lib_symbol(lib_id: str) -> str:
    """The library symbol as text, renamed to lib_id and with any `extends` flattened."""
    lib, name = lib_id.split(":")
    if lib not in _libcache:
        src = PROJECT_LIBS.get(lib) or kicad_share() / f"{lib}.kicad_sym"
        _libcache[lib] = src.read_text()
    text = _libcache[lib]
    m = re.search(r'\n\t\(symbol "%s"\n' % re.escape(name), text)
    if not m:
        sys.exit(f"{lib_id} not in library")
    body = _block(text, m.start() + 2)
    ext = re.search(r'\(extends "([^"]+)"\)', body)
    if ext:
        parent = lib_symbol(f"{lib}:{ext.group(1)}")
        units = re.findall(r'\n\t\t\(symbol "%s_\d+_\d+"' % re.escape(ext.group(1)), parent)
        unit_text = "".join(_block(parent, parent.index(u) + 3) + "\n" for u in units)
        unit_text = unit_text.replace(f'(symbol "{ext.group(1)}_', f'(symbol "{name}_')
        flags = "".join("\n\t\t" + _block(parent, m.start() + 3) for m in
                        re.finditer(r"\n\t\t\((?:pin_names|pin_numbers|exclude_from_sim|in_bom|on_board)\b", parent))
        props = "".join("\n\t\t" + _block(body, body.index(p)) for p in re.findall(r'\(property "[^"]+"', body))
        body = f'(symbol "{name}"{flags}{props}\n\t\t{unit_text}\t)'
    return body.replace(f'(symbol "{name}"', f'(symbol "{lib_id}"', 1)


def lib_pins(lib_id: str) -> dict[str, tuple[float, float, str]]:
    """pin number -> (x, y, electrical type) in library coordinates (y up)."""
    body = lib_symbol(lib_id)
    pins = {}
    for m in re.finditer(r'\(pin (\w+) \w+\s*\(at ([-\d.]+) ([-\d.]+)[^)]*\).*?\(number "([^"]*)"', body, re.S):
        pins.setdefault(m.group(4), (float(m.group(2)), float(m.group(3)), m.group(1)))
    return pins


def place(px, py, X, Y, A):
    a = math.radians(A)
    rx, ry = px * math.cos(a) - py * math.sin(a), px * math.sin(a) + py * math.cos(a)
    return (round(X + rx, 2), round(Y - ry, 2))


# ---------------------------------------------------------------- parts list: maker and part number, hidden on the sheet
# Why each one: docs/architecture/paper-checks.md. No distributor numbers or prices (public repo).
MPN = {
    "U1": ("Raytac", "MDBT42Q-512KV2"), "U2": ("Sensirion", "SHT45-AD1F-R2"), "Q1": ("Diodes Inc.", "DMG2301L-7"),
    "Y1": ("Seiko Instruments", "SC32S-9PF20PPM"), "BT1": ("Keystone", "3034"), "J1": ("Harwin", "M50-3600542"),
    "SW1": ("Panasonic", "EVQPUL02K"), "D1": ("Vishay", "TLMO1000-GS15"), "D2": ("Vishay", "TLMS1000-GS15"),
    "C1": ("Murata", "GRM31CR61A476KE15L"), "C2": ("Murata", "GRM21BR61C106KE15L"),
    **dict.fromkeys(("C4", "C7"), ("Murata", "GCM188R71H104KA57D")),
    "C8": ("Murata", "GRM188R61C105KA12D"), "L2": ("Murata", "LQM18DN100M70L"), "L3": ("Murata", "LQG18HN15NJ00D"),
    **dict.fromkeys(("C5", "C6"), ("KEMET", "C0603C120J5GACTU")),
    **dict.fromkeys(("R1", "R2"), ("Yageo", "RC0603FR-0710KL")),
    **dict.fromkeys(("R3", "R4"), ("Yageo", "RC0603FR-071KL")), "JR1": ("Yageo", "RC0603JR-070RL"),
}


# ---------------------------------------------------------------- sheet model
class Sheet:
    def __init__(self):
        self.syms, self.wires, self.labels, self.ncs, self.texts, self.rects = [], [], [], [], [], []
        self.pin_at: dict[str, tuple[float, float]] = {}
        self.pwr = 0
        self.used_libs: list[str] = []

    def sym(self, ref, lib_id, x, y, rot=0, value="", fp="", fields=(), fpos=None, just="left",
            hide_value=False, rating=None, mirror=None, datasheet="~"):
        """fpos: (x, y) of the first visible field; the rest stack 2.54 mm below it."""
        if lib_id not in self.used_libs:
            self.used_libs.append(lib_id)
        pins = lib_pins(lib_id)
        for num, (px, py, _) in pins.items():
            self.pin_at[f"{ref}.{num}"] = place(px, py, x, y, rot)
        self.syms.append(dict(ref=ref, lib=lib_id, x=x, y=y, rot=rot, value=value, fp=fp, fpos=fpos,
                              just=just, hide_value=hide_value, rating=rating, pins=list(pins),
                              fields=list(fields), datasheet=datasheet, power=False))
        return self

    def power(self, lib_id, x, y, value=None, rot=0, flag=False):
        self.pwr += 1
        ref = f"#{'FLG' if flag else 'PWR'}{self.pwr:02d}"
        if lib_id not in self.used_libs:
            self.used_libs.append(lib_id)
        name = value or lib_id.split(":")[1]
        self.syms.append(dict(ref=ref, lib=lib_id, x=x, y=y, rot=rot, value=name, fp="", fpos=None,
                              just="left", hide_value=flag, rating=None, pins=list(lib_pins(lib_id)),
                              fields=[], datasheet="", power=True))

    def wire(self, *pts):
        for a, b in zip(pts, pts[1:]):
            assert a[0] == b[0] or a[1] == b[1], f"diagonal wire {a}->{b}"
            self.wires.append((a, b))

    def P(self, pin):
        return self.pin_at[pin]

    def label(self, name, x, y, side="right"):
        self.labels.append((name, x, y, side))

    def nc(self, pin):
        self.ncs.append(self.P(pin))

    def text(self, s, x, y, size=1.27, bold=False):
        self.texts.append((s, x, y, size, bold))

    def block(self, title, x0, y0, x1, y1):
        self.rects.append((x0, y0, x1, y1))
        tw = 1.5 * 0.95 * len(title) + 4
        self.rects.append((x0, y0, x0 + tw, y0 + 5.08))
        self.text(title, x0 + 1.5, y0 + 3.4, size=1.5, bold=True)


# ---------------------------------------------------------------- the circuit
def compose() -> Sheet:
    s = Sheet()
    R0603, C0603, C0805, C1206 = ("Resistor_SMD:R_0603_1608Metric", "Capacitor_SMD:C_0603_1608Metric",
                                  "Capacitor_SMD:C_0805_2012Metric", "Capacitor_SMD:C_1206_3216Metric")
    TP = "TestPoint:TestPoint_Pad_D1.5mm"

    # ---- B1 COIN CELL + REVERSE PROTECTION
    s.block("COIN CELL + REVERSE PROTECTION", 14, 16, 92, 74)
    # BT1 is the part soldered to the board: the retainer. Its - contact is a bare pad under the cell.
    s.sym("BT1", "Puck:CoinCell_Holder", 25.4, 50.8, value="Keystone 3034",
          fp="Battery:BatteryHolder_Keystone_3034_1x20mm", fpos=(29.21, 52.07), rating="fits CR2032")
    s.sym("Q1", "Transistor_FET:DMG2301L", 45.72, 40.64, rot=90, value="DMG2301L",
          fp="Package_TO_SOT_SMD:SOT-23", fpos=(48.26, 46.99), rating="20V P-ch")
    s.wire(s.P("BT1.1"), (25.4, 38.1), s.P("Q1.3"))
    s.wire(s.P("Q1.2"), (63.5, 38.1), (71.12, 38.1), (81.28, 38.1))
    s.wire((63.5, 38.1), (63.5, 33.02))
    s.power("power:+BATT", 63.5, 33.02)
    s.power("power:PWR_FLAG", 71.12, 38.1, flag=True)
    s.sym("TP1", "Connector:TestPoint", 81.28, 38.1, value="+BATT", fp=TP, fpos=(83.82, 34.29))
    s.wire(s.P("Q1.1"), (45.72, 48.26))
    s.power("power:GND", 45.72, 48.26)
    s.wire(s.P("BT1.2"), (25.4, 58.42))
    s.power("power:GND", 25.4, 58.42)
    s.power("power:PWR_FLAG", 58.42, 55.88, flag=True)
    s.wire((58.42, 55.88), (58.42, 58.42))
    s.power("power:GND", 58.42, 58.42)

    # ---- B2 VDD RAIL
    s.block("VDD RAIL + BULK", 14, 80, 92, 132)
    s.power("power:+BATT", 22.86, 93.98)
    s.sym("JR1", "Device:R", 35.56, 93.98, rot=90, value="0R", fp=R0603, fpos=(32.39, 88.9))
    s.wire((22.86, 93.98), s.P("JR1.1"))
    s.wire(s.P("JR1.2"), (43.18, 93.98), (60.96, 93.98), (71.12, 93.98), (81.28, 93.98), (86.36, 93.98))
    s.sym("C1", "Device:C", 43.18, 101.6, value="47µF", fp=C1206, fpos=(45.72, 100.33), rating="10V X5R")
    s.sym("C2", "Device:C", 60.96, 101.6, value="10µF", fp=C0805, fpos=(63.5, 100.33), rating="16V X5R")
    for c in ("C1", "C2"):
        x = s.P(c + ".1")[0]
        s.wire((x, 93.98), s.P(c + ".1"))
        s.wire(s.P(c + ".2"), (x, 107.95))
        s.power("power:GND", x, 107.95)
    s.sym("TP2", "Connector:TestPoint", 71.12, 93.98, value="VDD", fp=TP, fpos=(72.39, 87.63))
    s.wire((81.28, 93.98), (81.28, 88.9))
    s.power("power:VDD", 81.28, 88.9)
    s.power("power:PWR_FLAG", 86.36, 93.98, flag=True)
    s.sym("TP3", "Connector:TestPoint", 81.28, 119.38, value="GND", fp=TP, fpos=(83.82, 115.57))
    s.wire((81.28, 119.38), (81.28, 121.92))
    s.power("power:GND", 81.28, 121.92)

    # ---- B3 SWD DEBUG
    s.block("SWD DEBUG (nRF52840 DK DEBUG OUT)", 14, 138, 92, 196)
    s.sym("J1", "Connector:Conn_ARM_JTAG_SWD_10", 35.56, 170.18, value="SWD 2x5 1.27",
          fp="Connector_PinHeader_1.27mm:PinHeader_2x05_P1.27mm_Vertical_SMD", fpos=(17.78, 147.32))
    s.wire(s.P("J1.1"), (35.56, 152.4))
    s.power("power:VDD", 35.56, 152.4)
    s.wire(s.P("J1.9"), s.P("J1.3"), (35.56, 187.96))
    s.power("power:GND", 35.56, 187.96)
    x = s.P("J1.2")[0]
    for pin, name, ty in (("J1.10", "nRESET", 160.02), ("J1.4", "SWDCLK", 165.1),
                          ("J1.2", "SWDIO", 170.18), ("J1.6", "SWO", 175.26)):
        py = s.P(pin)[1]
        if py == ty:
            s.wire(s.P(pin), (60.96, ty))
        else:
            s.wire(s.P(pin), (x + 2.54, py), (x + 2.54, ty), (60.96, ty))
        s.label(name, 60.96, ty)
    s.nc("J1.8")
    for ref, name, y in (("TP7", "UART_TX", 182.88), ("TP8", "UART_RX", 190.5)):
        s.wire((63.5, y), (78.74, y))
        s.label(name, 63.5, y, side="left")
        s.sym(ref, "Connector:TestPoint", 78.74, y, value=name, fp=TP, fpos=(81.28, y - 5.08))

    # ---- B4 BLE MODULE
    s.block("BLE MODULE", 96, 16, 174, 150)
    UX, UY = 134.62, 93.98
    s.sym("U1", "Puck:MDBT42Q-512KV2_EdgePads", UX, UY, value="MDBT42Q-512KV2", fp="Puck:Raytac_MDBT42Q_EdgePads",
          fpos=(137.16, 140.97), rating="nRF52832, 512 KB")
    # supply, decoupled at the pin
    vdd = s.P("U1.11")
    s.wire(vdd, (vdd[0], 33.02), (149.86, 33.02))
    s.wire((vdd[0], 33.02), (vdd[0], 30.48))
    s.power("power:VDD", vdd[0], 30.48)
    s.sym("C4", "Device:C", 149.86, 36.83, value="100nF", fp=C0603, fpos=(152.4, 35.56), rating="50V X7R")
    s.wire(s.P("C4.2"), (149.86, 43.18))
    s.power("power:GND", 149.86, 43.18)
    # DC-DC parts from Raytac's reference circuit: DCC -> 10 uH -> 15 nH -> DEC4
    dcc, dec4 = s.P("U1.10"), s.P("U1.9")
    for ref, x, val, rating in (("L2", 125.73, "10µH", "100 mA"), ("L3", 113.03, "15nH", "RF")):
        s.sym(ref, "Device:L", x, 43.18, rot=90, value=val, fp="Inductor_SMD:L_0603_1608Metric", fpos=(x - 2.54, 34.29), rating=rating)
    s.wire(dcc, (dcc[0], 43.18), s.P("L2.2"))
    s.wire(s.P("L2.1"), s.P("L3.2"))
    s.wire(s.P("L3.1"), (101.6, 43.18), (101.6, 48.26))
    s.sym("C8", "Device:C", 101.6, 52.07, value="1µF", fp=C0603, fpos=(104.14, 50.8), rating="16V X5R")
    s.wire(dec4, (dec4[0], 48.26), (101.6, 48.26))
    s.wire(s.P("C8.2"), (101.6, 58.42))
    s.power("power:GND", 101.6, 58.42)
    gnd = s.P("U1.1")
    s.wire(gnd, (gnd[0], gnd[1] + 2.54))
    s.power("power:GND", gnd[0], gnd[1] + 2.54)
    left = {"13": "XL1", "14": "XL2", "35": "nRESET", "36": "SWDCLK", "37": "SWDIO"}
    right = {"20": "LED_FAULT", "21": "LED_TX", "25": "SCL", "26": "SDA", "32": "SWO", "30": "UART_RX", "31": "UART_TX"}
    for pins, x, side in ((left, 106.68, "left"), (right, 162.56, "right")):
        for pin, name in pins.items():
            p = s.P(f"U1.{pin}")
            s.wire(p, (x, p[1]))
            s.label(name, x, p[1], side=side)
    # inner pins 40 and 41 are left off the project symbol and footprint: see puck.pretty
    used = {"1", "12", "24", "39", "9", "10", "11", *left, *right}
    for num in lib_pins("Puck:MDBT42Q-512KV2_EdgePads"):
        if num not in used:
            s.nc(f"U1.{num}")

    # ---- B5 32.768 kHz CRYSTAL
    s.block("32.768 kHz CRYSTAL", 96, 156, 174, 196)
    s.sym("Y1", "Device:Crystal", 134.62, 172.72, value="32.768kHz", fp="Crystal:Crystal_SMD_3215-2Pin_3.2x1.5mm",
          fpos=(130.81, 163.83), rating="CL 9 pF")
    s.wire((106.68, 172.72), (127.0, 172.72), s.P("Y1.1"))
    s.wire(s.P("Y1.2"), (142.24, 172.72), (162.56, 172.72))
    s.label("XL1", 106.68, 172.72, side="left")
    s.label("XL2", 162.56, 172.72)
    for ref, x in (("C5", 127.0), ("C6", 142.24)):
        s.sym(ref, "Device:C", x, 179.07, value="12pF", fp=C0603, fpos=(x + 2.54, 177.8), rating="50V C0G")
        s.wire((x, 172.72), s.P(ref + ".1"))
        s.wire(s.P(ref + ".2"), (x, 185.42))
        s.power("power:GND", x, 185.42)

    # ---- B6 SENSOR
    s.block("TEMP / RH SENSOR (ON THE TONGUE)", 178, 16, 284, 72)
    s.sym("U2", "Sensor_Humidity:SHT4x", 241.3, 45.72, value="SHT45-AD1F",
          fp="Sensor_Humidity:Sensirion_DFN-4_1.5x1.5mm_P0.8mm_SHT4x_NoCentralPad", fpos=(247.65, 50.8),
          rating="I2C 0x44")
    scl, sda = s.P("U2.2"), s.P("U2.1")
    s.wire((187.96, scl[1]), (198.12, scl[1]), (218.44, scl[1]), scl)
    s.wire((187.96, sda[1]), (208.28, sda[1]), (223.52, sda[1]), sda)
    s.label("SCL", 187.96, scl[1], side="left")
    s.label("SDA", 187.96, sda[1], side="left")
    for ref, x, node in (("R1", 198.12, scl), ("R2", 208.28, sda)):
        s.sym(ref, "Device:R", x, 34.29, value="10k", fp=R0603, fpos=(x + 2.54, 33.02))
        s.wire(s.P(ref + ".2"), (x, node[1]))
        s.wire(s.P(ref + ".1"), (x, 27.94))
        s.power("power:VDD", x, 27.94)
    s.sym("TP4", "Connector:TestPoint", 218.44, scl[1], value="SCL", fp=TP, fpos=(219.71, 36.83))
    s.sym("TP5", "Connector:TestPoint", 223.52, sda[1], rot=180, value="SDA", fp=TP, fpos=(225.43, 50.8))
    v, g = s.P("U2.3"), s.P("U2.4")
    s.wire(v, (v[0], 35.56), (266.7, 35.56))
    s.wire((v[0], 35.56), (v[0], 30.48))
    s.power("power:VDD", v[0], 30.48)
    s.sym("C7", "Device:C", 266.7, 41.91, value="100nF", fp=C0603, fpos=(269.24, 40.64), rating="50V X7R")
    s.wire((266.7, 35.56), s.P("C7.1"))
    s.wire(s.P("C7.2"), (266.7, 50.8))
    s.power("power:GND", 266.7, 50.8)
    s.wire(g, (g[0], g[1] + 2.54))
    s.power("power:GND", g[0], g[1] + 2.54)

    # ---- B7 STATUS LEDS
    s.block("STATUS LEDS", 178, 78, 230, 120)
    for i, (x, net, colour) in enumerate(((190.5, "LED_TX", "Amber"), (213.36, "LED_FAULT", "Red"))):
        r, d = f"R{3 + i}", f"D{1 + i}"
        s.sym(r, "Device:R", x, 96.52, value="1k", fp=R0603, fpos=(x + 2.54, 95.25))
        s.wire(s.P(r + ".1"), (x, 88.9))
        s.power("power:VDD", x, 88.9)
        s.sym(d, "Device:LED", x, 106.68, rot=90, value=colour, fp="LED_SMD:LED_0603_1608Metric",
              fpos=(x + 3.81, 105.41), rating="1 mA")
        s.wire(s.P(r + ".2"), s.P(d + ".2"))
        s.wire(s.P(d + ".1"), (x, 116.84), (x + 2.54, 116.84))
        s.label(net, x + 2.54, 116.84)

    # ---- B8 RESET
    s.block("RESET + GND PROBE", 234, 78, 284, 120)
    s.sym("SW1", "Switch:SW_Push", 251.46, 101.6, rot=90, value="RESET",
          fp="Button_Switch_SMD:Panasonic_EVQPUL_EVQPUC", fpos=(254.0, 100.33))
    top, bot = s.P("SW1.2"), s.P("SW1.1")
    if top[1] > bot[1]:
        top, bot = bot, top
    s.wire(top, (top[0], 91.44), (243.84, 91.44))
    s.label("nRESET", 243.84, 91.44, side="left")
    s.wire(bot, (bot[0], bot[1] + 2.54))
    s.power("power:GND", bot[0], bot[1] + 2.54)
    s.sym("TP6", "Connector:TestPoint", 274.32, 104.14, value="GND", fp=TP, fpos=(276.86, 100.33))
    s.wire((274.32, 104.14), (274.32, 106.68))
    s.power("power:GND", 274.32, 106.68)

    # ---- B9 DESIGN NOTES
    s.block("DESIGN NOTES", 178, 124, 284, 164)
    notes = [
        "1. L2, L3, C8 let the module run in DC-DC mode (Raytac spec §8).",
        "   It starts in LDO mode: firmware turns DC-DC on.",
        "2. Q1 gate to GND: a reversed cell holds Q1 off. VGS(th) -0.4..-1.2 V.",
        "   Q1 conducts both ways once on: remove the cell before using a bench supply.",
        "3. Lift JR1 and meter across it for the P-2 sleep-current check.",
        "4. Only VDD, GND, SDA, SCL cross the sensor neck. No copper under U2.",
        "5. Cell voltage read on VDD by the SAADC: no divider.",
        "6. Y1, C5, C6 may be DNP; firmware then uses the RC clock (Raytac §8).",
        "7. LEDs sink into the GPIO; about 1 mA at 3 V.",
        "8. UART pads TP7/TP8 for the FTDI cable (H-3): 1k in its TXD lead.",
        "9. BT1 is the Keystone 3034 retainer; the cell's - contact is PCB pad 2.",
        "   The CR2032 is fitted by the user: a BOM line, not a board part.",
    ]
    for i, n in enumerate(notes):
        s.text(n, 180.34, 132.53 + i * 2.54)
    return s


# ---------------------------------------------------------------- rendering
def q(s: str) -> str:
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


def fmt(v: float) -> str:
    return f"{v:.4f}".rstrip("0").rstrip(".")


def junctions(s: Sheet):
    count: dict[tuple, int] = {}
    for a, b in s.wires:
        for p in (a, b):
            count[p] = count.get(p, 0) + 1
    for sym in s.syms:
        if sym["power"]:
            continue
        seen = set()
        for num in sym["pins"]:
            p = s.pin_at[f"{sym['ref']}.{num}"]
            if p in seen:
                continue
            seen.add(p)
            count[p] = count.get(p, 0) + 1
    for sym in s.syms:
        if sym["power"]:
            p = (sym["x"], sym["y"])
            count[p] = count.get(p, 0) + 1
    # T: a wire end landing mid-span is a construction error here
    for a, b in s.wires:
        for p in count:
            if p in (a, b):
                continue
            if (a[0] == b[0] == p[0] and min(a[1], b[1]) < p[1] < max(a[1], b[1])) or \
               (a[1] == b[1] == p[1] and min(a[0], b[0]) < p[0] < max(a[0], b[0])):
                sys.exit(f"point {p} lands mid-span on wire {a}->{b}: split the wire")
    return sorted(p for p, n in count.items() if n >= 3)


def render(s: Sheet) -> str:
    out = ["(kicad_sch", "\t(version 20250114)", '\t(generator "karti_gen_schematic")',
           '\t(generator_version "1")', f"\t(uuid {q(ROOT)})", '\t(paper "A4")',
           "\t(title_block", '\t\t(title "Puck")', '\t\t(rev "C")', '\t\t(company "Karti Labs")',
           '\t\t(comment 1 "Generated by tools/gen_schematic.py: edit the composition there, not here")',
           '\t\t(comment 2 "CC BY-SA 4.0")', "\t)", "\t(lib_symbols"]
    for lib in s.used_libs:
        out.append("\t\t" + lib_symbol(lib).replace("\n\t", "\n\t\t"))
    out.append("\t)")
    for p in junctions(s):
        out.append(f"\t(junction (at {fmt(p[0])} {fmt(p[1])}) (diameter 0) (color 0 0 0 0) (uuid {q(uid())}))")
    for p in s.ncs:
        out.append(f"\t(no_connect (at {fmt(p[0])} {fmt(p[1])}) (uuid {q(uid())}))")
    for a, b in s.wires:
        out.append(f"\t(wire (pts (xy {fmt(a[0])} {fmt(a[1])}) (xy {fmt(b[0])} {fmt(b[1])})) "
                   f"(stroke (width 0) (type default)) (uuid {q(uid())}))")
    for x0, y0, x1, y1 in s.rects:
        out.append(f"\t(rectangle (start {fmt(x0)} {fmt(y0)}) (end {fmt(x1)} {fmt(y1)}) "
                   f"(stroke (width 0.254) (type solid)) (fill (type none)) (uuid {q(uid())}))")
    for txt, x, y, size, bold in s.texts:
        b = " (bold yes)" if bold else ""
        out.append(f"\t(text {q(txt)} (exclude_from_sim no) (at {fmt(x)} {fmt(y)} 0) "
                   f"(effects (font (size {size} {size}){b}) (justify left)) (uuid {q(uid())}))")
    for name, x, y, side in s.labels:
        ang, just = (0, "left bottom") if side == "right" else (180, "right bottom")
        out.append(f"\t(label {q(name)} (at {fmt(x)} {fmt(y)} {ang}) (fields_autoplaced yes) "
                   f"(effects (font (size 1.27 1.27)) (justify {just})) (uuid {q(uid())}))")
    for sym in s.syms:
        out.append(render_symbol(s, sym))
    out += ["\t(sheet_instances", '\t\t(path "/" (page "1"))', "\t)", "\t(embedded_fonts no)", ")", ""]
    return "\n".join(out)


def prop(key, val, x, y, hide=False, just="left", ang=0):
    h = " (hide yes)" if hide else ""
    j = "" if just == "center" else f" (justify {just})"
    return (f"\t\t(property {q(key)} {q(val)} (at {fmt(x)} {fmt(y)} {ang}) "
            f"(effects (font (size 1.27 1.27)){j}{h}))")


def render_symbol(s: Sheet, sym) -> str:
    ref, x, y, rot = sym["ref"], sym["x"], sym["y"], sym["rot"]
    lines = [f"\t(symbol (lib_id {q(sym['lib'])}) (at {fmt(x)} {fmt(y)} {rot}) (unit 1)",
             "\t\t(exclude_from_sim no) (in_bom {}) (on_board {}) (dnp no)".format(
                 "no" if sym["power"] or ref.startswith("TP") else "yes", "no" if sym["power"] else "yes"),   # test points are copper, not parts
             f"\t\t(uuid {q(uid())})"]
    if sym["power"]:
        flag = ref.startswith("#FLG")
        up = sym["lib"] != "power:GND"
        vy = y - 5.08 if up else y + 5.08
        # rail name beside the pennant, not above it, so it never runs back over the part
        lines.append(prop("Reference", ref, x, y, hide=True))
        lines.append(prop("Value", sym["value"], x + 1.27, y - 3.81 if up else y + 3.81, hide=flag or not up))
        lines.append(prop("Footprint", "", x, y, hide=True))
        lines.append(prop("Datasheet", "", x, y, hide=True))
    else:
        fx, fy = sym["fpos"]
        just = sym["just"]
        # KiCad keeps field text upright, so on a part turned 90 or 180 degrees a left-justified field is
        # drawn to the LEFT of its anchor. Flip it so the composition's "left" means "text runs right".
        if rot in (90, 180):
            just = {"left": "right", "right": "left"}.get(just, just)
        # KiCad stores field angles relative to the symbol; cancel the rotation so text reads horizontally
        ang = 90 if rot in (90, 270) else 0
        rows = [("Reference", ref), ("Value", sym["value"])]
        if sym["rating"]:
            rows.append(("Rating", sym["rating"]))
        for i, (k, v) in enumerate(rows):
            lines.append(prop(k, v, fx, fy + 2.54 * i, just=just, ang=ang))
        lines.append(prop("Footprint", sym["fp"], x, y, hide=True))
        lines.append(prop("Datasheet", sym["datasheet"], x, y, hide=True))
        if ref in MPN:
            lines.append(prop("Manufacturer", MPN[ref][0], x, y, hide=True))
            lines.append(prop("MPN", MPN[ref][1], x, y, hide=True))
    for num in sym["pins"]:
        lines.append(f"\t\t(pin {q(num)} (uuid {q(uid())}))")
    lines.append(f'\t\t(instances (project {q(PROJECT)} (path {q("/" + ROOT)} (reference {q(ref)}) (unit 1))))')
    lines.append("\t)")
    return "\n".join(lines)


def main():
    s = compose()
    out = HERE / f"{PROJECT}.kicad_sch"
    out.write_text(render(s))
    print(f"wrote {out.relative_to(HERE.parent)}: {sum(not x['power'] for x in s.syms)} parts, "
          f"{len(s.wires)} wires, {len(s.labels)} labels, {len(s.ncs)} no-connects")


if __name__ == "__main__":
    main()
