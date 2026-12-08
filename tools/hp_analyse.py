#!/usr/bin/env python3
"""hp_analyse.py: the one source of every operating figure reported about the heat pump.

Why: between 2026-12-04 and 12-07 several figures (pinned superheat, defrost onsets, defrost rate) were
computed by ad-hoc scripts with differing definitions and had to be corrected. This tool fixes the
definitions in one place, prints what it dropped, errors on an empty entity, and reads the live
parameter values from config/heatpump_param_timeline.csv instead of hand-typed constants.

Usage (from the repo root; the recorder is read over ssh, read-only):
  tools/hp_analyse.py runs     FROM TO        one line per compressor run (phases, valve, superheat, heat)
  tools/hp_analyse.py phases   FROM TO [--by day|period]   superheat / heat / power by phase
  tools/hp_analyse.py defrosts FROM TO        onsets (compressor on + coil jump or valve >= 440), rate per compressor-hour
  tools/hp_analyse.py daily    FROM TO        starts/h, run/off minutes, kWh/degree-day, room, probe/coil at the floor
  tools/hp_analyse.py window   FROM TO        one line: electricity and heat kWh integrated over the window (all samples, and compressor-on
                                             only), kWh electricity per kWh heat, starts/h, boost share: the figure that compares two
                                             settings over whole runs, boost and off periods included. Align FROM and TO to run starts.
  tools/hp_analyse.py starts   FROM TO        band map: each run start with the probe reading, the valve's first opening (60 s in) and A17 in force
  tools/hp_analyse.py boost    FROM TO        boost samples (>= 64 Hz, valve < 440) by valve bucket x minutes since the last defrost onset: n, COP, SH, discharge
  tools/hp_analyse.py rises    FROM TO        mid-run rises (>= 55 Hz after the run first reached the floor) and what followed within 15 min
                                             (defrost onset / stop / continues), then every defrost onset classed by what preceded it
  tools/hp_analyse.py raw      FROM TO        the 30 s grid, for reading a run by eye before reporting a surprise
  tools/hp_analyse.py selftest                predicate controls on synthetic data (must print "selftest: all passed")
  tools/hp_analyse.py live-controls           known real cases (12-07 15:33 counts as a defrost, 17:35 does not)
FROM/TO are CET, "YYYY-MM-DD HH:MM". Add --cache to reuse a pull made in this session.

Definitions (all figures in the findings log cite this tool and these):
  grid           30 s, last value carried forward, built from recorder state changes
  compressor on  frequency > 0 at this sample AND at the next (drops the stop transient)
  run            contiguous compressor-on samples; start = first on sample, stop = first off sample
  boost          on, frequency >= 60
  floor          on, |frequency - floor(t)| <= 3        floor(t) from the timeline (R12)
  pinned         floor and valve <= limit(t) + 2        limit(t) = max(band limit, global_min) from the timeline
  descent        floor and valve > limit(t) + 2 and valve < 400; in `runs` the start-up ramp's floor-band samples before the initial boost are dropped
                 and descent minutes are a sample count, not a span (12-08 12:00); `phases` is not run-aware and may hold a few ramp samples at 36-38 Hz
  defrost onset  compressor on AND (coil jumps >= 15 K within 2 min, or valve >= 440); a new onset needs > 20 min
                 since the last. Valve >= 400 with the compressor off is the shutdown stroke and is NOT a defrost.
  post-defrost   20 min after an onset, excluded from phase statistics (the recovery is not a phase)
  bad sample     |superheat| > 50, |temperature| > 150, dropped and counted
"""
import csv, datetime as dt, hashlib, os, pathlib, statistics as st, subprocess, sys

REPO = pathlib.Path(__file__).resolve().parent.parent
TIMELINE = REPO / "config" / "heatpump_param_timeline.csv"
CACHE = pathlib.Path(os.environ.get("HP_CACHE", "/private/tmp/claude-501/s/219739864186/scratchpad/hp_cache"))
DB = "/srv/nvme/docker-apps/homeassistant/config/home-assistant_v2.db"
CET = dt.timezone(dt.timedelta(hours=1))
GRID = 30
ENTITIES = ["compressor_frequency", "main_eev", "suction_superheat", "evaporator_coil", "ambient",
            "heat_output", "electrical_power", "discharge_minus_outlet", "discharge_gas", "water_inlet", "curve_target", "fault_code"]
BOOST_HZ, FLOOR_TOL, PIN_TOL, DEFROST_VALVE, COIL_JUMP, POST_DEFROST, NEW_ONSET_GAP = 60, 3, 2, 440, 15, 1200, 1200
OPTIONAL = {"curve_target"}  # display only; missing before P22 was switched on (12-04 09:06)


def ts(s):
    return dt.datetime.strptime(s, "%Y-%m-%d %H:%M").replace(tzinfo=CET).timestamp()


def cet(t, fmt="%m-%d %H:%M"):
    return dt.datetime.fromtimestamp(t, CET).strftime(fmt)


