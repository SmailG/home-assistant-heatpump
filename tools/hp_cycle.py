"""hp_cycle.py: the ideal-cycle (R290) maths behind hp_analyse.py's `cycle` command and the `window` columns `ideal` / `of ideal`.

Pure functions; CoolProp is imported lazily, inside `load()`, so every other hp_analyse subcommand runs under a plain `python3 -I`.
CoolProp lives in the repo's .venv: `.venv/bin/python -I tools/hp_analyse.py cycle FROM TO` (setup: `uv venv .venv && uv pip install -p .venv -r tools/requirements.txt`).

One sample (a 30 s grid row), all temperatures in degC:
  Te    evaporating temperature = sensor.heat_pump_low_pressure_saturation (R290 saturation temperature of the low-pressure sensor, integer degC)
  Tc    condensing temperature = water outlet + CONDENSING_APPROACH_K. ASSUMED: the pump has no high-pressure sensor.
  state 1  suction: saturated-vapour pressure Pe(Te), temperature max(suction gas, Te + SUCTION_MARGIN_K) (a gas at the saturation point is ambiguous)
  state 2s isentropic compression from state 1 to Pc(Tc); t2s = its temperature
  state 3  condenser liquid at Pc, temperature min(condenser liquid sensor, Tc - LIQUID_MARGIN_K)
  ideal_cop = (h2s - h3) / (h2s - h1)      heat delivered per unit of compressor work in the isentropic cycle with these states
  carnot    = Tc / (Tc - Te) in kelvin
A sample is SKIPPED (returned as None, counted by the caller, never given a value) when an input is missing or Tc <= Te + MIN_LIFT_K, or when
CoolProp cannot evaluate it (ValueError, e.g. a corrupt sensor reading outside the fluid's range).
The discharge sensor reads at or below t2s, so no compressor efficiency is derived from it (findings 2026-12-08 14:45).
"""
import statistics as st

K = 273.15
FLUID = "R290"
CONDENSING_APPROACH_K = 2.0  # ASSUMED: condensing temperature = water outlet + this; there is no high-pressure sensor
SUCTION_MARGIN_K = 0.5
LIQUID_MARGIN_K = 0.2
MIN_LIFT_K = 1.0  # smallest Tc - Te the cycle is evaluated at
ATM_BAR = 1.01325  # absolute minus gauge, for the low-pressure sensor check
NEEDS_VENV = "needs .venv"  # printed in place of a number when CoolProp is missing: an explicit absence, not a fallback value
VENV_HINT = ".venv/bin/python -I tools/hp_analyse.py"
INPUTS = ("low_pressure_saturation", "water_outlet", "suction_gas", "cooling_coil_condenser_liquid")


class CoolPropMissing(Exception):
    pass


def load():
    """PropsSI, imported on first use."""
    try:
        from CoolProp.CoolProp import PropsSI
    except ImportError as e:
        raise CoolPropMissing("CoolProp is not importable") from e
    return PropsSI


def available():
    try:
        load()
    except CoolPropMissing:
        return False
    return True


def sat_pressure_bar_abs(te_c):
    """Saturated-vapour pressure of R290 at te_c, bar absolute; None where CoolProp cannot evaluate it (ValueError)."""
    props = load()
    try:
        return props("P", "T", te_c + K, "Q", 1, FLUID) / 1e5
    except ValueError:
        return None


def pressure_check(samples):
    """Is sensor.heat_pump_low_pressure gauge or absolute bar? samples = [(t, row)]. Returns (n, median of low_pressure minus the gauge
    saturation pressure at low_pressure_saturation, the same against the absolute pressure, samples not evaluable). The sensor is gauge bar
    floored to whole bars, so the gauge difference sits about half a bar below 0 and the absolute one about one atmosphere lower still."""
    d_abs, bad = [], 0
    for _, r in samples:
        lp, te = r.get("low_pressure"), r.get("low_pressure_saturation")
        sat = None if lp is None or te is None else sat_pressure_bar_abs(te)
        if sat is None:
            bad += 1
        else:
            d_abs.append(lp - sat)
    if not d_abs:
        return 0, None, None, bad
    return len(d_abs), st.median(d_abs) + ATM_BAR, st.median(d_abs), bad


def ideal_cycle(te_c, water_out_c, suction_c, liquid_c, approach_k=CONDENSING_APPROACH_K):
    """dict(te, tc, ideal_cop, carnot, t2s) for one sample, or None when it is skipped (see the module docstring)."""
    if None in (te_c, water_out_c, suction_c, liquid_c):
        return None
    tc = water_out_c + approach_k
    if tc <= te_c + MIN_LIFT_K:
        return None
    props = load()
    try:
        te_k, tc_k = te_c + K, tc + K
        pe, pc = (props("P", "T", x, "Q", 1, FLUID) for x in (te_k, tc_k))
        t1 = max(suction_c + K, te_k + SUCTION_MARGIN_K)
        h1, s1 = props("H", "P", pe, "T", t1, FLUID), props("S", "P", pe, "T", t1, FLUID)
        h2s, t2s = props("H", "P", pc, "S", s1, FLUID), props("T", "P", pc, "S", s1, FLUID) - K
        h3 = props("H", "P", pc, "T", min(liquid_c + K, tc_k - LIQUID_MARGIN_K), FLUID)
    except ValueError:
        return None
    return {"te": te_c, "tc": tc, "ideal_cop": (h2s - h3) / (h2s - h1), "carnot": tc_k / (tc_k - te_k), "t2s": t2s}


def evaluate(samples):
    """samples = [(t, row)] of compressor-on grid rows. Returns ([(t, row, cycle)], skipped). A sample without a power or a heat reading
    is skipped too: the weighted figures need both."""
    load()  # missing CoolProp must raise here, not only for the first sample that gets past the input checks
    out, skipped = [], 0
    for t, r in samples:
        c = ideal_cycle(*(r.get(k) for k in INPUTS))
        if c is None or r.get("electrical_power") is None or r.get("heat_output") is None:
            skipped += 1
        else:
            out.append((t, r, c))
    return out, skipped


def ideal_kwh(cycles, dt):
    """kWh of heat the electricity used in these samples would have bought in the ideal cycle: sum of power(W) * ideal_cop * dt(s)."""
    return sum(r["electrical_power"] * c["ideal_cop"] * dt for _, r, c in cycles) / 3.6e6


def summarise(cycles, dt):
    """Figures for a set of evaluated compressor-on samples (None for an empty set). measured_cop and of_ideal use the same samples."""
    if not cycles:
        return None
    el = sum(r["electrical_power"] for _, r, _ in cycles) * dt / 3.6e6
    heat = sum(r["heat_output"] for _, r, _ in cycles) * dt / 3600
    ideal = ideal_kwh(cycles, dt)
    return {"n": len(cycles), "te": st.median(c["te"] for _, _, c in cycles), "tc": st.median(c["tc"] for _, _, c in cycles),
            "ideal_med": st.median(c["ideal_cop"] for _, _, c in cycles), "ideal_w": ideal / el,
            "measured_cop": heat / el, "of_ideal": heat / ideal}
