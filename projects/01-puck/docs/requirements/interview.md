# Puck · ideation interview

Answers are Ty's, recorded as given. Proposed defaults are marked **Open** until Ty confirms them.

## Round 0 · The ask · 2026-12-03

> The end project can be a battery powered temperature sensor with a BLE mcu because I know that one will
> be useful. I can't throw away tons of money, but let's see what we can do and see if the part is actually
> useful. [...] we should see if we can do simulations too to ensure our confidence level.

**Takeaways**
- Battery powered, BLE, temperature. Ty will be a real user, so "useful" can be judged after real use.
- Cost discipline: aim for **one board spin**. Every decision below that trades unit cost for respin risk
  goes toward less risk.
- Simulation is part of the deliverable. Each simulation states what it proves, what it does not, and how
  much it moves confidence. EVT measurements then check the simulations, which calibrates them too.

## Round 1 · What it measures and where · 2026-12-03

**Where will it live? Coldest and hottest?**
> It will live in basement or indoor with plans to have some extended ones outside eventually

**How accurate?**
> 0.5C

**Humidity too?**
> humidity yes.

**How do you read it?**
> HomeAssistant is fine, but preferably on a phone app/fleet software

**How often?**
> Every minute

**Battery?**
> Coin cell

**Size and mounting?**
> stick on, zip tied

**Module or bare chip?**
> Certified module is fine, variant of our own would be fun in the future.

**Bench tools?**
> oscilliscope reference temperature sensors, multi meter, variable power supply

**Boards per build?**
> I would order 3-5 boards, preferably things are hand solderable to a degree. I'm pretty decent with the wand.

**Takeaways**
- **Environment:** basement and indoor rooms. **Open:** proposed 0–40 °C operating, up to 90 % RH, since
  basements run damp. Outdoor units come later, and they change the battery: a CR2032 loses much of its
  capacity below 0 °C. Keep the outdoor variant in mind (zip-tie mount, sealed vent), but don't design for
  it now.
- **Measurement:** temperature ±0.5 °C, plus humidity, read every minute. A combined T/RH sensor with
  ±0.2 °C typical accuracy leaves about 0.3 °C for self-heating and placement. S3 checks that split.
- **Reading:** a phone app and fleet software first, Home Assistant as well. Advertising with BTHome-format
  data serves both without a connection. A phone may miss a once-a-minute advertisement, so the device
  advertises the same reading every few seconds and measures once a minute. S1 prices that in.
- **Power:** a coin cell (CR2032 class). The radio's current pulses against the cell's internal resistance
  are the main electrical risk (S2). **Open:** the battery-life target. Proposed: ≥ 1 year, stretch 2 years.
- **Mounting:** adhesive on a flat back, plus zip-tie slots. The sensor vent must not face the surface it
  is stuck to.
- **Radio:** a certified module now. A bare-chip variant of our own is a later rung, where the 50 Ω feed
  is the skill being trained.
- **Bench:** oscilloscope, multimeter, variable supply, reference temperature sensors. There's no power
  profiler, so the board must make current measurable:
  - a series jumper in the battery line, so a meter or a shunt resistor can go in
  - test points for the scope
  - The variable supply with a series resistor stands in for a worn, cold coin cell. That makes S2 a bench
    test as well as a simulation.
- **Build:** one build of 3–5 boards, hand-assembled. This rules out parts with hidden pads where possible.
  **Open:** see round 2, question 5.

## Round 2 · Reading, life and assembly · 2026-12-04

**Phone app and fleet software: ours or existing? History?**
> let's build our own since it is in the hopper any way

**Battery life ≥ 1 year, stretch 2?**
> that's fine

**Can the basement condense?**
> Yes that is why we want the sensor there in the first place, membrane yes, coating would be a bit of a stretch

**How cold outdoors?**
> it can get to around -5F in winter

**Hot air or iron?**
> I have both

**Debug probe?**
> ST-Link we have and FTDI chip can get an additional if needed

**Button and LED?**
> Internal reset button small, internal PCB LEDs to indicate that it is transmitting - eventual BLE OTA would be nice

**Takeaways**
- **App:** our own phone app and fleet software. That is a separate project, not part of Puck. What Puck
  owns is the interface:
  - a documented advertising payload, BTHome-compatible so Home Assistant works without our app
  - a GATT service for configuration, history download and OTA

  **Open for gate 01:** whether the device keeps history (proposed: 7 days of one-minute readings in flash,
  about 10k records).
- **Battery life:** ≥ 1 year on one coin cell is the requirement; 2 years is the stretch.
- **Condensation is the use case,** not an edge case. This means:
  - The vent gets a hydrophobic membrane. There is no conformal coat.
  - The sensor should have a built-in heater to drive off condensate, and a protective cover or filter
    option. The heater costs battery, so firmware runs it only after the reading has stayed near 100 % RH.
    S1 includes a heater duty cycle.
  - The sensor sits on a board cut-out or slot. That keeps the board's heat off it (S4) and lets water
    run off rather than pool.
- **Outdoors:** down to −5 °F (−21 °C). A CR2032 is not credible there: its capacity and pulse capability
  collapse in the cold. The outdoor variant moves to a lithium AA or AAA (rated to −40 °C). S1 and S2 get
  a −21 °C case so the decision rests on numbers. v1 stays indoor.
- **Assembly:** hot air and an iron are both available, so DFN sensors and modules with pads underneath
  are fine. Passives stay 0603 for easy rework.
- **Debug:** ST-Link and an FTDI adapter for UART logs. **Open for gate 01:** the ST-Link decides the
  module family.
  - An STM32WB/WBA module works with it natively.
  - A Nordic module can be flashed through OpenOCD, but recovering a locked nRF52 (APPROTECT) may need a
    CMSIS-DAP probe. That has to be checked before choosing Nordic, or a low-cost CMSIS-DAP probe added
    to the build.
- **On the board:**
  - a small internal reset button
  - internal LEDs that blink on transmit. Proposed: the LEDs run for the first 5 minutes after a reset,
    then turn off, because a 5 ms blink at 1–2 mA every 3 s adds 1.7–3.3 µA, which is 15–30 % of the battery.
- **BLE OTA (nice to have):** needs room for two firmware images. That favours a module with ≥ 1 MB flash,
  and it is an input to parts selection.