# ---------- loader ----------
def pull(a, b, entities, cache=False):
    """Recorder state changes for [a-1h, b] over ssh (read-only). Errors if any entity returns no rows."""
    key = hashlib.sha1(f"{a}|{b}|{','.join(entities)}".encode()).hexdigest()[:12]
    CACHE.mkdir(parents=True, exist_ok=True)
    f = CACHE / f"{key}.txt"
    if not (cache and f.exists()):
        ids = ",".join(f'\\"sensor.heat_pump_{e}\\"' for e in entities)
        q = (f'select m.entity_id, s.last_updated_ts, s.state from states s join states_meta m on m.metadata_id=s.metadata_id '
             f'where m.entity_id in ({ids}) and s.state not in (\\"unknown\\",\\"unavailable\\") '
             f'and s.last_updated_ts between {a - 3600} and {b} '
             # plus the last value before the window for each entity, so a slow-changing one (fault_code) is carried in
             f'union all select m.entity_id, s.last_updated_ts, s.state from states_meta m join states s on s.state_id = '
             f'(select s2.state_id from states s2 where s2.metadata_id = m.metadata_id and s2.last_updated_ts < {a - 3600} '
             f'and s2.state not in (\\"unknown\\",\\"unavailable\\") order by s2.last_updated_ts desc limit 1) '
             f'where m.entity_id in ({ids}) order by 2')
        out = subprocess.run(["ssh", "-o", "ConnectTimeout=15", "odroid",
                              f'sqlite3 -separator "|" "file:{DB}?mode=ro" "{q}"'], capture_output=True, text=True)
        if out.returncode != 0:
            sys.exit(f"recorder pull failed: {out.stderr.strip()[:200]}")
        f.write_text(out.stdout)
    S, bad = {e: [] for e in entities}, 0
    for line in f.read_text().splitlines():
        p = line.split("|")
        if len(p) != 3:
            continue
        e = p[0].replace("sensor.heat_pump_", "")
        try:
            v = float(p[2])
        except ValueError:
            continue
        if (e == "suction_superheat" and abs(v) > 50) or (e in ("evaporator_coil", "ambient", "water_inlet") and abs(v) > 150):
            bad += 1
            continue
        S[e].append((float(p[1]), v))
    empty = [e for e in entities if not S[e] and e not in OPTIONAL]
    if empty:
        sys.exit(f"ERROR: no rows for {empty} in {cet(a)}..{cet(b)}; check the entity names (states_meta)")
    for e in OPTIONAL:
        if e in entities and not S[e]:
            print(f"# note: no {e} rows in this window (the curve sensor exists since 12-04 09:06); shown as -")
    print(f"# window {cet(a)}..{cet(b)} CET; rows: " + ", ".join(f"{e} {len(S[e])}" for e in entities) +
          f"; bad samples dropped {bad}; last data {cet(max(S[e][-1][0] for e in entities if S[e]), '%m-%d %H:%M:%S')}")
    return S


def grid(S, a, b):
    """30 s grid of all series, last value carried forward."""
    idx, cur, rows = {k: 0 for k in S}, {k: None for k in S}, []
    for t in range(int(a), int(b), GRID):
        for k in S:
            while idx[k] < len(S[k]) and S[k][idx[k]][0] <= t:
                cur[k] = S[k][idx[k]][1]
                idx[k] += 1
        rows.append((t, dict(cur)))
    return rows


# ---------- parameter timeline ----------
def timeline():
    if not TIMELINE.exists():
        sys.exit(f"ERROR: {TIMELINE} missing; phase classification needs floor/limit/global_min/opening/period")
    T = {}
    with open(TIMELINE) as f:
        for r in csv.DictReader(f):
            v = r["value"]
            try:
                v = float(v)
            except ValueError:
                pass  # a text value (mode: smart | mute | strong) stays a string; numeric lookups never read it
            T.setdefault(r["param"].lower(), []).append((ts(r["cet"]), v))  # keys case-insensitive: "P23" and "p23" are one parameter
    for k in T:
        T[k].sort()
    for need in ("floor", "limit", "global_min", "opening", "period"):
        if need not in T:
            sys.exit(f"ERROR: timeline has no '{need}' rows")
    return T


def param(T, name, t):
    v = None
    for t0, x in T[name]:
        if t0 <= t:
            v = x
        else:
            break
    if v is None:
        sys.exit(f"ERROR: timeline has no '{name}' value before {cet(t)}")
    return v


def eff_limit(T, t):
    return max(param(T, "limit", t), param(T, "global_min", t))


# ---------- predicates (pure, tested in selftest) ----------
def is_on(hz, hz_next):
    return bool(hz) and hz > 0 and bool(hz_next) and hz_next > 0


def phase(hz, valve, floor, limit):
    """'boost' | 'descent' | 'pinned' | None (ramp, defrost, off)."""
    if hz is None or valve is None:
        return None
    if hz >= BOOST_HZ:
        return "boost"
    if abs(hz - floor) <= FLOOR_TOL and valve < 400:
        return "pinned" if valve <= limit + PIN_TOL else "descent"
    return None


def strip_ramp(ph, start, within=900):
    """ph = [(t, label)] of one run. The start-up ramp (29 -> 40 Hz, valve at the band opening) passes through the floor band and reads
    as 'descent' or 'pinned' for a few samples; when the run's first boost begins within `within` s of the start, those pre-boost
    floor-phase labels are dropped. A boost later than that (the hourly 60 Hz rise at the floor) strips nothing."""
    fb = next((t for t, l in ph if l == "boost"), None)
    if fb is None or fb - start > within:
        return ph
    return [(t, None if (t < fb and l in ("descent", "pinned")) else l) for t, l in ph]


