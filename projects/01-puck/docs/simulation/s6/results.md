# S6 · Enclosure mechanics: results (2026-12-21)

Run: `python3 enclosure.py` (hand calculations, standard library only). Raw output: [results.txt](results.txt).
It covers the floating-disc design Ty chose: the detent that stops the body unscrewing, the bayonet tabs,
the adhesive, the tolerance stack on printed parts, and the battery-door seal.

Material and process values are typical published figures, marked *[EST]* in the script:
- printed PETG: E ≈ 1.8 GPa, about 40 MPa in the XY plane
- 1.5 % allowed strain for repeated use
- ±0.15 mm on printed round features

## Claim
**E-3 (50 battery changes) is achievable on a printed prototype with the dimensions below.** The
calculation also changed two parts of the concept: the bayonet clearance, and the door seal on printed
parts.

| Part | Result | Dimension it sets |
|---|---|---|
| Detent arm (3 per disc) | 1.41 % strain (limit 1.5 %); 123 mN·m to twist the body off, 70 mN·m to lock: firm by hand, no tool | **Arc arm 8 mm long, 1.0 mm thick, 3 mm wide; detent 0.6 mm high; ramps 30° to lock, 45° to unlock** |
| Detent engagement on printed parts | 0.5 mm leaves 0.10 mm in the worst case, which is too little. 0.6 mm leaves 0.20 mm | Detent 0.6 mm |
| Bayonet tabs under a 20 N tug | 8.9 MPa against 40 MPa: safety factor 4.5 | Tabs 3 × 1.5 mm |
| Bayonet clearance | 0.3 mm a side **binds** at the 0.40 mm worst-case stack | **0.45 mm a side** |
| Adhesive (Ø32 mm VHB-class pad) | Holds 8× the 17 g body (3M static guideline). Twisting the body off puts 19 kPa of shear on the pad, against about 500 kPa | One pad. **Plus one M3 / #4 screw hole** for porous or painted masonry, which tape grips poorly. The screw head must sit clear of the battery door |
| Door seal, O-ring in a printed groove | ±0.15 mm of printed depth swings squeeze from 7 to 38 % on a 1.0 mm cord. Only a 2.0 mm cord stays inside the 15–30 % window | — |
| **Door seal, closed-cell silicone foam** | 1.5 mm foam stays within 25–45 % (target 20–50 %) | **Prototype: 1.5 mm foam gasket. Production (molded, ±0.05 mm): 1.0 mm O-ring, 17–28 %** |

## What it means for the design
- **The detent arm is the part most likely to fail.** At 1.41 % strain it sits close to the 1.5 % limit,
  and a printed arm is weakest across its layers. Print the disc flat, so the arm's layers run along it.
- **A printed O-ring groove is not precise enough to seal.** The prototype uses a foam gasket, and the
  molded production part goes back to an O-ring.
- **The screw hole** is also the house "open to extend" mount pattern. A magnet disc or a screw disc fits
  the same body.

## Not covered
- Creep in the detent arm under a constant load. A locked arm is unloaded, so this is low risk.
- Fatigue beyond about 50 cycles. EVT checks it with a coupon.
- Long-term adhesive behaviour in a damp basement.

## Confidence in E-3 and E-1 (mechanical)
| | Confidence | Why |
|---|---|---|
| Before S6 | 50 % | Concept only |
| **After S6** | **70 %** | Every part sized within its limit, but the material values are typical rather than measured, and the arm is near its strain limit |
| After EVT | n/a | Coupon tests below |

## EVT check: printed coupons, before the full enclosure
1. **Detent:** print three discs and a body ring. Twist on and off 200 times (4 × E-3). Look for whitening
   at the arm root, and measure the unlock torque at 0, 50 and 200 cycles. A luggage scale on a 50 mm lever
   is enough.
2. **Bayonet:** check that the 0.45 mm clearance assembles on every print, and that nothing rattles.
3. **Seal:** close the door on a foam gasket over a dry tissue, leave it 24 h at 90 % RH in a sealed box
   with a damp sponge, and check the tissue for damp.
4. **Adhesive:** stick the disc to the basement wall, hang 5× the body's mass from it for a week, then
   twist the body on and off 20 times.
