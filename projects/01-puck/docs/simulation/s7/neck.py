#!/usr/bin/env python3
"""S7b: will the sensor neck survive shipping and handling, and what does a sturdier one cost in heat flow?

Standard library only; uses the S4 thermal model. Hand calculation: the tongue is a cantilever on the neck.
FR4 values are typical, marked [EST].
"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "s4"))
import thermal  # noqa: E402

E, STRENGTH = 20e3, 300.0       # MPa, flexural [EST]
KT = 2.0                        # stress concentration at the neck root with a fillet [EST]
RHO = 1.9e-3                    # g/mm3
K_FR4, K_CU = 0.8, 390.0        # W/mK, in plane [EST]
L, TONGUE = 10.0, (5.0, 3.6)


def neck(w, t, trace, cu):
    z, arm = w * t * t / 6, L + TONGUE[1] / 2
    mass = (TONGUE[0] * TONGUE[1] + w * L / 2) * t * RHO + 0.02
    stress = lambda g: KT * mass * 1e-3 * 9.81 * g * arm / z
    heat = (K_FR4 * w * t + K_CU * 4 * trace * cu) / L          # mW/K
    return dict(breaks_N=STRENGTH / KT * z / arm, s1500=stress(1500), s5000=stress(5000),
                offset=KT * 1.5 * E * t * 0.3 / L ** 2, heat=heat)


if __name__ == "__main__":
    print(f"{'neck':44s} {'push to break':>13s} {'1500 g':>8s} {'5000 g':>8s} {'heat flow':>10s} {'settle typ':>10s} {'wall pull':>9s} {'pipe pull':>9s}")
    for name, args in (("S4 rule: 2 mm, 0.1 mm traces, 0.5 oz", (2, 1.6, .100, .0175)),
                       ("2 mm, 0.127 mm traces, 1 oz", (2, 1.6, .127, .035)),
                       ("CHOSEN: 3 mm, 0.127 mm traces, 1 oz", (3, 1.6, .127, .035)),
                       ("4 mm, 0.127 mm traces, 1 oz", (4, 1.6, .127, .035)),
                       ("3 mm on a 0.8 mm board", (3, 0.8, .127, .035))):
        n = neck(*args)
        g = n["heat"] / 1000
        mins = thermal.response_minutes(1, g, True)[0]
        wall = thermal.wall_fraction(g, thermal.MOUNT["floating back, central boss"], True)
        pipe = thermal.wall_fraction(g, thermal.MOUNT["zip-tied to pipe, floating boss"], True)
        print(f"{name:44s} {n['breaks_N']:11.0f} N {n['s1500']:4.0f} MPa {n['s5000']:4.0f} MPa {n['heat']:5.2f} mW/K {mins:6.1f} min {wall:8.1%} {pipe:8.1%}")
    print(f"Strength {STRENGTH:.0f} MPa. A partition holding a 1.6 mm neck 0.3 mm out of line: {neck(3, 1.6, .127, .035)['offset']:.0f} MPa, constantly.")