def descent_minutes(ph):
    """Minutes of 'descent' samples (count x GRID), not the span from the first to the last descent sample: a span bridges the boost
    when a ramp sample was labelled descent (12-08 10:26: 10.5 min of span for one descent sample)."""
    return sum(1 for _, l in ph if l == "descent") * GRID / 60


def defrost_onsets(rows):
    """Compressor on AND (coil jump >= 15 K within 2 min OR valve >= 440). Shutdown strokes (compressor off) excluded."""
    onsets, last = [], None
    for i in range(1, len(rows)):
        t, r = rows[i]
        hz = r.get("compressor_frequency")
        if not hz or hz <= 0:
            continue
        coil_prev = [x[1].get("evaporator_coil") for x in rows[max(0, i - 4):i] if x[1].get("evaporator_coil") is not None]
        coil = r.get("evaporator_coil")
        jump = coil is not None and coil_prev and coil - min(coil_prev) >= COIL_JUMP
        valve = r.get("main_eev") or 0
        if jump or valve >= DEFROST_VALVE:
            if last is None or t - last > NEW_ONSET_GAP:
                onsets.append(t)
            last = t
    return onsets


def in_post_defrost(t, onsets):
    return any(o <= t <= o + POST_DEFROST for o in onsets)


def runs(rows):
    out, cur = [], None
    for i in range(len(rows) - 1):
        t, r = rows[i]
        hz = r.get("compressor_frequency")
        on = hz is not None and hz > 0  # run boundaries use the raw reading; is_on() is for phase statistics
        if on and cur is None:
            cur = [t, None]
        if not on and cur is not None and hz is not None:
            cur[1] = t
            out.append(tuple(cur))
            cur = None
    if cur:
        out.append((cur[0], rows[-1][0]))
    return out


# ---------- reports ----------
def q(v, f="{:.1f}"):
    return "-" if not v else f.format(st.median(v))


def pct_le(v, x):
    return "-" if not v else f"{100 * sum(y <= x for y in v) / len(v):.0f}%"


def cmd_runs(rows, T, onsets):
    print("start      stop   min | opening->floor-start | desc min | pinned min | SH boost/desc/pin (med, %<=1) | heat desc/pin kW | W pin | defrost")
    if runs(rows) and runs(rows)[-1][1] >= rows[-1][0]:
        print("# the last run reaches the end of the data (marked +): it is still running or the recorder pull has not caught up; its figures are not final")
    for s, e in runs(rows):
        R = [r for r in rows if s <= r[0] < e]
        ph = {"boost": [], "descent": [], "pinned": []}
        heat, pw, first_floor, pin_t = {"descent": [], "pinned": []}, [], None, 0
        ph_run = strip_ramp([(t, phase(r.get("compressor_frequency"), r.get("main_eev"), param(T, "floor", t), eff_limit(T, t))) for t, r in R], s)
        labels = dict(ph_run)
        for t, r in R:
            if in_post_defrost(t, onsets) and t - s > 60:
                continue
            p = labels[t]
            if p and r.get("suction_superheat") is not None:
                ph[p].append(r["suction_superheat"])
            if p in heat and r.get("heat_output") is not None:
                heat[p].append(r["heat_output"])
            if p == "pinned":
                pin_t += GRID
                if r.get("electrical_power") is not None:
                    pw.append(r["electrical_power"])
            if p in ("descent", "pinned") and first_floor is None:
                first_floor = (t, r.get("main_eev"))
        dmin = descent_minutes(ph_run)
        defr = [cet(o, "%H:%M") for o in onsets if s <= o < e]
        band = " (other band)" if first_floor and first_floor[1] and first_floor[1] > param(T, 'opening', s) + 30 else ""
        end_mark = "+" if e >= rows[-1][0] else " "  # "+": the run reaches the end of the data; its length and stop are not final
        print(f"{cet(s)} {cet(e, '%H:%M')}{end_mark}{(e - s) / 60:4.0f} | {param(T, 'opening', s):.0f}->{first_floor[1] if first_floor else '-'}{band} | "
              f"{dmin:5.1f} | {pin_t / 60:5.1f} | {q(ph['boost'])}/{q(ph['descent'])}/{q(ph['pinned'])} ({pct_le(ph['pinned'], 1)}) | "
              f"{q(heat['descent'])}/{q(heat['pinned'])} | {q(pw, '{:.0f}')} | {','.join(defr) or '-'}")


