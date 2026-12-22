"""S2, bulk capacitors: one advertising event with C1 + C2 falling with voltage. `python3 bias.py`, under a second.

Capacitance read off Murata's SimSurfing graphs by eye on 2026-12-22 (0 °C, 0.5 Vrms, about +/- 0.3 µF); the
graphs themselves are not kept here. C1 GRM31CR61A476KE15, C2 GRM21BR61C106KE15.
"""
VOLTS = (0, 1, 2, 3)
C1 = (50.2, 46.5, 38.0, 29.7)      # µF
C2 = (11.0, 10.4, 9.0, 7.4)
VOC, T, STEP = 2.75, 3.71e-3, 1e-6
CASES = {"as the graphs show": (1.0, 1.0),
         "both 10 % below nominal": (0.9 * 47 / C1[0], 0.9 * 10 / C2[0]),
         "the same, and 10 % aged [EST]": (0.81 * 47 / C1[0], 0.81 * 10 / C2[0])}


def at(table, v):
    i = min(max(int(v), 0), len(VOLTS) - 2)
    return table[i] + (table[i + 1] - table[i]) * (v - i)


def vmin(r, amps, k1, k2):
    v = VOC
    for _ in range(int(T / STEP)):
        v += ((VOC - v) / r - amps) * STEP / ((k1 * at(C1, v) + k2 * at(C2, v)) * 1e-6)
    return v


if __name__ == "__main__":
    print("Left at 3 V, 0 °C: " + ", ".join(f"{n} {k1 * C1[3] + k2 * C2[3]:.0f} µF" for n, (k1, k2) in CASES.items()))
    for cell, r in (("worn, 70 ohm", 70), ("past end of life, 240 ohm", 240)):
        for dbm, amps in ((0, 9.6e-3), (4, 11.8e-3)):
            for name, k in CASES.items():
                v = vmin(r, amps, *k)
                print(f"{cell:26s} +{dbm} dBm  {name:32s} {v:.2f} V  {'pass' if v >= 1.8 else 'FAIL'} (limit 1.8)")
