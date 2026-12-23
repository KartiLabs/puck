"""S6: Puck enclosure mechanics, by hand calculation. Standard library only: `python3 enclosure.py`.

Four parts of the floating-disc design:
  1. the detent arm that stops the body unscrewing from the wall disc (cantilever snap-fit)
  2. the bayonet tabs that carry the body (bending under a tug)
  3. the adhesive pad on the disc (static weight, twisting the body off)
  4. the tolerance stack that decides whether the detent engages on a printed part
  5. the battery door O-ring squeeze
Formulas: cantilever snap-fit strain eps = 1.5 y h / L^2, force F = E w h^3 y / (4 L^3), push-over
W = F (mu + tan a) / (1 - mu tan a) (Bayer/Covestro snap-fit design guide, constant-section arm).
Material values are typical published numbers for PETG and FDM practice, marked [EST]: the printed
coupon at EVT is the real check.
"""
from __future__ import annotations

import math

# ---- materials and process [EST]
E_PETG = 1800.0          # MPa, printed PETG (molded ~2000-2100)
S_PETG_XY = 40.0         # MPa, tensile, printed in the XY plane (layer lines along the arm)
EPS_ALLOW = 0.015        # repeated-use strain limit for a printed PETG arm (about a third of yield strain)
MU = 0.3                 # PETG on PETG
FDM_TOL = 0.15           # mm, radius tolerance of a printed round feature
OVAL = 0.10              # mm, ovality of a printed ring

# ---- device
MASS_G = 17.0            # shell 8 + board 3 + cell 3 + module 1 + disc 2 [EST]
R_DETENT = 14.0          # mm, radius the detent sits at
N_DETENT = 3

def arm(L, h, w, y):
    eps = 1.5 * y * h / L ** 2
    F = E_PETG * w * h ** 3 * y / (4 * L ** 3)
    return eps, F

def pushover(F, ramp_deg):
    t = math.tan(math.radians(ramp_deg))
    return F * (MU + t) / (1 - MU * t)

def main():
    print("1. Detent arm (w = 3 mm, ramp 30° to lock, 45° to unlock)")
    print(f"   {'L mm':>5s} {'h mm':>5s} {'y mm':>5s} {'strain':>7s} {'F N':>5s} {'unlock torque mN·m (3 arms)':>28s}")
    best = None
    for L in (6, 7, 8, 9):
        for h in (0.8, 1.0, 1.2):
            for y in (0.5, 0.6):
                eps, F = arm(L, h, 3.0, y)
                T = pushover(F, 45) * R_DETENT * N_DETENT       # N·mm = mN·m
                ok = eps <= EPS_ALLOW and 50 <= T <= 150
                if (L, h, y) in ((6, 1.0, 0.5), (8, 1.0, 0.6), (9, 1.2, 0.6), (7, 1.0, 0.6)) or (ok and best is None):
                    print(f"   {L:5d} {h:5.1f} {y:5.1f} {eps:7.4f} {F:5.2f} {T:28.0f}{'  <- chosen' if (L, h, y) == (8, 1.0, 0.6) else ''}{'' if eps <= EPS_ALLOW else '  over strain'}")
                if ok and best is None:
                    best = (L, h, y)
    print(f"   limits: strain <= {EPS_ALLOW}, unlock torque 50-150 mN·m (firm by hand, needs no tool)")

    print("\n2. Bayonet tabs: a 20 N tug straight off the wall, shared by 3 tabs")
    w, t, arm_len = 3.0, 1.5, 1.5
    M = 20 / 3 * arm_len
    sigma = M / (w * t ** 2 / 6)
    print(f"   tab {w} x {t} mm, lever {arm_len} mm: stress {sigma:.1f} MPa vs {S_PETG_XY} MPa -> safety factor {S_PETG_XY / sigma:.1f}")

    print("\n3. Adhesive pad on the disc back (Ø32 mm, VHB-class foam tape)")
    area_cm2 = math.pi * 1.6 ** 2
    weight = MASS_G / 1000 * 9.81
    static_cap = 0.17 * area_cm2       # 3M static-load guideline ~1 lb per 4 in2 (~0.17 N/cm2) [EST]
    print(f"   area {area_cm2:.1f} cm2, weight {weight:.2f} N, static capacity {static_cap:.2f} N -> factor {static_cap / weight:.1f}")
    eps, F = arm(8, 1.0, 3.0, 0.6)
    T = pushover(F, 45) * R_DETENT * N_DETENT / 1000          # N·m
    r = 0.016
    J = math.pi * r ** 4 / 2
    tau = T * r / J / 1000                                     # kPa
    print(f"   twisting the body off ({T * 1000:.0f} mN·m): peak shear {tau:.1f} kPa vs ~500 kPa dynamic shear for VHB-class tape [EST]")
    print("   porous or painted masonry holds tape poorly: the disc also takes one M3 / #4 screw (head clear of the battery door)")

    print("\n4. Tolerance stack: does a 0.6 mm detent engage on printed parts?")
    items = {"disc tab radius": FDM_TOL, "body slot radius": FDM_TOL, "ring ovality": OVAL}
    wc = sum(items.values())
    rss = math.sqrt(sum(v ** 2 for v in items.values()))
    for y in (0.5, 0.6):
        print(f"   detent {y} mm: engagement worst case {y - wc:.2f} mm, RSS {y - rss:.2f} mm"
              f"{'  (too little)' if y - wc < 0.15 else ''}")
    for c in (0.3, 0.4):
        print(f"   bayonet radial clearance {c} mm: {'binds' if c < wc else 'clears'} at the worst-case stack ({wc:.2f} mm)")

    print("\n5. Battery door seal: squeeze across a printed groove depth of ±0.15 mm")
    print("   O-ring, static face seal, target 15-30 % (Parker O-ring handbook)")
    for cs in (1.0, 1.5, 2.0):
        g = cs * 0.775                                     # groove depth for 22.5 % nominal
        sq = [(cs - (g + d)) / cs * 100 for d in (FDM_TOL, 0, -FDM_TOL)]
        ok = sq[0] >= 15 and sq[2] <= 30
        print(f"   {cs:.1f} mm cord, groove {g:.2f} mm: {sq[0]:4.0f} / {sq[1]:4.0f} / {sq[2]:4.0f} %  {'fits' if ok else 'outside 15-30 %'}")
    print("   closed-cell silicone foam gasket, target 20-50 % compression [EST: typical vendor range]")
    for t in (1.5, 3.0):
        g = t * 0.65
        sq = [(t - (g + d)) / t * 100 for d in (FDM_TOL, 0, -FDM_TOL)]
        ok = sq[0] >= 20 and sq[2] <= 50
        print(f"   {t:.1f} mm foam, gap {g:.2f} mm: {sq[0]:4.0f} / {sq[1]:4.0f} / {sq[2]:4.0f} %  {'fits' if ok else 'outside 20-50 %'}")


if __name__ == "__main__":
    main()