def cmd_phases(rows, T, onsets, by):
    groups = {}
    for i in range(len(rows) - 1):
        t, r = rows[i]
        if not is_on(r.get("compressor_frequency"), rows[i + 1][1].get("compressor_frequency")) or in_post_defrost(t, onsets):
            continue
        p = phase(r["compressor_frequency"], r.get("main_eev"), param(T, "floor", t), eff_limit(T, t))
        if not p:
            continue
        key = cet(t, "%m-%d") if by == "day" else (f"floor {param(T, 'floor', t):.0f} lim {eff_limit(T, t):.0f} "
                                                      f"open {param(T, 'opening', t):.0f} per {param(T, 'period', t):.0f}")
        g = groups.setdefault(key, {}).setdefault(p, {"sh": [], "heat": [], "w": [], "dmo": []})
        for k, e in (("sh", "suction_superheat"), ("heat", "heat_output"), ("w", "electrical_power"), ("dmo", "discharge_minus_outlet")):
            if r.get(e) is not None:
                g[k].append(r[e])
    print(f"{'group':44} {'phase':8} {'n':>5} {'SH med':>6} {'<=1K':>5} {'<=0K':>5} {'min':>4} {'heat':>5} {'W':>5} {'COP':>4} {'DmO':>4} {'DmO p10':>7} {'DmO<5':>5}")
    for key, phs in groups.items():
        for p in ("boost", "descent", "pinned"):
            g = phs.get(p)
            if not g or not g["sh"]:
                continue
            cop = (st.median(g["heat"]) / st.median(g["w"]) * 1000) if g["heat"] and g["w"] and st.median(g["w"]) > 0 else 0
            print(f"{key:44} {p:8} {len(g['sh']):5} {st.median(g['sh']):6.1f} {pct_le(g['sh'], 1):>5} {pct_le(g['sh'], 0):>5} "
                  f"{min(g['sh']):4.0f} {q(g['heat']):>5} {q(g['w'], '{:.0f}'):>5} {cop:4.2f} {q(g['dmo']):>4} "
                  f"{(sorted(g['dmo'])[len(g['dmo']) // 10] if g['dmo'] else 0):7.1f} {pct_le(g['dmo'], 4.9):>5}")
    print("# heat kW, W = unit power, COP = median heat / median power, DmO = discharge - outlet K; post-defrost 20 min excluded")


def cmd_defrosts(rows, onsets):
    on_h = sum(1 for i in range(len(rows) - 1) if is_on(rows[i][1].get("compressor_frequency"), rows[i + 1][1].get("compressor_frequency"))) * GRID / 3600
    print(f"onsets {len(onsets)} in {on_h:.1f} compressor-hours = {len(onsets) / on_h if on_h else 0:.2f} per compressor-hour")
    print("onset      coil_min(8 min before) probe  probe-coil  min since previous")
    prev = None
    for o in onsets:
        coil = [r.get("evaporator_coil") for t, r in rows if o - 480 <= t < o and r.get("evaporator_coil") is not None]
        probe = next((r.get("ambient") for t, r in rows if t >= o), None)
        cm = min(coil) if coil else None
        print(f"{cet(o)}  {cm if cm is not None else '-':>6}  {probe if probe is not None else '-':>5}  "
              f"{(probe - cm) if (probe is not None and cm is not None) else '-':>5}  {((o - prev) / 60) if prev else '-':>6}")
        prev = o
    strokes = sum(1 for i in range(1, len(rows)) if (rows[i][1].get("main_eev") or 0) >= 400 and not (rows[i][1].get("compressor_frequency") or 0) > 0
                  and (rows[i - 1][1].get("main_eev") or 0) < 400)
    print(f"# shutdown strokes (valve >= 400 with compressor off), NOT counted: {strokes}")


def cmd_daily(rows, T, onsets):
    days = {}
    for s, e in runs(rows):
        d = days.setdefault(cet(s, "%m-%d"), {"starts": 0, "run": 0.0})
        d["starts"] += 1
        d["run"] += (e - s) / 60
    print("day    starts  starts/h  run min med  on-hours  defrosts  probe@floor  coil@floor  P23  P01  floor/lim/open/per (at 12:00)")
    for day, d in days.items():
        A = ts(f"2026-{day} 00:00")
        R = [(t, r) for t, r in rows if A <= t < A + 86400]
        hours = (min(R[-1][0], rows[-1][0]) - R[0][0]) / 3600 if R else 0
        fl = [r for t, r in R if r.get("compressor_frequency") and abs(r["compressor_frequency"] - param(T, "floor", t)) <= FLOOR_TOL and (r.get("main_eev") or 999) < 400]
        n_def = sum(1 for o in onsets if A <= o < A + 86400)
        mid = A + 43200
        print(f"{day}  {d['starts']:6}  {d['starts'] / hours if hours else 0:8.2f}  {d['run'] / d['starts'] if d['starts'] else 0:11.0f}  "
              f"{d['run'] / 60:8.1f}  {n_def:8}  {q([r['ambient'] for r in fl if r.get('ambient') is not None]):>11}  "
              f"{q([r['evaporator_coil'] for r in fl if r.get('evaporator_coil') is not None]):>10}  "
              f"{param(T, 'p23', mid) if 'p23' in T else '-':>3}  {param(T, 'p01', mid) if 'p01' in T else '-':>3}  "
              f"{param(T, 'floor', mid):.0f}/{eff_limit(T, mid):.0f}/{param(T, 'opening', mid):.0f}/{param(T, 'period', mid):.0f}")
    print("# starts/h over the window's hours in that day; kWh/degree-day: read sensor.heat_pump_electricity_per_degree_day at 23:59 (utility meter)")


def integrate_kwh(rows, key, only_on=False, unit_w=1000.0):
    """Sum of key over the 30 s grid, in kWh; unit_w = the reading's unit in W (1000 for a kW series such as heat_output).
    only_on: compressor-on samples (is_on) only."""
    tot = 0.0
    for i in range(len(rows) - 1):
        r, nxt = rows[i][1], rows[i + 1][1]
        v = r.get(key)
        if v is None:
            continue
        if only_on and not is_on(r.get("compressor_frequency"), nxt.get("compressor_frequency")):
            continue
        tot += v * unit_w * GRID / 3600 / 1000
    return tot


