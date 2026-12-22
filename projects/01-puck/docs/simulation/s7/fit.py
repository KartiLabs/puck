#!/usr/bin/env python3
"""S7: smallest board and body that hold Puck's real parts, for the industrial design concept.

Standard library only. Sizes are KiCad 10 courtyards (mm) and 3D-model heights; the antenna strip is
Raytac's MDBT50Q spec Ver. K section 2.3 (3.8 mm, no metal, full board width, every layer).
x runs from the antenna end (-) to the sensor neck (+). This is a packing check, not a placement.
"""
import math

HOLDER = (23.74, 21.0)          # Keystone 3034 courtyard, clip to clip x open side
CELL_R = 10.0
J1 = (8.58, 7.36)               # 2x5 1.27 mm SMD header
SW1 = (7.80, 5.50)
MODULE = (15.5, 10.5)           # length along x, width
STRIP = 3.8
EDGE = 0.5                      # courtyard to board edge
H = dict(holder=4.0, header=4.47, module=2.06, c1206=1.6, pcb=1.6)
WALL, GAP = 1.5, 0.5            # printed wall, clearance above and below
SIDE = 1.5 + 0.5                # wall + board-to-wall clearance, each side
STEP = 0.5


def frange(a, b, s):
    n = int(round((b - a) / s))
    return [a + i * s for i in range(n + 1)]


def corners(cx, cy, w, h):
    return [(cx + sx * w / 2, cy + sy * h / 2) for sx in (-1, 1) for sy in (-1, 1)]


def holder_outline(cx, cy, rot):
    """Cell circle plus the two clip blocks (7.4 mm wide), not the bounding rectangle."""
    pts = [(cx + 10.5 * math.cos(a), cy + 10.5 * math.sin(a)) for a in [i * math.pi / 12 for i in range(24)]]
    w, h = (HOLDER[0], 7.4) if not rot else (7.4, HOLDER[0])
    return pts + corners(cx, cy, w, h)


def hits_holder(c, size, cx, cy, rot):
    """Does a rectangle at c touch the cell circle or the clip blocks?"""
    dx, dy = max(abs(c[0] - cx) - size[0] / 2, 0), max(abs(c[1] - cy) - size[1] / 2, 0)
    if math.hypot(dx, dy) < 10.5:
        return True
    w, h = (HOLDER[0], 7.4) if not rot else (7.4, HOLDER[0])
    return abs(c[0] - cx) < (size[0] + w) / 2 and abs(c[1] - cy) < (size[1] + h) / 2


def fits(inside, x_edge, span, half, back):
    """Place the holder, then each `back` part, on the side facing the wall."""
    xmin = x_edge + STRIP
    for cx in frange(xmin, span, STEP):
        for rot in (0, 1):
            for cy in frange(-half, half, STEP):
                out = holder_outline(cx, cy, rot)
                if min(p[0] for p in out) < xmin or not all(inside(*p) for p in out):
                    continue
                placed = []
                for part in back:
                    spot = None
                    for size in (part, part[::-1]):
                        for px in frange(xmin, span, STEP):
                            for py in frange(-half, half, STEP):
                                cs = corners(px, py, *size)
                                if min(c[0] for c in cs) < xmin or not all(inside(*c) for c in cs):
                                    continue
                                if hits_holder((px, py), size, cx, cy, rot):
                                    continue
                                if any(abs(px - q[0]) < (size[0] + q[2]) / 2 and abs(py - q[1]) < (size[1] + q[3]) / 2
                                       for q in placed):
                                    continue
                                spot = (px, py, *size)
                                break
                            if spot:
                                break
                        if spot:
                            break
                    if not spot:
                        break
                    placed.append(spot)
                if len(placed) == len(back):
                    return dict(holder=(cx, cy, rot), back=placed)
    return None


def round_board(back):
    for d in frange(28, 50, 1):
        r = d / 2
        x_edge = -math.sqrt(r * r - (MODULE[1] / 2) ** 2)      # module end meets the board edge (a small flat)
        got = fits(lambda x, y: math.hypot(x, y) <= r - EDGE and x >= x_edge, x_edge, r, r, back)
        if got:
            return d, x_edge, got


