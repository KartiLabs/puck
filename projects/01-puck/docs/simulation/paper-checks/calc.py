#!/usr/bin/env python3
"""Gate 01 paper checks: LEDs, bulk capacitor, crystal load, bench voltages, radio range. Run: python3 calc.py
Sources are named beside each input. [EST] marks an estimate with no source.
"""
import math

print("LED current, 1 kohm, GPIO low (nRF52832 standard drive: about 0.2 V at 1 mA, from IOL,SD 2 mA typ at 0.4 V)")
for vdd in (3.2, 3.0, 2.6, 2.2):
    i = {n: max(0.0, (vdd - vf) / (1000 + 200)) * 1e3 for n, vf in (("typ", 1.8), ("max", 2.6))}   # Vishay 83172, Vf at 2 mA
    # intensity at 2 mA: orange min 3.55 / typ 7.5 mcd, red 1.8 / 4.0; taken as proportional to current [EST]
    print(f"  VDD {vdd}: typ LED {i['typ']:.2f} mA (orange {i['typ'] / 2 * 7.5:.1f} mcd), worst Vf {i['max']:.2f} mA")

print("Bulk capacitance needed: advertising event on a cell past end of life (S2: 2.75 V, 240 ohm, 3.7 ms, limit 1.8 V)")
for dbm, amps in ((0, 0.0096), (4, 0.0118)):          # nRF52832 PS: CPU + TX
    x = -math.log(1 - (2.75 - 1.8) / (amps * 240))
    need = 3.7e-3 / 240 / x * 1e6
    print(f"  +{dbm} dBm: {need:.0f} uF effective in total; C1 + C2 are 57 uF nominal, so {need / 57 * 100:.0f} % must survive DC bias")

print("Crystal load, C5 = C6 = 12 pF, Cpin 4 pF (nRF52832 PS), 0-2 pF of track per side [EST]")
for stray in (0, 1, 2):
    print(f"  stray {stray} pF: CL = {(12 + 4 + stray) / 2:.1f} pF (crystal wants 9)")

print("Radio, ITU-R P.1238 residential: L = 20 log f + 28 log d + Lf - 28, 2440 MHz")
TX, ANT, CASE = 0, -3, -10                       # dBm (S1); antenna loss, and case/orientation/fading, both [EST]
SENS = -96                                       # dBm, nRF52832 LE 1M; a phone is taken as similar [EST]
for name, lf in (("wood floor (4 dB, P.1238 at 1.8-2 GHz)", 4), ("concrete floor (20 dB, P.1238 at 5.2 GHz)", 20)):
    for d in (5, 10, 15):
        rssi = TX + ANT + CASE - (20 * math.log10(2440) + 28 * math.log10(d) + lf - 28)
        print(f"  {name}, {d:2d} m: RSSI {rssi:.0f} dBm, margin {rssi - SENS:+.0f} dB at 0 dBm, {rssi - SENS + 4:+.0f} dB at +4 dBm")