def cmd_window(rows, T, onsets):
    a, b = rows[0][0], rows[-1][0]
    hours = (b - a) / 3600
    starts = [s for s, e in runs(rows) if a <= s]
    on = [(rows[i][1], rows[i + 1][1]) for i in range(len(rows) - 1)
          if is_on(rows[i][1].get("compressor_frequency"), rows[i + 1][1].get("compressor_frequency"))]
    boost = sum(1 for r, _ in on if (r.get("compressor_frequency") or 0) >= BOOST_HZ)
    e_all, h_all = integrate_kwh(rows, "electrical_power", unit_w=1.0), integrate_kwh(rows, "heat_output", unit_w=1000.0)
    e_on, h_on = integrate_kwh(rows, "electrical_power", True, unit_w=1.0), integrate_kwh(rows, "heat_output", True, unit_w=1000.0)
    heat_w = [r.get("heat_output") for r, _ in on if r.get("heat_output") is not None]
    mid = (a + b) / 2
    print("window                         hours  starts  starts/h  on-h  boost%  defrosts | kWh el all  kWh heat all  el/heat | "
          "kWh el on  kWh heat on  el/heat  mean kW out | floor/lim/open/per (mid)")
    print(f"{cet(a)}..{cet(b, '%H:%M')}  {hours:5.2f}  {len(starts):6}  {len(starts) / hours if hours else 0:8.2f}  "
          f"{len(on) * GRID / 3600:4.1f}  {100 * boost / len(on) if on else 0:5.0f}%  {sum(1 for o in onsets if a <= o <= b):8} | "
          f"{e_all:10.2f}  {h_all:12.2f}  {e_all / h_all if h_all else 0:7.3f} | "
          f"{e_on:9.2f}  {h_on:11.2f}  {e_on / h_on if h_on else 0:7.3f}  {st.mean(heat_w) if heat_w else 0:11.2f} | "
          f"{param(T, 'floor', mid):.0f}/{eff_limit(T, mid):.0f}/{param(T, 'opening', mid):.0f}/{param(T, 'period', mid):.0f}")
    print("# el/heat = kWh electricity per kWh heat (1/COP) from the pump's own W readings integrated on the 30 s grid; 'all' includes off "
          "periods and standby, 'on' compressor-on samples only; post-defrost minutes are NOT excluded here (a defrost is a cost of the window)")


def cmd_raw(rows, T, onsets):
    print("time      hz  valve  SH  coil  probe  heat  W   DmO  return target  phase")
    for i in range(len(rows) - 1):
        t, r = rows[i]
        p = phase(r.get("compressor_frequency"), r.get("main_eev"), param(T, "floor", t), eff_limit(T, t)) or ""
        tag = " post-defrost" if in_post_defrost(t, onsets) else ""
        if not is_on(r.get("compressor_frequency"), rows[i + 1][1].get("compressor_frequency")) and r.get("compressor_frequency"):
            tag += " stop-transient"
        f = lambda k, w=5: f"{r.get(k):{w}.0f}" if r.get(k) is not None else " " * (w - 1) + "-"
        print(f"{cet(t, '%H:%M:%S')} {f('compressor_frequency', 3)} {f('main_eev')} {f('suction_superheat', 3)} {f('evaporator_coil')} "
              f"{f('ambient')} {f('heat_output')} {f('electrical_power')} {f('discharge_minus_outlet', 4)} {f('water_inlet', 6)} "
              f"{f('curve_target', 6)}  {p}{tag}")


BOOST_SAMPLE_HZ = 64  # above the 60 Hz hourly floor rise, so only real boosts count


def boost_bucket(valve, since_onset):
    """(valve bucket, defrost bucket) for one boost sample; since_onset in s, None = no onset before it."""
    vb = "<=100" if valve <= 100 else "101-160" if valve <= 160 else "161-220" if valve <= 220 else ">220"
    if since_onset is None or since_onset > 3600:
        sb = "none <60 min"
    else:
        sb = "0-10 min" if since_onset <= 600 else "10-20 min" if since_onset <= 1200 else "20-60 min"
    return vb, sb


def cmd_starts(rows, T, onsets):
    print("start        probe  opening  A17  ret-tgt  boost_peak  pt9/pt10   (opening 60 s after the start; the band is read off the ladder by hand;")
    print("                                               ret-tgt = return - curve target at the start; boost_peak = max Hz before the run first reaches the floor, within its first 30 min)")
    for s, e in runs(rows):
        r0 = next((r for t, r in rows if t >= s + 60), None)
        if r0 is None:
            continue
        rs = next((r for t, r in rows if t >= s), {})
        probe = rs.get("ambient")
        gap = (rs["water_inlet"] - rs["curve_target"]) if rs.get("water_inlet") is not None and rs.get("curve_target") is not None else None
        fl = next((t for t, r in rows if s + 60 < t < e and r.get("compressor_frequency")
                   and abs(r["compressor_frequency"] - param(T, "floor", t)) <= FLOOR_TOL and t > s + 300), e)
        peak = max(((r.get("compressor_frequency") or 0) for t, r in rows if s <= t < min(fl, s + BOOST_WINDOW) and (r.get("compressor_frequency") or 0) <= MAX_HZ), default=None)
        p9 = param(T, "r08", s) if "r08" in T and T["r08"][0][0] <= s else 70
        p10 = param(T, "r09", s) if "r09" in T and T["r09"][0][0] <= s else 75
        f = lambda v, w=5: f"{v:{w}.0f}" if v is not None else " " * (w - 1) + "-"
        print(f"{cet(s)}  {f(probe)}  {f(r0.get('main_eev'))}  {f(param(T, 'opening', s), 4)}  {f(gap, 7)}  {f(peak, 10)}  {p9:4.0f}/{p10:<4.0f}")


