"""S1 inputs. Every triplet is (best, typ, worst). Sources:
  [PS]   nRF52840 Product Specification, docs.nordicsemi.com, Current consumption (sleep, CPU, radio)
  [OPP]  Nordic Online Power Profiler for Bluetooth LE: nRF52840, 3.0 V, DC/DC, 0 dBm, non-connectable,
         LFXO, s140 6.1.0. Nordic states it is typically within 5 % for reference parts.
  [SHT]  Sensirion SHT4x datasheet v7.3: measurement 320 µA x 6.9 ms (high repeatability), idle 0.08 µA,
         heater 20 mW = 6 mA typ / 10 mA max for 1 s
  [ENR]  Energizer CR2032 datasheets (Ultimate and EBC-4120F): capacity to 2.0 V, ~1 %/yr self-discharge,
         pulse IR vs depth of discharge (read off a graph)
  [WP]   Nordic/Energizer white paper "High pulse drain impact on CR2032 coin cell battery capacity", Fig. 8-9
  [PAN]  Panasonic CR2032 datasheet (2026-02): capacity vs temperature, read off a graph (20 and -10 °C only)
  [EST]  Agent's estimate. Low confidence; the EVT measurement replaces it.
"""
YEAR_S = 365.25 * 24 * 3600

LOADS = {
    # Sleep: [OPP] idle 2.7 µA (LFXO); [PS] 3.16 µA with all RAM retained + 0.23 µA LFXO; worst adds
    # margin for Zephyr's RAM use and module leakage [EST].
    "sleep": {"kind": "continuous_ua", "value": (2.7, 3.4, 5.0)},
    # Advertising: [OPP] 9.77 µC (20 B data), 11.54 µC (31 B). Worst +30 % for Zephyr instead of the
    # SoftDevice the OPP models [EST].
    "advertising": {"kind": "charge_uc_per_event", "value": (9.77, 11.54, 15.0), "period_key": "adv_s"},
    # Measurement: [SHT] 2.2 µC sensor + CPU wake and I2C transfer (TWIM current not in [PS]) [EST].
    "measurement": {"kind": "charge_uc_per_event", "value": (5.0, 10.0, 25.0), "period_key": "meas_s"},
    "sensor_idle": {"kind": "continuous_ua", "value": (0.08, 0.08, 0.08)},
    # LED: 0.5 / 1 / 2 mA x 5 ms per advertisement, only while enabled (5 min after reset by default).
    "led": {"kind": "charge_uc_per_event", "value": (2.5, 5.0, 10.0), "period_key": "adv_s",
            "active_key": "led_on_s"},
    # Heater: 20 mW, 1 s, at most once an hour; [SHT] 6 mA typ, 10 mA max. Folded per hour:
    # best never needed; typ 25 % of hours; worst every hour all year [EST: basement condensation history].
    "heater": {"kind": "charge_uc_per_event", "value": (0.0, 1500.0, 10000.0), "period_key": "heater_s"},
    # Board leakage: capacitors, reverse-protection part, button. Worst assumes a leaky bulk capacitor,
    # which is why S2 must pick a ceramic or low-leakage part [EST].
    "leakage": {"kind": "continuous_ua", "value": (0.1, 0.3, 1.0)},
}


def cr2032_temp(t):
    # [PAN] at -10 °C: ~0.97 of 20 °C capacity at 15 kΩ, ~0.72 at 1 kΩ (~3 mA). Our load is light on average
    # with 8 mA pulses, so 0 °C sits between them. -21 °C has NO data: extrapolated [EST], low confidence.
    if t >= 20:
        return (1.0, 1.0, 1.0)
    if t >= 0:
        return (0.95, 0.85, 0.72)
    return (0.8, 0.6, 0.4)


def l91_temp(t):
    # Energizer L91 lithium AA is rated to -40 °C; derating values are UNVERIFIED placeholders [EST].
    return (1.0, 1.0, 1.0) if t >= 0 else (0.95, 0.85, 0.7)


BATTERIES = {
    # [ENR] pulse voltage reaches 2.0 V at ~220 mAh (Ultimate); [WP] ~200 mAh at 10 mA peaks, 175 mAh to
    # a 2.4 V cutoff. The pulse effect is already in these figures, so pulse_factor is 1.
    "CR2032": {"capacity_mah": (220, 200, 175), "temp_factor": cr2032_temp,
               "pulse_factor": (1.0, 1.0, 1.0), "self_discharge_per_year": (0.005, 0.01, 0.02)},
    # Outdoor variant only. Capacity UNVERIFIED [EST]; to be sourced before that variant's concept gate.
    "L91 AA": {"capacity_mah": (3000, 2800, 2000), "temp_factor": l91_temp,
               "pulse_factor": (1.0, 1.0, 1.0), "self_discharge_per_year": (0.005, 0.01, 0.02)},
}

_base = {"adv_s": 3.0, "meas_s": 60.0, "heater_s": 3600.0, "led_on_s": 300.0, "lifetime_s": YEAR_S}

SCENARIOS = {
    "indoor 23 °C, CR2032": {**_base, "battery": "CR2032", "temp_c": 23},
    # Design case for P-2: firmware caps the heater at one 1 s pulse per 4 h (see results.md).
    "basement 0 °C, CR2032 (P-2: >= 1 y)": {**_base, "battery": "CR2032", "temp_c": 0, "heater_s": 14400.0,
                                            "limit_years": 1.0},
    "basement 0 °C, heater every hour": {**_base, "battery": "CR2032", "temp_c": 0},
    "basement 0 °C, LEDs left on": {**_base, "battery": "CR2032", "temp_c": 0, "led_on_s": None},
    "basement 0 °C, advertise every 1 s": {**_base, "battery": "CR2032", "temp_c": 0, "adv_s": 1.0},
    "outdoor -21 °C, CR2032": {**_base, "battery": "CR2032", "temp_c": -21, "heater_s": 0},
    "outdoor -21 °C, L91 AA": {**_base, "battery": "L91 AA", "temp_c": -21, "heater_s": 0},
}
