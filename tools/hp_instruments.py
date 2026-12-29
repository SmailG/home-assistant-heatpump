"""Pure functions behind three subcommands of hp_analyse.py. No recorder access; rows = [(t, {key: value})] on the 30 s grid.

  instruments  what each reading is made of: flow against the pump's own signal, power against volts x amps, outlet - inlet against the cooling rate
  running      what the pump does while it runs, by outside band: speed, power, heat, water
  degreeday    electricity per degree-day, day by day, with no heat reading in it

Why (findings 2026-12-28 and 12-29): "the flow is measured", "the water is 45 to 48 C at 7 C outside" and "it goes under 2 kW" were each said from
memory or from a one-off script, and each was wrong or unchecked.
"""
import statistics as st

BLOCK_S = 300            # mean blocks: one of flow / pump signal is smoothed by the board, so single rows scatter (12-29)
HZ_BINS = ((30, 35), (35, 40), (40, 45), (45, 50), (50, 60), (60, 80))
CABLE_W = 60             # an off sample at or above it has the base-plate cable on (hp_analyse.OFF_HEATER_W is this)
RATE_SPAN_ROWS = 5       # cooling rate over +- 2.5 min
RATE_MIN_AGE = 8         # min since the stop: the condenser's heat is out of the water by then
RATE_EDGES = (-0.35, -0.25, -0.15, -0.05, 0.05)  # K/min
BUS_MIN = 10             # replies a minute: the bus is live
RUN_AGE_MIN = 10         # `running`: minutes of the run left out (start transient)
DAY_HOURS = 20           # a day counts with this many usable hours
MAX_HOUR_KWH = 12        # the unit cannot draw it in an hour (5.8 kW maximum input on its label); more, or under 0, is a jump of the meter
MIN_BLOCKS, MIN_ROWS = 6, 20  # fewer flow blocks / grid rows are named, not tabled


def have(r, *keys):
    return all(r.get(k) is not None for k in keys)


def corr(x, y):
    mx, my = st.mean(x), st.mean(y)
    d = (sum((a - mx) ** 2 for a in x) * sum((b - my) ** 2 for b in y)) ** 0.5
    return sum((a - mx) * (b - my) for a, b in zip(x, y)) / d if d else None