def cmd_boost(rows, T, onsets):
    B = {}
    for i in range(len(rows) - 1):
        t, r = rows[i]
        hz, v, h, p = r.get("compressor_frequency"), r.get("main_eev"), r.get("heat_output"), r.get("electrical_power")
        if hz is None or hz < BOOST_SAMPLE_HZ or v is None or v >= DEFROST_VALVE or h is None or not p:
            continue
        since = min((t - o for o in onsets if o <= t), default=None)
        B.setdefault(boost_bucket(v, since), []).append((h, p, r.get("suction_superheat"), r.get("discharge_gas"), r.get("evaporator_coil"),
                                                          r.get("discharge_minus_outlet")))
    print("valve    since defrost     n   COP   heat kW  SH med/max  discharge med/max  coil med  DmO med/p10")
    med = lambda xs: st.median(xs) if xs else float("nan")
    for k in sorted(B):
        s = B[k]
        cop = sum(x[0] for x in s) / (sum(x[1] for x in s) / 1000)
        sh = [x[2] for x in s if x[2] is not None and -50 < x[2] < 50]
        d = [x[3] for x in s if x[3] is not None]
        co = [x[4] for x in s if x[4] is not None]
        dm = sorted(x[5] for x in s if x[5] is not None)
        print(f"{k[0]:8} {k[1]:14} {len(s):5d}  {cop:4.2f}  {sum(x[0] for x in s) / len(s):6.1f}   {med(sh):4.1f}/{max(sh) if sh else float('nan'):4.1f}"
              f"    {med(d):5.1f}/{max(d) if d else float('nan'):5.1f}       {med(co):5.1f}   {med(dm):4.1f}/{dm[len(dm) // 10] if dm else float('nan'):4.1f}")
    print(f"# bad superheat samples dropped: {sum(1 for v in B.values() for x in v if x[2] is not None and not -50 < x[2] < 50)}")


# ---------- controls ----------
BOOST_WINDOW = 1800  # starts: the boost peak is read in the run's first 30 min (the 12-08 02:50 capped run never reached the floor before the 04:45 revert)
RISE_HZ, RISE_AFTER, MAX_HZ = 55, 900, 120  # MAX_HZ: a reading above it is a corrupt sample (12-06 04:33 read 822083584)


def mid_run_rises(rows, T, onsets):
    """Episodes >= RISE_HZ inside a run after it first reached the floor (the start boost is not a rise).
    Each: (start, end, peak Hz, probe at start, min coil, max probe-coil, outcome) with outcome the first of
    defrost onset in [start, end + RISE_AFTER], run stop in that span, else continues."""
    out, rr = [], runs(rows)
    by_t = {t: r for t, r in rows}
    for s0, s1 in rr:
        seg = [(t, r) for t, r in rows if s0 <= t < s1]
        floor_at = next((t for t, r in seg if r.get("compressor_frequency") and t > s0 + 60
                         and abs(r["compressor_frequency"] - param(T, "floor", t)) <= FLOOR_TOL), None)
        if floor_at is None:
            continue
        ep = None
        for t, r in seg + [(s1, {"compressor_frequency": 0})]:
            hi = t >= floor_at and RISE_HZ <= (r.get("compressor_frequency") or 0) <= MAX_HZ and (r.get("main_eev") or 0) < DEFROST_VALVE
            if hi and ep is None:
                ep = [t, t]
            elif hi:
                ep[1] = t
            elif ep is not None:
                a, b = ep
                span = [by_t[x] for x in range(a, b + GRID, GRID) if x in by_t]
                peak = max(x.get("compressor_frequency") or 0 for x in span)
                probe = by_t[a].get("ambient")
                coils = [x.get("evaporator_coil") for x in span if x.get("evaporator_coil") is not None]
                diffs = [x["ambient"] - x["evaporator_coil"] for x in span if x.get("ambient") is not None and x.get("evaporator_coil") is not None]
                d = next((o for o in onsets if a <= o <= b + RISE_AFTER), None)
                outcome = "defrost" if d is not None else ("stop" if s1 <= b + RISE_AFTER else "continues")
                out.append((a, b, peak, probe, min(coils) if coils else None, max(diffs) if diffs else None, outcome, d, s1))
                ep = None
    return out


def classify_onset(rows, T, o):
    """What preceded a defrost onset: 'start boost' (run had not reached the floor yet), 'mid-run rise' (>= RISE_HZ in the
    10 min before, after the floor), else 'floor/modulation'. Returns (class, max Hz in the 10 min before)."""
    s0 = next((a for a, b in runs(rows) if a <= o < b + GRID), None)
    before = [(t, r) for t, r in rows if o - 600 <= t < o and (r.get("main_eev") or 0) < DEFROST_VALVE]
    mx = max(((r.get("compressor_frequency") or 0) for t, r in before), default=0)
    if s0 is None:
        return "no run", mx
    floor_at = next((t for t, r in rows if s0 + 60 < t <= o and r.get("compressor_frequency")
                     and abs(r["compressor_frequency"] - param(T, "floor", t)) <= FLOOR_TOL), None)
    if floor_at is None:
        return "start boost", mx
    if any((r.get("compressor_frequency") or 0) >= RISE_HZ for t, r in before if t >= floor_at):
        return "mid-run rise", mx
    if any((r.get("compressor_frequency") or 0) >= RISE_HZ for t, r in before if t < floor_at):
        return "start boost", mx  # the start boost ended less than 10 min before the onset
    return "floor/modulation", mx