def pill_board(back, w):
    """Antenna end round (flattened to the module's width), sensor end square."""
    r = w / 2
    for length in frange(24, 60, 1):
        x_edge = r - math.sqrt(r * r - (MODULE[1] / 2) ** 2)
        inside = lambda x, y: (abs(y) <= r - EDGE and x <= length - EDGE
                               and (x >= r or math.hypot(x - r, y) <= r - EDGE))
        got = fits(inside, x_edge, length, r, back)
        if got:
            return length, x_edge, got


def stack(front, back):
    return WALL + GAP + front + H["pcb"] + back + GAP + WALL


if __name__ == "__main__":
    print("BOARD (smallest that packs, 0.5 mm grid)")
    r30 = 15
    xe = -math.sqrt(r30 ** 2 - 5.25 ** 2)
    print(f"  30 mm round, cell only: {'fits' if fits(lambda x, y: math.hypot(x, y) <= r30 - EDGE, xe, r30, r30, []) else 'DOES NOT FIT outside the antenna strip'}")
    for label, back in (("cell only on the back", []), ("cell + reset", [SW1]), ("cell + reset + J1", [J1, SW1])):
        d, xe, g = round_board(back)
        print(f"  round, {label:22s}: {d:.0f} mm dia -> body {d + 2 * SIDE:.0f} mm   {g}")
    for w in (24, 26, 28):
        for label, back in (("cell only", []), ("cell + reset + J1", [J1, SW1])):
            got = pill_board(back, w)
            if got:
                print(f"  pill {w} wide, {label:18s}: {got[0]:.0f} mm long -> body {w + 2 * SIDE:.0f} mm wide   {got[2]}")
            else:
                print(f"  pill {w} wide, {label:18s}: does not fit")
    # Chosen layout, checked rather than searched. The wall disc is centred on the cell, so the battery
    # door stays inside the disc's ring (E-1: the disc never touches the door).
    r, cell = 17, (5.63, 0.0)
    xmin = -math.sqrt(r * r - 5.25 ** 2) + STRIP
    inside = lambda pts: all(math.hypot(*q) <= r - EDGE and q[0] >= xmin for q in pts)
    j1, sw = ((-8.37, 6.5), J1[::-1]), ((-8.37, -8.0), SW1)
    ok = (inside(holder_outline(*cell, 1)) and all(inside(corners(*c, *z)) and not hits_holder(c, z, *cell, 1) for c, z in (j1, sw)))
    print(f"CHOSEN 34 mm board, cell at x = {cell[0]}, J1 {j1[0]}, SW1 {sw[0]}: {'fits' if ok else 'FAILS'}; "
          f"cell to antenna strip {cell[0] - CELL_R - xmin:.1f} mm")
    # Does a 32 mm disc centred on the cell stay behind the body?
    def drop(x, y):                     # circle r20 at 0, circle r9 at x = 24, straight sides
        b = 11 / 24; a = math.sqrt(1 - b * b); y = abs(y); k = -b * y + a * x
        return math.hypot(x, y) - 20 if k < 0 else math.hypot(x - 24, y) - 9 if k > a * 24 else y * a + x * b - 20
    lobe = lambda x, y: min(math.hypot(x, y) - 20, math.hypot(max(x - 24, 0) if x > 0 else x, y) - 9)
    rim = [(cell[0] + 16 * math.cos(i / 90 * math.pi), 16 * math.sin(i / 90 * math.pi)) for i in range(180)]
    for name, f in (("drop", drop), ("round + lobe", lobe)):
        worst = max(f(*q) for q in rim)
        print(f"  disc behind the {name}: {'hidden, inset ' + format(-worst, '.1f') if worst < 0 else 'SHOWS by ' + format(worst, '.1f')} mm")
    print("THICKNESS (without the 5 mm wall disc)")
    print(f"  J1 on the front:            {stack(H['header'], H['holder']):.1f} mm")
    print(f"  J1 on the back, by the cell: {stack(H['module'], H['header']):.1f} mm")
    print(f"  no J1 header (pads):         {stack(H['module'], H['holder']):.1f} mm")
