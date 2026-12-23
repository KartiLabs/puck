# Puck · Key parts with alternates

Each choice cites the datasheet section that justifies it. No prices or distributor part numbers
(public repo). Values marked *unverified* have not yet been read from a primary source.

## Temperature / humidity sensor

**Choice: Sensirion SHT45-AD1F if pipe mounts are in scope (S3), otherwise SHT41-AD1F; same footprint.** Alternate: **TI HDC3022.**

| | SHT41-AD1F (choice) | HDC3022 (alternate) | Why it matters for Puck |
|---|---|---|---|
| Temperature accuracy | ±0.2 °C typ (SHT45: ±0.1). Max given only as a plot: **read it off the figure before layout** | ±0.1 typ / ±0.2 max, 0–50 °C | M-1 allows ±0.5 °C total; the sensor should take ≤ 0.2 of it (S3) |
| RH accuracy | ±1.8 %RH typ | ±1.5 typ / ±3.0 max, 10–90 % | M-2 |
| Cover | Factory membrane, IP68. The datasheet (v7.3, 2026-06) says **polyimide**, not PTFE | Permanent PTFE filter, IP67 | No conformal coat (E-4), condensing basement |
| Heater | 20 / 110 / 200 mW, 0.1 or 1 s pulses, ≤ 10 % duty; 6 / 33 / 60 mA typ | 67–249 mW, continuous until the host stops it | Coin-cell pulse current (S2) |
| Supply | 1.08–3.6 V | 1.62–5.5 V | Runs to the end of a CR2032's life |
| Sleep current | 0.08 µA | 0.36 µA | P-2 |
| Charge per measurement, high repeatability | ≈ 2.2 µC (320 µA × 6.9 ms) | ≈ 1.4 µC | Once a minute: < 0.04 µA average either way |
| Package | DFN-4, 1.5 × 1.5 mm (*size unverified*) | WSON-8, 2.5 × 2.5 mm | Hot air (H-2) |
| Creep at high RH | About +3 %RH after 60 h above 80 %RH; recovers by itself; the heater app note reduces it | 0.19 %RH/yr drift; offset register | The basement is the use case |