def cmd_rises(rows, T, onsets):
    R = mid_run_rises(rows, T, onsets)
    print(f"mid-run rises >= {RISE_HZ} Hz (after the floor was first reached); outcome within {RISE_AFTER // 60} min of the rise's end")
    print("start        min  peak  pt9  probe  coil_min  probe-coil_max  outcome")
    for a, b, peak, probe, cm, dm, outcome, d, s1 in R:
        pt9 = param(T, "r08", a) if "r08" in T and T["r08"][0][0] <= a else 70
        extra = f" {cet(d, '%H:%M')}" if outcome == "defrost" else (f" {cet(s1, '%H:%M')}" if outcome == "stop" else "")
        print(f"{cet(a)}  {(b - a) / 60 + 0.5:4.1f}  {peak:4.0f}  {pt9:3.0f}  {probe if probe is not None else '-':>5}  {cm if cm is not None else '-':>8}  "
              f"{dm if dm is not None else '-':>14}  {outcome}{extra}")
    n = {k: sum(1 for x in R if x[6] == k) for k in ("defrost", "stop", "continues")}
    print(f"rises {len(R)}: defrost {n['defrost']}, stop {n['stop']}, continues {n['continues']}")
    print("defrost onsets by what preceded them (10 min before):")
    C = [(o,) + classify_onset(rows, T, o) for o in onsets]
    for o, c, mx in C:
        print(f"{cet(o)}  {c:17s} max {mx:.0f} Hz")
    print("onsets " + str(len(C)) + ": " + ", ".join(f"{k} {sum(1 for x in C if x[1] == k)}" for k in ("start boost", "mid-run rise", "floor/modulation", "no run")))


def selftest():
    fails = []
    def chk(name, cond):
        if not cond:
            fails.append(name)
    # phase classification against a timeline value, not a constant
    chk("pinned at limit+2", phase(35, 82, 35, 80) == "pinned")
    chk("descent above limit+2", phase(35, 83, 35, 80) == "descent")
    chk("baseline pinned at 90", phase(40, 91, 40, 90) == "pinned")
    chk("floor tolerance 3", phase(38, 100, 35, 80) == "descent" and phase(31, 100, 35, 80) is None)
    chk("boost", phase(70, 200, 35, 80) == "boost")
    chk("defrost valve is no phase", phase(40, 450, 40, 90) is None)
    chk("off is no phase", phase(0, 350, 35, 80) is None)
    # compressor-on drops the stop transient
    chk("stop transient excluded", not is_on(35, 0) and is_on(35, 35) and not is_on(0, 35))
    # defrost onsets: real one counts, shutdown stroke does not, 2 onsets 10 min apart merge
    def row(t, hz, eev, coil):
        return (t, {"compressor_frequency": hz, "main_eev": eev, "evaporator_coil": coil})
    real = [row(0, 35, 90, -4), row(30, 35, 90, -4), row(60, 35, 450, 16), row(90, 35, 450, 35)]
    chk("real defrost counts (12-07 15:33 shape)", defrost_onsets(real) == [60])
    stroke = [row(0, 35, 80, -3), row(30, 0, 80, -2), row(60, 0, 550, 4), row(90, 0, 350, 5)]
    chk("shutdown stroke not a defrost (12-07 17:35 shape)", defrost_onsets(stroke) == [])
    jump_only = [row(0, 35, 120, -4), row(30, 35, 120, -3), row(60, 35, 120, 14), row(90, 35, 120, 30)]
    chk("coil jump without valve reading counts", defrost_onsets(jump_only) == [60])
    two = real + [row(600, 35, 450, 30)] + [row(1900, 35, 450, 30)]
    chk("second onset within 20 min merges, after 20 min counts", defrost_onsets(two) == [60, 1900])
    chk("post-defrost window 20 min", in_post_defrost(1200, [0]) and not in_post_defrost(1201, [0]))
    # ramp samples labelled descent must not bridge the boost (12-08 10:26: one descent sample read as 10.5 min)
    ramp_run = [(0, None), (30, "descent"), (60, "descent"), (90, "boost"), (120, "boost"), (150, "boost"), (180, "boost"),
                (210, "descent"), (240, "descent"), (270, "descent"), (300, "descent"), (330, "pinned"), (360, "pinned")]
    chk("ramp stripped before an initial boost", descent_minutes(strip_ramp(ramp_run, 0)) == 2.0)
    chk("span would have been 4.5 min", (300 - 30) / 60 == 4.5)
    late = [(t, "pinned") for t in range(0, 3600, 30)] + [(3600, "boost"), (3630, "boost"), (3660, "pinned")]
    chk("hourly rise strips nothing", strip_ramp(late, 0) == late)
    chk("no boost strips nothing", strip_ramp([(0, "descent"), (30, "pinned")], 0) == [(0, "descent"), (30, "pinned")])
    # runs
    R = [row(t, hz, 100, 0) for t, hz in ((0, 0), (30, 20), (60, 40), (90, 35), (120, 35), (150, 0), (180, 0))]
    chk("run start/stop", runs(R) == [(30, 150)])
    # window integration: 1000 W for two 30 s samples = 1/60 kWh; the off sample is dropped with only_on
    W = [(0, {"compressor_frequency": 35, "electrical_power": 1000}), (30, {"compressor_frequency": 35, "electrical_power": 1000}),
         (60, {"compressor_frequency": 0, "electrical_power": 1000}), (90, {"compressor_frequency": 0, "electrical_power": 1000})]
    chk("integrate all samples", abs(integrate_kwh(W, "electrical_power", unit_w=1.0) - 3 / 120) < 1e-9)
    chk("integrate compressor-on only", abs(integrate_kwh(W, "electrical_power", True, unit_w=1.0) - 1 / 120) < 1e-9)
    chk("kW series integrates with unit_w 1000", abs(integrate_kwh([(0, {"heat_output": 6.0}), (30, {"heat_output": 6.0})], "heat_output", unit_w=1000.0) - 0.05) < 1e-9)
    chk("boost bucket edges", boost_bucket(100, None) == ("<=100", "none <60 min") and boost_bucket(101, 600) == ("101-160", "0-10 min")
        and boost_bucket(221, 601) == (">220", "10-20 min") and boost_bucket(160, 3601)[1] == "none <60 min")
    # mid-run rises: the start boost is not a rise; a rise followed by an onset is "defrost", one that returns to the floor "continues"
    Tf = {"floor": [(0, 35.0)]}
    def r2(t, hz, eev=150, coil=-5, amb=-3):
        return (t, {"compressor_frequency": hz, "main_eev": eev, "evaporator_coil": coil, "ambient": amb})
    seq = [r2(0, 0)] + [r2(30 * i, 70) for i in range(1, 11)] + [r2(30 * i, 35) for i in range(11, 60)] \
        + [r2(30 * i, 60, coil=-9) for i in range(60, 66)] + [r2(30 * i, 35) for i in range(66, 120)] \
        + [r2(30 * i, 60, coil=-9) for i in range(120, 126)] + [r2(3780, 35, 450, 20)] + [r2(30 * i, 35) for i in range(127, 140)] + [r2(4200, 0), r2(4230, 0)]
    ons = defrost_onsets(seq)
    rz = mid_run_rises(seq, Tf, ons)
    chk("start boost is not a rise; two rises found", len(rz) == 2 and rz[0][0] == 1800)
    chk("rise then floor continues", rz[0][6] == "continues")
    chk("rise then onset is defrost", rz[1][6] == "defrost" and ons == [3780])
    chk("onset after a rise classed mid-run rise", classify_onset(seq, Tf, 3780)[0] == "mid-run rise")
    chk("onset in the start boost classed start boost",
        classify_onset([r2(0, 0), r2(30, 70), r2(60, 70), r2(90, 70, 450, 20), r2(120, 35), r2(150, 0), r2(180, 0)], Tf, 90)[0] == "start boost")
    late_onset = [r2(0, 0)] + [r2(30 * i, 70) for i in range(1, 11)] + [r2(30 * i, 35) for i in range(11, 20)] + [r2(600, 35, 450, 20), r2(630, 35), r2(660, 0), r2(690, 0)]
    chk("onset within 10 min after the start boost classed start boost", classify_onset(late_onset, Tf, 600)[0] == "start boost")
    print("selftest: all passed" if not fails else f"selftest FAILED: {fails}")
    return not fails


