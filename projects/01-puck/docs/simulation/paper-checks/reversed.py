#!/usr/bin/env python3
"""P-4: Puck running, the cell is pulled and put back upside down. Does VDD go negative? Needs ngspice."""
import re, subprocess, tempfile
NET = """reversed cell
.model PQ PMOS(LEVEL=1 VTO={vth} KP=5 RD=0.05 RS=0.02)
.model DB D(IS=1e-9 RS=0.05 N=1.3)
VC cp 0 PWL(0 0 1m 0 1.001m -3.2)
RC cp drain 15
M1 drain 0 src src PQ W=1 L=1
D1 drain src DB
CB src 0 40u IC=3.2
RL src 0 {load}
.tran 2u 60m UIC
.control
run
meas tran vmin MIN v(src) from=0 to=60m
meas tran ipk MAX i(VC) from=0.9m to=60m
.endc
.end
"""
for vth in (-0.4, -0.8, -1.2):                   # DMG2301L VGS(th) range
    for load in (600, 1e6):                      # awake, asleep
        with tempfile.NamedTemporaryFile("w", suffix=".cir") as f:
            f.write(NET.format(vth=vth, load=load)); f.flush()
            out = subprocess.run(["ngspice", "-b", f.name], capture_output=True, text=True).stdout
        v = {k: float(re.search(rf"^{k}\s*=\s*(\S+)", out, re.M)[1]) for k in ("vmin", "ipk")}
        print(f"Vth {vth}, load {load:.0f} ohm: lowest VDD {v['vmin']:+.2f} V, peak reverse current {v['ipk'] * 1e3:.0f} mA")