def flow_blocks(rows):
    """{pump command %: [(pump signal, flow), ...]}, one pair per full BLOCK_S in which the command held and the water flowed throughout."""
    blocks = {}
    for t, r in rows:
        blocks.setdefault(t // BLOCK_S, []).append(r)
    step = rows[1][0] - rows[0][0] if len(rows) > 1 else BLOCK_S
    out = {}
    for b in sorted(blocks):
        v = blocks[b]
        if len(v) * step < BLOCK_S or not all(have(r, "pump_target", "pump_actual", "water_flow") and r["water_flow"] > 0.3 for r in v):
            continue
        if len({r["pump_target"] for r in v}) == 1:
            out.setdefault(v[0]["pump_target"], []).append((st.mean(r["pump_actual"] for r in v), st.mean(r["water_flow"] for r in v)))
    return out


def flow_scale(pairs):
    """flow = k x signal over the blocks: k, the residual's sd in % of the mean flow, and the correlation with a control (the blocks shifted by a third)."""
    x, y = [p[0] for p in pairs], [p[1] for p in pairs]
    if not sum(x):
        return None
    k, cut = sum(y) / sum(x), len(x) // 3
    return dict(n=len(x), flow=st.mean(y), k=k, resid=100 * st.pstdev([b - k * a for a, b in pairs]) / st.mean(y),
                r=corr(x, y), control=corr(x[cut:], y[:len(y) - cut]) if cut else None)


def power_label(r):
    hz = r["compressor_frequency"]
    if hz == 0:
        return "off, cable on" if r["electrical_power"] >= CABLE_W else "off"
    return next((f"{lo}-{hi - 1} Hz" for lo, hi in HZ_BINS if lo <= hz < hi), None)


def power_factors(rows):
    """{label: [(W, A, W / (3 x V x A))]}; rows without current (DP 1 off) are left out."""
    out = {}
    for _, r in rows:
        if not have(r, "compressor_frequency", "electrical_power", "machine_current", "supply_voltage") or r["machine_current"] <= 0 or r["supply_voltage"] <= 0:
            continue
        lab = power_label(r)
        if lab:
            out.setdefault(lab, []).append((r["electrical_power"], r["machine_current"], r["electrical_power"] / (3 * r["supply_voltage"] * r["machine_current"])))
    return out


def split_by_rate(rows, stops, bus_key, skip=lambda t: False):
    """Raw outlet - inlet with the compressor off against the cooling rate of the inlet: [(rate K/min, split K, inlet C, stop start)]. Bus rows with the
    circulation on, from RATE_MIN_AGE, the rate's whole span inside the same stop. skip(t) drops a time (after a defrost)."""
    at = {t: i for i, (t, _) in enumerate(rows)}
    out = []
    for p in stops:
        first, end = p["start"], p["start"] + 60 * p["minutes"]
        i = at.get(first)
        while i is not None and i < len(rows) and rows[i][0] < end:
            t, r = rows[i]
            a, b = i - RATE_SPAN_ROWS, i + RATE_SPAN_ROWS
            if (t - first >= 60 * RATE_MIN_AGE and b < len(rows) and rows[b][0] < end and not skip(t) and have(r, "water_flow", "water_outlet", "water_inlet")
                    and r["water_flow"] >= 1 and all((rows[j][1].get(bus_key) or 0) >= BUS_MIN for j in (a, i, b)) and have(rows[a][1], "water_inlet") and have(rows[b][1], "water_inlet")):
                rate = (rows[b][1]["water_inlet"] - rows[a][1]["water_inlet"]) / ((rows[b][0] - rows[a][0]) / 60)
                out.append((rate, r["water_outlet"] - r["water_inlet"], r["water_inlet"], first))
            i += 1
    return out


def rate_bins(points):
    """The points by cooling rate, fastest first: [(label, points)]; warming faster than the last edge is left out (the print counts it)."""
    lows = (float("-inf"),) + RATE_EDGES[:-1]
    out = []
    for lo, hi in zip(lows, RATE_EDGES):
        v = [p for p in points if lo <= p[0] < hi]
        out.append((f"under {hi:+.2f}" if lo == float("-inf") else f"{lo:+.2f} to {hi:+.2f}", v))
    return out


def running_rows(rows, runs, skip=lambda t: False, width=2):
    """{outside band's lower edge: [row, ...]} for compressor-on rows from RUN_AGE_MIN of their run on. runs = [(start, stop)]."""
    out, j = {}, 0
    for t, r in rows:
        while j < len(runs) and t >= runs[j][1]:
            j += 1
        if j == len(runs):
            break
        if t < runs[j][0] + 60 * RUN_AGE_MIN or skip(t) or not have(r, "ambient", "water_outlet", "water_inlet", "electrical_power", "heat_output", "compressor_frequency"):
            continue
        out.setdefault(int(r["ambient"] // width * width), []).append(r)
    return out


def quantile(v, f):
    return sorted(v)[min(len(v) - 1, int(f * len(v)))]


def degree_days(energy, room, outside, day_of):
    """energy = {hour: meter total kWh at the hour's end}, room = {hour: mean C}, outside = {source: {hour: mean C}}. An hour counts with the previous
    hour's total and a room value; a day needs DAY_HOURS of them, and a source its own DAY_HOURS. Returns ([(day, hours, room, kWh a day,
    {source: (outside, kWh per degree-day, hours)})], [days left out because the meter jumped])."""
    days, jumped = {}, []
    for h in sorted(energy):
        if h - 3600 in energy and h in room:
            days.setdefault(day_of(h), []).append((h, energy[h] - energy[h - 3600], room[h]))
    out = []
    for d, v in days.items():
        if any(not 0 <= k <= MAX_HOUR_KWH for _, k, _ in v):
            jumped.append(d)
            continue
        if len(v) < DAY_HOURS:
            continue
        cols = {}
        for src, o in outside.items():
            w = [(k, r, o[h]) for h, k, r in v if h in o]
            dd = sum(r - t for _, r, t in w) / 24
            if len(w) >= DAY_HOURS and dd > 0:
                cols[src] = (st.mean(t for _, _, t in w), sum(k for k, _, _ in w) / dd, len(w))
        out.append((d, len(v), st.mean(r for _, _, r in v), sum(k for _, k, _ in v) / len(v) * 24, cols))
    return out, jumped


def carried_hourly(changes, hours, max_age=4 * 3600):
    """Mean of a change-only series over each hour from its value every 5 min; an hour with a value older than max_age (or none) is absent."""
    out, i, cur = {}, 0, None
    for h in sorted(hours):
        v = []
        for m in range(0, 3600, 300):
            while i < len(changes) and changes[i][0] <= h + m:
                cur, i = changes[i], i + 1
            if cur is None or h + m - cur[0] > max_age:
                break
            v.append(cur[1])
        if len(v) == 12:
            out[h] = st.mean(v)
    return out


def print_instruments(rows, stops, bus_key, skip):
    print("flow against the pump's own signal, 5 min means (bus and Tuya rows)")
    print(f"{'command %':>9} {'blocks':>6} {'flow m3/h':>9} {'flow / signal':>13} {'residual %':>10} {'corr':>6} {'control':>7}")
    thin, f = [], lambda v: f"{v:.2f}" if v is not None else "-"
    for cmd, pairs in sorted(flow_blocks(rows).items()):
        s = flow_scale(pairs) if len(pairs) >= MIN_BLOCKS else None
        if s is None:
            thin.append(f"{cmd:.0f} % ({len(pairs)})")
            continue
        print(f"{cmd:9.0f} {s['n']:6} {s['flow']:9.2f} {s['k']:13.5f} {s['resid']:10.2f} {f(s['r']):>6} {f(s['control']):>7}")
    if thin:
        print(f"# not tabled, under {MIN_BLOCKS} blocks or no pump signal: {', '.join(thin)}")
    print("# steady values always give a small residual: that alone shows nothing. corr near 1 with control near 0 = the two move together, one is made from the other; corr low = "
          "undetermined, never 'two signals'. control = the blocks shifted by a third; both drift over many days, so read it on a window of hours. 2026-12-29: flow = 0.0567 x "
          "signal at every command, so the m3/h is the pump's own estimate; makers state about 10 to 20 % for one")
    print(f"\n{'power':14} {'n':>6} {'W':>6} {'A':>5} {'W/(3VA)':>8}   medians")
    pf = power_factors(rows)
    for lab in ["off", "off, cable on"] + [f"{lo}-{hi - 1} Hz" for lo, hi in HZ_BINS]:
        if pf.get(lab):
            print(f"{lab:14} {len(pf[lab]):6} " + "{:6.0f} {:5.1f} {:8.3f}".format(*(st.median(x[j] for x in pf[lab]) for j in range(3))))
    print(f"# speeds outside {HZ_BINS[0][0]} to {HZ_BINS[-1][1] - 1} Hz are not in it. A ratio that moves with the load = the power is not volts x amps x a constant. A step of the running ratio between two windows "
          "(a firmware update) = the power or the current reading changed. Off, the ratio is a few %: a draw of tens of W is uncertain there")
    print(f"\n{'inlet, K/min':16} {'n':>6} {'stops':>5} {'inlet C':>7} {'out - in K':>10}   compressor off, minute {RATE_MIN_AGE} on, bus rows, means")
    points = split_by_rate(rows, stops, bus_key, skip)
    binned = rate_bins(points)
    for lab, v in binned:
        if v:
            print(f"{lab:16} {len(v):6} {len({x[3] for x in v}):5} {st.mean(x[2] for x in v):7.1f} {st.mean(x[1] for x in v):10.2f}")
    print(f"# {len(points) - sum(len(v) for _, v in binned)} warming rows left out. The sensors' own offset is the row at steady water; faster cooling adds to it. Compressor off only: no ground for changing C10 by itself")


def print_running(rows, runs, skip):
    d, thin = running_rows(rows, runs, skip), []
    print(f"{'outside C':>10} {'min':>6} {'Hz':>4} {'W':>6} {'W p5':>6} {'heat kW':>7} {'COP':>5} {'outlet C':>8} {'p10':>5} {'p90':>5} {'inlet C':>7}")
    for b in sorted(d):
        v = d[b]
        if len(v) < MIN_ROWS:
            thin.append(f"{b}..{b + 2} ({len(v) / 2:.0f} min)")
            continue
        m = lambda k: st.mean(r[k] for r in v)
        out, w = [r["water_outlet"] for r in v], [r["electrical_power"] for r in v]
        print(f"{b:4}..{b + 2:<4} {len(v) / 2:6.0f} {m('compressor_frequency'):4.0f} {m('electrical_power'):6.0f} {quantile(w, .05):6.0f} {m('heat_output'):7.1f} "
              f"{1000 * m('heat_output') / m('electrical_power'):5.2f} {m('water_outlet'):8.1f} {quantile(out, .1):5.1f} {quantile(out, .9):5.1f} {m('water_inlet'):7.1f}")
    if thin:
        print(f"# not tabled, under {MIN_ROWS // 2} min: {', '.join(thin)}")
    print(f"# compressor on, from minute {RUN_AGE_MIN} of a run, 20 min from a defrost's onset left out (an onset before FROM is not seen); means of the grid rows (W p5, outlet p10 / p90: "
          "quantiles). COP and heat are the board's; they are not whole-run figures (`window` is)")


def print_degreeday(days, jumped, sources):
    print(f"{'':>6} {'':>5} {'':>6} {'':>7} | " + " | ".join(f"{s:^19}" for s in sources))
    print(f"{'day':>6} {'hours':>5} {'room C':>6} {'kWh/day':>7} | " + " | ".join(f"{'outside':>7} {'kWh/dd':>10} " for _ in sources))
    for d, n, r, k, cols in days:
        cells = [f"{cols[s][0]:7.1f} {cols[s][1]:10.2f}{'*' if cols[s][2] < n else ' '}" if s in cols else f"{'-':>7} {'-':>10} " for s in sources]
        print(f"{d:>6} {n:5} {r:6.1f} {k:7.1f} | " + " | ".join(cells))
    if jumped:
        print(f"# LEFT OUT, the meter total jumped (an hour under 0 or over {MAX_HOUR_KWH} kWh): {', '.join(jumped)}")
    print(f"# kWh/dd = electricity / (room - outside) summed over the hours; kWh/day scaled to 24 h; under {DAY_HOURS} usable hours a day is absent and a source reads '-'; * = the source lacks some hours of "
          "the day. No heat reading in it, but wind, sun, a warming or cooling house and the lower COP of colder air are, and the heat the house takes per degree moved by about 15 % (12-29): never a proof of "
          "efficiency by itself. The service misses local cold (12-08: 1.2 against the probe's night of -6); the probe read high in sun with the fan off until it was moved on 12-08 12:54")


def selftest(chk, off_periods, runs):
    """Cases for hp_analyse.py selftest. off_periods / runs are the caller's, so the stop and run boundaries are the real ones."""
    near = lambda a, b, tol=1e-6: a is not None and abs(a - b) <= tol
    # flow: k found, a held command only, still water and a short block left out
    wave = [30 + (i * 7 % 11) / 10 for i in range(12)]
    R = [(300 * b + 30 * i, {"pump_target": 80, "pump_actual": s + (i % 2) * .4 - .2, "water_flow": .05 * s}) for b, s in enumerate(wave) for i in range(10)]
    R += [(3600 + 30 * i, {"pump_target": 80 if i < 5 else 70, "pump_actual": 30, "water_flow": 1.5}) for i in range(10)]
    R += [(3900 + 30 * i, {"pump_target": 0, "pump_actual": 0, "water_flow": 0}) for i in range(10)] + [(4200, {"pump_target": 80, "pump_actual": 30, "water_flow": 1.5})]
    f = flow_blocks(R)
    chk("instruments: 12 full blocks at 80 %; a block with two commands, still water and a one-row block are out", set(f) == {80} and len(f[80]) == 12)
    s = flow_scale(f[80])
    chk("instruments: flow = 0.05 x signal is found with no residual although single rows scatter", near(s["k"], .05) and s["resid"] < 1e-6 and near(s["r"], 1) and s["control"] < .6)
    x = flow_scale([(30, 1.5), (31, 1.4), (32, 1.6), (33, 1.3), (30, 1.7), (31, 1.5)])
    chk("instruments: an independent flow keeps a residual", near(x["k"], 9 / 187) and near(x["resid"], 11.02, .01) and x["r"] < .5 and near(x["flow"], 1.5))
    y = flow_scale([(30 + i * 5 % 7 / 100, 1.7 + i * 3 % 5 / 1000) for i in range(35)])
    chk("instruments: two independent steady signals have a tiny residual and no correlation: the residual alone shows nothing", y["resid"] < .5 and abs(y["r"]) < .3)
    chk("instruments: a silent pump signal gives no scale instead of a crash", flow_scale([(0, 1.5)] * 6) is None)
    chk("instruments: water under 0.3 m3/h and a missing signal make no block", not flow_blocks([(30 * i, {"pump_target": 80, "pump_actual": 5, "water_flow": .2}) for i in range(10)])
        and not flow_blocks([(30 * i, {"pump_target": 80, "pump_actual": None, "water_flow": 1.5}) for i in range(10)]))
    # power
    P = lambda hz, w, a, v=230: (0, {"compressor_frequency": hz, "electrical_power": w, "machine_current": a, "supply_voltage": v})
    p = power_factors([P(34, 2346, 4), P(35, 2346, 4), P(0, 23, 1), P(0, 60, 1), P(0, 0, 0), P(90, 5000, 8), P(34, None, 4), P(34, 100, 1, 0)])
    chk("instruments: power over 3 x V x A by speed; off split at 60 W; no current, no voltage, a missing power and a speed above the bins are out",
        {k: len(v) for k, v in p.items()} == {"30-34 Hz": 1, "35-39 Hz": 1, "off": 1, "off, cable on": 1} and near(p["30-34 Hz"][0][2], 2346 / 2760))
    # split against the cooling rate: run 0..600 s, stop to 3600 s, run to 4200 s; the inlet cools 0.2 K/min
    def row(t, bus=20, flow=1.8):
        inlet = 40 - .2 * max(0, t - 600) / 60
        return t, {"compressor_frequency": 0 if 600 <= t < 3600 else 35, "water_inlet": inlet, "water_outlet": inlet + .5, "water_flow": flow, "bus": bus}
    W = [row(t) for t in range(0, 4200, 30)]
    v = split_by_rate(W, off_periods(W), "bus")
    chk("instruments: split points run from minute 8 to 2.5 min before the next start", len(v) == 79 and near(v[0][2], 40 - .2 * 8) and near(v[-1][2], 40 - .2 * 47))
    chk("instruments: the rate is K a minute, negative when cooling", all(near(q[0], -.2) and near(q[1], .5) for q in v))
    chk("instruments: Tuya rows, still water and a skipped time give no point",
        not split_by_rate([row(t, bus=9) for t in range(0, 4200, 30)], off_periods(W), "bus") and not split_by_rate([row(t, flow=.9) for t in range(0, 4200, 30)], off_periods(W), "bus")
        and not split_by_rate(W, off_periods(W), "bus", lambda t: True))
    T = [(t, {**r, "water_inlet": 31 if t < 1800 else 30.6, "bus": 9 if t < 1800 else 20}) for t, r in W]
    chk("instruments: the step where the bus takes over from Tuya is no cooling", {q[0] for q in split_by_rate(T, off_periods(T), "bus")} == {0})
    chk("instruments: a next run starting under 2.5 min before the end of the data is no crash", len(split_by_rate(W[:122], off_periods(W[:122]), "bus")) == 79)
    N = [(t, {**r, "water_outlet": None if t == 1800 else r["water_outlet"], "water_inlet": None if t == 2400 else r["water_inlet"]}) for t, r in W]
    chk("instruments: a missing outlet costs its row, a missing inlet its own and the two spans on it", len(split_by_rate(N, off_periods(N), "bus")) == 79 - 1 - 3)
    b = rate_bins([(x, 1, 1, 1) for x in (-9, -.35, -.255, -.25, -.155, -.15, -.055, -.05, .04, .05)])
    chk("instruments: rate bins take their lower edge, warming is out", [len(q) for _, q in b] == [1, 2, 2, 2, 2] and b[0][0] == "under -0.35" and b[4][0] == "-0.05 to +0.05")
    # running: the first 10 min and a stop are out, the band takes its lower edge
    G = [(t, {"compressor_frequency": 35 if t < 1200 else 0, "ambient": 1.9 if t < 900 else 2, "water_outlet": 45, "water_inlet": 41, "electrical_power": 2400, "heat_output": 6}) for t in range(0, 1800, 30)]
    d = running_rows(G, runs(G))
    chk("running: rows from minute 10 of the run to its stop, by 2 K band", {k: len(q) for k, q in d.items()} == {0: 10, 2: 10})
    chk("running: a row without a heat reading is out", sum(map(len, running_rows([(t, {**r, "heat_output": None if t == 750 else 6}) for t, r in G], runs(G)).values())) == 19)
    chk("running: -1.5 C is in the band from -2", set(running_rows([(t, {**r, "ambient": -1.5}) for t, r in G], runs(G))) == {-2})
    chk("running: a skipped time is out", not running_rows(G, runs(G), lambda t: True))
    chk("running: a second run starts its own 10 min", sum(map(len, running_rows(G + [(t + 1800, r) for t, r in G], [(0, 1200), (1800, 3000)]).values())) == 40)
    chk("quantile: p5 and p90 of 0..99", quantile(range(99, -1, -1), .05) == 5 and quantile(range(99, -1, -1), .9) == 90 and quantile([3], .9) == 3)
    # degree-days: day 0 has 24 h, day 1 20 h, day 2 19 h; 1 kWh an hour, room 24, outside 0 (a) and 12 (b)
    E = {h: h / 3600 for h in [-3600 + 3600 * i for i in range(1 + 24 + 20)] + [2 * 86400 + 3600 * i for i in range(20)]}
    R, dof = {h: 24 for h in E}, lambda h: h // 86400
    t, bad = degree_days(E, R, {"a": {h: 0 for h in E}, "b": {h: 12 for h in E}}, dof)
    chk("degreeday: 24 kWh over 24 K is 1.00, over 12 K 2.00; 20 h scale to 24 and keep the ratio; 19 h are absent", bad == [] and [(d, n, r, k, c["a"], c["b"]) for d, n, r, k, c in t] ==
        [(0, 24, 24, 24, (0, 1, 24), (12, 2, 24)), (1, 20, 24, 24, (0, 1, 20), (12, 2, 20))])
    t, _ = degree_days({h: v for h, v in E.items() if h != 3600}, R, {"a": {h: 0 for h in E}}, dof)
    chk("degreeday: an hour whose previous total is missing is not counted as the jump over the gap", t[0][1] == 22 and near(t[0][4]["a"][1], 1))
    t, _ = degree_days(E, R, {"a": {h: 0 for h in E if h >= 86400}, "b": {h: 12 for h in E if h != 7200}, "w": {h: 30 for h in E}, "s": {h: 0 for h in E if h < 19 * 3600}}, dof)
    chk("degreeday: a day stands without a source; a source with 23 of 24 h counts its own hours, one with 19 gives no figure; warmer outside than in gives no figure",
        set(t[0][4]) == {"b"} and t[0][4]["b"][2] == 23 and near(t[0][4]["b"][1], 2) and set(t[1][4]) == {"a", "b"})
    for size in (-700, 700):
        t, bad = degree_days({h: v + (size if h >= 36000 else 0) for h, v in E.items()}, R, {"a": {h: 0 for h in E}}, dof)
        chk(f"degreeday: a meter jump of {size} kWh takes its day out by name", bad == [0] and [x[0] for x in t] == [1])
    c = carried_hourly([(0, 1.0), (1800, 3.0)], [0, 3600, 14400, 18000])
    chk("carried_hourly: the mean within the hour, carried on, absent once older than 4 h", c == {0: 2.0, 3600: 3.0})
    chk("carried_hourly: nothing before the first value", carried_hourly([(7200, 1.0)], [0]) == {})