def live_controls(cache):
    """Known real cases from the recorder."""
    a, b = ts("2026-12-07 15:00"), ts("2026-12-07 17:45")
    S = pull(a, b, ENTITIES, cache)
    rows = grid(S, a, b)
    on = [cet(o, "%H:%M") for o in defrost_onsets(rows)]
    ok1 = "15:33" in on
    ok2 = "17:35" not in on and "17:34" not in on
    print(f"onsets 15:00-17:45: {on}; 15:33 counted: {ok1}; 17:35 stroke not counted: {ok2}")
    print("live-controls: all passed" if ok1 and ok2 else "live-controls FAILED")


def main():
    args = sys.argv[1:]
    if not args:
        sys.exit(__doc__)
    cmd = args[0]
    cache = "--cache" in args
    if cmd == "selftest":
        sys.exit(0 if selftest() else 1)
    if cmd == "live-controls":
        return live_controls(cache)
    if len(args) < 3:
        sys.exit("need FROM TO (CET 'YYYY-MM-DD HH:MM')")
    a, b = ts(args[1]), ts(args[2])
    T = timeline()
    S = pull(a, b, ENTITIES, cache)
    rows = grid(S, a, b)
    onsets = defrost_onsets(rows)
    if cmd == "runs":
        cmd_runs(rows, T, onsets)
    elif cmd == "phases":
        cmd_phases(rows, T, onsets, args[args.index("--by") + 1] if "--by" in args else "period")
    elif cmd == "defrosts":
        cmd_defrosts(rows, onsets)
    elif cmd == "daily":
        cmd_daily(rows, T, onsets)
    elif cmd == "raw":
        cmd_raw(rows, T, onsets)
    elif cmd == "window":
        cmd_window(rows, T, onsets)
    elif cmd == "starts":
        cmd_starts(rows, T, onsets)
    elif cmd == "boost":
        cmd_boost(rows, T, onsets)
    elif cmd == "rises":
        cmd_rises(rows, T, onsets)
    else:
        sys.exit(f"unknown command {cmd}")


if __name__ == "__main__":
    main()