Why SHT41-AD1F first:
- lowest sleep current
- works to 1.08 V
- a fixed, short heater pulse that a coin cell can supply at the 20 mW setting
- Sensirion documents heater use at high humidity (app note "Using the Integrated Heater of SHT4x in
  High-Humidity Environments", 2022)

The HDC3022 has the better temperature spec and a true PTFE filter. Its heater runs until the host turns it
off, which is riskier on a coin cell.

### Heater policy (input to S1 and S2)
The heater is the largest single power risk, larger than the sensor itself.
- A 200 mW, 1 s pulse draws about **60 mA**. Once an hour, that averages **≈ 17 µA**, close to the whole
  20 µA budget. At that peak, the cell's internal resistance makes a reset likely.
- **Set by S1:** the 20 mW setting (6 mA), only when dew-point logic says condensation is likely, and at most
  **once per 4 h** (P-6). At once an hour all year, the worst case falls to 0.92 years. A bulk capacitor sized by S2 carries the pulse.
- Readings are invalid while heating and until the temperature returns to its pre-heat value: about 1–2 min
  at 25 °C, longer when cold (Sensirion app note). Firmware skips those readings.

### Layout rules the sensor brings (TI SNAA297A, HDC302x §8.4; Sensirion design guide 1.1)
- No copper or vias under the sensor, and no parts on the opposite side. Solder the thermal pad to a
  floating pad with no vias.
- Isolate the sensor with a routed slot (around 0.8 mm wide in TI's example) on a tongue of board. Use thin
  VDD and GND traces and a gap to the main ground pour.
- Keep large parts (battery holder, button) ≥ 5 mm away.
- Use one membrane per aperture and a small, airtight sensor compartment. Keep the sensor top out of line of
  sight of dripping water.
- A 1 °C error at 90 %RH becomes about 5 %RH, so the thermal isolation protects the RH reading as well.

### Ruled out
- **ENS210:** no heater.
- **Renesas HS3003:** end of life.
- **HS4001:** obsolete.
- **HDC2080 / HDC2022:** ±0.7 °C max over 5–60 °C fails M-1 at the edges.
- **Si7021-A20-GM1:** needs 1.9 V minimum, which a cold, worn coin cell can fall below.

Sources:
- [SHT4x datasheet v7.3](https://sensirion.com/media/documents/33FD6951/6A7C10A0/HT_DS_Datasheet_SHT4x_V7.3.pdf)
- [SHT4x heater app note](https://sensirion.com/en/media/documents/A88858C9/629626D4/Application_Note_Creep_Mitigation_SHT4x.pdf)
- [HDC302x datasheet](https://www.ti.com/lit/ds/symlink/hdc3022.pdf)
- [TI SNAA297A](https://www.ti.com/lit/an/snaa297/snaa297.pdf)
- [HDC2080 datasheet](https://www.ti.com/lit/ds/symlink/hdc2080.pdf)
- [ENS210 datasheet](https://www.sciosense.com/wp-content/uploads/2023/12/ENS210-Datasheet.pdf)

## BLE module

**Choice: Raytac MDBT42Q-512KV2 (nRF52832)** (Ty, 2026-12-22). Alternate: **MDBT50Q-1MV2 (nRF52840)**, the choice until then.

| | MDBT42Q-512KV2 (choice) | MDBT50Q-1MV2 (was the choice) |
|---|---|---|
| Hand soldering | Edge pads, 0.7 mm pitch: an iron works | 61 pads underneath: hot air or hot plate only |
| Flash / RAM | 512 KB / 64 KB. Two OTA images should fit; a week of history (R-7) will be tight | 1 MB / 256 KB |
| Max transmit power | +4 dBm | +8 dBm |
| Long-range (coded) mode | No | Yes |
| CPU + radio at 0 dBm, DC-DC | 9.6 mA | 8.1 mA |
| Sleep with RTC | 1.9 µA with no RAM kept | see below |
| Size | 16 × 10 × 2.2 mm | 15.5 × 10.5 × 2.05 mm |
| FCC ID | SH6MDBT42Q | SH6MDBT50Q |

Ty asked about the smaller MDBT42-P512KV2 (13.8 × 8.8 mm). It solders as easily, but its printed antenna is rated to 60 m in
open space against over 80 m for the MDBT42Q-512KV2, and KiCad has no footprint for it.
**If the basement range test at +4 dBm is marginal, go back to the MDBT50Q.** That board is commit 13d52e5.

Sources: [MDBT42Q spec Ver. I](https://atta.szlcsc.com/upload/public/pdf/source/20230606/FB18335B9F71F74F0471C7DAFCFC23A0.pdf),
[MDBT42 spec Ver. E](https://pdf.direnc.net/upload/nrf52832-bluetooth-modul-datasheet.pdf),
[nRF52832 PS v1.0](https://cdn.sparkfun.com/datasheets/Wireless/Bluetooth/nRF52832_PS_v1.0.pdf).

### The first comparison (2026-12-04), kept for the record
The ST option (STM32WBA5MMG) is no longer needed: Ty chose the nRF52840 DK as the probe.

| | MDBT50Q-1MV2 (choice) | BL54L15 (alternate) | STM32WBA5MMG (ST option) | Why it matters |
|---|---|---|---|---|
| SoC | nRF52840 | nRF54L15 | STM32WBA55 | |
| Flash / RAM | 1 MB / 256 KB | 1.5 MB RRAM / 256 KB | 1 MB / 128 KB (*unverified*) | R-6 OTA needs two images: ≥ 1 MB |
| Certification | FCC SH6MDBT50Q, IC 8017A-MDBT50Q | FCC SQG-BL54L15, ISED 3147A-BL54L15, CE | CE, FCC, ISED per ST; FCC ID not found | H-1 |
| TX 0 dBm / RX | ~4.8 / ~4.6 mA (SoC spec, *unverified*) | 4.8 / 3.4 mA | ~3.5 mA (*unverified*) | Coin-cell pulse (S2) |
| Sleep with RTC | **1.5 µA** | 3 µA, all RAM retained (less if RAM is powered down) | *unverified* | P-2: sleep is about a third of the budget |
| Min supply | 1.7 V | 1.7 V | 1.71 V | End of cell life |
| Size, pads | 15.5 × 10.5 × 2.05 mm, pads underneath (*verify on the drawing*) | 14 × 10 × 1.6 mm, LGA, 0.75 mm pitch | 8 × 12.5 mm, LGA76 | H-2: hot air for every option |
| Zephyr / OTA | Most mature: Zephyr controller, MCUboot + SMP over BLE | Mature in nRF Connect SDK, newer silicon | ST link-layer library; Zephyr support less proven | Firmware risk |
| BTHome v2 | Zephyr `samples/bluetooth/bthome_sensor_template` | same | port needed | R-1 |
| Probe | **Not the ST-Link** (see below) | **Not the ST-Link**; OpenOCD support only on master | **ST-Link native** | H-3 |

Why the nRF52840 module first:
- lowest sleep current with the RTC running
- the most proven Zephyr, MCUboot and BTHome path, so the firmware is least likely to be what stops Puck
- 1 MB flash covers R-6

The nRF54L15 has more memory and lower RX current, but its tools are younger. The STM32WBA keeps the
ST-Link but brings a weaker Zephyr BLE path and unverified current numbers.

### The ST-Link does not program a Nordic part reliably
- New nRF52840 modules (silicon rev 3) ship with APPROTECT on. The first flash needs a CTRL-AP erase,
  and OpenOCD's `nrf52.cfg` says an hla adapter such as the ST-Link "cannot access the CTRL-AP so
  'nrf52_recover' command will not work."
- Recent ST-Link firmware reportedly refuses non-ST targets altogether (pyOCD probe docs; OpenOCD
  ticket 275, ST-Link V3).
- **Decided (Ty, 2026-12-21): nRF52840 DK.** Its J-Link programs Puck through the DK's debug-out
  header, and the DK is also the range-check and firmware board. Buying it is Ty's step.
- Options that were considered:
  - **A Nordic nRF52840 DK.** It carries a J-Link that can also program external boards (its debug-out
    header). It doubles as the gate 01 radio-range check (advertise from the basement before layout) and as
    the firmware dev board. This is the agent's recommendation: one purchase covers three gate items.
  - **A Raspberry Pi Debug Probe (CMSIS-DAP).** It flashes and recovers nRF52 parts with OpenOCD or
    pyOCD. This is reported to work but is not guaranteed.
  - **Stay on the ST-Link:** take the STM32WBA5MMG instead.

### Ruled out
- **MDBT50Q-512K (nRF52833):** 512 KB, which fails R-6.
- **BGM220P (EFR32BG22):** 512 KB / 32 KB, and its probe path is J-Link or Simplicity Commander only.
  Its FCC ID differs between sources and is *unverified*.
- **STM32WB5MMG:** 0.45 mm pitch LGA86 is the hardest hand assembly here, and its dual-core BLE stack
  breaks between Zephyr versions.
- **u-blox BMD-330 (nRF52810):** raised by Ty for availability (2026-12-21). 192 KB / 24 KB fails R-6
  and leaves room only for single-slot BLE OTA. +4 dBm with no LE Coded PHY gives about 11 dB less link
  budget than the nRF52840, which matters for a basement. Lifecycle sources disagree: the u-blox
  datasheet R07 lists -10/-20 as mass production, while the u-blox product page says no longer available.
  Ty kept the MDBT50Q-1MV2. Revisit stock before PVT, with the BL54L15 as the fallback.

Sources:
- [MDBT50Q spec](https://cdn.sparkfun.com/assets/4/7/4/3/8/_nRF52840__MDBT50Q-1MV2___MDBT50Q-P1MV2_Ver.K_spec.pdf)
- [BL54L15 datasheet](https://www.ezurio.com/documentation/datasheet-bl54l15-series)
- [nRF54L15](https://www.nordicsemi.com/Products/nRF54L15)
- [STM32WBA5MMG](https://www.st.com/en/microcontrollers-microprocessors/stm32wba5mmg.html)
- [OpenOCD nrf52.cfg](https://raw.githubusercontent.com/openocd-org/openocd/master/tcl/target/nordic/nrf52.cfg)
- [Nordic: improved APPROTECT](https://devzone.nordicsemi.com/nordic/nordic-blog/b/blog/posts/working-with-the-nrf52-series-improved-approtect)
- [pyOCD probes](https://pyocd.io/docs/debug_probes.html)
- [OpenOCD ticket 275](https://sourceforge.net/p/openocd/tickets/275/)
- [Zephyr BTHome sample](https://docs.zephyrproject.org/latest/samples/bluetooth/bthome_sensor_template/README.html)

## Supporting parts
- **Coin-cell holder:** Keystone 3034 SMD retainer, drawn as BT1 from rev B (`Puck:CoinCell_Holder`; L-007). Its − contact is a bare PCB pad, footprint pad 2. The CR2032 cell is a BOM line with no board placement, fitted by the user (reversed cell: board safe on paper, the cell may short in the clip; Q1
  protects the circuit either way).
- **Bulk capacitor (sized by S2):** C1 47 µF ceramic, X5R, rated 10 V, 1206, plus C2 10 µF at the module (Raytac C11). C1 GRM31CR61A476KE15L, C2 GRM21BR61C106KE15L; at least 40 % of the total must survive at 3 V (*curve unverified*).
- **32.768 kHz crystal:** 3215 package. May be fitted or DNP per build (BOM decides, L-008); firmware falls back to the RC clock. **Seiko SC32S-9PF20PPM**, C5/C6 12 pF from Seiko's nRF52840 report.
- **Reverse-polarity protection: Q1 DMG2301L P-MOSFET, gate to GND** (schematic rev A). VGS(th) −0.4 to
  −1.2 V, so it is fully on at the 2.0 V end of life. **No Schottky:** its drop fails the 10 mA heater pulse at 0 °C (S2).
- **Reset button and LEDs:** Panasonic EVQPUL02K; Vishay TLMO1000 (orange) and TLMS1000 (red), about 1 mA through 1 kΩ.
- **Debug header:** Harwin M50-3600542. Not the Samtec FTSH-105-01: too tall for the case.
- Reasons and open checks: [paper-checks.md](paper-checks.md).
- **Mechanical (S6):**
  - Ø32 mm VHB-class adhesive pad
  - 1.6 mm closed-cell silicone foam gasket for the battery door (prototype)
  - 1.0 mm O-ring (production)
  - one M3 or #4 pan-head screw (optional, for masonry; the hole has no countersink)
