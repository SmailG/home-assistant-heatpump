#!/usr/bin/env python3
"""hp_analyse.py: the one source of every operating figure reported about the heat pump.

Why: between 2026-12-04 and 12-07 several figures (pinned superheat, defrost onsets, defrost rate) were
computed by ad-hoc scripts with differing definitions and had to be corrected. This tool fixes the
definitions in one place, prints what it dropped, errors on an empty entity, and reads the live
parameter values from docs/heatpump_param_timeline.csv instead of hand-typed constants.

Usage (from the repo root; the recorder is read over ssh, read-only):
  tools/hp_analyse.py runs     FROM TO        one line per compressor run (phases, valve, superheat, heat)
  tools/hp_analyse.py phases   FROM TO [--by day|period]   superheat / heat / power by phase
  tools/hp_analyse.py defrosts FROM TO        onsets (compressor on + coil jump or valve >= 440), rate per compressor-hour
  tools/hp_analyse.py daily    FROM TO        starts/h, run/off minutes, kWh/degree-day, room, probe/coil at the floor
  tools/hp_analyse.py window   FROM TO        one line: electricity and heat kWh integrated over the window (all samples, and compressor-on
                                             only), kWh electricity per kWh heat, starts/h, boost share: the figure that compares two
                                             settings over whole runs, boost and off periods included. Align FROM and TO to run starts.
                                             Also `ideal` and `of ideal` (R290 ideal cycle, below); they read "needs .venv" without CoolProp.
  tools/hp_analyse.py tariff   FROM TO        per calendar day: kWh electricity in the higher and the lower EPBiH tariff block (households, winter
                                             clock time: lower 13-16 and 22-07 Monday to Saturday, all Sunday), the lower block's share, the cost at
                                             the two rates and what the same kWh would cost on one rate, COP per block and the two-rate cost per kWh
                                             of heat; the window's totals. Fixed CET is right all year: the summer blocks are the same CET hours.
  tools/hp_analyse.py starts   FROM TO        band map: each run start with the probe reading, the valve's first opening (60 s in) and A17 in force
  tools/hp_analyse.py bands    FROM TO        per run: probe at the start, opening 60 s in (the band served), boost peak, minutes, Te, assumed Tc, of ideal
                                             (needs .venv for the three cycle columns), and a flag for a defrost inside the run, a restart after a power cut (flow stopped before it) or a peak more than 5 Hz
                                             over point 9 (a mid-run rise); then the table probe x opening of the clean runs: n, median and range of
                                             of ideal, median Te. The band-edge comparison (260 against 200 at the same probe) reads off it.
  tools/hp_analyse.py gap      FROM TO [--age LO HI] [--probe LO HI]  the evaporator gaps by state, on every running row outside the post-defrost 20 min: table A by Hz bin x suction
                                             superheat (n, coil - Te, probe - Te, duty medians): a gap that organises by SH at fixed Hz is the feed state, one that
                                             grows with Hz at fixed SH is the mass flow; table B by Hz bin x run age (n, ofid, coil - Te, probe - Te, SH):
                                             the warm-up (ofid rising with age at fixed Hz). Spec: docs/heatpump_boost_loss_hypotheses_2026-12-16.md
  tools/hp_analyse.py heatcheck FROM TO       heat_output against flow x (outlet - inlet) x 1.163 kW per phase, bus-live rows (0.5 K water temperatures)
                                             and Tuya rows apart: n, median difference kW, share of rows reading under / over the computed value. A
                                             one-sided share on the bus rows is a bias of the board's heat reading (candidate G); Tuya rows are the control.
                                             Then the off periods by minutes since the stop: raw split (the sensors' offset, what C10 cancels) and heat_output
                                             Then one line: heat still passed to the water in the first 5 min after a stop, kWh per stop, with and without its first grid row
  tools/hp_analyse.py instruments FROM TO     what each reading is made of: flow against the pump's own signal, power against volts x amps, raw split against the cooling rate
  tools/hp_analyse.py running  FROM TO        while the compressor runs, by outside band: Hz, W (and its p5), heat, COP, outlet and inlet
  tools/hp_analyse.py degreeday FROM TO       per day: electricity, outside (weather.home), room, kWh per degree-day; no heat reading in it
  tools/hp_analyse.py boost    FROM TO        boost samples (>= 64 Hz, valve < 440) by valve bucket x minutes since the last defrost onset: n, COP, SH, discharge
  tools/hp_analyse.py rises    FROM TO        mid-run rises (>= 55 Hz after the run first reached the floor) and what followed within 15 min
                                             (defrost onset / stop / continues), then every defrost onset classed by what preceded it
  tools/hp_analyse.py raw      FROM TO [--detail]  the 30 s grid, for reading a run by eye before reporting a surprise (--detail adds bus-res out, Te, Tgas, liq, dis, ret-liq)
  tools/hp_analyse.py trace    FROM TO        ungridded raw recorder state-change events in [FROM, TO), showing per-sensor update timestamps, SH vs (Tgas-Te), ret-liq, and SKEW / DERIV_MISMATCH warnings when independent publish timers desync sensors
  tools/hp_analyse.py eevfloor FROM TO        audit every main_eev <= 82 window (coldest ambient, highest outlet, min SH, SH/DmO trend) and the final 5 min before every defrost onset
  tools/hp_analyse.py check    FROM TO [REF_FROM REF_TO]
                                             one page for "is the pump running well", from one pull per period, each figure beside the reference period:
                                             faults, the fires of the three deployed alert rules, runs and off periods, defrosts and their cost,
                                             SH / discharge / outlet / Te / flow by phase (`hydro` over the whole period), the valve at its limit
                                             (`eevfloor`), `window`'s energy figures, the lower tariff's share and feninga per kWh heat, room mean and
                                             lowest hourly mean. No verdicts: the last line names what crossed a limit in the FIRST period. Five limits:
                                             a fault reading other than 0, a fire of wet suction, discharge collapse or open valve, more than
                                             6 starts in 60 min (the compressor's specification). A limit whose input was lost for more than 10 min
                                             counts as not checked unless it crossed. The lowest superheat at the valve limit is printed, not judged.
                                             starts = true starts (a run already going at FROM is none); run minutes = runs with both a start and a
                                             stop inside the period; off under 10 min not after a defrost = not begun within 20 min of an onset; most
                                             starts in 60 min = true starts in a sliding hour [t, t + 3600): HA's sensor.heat_pump_starts_last_hour also
                                             counts a run going at the hour's beginning, so it can read one higher.
                                             'no data' = the entities were never read in the period, never a 0; 'not read' in the last line = minutes
                                             without a value (before the first row, or unavailable). The line says 'no limit crossed' only when all five
                                             were checked and the recorder was neither silent nor ended early by more than 10 min; otherwise 'no crossing in what was read'.
  tools/hp_analyse.py pairs    FROM TO        each Tuya sensor against its RS485 bus twin on the 30 s grid: rows, median Tuya - bus, median and p90 |Tuya - bus|,
                                             share within one Tuya step, the verdict `same` (merge only those), and `agree` (|median| <= 1 step and p90 <= 2 steps): which pairs carry the same reading
  .venv/bin/python -I tools/hp_analyse.py cycle FROM TO
                                             per run and total: median evaporating temperature (Te), assumed condensing temperature (Tc), ideal-cycle COP,
                                             measured COP, `of ideal`, skipped samples; then the low-pressure sensor check and the discharge check.
                                             Needs CoolProp (setup: uv venv .venv && uv pip install -p .venv -r tools/requirements.txt); without it exits with that command.
  tools/hp_analyse.py hydro FROM TO           hydraulics by phase (boost / rise / ramp-up / step-down / descent / pinned / off, post-defrost 20 min excluded;
                                             ramp-up = running rows in no phase before the run's first boost (the start ramp at the opening, and a floor-band
                                             row the ramp passes through when a boost follows within 15 min), step-down = such rows after it (38-43 Hz between
                                             the boost and the floor band), rise = a boost-threshold row after the run has already run a floor phase (the
                                             mid-run rise from a warm floor)): medians of Hz, heat kW, W, duty (heat - W, the evaporator's kW),
                                             ideal (electricity-weighted ideal-cycle COP, hp_cycle) and ofid (phase heat / the heat its electricity buys in the
                                             ideal cycle: the lift-normalised phase efficiency; both read "needs .venv" under plain python3),
                                             W, COP (median heat / median W), water flow m3/h, pump target / actual %, outlet - inlet K (the split), fan 1 / 2 rpm,
                                             probe, coil, Te, coil - Te and probe - Te (per-row differences), SH, discharge, outlet, return,
                                             and the RS485 bus columns (from 12-10 13:16): rows, superheat median and p10, Te, Tuya SH - bus SH
                                             (bus suction gas in 0.5 K steps, saturation 0.1 K, 30 s means: finer steps, same sensors);
                                             grouped by settings period (floor, limit, opening, valve period, pump)
                                             (or --by day, or --by opening: by the opening 60 s after the run's start, i.e. the band served; add
                                             --probe LO HI to keep only runs whose start probe lies in [LO, HI], off rows then dropped).
                                             'off' = compressor 0 between two runs. Compares a Silent cycle, a capped start, a pump setting or two bands.
  tools/hp_analyse.py offperiods FROM TO      every off period between two runs: start, minutes, median probe, median W, share of samples >= 60 W, median
                                             water flow; then a summary by probe bucket (<= +2 C and above)
  tools/hp_analyse.py frost FROM TO [--probe LO HI]  per run: the frost carried in (thaw time of the stop before) against efficiency from the air (sees an evaporator loss)
  tools/hp_analyse.py offdecay FROM TO [--probe LO HI]  Te, coil, liquid line and outlet at fixed minutes after each stop, by the valve's standby park (A42); then per stop the minutes until the coil leaves 0 C
  tools/hp_analyse.py room     FROM TO        hourly means (recorder statistics table) of the room, the ambient probe, the curve target and the water inlet
  tools/hp_analyse.py weather  FROM TO        hourly means of weather.home's recorded conditions (temperature, humidity, dew point, wind; modal condition)
  tools/hp_analyse.py rows     ENTITY[,ENTITY...] FROM TO [--last]
                                             the recorder's state rows of any entity (full ids; % = any run of characters) as time | entity | state |
                                             user, time ordered, unfiltered (text, unknown and unavailable states included, nothing dropped): the rows
                                             with FROM <= time < TO, plus per entity the value in force at FROM (marked). `user` = the change carries a
                                             Home Assistant user (context_user_id_bin), '-' otherwise. --last: only the newest row before TO per entity,
                                             with its age at the earlier of TO and now. An entity or pattern that matches nothing in the recorder ends
                                             the command with its name and exit 1; an entity without a row before TO is named under the table.
  tools/hp_analyse.py aux      FROM TO        non-zero aux_eev recorder rows split by compressor on / off: first and last time, range, discharge at the rows
  tools/hp_analyse.py alerts   FROM TO        replay of the deployed HA notification rules (wet suction: superheat below 1 K; open valve; discharge collapse: discharge
                                             - outlet below 3 K and variants) on the raw recorder rows with HA's `for:` semantics (continuous truth,
                                             evaluated at every state change); fires per rule and per day, the near misses, no 30 s grid
  tools/hp_analyse.py selftest                predicate controls on synthetic data (must print "selftest: all passed")
  tools/hp_analyse.py live-controls           known real cases (12-07 15:33 counts as a defrost, 17:35 does not)
FROM/TO are CET, "YYYY-MM-DD HH:MM" (or HH:MM:SS). The grid ends at the last recorder row (`last data`), never forward-filled past it. Add --cache to reuse a finished pull (~/.cache/hp_analyse, kept across sessions).

Definitions (all figures in the findings log cite this tool and these):
  grid           30 s, last value carried forward, built from recorder state changes
  compressor on  frequency > 0 at this sample AND at the next (drops the stop transient)
  run            contiguous compressor-on samples; start = first on sample, stop = first off sample
  boost          on, frequency >= min(60, point 9 - 2)   point 9 (R08) from the timeline; the display rounds a held speed down by at most 1 Hz
  floor          on, |frequency - floor(t)| <= 3        floor(t) from the timeline (R12)
  pinned         floor and valve <= limit(t) + 2        limit(t) = max(band limit, global_min) from the timeline
  descent        floor and valve > limit(t) + 2 and valve < 400; in `runs` the start-up ramp's floor-band samples before the initial boost are dropped
                 and descent minutes are a sample count, not a span (12-08 12:00); `phases` is not run-aware and may hold a few ramp samples at 36-38 Hz
  defrost onset  compressor on AND (coil jumps >= 15 K within 2 min, or valve >= 440); a new onset needs > 20 min
                 since the last. Valve >= 400 with the compressor off is the shutdown stroke and is NOT a defrost.
  post-defrost   20 min after an onset, excluded from phase statistics (the recovery is not a phase)
  bad sample     |superheat| > 50, |temperature| > 150, aux_eev > 5000 steps, dropped and counted

Ideal cycle (`cycle`, and `ideal` / `of ideal` in `window`; maths and assumptions in hp_cycle.py, R290 properties from CoolProp):
  Te             evaporating temperature = low_pressure_saturation (its *_best twin: whole degC from Tuya, 0.1 K from the bus)
  Tc             condensing temperature = water outlet + 2 K. ASSUMED: the pump has no high-pressure sensor (hp_cycle.CONDENSING_APPROACH_K)
  ideal COP      (h2s - h3) / (h2s - h1): isentropic compression from the suction state to Pc(Tc), liquid at the condenser liquid sensor (at most Tc - 0.2 K)
  ideal          electricity-weighted mean ideal COP over the compressor-on samples (sum of W * ideal COP / sum of W)
  of ideal       window: kWh heat over ALL samples of the window / sum over the compressor-on samples of (W * ideal COP * 30 s). `cycle`: the same
                 ratio per run and in total, but the heat is the heat of the evaluated compressor-on samples only, so a `cycle` total and a `window` figure
                 differ by the heat read in off periods and in skipped samples. Off-period electricity (standby, the base-plate heater) is NOT in the
                 denominator: `of ideal` is the fraction of the ideal-cycle heat that the electricity used while running would have bought.
                 Use it to compare settings across weather: the ideal COP absorbs the change in lift that moves the measured COP.
  skipped        a compressor-on sample with a missing input or power / heat reading, with Tc <= Te + 1 K, or that CoolProp cannot evaluate: counted
                 and printed, never given a value
  low-pressure check  median of low_pressure minus the R290 saturation pressure at low_pressure_saturation, against the gauge pressure and against the
                 absolute one (the sensor is gauge bar floored to whole bars: about -0.44 and -1.45 on 12-08 00:00-14:00)
  discharge check     median of discharge_gas minus the isentropic discharge temperature, and the samples with discharge below it. The discharge sensor
                 reads at or below the isentropic temperature, so NO compressor efficiency is quoted from it.
  off period     the samples between a run's stop and the next run's start (compressor frequency 0); a defrost is compressor-on and never inside one;
                 time before the first and after the last run is not a period. Heater sample: >= 60 W (the base-plate heater is about 85 W, standby 20-25 W).
                 A period whose median water flow is below 0.1 m3/h has the circulation pump stopped (DP 1 off): listed, left out of the probe buckets.
  aux row        a non-zero aux_eev (*_best) recorder row, classified by the last compressor_frequency row at or before it (not by the 30 s grid)
  roomhold       room drift (K/h) by probe band and heating setting (curve P23/P24, fixed P05, or 'HA curve N' from the timeline's hand-written ha_curve rows), hours whose setting held; the judge of a mild-weather
                 or curve change on the room side
  room           hourly mean of the recorder's long-term statistics (statistics joined to statistics_meta on statistic_id), the hour in progress has no row
"""
import bisect, contextlib, csv, datetime as dt, fnmatch, io, hashlib, math, os, pathlib, re, statistics as st, subprocess, sys, time
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))  # python3 -I leaves the script's own directory off sys.path
import hp_cycle
import hp_instruments

REPO = pathlib.Path(__file__).resolve().parent.parent
TIMELINE = REPO / "docs" / "heatpump_param_timeline.csv"
CACHE = pathlib.Path(os.environ.get("HP_CACHE", "~/.cache/hp_analyse")).expanduser()
DB = "/srv/nvme/docker-apps/homeassistant/config/home-assistant_v2.db"
CET = dt.timezone(dt.timedelta(hours=1))
GRID = 30
ENTITIES = ["compressor_frequency", "main_eev", "suction_superheat", "evaporator_coil", "ambient",
            "heat_output", "electrical_power", "discharge_minus_outlet", "discharge_gas", "water_inlet", "curve_target", "fault_code",
            "bus_block_0x0000_replies_per_minute"]
BOOST_HZ, FLOOR_TOL, PIN_TOL, DEFROST_VALVE, COIL_JUMP, POST_DEFROST, NEW_ONSET_GAP = 60, 3, 2, 440, 15, 1200, 1200
CYCLE_ENTITIES = list(hp_cycle.INPUTS) + ["low_pressure"]  # read by `window` and `cycle`
BUS_HYDRO = []  # until 12-11 the raw bus superheat and saturation; since the merge the bus columns are the merged readings on bus-live rows
HYDRO_ENTITIES = ["water_flow", "pump_target", "pump_actual", "water_outlet", "fan_1", "fan_2", "low_pressure_saturation",
                  "compressor_current", "machine_current", "dc_bus", "suction_gas", "cooling_coil_condenser_liquid"] + BUS_HYDRO  # the last two: hp_cycle.INPUTS
# (Tuya name, bus name, Tuya step): the same board reading sent both ways; `pairs` decides which carry the same value.
PAIRS = [("ambient", "bus_ambient", 1), ("water_inlet", "bus_water_inlet", 1), ("water_outlet", "bus_water_outlet", 1),
         ("water_tank", "bus_water_tank", 1), ("suction_gas", "bus_suction_gas", 1), ("evaporator_coil", "bus_evaporator_coil", 1),
         ("cooling_coil_condenser_liquid", "bus_internal_coil", 1), ("discharge_gas", "bus_discharge", 1),
         ("low_pressure_saturation", "bus_low_pressure_saturation", 1), ("suction_superheat", "bus_suction_superheat", 1),
         ("low_pressure", "bus_low_pressure", 1), ("main_eev", "bus_main_eev", 1), ("aux_eev", "bus_assistant_eev", 1),
         ("compressor_frequency", "bus_compressor_frequency", 1), ("fan_1", "bus_fan_1", 1), ("pump_actual", "bus_pump_speed", 0.1),
         ("water_flow", "bus_water_flow", 0.01), ("dc_bus", "bus_dc_bus_voltage", 1), ("electrical_power", "bus_unit_power", 1),
         ("compressor_current", "bus_compressor_current_raw", 0.1), ("heatsink", "bus_reg_0x002d_reserved_temperature_like", 1),
         ("machine_current", "bus_reg_0x0032_unmapped_current_like", 0.1)]
PAIR_ENTITIES = [x for t, b, _ in PAIRS for x in ("raw_" + t, b)]
# Readings merged into one stream (owner 12-11): HA's sensor.heat_pump_<name>_best holds the bus value while the bus is live, else Tuya's, with the
# Tuya history before 12-10 13:25 / 12-11 01:14 merged in. Every figure reads these; raw_<name> reads the Tuya entity (`pairs`), which the recorder excludes from 12-11 08:29.
MERGED = ("suction_superheat", "low_pressure_saturation", "water_outlet", "water_inlet", "ambient", "water_tank", "suction_gas", "evaporator_coil",
          "cooling_coil_condenser_liquid", "discharge_gas", "low_pressure", "main_eev", "aux_eev", "compressor_frequency", "water_flow", "dc_bus",
          "compressor_current", "machine_current", "fan_1", "pump_actual", "electrical_power")
BUS_LIVE = "bus_block_0x0000_replies_per_minute"  # >= 10: the merged sensors read the bus
EXTRA_ENTITIES = {"window": CYCLE_ENTITIES, "cycle": CYCLE_ENTITIES, "bands": CYCLE_ENTITIES + ["water_flow"], "starts": ["water_flow"],
                  "offperiods": ["water_flow", "water_outlet", "low_pressure_saturation"], "aux": ["aux_eev"],
                  "offdecay": ["water_flow", "water_outlet", "low_pressure_saturation", "cooling_coil_condenser_liquid"],
                  "frost": ["water_flow", "water_outlet", "low_pressure_saturation"],
                  "alerts": ["suction_gas", "low_pressure_saturation", "water_outlet"],
                  "hydro": HYDRO_ENTITIES, "gap": HYDRO_ENTITIES, "heatcheck": HYDRO_ENTITIES, "pairs": PAIR_ENTITIES,
                  "raw_detail": ["water_outlet", "low_pressure_saturation", "suction_gas", "cooling_coil_condenser_liquid"],
                  "trace": ["water_outlet", "low_pressure_saturation", "suction_gas", "cooling_coil_condenser_liquid", "water_flow"],
                  "eevfloor": ["water_outlet"], "running": ["water_outlet"],
                  "instruments": ["water_flow", "pump_target", "pump_actual", "water_outlet", "machine_current", "supply_voltage"]}
TEMPERATURES = ("evaporator_coil", "ambient", "water_inlet", "water_outlet", "suction_gas", "cooling_coil_condenser_liquid",
                "low_pressure_saturation")  # |value| > 150 is a corrupt sample
AUX_MAX = 5000  # steps; real aux_eev readings are 5-549, the one corrupt row read 8410453 (findings 12-08 14:20)
OPTIONAL = {"curve_target", BUS_LIVE, *BUS_HYDRO}  # display only; missing before P22 was switched on (12-04 09:06)


def ts(s):
    """CET 'YYYY-MM-DD HH:MM' or 'YYYY-MM-DD HH:MM:SS' (the header's `last data` stamp can be pasted as TO)."""
    fmt = "%Y-%m-%d %H:%M:%S" if s.count(":") == 2 else "%Y-%m-%d %H:%M"
    return dt.datetime.strptime(s, fmt).replace(tzinfo=CET).timestamp()


def cet(t, fmt="%m-%d %H:%M"):
    return dt.datetime.fromtimestamp(t, CET).strftime(fmt)


# ---------- loader ----------
def recorder(q):
    """Run one read-only sqlite query on the Odroid's recorder over ssh; q uses \\" for string quotes."""
    out = subprocess.run(["ssh", "-o", "ConnectTimeout=15", "odroid", f'sqlite3 -separator "|" "file:{DB}?mode=ro" "{q}"'],
                         capture_output=True, text=True, stdin=subprocess.DEVNULL)  # ssh would read the rows of a calling `while read` loop
    if out.returncode != 0:
        sys.exit(f"recorder pull failed: {out.stderr.strip()[:200]}")
    return out.stdout


def parse_states(text, entities):
    """'entity_id|ts|state' lines -> ({entity: [(ts, value)]}, bad samples dropped). Non-numeric states are skipped, corrupt ones dropped and counted."""
    S, bad = {e: [] for e in entities}, 0
    ids = {}
    for e in entities:
        ids.setdefault(entity_id(e), []).append(e)  # one entity may be asked for under two names (ambient and raw_ambient)
    for line in text.splitlines():
        p = line.split("|")
        if len(p) != 3:
            continue
        names = ids.get(p[0])
        if names is None:
            continue  # the __last__ sentinel row of `pull`, or an id not asked for
        try:
            v = float(p[2])
        except ValueError:
            if names[0] != BUS_LIVE:
                continue
            v = 0.0  # the counter unavailable: the bus is down, not carried forward at its last value
        e = names[0]
        base = e[4:] if e.startswith("raw_") else e
        if (base in ("suction_superheat", "bus_suction_superheat") and abs(v) > 50) or (base in TEMPERATURES and abs(v) > 150) or (base == "aux_eev" and abs(v) > AUX_MAX):
            bad += 1
            continue
        for e in names:
            S[e].append((float(p[1]), v))
    return S, bad


LAST = "__last__"


def last_row(text):
    """The `__last__|ts|0` sentinel `pull` appends: the recorder's newest valid row over the entities, with no upper bound. None if absent."""
    for line in text.splitlines():
        p = line.split("|")
        if len(p) == 3 and p[0] == LAST and p[1]:
            return float(p[1])
    return None


def entity_id(e):
    """bus_* names are the RS485 sniffer's entities; raw_* the Tuya integration's own entity even where a merged *_best exists; the rest the Tuya integration's."""
    if e.startswith("bus_"):
        return f"sensor.hp_rs485_sniffer_{e}"
    if e.startswith("raw_"):
        return f"sensor.heat_pump_{e[4:]}"
    return f"sensor.heat_pump_{e}_best" if e in MERGED else f"sensor.heat_pump_{e}"


PULL_VERSION = 2  # 2 (12-13): the bus replies counter keeps its unavailable rows (as 0); a cache file of an older query is pulled again


def cache_key(a, b, entities, extra=""):
    """Keyed by entity ids, not names: a cache file written before a name was remapped to its *_best twin (12-11) is pulled again."""
    return hashlib.sha1(f"{a}|{b}|{','.join(entity_id(e) for e in entities)}|{PULL_VERSION}{extra}".encode()).hexdigest()[:12]


def cache_final(text, b):
    """A cached pull is reused only if the recorder had passed the window's end when it was made; before that the window was still filling."""
    newest = last_row(text)
    return newest is not None and newest >= b


def pull_text(a, b, entities, cache=False, extra=""):
    """The recorder's lines for `pull`, from ONE ssh query (one sqlite snapshot) and one cache file. `extra` = more `union all` selects for the
    same query (`check`); they are part of the cache key."""
    key = cache_key(a, b, entities, extra)
    CACHE.mkdir(parents=True, exist_ok=True)
    f = CACHE / f"{key}.txt"
    if not (cache and f.exists() and cache_final(f.read_text(), b)):
        ids = ",".join(f'\\"{entity_id(e)}\\"' for e in entities)
        # the bus replies counter keeps its unknown / unavailable rows: they mean the bus is down (12-11 13:06 to 12-13 read 100 % live
        # while the board was off, because the last 24 was carried forward); parse_states reads them as 0 replies
        keep = f'(s.state not in (\\"unknown\\",\\"unavailable\\") or m.entity_id = \\"{entity_id(BUS_LIVE)}\\")'
        q = (f'select m.entity_id, s.last_updated_ts, s.state from states s join states_meta m on m.metadata_id=s.metadata_id '
             f'where m.entity_id in ({ids}) and {keep} '
             f'and s.last_updated_ts between {a - 3600} and {b} '
             # plus the last value before the window for each entity, so a slow-changing one (fault_code) is carried in
             f'union all select m.entity_id, s.last_updated_ts, s.state from states_meta m join states s on s.state_id = '
             f'(select s2.state_id from states s2 where s2.metadata_id = m.metadata_id and s2.last_updated_ts < {a - 3600} '
             f'and {keep.replace("s.state", "s2.state")} order by s2.last_updated_ts desc limit 1) '
             f'where m.entity_id in ({ids}) '
             # plus the newest valid row over the entities, unbounded, as a sentinel row (same filter as the rows above)
             f'union all select \\"{LAST}\\", max((select s3.last_updated_ts from states s3 where s3.metadata_id = m.metadata_id '
             f'and s3.state not in (\\"unknown\\",\\"unavailable\\") order by s3.last_updated_ts desc limit 1)), \\"0\\" '
             f'from states_meta m where m.entity_id in ({ids}){extra} order by 2')
        f.write_text(recorder(q))
    return f.read_text()


def pull(a, b, entities, cache=False):
    """(state changes for [a-1h, b], the recorder's newest valid row over `entities`) from `pull_text`.
    The newest row has no upper bound, so a past window that ends in a quiet stretch (rows only on change) is not cut short. A cache file
    without the sentinel (written before 12-10) is pulled again. Errors if any entity returns no rows."""
    text = pull_text(a, b, entities, cache)
    S, bad = parse_states(text, entities)
    last = last_row(text)
    empty = [e for e in entities if not S[e] and e not in OPTIONAL]
    if empty:
        sys.exit(f"ERROR: no rows for {empty} in {cet(a)}..{cet(b)}; check the entity names (states_meta)")
    for e in OPTIONAL:
        if e in entities and not S[e]:
            print(f"# note: no {e} rows in this window (the curve sensor exists since 12-04 09:06, the bus_ sensors since 12-10 13:16); shown as -")
    print(f"# window {cet(a)}..{cet(b)} CET; rows: " + ", ".join(f"{e} {len(S[e])}" for e in entities) +
          f"; bad samples dropped {bad}; last data {cet(last, '%Y-%m-%d %H:%M:%S') if last else '-'}")
    return S, last


def bus_share(rows):
    """Share of grid rows with the bus live (>= 10 block-0x0000 replies a minute), the same rule as the HA *_best templates."""
    return sum(1 for _, r in rows if (r.get(BUS_LIVE) or 0) >= 10) / len(rows) if rows else 0.0


def data_end(b, last):
    """min(b, the recorder's last row + one grid step): the grid never carries values past the last data (12-10 07:16: a 16 min run read 29 min)."""
    return b if last is None else min(b, last + GRID)


def grid(S, a, b):
    """30 s grid of all series, last value carried forward."""
    idx, cur, rows = {k: 0 for k in S}, {k: None for k in S}, []
    for t in range(int(a), math.ceil(b), GRID):
        for k in S:
            while idx[k] < len(S[k]) and S[k][idx[k]][0] <= t:
                cur[k] = S[k][idx[k]][1]
                idx[k] += 1
        rows.append((t, dict(cur)))
    return rows


# ---------- parameter timeline ----------
# A timeline row may name a parameter by its code; the phase logic reads it by role (12-10: two A01 rows were invisible to `period`).
TIMELINE_ALIASES = {"a01": "period", "r12": "floor", "a33": "limit", "0x0061": "global_min", "a17": "opening"}


def timeline_key(name):
    k = name.strip().lower()
    return TIMELINE_ALIASES.get(k, k)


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
            T.setdefault(timeline_key(r["param"]), []).append((ts(r["cet"]), v))  # case-insensitive ("P23" = "p23"); codes map to roles ("A01" = "period")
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


def point9(T, t):
    """Smart frequency point 9 (R08) at t: 70 before the first timeline row (the factory value), else the timeline."""
    return param(T, "r08", t) if "r08" in T and T["r08"][0][0] <= t else 70


BOOST_UNDER_POINT9 = 2  # the display rounds the held speed down by at most 1 Hz (59 at a 60 cap, 49 at 50, 44 at 45); until 12-16 09:1x this was 5,
                        # which at point 9 = 45 read the 39-40 Hz ramp and step-down rows (frequency point 3) as boost (findings 12-16 09:1x)


def boost_hz(T, t):
    """The boost threshold at t: 60 Hz while point 9 is 70 or more (the historical definition), else BOOST_UNDER_POINT9 under point 9, so a
    boost the display rounds down (59 at a 60 Hz cap, 44 at 45) still counts and the ramp's 39-40 Hz rows do not. The hourly floor rise sits
    at 55-60 Hz: under a 60 Hz cap it is indistinguishable from a boost by frequency alone (findings 12-09 03:05)."""
    return min(BOOST_HZ, point9(T, t) - BOOST_UNDER_POINT9)


def boost_sample_hz(T, t):
    """`boost` sampler threshold: 64 Hz historically (above the 60 Hz floor rise), else 2 Hz under point 9."""
    return min(BOOST_SAMPLE_HZ, point9(T, t) - 2)


# ---------- predicates (pure, tested in selftest) ----------
def is_on(hz, hz_next):
    return bool(hz) and hz > 0 and bool(hz_next) and hz_next > 0


def phase(hz, valve, floor, limit, boost=BOOST_HZ):
    """'boost' | 'descent' | 'pinned' | None (ramp, defrost, off). `boost` = the threshold from boost_hz(T, t)."""
    if hz is None or valve is None:
        return None
    if hz >= boost:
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


def sign_defrost_heat(rows):
    """The pump's heat_output reports |outlet - inlet| x flow, unsigned: during a defrost (compressor on, valve >= DEFROST_VALVE) the outlet
    sits below the inlet (12-09 06:22: outlet 29-34 against inlet 41-45, recorder) and the sensor reads +21 to +25 kW while the loop LOSES that
    heat. Negates heat_output on those rows in place (every figure downstream: window, cycle, raw). A shutdown stroke (valve >= 400 with the
    compressor off) is left alone. Returns the number of rows negated."""
    n = 0
    for _, r in rows:
        hz, v, h = r.get("compressor_frequency"), r.get("main_eev"), r.get("heat_output")
        if hz and hz > 0 and v is not None and v >= DEFROST_VALVE and h is not None and h > 0:
            r["heat_output"] = -h
            n += 1
    return n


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
        ph_run = strip_ramp([(t, phase(r.get("compressor_frequency"), r.get("main_eev"), param(T, "floor", t), eff_limit(T, t), boost_hz(T, t))) for t, r in R], s)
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
        p = phase(r["compressor_frequency"], r.get("main_eev"), param(T, "floor", t), eff_limit(T, t), boost_hz(T, t))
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


def defrost_span(rows, o):
    """The rows of one defrost: from the onset, consecutive rows with the compressor on and the valve >= DEFROST_VALVE (the reversal; 12-13
    00:27:00-00:29:00, five rows). Ends at the first row failing that (00:29:30, valve 80). An onset found by the coil jump alone, with no valve
    row at it, gives an empty span (counted in the footer)."""
    out = []
    for t, r in rows:
        if t < o:
            continue
        if (r.get("compressor_frequency") or 0) > 0 and (r.get("main_eev") or 0) >= DEFROST_VALVE:
            out.append((t, r))
        else:
            break
    return out


def defrost_costs(rows, onsets):
    """Per onset: (onset, span minutes, kWh electricity during the reversal, kWh heat during it (negative: taken from the loop, signed by
    sign_defrost_heat), cost in kWh electricity). Cost = the reversal's electricity + the heat it took re-bought at the window's defrost-free
    running el/heat (compressor-on samples outside every span, is_on as in window). Returns (ref el/heat or None, list)."""
    spans = [defrost_span(rows, o) for o in onsets]
    in_span = {t for sp in spans for t, _ in sp}
    el = heat = 0.0
    for i in range(len(rows) - 1):
        t, r = rows[i]
        if t in in_span or not is_on(r.get("compressor_frequency"), rows[i + 1][1].get("compressor_frequency")):
            continue
        w, h = r.get("electrical_power"), r.get("heat_output")
        if w is None or h is None:
            continue
        el += w
        heat += h * 1000
    ref = el / heat if heat > 0 else None
    out = []
    for o, sp in zip(onsets, spans):
        e = sum(r.get("electrical_power") or 0 for _, r in sp) * GRID / 3600 / 1000
        h = sum(r.get("heat_output") or 0 for _, r in sp) * GRID / 3600
        out.append((o, len(sp) * GRID / 60, e, h, e + (-h * ref if ref is not None and h < 0 else 0)))
    return ref, out


def cmd_defrosts(rows, onsets):
    on_h = sum(1 for i in range(len(rows) - 1) if is_on(rows[i][1].get("compressor_frequency"), rows[i + 1][1].get("compressor_frequency"))) * GRID / 3600
    print(f"onsets {len(onsets)} in {on_h:.1f} compressor-hours = {len(onsets) / on_h if on_h else 0:.2f} per compressor-hour")
    ref, costs = defrost_costs(rows, onsets)
    cost_at = {c[0]: c for c in costs}
    print("onset      coil_min(8 min before) probe  probe-coil  min since previous | span min  kWh el  kWh heat  cost kWh el")
    prev = None
    for o in onsets:
        coil = [r.get("evaporator_coil") for t, r in rows if o - 480 <= t < o and r.get("evaporator_coil") is not None]
        probe = next((r.get("ambient") for t, r in rows if t >= o), None)
        cm = min(coil) if coil else None
        print(f"{cet(o)}  {cm if cm is not None else '-':>6}  {probe if probe is not None else '-':>5}  "
              f"{(probe - cm) if (probe is not None and cm is not None) else '-':>5}  {((o - prev) / 60) if prev else '-':>6} | "
              f"{cost_at[o][1]:8.1f}  {cost_at[o][2]:6.2f}  {cost_at[o][3]:8.2f}  {cost_at[o][4]:11.2f}")
        prev = o
    e_all = integrate_kwh(rows, "electrical_power", unit_w=1.0)
    tot = sum(c[4] for c in costs)
    print(f"# defrost cost {tot:.2f} kWh el = {100 * tot / e_all if e_all else 0:.1f} % of the window's {e_all:.2f} kWh el; "
          f"defrost-free running el/heat {ref if ref is None else round(ref, 3)}; empty spans (coil-jump onset, no valve row): "
          f"{sum(1 for c in costs if c[1] == 0)}")
    print("# cost = electricity during the reversal (compressor on, valve >= 440) + the heat it took from the loop re-bought at the "
          "defrost-free el/heat; NOT included: the stop and restart boost that may follow, and a lower COP while the coil warms")
    strokes = sum(1 for i in range(1, len(rows)) if (rows[i][1].get("main_eev") or 0) >= 400 and not (rows[i][1].get("compressor_frequency") or 0) > 0
                  and (rows[i - 1][1].get("main_eev") or 0) < 400)
    print(f"# shutdown strokes (valve >= 400 with compressor off), NOT counted: {strokes}")


def cmd_daily(rows, T, onsets):
    days = {}
    for s, e in runs(rows):
        d = days.setdefault(cet(s, "%m-%d"), {"starts": 0, "run": 0.0, "midnight": ts(cet(s, "%Y-%m-%d 00:00"))})
        d["starts"] += 1
        d["run"] += (e - s) / 60
    print("day    starts  starts/h  run min med  on-hours  defrosts  probe@floor  coil@floor  P23  P01  floor/lim/open/per (at 12:00)")
    for day, d in days.items():
        A = d["midnight"]
        R = [(t, r) for t, r in rows if A <= t < A + 86400]
        hours = (min(R[-1][0], rows[-1][0]) - R[0][0]) / 3600 if R else 0
        fl = [r for t, r in R if r.get("compressor_frequency") and abs(r["compressor_frequency"] - param(T, "floor", t)) <= FLOOR_TOL and (r.get("main_eev") or 999) < 400]
        n_def = sum(1 for o in onsets if A <= o < A + 86400)
        mid = A + 43200
        print(f"{day}  {d['starts']:6}  {d['starts'] / hours if hours else 0:8.2f}  {d['run'] / d['starts'] if d['starts'] else 0:11.0f}  "
              f"{d['run'] / 60:8.1f}  {n_def:8}  {q([r['ambient'] for r in fl if r.get('ambient') is not None]):>11}  "
              f"{q([r['evaporator_coil'] for r in fl if r.get('evaporator_coil') is not None]):>10}  "
              f"{'HA' if ha_curve(T, mid) else param(T, 'p23', mid) if 'p23' in T else '-':>3}  {param(T, 'p01', mid) if 'p01' in T else '-':>3}  "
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


def window_stats(rows, T, onsets):
    """The figures of the `window` row; `check` prints the same ones."""
    a, b = rows[0][0], rows[-1][0]
    hours = (b - a) / 3600
    starts = [s for s, e in runs(rows) if a <= s]
    on = [(rows[i][1], rows[i + 1][1]) for i in range(len(rows) - 1)
          if is_on(rows[i][1].get("compressor_frequency"), rows[i + 1][1].get("compressor_frequency"))]
    boost = sum(1 for r, _ in on if (r.get("compressor_frequency") or 0) >= boost_hz(T, (a + b) / 2))
    e_all, h_all = integrate_kwh(rows, "electrical_power", unit_w=1.0), integrate_kwh(rows, "heat_output", unit_w=1000.0)
    e_on, h_on = integrate_kwh(rows, "electrical_power", True, unit_w=1.0), integrate_kwh(rows, "heat_output", True, unit_w=1000.0)
    heat_w = [r.get("heat_output") for r, _ in on if r.get("heat_output") is not None]
    ideal, of_ideal, skipped = cycle_columns(rows, h_all)
    probe = [r["ambient"] for _, r in rows if r.get("ambient") is not None]
    return {"a": a, "b": b, "hours": hours, "starts": len(starts), "on": len(on), "boost": boost, "e_all": e_all, "h_all": h_all, "e_on": e_on,
            "h_on": h_on, "heat_w": heat_w, "ideal": ideal, "of_ideal": of_ideal, "skipped": skipped,
            "out_c": el_weighted_mean(on, "water_outlet"), "probe": st.mean(probe) if probe else None}


def cmd_window(rows, T, onsets):
    w = window_stats(rows, T, onsets)
    a, b, hours, on, out_c = w["a"], w["b"], w["hours"], w["on"], w["out_c"]
    e_all, h_all, e_on, h_on, heat_w = w["e_all"], w["h_all"], w["e_on"], w["h_on"], w["heat_w"]
    mid = (a + b) / 2
    print("window                         hours  starts  starts/h  on-h  boost%  defrosts | kWh el all  kWh heat all  el/heat | "
          "kWh el on  kWh heat on  el/heat  mean kW out  outlet C |   ideal  of ideal | floor/lim/open/per (mid)")
    print(f"{cet(a)}..{cet(b, '%H:%M')}  {hours:5.2f}  {w['starts']:6}  {w['starts'] / hours if hours else 0:8.2f}  "
          f"{on * GRID / 3600:4.1f}  {100 * w['boost'] / on if on else 0:5.0f}%  {sum(1 for o in onsets if a <= o <= b):8} | "
          f"{e_all:10.2f}  {h_all:12.2f}  {e_all / h_all if h_all else 0:7.3f} | "
          f"{e_on:9.2f}  {h_on:11.2f}  {e_on / h_on if h_on else 0:7.3f}  {st.mean(heat_w) if heat_w else 0:11.2f}  "
          f"{f'{out_c:.1f}' if out_c is not None else '-':>8} | "
          f"{w['ideal']:>8}  {w['of_ideal']:>8} | "
          f"{param(T, 'floor', mid):.0f}/{eff_limit(T, mid):.0f}/{param(T, 'opening', mid):.0f}/{param(T, 'period', mid):.0f}")
    probe = w["probe"]
    print(f"# COP all {h_all / e_all if e_all else 0:.2f}, compressor on {h_on / e_on if e_on else 0:.2f}; probe mean {f'{probe:.1f}' if probe is not None else '-'} C over the window (`weather` ends with the service's)")
    print("# outlet C = electricity-weighted mean water outlet while running: the water the compressor condensed against (compare settings on it, "
          "not on the curve target; the pump controls on the return, so a hysteresis or flow change moves the target or the split, not this)")
    print("# el/heat = kWh electricity per kWh heat (1/COP) from the pump's own W readings integrated on the 30 s grid; 'all' includes off "
          "periods and standby, 'on' compressor-on samples only; post-defrost minutes are NOT excluded here (a defrost is a cost of the window; its heat counts NEGATIVE)")
    print("# ideal = electricity-weighted mean ideal-cycle COP over compressor-on samples; of ideal = kWh heat all / the heat the electricity used "
          "while running would have bought in the ideal cycle (off-period electricity is not in the denominator); condensing is assumed "
          f"(water outlet + {hp_cycle.CONDENSING_APPROACH_K:.0f} K); skipped compressor-on samples: {w['skipped']}")


# ---------- tariff ----------
# EPBiH households, two-tariff meter, fixed CET all year (epbih.ba "Tarifni modeli", read 2026-12-15): the lower tariff runs 13-16 and 22-07
# Monday to Saturday and all day Sunday. Prices: what an extra kWh costs on the bill of 2026-12-29, the red block:
# (energy 0.1210 / 0.0605 + network 0.0853 / 0.0426 + renewables fee 0.003524) * 1.17 VAT; single rate (0.1650 + 0.003524) * 1.17, the 0.1650 from the 2025-09-01 list
# as read on znamjato.com. Until 2026-12-31 the green block without VAT and fee (0.1988 / 0.0994 / 0.1590). The selftest compares them with the cost sensor in configuration.yaml. Too high for a
# period where house and pump together stay near or under the red limit (about 1000 kWh per 30 days). Owner confirmed the meter and the utility 2026-12-15.
TARIFF_LOW_HOURS = ((13, 16), (22, 24), (0, 7))
TARIFF_KM_PER_KWH = {"high": 0.2455, "low": 0.1248, "single": 0.1972}


def tariff_block(t):
    """'low' or 'high' for a CET timestamp: Sunday is low all day; otherwise low inside TARIFF_LOW_HOURS (hour start inclusive, end exclusive)."""
    d = dt.datetime.fromtimestamp(t, CET)
    if d.weekday() == 6:
        return "low"
    return "low" if any(a <= d.hour < b for a, b in TARIFF_LOW_HOURS) else "high"


def tariff_kwh(rows, key="electrical_power", unit_w=1.0):
    """kWh of `key` per calendar day and block, from the 30 s grid: {day: {'high': kWh, 'low': kWh}}; unit_w = the reading's unit in W, as in
    integrate_kwh (1000 for heat_output, which is signed: a defrost's heat counts against its block)."""
    days = {}
    for t, r in rows[:-1]:
        v = r.get(key)
        if v is None:
            continue
        d = days.setdefault(cet(t, "%m-%d"), {"high": 0.0, "low": 0.0})
        d[tariff_block(t)] += v * unit_w * GRID / 3600 / 1000
    return days


def tariff_heat_columns(el, heat):
    """(COP in the higher block, COP in the lower block, feninga per kWh of heat at the two rates) for one {'high', 'low'} pair of electricity and heat kWh;
    None where the block used under 0.1 kWh or made no heat, and no price under 0.1 kWh of heat."""
    def cop(b):
        return heat[b] / el[b] if el[b] >= 0.1 and heat[b] > 0 else None
    total = heat["high"] + heat["low"]
    return cop("high"), cop("low"), 100 * tariff_cost(el)[0] / total if total >= 0.1 else None


def tariff_starts(rows):
    """Compressor starts per calendar day and block, on the same blocks as tariff_kwh: {day: {'high': n, 'low': n}}. A run already going
    when the window opens is not a start."""
    days = {}
    for s, _ in runs(rows):
        if s != rows[0][0]:
            days.setdefault(cet(s, "%m-%d"), {"high": 0, "low": 0})[tariff_block(s)] += 1
    return days


def tariff_cost(d):
    """(two-rate cost, single-rate cost) in KM for one day's {'high', 'low'} kWh."""
    two = d["high"] * TARIFF_KM_PER_KWH["high"] + d["low"] * TARIFF_KM_PER_KWH["low"]
    return two, (d["high"] + d["low"]) * TARIFF_KM_PER_KWH["single"]


def cmd_tariff(rows):
    days = tariff_kwh(rows)
    starts, weekday = tariff_starts(rows), {cet(t, "%m-%d"): cet(t, "%a") for t, _ in rows}
    heats, none = tariff_kwh(rows, "heat_output", 1000.0), {"high": 0.0, "low": 0.0}

    def tail(el, heat):
        hi, lo, price = ("-" if v is None else f"{v:.2f}" for v in tariff_heat_columns(el, heat))
        return f"  {hi:>8}  {lo:>7}  {price:>16}"
    print("day    weekday  kWh high  kWh low  low share  cost KM (two-rate)  cost KM (single)  starts high  starts low  COP high  COP low  feninga/kWh heat")
    tot, tot_heat = {"high": 0.0, "low": 0.0}, {"high": 0.0, "low": 0.0}
    for day, d in days.items():
        two, one = tariff_cost(d)
        e = d["high"] + d["low"]
        print(f"{day}  {weekday[day]:>7}  {d['high']:8.2f}  {d['low']:7.2f}  {d['low'] / e if e else 0:9.0%}  {two:18.2f}  {one:16.2f}  "
              f"{starts.get(day, {}).get('high', 0):11d}  {starts.get(day, {}).get('low', 0):10d}" + tail(d, heats.get(day, none)))
        for b in tot:
            tot[b] += d[b]
            tot_heat[b] += heats.get(day, none)[b]
    two, one = tariff_cost(tot)
    e = tot["high"] + tot["low"]
    print(f"total           {tot['high']:8.2f}  {tot['low']:7.2f}  {tot['low'] / e if e else 0:9.0%}  {two:18.2f}  {one:16.2f}  "
          f"{sum(d['high'] for d in starts.values()):11d}  {sum(d['low'] for d in starts.values()):10d}" + tail(tot, tot_heat))
    print("# COP = heat / electricity of the block, off periods and defrosts included, heat from the board's own figure (Tuya; reads lower since firmware 2.2.0, 12-14: compare on one side of it); feninga/kWh heat = the two-rate cost over the heat: the judge of a"
          " tariff shift on days of like outside temperature, read with the total cost and the room: heating more than needed in the lower block lowers it too")
    print("# electricity from the pump's own W reading on the 30 s grid (standby and the base-plate heater included; an externally fed backup heater is not);"
          " blocks by the EPBiH household tariff in CET (lower 13-16, 22-07 Mon-Sat, all Sunday); prices of the red block with fees and VAT (without VAT and at the green block until 2026-12-31: do not compare with older printouts);"
          " the first and last day cover only the window's part of them")


def on_samples(rows):
    """[(t, row)] of the compressor-on grid samples (is_on)."""
    return [(rows[i][0], rows[i][1]) for i in range(len(rows) - 1)
            if is_on(rows[i][1].get("compressor_frequency"), rows[i + 1][1].get("compressor_frequency"))]


def el_weighted_mean(on, key):
    """Electricity-weighted mean of `key` over compressor-on sample pairs (what the compressor's kWh were spent against); None without data."""
    num = den = 0.0
    for r, _ in on:
        w, v = r.get("electrical_power"), r.get(key)
        if w and v is not None:
            num += w * v
            den += w
    return num / den if den else None


def cycle_columns(rows, heat_kwh):
    """(ideal, of ideal, skipped) strings for the `window` row. CoolProp missing: both columns read hp_cycle.NEEDS_VENV."""
    try:
        cyc, skipped = hp_cycle.evaluate(on_samples(rows))
    except hp_cycle.CoolPropMissing:
        return hp_cycle.NEEDS_VENV, hp_cycle.NEEDS_VENV, "n/a"
    s = hp_cycle.summarise(cyc, GRID)
    if s is None:
        return "-", "-", skipped
    return f"{s['ideal_w']:.2f}", f"{heat_kwh / hp_cycle.ideal_kwh(cyc, GRID):.3f}", skipped


def need_cycle(cmd_line):
    """`cycle` needs CoolProp: one line naming the command to run, before anything is pulled."""
    if not hp_cycle.available():
        sys.exit(f"cycle needs CoolProp (R290 properties), which this interpreter does not have: run {hp_cycle.VENV_HINT} {cmd_line}")


def cmd_cycle(rows):
    on = on_samples(rows)
    print(f"R290 ideal cycle, condensing ASSUMED = water outlet + {hp_cycle.CONDENSING_APPROACH_K:.0f} K; samples = compressor-on grid samples; "
          "measured COP and of ideal use the evaluated samples only")
    print("start      stop   min |     n  Te med  Tc med  ideal med  ideal el-wtd  measured COP  of ideal | skipped")
    fmt = lambda s, sk, label: (f"{label} | {s['n']:5}  {s['te']:6.1f}  {s['tc']:6.1f}  {s['ideal_med']:9.2f}  {s['ideal_w']:12.2f}  "
                                f"{s['measured_cop']:12.2f}  {s['of_ideal']:8.3f} | {sk:7}") if s else f"{label} | no evaluated samples | {sk:7}"
    for s0, e0 in runs(rows):
        cyc, sk = hp_cycle.evaluate([(t, r) for t, r in on if s0 <= t < e0])
        end_mark = "+" if e0 >= rows[-1][0] else " "
        print(fmt(hp_cycle.summarise(cyc, GRID), sk, f"{cet(s0)} {cet(e0, '%H:%M')}{end_mark}{(e0 - s0) / 60:4.0f}"))
    cyc, sk = hp_cycle.evaluate(on)
    print(fmt(hp_cycle.summarise(cyc, GRID), sk, f"{'total':17}{'':5}"))
    n, d_gauge, d_abs, bad = hp_cycle.pressure_check(on)
    print(f"low-pressure check: low_pressure - saturation pressure at low_pressure_saturation: median {d_gauge:+.2f} bar against gauge, "
          f"{d_abs:+.2f} bar against absolute (n {n}, not evaluable {bad}); the sensor is gauge bar floored to whole bars" if n else
          f"low-pressure check: no evaluable samples (not evaluable {bad})")
    med, below, n = discharge_check(cyc)
    print(f"discharge check: median (discharge_gas - isentropic discharge temperature) {med:+.1f} K, samples with discharge below it {below} of {n}"
          if n else "discharge check: no samples")


def discharge_check(cyc):
    """(median of discharge_gas - t2s, samples with discharge below t2s, samples) over evaluated samples that have a discharge reading."""
    d = [r["discharge_gas"] - c["t2s"] for _, r, c in cyc if r.get("discharge_gas") is not None]
    return (st.median(d) if d else None), sum(1 for x in d if x < 0), len(d)


OFF_HEATER_W = hp_instruments.CABLE_W  # an off-period sample at or above this reads as the base-plate heater being on (about 85 W; the pump's own standby is 20-25 W)
OFF_PROBE_C = 2    # probe at or below this: the heater's regime
OFF_FLOW_MIN = 0.1  # m3/h: below this median flow the circulation pump is stopped


def off_periods(rows):
    """Gaps between two consecutive runs (runs(): the compressor reads 0 from the run's stop to the next start). Returns one dict per gap:
    start, minutes, probe / power / flow sample lists, plus thermosiphoning deltas (coil_dt, te_dt, out_dt, c_pr_end, te_end).
    A defrost is compressor-on, so it never lies inside a gap; the shutdown stroke (valve >= 400, compressor off) stays in the gap it ends.
    Time before the first run and after the last run is not a gap."""
    rr, out = runs(rows), []
    for (_, e0), (s1, _) in zip(rr, rr[1:]):
        seg = [r for t, r in rows if e0 <= t < s1]
        coils = [r["evaporator_coil"] for r in seg if r.get("evaporator_coil") is not None]
        tes = [r["low_pressure_saturation"] for r in seg if r.get("low_pressure_saturation") is not None]
        outs = [r["water_outlet"] for r in seg if r.get("water_outlet") is not None]
        c_pr = [r["evaporator_coil"] - r["ambient"] for r in seg if r.get("evaporator_coil") is not None and r.get("ambient") is not None]
        out.append({"start": e0, "minutes": (s1 - e0) / 60, "n": len(seg),
                    "probe": [r["ambient"] for r in seg if r.get("ambient") is not None],
                    "power": [r["electrical_power"] for r in seg if r.get("electrical_power") is not None],
                    "flow": [r["water_flow"] for r in seg if r.get("water_flow") is not None],
                    "coil_dt": (coils[-1] - coils[0]) if len(coils) >= 2 else None,
                    "te_dt": (tes[-1] - tes[0]) if len(tes) >= 2 else None,
                    "out_dt": (outs[-1] - outs[0]) if len(outs) >= 2 else None,
                    "c_pr_end": c_pr[-1] if c_pr else None,
                    "te_end": tes[-1] if tes else None})
    return out


def heater_share(power):
    return sum(1 for p in power if p >= OFF_HEATER_W) / len(power) if power else None


def cmd_offperiods(rows):
    P = off_periods(rows)
    print("off period (compressor 0, between two runs; defrosts are compressor-on and not in here)")
    print("start         min  probe med  W med  share >= %d W  flow med m3/h  coil dT   Te dT  c-pr end  out dT" % OFF_HEATER_W)
    pct = lambda x: "-" if x is None else f"{100 * x:.0f}%"
    sf = lambda x, w=7: "-" if x is None else f"{x:+.1f}"
    for p in P:
        print(f"{cet(p['start'])}  {p['minutes']:4.0f}  {q(p['probe']):>9}  {q(p['power'], '{:.0f}'):>5}  {pct(heater_share(p['power'])):>12}  {q(p['flow'], '{:.2f}'):>13}  "
              f"{sf(p.get('coil_dt')):>7}  {sf(p.get('te_dt')):>6}  {sf(p.get('c_pr_end')):>8}  {sf(p.get('out_dt')):>6}")
    buckets, stopped = off_buckets(P)
    for label, G in buckets:
        pw, fl = [x for p in G for x in p["power"]], [x for p in G for x in p["flow"]]
        cdt = [p["coil_dt"] for p in G if p.get("coil_dt") is not None]
        tdt = [p["te_dt"] for p in G if p.get("te_dt") is not None]
        cpr = [p["c_pr_end"] for p in G if p.get("c_pr_end") is not None]
        odt = [p["out_dt"] for p in G if p.get("out_dt") is not None]
        print(f"{label}: {len(G)} periods, {sum(p['minutes'] for p in G):.0f} min, W med {q(pw, '{:.0f}')}, share >= {OFF_HEATER_W} W {pct(heater_share(pw))}, "
              f"flow med {q(fl, '{:.2f}')} m3/h, coil dT med {q(cdt, '{:+.1f}')}, Te dT med {q(tdt, '{:+.1f}')}, c-pr end med {q(cpr, '{:+.1f}')}, out dT med {q(odt, '{:+.1f}')} (samples pooled over the periods)")
    print(f"# periods {len(P)}; a period's probe is the median of its samples; time before the first and after the last run is not counted; "
          f"coil/Te/out dT = end - start across the off period (coil warming with held Te > probe + 2 K signals off-cycle thermosiphoning); "
          f"{len(stopped)} period(s) with flow median < {OFF_FLOW_MIN} m3/h (circulation pump stopped, e.g. DP 1 off) are listed but left out of the buckets")


OFFDECAY_MIN = (0.5, 1, 1.5, 2, 3, 5, 10, 15, 20)  # minutes after the stop
OFFDECAY_KEYS = (("te", "low_pressure_saturation"), ("coil", "evaporator_coil"), ("liq", "cooling_coil_condenser_liquid"), ("out", "water_outlet"), ("probe", "ambient"))


def off_decay(rows, probe=None):
    """{park step: [{minute: {te, coil, liq, out, probe}}]} per off period, on the grid row at each minute after the stop. The park is the valve's
    median from 4 min after the stop (the homing sweep is over); a period too short to park (about 5 min), or outside `probe` (lo, hi; its median), is left out."""
    at, out = dict(rows), {}
    for p in off_periods(rows):
        if not p["probe"] or (probe and not probe[0] <= st.median(p["probe"]) <= probe[1]):
            continue
        end = p["start"] + p["minutes"] * 60
        parked = [r["main_eev"] for t, r in rows if p["start"] + 240 <= t < end - 60 and r.get("main_eev") is not None]
        if not parked:
            continue
        out.setdefault(round(st.median(parked)), []).append(
            {m: {k: at[p["start"] + m * 60].get(e) for k, e in OFFDECAY_KEYS} for m in OFFDECAY_MIN if p["start"] + m * 60 < end and p["start"] + m * 60 in at})
    return out


def cmd_offdecay(rows, probe=None):
    print("medians at each minute after the compressor stops, by the valve's standby park (steps); C, Te-pr = Te - ambient probe, Te-c = Te - coil (vapour still condensing in the coil holds Te above it)")
    print(f"{'park':>5} {'min':>5} {'n':>4} {'Te':>6} {'Te-pr':>6} {'Te-c':>6} {'coil':>6} {'liq':>6} {'out':>6} {'probe':>6}")
    for park, P in sorted(off_decay(rows, probe).items()):
        for m in OFFDECAY_MIN:
            V = [p[m] for p in P if m in p and p[m]["te"] is not None and p[m]["probe"] is not None]
            if V:
                col = lambda k: q([v[k] for v in V if v[k] is not None])
                print(f"{park:>5} {m:>5} {len(V):>4} {col('te'):>6} {q([v['te'] - v['probe'] for v in V]):>6} {q([v['te'] - v['coil'] for v in V if v['coil'] is not None]):>6} {col('coil'):>6} {col('liq'):>6} {col('out'):>6} {col('probe'):>6}")


THAW_C = 0.25  # the coil has left the melting plateau at its first reading above this (bus step 0.5 K, so 0.5 C)


def coil_thaw(rows, probe=None):
    """Per off period: start, park, median probe, minutes of the run before it, off minutes, and `thaw` = minutes from the stop until the coil first reads above
    THAW_C (None = it never did before the next start: whatever held it at 0 C, frost for one, was still there). Same period filter as off_decay."""
    ran, out = {e: (e - s) / 60 for s, e in runs(rows)}, []
    for p in off_periods(rows):
        if not p["probe"] or (probe and not probe[0] <= st.median(p["probe"]) <= probe[1]):
            continue
        end = p["start"] + p["minutes"] * 60
        seg = [(t, r) for t, r in rows if p["start"] <= t < end]
        parked = [r["main_eev"] for t, r in seg if p["start"] + 240 <= t < end - 60 and r.get("main_eev") is not None]
        out.append({"start": p["start"], "park": round(st.median(parked)) if parked else None, "probe": st.median(p["probe"]), "ran": ran.get(p["start"]),
                    "off": p["minutes"], "thaw": next(((t - p["start"]) / 60 for t, r in seg if (r.get("evaporator_coil") or 0) > THAW_C), None)})
    return out


def cmd_coil_thaw(rows, probe=None):
    P = coil_thaw(rows, probe)
    print(f"\nper stop: minutes until the coil first reads above {THAW_C} C; never = still at or under it at the next start")
    print("stop         park  probe  ran min  off min  thaw min")
    for p in P:
        print(f"{cet(p['start'])}  {p['park'] or '-':>4}  {p['probe']:5.1f}  {p['ran'] or 0:7.1f}  {p['off']:7.1f}  {'never' if p['thaw'] is None else format(p['thaw'], '.1f'):>8}")
    for park in sorted({p["park"] for p in P if p["park"]}):
        G = [p for p in P if p["park"] == park]
        print(f"# park {park}: {len(G)} stops, thaw med {q([p['thaw'] for p in G if p['thaw'] is not None])} min, never {sum(p['thaw'] is None for p in G)}")


FROST_AGES = ((8, 15), (15, 30))  # run age in minutes: past the start transient, then the floor
FROST_THAW_SPLIT = 4.0  # min of thaw before a run: at or under = little frost carried in, over = more


def air_carnot(probe, out):
    """Carnot COP between the outdoor air and the condensing water (outlet + CONDENSING_APPROACH_K). `of ideal` starts from the measured Te, so an evaporator
    loss is invisible to it; measured COP over this figure shows it."""
    tc = out + hp_cycle.CONDENSING_APPROACH_K
    return (tc + hp_cycle.K) / (tc - probe) if tc - probe >= hp_cycle.MIN_LIFT_K else None


def frost_runs(rows, onsets, probe=None):
    """Per run that follows an off period: the thaw time of that off period, the run's number since the last defrost (None before the window's first), whether a
    defrost falls in the run, and per FROST_AGES bin the sums and medians. Rows from a defrost onset on are left out of the run."""
    stops, out = {round(p["start"] + p["off"] * 60): p for p in coil_thaw(rows, probe)}, []
    for s, e in runs(rows):
        p = stops.get(round(s))
        if p is None:
            continue
        inside = [o for o in onsets if s <= o < e]
        past = [o for o in onsets if o < s]
        rec = {"start": s, "el": integrate_kwh([(t, r) for t, r in rows if s <= t <= e], "electrical_power", unit_w=1.0), "thaw": p["thaw"], "off": p["off"], "defrost": bool(inside),
               "nth": sum(1 for s2, _ in runs(rows) if past[-1] < s2 <= s) if past else None, "age": {}}
        for lo, hi in FROST_AGES:
            R = [r for t, r in rows if s + lo * 60 <= t < min([e, s + hi * 60] + inside) and (r.get("compressor_frequency") or 0) > 0
                 and all(r.get(k) is not None for k in ("electrical_power", "heat_output", "ambient", "water_outlet", "low_pressure_saturation"))]
            C = [(r, air_carnot(r["ambient"], r["water_outlet"])) for r in R]
            C = [(r, c) for r, c in C if c]
            if C:
                heat, best = sum(r["heat_output"] * 1000 for r, _ in C), sum(r["electrical_power"] * c for r, c in C)
                med = lambda f: st.median(f(r) for r, _ in C)
                rec["age"][(lo, hi)] = {"n": len(C), "hz": med(lambda r: r["compressor_frequency"]), "p_te": med(lambda r: r["ambient"] - r["low_pressure_saturation"]),
                                        "probe": med(lambda r: r["ambient"]), "out": med(lambda r: r["water_outlet"]), "heat": st.mean(r["heat_output"] for r, _ in C),
                                        "cop": heat / sum(r["electrical_power"] for r, _ in C), "air": heat / best}
        out.append(rec)
    return out


def frost_chains(F):
    """The runs of frost_runs grouped into chains that end with a run holding a defrost. Per chain of 3 or more runs with a figure at 8-15 min: ref = median of-air of
    its first two runs, last = of its last, and excess = electricity above what the ref efficiency would have used, sum of el x (1 - of air / ref)."""
    chains, cur = [], []
    for f in F:
        cur.append(f)
        if f["defrost"]:
            chains.append(cur)
            cur = []
    out = []
    for c in chains + [cur]:
        G = [f for f in c if FROST_AGES[0] in f["age"]]
        if len(G) >= 3:
            air = [f["age"][FROST_AGES[0]]["air"] for f in G]
            ref = st.median(air[:2])
            out.append({"start": G[0]["start"], "end": G[-1]["start"], "n": len(G), "closed": c[-1]["defrost"], "ref": ref, "last": air[-1],
                        "el": sum(f["el"] for f in G), "excess": sum(f["el"] * (1 - a / ref) for f, a in zip(G, air))})
    return out


def cmd_frost(rows, onsets, probe=None):
    F = frost_runs(rows, onsets, probe)
    print("per run by the frost carried in: thaw = minutes the coil stayed at 0 C in the stop before it, nth = run number since the last defrost, D = a defrost falls in the run")
    print("start         nth  thaw | " + " | ".join(f"{lo}-{hi} min: n   Hz  p-Te probe  out  heat   COP  ofair" for lo, hi in FROST_AGES))
    for f in F:
        cells = [f["age"].get(a) for a in FROST_AGES]
        print(f"{cet(f['start'])} {'D' if f['defrost'] else ' '} {f['nth'] or '-':>3} {'never' if f['thaw'] is None else format(f['thaw'], '.1f'):>5} | " + " | ".join(
            f"{c['n']:12} {c['hz']:4.0f} {c['p_te']:5.1f} {c['probe']:5.1f} {c['out']:4.0f} {c['heat']:5.2f} {c['cop']:5.2f} {c['air']:6.3f}" if c else f"{'-':>54}" for c in cells))
    for lab, G in ((f"thaw <= {FROST_THAW_SPLIT:g}", [f for f in F if f["thaw"] is not None and f["thaw"] <= FROST_THAW_SPLIT]),
                   (f"thaw >  {FROST_THAW_SPLIT:g}", [f for f in F if f["thaw"] is None or f["thaw"] > FROST_THAW_SPLIT])):
        for a in FROST_AGES:
            C = [f["age"][a] for f in G if a in f["age"]]
            print(f"# {lab} min, age {a[0]}-{a[1]}: {len(C)} runs, medians: " + ", ".join(f"{n} {q([c[k] for c in C], fm)}" for n, k, fm in (
                ("Hz", "hz", "{:.0f}"), ("p-Te", "p_te", "{:.1f}"), ("probe", "probe", "{:.1f}"), ("out", "out", "{:.1f}"), ("heat", "heat", "{:.2f}"), ("COP", "cop", "{:.2f}"), ("ofair", "air", "{:.3f}"))))
    for c in frost_chains(F):
        print(f"# chain {cet(c['start'])}..{cet(c['end'])}: {c['n']} runs, {'ends in a defrost' if c['closed'] else 'no defrost at its end'}; ofair 8-15 min first two {c['ref']:.3f}, last {c['last']:.3f} "
              f"({100 * (c['last'] / c['ref'] - 1):+.0f} %); el {c['el']:.2f} kWh, excess over the first two runs' efficiency {c['excess']:+.2f} kWh")
    cost = [x[4] for x in defrost_costs(rows, onsets)[1] if x[4] is not None]
    print(f"# defrosts in the window: {len(cost)}, cost med {q(cost, '{:.2f}')} kWh el each (`defrosts`; the stop and restart it causes are not in it)")
    print("# ofair = heat / (electricity x Carnot COP between the outdoor probe and the water outlet + 2 K, assumed): it sees an evaporator loss, which `of ideal` cannot; "
          "compare at one age and near-equal probe and outlet")


def off_buckets(P):
    """([(label, periods)], stopped): periods split by their median probe, <= OFF_PROBE_C and above. A period whose median flow is below
    OFF_FLOW_MIN has the circulation pump stopped (a DP 1 off), so its power is no heater reading: it goes to `stopped`, in no bucket."""
    run_p = [p for p in P if not (p["flow"] and st.median(p["flow"]) < OFF_FLOW_MIN)]
    stopped = [p for p in P if p not in run_p]
    probe_ok = [p for p in run_p if p["probe"]]
    return [(f"probe <= +{OFF_PROBE_C} C", [p for p in probe_ok if st.median(p["probe"]) <= OFF_PROBE_C]),
            (f"probe >  +{OFF_PROBE_C} C", [p for p in probe_ok if st.median(p["probe"]) > OFF_PROBE_C])], stopped


def value_at(series, t):
    """Last value of a time-sorted [(ts, v)] series at or before t; None before its first row."""
    i = bisect.bisect_right(series, (t, float("inf"))) - 1
    return series[i][1] if i >= 0 else None


def aux_events(S, a, b):
    """Non-zero aux_eev recorder rows in [a, b) as (t, value, compressor on, discharge_gas). Each row is classified by the last compressor_frequency
    row at or before it (on = frequency > 0), not by the 30 s grid: a pulse shorter than 30 s is invisible on the grid, and the grid's forward fill would
    give it the state of the previous grid point."""
    return [(t, v, (value_at(S["compressor_frequency"], t) or 0) > 0, value_at(S["discharge_gas"], t))
            for t, v in S["aux_eev"] if a <= t < b and v]


HYDRO_KEYS = (("hz", "compressor_frequency"), ("heat", "heat_output"), ("w", "electrical_power"), ("ia", "compressor_current"),
              ("im", "machine_current"), ("vdc", "dc_bus"), ("flow", "water_flow"),
              ("pt", "pump_target"), ("pa", "pump_actual"), ("split", None), ("fan1", "fan_1"), ("fan2", "fan_2"),
              ("probe", "ambient"), ("coil", "evaporator_coil"), ("te", "low_pressure_saturation"), ("sh", "suction_superheat"),
              ("dis", "discharge_gas"), ("out", "water_outlet"), ("ret", "water_inlet"))


HYDRO_PHASES = ("boost", "rise", "ramp-up", "step-down", "descent", "pinned", "off")
RAMP_WITHIN = 900  # s: a floor-band row before a boost that starts within this of the run start is the ramp passing through (as strip_ramp)


def run_marks(rows, T, onsets):
    """{run start: (first boost t, first floor-phase t after it)} for every run; None where absent. Labels that depend on the run's history
    (ramp-up / step-down / rise) read it."""
    marks = {}
    for s, e in runs(rows):
        fb = ffab = None
        for t, r in rows:
            if t < s or t >= e:
                continue
            ph = phase(r.get("compressor_frequency"), r.get("main_eev"), param(T, "floor", t), eff_limit(T, t), boost_hz(T, t))
            if fb is None and ph == "boost":
                fb = t
            elif fb is not None and ffab is None and ph in ("descent", "pinned"):
                ffab = t
                break
        marks[s] = (fb, ffab)
    return marks


def hydro_label(r, hz_next, t, T, onsets, marks=None, start=None):
    """'boost' | 'rise' | 'ramp-up' | 'step-down' | 'descent' | 'pinned' | 'off' | None. Off = compressor 0 now and next; running phases as
    `phase()`; a running row in no phase is 'ramp-up' before the run's first boost (a floor-band row there too, when the boost starts within
    RAMP_WITHIN of the run start) and 'step-down' after it; a boost-threshold row after the run's first floor phase is 'rise'; the stop
    transient and the 20 min after a defrost onset are None. Without marks (no run context) the history labels fall back to 'ramp-up' / 'boost'."""
    hz = r.get("compressor_frequency")
    if hz is not None and hz == 0 and hz_next is not None and hz_next == 0:
        return "off"
    if not is_on(hz, hz_next) or in_post_defrost(t, onsets):
        return None
    ph = phase(hz, r.get("main_eev"), param(T, "floor", t), eff_limit(T, t), boost_hz(T, t))
    fb, ffab = (marks or {}).get(start, (None, None))
    if ph == "boost":
        return "rise" if ffab is not None and t > ffab else "boost"
    if ph in ("descent", "pinned"):
        return "ramp-up" if fb is not None and t < fb and start is not None and fb - start <= RAMP_WITHIN else ph
    return "ramp-up" if fb is None or t < fb else "step-down"


def hydro_key(by, t, T, rec, probe):
    """The group a hydro row belongs to, or None to skip it. by == 'opening': the run's opening 60 s in (`run_index`), off rows between runs in
    their own group, dropped when a probe range is given (an off period belongs to no start); a run outside the range is skipped."""
    if by == "day":
        return cet(t, "%m-%d")
    if by == "all":  # `check`: the whole period as one group
        return "all"
    if by == "opening":
        if rec is None:
            return None if probe else "off (between runs)"
        if probe and not (rec["probe"] is not None and probe[0] <= rec["probe"] <= probe[1]):
            return None
        o = "-" if rec["opening"] is None else f"{rec['opening']:.0f}"
        return f"open {o}" + (f" probe {probe[0]:g}..{probe[1]:g}" if probe else "")
    return (f"floor {param(T, 'floor', t):.0f} lim {eff_limit(T, t):.0f} "
            f"open {param(T, 'opening', t):.0f} per {param(T, 'period', t):.0f} pump {param(T, 'pump', t)}")


def hydro_groups(rows, T, onsets, by, probe=None):
    """{group: {label: {key: [values]}}}; split = water_outlet - water_inlet when both present."""
    groups = {}
    idx = run_index(rows, T, onsets)
    marks = run_marks(rows, T, onsets)
    ideal_ok = hp_cycle.available()
    for i in range(len(rows) - 1):
        t, r = rows[i]
        rec = run_at(idx, t)
        lab = hydro_label(r, rows[i + 1][1].get("compressor_frequency"), t, T, onsets, marks, rec["start"] if rec else None)
        if not lab:
            continue
        key = hydro_key(by, t, T, rec, probe)
        if key is None:
            continue
        g = groups.setdefault(key, {}).setdefault(lab, {k: [] for k in [k for k, _ in HYDRO_KEYS] + ["c_te", "p_te", "bsh", "bte", "cyc", "duty"]})
        if lab != "off" and r.get("electrical_power") is not None and r.get("heat_output") is not None:
            g["duty"].append(r["heat_output"] - r["electrical_power"] / 1000)
        if ideal_ok and lab != "off" and r.get("electrical_power") and r.get("heat_output") is not None:
            c = hp_cycle.ideal_cycle(*(r.get(k) for k in hp_cycle.INPUTS))
            if c is not None:
                g["cyc"].append((r["electrical_power"], r["heat_output"], c["ideal_cop"]))
        for k, e in HYDRO_KEYS:
            if e is None:
                if r.get("water_outlet") is not None and r.get("water_inlet") is not None:
                    g["split"].append(r["water_outlet"] - r["water_inlet"])
            elif r.get(e) is not None:
                g[k].append(r[e])
        te = r.get("low_pressure_saturation")
        if te is not None and r.get("evaporator_coil") is not None:
            g["c_te"].append(r["evaporator_coil"] - te)
        if te is not None and r.get("ambient") is not None:
            g["p_te"].append(r["ambient"] - te)
        if (r.get(BUS_LIVE) or 0) >= 10:  # bus-live rows: the merged readings are the bus's 0.5 / 0.1 K values
            if r.get("suction_superheat") is not None:
                g["bsh"].append(r["suction_superheat"])
            if te is not None:
                g["bte"].append(te)
    return groups


GAP_HZ_BINS = ((30, 36, "30-36"), (37, 43, "37-43"), (44, 52, "44-52"), (53, 66, "53-66"), (67, 120, "67+"))
GAP_AGE_BINS = ((0, 180, "0-3 min"), (180, 480, "3-8 min"), (480, 900, "8-15 min"), (900, 1800, "15-30 min"), (1800, 10 ** 9, "30+ min"))
GAP_OFF_BINS = ((0, 600, "<10 min"), (600, 1200, "10-20 min"), (1200, 2400, "20-40 min"), (2400, 10 ** 9, "40+ min"))  # the off period before the run
GAP_VALVE_BINS = ((0, 100, "<=100"), (101, 160, "101-160"), (161, 220, "161-220"), (221, 999, ">220"))  # main EEV steps, as boost_bucket


def gap_bins(hz, sh, age):
    """(Hz bin, SH bucket, age bin) labels for one running row; None where the value is missing or outside the bins. SH buckets: '<=2', '3',
    '4', '5', '>=6' (whole-degree Tuya superheat; a bus 0.5 K value is rounded half up)."""
    hb = next((lab for lo, hi, lab in GAP_HZ_BINS if hz is not None and lo <= hz <= hi), None)
    sb = None
    if sh is not None and -50 < sh < 50:
        v = int(sh + 0.5) if sh >= 0 else int(sh - 0.5)
        sb = "<=2" if v <= 2 else ">=6" if v >= 6 else str(v)
    ab = next((lab for lo, hi, lab in GAP_AGE_BINS if age is not None and lo <= age < hi), None)
    return hb, sb, ab


def valve_bin(valve):
    """Label of a main EEV position (steps); None when missing."""
    return next((lab for lo, hi, lab in GAP_VALVE_BINS if valve is not None and lo <= valve <= hi), None)


def off_bin(off_s):
    """Label of the off period before a run (s), None when there is no previous run in the window."""
    return next((lab for lo, hi, lab in GAP_OFF_BINS if off_s is not None and lo <= off_s < hi), None)


def gap_cells(rows, T, onsets, age=None, probe=None):
    """{'sh': {(hz bin, sh bucket): cell}, 'age': {(hz bin, age bin): cell}, 'off': {off bin: cell}, 'valve': {(hz bin, valve bin): cell}};
    cell = {c_te, p_te, p_gas, c_gas, duty, sh, cyc, w, heat, out} lists over the running rows outside the post-defrost 20 min (any phase, the stop
    transient excluded). p_gas = probe - suction gas, c_gas = coil - suction gas: the gap columns that do not share Te with the superheat (SH =
    suction gas - Te, so p-Te = p_gas + SH by construction). 'off' holds the ramp-up rows only (hydro_label), keyed by the length of the off
    period before their run: a warm-up loss grows with it, a sensor lag does not. age = (lo, hi) minutes of run age: only rows at lo <= age < hi
    are counted (a valve bin is a clock in a normal run, so a valve effect is read inside one age bin); rows in no run are out when age is given.
    probe = (lo, hi): only rows whose ambient probe reads lo <= probe <= hi (a lift filter: ofid is not flat against lift, so a boost-against-floor
    comparison at matched age is read inside one probe band; audit 12-17 00:1x). Every cell also holds 'runs', the set of run starts its rows came from."""
    idx = run_index(rows, T, onsets)
    marks = run_marks(rows, T, onsets)
    ideal_ok = hp_cycle.available()
    cells = {"sh": {}, "age": {}, "off": {}, "valve": {}}
    new = lambda: {"c_te": [], "p_te": [], "p_gas": [], "c_gas": [], "duty": [], "sh": [], "cyc": [], "w": [], "heat": [], "out": [], "liq_out": [], "ret_liq": [], "runs": set()}
    prev_stop = {idx[j]["start"]: idx[j - 1]["stop"] for j in range(1, len(idx))}
    for i in range(len(rows) - 1):
        t, r = rows[i]
        hz = r.get("compressor_frequency")
        if not is_on(hz, rows[i + 1][1].get("compressor_frequency")) or in_post_defrost(t, onsets):
            continue
        rec = run_at(idx, t)
        hb, sb, ab = gap_bins(hz, r.get("suction_superheat"), (t - rec["start"]) if rec else None)
        if hb is None:
            continue
        if age is not None and (rec is None or not (age[0] * 60 <= t - rec["start"] < age[1] * 60)):
            continue
        if probe is not None and (r.get("ambient") is None or not (probe[0] <= r["ambient"] <= probe[1])):
            continue
        te = r.get("low_pressure_saturation")
        keys = [("sh", (hb, sb)), ("age", (hb, ab)), ("valve", (hb, valve_bin(r.get("main_eev"))))]
        if rec and hydro_label(r, rows[i + 1][1].get("compressor_frequency"), t, T, onsets, marks, rec["start"]) == "ramp-up":
            ob = off_bin(rec["start"] - prev_stop[rec["start"]] if rec["start"] in prev_stop else None)
            keys.append(("off", (ob, ob)))
        for table, key in keys:
            if key[1] is None:
                continue
            c = cells[table].setdefault(key if table != "off" else key[0], new())
            if rec:
                c["runs"].add(rec["start"])
            for k, e in (("w", "electrical_power"), ("heat", "heat_output"), ("out", "water_outlet")):
                if r.get(e) is not None:
                    c[k].append(r[e])
            if te is not None and r.get("evaporator_coil") is not None:
                c["c_te"].append(r["evaporator_coil"] - te)
            if te is not None and r.get("ambient") is not None:
                c["p_te"].append(r["ambient"] - te)
            gas = r.get("suction_gas")
            if gas is not None and r.get("ambient") is not None:
                c["p_gas"].append(r["ambient"] - gas)
            if gas is not None and r.get("evaporator_coil") is not None:
                c["c_gas"].append(r["evaporator_coil"] - gas)
            if r.get("heat_output") is not None and r.get("electrical_power") is not None:
                c["duty"].append(r["heat_output"] - r["electrical_power"] / 1000)
            if r.get("suction_superheat") is not None:
                c["sh"].append(r["suction_superheat"])
            if (r.get(BUS_LIVE) or 0) >= 10 and r.get("cooling_coil_condenser_liquid") is not None:
                liq = r["cooling_coil_condenser_liquid"]
                if r.get("water_outlet") is not None:
                    c["liq_out"].append(liq - r["water_outlet"])
                if r.get("water_inlet") is not None:
                    c["ret_liq"].append(r["water_inlet"] - liq)
            if ideal_ok and r.get("electrical_power") and r.get("heat_output") is not None:
                cy = hp_cycle.ideal_cycle(*(r.get(k) for k in hp_cycle.INPUTS))
                if cy is not None:
                    c["cyc"].append((r["electrical_power"], r["heat_output"], cy["ideal_cop"]))
    return cells


def cmd_gap(rows, T, onsets, age=None, probe=None):
    cells = gap_cells(rows, T, onsets, age, probe)
    if age is not None:
        print(f"# rows restricted to run age {age[0]:g}-{age[1]:g} min (--age); table C is empty unless the ramp-up falls inside it")
    if probe is not None:
        print(f"# rows restricted to probe {probe[0]:g}..{probe[1]:g} C (--probe): one lift band, so table B compares boost against floor at matched age and lift")
    order = {lab: i for i, (_, _, lab) in enumerate(GAP_HZ_BINS)}
    sh_order = {k: i for i, k in enumerate(("<=2", "3", "4", "5", ">=6"))}
    print("# table A: Hz bin x suction superheat, running rows outside the post-defrost 20 min (every phase)")
    print(f"{'Hz':6} {'SH':4} {'n':>6} {'c-Te':>5} {'p-Te':>5} {'p-gas':>5} {'c-gas':>5} {'duty':>5}")
    for (hb, sb), c in sorted(cells["sh"].items(), key=lambda kv: (order[kv[0][0]], sh_order[kv[0][1]])):
        print(f"{hb:6} {sb:4} {max(len(c['c_te']), len(c['p_te']), len(c['duty'])):6} {q(c['c_te']):>5} {q(c['p_te']):>5} {q(c['p_gas']):>5} {q(c['c_gas']):>5} {q(c['duty']):>5}")
    age_order = {lab: i for i, (_, _, lab) in enumerate(GAP_AGE_BINS)}
    print("# table B: Hz bin x run age (minutes since the run's start)")
    print(f"{'Hz':6} {'age':10} {'n':>6} {'ideal':>10} {'ofid':>10} {'c-Te':>5} {'p-Te':>5} {'SH':>4} {'duty':>5} {'liq-out':>7} {'ret-liq':>7}")
    for (hb, ab), c in sorted(cells["age"].items(), key=lambda kv: (order[kv[0][0]], age_order[kv[0][1]])):
        ideal, ofid = hydro_ideal(c["cyc"])
        print(f"{hb:6} {ab:10} {max(len(c['c_te']), len(c['p_te']), len(c['duty'])):6} {ideal:>10} {ofid:>10} {q(c['c_te']):>5} {q(c['p_te']):>5} {q(c['sh']):>4} {q(c['duty']):>5} {q(c['liq_out']):>7} {q(c['ret_liq']):>7}")
    off_order = {lab: i for i, (_, _, lab) in enumerate(GAP_OFF_BINS)}
    print("# table C: ramp-up rows by the off period before the run (warm-up: the deficit grows with the off length; a sensor lag does not)")
    print(f"{'off before':10} {'n':>6} {'W':>5} {'heat':>5} {'duty':>5} {'ideal':>10} {'ofid':>10} {'out':>4} {'p-Te':>5} {'SH':>4}")
    for ob, c in sorted(cells["off"].items(), key=lambda kv: off_order[kv[0]]):
        ideal, ofid = hydro_ideal(c["cyc"])
        print(f"{ob:10} {len(c['w']):6} {q(c['w'], '{:.0f}'):>5} {q(c['heat']):>5} {q(c['duty']):>5} {ideal:>10} {ofid:>10} {q(c['out'], '{:.0f}'):>4} {q(c['p_te']):>5} {q(c['sh']):>4}")
    valve_order = {lab: i for i, (_, _, lab) in enumerate(GAP_VALVE_BINS)}
    print("# table D: Hz bin x main EEV position (steps), running rows (what the valve position does to the gaps at a fixed speed)")
    print(f"{'Hz':6} {'valve':8} {'n':>6} {'runs':>5} {'SH':>4} {'c-Te':>5} {'p-Te':>5} {'p-gas':>5} {'ideal':>10} {'ofid':>10} {'duty':>5} {'liq-out':>7} {'ret-liq':>7}")
    for (hb, vb), c in sorted(cells["valve"].items(), key=lambda kv: (order[kv[0][0]], valve_order[kv[0][1]])):
        ideal, ofid = hydro_ideal(c["cyc"])
        print(f"{hb:6} {vb:8} {max(len(c['c_te']), len(c['p_te']), len(c['duty'])):6} {len(c['runs']):5} {q(c['sh']):>4} {q(c['c_te']):>5} {q(c['p_te']):>5} {q(c['p_gas']):>5} {ideal:>10} {ofid:>10} {q(c['duty']):>5} {q(c['liq_out']):>7} {q(c['ret_liq']):>7}")
    print("# medians; c-Te = coil - Te, p-Te = probe - Te, p-gas = probe - suction gas, c-gas = coil - suction gas (whole-degree Tuya sensors unless the bus is live), "
          "liq-out = condenser liquid - water outlet and ret-liq = water inlet - condenser liquid on bus-live rows (liquid seal / subcooling), "
          "duty = heat - W kW; ideal / ofid as hydro; the stop transient and defrost rows are out; a cell's n is the most populated of its columns; "
          "table C: the first run of the window has no off bin")


HEAT_KW_PER_M3H_K = 1.163  # water: 1000 kg/m3 x 4.186 kJ/kg K / 3600 s


def heatcheck_rows(rows, T, onsets):
    """{(phase, source): [heat_output - flow x (out - in) x 1.163]} over running rows; source = 'bus' on bus-live rows (>= 10 replies a
    minute, water temperatures in 0.5 K steps), else 'tuya' (whole degrees)."""
    idx = run_index(rows, T, onsets)
    marks = run_marks(rows, T, onsets)
    out = {}
    for i in range(len(rows) - 1):
        t, r = rows[i]
        rec = run_at(idx, t)
        lab = hydro_label(r, rows[i + 1][1].get("compressor_frequency"), t, T, onsets, marks, rec["start"] if rec else None)
        if not lab or lab == "off":
            continue
        if None in (r.get("heat_output"), r.get("water_flow"), r.get("water_outlet"), r.get("water_inlet")):
            continue
        calc = r["water_flow"] * (r["water_outlet"] - r["water_inlet"]) * HEAT_KW_PER_M3H_K
        src = "bus" if (r.get(BUS_LIVE) or 0) >= 10 else "tuya"
        out.setdefault((lab, src), []).append(r["heat_output"] - calc)
    return out


OFF_AGE_BINS = ((0, 3, "0-3 min"), (3, 8, "3-8 min"), (8, 15, "8-15 min"), (15, 1e9, "15+ min"))  # minutes since the stop


def heatcheck_off(rows):
    """Off periods with the circulation running: {(age label, source): [(raw outlet - inlet, heat_output), ...]}. No heat is made there, so the raw split late in
    the stop is the water sensors' own offset, which the in/out compensation (C10) is there to cancel; early minutes still carry the condenser's heat."""
    out = {}
    for p in off_periods(rows):
        for t, r in rows:
            if not p["start"] <= t < p["start"] + 60 * p["minutes"]:
                continue
            if None in (r.get("heat_output"), r.get("water_flow"), r.get("water_outlet"), r.get("water_inlet")) or r["water_flow"] < 1:
                continue
            age = (t - p["start"]) / 60
            lab = next(l for lo, hi, l in OFF_AGE_BINS if lo <= age < hi)
            src = "bus" if (r.get(BUS_LIVE) or 0) >= 10 else "tuya"
            out.setdefault((lab, src), []).append((r["water_outlet"] - r["water_inlet"], r["heat_output"]))
    return out


def cmd_heatcheck_off(rows):
    d = heatcheck_off(rows)
    print(f"{'off, since stop':15} {'source':6} {'n':>6} {'raw split K: mean':>17} {'median':>6} {'heat kW: mean':>13} {'median':>6} {'zero %':>6}")
    order = [l for _, _, l in OFF_AGE_BINS]
    for (lab, src) in sorted(d, key=lambda k: (k[1], order.index(k[0]))):
        sp, ht = [x[0] for x in d[(lab, src)]], [x[1] for x in d[(lab, src)]]
        print(f"{lab:15} {src:6} {len(sp):6} {st.mean(sp):17.2f} {st.median(sp):6.2f} {st.mean(ht):13.2f} {st.median(ht):6.2f} {100 * sum(1 for x in ht if x == 0) / len(ht):6.0f}")
    print("# compressor off, flow >= 1 m3/h: no heat is made, so the raw split late in the stop is the water sensors' offset, which C10 cancels: judge C10 by it. The means are per "
          "row, so long stops weigh most; a stop with no later start in the window is left out")
    print("# heat_output is Tuya's in both source rows. Since firmware 2.2.0 it reads 0 once the compressor has stopped, at any C10 (12-14 16:17, C10 0), so that 0 says nothing about C10; "
          "a value in the first minute can be the last running one, published late")


POSTSTOP_MIN = 5       # minutes after a stop over which the leftover heat is summed
POSTSTOP_OFFSET_MIN = 10  # the stop's own sensor offset is its median raw split from this minute on


def poststop_heat(rows):
    """Per stop: the heat still passed to the water in the first POSTSTOP_MIN minutes, flow x (raw split - the stop's own offset) x 1.163. Every row of those minutes
    must be bus-live with the circulation running, and 3 such rows must exist from minute POSTSTOP_OFFSET_MIN on; any other stop is left out (cmd_poststop prints how many).
    `first` is the first grid row's part: the split of the running pump may still stand in it. `board` is None when a heat reading is missing."""
    out = []
    for p in off_periods(rows):
        seg = [((t - p["start"]) / 60, r) for t, r in rows if p["start"] <= t < p["start"] + 60 * p["minutes"]]
        ok = [(m, r["water_flow"], r["water_outlet"] - r["water_inlet"], r.get("heat_output")) for m, r in seg
              if None not in (r.get("water_flow"), r.get("water_outlet"), r.get("water_inlet")) and r["water_flow"] >= 1 and (r.get(BUS_LIVE) or 0) >= 10]
        late, early = [x[2] for x in ok if x[0] >= POSTSTOP_OFFSET_MIN], [x for x in ok if x[0] < POSTSTOP_MIN]
        if len(late) < 3 or len(early) < POSTSTOP_MIN * 60 / GRID:
            continue
        off = st.median(late)
        kwh, heat = [f * (d - off) * HEAT_KW_PER_M3H_K * GRID / 3600 for _, f, d, _ in early], [x[3] for x in early]
        out.append({"start": p["start"], "offset": off, "kwh": sum(kwh), "first": kwh[0], "board": None if None in heat else sum(heat) * GRID / 3600})
    return out


def cmd_poststop(rows):
    d = poststop_heat(rows)
    if not d:
        print(f"# heat after a stop: 0 of {len(off_periods(rows))} stops usable (off the bus, without flow, a missing temperature, or too short to read the offset)")
        return
    k, board = [x["kwh"] for x in d], [x["board"] for x in d if x["board"] is not None]
    print(f"heat still passed to the water in the first {POSTSTOP_MIN} min after a stop, kWh per stop: n {len(k)} of {len(off_periods(rows))} stops, mean {st.mean(k):.3f}, median {st.median(k):.3f}, "
          f"min {min(k):.3f}, max {max(k):.3f}; without its first {GRID} s row: mean {st.mean([x['kwh'] - x['first'] for x in d]):.3f}; "
          f"counted by the board: mean {f'{st.mean(board):.3f}' if board else '-'} (n {len(board)})")
    print(f"# flow x (outlet - inlet - the stop's own median split from minute {POSTSTOP_OFFSET_MIN} on) x 1.163. Left out: a stop off the bus, with a flow under 1 m3/h or a missing "
          f"temperature in its first {POSTSTOP_MIN} min, or with fewer than 3 good rows from minute {POSTSTOP_OFFSET_MIN} on; a stop with no later start in the window is not counted at all")


def cmd_heatcheck(rows, T, onsets):
    d = heatcheck_rows(rows, T, onsets)
    print(f"{'phase':9} {'source':6} {'n':>6} {'median kW':>9} {'under %':>7} {'over %':>6}")
    for (lab, src) in sorted(d, key=lambda k: (HYDRO_PHASES.index(k[0]), k[1])):
        v = d[(lab, src)]
        under = 100 * sum(1 for x in v if x < 0) / len(v)
        over = 100 * sum(1 for x in v if x > 0) / len(v)
        print(f"{lab:9} {src:6} {len(v):6} {st.median(v):9.2f} {under:7.0f} {over:6.0f}")
    print("# heat_output (board, whole kW) minus water flow m3/h x (outlet - inlet) x 1.163; bus = bus-live rows (0.5 K water temperatures), tuya = whole-degree rows; "
          "under / over = share of rows where the board reads less / more than the computed value (the rest equal)")


def hydro_ideal(cyc):
    """(ideal, ofid) strings for one phase group from its [(W, heat kW, ideal COP)] samples: ideal = electricity-weighted ideal-cycle COP,
    ofid = heat / the heat the electricity would buy in the ideal cycle (the per-phase of ideal, as `window` computes it over a window).
    '-' with no samples; hp_cycle.NEEDS_VENV without CoolProp."""
    if not hp_cycle.available():
        return hp_cycle.NEEDS_VENV, hp_cycle.NEEDS_VENV
    if not cyc:
        return "-", "-"
    el = sum(w for w, _, _ in cyc)
    ideal_w = sum(w * ic for w, _, ic in cyc)
    return f"{ideal_w / el:.2f}", f"{sum(h * 1000 for _, h, _ in cyc) / ideal_w:.3f}"


def cmd_hydro(rows, T, onsets, by, probe=None):
    groups = hydro_groups(rows, T, onsets, by, probe)
    print(f"{'group':53} {'phase':9} {'n':>5} {'Hz':>4} {'heat':>5} {'W':>5} {'Ic':>4} {'Im':>4} {'Vdc':>4} {'COP':>4} {'ideal':>10} {'ofid':>10} {'duty':>5} {'flow':>5} {'pump t/a':>9} {'split K':>7} {'split p90':>9} "
          f"{'fan1':>5} {'fan2':>5} {'probe':>5} {'coil':>5} {'Te':>5} {'c-Te':>4} {'p-Te':>4} {'SH':>3} {'dis':>4} {'out':>4} {'ret':>4} "
          f"{'nbus':>4} {'bSH':>4} {'bSHp10':>6} {'bTe':>5}")
    for key, labs in groups.items():
        for lab in HYDRO_PHASES:
            g = labs.get(lab)
            if not g or not g["hz"]:
                continue
            sp = sorted(g["split"])
            p90 = sp[min(len(sp) - 1, int(len(sp) * 0.9))] if sp else 0
            ideal, ofid = hydro_ideal(g["cyc"]) if lab != "off" else ("-", "-")
            print(f"{key:53} {lab:9} {len(g['hz']):5} {q(g['hz'], '{:.0f}'):>4} {q(g['heat']):>5} {q(g['w'], '{:.0f}'):>5} {q(g['ia']):>4} {q(g['im']):>4} "
                  f"{q(g['vdc'], '{:.0f}'):>4} {hydro_cop(g):>4} {ideal:>10} {ofid:>10} {q(g['duty']):>5} {q(g['flow'], '{:.2f}'):>5} "
                  f"{q(g['pt'], '{:.0f}'):>4}/{q(g['pa'], '{:.0f}'):<4} {q(g['split']):>7} {p90:9.1f} {q(g['fan1'], '{:.0f}'):>5} {q(g['fan2'], '{:.0f}'):>5} "
                  f"{q(g['probe'], '{:.0f}'):>5} {q(g['coil'], '{:.0f}'):>5} {q(g['te'], '{:.0f}'):>5} {q(g['c_te'], '{:.0f}'):>4} {q(g['p_te'], '{:.0f}'):>4} {q(g['sh'], '{:.0f}'):>3} {q(g['dis'], '{:.0f}'):>4} "
                  f"{q(g['out'], '{:.0f}'):>4} {q(g['ret'], '{:.0f}'):>4} {len(g['bsh']):4} {q(g['bsh']):>4} {p10(g['bsh']):>6} {q(g['bte']):>5}")
    print("# medians per phase; split = water outlet - inlet (integer sensors); pump t/a = pump target / actual %; Te = low-pressure saturation temperature; "
          "off = compressor 0 between runs; post-defrost 20 min excluded; the timeline's 'pump' value labels the group; "
          "Ic / Im / Vdc = compressor current A, machine current A, DC bus V (medians); COP = median heat / median W (running phases); "
          f"ideal / ofid = electricity-weighted ideal-cycle COP and heat / ideal heat per phase (hp_cycle: Tc = outlet + {hp_cycle.CONDENSING_APPROACH_K:.0f} K assumed; "
          "rows missing a cycle input skipped); duty = heat - W (the evaporator's kW, median of per-row values); ramp-up / step-down = running rows in no phase before / after the run's first boost; "
          "rise = a boost-threshold row after the run's first floor phase; c-Te = coil - Te and p-Te = probe - Te, medians of the per-row differences; "
          "nbus / bSH / bSHp10 / bTe = bus-live rows (from 12-10 13:16) and the merged superheat median and 10th percentile and Te on them "
          "(0.5 / 0.1 K steps; whole degrees elsewhere)"
          + ("; --by opening: the group is the opening 60 s after the run's start (the band served); off rows between runs are their own group"
             + (f"; only runs whose start probe lies in [{probe[0]:g}, {probe[1]:g}]" if probe else "") if by == "opening" else ""))


def p10(v):
    """10th percentile (nearest rank, one decimal), '-' when empty."""
    if not v:
        return "-"
    s_ = sorted(v)
    return f"{s_[int(len(s_) * 0.1)]:.1f}"


def hydro_cop(g):
    """median heat kW / median W, running phases only; '-' when either is missing or W is under 300 (off)."""
    if not g["heat"] or not g["w"]:
        return "-"
    w = st.median(g["w"])
    return "-" if w < 300 else f"{st.median(g['heat']) * 1000 / w:.2f}"


def cmd_aux(S, a, b):
    ev = aux_events(S, a, b)
    print(f"{entity_id('aux_eev')} non-zero recorder rows in the window: {len(ev)}")
    for label, X in (("compressor on ", [e for e in ev if e[2]]), ("compressor off", [e for e in ev if not e[2]])):
        if not X:
            print(f"{label}: 0 rows")
            continue
        dis = [e[3] for e in X if e[3] is not None]
        print(f"{label}: {len(X)} rows, first {cet(X[0][0])}, last {cet(X[-1][0])}, aux_eev {min(e[1] for e in X):.0f}..{max(e[1] for e in X):.0f}, "
              f"discharge_gas at the rows {f'{min(dis):.0f}..{max(dis):.0f} C' if dis else '-'}")
    print("# each row is classified by the last compressor_frequency row at or before it; corrupt rows (> %d) are dropped and counted in the header" % AUX_MAX)


ROOM_STATS = (("room", "sensor.wifi_t_h_temperature"), ("ambient", entity_id("ambient")),   # merged twins: their statistics carry the Tuya
              ("curve target", "sensor.heat_pump_curve_target"), ("water inlet", entity_id("water_inlet")),  # ones back to 12-02 (12-11)
              ("water outlet", entity_id("water_outlet")), ("flow m3/h", entity_id("water_flow")))
ROOM_OFF_FLOW = 0.3   # an hour whose MINIMUM flow is under this held a stopped circulation pump (DP 1 off): an outage hour, not a curve reading


def room_flag(flow_min):
    """'OFF' when the hour's minimum flow is under ROOM_OFF_FLOW (circulation stopped inside the hour: DP 1 off 12-16 10:29-11:40 read 0.00
    while the hourly means stayed 1.5 and 0.6, so the mean cannot flag a partial hour), '' at or above it or when the statistic is missing
    (no claim without the instrument)."""
    return "OFF" if flow_min is not None and flow_min < ROOM_OFF_FLOW else ""


def room_derived(h):
    """(target - inlet, water mean) for one hour's means, each None when an input is missing. The pump controls on the return (inlet), so
    the hourly inlet mean sits under the curve target by the cycling offset (2-3 K at P01 5); the water mean (inlet + outlet) / 2 is what the
    radiators run at and what the room answers to. A hysteresis (P01) or flow change moves the offset or the split, not the mean the house
    needs; the mean is the figure a curve change is judged by (findings 12-16)."""
    tgt, inl, out = h.get("sensor.heat_pump_curve_target"), h.get(entity_id("water_inlet")), h.get(entity_id("water_outlet"))
    off = tgt - inl if tgt is not None and inl is not None else None
    mean = (inl + out) / 2 if inl is not None and out is not None else None
    return off, mean


def hourly_rows(text, ids):
    """Parse 'statistic_id|start_ts|mean' lines into {start_ts: {statistic_id: mean}}; an empty mean is skipped."""
    H = {}
    for line in text.splitlines():
        p = line.split("|")
        if len(p) != 3 or p[0] not in ids or not p[2]:
            continue
        H.setdefault(float(p[1]), {})[p[0]] = float(p[2])
    return H


def pull_hourly(a, b, ids, col="mean"):
    """Hourly means (or another statistics column: min, max) from the recorder's long-term statistics (statistics joined to statistics_meta
    on statistic_id), read-only."""
    quoted = ",".join(f'\\"{i}\\"' for i in ids)
    text = recorder(f"select m.statistic_id, s.start_ts, s.{col} from statistics s join statistics_meta m on m.id=s.metadata_id "
                    f"where m.statistic_id in ({quoted}) and s.start_ts >= {a} and s.start_ts < {b} order by 2")
    H = hourly_rows(text, ids)
    empty = [i for i in ids if not any(i in v for v in H.values())]
    if empty:
        sys.exit(f"ERROR: no statistics rows for {empty} in {cet(a)}..{cet(b)}; check statistic_id (statistics_meta)")
    return H


def cmd_room(a, b):
    ids = [i for _, i in ROOM_STATS]
    flow = entity_id("water_flow")
    H = pull_hourly(a, b, ids)
    Hmin = pull_hourly(a, b, [flow], col="min")
    print("hour (CET)    " + "  ".join(f"{n:>12}" for n, _ in ROOM_STATS) + f"  {'target-inlet':>12}  {'water mean':>12}"
          "      (hourly mean of the recorder statistics, degC; the hour in progress has no row yet)")
    for t in sorted(H):
        off, mean = room_derived(H[t])
        cells = [f"{H[t][i]:12.1f}" if i in H[t] else f"{'-':>12}" for i in ids]
        cells += [f"{off:12.1f}" if off is not None else f"{'-':>12}", f"{mean:12.1f}" if mean is not None else f"{'-':>12}"]
        flag = room_flag(Hmin.get(t, {}).get(flow))
        print(f"{cet(t)}   " + "  ".join(cells) + (f"  {flag}" if flag else ""))
    print("# target-inlet = the cycling offset (the pump controls on the return, between target - P01 - 1 and target + 2); water mean = (inlet + outlet) / 2,"
          " what the radiators run at: judge a curve, hysteresis or flow change by the water mean and the room, never by the target;"
          f" OFF = the hour's minimum flow under {ROOM_OFF_FLOW} m3/h (circulation stopped inside it, DP 1 off): leave the hour out of a by-probe table")


HOLD_BAND_C = 3   # probe band width of `roomhold`


def hold_groups(H, off_hours, setting):
    """{(probe band low, setting label): [(t, K/h, room, water mean)]} over hours with both neighbours present, the setting the same through
    the three hours and no stopped circulation in them. K/h = (room next hour - room previous hour) / 2. `setting(t)` labels an hour."""
    room, amb = "sensor.wifi_t_h_temperature", entity_id("ambient")
    G = {}
    for t in sorted(H):
        three = (t - 3600, t, t + 3600)
        if any(room not in H.get(x, {}) or x in off_hours for x in three) or amb not in H[t]:
            continue
        labels = {setting(x) for x in three} | {setting(t + 7199)}
        mean = room_derived(H[t])[1]
        if len(labels) != 1 or mean is None:
            continue
        band = int(H[t][amb] // HOLD_BAND_C * HOLD_BAND_C)
        G.setdefault((band, labels.pop()), []).append((t, (H[t + 3600][room] - H[t - 3600][room]) / 2, H[t][room], mean))
    return G


def spans_of(hours):
    """Number of separate stretches in a list of hour starts: hours of one stretch are not independent."""
    return sum(1 for i, t in enumerate(hours) if i == 0 or t - hours[i - 1] > 3600)


def ha_curve(T, t):
    """Whether Home Assistant ran the curve at t; before the first ha_curve row it did not."""
    return "ha_curve" in T and T["ha_curve"][0][0] <= t and param(T, "ha_curve", t) != 0


def heating_setting(T, t):
    """'HA curve' while Home Assistant moves P23 with the weather (timeline row ha_curve = 1, 2, ...: a new number for
    every edit of its helpers, 0 = off; P23 then has no rows of its own),
    else 'curve P23/P24' while the heating curve (P22) is on, 'fixed P05' while it is off."""
    if ha_curve(T, t):
        return f"HA curve {param(T, 'ha_curve', t):.0f}"
    if param(T, "p22", t):
        return f"curve {param(T, 'p23', t):.0f}/{param(T, 'p24', t):.0f}"
    return f"fixed {param(T, 'p05', t):.0f}"


def cmd_roomhold(a, b):
    T = timeline()
    H = pull_hourly(a, b, [i for _, i in ROOM_STATS])
    flow = entity_id("water_flow")
    off = {t for t, v in pull_hourly(a, b, [flow], col="min").items() if room_flag(v.get(flow))}
    G = hold_groups(H, off, lambda t: heating_setting(T, t))
    print("probe C   setting         hours  spans  room K/h  room C  water mean C")
    for band, label in sorted(G):
        g = G[(band, label)]
        print(f"{band:3d}..{band + HOLD_BAND_C:<3d}  {label:<14}  {len(g):5d}  {spans_of([x[0] for x in g]):5d}  {st.mean(x[1] for x in g):+8.3f}  "
              f"{st.mean(x[2] for x in g):6.2f}  {st.mean(x[3] for x in g):12.1f}")
    print("# hours whose setting held from the hour before to the hour after (timeline); K/h = centred change of the hourly room mean; a span is one"
          " stretch of consecutive hours, so few spans is an episode and not a population; sun, wind and people are not separated")


WEATHER_ENTITY = "weather.home"   # current conditions only (no forecast attributes); a row is stored on change, about hourly
WEATHER_ATTRS = ("temperature", "humidity", "dew_point", "wind_speed")


def weather_hourly(text):
    """Parse 'last_updated_ts|state|temperature|humidity|dew_point|wind_speed' lines into {hour_start_ts: {"n", "state" (the modal
    condition), attr: mean}}; an empty or null attribute is skipped, a malformed line too. Hours with no row are absent (no carry)."""
    H = {}
    for line in text.splitlines():
        p = line.split("|")
        if len(p) != 2 + len(WEATHER_ATTRS) or not p[0]:
            continue
        t = float(p[0])
        d = H.setdefault(t - t % 3600, {"n": 0, "_states": {}, **{k: [] for k in WEATHER_ATTRS}})
        d["n"] += 1
        d["_states"][p[1]] = d["_states"].get(p[1], 0) + 1
        for k, v in zip(WEATHER_ATTRS, p[2:]):
            if v not in ("", "null"):
                d[k].append(float(v))
    out = {}
    for h, d in H.items():
        out[h] = {"n": d["n"], "state": max(d["_states"], key=d["_states"].get)}
        out[h].update({k: st.mean(d[k]) if d[k] else None for k in WEATHER_ATTRS})
    return out


def cmd_degreeday(a, b):
    meter, room = "sensor.heat_pump_electricity_total", ROOM_STATS[0][1]
    energy = {h: v[meter] for h, v in pull_hourly(a - 3600, b, [meter], col="sum").items()}
    rooms = {h: v[room] for h, v in pull_hourly(a, b, [room]).items()}
    text = recorder(f'select s.last_updated_ts, json_extract(a.shared_attrs, \\"$.temperature\\") from states s join states_meta m on s.metadata_id=m.metadata_id '
                    f'join state_attributes a on s.attributes_id=a.attributes_id where m.entity_id=\\"{WEATHER_ENTITY}\\" and s.state not in (\\"unknown\\",\\"unavailable\\") '
                    f'and s.last_updated_ts >= {a - 4 * 3600} and s.last_updated_ts < {b} order by 1')
    changes = [(float(t), float(v)) for t, _, v in (line.partition("|") for line in text.splitlines()) if v]
    probe = {h: v[entity_id("ambient")] for h, v in pull_hourly(a, b, [entity_id("ambient")]).items()}
    outside = {"weather service": hp_instruments.carried_hourly(changes, energy), "our probe": probe}
    hp_instruments.print_degreeday(*hp_instruments.degree_days(energy, rooms, outside, lambda h: cet(h, "%m-%d")), list(outside))


# ---------- rows ----------
ROW_ENTITY = re.compile(r"[a-z0-9_.%]+")


def row_patterns(arg):
    """The comma list of `rows`. Anything outside [a-z0-9_.%] is refused, so no item can leave its SQL string."""
    patterns = arg.split(",")
    bad = [p for p in patterns if not ROW_ENTITY.fullmatch(p)]
    if bad:
        sys.exit(f"ERROR: not an entity id or % pattern (only a-z 0-9 _ . %): {bad}")
    return patterns


def row_match(pattern):
    """SQL test of m.entity_id: equality, or GLOB for a wildcard (LIKE would read every _ as a wildcard too)."""
    return f"m.entity_id glob '{pattern.replace('%', '*')}'" if "%" in pattern else f"m.entity_id = '{pattern}'"


def rows_query(patterns, a, b):
    """One query: the matching entity ids (tag E), then their rows in [a, b) and each one's last row before a (tag R). The state comes last
    so that a '|' in it shifts no column; its line breaks become spaces."""
    where = "(" + " or ".join(row_match(p) for p in patterns) + ")"
    cols = "'R', m.entity_id, s.last_updated_ts, s.context_user_id_bin is not null, replace(replace(s.state, char(10), char(32)), char(13), char(32))"
    return (f"select 'E', m.entity_id, 0, 0, '' from states_meta m where {where} "
            f"union all select {cols} from states s join states_meta m on m.metadata_id = s.metadata_id "
            f"where {where} and s.last_updated_ts >= {a} and s.last_updated_ts < {b} "
            f"union all select {cols} from states_meta m join states s on s.state_id = (select s2.state_id from states s2 "
            f"where s2.metadata_id = m.metadata_id and s2.last_updated_ts < {a} order by s2.last_updated_ts desc limit 1) "
            f"where {where} order by 3, 2")


def parse_rows(text):
    """(entity ids that exist, [(ts, entity, from a user, state)])"""
    ids, rows = [], []
    for line in text.splitlines():
        p = line.split("|", 4)
        if len(p) != 5:
            continue
        if p[0] == "E":
            ids.append(p[1])
        elif p[0] == "R":
            rows.append((float(p[2]), p[1], p[3] == "1", p[4]))
    return ids, rows


def age_text(seconds):
    m, s = divmod(int(seconds), 60)
    h, m = divmod(m, 60)
    return f"{h} h {m:02d} min {s:02d} s"


def cmd_rows(patterns, a, b, last_only, now):
    ids, rows = parse_rows(recorder(rows_query(patterns, a, b)))
    missing = [p for p in patterns if not any(fnmatch.fnmatchcase(i, p.replace("%", "*")) for i in ids)]
    if missing:
        sys.exit(f"ERROR: no such entity in the recorder: {', '.join(missing)}")
    if last_only:
        rows = list({r[1]: r for r in rows}.values())  # time ordered: the last one per entity wins
        rows.sort()
    at = min(b, now)
    print("time (CET)          | entity | state | user")
    for t, entity, user, state in rows:
        tail = " (in force at FROM)" if t < a else ""
        if last_only:
            tail += f" | age {age_text(at - t)}"
        print(f"{cet(t, '%Y-%m-%d %H:%M:%S')} | {entity} | {state} | {'user' if user else '-'}{tail}")
    empty = sorted(set(ids) - {r[1] for r in rows})
    if empty:
        print(f"# no row before TO: {', '.join(empty)}")
    print(f"# {len(rows)} rows, {len(ids)} entities, {cet(a, '%Y-%m-%d %H:%M:%S')}..{cet(b, '%Y-%m-%d %H:%M:%S')} CET"
          + (f"; age at {cet(at, '%Y-%m-%d %H:%M:%S')}" if last_only else ""))


def cmd_weather(a, b):
    sel = ", ".join(f'json_extract(a.shared_attrs, \\"$.{k}\\")' for k in WEATHER_ATTRS)
    text = recorder(f'select s.last_updated_ts, s.state, {sel} from states s join states_meta m on s.metadata_id=m.metadata_id '
                    f'join state_attributes a on s.attributes_id=a.attributes_id where m.entity_id=\\"{WEATHER_ENTITY}\\" '
                    f'and s.last_updated_ts >= {a} and s.last_updated_ts < {b} order by 1')
    H = weather_hourly(text)
    if not H:
        sys.exit(f"ERROR: no {WEATHER_ENTITY} rows in {cet(a)}..{cet(b)}")
    print(f"hour (CET)    condition       temp C    RH %  dew pt C  wind km/h  rows    ({WEATHER_ENTITY} current conditions as recorded, "
          f"hourly means of the rows stored in that hour; an hour with no row is absent, not carried)")
    for h in sorted(H):
        d = H[h]
        f = lambda k, w, nd: f"{d[k]:{w}.{nd}f}" if d[k] is not None else f"{'-':>{w}}"
        print(f"{cet(h)}   {d['state']:<14} {f('temperature', 7, 1)}  {f('humidity', 6, 0)}  {f('dew_point', 8, 1)}  {f('wind_speed', 9, 1)}  {d['n']:4d}")
    temps = [d["temperature"] for d in H.values() if d["temperature"] is not None]
    print(f"# mean of the {len(temps)} hours with a temperature: {st.mean(temps):.1f} C" if temps else "# no temperature in the window")


def pair_stats(rows, t, b, step):
    """Per pair over grid rows where both sides have a value: n, median d, median |d|, p90 |d|, share |d| <= step, agree (d = Tuya - bus)."""
    d = [r["raw_" + t] - r[b] for _, r in rows if r.get("raw_" + t) is not None and r.get(b) is not None]
    if not d:
        return None
    ad = sorted(abs(x) for x in d)
    p90 = ad[min(len(ad) - 1, math.ceil(0.9 * len(ad)) - 1)]
    med = st.median(d)
    return len(d), med, st.median(ad), p90, sum(1 for x in ad if x <= step + 1e-9) / len(ad), abs(med) <= step + 1e-9 and p90 <= 2 * step + 1e-9


PAIR_WINDOW_S = 600  # mean comparison window: long against both sides' update intervals (Tuya on change, the bus at most every 10 / 30 s)
PAIR_NEAR_S = 10  # a bus row and a Tuya row recorded this close are one reading sampled twice (both refresh about every 30 s, at different phases)


def pair_near_stats(S, t, b, step, a, z, tol=PAIR_NEAR_S):
    """The same test on recorded rows, not the grid: each bus row in [a, z] against the Tuya row recorded nearest to it, if within tol s.
    Both sources refresh about every 30 s at different phases, so on a ramp the grid compares values up to 30 s apart; this compares
    values sampled within seconds, so only a real difference between the readings remains."""
    ts_ = [x for x, _ in S.get("raw_" + t, [])]
    d = []
    for tb, vb in S.get(b, []):
        if not a <= tb <= z:
            continue
        i = bisect.bisect_left(ts_, tb)
        near = [j for j in (i - 1, i) if 0 <= j < len(ts_) and abs(ts_[j] - tb) <= tol]
        if near:
            j = min(near, key=lambda j: abs(ts_[j] - tb))
            d.append(S["raw_" + t][j][1] - vb)
    if not d:
        return None
    ad = sorted(abs(x) for x in d)
    p90 = ad[min(len(ad) - 1, math.ceil(0.9 * len(ad)) - 1)]
    med = st.median(d)
    return len(d), med, p90, abs(med) <= step + 1e-9 and p90 <= 2 * step + 1e-9


def pair_window_stats(rows, t, b, step, w=PAIR_WINDOW_S):
    """The same test on per-window means: for each w-second window, the mean of each side over the grid rows where both have a value;
    d = Tuya mean - bus mean per window. Two sides that update at different instants differ row by row on a changing value but not in
    the mean; a different reading (an offset) differs in both. Windows with fewer than half their grid rows paired are skipped."""
    win = {}
    for tt, r in rows:
        a, c = r.get("raw_" + t), r.get(b)
        if a is not None and c is not None:
            win.setdefault(int(tt // w), []).append((a, c))
    need = max(1, w // GRID // 2)
    d = [st.mean(a for a, _ in v) - st.mean(c for _, c in v) for v in win.values() if len(v) >= need]
    if not d:
        return None
    ad = sorted(abs(x) for x in d)
    p90 = ad[min(len(ad) - 1, math.ceil(0.9 * len(ad)) - 1)]
    med = st.median(d)
    return len(d), med, p90, abs(med) <= step + 1e-9 and p90 <= 2 * step + 1e-9


def same_reading(nr, gr, step):
    """The merge verdict (12-11 02:50): the two sides are one reading when the median of the near-row differences (the grid's when no rows
    pair) is within one Tuya step. The p90 is not part of it: on a ramp every comparison, near rows included, differs by the change between
    the two sampling instants (power 3212 against 3234 one second apart, 12-11 01:56), while an offset moves the median (heatsink +2 K)."""
    r = nr if nr else gr
    if not r:
        return "-"
    return "yes" if abs(r[1]) <= step + 1e-9 else "NO"


def cmd_pairs(rows, S=None):
    a, z = (rows[0][0], rows[-1][0]) if rows else (0, 0)
    print(f"{'tuya':30s} {'bus':42s} {'step':>5s} {'n':>6s} {'med d':>8s} {'med|d|':>8s} {'p90|d|':>8s} {'<=step':>7s}  {'agree':5s} | "
          f"{'win':>4s} {'med d':>7s} {'p90|d|':>7s}  {'agree':5s} | {'near':>5s} {'med d':>7s} {'p90|d|':>7s}  {'agree':5s} | same")
    blk = lambda r, w: (f"{r[0]:{w}d} {r[1]:7.2f} {r[2]:7.2f}  {'yes' if r[3] else 'NO':5s}" if r else f"{0:{w}d}       -       -  -    ")
    for t, b, step in PAIRS:
        r, wr = pair_stats(rows, t, b, step), pair_window_stats(rows, t, b, step)
        nr = pair_near_stats(S, t, b, step, a, z) if S is not None else None
        sm = same_reading(nr, r, step)
        if r is None:
            print(f"{t:30s} {b:42s} {step:5g}      0        -        -        -       -  -     |    0       -       -  -     | {blk(nr, 5)} | {sm}")
            continue
        n, med, mad, p90, share, ok = r
        print(f"{t:30s} {b:42s} {step:5g} {n:6d} {med:8.2f} {mad:8.2f} {p90:8.2f} {share:6.0%}  {'yes' if ok else 'NO':5s} | {blk(wr, 4)} | {blk(nr, 5)} | {sm}")
    print("# d = Tuya - bus on the 30 s grid (last value carried); right block: the same test on 10-min means (win = windows), which smooths the"
          " update-phase difference but not across a start or stop; near = each bus row against the Tuya row recorded within"
          f" {PAIR_NEAR_S} s of it (the test of one reading: the same value sampled twice); bus values are 30 s means until 12-11 01:11")


def cmd_raw(rows, T, onsets, detail=False):
    if detail:
        print("time      hz  valve    SH  coil probe  heat     W   DmO  return target   out    Te  Tgas   liq   dis ret-liq  phase")
    else:
        print("time      hz  valve  SH  coil  probe  heat  W   DmO  return target  phase")
    for i in range(len(rows) - 1):
        t, r = rows[i]
        p = phase(r.get("compressor_frequency"), r.get("main_eev"), param(T, "floor", t), eff_limit(T, t), boost_hz(T, t)) or ""
        tag = " post-defrost" if in_post_defrost(t, onsets) else ""
        if not is_on(r.get("compressor_frequency"), rows[i + 1][1].get("compressor_frequency")) and r.get("compressor_frequency"):
            tag += " stop-transient"
        f = lambda k, w=5, nd=0: f"{r.get(k):{w}.{nd}f}" if r.get(k) is not None else " " * (w - 1) + "-"
        if detail:
            nd = 1 if (r.get(BUS_LIVE) or 0) >= 10 else 0
            rl = (r["water_inlet"] - r["cooling_coil_condenser_liquid"]) if (r.get("water_inlet") is not None and r.get("cooling_coil_condenser_liquid") is not None) else None
            rls = f"{rl:7.1f}" if rl is not None else "      -"
            print(f"{cet(t, '%H:%M:%S')} {f('compressor_frequency', 3)} {f('main_eev')} {f('suction_superheat', 5, nd)} {f('evaporator_coil', 5, nd)} "
                  f"{f('ambient', 5, nd)} {f('heat_output', 5, 0)} {f('electrical_power', 5, 0)} {f('discharge_minus_outlet', 4, nd)} {f('water_inlet', 6, nd)} "
                  f"{f('curve_target', 6, 0)} {f('water_outlet', 5, nd)} {f('low_pressure_saturation', 5, nd)} {f('suction_gas', 5, nd)} "
                  f"{f('cooling_coil_condenser_liquid', 5, nd)} {f('discharge_gas', 5, 0)} {rls}  {p}{tag}")
        else:
            print(f"{cet(t, '%H:%M:%S')} {f('compressor_frequency', 3)} {f('main_eev')} {f('suction_superheat', 3)} {f('evaporator_coil')} "
                  f"{f('ambient')} {f('heat_output')} {f('electrical_power')} {f('discharge_minus_outlet', 4)} {f('water_inlet', 6)} "
                  f"{f('curve_target', 6)}  {p}{tag}")


TRACE_KEYS = (("hz", "compressor_frequency"), ("eev", "main_eev"), ("sh", "suction_superheat"), ("gas", "suction_gas"),
              ("te", "low_pressure_saturation"), ("coil", "evaporator_coil"), ("pr", "ambient"), ("out", "water_outlet"),
              ("ret", "water_inlet"), ("liq", "cooling_coil_condenser_liquid"), ("dis", "discharge_gas"), ("W", "electrical_power"),
              ("flow", "water_flow"))
TRACE_SKEW_S = 5.0     # s: update gap between Hz and SH within a 30 s transition window that signals independent publish throttles
TRACE_DERIV_K = 0.6    # K: |(Tgas - Te) - SH| above this signals SH and Tgas/Te came from different sample instants


def trace_events(S, a, b):
    """Chronological ungridded recorder state-change events in [a, b). Carries last values and per-sensor update timestamps from < a,
    and flags inter-sensor timestamp skew (SKEW) or SH vs (Tgas - Te) frame mismatch (DERIV_MISMATCH)."""
    cur, upd = {}, {}
    ev_by_t = {}
    for short, ent in TRACE_KEYS:
        for t, v in S.get(ent, []):
            if t < a:
                cur[short] = v
                upd[short] = t
            elif t < b:
                ev_by_t.setdefault(t, []).append((short, v))
    out = []
    for t in sorted(ev_by_t):
        changed = []
        for short, v in ev_by_t[t]:
            cur[short] = v
            upd[short] = t
            changed.append(short)
        flags = []
        if ("hz" in changed or "sh" in changed) and "hz" in upd and "sh" in upd:
            skew = abs(upd["hz"] - upd["sh"])
            if TRACE_SKEW_S < skew <= 30.0:
                flags.append(f"SKEW({skew:.0f}s)")
        sh, gas, te = cur.get("sh"), cur.get("gas"), cur.get("te")
        deriv_gap = (sh - (gas - te)) if (sh is not None and gas is not None and te is not None) else None
        if deriv_gap is not None and abs(deriv_gap) > TRACE_DERIV_K:
            flags.append(f"DERIV_MISMATCH({deriv_gap:+.1f}K)")
        ret, liq = cur.get("ret"), cur.get("liq")
        ret_liq = (ret - liq) if (ret is not None and liq is not None) else None
        out.append({"t": t, "changed": changed, "vals": dict(cur), "upd": dict(upd),
                    "deriv_gap": deriv_gap, "ret_liq": ret_liq, "flags": flags})
    return out


def cmd_trace(S, a, b):
    evs = trace_events(S, a, b)
    print("time      hz   eev    SH gas-Te  coil probe   out   ret   liq ret-liq  dis     W  changed               flags")
    fv = lambda d, k, w, nd=1: f"{d[k]:{w}.{nd}f}" if d.get(k) is not None else " " * (w - 1) + "-"
    for ev in evs:
        v = ev["vals"]
        gte = (v["gas"] - v["te"]) if (v.get("gas") is not None and v.get("te") is not None) else None
        gtes = f"{gte:6.1f}" if gte is not None else "     -"
        rls = f"{ev['ret_liq']:7.1f}" if ev["ret_liq"] is not None else "      -"
        chg = ",".join(ev["changed"])
        fl = " ".join(ev["flags"])
        print(f"{cet(ev['t'], '%H:%M:%S')} {fv(v, 'hz', 3, 0)} {fv(v, 'eev', 5, 0)} {fv(v, 'sh', 5, 1)} {gtes} "
              f"{fv(v, 'coil', 5, 1)} {fv(v, 'pr', 5, 1)} {fv(v, 'out', 5, 1)} {fv(v, 'ret', 5, 1)} {fv(v, 'liq', 5, 1)} {rls} "
              f"{fv(v, 'dis', 4, 0)} {fv(v, 'W', 5, 0)}  {chg:20s}  {fl}")
    print(f"# {len(evs)} ungridded recorder events in {cet(a)}..{cet(b)}; SKEW = Hz and SH updated >{TRACE_SKEW_S:g}..30 s apart on a transition; "
          f"DERIV_MISMATCH = |SH - (Tgas - Te)| > {TRACE_DERIV_K:g} K (sensors sampled/published from different frames)")


EEV_FLOOR_MAX = 82  # captures all 80-step (and 70/76-step) pinned spans, regardless of Hz floor match


def eevfloor_audit(rows, T, onsets):
    """Audit every main_eev <= 82 running span (outside post-defrost 20 min) plus the final 5 min before every defrost onset."""
    spans = []
    for s, e in runs(rows):
        R = [(t, r) for t, r in rows if s <= t < e and not in_post_defrost(t, onsets)]
        cur = []
        def flush():
            if not cur:
                return
            t0, t1 = cur[0][0], cur[-1][0] + GRID
            n = len(cur)
            nbus = sum(1 for _, r in cur if (r.get(BUS_LIVE) or 0) >= 10)
            k = min(4, max(1, n // 3))
            shs = [r["suction_superheat"] for _, r in cur if r.get("suction_superheat") is not None]
            dmos = [r["discharge_minus_outlet"] for _, r in cur if r.get("discharge_minus_outlet") is not None]
            prs = [r["ambient"] for _, r in cur if r.get("ambient") is not None]
            outs = [r["water_outlet"] for _, r in cur if r.get("water_outlet") is not None]
            hzs = [r["compressor_frequency"] for _, r in cur if r.get("compressor_frequency") is not None]
            eevs = [r["main_eev"] for _, r in cur if r.get("main_eev") is not None]
            sh_head = [r["suction_superheat"] for _, r in cur[:k] if r.get("suction_superheat") is not None]
            sh_tail = [r["suction_superheat"] for _, r in cur[-k:] if r.get("suction_superheat") is not None]
            dmo_head = [r["discharge_minus_outlet"] for _, r in cur[:k] if r.get("discharge_minus_outlet") is not None]
            dmo_tail = [r["discharge_minus_outlet"] for _, r in cur[-k:] if r.get("discharge_minus_outlet") is not None]
            defr = next((o for o in onsets if t1 - 60 <= o <= e), None)
            outcome = f"defr {cet(defr, '%H:%M')}" if defr is not None else ("open+" if e >= rows[-1][0] else "stop")
            spans.append({
                "start": t0, "end": t1, "min": n * GRID / 60, "n": n, "nbus": nbus,
                "src": "bus" if nbus * 2 >= n else "tuya", "lim": eff_limit(T, t0),
                "eev_min": min(eevs), "eev_med": st.median(eevs), "hz_med": st.median(hzs) if hzs else None,
                "probe_min": min(prs) if prs else None, "out_max": max(outs) if outs else None,
                "sh_min": min(shs) if shs else None, "sh_med": st.median(shs) if shs else None,
                "sh_start": st.median(sh_head) if sh_head else None, "sh_end": st.median(sh_tail) if sh_tail else None,
                "dmo_min": min(dmos) if dmos else None, "dmo_med": st.median(dmos) if dmos else None,
                "dmo_start": st.median(dmo_head) if dmo_head else None, "dmo_end": st.median(dmo_tail) if dmo_tail else None,
                "outcome": outcome,
            })
        for t, r in R:
            v = r.get("main_eev")
            if v is not None and v <= EEV_FLOOR_MAX:
                cur.append((t, r))
            else:
                flush()
                cur = []
        flush()
    pre_defr = []
    for o in onsets:
        pre = [(t, r) for i, (t, r) in enumerate(rows[:-1]) if o - 300 <= t < o
               and is_on(r.get("compressor_frequency"), rows[i + 1][1].get("compressor_frequency"))
               and (r.get("main_eev") or 0) < DEFROST_VALVE]
        if not pre:
            continue
        nbus = sum(1 for _, r in pre if (r.get(BUS_LIVE) or 0) >= 10)
        shs = [r["suction_superheat"] for _, r in pre if r.get("suction_superheat") is not None]
        dmos = [r["discharge_minus_outlet"] for _, r in pre if r.get("discharge_minus_outlet") is not None]
        eevs = [r["main_eev"] for _, r in pre if r.get("main_eev") is not None]
        prs = [r["ambient"] for _, r in pre if r.get("ambient") is not None]
        outs = [r["water_outlet"] for _, r in pre if r.get("water_outlet") is not None]
        hzs = [r["compressor_frequency"] for _, r in pre if r.get("compressor_frequency") is not None]
        pre_defr.append({
            "onset": o, "n": len(pre), "nbus": nbus, "src": "bus" if nbus * 2 >= len(pre) else "tuya",
            "probe": st.median(prs) if prs else None, "out_max": max(outs) if outs else None,
            "hz_med": st.median(hzs) if hzs else None,
            "eev_min": min(eevs) if eevs else None, "eev_end": eevs[-1] if eevs else None,
            "sh_min": min(shs) if shs else None, "sh_end": shs[-1] if shs else None,
            "dmo_min": min(dmos) if dmos else None, "dmo_end": dmos[-1] if dmos else None,
        })
    return spans, pre_defr


def cmd_eevfloor(rows, T, onsets):
    spans, pre_defr = eevfloor_audit(rows, T, onsets)
    fv = lambda v, w=5, fmt="{:.1f}": f"{fmt.format(v):>{w}}" if v is not None else " " * (w - 1) + "-"
    print("start       stop    min  src(nbus) lim eev   Hz  pr_min out_max | SH min  st->en  | DmO min  st->en   | end")
    for s in spans:
        print(f"{cet(s['start'])} {cet(s['end'], '%H:%M')} {s['min']:4.1f} {s['src']:4}({s['nbus']:>3}) {s['lim']:3.0f} "
              f"{s['eev_med']:3.0f} {fv(s['hz_med'], 4, '{:.0f}')} {fv(s['probe_min'], 6, '{:.1f}')} {fv(s['out_max'], 7, '{:.1f}')} | "
              f"{fv(s['sh_min'], 6)} {fv(s['sh_start'], 4)}->{fv(s['sh_end'], 4)} | "
              f"{fv(s['dmo_min'], 7)} {fv(s['dmo_start'], 4)}->{fv(s['dmo_end'], 4)} | {s['outcome']}")
    for tag, grp in (("all", spans), ("lim=80", [x for x in spans if abs(x["lim"] - 80) < 0.1]),
                     ("bus", [x for x in spans if x["src"] == "bus"]), ("tuya", [x for x in spans if x["src"] == "tuya"])):
        if not grp:
            continue
        prs = [x["probe_min"] for x in grp if x["probe_min"] is not None]
        outs = [x["out_max"] for x in grp if x["out_max"] is not None]
        shms = [x["sh_min"] for x in grp if x["sh_min"] is not None]
        dmos = [x["dmo_med"] for x in grp if x["dmo_med"] is not None]
        n_lt12 = sum(1 for x in grp if x["sh_min"] is not None and x["sh_min"] < 1.2)
        n_lt15 = sum(1 for x in grp if x["sh_min"] is not None and x["sh_min"] < 1.5)
        n_sh_dn = sum(1 for x in grp if x["sh_start"] is not None and x["sh_end"] - x["sh_start"] <= -0.5)
        n_dmo_sag = sum(1 for x in grp if x["dmo_start"] is not None and x["dmo_end"] - x["dmo_start"] <= -1.5)
        n_dmo_lt5 = sum(1 for x in grp if x["dmo_min"] is not None and x["dmo_min"] < 5.0)
        print(f"# {tag:6s}: {len(grp)} spans ({sum(x['min'] for x in grp):.1f} min); pr_min {min(prs) if prs else '-':.1f}, "
              f"out_max {max(outs) if outs else '-':.1f}; SH min {min(shms) if shms else '-':.1f} (SH<1.2: {n_lt12}, <1.5: {n_lt15}, drop>=0.5: {n_sh_dn}); "
              f"DmO med {st.median(dmos) if dmos else '-':.1f} (<5K: {n_dmo_lt5}, sag>=1.5K: {n_dmo_sag})")
    if pre_defr:
        print("\npre-defrost 5 min before each onset:")
        print("onset       src(nbus) probe out_max  Hz  eev min->en  SH min->en  DmO min->en  pinned?")
        for p in pre_defr:
            pin = "PINNED" if (p["eev_end"] is not None and p["eev_end"] <= EEV_FLOOR_MAX) else "-"
            print(f"{cet(p['onset'])} {p['src']:4}({p['nbus']:>2}) {fv(p['probe'], 5)} {fv(p['out_max'], 7)} {fv(p['hz_med'], 3, '{:.0f}')}  "
                  f"{fv(p['eev_min'], 3, '{:.0f}')}->{fv(p['eev_end'], 3, '{:.0f}')}    "
                  f"{fv(p['sh_min'], 4)}->{fv(p['sh_end'], 4)}   {fv(p['dmo_min'], 4)}->{fv(p['dmo_end'], 4)}  {pin}")
        sh_pre = [p["sh_min"] for p in pre_defr if p["sh_min"] is not None]
        sh_end = [p["sh_end"] for p in pre_defr if p["sh_end"] is not None]
        print(f"# pre-defrost: {len(pre_defr)} onsets ({sum(1 for p in pre_defr if p['eev_end'] is not None and p['eev_end'] <= EEV_FLOOR_MAX)} pinned); "
              f"SH min {min(sh_pre) if sh_pre else '-':.1f}, SH end {min(sh_end) if sh_end else '-':.1f}..{max(sh_end) if sh_end else '-':.1f}")


BOOST_SAMPLE_HZ = 64  # above the 60 Hz hourly floor rise, so only real boosts count


def boost_bucket(valve, since_onset):
    """(valve bucket, defrost bucket) for one boost sample; since_onset in s, None = no onset before it."""
    vb = "<=100" if valve <= 100 else "101-160" if valve <= 160 else "161-220" if valve <= 220 else ">220"
    if since_onset is None or since_onset > 3600:
        sb = "none <60 min"
    else:
        sb = "0-10 min" if since_onset <= 600 else "10-20 min" if since_onset <= 1200 else "20-60 min"
    return vb, sb


RISE_OVER_POINT9 = 5  # a boost peak more than this above frequency point 9 carried a mid-run rise, not the band's boost (12-12 07:55 69, 12-13 21:15 64, 23:25 60 at point 9 = 50)


def run_opening(rows, s):
    """The main valve's opening 60 s after the start: the band's initial opening (the first rows of a run can still carry the stop value)."""
    return next((r.get("main_eev") for t, r in rows if t >= s + 60), None)


def run_probe(rows, s):
    """The ambient probe at the start instant (what the controller picked the band from)."""
    return next((r.get("ambient") for t, r in rows if t >= s), None)


def run_peak(rows, T, s, e):
    """Max Hz before the run first reaches the floor, within its first 30 min (`starts` boost_peak)."""
    fl = next((t for t, r in rows if s + 60 < t < e and r.get("compressor_frequency")
               and abs(r["compressor_frequency"] - param(T, "floor", t)) <= FLOOR_TOL and t > s + 300), e)
    return max(((r.get("compressor_frequency") or 0) for t, r in rows if s <= t < min(fl, s + BOOST_WINDOW) and (r.get("compressor_frequency") or 0) <= MAX_HZ), default=None)


def run_after_cut(rows, prev_stop, s):
    """True when the circulation stopped in the off period before the run (any water_flow row under ROOM_OFF_FLOW between prev_stop and s):
    DP 1 was off, so the run starts 'after a power cut' (a cold stagnant return, COP 3-3.7 for its first minutes, point 10 whatever the
    probe; findings 12-16 23:5x, 12-17 00:0x). No flow rows in the gap (a window with no flow entity) = False."""
    return any(r.get("water_flow") is not None and r["water_flow"] < ROOM_OFF_FLOW for t, r in rows if prev_stop <= t < s)


def run_index(rows, T, onsets):
    """One record per run: start, stop, opening (60 s in), probe at the start, boost peak, point 9 in force, defrost = an onset fell inside it,
    cut = the circulation stopped before it (`run_after_cut`)."""
    rs = runs(rows)
    return [{"start": s, "stop": e, "opening": run_opening(rows, s), "probe": run_probe(rows, s), "peak": run_peak(rows, T, s, e),
             "p9": point9(T, s), "defrost": any(s <= o <= e for o in onsets),
             "cut": run_after_cut(rows, rs[i - 1][1] if i else rows[0][0], s)} for i, (s, e) in enumerate(rs)]


def run_at(idx, t):
    """The run record whose [start, stop) holds t, else None."""
    return next((r for r in idx if r["start"] <= t < r["stop"]), None)


def band_clean(rec):
    """A run that compares like for like: no defrost inside it, no boost peak more than RISE_OVER_POINT9 above point 9, and not a restart after
    a power cut (`run_after_cut`)."""
    return not rec["defrost"] and not rec.get("cut") and (rec["peak"] is None or rec["peak"] <= rec["p9"] + RISE_OVER_POINT9)


def band_records(rows, T, onsets):
    """`run_index` records plus minutes and, when CoolProp is available, the run's median Te, assumed Tc and of ideal (`cycle` per run)."""
    idx = run_index(rows, T, onsets)
    on = on_samples(rows) if hp_cycle.available() else None
    for rec in idx:
        rec["minutes"] = (rec["stop"] - rec["start"]) / 60
        rec["te"] = rec["tc"] = rec["of_ideal"] = None
        if on is not None:
            cyc, _ = hp_cycle.evaluate([(t, r) for t, r in on if rec["start"] <= t < rec["stop"]])
            sm = hp_cycle.summarise(cyc, GRID)
            if sm:
                rec.update(te=sm["te"], tc=sm["tc"], of_ideal=sm["of_ideal"])
    return idx


def band_table(recs):
    """{(probe rounded to a degree, opening): [clean records]} for the probe x opening table; a run missing either key is left out."""
    out = {}
    for r in recs:
        if band_clean(r) and r["probe"] is not None and r["opening"] is not None:
            out.setdefault((int(round(r["probe"])), r["opening"]), []).append(r)
    return out


def cmd_bands(rows, T, onsets):
    recs = band_records(rows, T, onsets)
    have = hp_cycle.available()
    f = lambda v, w=5, fmt="{:.0f}": f"{'-' if v is None else v:>{w}}" if v is None or isinstance(v, str) else f"{fmt.format(v):>{w}}"
    print("start        probe  opening  peak   min     Te     Tc  of ideal  flag   (opening 60 s after the start = the band served; flag: defrost inside the run,")
    print(f"                                                                       rise = boost peak more than {RISE_OVER_POINT9} Hz over point 9, cut = restart after a"
          f" power cut (flow under {ROOM_OFF_FLOW} m3/h in the off period before it); flagged runs are left out of the table)")
    for r in recs:
        flag = "defrost" if r["defrost"] else ("cut" if r["cut"] else ("rise" if not band_clean(r) else ""))
        oi = hp_cycle.NEEDS_VENV if not have else r["of_ideal"]
        print(f"{cet(r['start'])}  {f(r['probe'])}  {f(r['opening'], 7)}  {f(r['peak'], 4)}  {f(r['minutes'], 4)}  {f(None if not have else r['te'], 5, '{:.1f}')}  "
              f"{f(None if not have else r['tc'], 5, '{:.1f}')}  {f(oi, 8, '{:.3f}')}  {flag}")
    tab = band_table(recs)
    openings = sorted({o for _, o in tab}, reverse=True)
    print("\nprobe x opening, clean runs: n, median of ideal (min-max), median Te")
    print("probe | " + " | ".join(f"open {o:.0f}: n  of ideal (min-max)  Te" for o in openings))
    for pr in sorted({p for p, _ in tab}):
        cells = []
        for o in openings:
            v = tab.get((pr, o), [])
            ois = [x["of_ideal"] for x in v if x["of_ideal"] is not None]
            tes = [x["te"] for x in v if x["te"] is not None]
            if not v:
                cells.append(f"{'-':>31}")
            elif not ois:
                cells.append(f"{len(v):>3}  {hp_cycle.NEEDS_VENV:>19}  {'-':>5}")
            else:
                cells.append(f"{len(v):>3}  {st.median(ois):.3f} ({min(ois):.3f}-{max(ois):.3f})  {st.median(tes):5.1f}")
        print(f"{pr:>5} | " + " | ".join(cells))
    nd, nc = sum(1 for r in recs if r["defrost"]), sum(1 for r in recs if not r["defrost"] and r["cut"])
    nr = sum(1 for r in recs if not r["defrost"] and not r["cut"] and not band_clean(r))
    print(f"# {len(recs)} runs; left out of the table: {nd} with a defrost onset inside, {nc} after a power cut, {nr} with a rise; of ideal per run as `cycle` "
          f"(condensing assumed = outlet + {hp_cycle.CONDENSING_APPROACH_K:.0f} K); a probe step within one opening is the lift trend, a step between two "
          "openings at the same probe is the band (findings 12-16 08:13)")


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
        peak = run_peak(rows, T, s, e)
        p9 = point9(T, s)
        p10 = param(T, "r09", s) if "r09" in T and T["r09"][0][0] <= s else 75
        f = lambda v, w=5: f"{v:{w}.0f}" if v is not None else " " * (w - 1) + "-"
        print(f"{cet(s)}  {f(probe)}  {f(r0.get('main_eev'))}  {f(param(T, 'opening', s), 4)}  {f(gap, 7)}  {f(peak, 10)}  {p9:4.0f}/{p10:<4.0f}")


def cmd_boost(rows, T, onsets):
    B = {}
    for i in range(len(rows) - 1):
        t, r = rows[i]
        hz, v, h, p = r.get("compressor_frequency"), r.get("main_eev"), r.get("heat_output"), r.get("electrical_power")
        if hz is None or hz < boost_sample_hz(T, t) or v is None or v >= DEFROST_VALVE or h is None or not p:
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


# ---------- HA notification replay ----------
# (name, entity, below, hold s, compressor-on-for s): the rule fires when entity < below AND compressor on AND valve < DEFROST_VALVE held `hold`
# seconds without a break (HA `for:`, reset by any momentary false), and, checked at the fire instant like an HA condition, the compressor has been on
# for `on_for` seconds (binary_sensor compressor_running `for:`), which keeps the start ramp (4-15 min of low margin on every start) out.
ALERT_RULES = (("wet suction: superheat below 1 K, 2 min", "suction_superheat", 1, 120, 0),
               ("discharge collapse: discharge - outlet below 3 K, run age >= 15 min, held 3 min", ("compressor_frequency", "main_eev", "discharge_minus_outlet"),
                lambda v: v["discharge_minus_outlet"] < 3 and v["run_age"] >= 900, 180, 0),
               ("  variant: below 2 K", ("compressor_frequency", "main_eev", "discharge_minus_outlet"),
                lambda v: v["discharge_minus_outlet"] < 2 and v["run_age"] >= 900, 180, 0),
               ("  variant: below 4 K", ("compressor_frequency", "main_eev", "discharge_minus_outlet"),
                lambda v: v["discharge_minus_outlet"] < 4 and v["run_age"] >= 900, 180, 0),
               ("  variant: below 5 K", ("compressor_frequency", "main_eev", "discharge_minus_outlet"),
                lambda v: v["discharge_minus_outlet"] < 5 and v["run_age"] >= 900, 180, 0),
               ("open valve: 38-68 Hz, valve > 120, superheat >= 4 K, run age >= 15 min, held 15 min", ("compressor_frequency", "main_eev", "suction_superheat"),
                lambda v: 38 <= v["compressor_frequency"] <= 68 and v["main_eev"] > 120 and v["suction_superheat"] >= 4 and v["run_age"] >= 900, 900, 0),
               ("  deployed until 12-09: 44-68 Hz, no run-age gate", ("compressor_frequency", "main_eev", "suction_superheat"),
                lambda v: 44 <= v["compressor_frequency"] <= 68 and v["main_eev"] > 120 and v["suction_superheat"] >= 4, 900, 0),
               ("discharge collapse as deployed until 12-26: run age read once, at the fire instant", "discharge_minus_outlet", 3, 180, 900))
# A compound rule gives its keys as a tuple and its predicate in place of `below`; the valve < DEFROST_VALVE and compressor > 0 gates apply to it too.
# Its predicate also sees v["run_age"] (seconds since the run's first non-zero compressor row), the HA form being the current-cycle sensor in the template:
# a run-age test INSIDE the template starts the `for:` hold when the run is old enough, whereas a run-age condition outside it is evaluated once, at the
# first hold's end, and a span that stays true afterwards never fires (the trigger does not re-arm while the template stays true).
RUN_AGE_GATE = 900


def true_spans(S, a, b, pred, keys, run_age=False):
    """Maximal [start, end) spans in [a, b) where pred holds, evaluated at every recorder row of `keys` (HA evaluates a template trigger on every
    state change of a referenced entity) on the last recorder value of each key at that instant. A span still true at b ends at b."""
    times = {t for k in keys for t, _ in S[k] if a <= t < b} | {a}
    if run_age:  # the run-age crossing falls between recorder rows: evaluate at run start + gate too (HA re-renders when the minute sensor updates)
        hz = S["compressor_frequency"]
        times |= {t + RUN_AGE_GATE for i, (t, v) in enumerate(hz) if v > 0 and (i == 0 or hz[i - 1][1] <= 0) and a <= t + RUN_AGE_GATE < b}
    times = sorted(times)
    spans, cur = [], None
    for t in times:
        v = {k: value_at(S[k], t) for k in keys}
        if run_age:
            rs = run_start_before(S, t)
            v["run_age"] = t - rs if rs is not None else -1
        ok = all(v[k] is not None for k in keys) and pred(v)
        if ok and cur is None:
            cur = t
        if not ok and cur is not None:
            spans.append((cur, t))
            cur = None
    if cur is not None:
        spans.append((cur, b))
    return spans


def run_start_before(S, t):
    """Start of the compressor run that contains t: the first of the consecutive non-zero compressor_frequency rows at or before t. None when off."""
    hz = S["compressor_frequency"]
    i = bisect.bisect_right(hz, (t, float("inf"))) - 1
    if i < 0 or hz[i][1] <= 0:
        return None
    while i > 0 and hz[i - 1][1] > 0:
        i -= 1
    return hz[i][0]


def alert_fires(S, a, b, key, below, hold, on_for):
    """(fires, near, rejected): fires = (fire instant, span length s, hz, valve, value) once per true span of at least `hold` s whose run is at
    least `on_for` s old at the fire instant; near = (start, end, ended by a stop) for spans shorter than `hold` (HA would not fire; "ended by a
    stop" = the compressor reads 0 at the span's end); rejected = (start, end, run age at the fire instant, run age at the span's end) for spans
    long enough whose run was too young at the fire instant. A rejected span does not fire later: HA evaluates the condition once, when the
    trigger fires, so a rejected span still true past `on_for` of run age is a miss of the deployed rule."""
    compound = callable(below)
    if compound:
        keys, vkey = key, key[-1]
        pred = lambda v: v["compressor_frequency"] > 0 and v["main_eev"] < DEFROST_VALVE and below(v)
    else:
        keys, vkey = ("compressor_frequency", "main_eev", key), key
        pred = lambda v: v["compressor_frequency"] > 0 and v["main_eev"] < DEFROST_VALVE and v[key] < below
    fires, near, rejected = [], [], []
    for s, e in true_spans(S, a, b, pred, keys, run_age=compound):
        if e - s < hold:
            near.append((s, e, (value_at(S["compressor_frequency"], e) or 0) <= 0))
            continue
        f = s + hold
        rs = run_start_before(S, f)
        if on_for and (rs is None or f - rs < on_for):
            rejected.append((s, e, f - rs if rs is not None else None, e - rs if rs is not None else None))
            continue
        fires.append((f, e - s, value_at(S["compressor_frequency"], f), value_at(S["main_eev"], f), value_at(S[vkey], f)))
    return fires, near, rejected


ALERT_INPUTS = {"suction_superheat": ("suction_gas", "low_pressure_saturation"), "discharge_minus_outlet": ("discharge_gas", "water_outlet")}


def between_updates(S, key, spans, within=1.0):
    """How many of the short spans of a template value start within `within` s after a recorder row of one of its two inputs and end within
    `within` s after a row of the other: the template re-renders between the two inputs' sequential updates, so the span is a computation
    artefact, not a reading. The pair must be different inputs."""
    ins = ALERT_INPUTS.get(key)
    if not ins or any(not S.get(k) for k in ins):
        return None
    def row_just_before(k, t):
        i = bisect.bisect_right(S[k], (t, float("inf"))) - 1
        return i >= 0 and t - S[k][i][0] <= within
    n = 0
    for s_, e_, *_ in spans:
        starts = {k for k in ins if row_just_before(k, s_)}
        ends = {k for k in ins if row_just_before(k, e_)}
        if any(x in starts and y in ends for x in ins for y in ins if x != y):
            n += 1
    return n


def cmd_alerts(S, a, b):
    print("HA notification replay on raw recorder rows (a template trigger with `for:` is true continuously or it does not fire; valve < %d keeps the"
          " defrost out, the run-age condition keeps the start ramp out)" % DEFROST_VALVE)
    for name, key, below, hold, on_for in ALERT_RULES:
        fires, near, rejected = alert_fires(S, a, b, key, below, hold, on_for)
        days = {}
        for f in fires:
            days[cet(f[0], "%m-%d")] = days.get(cet(f[0], "%m-%d"), 0) + 1
        longest = max([e - s for s, e, _ in near] + [L for _, L, *_ in fires] + [e - s for s, e, *_ in rejected], default=0)
        stops = sum(1 for _, _, st in near if st)
        missed = [r for r in rejected if r[3] is not None and r[3] >= on_for]
        print(f"{name}: fires {len(fires)}" + (" (" + ", ".join(f"{d} {n}" for d, n in days.items()) + ")" if days else "")
              + f"; spans too short to fire {len(near)} ({stops} end at a stop); rejected by the run age {len(rejected)}"
              + (f", of which still true past {on_for // 60} min of run age {len(missed)} (misses)" if on_for else "") + f"; longest true span {longest / 60:.1f} min")
        vkey = key[-1] if isinstance(key, tuple) else key
        bu = between_updates(S, vkey, near)
        if near and bu is not None:
            print(f"    short spans: {bu} of {len(near)} start with one input's row and end with the other's within 1 s (template re-rendered between"
                  f" the two inputs' updates); lengths median {st.median([e - s for s, e, _ in near]):.1f} s, max {max(e - s for s, e, _ in near):.1f} s")
        for f, L, hz, valve, v in fires:
            print(f"    {cet(f)}  held {L / 60:.1f} min  hz {hz:.0f}  valve {valve:.0f}  {vkey} {v:.1f}")
        for s_, e_, age_f, age_e in missed:
            print(f"    MISS {cet(s_)}  true {(e_ - s_) / 60:.1f} min, run age {age_f / 60:.1f} min at the fire instant, {age_e / 60:.1f} min at the end")


# ---------- check ----------
CHECK_ENTITIES = list(dict.fromkeys(["compressor_frequency", "main_eev", "suction_superheat", "evaporator_coil", "ambient", "heat_output",
                                     "electrical_power", "discharge_minus_outlet", "discharge_gas", "water_outlet", "water_flow",
                                     "low_pressure_saturation", "fault_code", "fault_bitmap", BUS_LIVE, *hp_cycle.INPUTS]))
CHECK_ROOM, CHECK_STAT, CHECK_GAP = "sensor.wifi_t_h_temperature", "__stat__", "__gap__"
CHECK_PHASES = HYDRO_PHASES
CHECK_PHASE_COLUMNS = (("SH K", "sh", "suction_superheat", "{:.1f}"), ("disch C", "dis", "discharge_gas", "{:.1f}"),
                       ("outlet C", "out", "water_outlet", "{:.1f}"), ("Te C", "te", "low_pressure_saturation", "{:.1f}"),
                       ("flow m3/h", "flow", "water_flow", "{:.2f}"))
# the three rules Home Assistant runs; the rest of ALERT_RULES are threshold variants and retired forms
DEPLOYED_ALERTS = (("wet suction", ALERT_RULES[0]), ("discharge collapse", ALERT_RULES[1]), ("open valve", ALERT_RULES[5]))
CHECK_NEEDS = {"faults": ("fault_code", "fault_bitmap"), "wet suction": ("compressor_frequency", "main_eev", "suction_superheat"),
               "discharge collapse": ("compressor_frequency", "main_eev", "discharge_minus_outlet"),
               "open valve": ("compressor_frequency", "main_eev", "suction_superheat"), "runs": ("compressor_frequency",),
               "defrosts": ("compressor_frequency", "main_eev", "evaporator_coil"), "phases": ("compressor_frequency", "main_eev"),
               "valve limit": ("compressor_frequency", "main_eev", "suction_superheat", "discharge_minus_outlet"),
               "window": ("electrical_power", "heat_output"), "tariff": ("electrical_power", "heat_output")}
SHORT_MIN = 10        # a run or an off period under this is short
STARTS_LIMIT = 6      # starts per hour, the compressor maker's specification
SILENT_S = 600        # no row of any entity for longer: the recorder or Home Assistant was not writing


def check_extra_sql(a, b):
    """Two more kinds of row in the period's one pull: the room's hourly statistics, and where an entity turned unavailable (the pull drops
    those rows and carries the last value on, so without them a dead sensor reads as a steady one)."""
    ids = ",".join(f"'{entity_id(e)}'" for e in CHECK_ENTITIES if e != BUS_LIVE)
    gone = f"m.entity_id in ({ids}) and s.state in ('unknown', 'unavailable')"
    cols = f"'{CHECK_GAP}' || m.entity_id, s.last_updated_ts, 0"
    return (f" union all select '{CHECK_STAT}' || m.statistic_id, s.start_ts, s.mean from statistics s join statistics_meta m "
            f"on m.id = s.metadata_id where m.statistic_id = '{CHECK_ROOM}' and s.start_ts >= {a} and s.start_ts < {b} "
            f"union all select {cols} from states s join states_meta m on m.metadata_id = s.metadata_id "
            f"where {gone} and s.last_updated_ts >= {a} and s.last_updated_ts < {b} "
            f"union all select {cols} from states_meta m join states s on s.state_id = (select s2.state_id from states s2 "
            f"where s2.metadata_id = m.metadata_id and s2.last_updated_ts < {a} order by s2.last_updated_ts desc limit 1) where {gone}")


def parse_check_extras(text):
    """({entity id: [when it turned unavailable]}, [room's hourly means])"""
    gone, room = {}, []
    for line in text.splitlines():
        p = line.split("|")
        if len(p) != 3:
            continue
        if p[0].startswith(CHECK_GAP):
            gone.setdefault(p[0][len(CHECK_GAP):], []).append(float(p[1]))
        elif p[0].startswith(CHECK_STAT) and p[2]:
            room.append(float(p[2]))
    return gone, room


def unread_seconds(series, gone, a, end):
    """Seconds of [a, end) without a reading: before the first value, and from each unavailable row to the next value."""
    times = [t for t, _ in series]
    first = min(times[0] if times else end, end)
    spans = {first: a}  # end of a stretch -> its earliest start: rows before the same next value are one stretch
    for g in gone:
        i = bisect.bisect_right(times, g)
        y = min(times[i] if i < len(times) else end, end)
        spans[y] = min(spans.get(y, y), max(g, a))
    return sum(max(y - x, 0) for y, x in spans.items())


def silent_seconds(S, a, end):
    """The longest stretch of [a, end] without a row of any entity."""
    times = sorted({t for v in S.values() for t, _ in v if a <= t < end} | {a, end})
    return max(y - x for x, y in zip(times, times[1:]))


def most_starts(starts):
    """The most true starts inside any sliding hour [s, s + 3600)."""
    return max((sum(1 for x in starts if s <= x < s + 3600) for s in starts), default=0)


def run_figures(rows, onsets):
    """`check`'s run figures. A run already going at the first row is not a start, and neither it nor a run still going at the last row has a
    length. An off period followed a defrost when it began within the post-defrost 20 min of an onset."""
    R = runs(rows)
    starts = [s for s, _ in R if s > rows[0][0]]
    offs = off_periods(rows)
    hours = (rows[-1][0] - rows[0][0]) / 3600
    lengths = [(e - s) / 60 for s, e in R if s > rows[0][0] and e < rows[-1][0]]
    return {"starts": len(starts), "going": len(R) - len(starts), "per_hour": len(starts) / hours if hours else 0, "lengths": lengths,
            "offs": [p["minutes"] for p in offs], "short_runs": sum(1 for m in lengths if m < SHORT_MIN), "most": most_starts(starts),
            "short_offs": sum(1 for p in offs if p["minutes"] < SHORT_MIN and not in_post_defrost(p["start"], onsets))}


def valve_figures(rows, T, onsets):
    """The valve at its limit, over `eevfloor`'s spans."""
    spans = eevfloor_audit(rows, T, onsets)[0]
    return {"spans": len(spans), "min": sum(s["min"] for s in spans),
            "sh": min((s["sh_min"] for s in spans if s["sh_min"] is not None), default=None),
            "dmo": min((s["dmo_min"] for s in spans if s["dmo_min"] is not None), default=None)}


def tariff_figures(rows):
    """(the lower block's share of the electricity, feninga per kWh of heat or None) over the period; None without electricity."""
    days, heats = tariff_kwh(rows), tariff_kwh(rows, "heat_output", 1000.0)
    el = {k: sum(d[k] for d in days.values()) for k in ("high", "low")}
    heat = {k: sum(d[k] for d in heats.values()) for k in ("high", "low")}
    total = el["high"] + el["low"]
    return (el["low"] / total, tariff_heat_columns(el, heat)[2]) if total else None


def fault_values(S, a, end):
    """The fault bitmap and code readings other than 0 in [a, end), the value in force at a included."""
    return [v for k in CHECK_NEEDS["faults"] for v in [value_at(S[k], a)] + [v for t, v in S[k] if a < t < end] if v]


def check_grid_figures(p, rows, T, readable):
    """The parts of one period read off the 30 s grid; a part whose entities cannot be read stays None."""
    sign_defrost_heat(rows)
    onsets = defrost_onsets(rows)
    if readable(*CHECK_NEEDS["runs"]):
        p["runs"] = run_figures(rows, onsets)
    if readable(*CHECK_NEEDS["defrosts"]):
        cost = sum(c[4] for c in defrost_costs(rows, onsets)[1])
        el = integrate_kwh(rows, "electrical_power", unit_w=1.0)
        p["defrosts"] = (len(onsets), cost if el else None, 100 * cost / el if el else None)
    if readable(*CHECK_NEEDS["phases"]):
        p["phases"] = hydro_groups(rows, T, onsets, "all").get("all", {})
    if readable(*CHECK_NEEDS["valve limit"]):
        p["limit"] = valve_figures(rows, T, onsets)
    if readable(*CHECK_NEEDS["window"]):
        p["window"] = window_stats(rows, T, onsets)
    if readable(*CHECK_NEEDS["tariff"]):
        p["tariff"] = tariff_figures(rows)


def check_period(a, b, T, cache):
    """Every figure `check` prints for [a, b), from one pull; None = not read."""
    text = pull_text(a, b, CHECK_ENTITIES, cache, check_extra_sql(a, b))
    S = parse_states(text, CHECK_ENTITIES)[0]
    last = last_row(text)
    end = data_end(b, last)
    p = {"a": a, "b": b, "end": end, "faults": None, "alerts": {}, "runs": None, "defrosts": None, "phases": None, "limit": None, "window": None,
         "tariff": None, "room": None, "unread": {}, "silent": 0, "short": None, "data_to": None, "bus": None}
    gone, room = parse_check_extras(text)
    if room:
        hours = len(range(math.ceil(a / 3600) * 3600, math.ceil(max(end, a)), 3600))
        p["room"] = (st.mean(room), min(room), len(room), hours)
    unread = {e: unread_seconds(S[e], gone.get(entity_id(e), []), a, end) if end > a else 0 for e in CHECK_ENTITIES if e != BUS_LIVE}
    readable = lambda *names: end > a and all(unread[n] < end - a for n in names)
    if not any(readable(e) for e in unread):
        p["nodata"] = ["all"]
        return p
    p["unread"] = {e: s for e, s in unread.items() if s}
    p["silent"], p["data_to"] = silent_seconds(S, a, end), min(last, b)
    p["short"] = last if end < b else None
    if readable(*CHECK_NEEDS["faults"]) or fault_values(S, a, end):
        p["faults"] = fault_values(S, a, end)
    for name, rule in DEPLOYED_ALERTS:
        if readable(*CHECK_NEEDS[name]):
            p["alerts"][name] = len(alert_fires(S, a, min(b, last), *rule[1:])[0])
    rows = grid(S, a, end)
    p["bus"] = bus_share(rows) if S[BUS_LIVE] else None
    check_grid_figures(p, rows, T, readable)
    parts = {"faults": p["faults"], "runs": p["runs"], "defrosts": p["defrosts"], "phases": p["phases"], "valve limit": p["limit"],
             "window": p["window"], "tariff": p["tariff"], "room": p["room"]}
    p["nodata"] = [k for k, v in parts.items() if v is None] + [f"{n} alert" for n, _ in DEPLOYED_ALERTS if n not in p["alerts"]]
    return p


def mmm(values):
    """'min / median / max', '-' when empty."""
    return f"{min(values):g} / {st.median(values):g} / {max(values):g}" if values else "-"


def num(v, fmt="{:.1f}"):
    return "-" if v is None else fmt.format(v)


def check_read(p, *entities):
    """Were these entities read for some of the period?"""
    return p["data_to"] is not None and all(p["unread"].get(e, 0) < p["end"] - p["a"] for e in entities)


def check_cells(p):
    """[(label, text)] of one period's one-line figures; 'no data' for what was not read, never a 0 in its place."""
    r, lim, w, d = p["runs"], p["limit"], p["window"], p["defrosts"]
    out = [("data to", None if p["data_to"] is None else cet(p["data_to"])), ("bus share", None if p["bus"] is None else f"{p['bus']:.0%}"),
           ("fault readings not 0", None if p["faults"] is None else str(len(p["faults"])) + (f" (values {sorted(set(p['faults']))})" if p["faults"] else ""))]
    out += [(f"alert fires: {name}", None if name not in p["alerts"] else str(p["alerts"][name])) for name, _ in DEPLOYED_ALERTS]
    out += [("starts", r and f"{r['starts']}" + (f" (+{r['going']} going at FROM)" if r["going"] else "")),
            ("starts per hour", r and f"{r['per_hour']:.2f}"), ("run min: min / med / max", r and mmm(r["lengths"])),
            ("off min: min / med / max", r and mmm(r["offs"])), ("runs under 10 min", r and str(r["short_runs"])),
            ("off under 10 min, not after a defrost", r and (str(r["short_offs"]) if "defrosts" not in p["nodata"] else None)),
            ("most starts in 60 min", r and str(r["most"])),
            ("defrosts: count, cost", d and f"{d[0]}, {num(d[1], '{:.2f}')} kWh el ({num(d[2])} %)"),
            ("valve at its limit: spans, min", lim and f"{lim['spans']}, {lim['min']:.1f}"),
            ("valve limit: lowest superheat K", lim and num(lim["sh"])), ("valve limit: lowest discharge - outlet K", lim and num(lim["dmo"])),
            ("electricity / heat kWh", w and f"{w['e_all']:.2f} / {w['h_all']:.2f}"),
            ("COP / outlet C", w and f"{num(w['h_all'] / w['e_all'] if w['e_all'] else None, '{:.2f}')} / {num(w['out_c']) if check_read(p, 'water_outlet') else 'no data'}"),
            ("ideal COP / of ideal", f"{w['ideal']} / {w['of_ideal']}" if w and check_read(p, *hp_cycle.INPUTS) else None),
            ("probe mean C", num(w["probe"]) if w and check_read(p, "ambient") else None),
            ("lower tariff share", p["tariff"] and f"{p['tariff'][0]:.0%}"),
            ("feninga per kWh heat", p["tariff"] and num(p["tariff"][1], "{:.2f}")),
            ("room C: mean / lowest hour (hours)", p["room"] and "{:.1f} / {:.1f} ({} of {})".format(*p["room"]))]
    return [(label, "no data" if value is None else value) for label, value in out]


def check_phase_row(p, lab):
    """n and the medians of one phase; 0 rows = the phase did not occur."""
    if p["phases"] is None:
        return "no data"
    g = p["phases"].get(lab)
    cells = [f"{len(g['hz']) if g else 0:>6}"]
    for _, key, entity, fmt in CHECK_PHASE_COLUMNS:
        cells.append(f"{'no data' if not check_read(p, entity) else q(g[key], fmt) if g else '-':>10}")
    return "".join(cells)


def check_limits(p):
    """(crossed, not checked) of one period's five limits. One whose input was unread for more than SILENT_S (a restart is less) is not checked
    unless it crossed. The lowest superheat at the valve limit is printed and not judged: single samples of -0.7 K occur (12-12 to 12-31), and
    under 1 K for 2 min is the wet suction rule."""
    checks = {"fault readings": None if p["faults"] is None else f"fault readings not 0: {len(p['faults'])}" if p["faults"] else ""}
    for name, _ in DEPLOYED_ALERTS:
        n = p["alerts"].get(name)
        checks[f"{name} alert"] = None if n is None else f"{name} fires: {n}" if n else ""
    most = p["runs"]["most"] if p["runs"] else None
    checks["starts in 60 min"] = None if most is None else f"{most} starts in 60 min (over {STARTS_LIMIT})" if most > STARTS_LIMIT else ""
    needs = {"fault readings": "faults", "starts in 60 min": "runs"} | {f"{name} alert": name for name, _ in DEPLOYED_ALERTS}
    lost = {k for k, part in needs.items() if any(p.get("unread", {}).get(e, 0) > SILENT_S for e in CHECK_NEEDS[part])}
    return [v for v in checks.values() if v], [k for k, v in checks.items() if v is None or k in lost and not v]


def check_notes(p):
    """What a period's figures do not cover."""
    notes = []
    if p["nodata"]:
        notes.append("no data" if p["nodata"] == ["all"] else "no data: " + ", ".join(p["nodata"]))
    if p["unread"]:
        notes.append("not read: " + ", ".join(f"{e} {s / 60:.1f} min" for e, s in p["unread"].items()))
    if p["silent"] > SILENT_S:
        notes.append(f"recorder silent {p['silent'] / 60:.1f} min")
    if p.get("short"):
        notes.append(f"data ends {cet(p['short'])}")
    return notes


def check_partial(p):
    """Was the recorder silent, or did its data end early, for more than SILENT_S? Less (a restart) is named and nothing more."""
    return p["silent"] > SILENT_S or bool(p.get("short")) and p["b"] - p["short"] > SILENT_S


def check_last_line(periods):
    """What crossed a limit in the first period, how many of the five could be checked, and what either period's figures do not cover."""
    crossed, unchecked = check_limits(periods[0])
    total = len(DEPLOYED_ALERTS) + 2
    if crossed:
        head = "crossed: " + "; ".join(crossed)
    elif len(unchecked) == total:
        head = "nothing could be checked"
    else:
        head = "no crossing in what was read" if unchecked or check_partial(periods[0]) else "no limit crossed"
    line = f"{head} ({total - len(unchecked)} of {total} limits checked, first column)"
    if unchecked:
        line += "; not checked: " + ", ".join(unchecked)
    for tag, p in zip(("first", "ref"), periods):
        line += "".join(f"; {tag + ': ' if len(periods) > 1 else ''}{note}" for note in check_notes(p))
    return line


def cmd_check(spans, cache):
    T = timeline()
    periods = [check_period(a, b, T, cache) for a, b in spans]
    tags = [f"{tag} {cet(p['a'])}..{cet(p['b'])}" for tag, p in zip(("first", "ref"), periods)]
    print(f"{'figure':40} | " + " | ".join(f"{t:30}" for t in tags))
    for row in zip(*(check_cells(p) for p in periods)):
        print(f"{row[0][0]:40} | " + " | ".join(f"{value:30}" for _, value in row))
    print(f"\n{'phase':10} | {'period':6}" + f"{'n':>6}" + "".join(f"{name:>10}" for name, *_ in CHECK_PHASE_COLUMNS))
    for lab in CHECK_PHASES:
        for tag, p in zip(("first", "ref"), periods):
            print(f"{lab:10} | {tag:6}{check_phase_row(p, lab)}")
    print(check_last_line(periods))


def selftest_alerts(chk):
    # raw rows: run on at 60 (off before), valve 200 from 60; a defrost stroke 450 at 400-500 in case 5
    base = {"compressor_frequency": [(0, 0), (60, 35), (3000, 0)], "main_eev": [(0, 350), (60, 200)],
            "discharge_minus_outlet": [(0, 10)], "suction_superheat": [(0, 5)]}
    def S_with(**kw):
        d = {k: list(v) for k, v in base.items()}
        d.update(kw)
        return d
    fires = lambda S, rule: alert_fires(S, 0, 3000, *rule[1:])[0]
    sh = ALERT_RULES[0]
    chk("alerts: 90 s below is a near miss, no fire", fires(S_with(suction_superheat=[(0, 5), (100, 0), (190, 2)]), sh) == [] and
        alert_fires(S_with(suction_superheat=[(0, 5), (100, 0), (190, 2)]), 0, 3000, *sh[1:])[1] == [(100, 190, False)])
    chk("alerts: a short span ended by the stop is flagged", alert_fires(S_with(compressor_frequency=[(0, 0), (60, 35), (150, 0)],
        suction_superheat=[(0, 5), (100, 0), (400, 2)]), 0, 3000, *sh[1:])[1] == [(100, 150, True)])
    chk("alerts: 200 s below fires at start + hold", [f[0] for f in fires(S_with(suction_superheat=[(0, 5), (100, 0), (300, 2)]), sh)] == [220])
    chk("alerts: exactly hold s fires", [f[0] for f in fires(S_with(suction_superheat=[(0, 5), (100, 0), (220, 2)]), sh)] == [220])
    chk("alerts: compressor off never fires", fires(S_with(compressor_frequency=[(0, 0)], suction_superheat=[(0, 5), (100, 0)]), sh) == [])
    chk("alerts: a flicker resets the hold", fires(S_with(suction_superheat=[(0, 5), (100, 0), (160, 1), (220, 0), (280, 1), (340, 0), (400, 1)]), sh) == [])
    chk("alerts: not during a defrost stroke, fires after it", [f[0] for f in fires(S_with(main_eev=[(0, 350), (60, 200), (100, 450), (400, 200)],
        suction_superheat=[(0, 5), (90, 0), (600, 3)]), sh)] == [520])
    chk("alerts: one fire per true span", len(fires(S_with(suction_superheat=[(0, 5), (100, 0), (1000, 2)]), sh)) == 1)
    chk("alerts: still true at the window end fires", [f[0] for f in alert_fires(S_with(suction_superheat=[(0, 5), (100, 0)]), 0, 400, *sh[1:])[0]] == [220])
    dmo, dmo_old = ALERT_RULES[1], ALERT_RULES[7]
    chk("alerts: a margin of 1 K that stays low from the ramp on fires in every variant", [len(fires(S_with(discharge_minus_outlet=[(0, 10), (100, 1)]), r)) for r in ALERT_RULES[1:5]] == [1] * 4)
    chk("alerts: margin low in the start ramp only does not fire", fires(S_with(discharge_minus_outlet=[(0, 10), (100, 2), (900, 8)]), dmo) == [])
    chk("alerts: margin low from the ramp on and staying fires at run start + 15 + 3 min; the form deployed until 12-26 never does",
        [f[0] for f in fires(S_with(discharge_minus_outlet=[(0, 10), (100, 2)]), dmo)] == [60 + 900 + 180] and fires(S_with(discharge_minus_outlet=[(0, 10), (100, 2)]), dmo_old) == [])
    chk("alerts: margin low in the start ramp does not fire (run 220 s old at the fire instant)",
        fires(S_with(discharge_minus_outlet=[(0, 10), (100, 2)]), dmo_old) == [])
    chk("alerts: the rejected span is reported with its run age at the fire instant and at its end",
        alert_fires(S_with(discharge_minus_outlet=[(0, 10), (100, 2), (500, 8)]), 0, 3000, *dmo_old[1:])[2] == [(100, 500, 220, 440)])
    chk("alerts: margin low in an old run fires", [f[0] for f in fires(S_with(compressor_frequency=[(-1000, 35), (3000, 0)],
        discharge_minus_outlet=[(0, 10), (100, 2)]), dmo)] == [280])
    chk("alerts: below is strict", fires(S_with(compressor_frequency=[(-1000, 35), (3000, 0)], discharge_minus_outlet=[(0, 10), (100, 3)]), dmo) == []
        and len(fires(S_with(compressor_frequency=[(-1000, 35), (3000, 0)], discharge_minus_outlet=[(0, 10), (100, 2.5)]), dmo)) == 1)
    chk("alerts: run start walks back over the run's rows", run_start_before(S_with(compressor_frequency=[(0, 0), (60, 35), (120, 40), (3000, 0)]), 500) == 60
        and run_start_before(base, 3100) is None)
    out = captured(cmd_alerts, S_with(compressor_frequency=[(-1000, 35), (3000, 0)], discharge_minus_outlet=[(0, 10), (100, 2)]), 0, 3000)
    chk("alerts: report names each rule with its fire count", "wet suction: superheat below 1 K, 2 min: fires 0" in out and
        "below 3 K, run age >= 15 min, held 3 min: fires 1 (" in out and "held 48.3 min" in out)
    # between-updates classification: a span opened 0.2 s after a suction_gas row and closed 0.3 s after a saturation row is an artefact; one input only is not
    S2 = S_with(suction_superheat=[(0, 5), (100.2, 0), (110.3, 5), (200.2, 0), (210.2, 5)], suction_gas=[(0, 3), (100, 2), (200, 1), (210, 3)],
                low_pressure_saturation=[(0, -2), (110, -3)])
    chk("alerts: short spans between the two inputs' updates are counted, a same-input span is not",
        between_updates(S2, "suction_superheat", alert_fires(S2, 0, 3000, *sh[1:])[1]) == 1 and between_updates(S2, "evaporator_coil", [(1, 2)]) is None)
    chk("alerts: the short-span line names the artefact count and the lengths", "short spans: 1 of 2 start with one input's row" in captured(cmd_alerts, S2, 0, 3000)
        and "lengths median 10.0 s, max 10.1 s" in captured(cmd_alerts, S2, 0, 3000))
    ov = ALERT_RULES[5]
    old_run = dict(compressor_frequency=[(-3000, 35), (3000, 0)])
    # the 12-09 16:04 case: an 18 min boost at 49 Hz, valve 248 -> 161, superheat 5, in a run 4 min old at the fire instant: rejected by the run age
    young = S_with(compressor_frequency=[(0, 0), (60, 39), (240, 49), (1320, 35), (3000, 0)], main_eev=[(0, 350), (60, 260), (240, 248), (1000, 170), (1320, 100)],
                   suction_superheat=[(0, 5)])
    chk("alerts: open valve: a 21 min boost in a young run does not fire (true 5 min past the run-age gate, no rejected span)",
        fires(young, ov) == [] and alert_fires(young, 0, 3000, *ov[1:])[2] == [] and [(s_, e_) for s_, e_, _ in alert_fires(young, 0, 3000, *ov[1:])[1]] == [(960, 1320)])
    # the signature true from the start of a run and staying true (a branch straight out of the boost, no dip): fires at start + gate + hold, with no
    # recorder row anywhere near start + gate
    straight = S_with(compressor_frequency=[(0, 0), (60, 50), (7200, 0)], main_eev=[(0, 350), (60, 240)], suction_superheat=[(0, 4)])
    chk("alerts: open valve: a branch straight out of the boost fires at run start + 15 + 15 min", [f[0] for f in fires(straight, ov)] == [60 + 900 + 900])
    chk("alerts: open valve: the deployed-until-12-09 form misses that branch (one fire at the first hold's end only)",
        [f[0] for f in fires(straight, ALERT_RULES[6])] == [60 + 900])
    branch = S_with(main_eev=[(0, 350), (60, 200), (100, 239)], suction_superheat=[(0, 4)], **old_run)
    chk("alerts: open valve: 50 Hz, valve 239, superheat exactly 4 K in an old run fires after 15 min",
        [f[0] for f in fires(dict(branch, compressor_frequency=[(-3000, 50), (3000, 0)]), ov)] == [900])
    chk("alerts: open valve: 40 Hz (a branch hunting under a 50 Hz cap) is inside the band", [f[0] for f in fires(dict(branch, compressor_frequency=[(-3000, 40), (3000, 0)]), ov)] == [900])
    chk("alerts: open valve: 36 Hz (the floor) is outside the band", fires(dict(branch, compressor_frequency=[(-3000, 36), (3000, 0)]), ov) == [])
    chk("alerts: open valve: 70 Hz (an old boost) is outside the band", fires(dict(branch, compressor_frequency=[(-3000, 70), (3000, 0)]), ov) == [])
    chk("alerts: open valve: valve at 120 is not open", fires(dict(branch, compressor_frequency=[(-3000, 50), (3000, 0)], main_eev=[(0, 120)]), ov) == [])
    chk("alerts: open valve: superheat 3.9 K is not held", fires(dict(branch, compressor_frequency=[(-3000, 50), (3000, 0)], suction_superheat=[(0, 3.9)]), ov) == [])
    chk("alerts: open valve: the deployed variant fires on the young-run boost", len(fires(young, ALERT_RULES[6])) == 1)
    chk("alerts: open valve: the report prints the superheat as the value", "suction_superheat 4.0" in captured(cmd_alerts, dict(branch, compressor_frequency=[(-3000, 50), (3000, 0)]), 0, 3000))
    out = captured(cmd_alerts, S_with(discharge_minus_outlet=[(0, 10), (100, 2)]), 0, 3000)
    y = ts("2026-12-31 23:00")
    turn = captured(cmd_alerts, S_with(compressor_frequency=[(y - 3000, 35), (y + 9000, 0)],
                                       discharge_minus_outlet=[(y - 3000, 10), (y + 1000, 2), (y + 1400, 10), (y + 5000, 2), (y + 5400, 10)]), y, y + 9000)
    chk("alerts: the days are listed in time order across the turn of the year", "(12-31 1, 01-01 1)" in turn)
    chk("alerts: a rejected span still true past the run age prints as a MISS", "rejected by the run age 1, of which still true past 15 min of run age 1 (misses)" in out
        and "MISS " in out and "longest true span 48.3 min" in out)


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
    chk("59 Hz is no boost at the historical threshold", phase(59, 188, 35, 80) is None)
    chk("59 Hz is a boost under a 60 Hz cap", phase(59, 188, 35, 80, boost=58) == "boost")
    T9 = {"r08": [(100, 70), (200, 60)]}
    chk("boost_hz 60 before the cap, 58 after, 60 before any row", boost_hz(T9, 150) == 60 and boost_hz(T9, 250) == 58 and boost_hz({}, 50) == 60)
    T45 = {"r08": [(0, 45)]}
    chk("point 9 at 45: 44 Hz is a boost, the 40 Hz ramp / step-down row (frequency point 3) is not", boost_hz(T45, 10) == 43
        and phase(44, 180, 35, 80, boost=boost_hz(T45, 10)) == "boost" and phase(40, 200, 35, 80, boost=boost_hz(T45, 10)) is None)
    chk("point 9 at 50: 49 and 48 are boosts, 47 (a transition row) is not", boost_hz({"r08": [(0, 50)]}, 10) == 48)
    chk("boost_sample_hz 64 before the cap, 58 after", boost_sample_hz(T9, 150) == 64 and boost_sample_hz(T9, 250) == 58)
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
    sg = [(0, {"compressor_frequency": 60, "main_eev": 450, "heat_output": 20.0}), (30, {"compressor_frequency": 0, "main_eev": 450, "heat_output": 1.0}),
          (60, {"compressor_frequency": 35, "main_eev": 80, "heat_output": 6.0}), (90, {"compressor_frequency": 60, "main_eev": 450, "heat_output": None})]
    chk("defrost heat negated, stroke and normal rows untouched", sign_defrost_heat(sg) == 1 and [r["heat_output"] for _, r in sg] == [-20.0, 1.0, 6.0, None])
    def drow(t, hz, eev, w, h):
        return (t, {"compressor_frequency": hz, "main_eev": eev, "electrical_power": w, "heat_output": h})
    dc = ([drow(t, 35, 80, 2400, 6.0) for t in range(0, 600, 30)] + [drow(600 + 30 * k, 60, 450, 3000, -20.0) for k in range(4)]
          + [drow(720, 0, 450, 100, 0.0), drow(750, 0, 80, 100, 0.0)]
          + [drow(t, 35, 80, 2400, 6.0) for t in range(780, 1200, 30)] + [drow(1200, 60, 450, 3000, -20.0), drow(1230, 35, 80, 2400, 6.0)])
    dref, dcs = defrost_costs(dc, [600, 1200])
    chk("defrost span 4 reversal rows, ends at the valve drop, stroke not counted", [t for t, _ in defrost_span(dc, 600)] == [600, 630, 660, 690])
    chk("defrost ref el/heat from defrost-free running only", abs(dref - 2400 / 6000) < 1e-9)
    chk("defrost cost = el during + heat taken x ref", len(dcs) == 2 and abs(dcs[0][1] - 2.0) < 1e-9 and abs(dcs[0][2] - 0.1) < 1e-9
        and abs(dcs[0][3] + 80 / 120) < 1e-9 and abs(dcs[0][4] - (0.1 + 80 / 120 * 0.4)) < 1e-9)
    chk("a later reversal is not part of this span", len(defrost_span(dc, 600)) == 4 and [t for t, _ in defrost_span(dc, 1200)] == [1200])
    chk("coil-jump onset with no valve row gives an empty span", defrost_span(dc, 300) == [] and defrost_costs(dc, [300])[1][0][4] == 0)
    # ramp samples labelled descent must not bridge the boost (12-08 10:26: one descent sample read as 10.5 min)
    ramp_run = [(0, None), (30, "descent"), (60, "descent"), (90, "boost"), (120, "boost"), (150, "boost"), (180, "boost"),
                (210, "descent"), (240, "descent"), (270, "descent"), (300, "descent"), (330, "pinned"), (360, "pinned")]
    chk("ramp stripped before an initial boost", descent_minutes(strip_ramp(ramp_run, 0)) == 2.0)
    chk("span would have been 4.5 min", (300 - 30) / 60 == 4.5)
    late = [(t, "pinned") for t in range(0, 3600, 30)] + [(3600, "boost"), (3630, "boost"), (3660, "pinned")]
    chk("hourly rise strips nothing", strip_ramp(late, 0) == late)
    chk("no boost strips nothing", strip_ramp([(0, "descent"), (30, "pinned")], 0) == [(0, "descent"), (30, "pinned")])
    # hydro labels: off needs 0 now and next; stop transient and post-defrost are None; split needs both temperatures
    T0 = [{"floor": [(0, 35)], "limit": [(0, 80)], "global_min": [(0, 70)], "opening": [(0, 200)], "period": [(0, 25)], "pump": [(0, "manual 80")]}]
    def hr(t, hz, eev, wo=None, wi=None, flow=None):
        return (t, {"compressor_frequency": hz, "main_eev": eev, "water_outlet": wo, "water_inlet": wi, "water_flow": flow,
                    "heat_output": 6.0, "electrical_power": 2400, "pump_target": 80, "pump_actual": 32, "fan_1": 500, "fan_2": 500})
    H = [hr(0, 0, 350, 44, 42, 1.8), hr(30, 0, 350, 43, 41, 1.8), hr(60, 20, 200), hr(90, 70, 200, 48, 43, 1.8), hr(120, 35, 150, 46, 43, 1.8),
         hr(150, 35, 80, 45, 42, 1.8), hr(180, 35, 80, 45, 42), hr(210, 0, 80, 44, 43, 1.8), hr(240, 0, 350, 43, 42, 1.8)]
    class _T(dict):
        pass
    Tt = _T(T0[0])
    hg = hydro_groups(H, Tt, [], "period")
    g = next(iter(hg.values()))
    chk("hydro off = 0 now and next (2 off rows, stop transient 180->210 excluded)", len(g["off"]["hz"]) == 2 and g["off"]["split"] == [2, 1])
    chk("hydro boost / descent / pinned labelled", len(g["boost"]["hz"]) == 1 and len(g["descent"]["hz"]) == 1 and len(g["pinned"]["hz"]) == 1)
    chk("hydro split needs both temperatures (pinned 150 has both, 180 is the stop transient)", g["pinned"]["split"] == [3])
    chk("hydro ramp-up: the 20 Hz start row is its own group, not a phase", len(g["ramp-up"]["hz"]) == 1 and g["ramp-up"]["hz"] == [20]
        and sum(len(v["hz"]) for k, v in g.items() if k != "ramp-up") == 5)
    chk("hydro duty = heat - W per running row, none on off rows", g["boost"]["duty"] == [6.0 - 2.4] and g["off"]["duty"] == [])
    # history labels: a floor row the ramp passes through, the step-down after the boost, a rise from a warm floor
    H2 = [hr(0, 0, 350, 44, 42), hr(30, 20, 200), hr(60, 35, 200, 46, 43), hr(90, 70, 200, 48, 43), hr(120, 45, 160, 47, 43), hr(150, 35, 120, 46, 43),
          hr(180, 35, 80, 45, 42), hr(210, 62, 80, 45, 42), hr(240, 35, 80, 45, 42), hr(270, 0, 80, 44, 43), hr(300, 0, 350, 43, 42)]
    g2 = next(iter(hydro_groups(H2, Tt, [], "period").values()))
    chk("hydro labels: ramp-up = 20 Hz row and the 35 Hz row before the first boost; step-down = 45 Hz after it; rise = 62 Hz after a floor phase",
        g2["ramp-up"]["hz"] == [20, 35] and g2["step-down"]["hz"] == [45] and g2["rise"]["hz"] == [62] and g2["boost"]["hz"] == [70]
        and g2["descent"]["hz"] == [35] and g2["pinned"]["hz"] == [35])  # 240 s is the stop transient
    H3 = [hr(0, 0, 350, 44, 42), hr(30, 20, 200), hr(60, 35, 200, 46, 43), hr(90, 35, 150, 46, 43), hr(120, 0, 150), hr(150, 0, 350)]
    g3 = next(iter(hydro_groups(H3, Tt, [], "period").values()))
    chk("hydro labels: a run with no boost keeps its floor labels (no ramp-up stripping) and its 20 Hz row is ramp-up",
        g3["ramp-up"]["hz"] == [20] and g3["descent"]["hz"] == [35] and "step-down" not in g3)  # 90 s is the stop transient
    chk("run_marks: first boost and first floor after it", run_marks(H2, Tt, [])[30] == (90, 150) and run_marks(H3, Tt, [])[30] == (None, None))
    chk("gap_bins: Hz bins inclusive, SH buckets clamp, half-up rounding, age bins half-open",
        gap_bins(36, 2, 0) == ("30-36", "<=2", "0-3 min") and gap_bins(37, 2.5, 180) == ("37-43", "3", "3-8 min")
        and gap_bins(52, 7, 899) == ("44-52", ">=6", "8-15 min") and gap_bins(53, 4, 900) == ("53-66", "4", "15-30 min")
        and gap_bins(29, 4, 10) == (None, "4", "0-3 min") and gap_bins(70, None, None) == ("67+", None, None) and gap_bins(70, 80, 5)[1] is None)
    Hg = [(t, dict(r, low_pressure_saturation=-5, evaporator_coil=-1, ambient=2, suction_superheat=(5 if r["compressor_frequency"] >= 60 else 2)))
          for t, r in H2]
    cg = gap_cells(Hg, Tt, [])
    chk("gap table A: boost rows (70, 62 Hz) land in the 67+ / 53-66 x SH 5 cells with c-Te 4, p-Te 7, duty 3.6; the floor rows in 30-36 x <=2",
        cg["sh"][("67+", "5")]["c_te"] == [4] and cg["sh"][("53-66", "5")]["p_te"] == [7] and abs(cg["sh"][("67+", "5")]["duty"][0] - 3.6) < 1e-9
        and len(cg["sh"][("30-36", "<=2")]["c_te"]) == 3 and ("30-36", "5") not in cg["sh"])  # 60, 150, 180 s; 240 s is the stop transient
    chk("gap table B: run age from the run's start (30 s): the 70 Hz row at 60 s is 0-3 min, the 62 Hz row at 180 s is 3-8 min; the stop transient is out",
        cg["age"][("67+", "0-3 min")]["c_te"] == [4] and cg["age"][("53-66", "3-8 min")]["c_te"] == [4]
        and sum(len(c["c_te"]) for c in cg["age"].values()) == 6)  # 60..210 s; 30 s is 20 Hz (no bin), 240 s the stop transient
    gout = captured(cmd_gap, Hg, Tt, []).splitlines()
    chk("gap prints four tables with a header each and one line per cell", sum(1 for l in gout if l.startswith("# table")) == 4
        and any(l.startswith("67+    5 ") for l in gout) and any(l.startswith("67+    0-3 min") for l in gout))
    chk("off_bin edges: 599 s < 10 min, 600 s is 10-20, 2400 s is 40+, None without a previous run", off_bin(599) == "<10 min" and off_bin(600) == "10-20 min"
        and off_bin(2400) == "40+ min" and off_bin(None) is None)
    # table C: two runs; the second one's ramp-up rows keyed by the off period between them (660 s = 10-20 min); the first run has no bin
    Hc = [hr(0, 0, 350, 44, 42), hr(30, 39, 200, 40, 37), hr(60, 70, 200, 48, 43), hr(90, 35, 150, 46, 43), hr(120, 35, 80, 45, 42), hr(150, 0, 80)] + \
         [hr(150 + 30 * k, 0, 350, 43, 42) for k in range(1, 22)] + \
         [hr(810, 22, 200), hr(840, 39, 200, 40, 37), hr(870, 70, 200, 44, 40), hr(900, 35, 120, 45, 42), hr(930, 0, 120), hr(960, 0, 350)]
    Hc = [(t, dict(r, low_pressure_saturation=-4, evaporator_coil=0, ambient=3, suction_superheat=4, suction_gas=1)) for t, r in Hc]
    cc = gap_cells(Hc, Tt, [])
    chk("gap table C: the second run's ramp-up rows (22 and 39 Hz; the 22 Hz row has no Hz bin and is out) land in 10-20 min; the first run's 39 Hz ramp-up row in no bin",
        list(cc["off"]) == ["10-20 min"] and cc["off"]["10-20 min"]["w"] == [2400] and cc["off"]["10-20 min"]["out"] == [40])
    chk("gap gas columns: p-gas = probe - suction gas (2), c-gas = coil - suction gas (-1), so p-Te = p-gas + SH (7 = 2 + 4 + 1 rounding-free here: Te -4, probe 3)",
        cc["sh"][("37-43", "4")]["p_gas"] == [2, 2] and cc["sh"][("37-43", "4")]["c_gas"] == [-1, -1] and cc["sh"][("37-43", "4")]["p_te"] == [7, 7])
    ca = gap_cells(Hc, Tt, [], age=(0.5, 1.5))
    chk("gap --age 0.5 1.5: only rows 30-90 s into a run stay (runs start at 30 and 810: both 70 Hz rows at 30 / 60 s, run 1's 35 Hz row at 60 s, run 2's 39 Hz row at 30 s; the age-0 rows and the 22 Hz row are out)",
        sorted(ca["valve"]) == [("30-36", "101-160"), ("37-43", "161-220"), ("67+", "161-220")] and len(ca["valve"][("67+", "161-220")]["w"]) == 2
        and ca["valve"][("67+", "161-220")]["runs"] == {30, 810} and ca["valve"][("37-43", "161-220")]["runs"] == {810} and ca["valve"][("30-36", "101-160")]["runs"] == {30})
    cp_ = gap_cells(Hc, Tt, [], probe=(3, 3))
    chk("gap --probe 3 3: rows at probe 3 stay (the fixture's probe is 3 on every row), the same cells as unfiltered", sorted(cp_["sh"]) == sorted(cc["sh"]))
    chk("gap --probe 4 9: no row reads a probe of 4 or more, every table empty; the bounds are inclusive (2..3 keeps them)",
        not gap_cells(Hc, Tt, [], probe=(4, 9))["sh"] and sorted(gap_cells(Hc, Tt, [], probe=(2, 3))["sh"]) == sorted(cc["sh"]))
    chk("gap --age 1.5 3: no row of either run is that old, every table empty; runs per cell counts distinct starts in the unfiltered cells",
        not gap_cells(Hc, Tt, [], age=(1.5, 3))["valve"] and not gap_cells(Hc, Tt, [], age=(1.5, 3))["off"]
        and cc["valve"][("67+", "161-220")]["runs"] == {30, 810} and cc["valve"][("30-36", "101-160")]["runs"] == {30})
    chk("gap table D: the 70 Hz rows at valve 200 land in (67+, 161-220), the 35 Hz row at 150 in (30-36, 101-160); the 35 Hz row at 80 is the stop transient and is out",
        sorted(k for k in cc["valve"] if k[0] in ("67+", "30-36")) == [("30-36", "101-160"), ("67+", "161-220")]
        and valve_bin(100) == "<=100" and valve_bin(101) == "101-160" and valve_bin(221) == ">220" and valve_bin(None) is None)
    # gap subcooling columns (liq-out, ret-liq): populated only on bus-live rows (>= 10 replies/min), empty on Tuya rows (< 10)
    Hliq = [(t, dict(r, cooling_coil_condenser_liquid=(45.0 if j % 2 else 40.0), **{BUS_LIVE: (25 if j % 2 else 9)}))
            for j, (t, r) in enumerate(Hc)]
    clq = gap_cells(Hliq, Tt, [])
    chk("gap subcooling: liq-out and ret-liq only count bus-live rows (>= 10 replies/min); 70 Hz at t=60 (j=2, bus=9) skipped, t=870 (j=29, bus=25, out=44, ret=40, liq=45) counted",
        clq["age"][("67+", "0-3 min")]["liq_out"] == [1.0] and clq["age"][("67+", "0-3 min")]["ret_liq"] == [-5.0]
        and clq["valve"][("67+", "161-220")]["liq_out"] == [1.0] and clq["valve"][("67+", "161-220")]["ret_liq"] == [-5.0])
    gout_liq = captured(cmd_gap, Hliq, Tt, []).splitlines()
    chk("gap report prints liq-out and ret-liq columns in tables B and D",
        any("liq-out" in l and "ret-liq" in l for l in gout_liq) and any(l.startswith("67+    0-3 min") and "1.0" in l and "-5.0" in l for l in gout_liq))
    Hh = [(t, dict(r, water_flow=1.8, **{BUS_LIVE: (25 if j % 2 else 0)})) for j, (t, r) in enumerate(H2)]
    hc = heatcheck_rows(Hh, Tt, [])
    calc = 1.8 * 5 * HEAT_KW_PER_M3H_K
    chk("heatcheck: heat - flow x split x 1.163 per phase, bus-live (odd rows) and Tuya rows apart; the 20 Hz row without water temperatures and the off rows skipped",
        abs(hc[("boost", "bus")][0] - (6.0 - calc)) < 1e-9 and ("boost", "tuya") not in hc and len(hc[("ramp-up", "tuya")]) == 1
        and len(hc[("pinned", "tuya")]) == 1 and ("pinned", "bus") not in hc and not any(k[0] == "off" for k in hc) and sum(len(v) for v in hc.values()) == 6)  # 240 s is the stop transient
    hout = captured(cmd_heatcheck, Hh, Tt, []).splitlines()
    chk("heatcheck prints under / over shares (the boost row reads under: 100 / 0)", any(l.startswith("boost     bus") and l.split()[-2:] == ["100", "0"] for l in hout))
    def offrow(t):  # runs 0-600 s and 2400-3000 s around a 30 min stop; the split falls from 2 K to 0.5 K after 3 min; the bus is live from minute 8 on
        on, age = t < 600 or t >= 2400, (t - 600) / 60
        return {"compressor_frequency": 45 if on else 0, "main_eev": 100, "water_flow": 0.0 if age == 20 else 1.8, "water_inlet": 40.0,
                "water_outlet": 45.0 if on else 42.0 if age < 3 else 40.5, "heat_output": 8.0 if on else 3.0 if age < 3 else 0.0 if age < 15 else 0.2,
                BUS_LIVE: 25 if age >= 8 else 0}
    Ho = [(t, offrow(t)) for t in range(0, 3001, 30)]
    ho = heatcheck_off(Ho)
    chk("heatcheck off: only stop rows with the circulation running, by minutes since the stop and by source (the row with flow 0 is out, no running row is in)",
        {k: len(v) for k, v in ho.items()} == {("0-3 min", "tuya"): 6, ("3-8 min", "tuya"): 10, ("8-15 min", "bus"): 14, ("15+ min", "bus"): 29}
        and set(ho[("0-3 min", "tuya")]) == {(2.0, 3.0)} and set(ho[("8-15 min", "bus")]) == {(0.5, 0.0)} and set(ho[("15+ min", "bus")]) == {(0.5, 0.2)})
    hoo = captured(cmd_heatcheck_off, Ho).splitlines()
    chk("heatcheck off prints the split, the heat and the share of zero rows", any(l.split() == ["8-15", "min", "bus", "14", "0.50", "0.50", "0.00", "0.00", "100"] for l in hoo)
        and any(l.split() == ["15+", "min", "bus", "29", "0.50", "0.50", "0.20", "0.20", "0"] for l in hoo))
    with mock.patch("subprocess.run", return_value=mock.Mock(returncode=0, stdout="x")) as pull:
        recorder("select 1")
    chk("the recorder pull leaves the caller's stdin alone (a `while read` loop keeps its rows)", pull.call_args.kwargs.get("stdin") == subprocess.DEVNULL)
    chk("heatcheck off prints the bus rows first, then by minutes since the stop", [(l.split()[0], l.split()[2]) for l in hoo[1:] if not l.startswith("#")]
        == [("8-15", "bus"), ("15+", "bus"), ("0-3", "tuya"), ("3-8", "tuya")])
    def offcell(flow=1.8, out=40.5, heat=0.0, live=10, inlet=40.0, hz=0):
        return {"compressor_frequency": hz, "main_eev": 100, "water_flow": flow, "water_inlet": inlet, "water_outlet": out, "heat_output": heat, BUS_LIVE: live}
    He = [(30 * i, r) for i, r in enumerate([offcell(hz=45), offcell(flow=1.0, out=40.4), offcell(out=40.4), offcell(out=41.0, heat=3.0), offcell(flow=0.9, out=49.0, heat=9.0),
                                             offcell(live=9, out=42.0, heat=1.0), offcell(inlet=None), offcell(hz=45), offcell(out=40.2), offcell(hz=45), offcell(hz=45)])]
    chk("heatcheck off: every stop counts; flow 1.0 is in and 0.9 is out, 10 bus replies are bus and 9 are not, a row without an inlet is left out",
        {k: len(v) for k, v in heatcheck_off(He).items()} == {("0-3 min", "bus"): 4, ("0-3 min", "tuya"): 1})
    # poststop_heat: run, 20 min stop (3 K raw split for 2 min, then 0.5 K), run; expected 4 rows x 2 m3/h x 2.5 K x 1.163 x 30 s
    Hp = [(k * 30, {"compressor_frequency": 40 if k < 10 or k >= 50 else 0, "water_flow": 2.0, "water_inlet": 40.0, "heat_output": 6 if k < 11 else 0,
                    "water_outlet": 43.0 if k < 14 else 40.5, BUS_LIVE: 20}) for k in range(60)]
    ph = poststop_heat(Hp)
    chk("poststop: the split above the stop's own offset, summed over the first 5 min; the board's own figure beside it",
        len(ph) == 1 and abs(ph[0]["kwh"] - 4 * 2 * 2.5 * 1.163 * 30 / 3600) < 1e-9 and ph[0]["offset"] == 0.5 and abs(ph[0]["board"] - 6 * 30 / 3600) < 1e-9)
    chk("poststop: heat after minute 5 is not summed", abs(poststop_heat([(t, dict(r, water_outlet=43.0) if k == 21 else r) for k, (t, r) in enumerate(Hp)])[0]["kwh"] - ph[0]["kwh"]) < 1e-9)
    chk("poststop: a stop with a row off the bus, without flow or without a temperature in its first minutes is left out",
        [len(poststop_heat([(t, dict(r, **x) if k == 12 else r) for k, (t, r) in enumerate(Hp)])) for x in ({BUS_LIVE: 9}, {"water_flow": 0.9}, {"water_inlet": None})] == [0, 0, 0])
    chk("poststop: a stop too short to read its offset is left out", poststop_heat([(t, dict(r, compressor_frequency=40) if k >= 32 else r) for k, (t, r) in enumerate(Hp)]) == [])
    def hprow(k, hz, split, heat=0, flow=2.0, live=20):
        return (k * 30, {"compressor_frequency": hz, "water_flow": flow, "water_inlet": 40.0, "water_outlet": 40.0 + split, "heat_output": heat, BUS_LIVE: live})
    def hp3(k):  # stop A rows 10-49, stop B 60-99 (flow 1.0 and 10 replies: both just in), stop C 110-131 (11 min, no offset); runs between
        if 10 <= k < 50:
            split = 3.0 if k < 14 or k == 19 else 1.0 if k == 20 else 0.7 if 30 <= k < 36 else 0.3 if k >= 46 else 0.5
            return hprow(k, 0, split, {10: 6, 19: 2, 20: 4}.get(k, 0))
        if 60 <= k < 100:
            return hprow(k, 0, 1.0, flow=1.0, live=0) if k >= 85 else hprow(k, 0, 2.2 if k < 62 else 0.2, flow=1.0, live=10)
        return hprow(k, 0, 0.5) if 110 <= k < 132 else hprow(k, 40, 3.0, 6)
    H3, u = [hp3(k) for k in range(142)], 1.163 * 30 / 3600
    p3 = poststop_heat(H3)
    chk("poststop: the median late split per stop, rows to minute 4.5 in and minute 5 out, flow 1.0 and 10 replies in, the 11 min stop out",
        len(p3) == 2 and all(abs(x[k] - v) < 1e-9 for x, w in zip(p3, ({"offset": 0.5, "kwh": 5 * 2 * 2.5 * u, "first": 2 * 2.5 * u, "board": 8 * 30 / 3600},
                                                                        {"offset": 0.2, "kwh": 2 * 2.0 * u, "first": 2.0 * u, "board": 0.0})) for k, v in w.items()))
    chk("poststop: three good rows from minute 10 on are enough (a stop of 11.5 min counts)",
        len(poststop_heat([(t, dict(r, compressor_frequency=40) if k >= 33 else r) for k, (t, r) in enumerate(Hp)])) == 1)
    chk("poststop: a missing flow or outlet leaves the stop out; a missing heat reading only its board figure",
        [len(poststop_heat([(t, dict(r, **x) if k == 12 else r) for k, (t, r) in enumerate(Hp)])) for x in ({"water_flow": None}, {"water_outlet": None})] == [0, 0]
        and poststop_heat([(t, dict(r, heat_output=None) if k == 12 else r) for k, (t, r) in enumerate(Hp)])[0]["board"] is None)
    H5 = H3[:100] + [(t + 3000, dict(r, water_outlet=40.5)) if r["compressor_frequency"] == 0 else (t + 3000, r) for t, r in H3[:50]] + [hprow(k, 40, 3.0) for k in range(150, 160)]
    chk("poststop prints n of all stops, then mean, median, min, max, the mean without the first row and the board's mean",
        "n 2 of 3 stops, mean 0.141, median 0.141, min 0.039, max 0.242; without its first 30 s row: mean 0.107; counted by the board: mean 0.033 (n 2)" in captured(cmd_poststop, H3) and "no later start in the window" in captured(cmd_poststop, H3)
        and "n 3 of 3 stops, mean 0.094, median 0.039, min 0.000, max 0.242; without its first 30 s row: mean 0.071; counted by the board: mean 0.044 (n 3)" in captured(cmd_poststop, H5))
    H6 = [(t, dict(r, heat_output=None)) if t == 60 * 30 else (t, r) for t, r in H5]
    chk("poststop: a stop without a board figure stays in n and leaves the board's mean", all(x in captured(cmd_poststop, H6) for x in ("n 3 of 3 stops", "counted by the board: mean 0.067 (n 2)")))
    chk("poststop: a heat reading missing on the first row takes the board figure away", poststop_heat([(t, dict(r, heat_output=None) if k == 10 else r) for k, (t, r) in enumerate(Hp)])[0]["board"] is None)
    H7 = [(t, dict(r, water_outlet=42.5)) if t == 10 * 30 else (t, r) for t, r in H3]
    chk("poststop: first is the row at minute 0, not the second or the largest", abs(poststop_heat(H7)[0]["first"] - 2 * 2.0 * u) < 1e-9)
    chk("poststop: rows before the first bus reading leave the stop out", poststop_heat([(t, {a: b for a, b in r.items() if a != BUS_LIVE}) for t, r in Hp]) == [])
    chk("poststop: no board figure prints -, no stop says so", "counted by the board: mean -" in captured(cmd_poststop, [(t, dict(r, heat_output=None)) for t, r in Hp])
        and "0 of 0 stops usable" in captured(cmd_poststop, []) and "0 of 1 stops usable" in captured(cmd_poststop, [(t, dict(r, **{BUS_LIVE: 0})) for t, r in Hp]))
    chk("heatcheck off: mean and median each stand in their own column",
        any(l.split() == ["0-3", "min", "bus", "4", "0.50", "0.40", "0.75", "0.00", "75"] for l in captured(cmd_heatcheck_off, He).splitlines()))
    chk("hydro_ideal: electricity-weighted ideal and heat / ideal heat; '-' on no samples",
        (hydro_ideal([(1000, 3.0, 6.0), (1000, 2.0, 4.0)]) == ("5.00", "0.500") if hp_cycle.available() else
         hydro_ideal([(1000, 3.0, 6.0)]) == (hp_cycle.NEEDS_VENV, hp_cycle.NEEDS_VENV)) and (hydro_ideal([]) in (("-", "-"), (hp_cycle.NEEDS_VENV,) * 2)))
    chk("hydro group names the valve period", "per 25" in next(iter(hg)))
    chk("hydro COP = median heat / median W; off reads '-'", hydro_cop(g["pinned"]) == "2.50" and hydro_cop({"heat": [0.2], "w": [108]}) == "-" and hydro_cop({"heat": [], "w": [2400]}) == "-")
    He = [(t, dict(r, low_pressure_saturation=-5, evaporator_coil=-1, ambient=2, suction_gas=0, cooling_coil_condenser_liquid=40)) for t, r in H]
    He[5][1]["evaporator_coil"] = None
    ge = next(iter(hydro_groups(He, Tt, [], "period").values()))
    if hp_cycle.available():
        chk("hydro cyc: one (W, heat, ideal COP) per running row with the four cycle inputs, none on off rows",
            len(ge["boost"]["cyc"]) == 1 and ge["boost"]["cyc"][0][:2] == (2400, 6.0) and 4.8 < ge["boost"]["cyc"][0][2] < 5.0 and ge["off"]["cyc"] == [])  # Te -5, Tc 50 (outlet 48 + 2): 4.90
        Hm = [(t, dict(r, suction_gas=None)) for t, r in He]
        chk("hydro cyc: a row missing a cycle input adds no sample", all(v["cyc"] == [] for v in next(iter(hydro_groups(Hm, Tt, [], "period").values())).values()))
    else:
        print("SKIPPED (CoolProp): hydro cyc cases")
    chk("hydro c-Te and p-Te are per-row differences, a row missing the coil is skipped",
        ge["boost"]["c_te"] == [4] and ge["boost"]["p_te"] == [7] and ge["pinned"]["c_te"] == [] and ge["pinned"]["p_te"] == [7])
    Hn = [(t, dict(r, low_pressure_saturation=None, evaporator_coil=-1, ambient=2)) for t, r in H]
    gn = next(iter(hydro_groups(Hn, Tt, [], "period").values()))
    chk("hydro: a row without Te adds no gap and does not crash", gn["boost"]["c_te"] == [] and gn["boost"]["p_te"] == [])
    chk("hydro COP '-' with heat but no W rows", hydro_cop({"heat": [6.0], "w": []}) == "-")
    hout = captured(cmd_hydro, He, Tt, [], "period").splitlines()
    head = hout[0].split()
    brow = next(l for l in hout if " boost " in l).split()
    col = lambda name: brow[len(brow) - len(head) + head.index(name)]   # right-aligned: valid for the columns after the two-word headers
    i = brow.index("boost")
    chk("hydro printed row: COP after phase n Hz heat W Ic Im Vdc, then ideal, ofid, duty; c-Te and p-Te under their headers",
        head[head.index("phase") + 8] == "COP" and brow[i + 8] == "2.50" and head[head.index("COP") + 1:head.index("COP") + 4] == ["ideal", "ofid", "duty"]
        and (brow[i + 9] not in ("-", "needs") if hp_cycle.available() else brow[i + 9] == "needs") and col("c-Te") == "4" and col("p-Te") == "7")
    # bus columns: per-row Tuya - bus superheat, rows without a bus value skipped, p10 nearest rank, bus ids and names round-trip
    Hb = [(t, dict(r, suction_superheat=(1.4 if j % 2 else 2), low_pressure_saturation=(-4.6 if j % 2 else -5), **{BUS_LIVE: (25 if j % 2 else 0)}))
          for j, (t, r) in enumerate(H)]
    gb = next(iter(hydro_groups(Hb, Tt, [], "period").values()))
    nb = sum(len(v["bsh"]) for v in gb.values())
    chk("hydro bus: only bus-live rows count, bSH is the merged superheat on them", nb == sum(1 for j, _ in enumerate(H) if j % 2 and hydro_label(
        H[j][1], H[j + 1][1].get("compressor_frequency") if j + 1 < len(H) else None, H[j][0], Tt, []) and j + 1 < len(H))
        and all(d == 1.4 for v in gb.values() for d in v["bsh"]))
    Hk = [(t, dict(r, suction_superheat=1.4, **{BUS_LIVE: (10 if j % 2 else 9)})) for j, (t, r) in enumerate(H)]
    gk = next(iter(hydro_groups(Hk, Tt, [], "period").values()))
    chk("hydro bus-live gate: 10 replies a minute counts, 9 does not", sum(len(v["bsh"]) for v in gk.values()) == nb)
    chk("hydro bTe reads the merged saturation on bus-live rows only", all(v["bte"] and set(v["bte"]) == {-4.6} for v in gb.values() if v["hz"] and v["bte"]) and any(v["bte"] for v in gb.values()))
    PR = [(0, {"raw_ambient": 2.0, "bus_ambient": 1.6}), (30, {"raw_ambient": 2.0, "bus_ambient": 2.4}), (60, {"raw_ambient": 3.0, "bus_ambient": None}),
          (90, {"raw_ambient": 5.0, "bus_ambient": 1.0})]
    ps = pair_stats(PR, "ambient", "bus_ambient", 1)
    chk("pairs: only rows with both sides, d = Tuya - bus, p90 and agree", ps[0] == 3 and abs(ps[1] - 0.4) < 1e-9 and abs(ps[3] - 4.0) < 1e-9
        and abs(ps[4] - 2 / 3) < 1e-9 and ps[5] is False and pair_stats(PR[:2], "ambient", "bus_ambient", 1)[5] is True
        and pair_stats([(0, {"raw_ambient": 1.0})], "ambient", "bus_ambient", 1) is None
        and pair_stats([(0, {"raw_ambient": 3.5, "bus_ambient": 2.0})] * 3, "ambient", "bus_ambient", 1)[5] is False)  # constant offset 1.5: p90 passes, median fails
    # window means: a lagged copy of a ramp fails row by row and agrees in the mean; a constant offset fails both; a thin window is skipped
    ramp = [(k * GRID, {"raw_fan_1": float(k % 20) * 3, "bus_fan_1": float((k - 1) % 20) * 3 if k % 20 else 57.0}) for k in range(80)]
    pw = pair_window_stats(ramp, "fan_1", "bus_fan_1", 1)
    chk("pairs window: a lagged copy fails on the grid, agrees on 10-min means", pair_stats(ramp, "fan_1", "bus_fan_1", 1)[5] is False
        and pw[0] == 4 and abs(pw[1]) < 1e-9 and pw[3] is True)
    off = [(k * GRID, {"raw_fan_1": 11.6, "bus_fan_1": 10.0}) for k in range(40)]
    chk("pairs window: a constant offset of 1.6 steps fails on means too, 0.4 passes", pair_window_stats(off, "fan_1", "bus_fan_1", 1)[3] is False
        and pair_window_stats([(k * GRID, {"raw_fan_1": 10.4, "bus_fan_1": 10.0}) for k in range(40)], "fan_1", "bus_fan_1", 1)[3] is True)
    # near rows: a 30 s phase lag on a ramp vanishes when rows within 10 s are paired; a real offset stays; a row with no Tuya row near is skipped
    SN = {"raw_fan_1": [(k * 30.0 + 22, k * 10.0) for k in range(10)], "bus_fan_1": [(k * 30.0 + 18, k * 10.0) for k in range(10)]
          + [(400.0, 7.0)]}
    nr = pair_near_stats(SN, "fan_1", "bus_fan_1", 1, 0, 1000)
    chk("pairs near: rows 4 s apart pair, equal values agree, a bus row with no Tuya row within 10 s is skipped",
        nr[0] == 10 and nr[1] == 0 and nr[3] is True and pair_near_stats(SN, "fan_1", "bus_fan_1", 1, 0, 1000, tol=3) is None)
    SO = {"raw_fan_1": [(k * 30.0, k * 10.0 + 2) for k in range(10)], "bus_fan_1": [(k * 30.0 + 5, k * 10.0) for k in range(10)]}
    chk("pairs near: an offset of 2 steps fails; rows outside [a, z] are not read", pair_near_stats(SO, "fan_1", "bus_fan_1", 1, 0, 1000)[3] is False
        and pair_near_stats(SO, "fan_1", "bus_fan_1", 1, 100, 200)[0] == 3)
    chk("pairs same: a median within one step is the same reading whatever the p90; an offset is not; near rows first, grid when none pair",
        same_reading((40, 0.0, 26.0, False), None, 1) == "yes" and same_reading((40, 2.0, 2.0, False), (9, 0.0, 0, 0, 1, True), 1) == "NO"
        and same_reading(None, (9, -0.5, 0.5, 0.8, 1.0, True), 1) == "yes" and same_reading(None, None, 1) == "-"
        and same_reading((5, 0.15, 0.2, True), None, 0.1) == "NO")
    half = lambda m: [(k * GRID, {"raw_fan_1": 1.0, "bus_fan_1": 1.0 if k < m else None}) for k in range(20)]
    chk("pairs window: a window needs half its rows paired (10 of 20 counts, 9 is skipped)",
        pair_window_stats(half(10), "fan_1", "bus_fan_1", 1)[0] == 1 and pair_window_stats(half(9), "fan_1", "bus_fan_1", 1) is None)
    Sr, _ = parse_states("sensor.heat_pump_ambient|1.0|4\nsensor.heat_pump_ambient_best|1.0|9\n", ["raw_ambient"])
    S2, _ = parse_states("sensor.heat_pump_heat_output|1.0|4\n", ["heat_output", "raw_heat_output"])
    chk("raw_ names read the Tuya entity, never a _best twin; one entity under two names fills both", entity_id("raw_water_outlet") == "sensor.heat_pump_water_outlet"
        and Sr["raw_ambient"] == [(1.0, 4.0)] and S2["heat_output"] == S2["raw_heat_output"] == [(1.0, 4.0)])
    chk("merged names read the *_best twin, others and raw_ the Tuya entity", entity_id("water_outlet") == "sensor.heat_pump_water_outlet_best"
        and entity_id("heat_output") == "sensor.heat_pump_heat_output" and entity_id("raw_water_outlet") == "sensor.heat_pump_water_outlet"
        and entity_id("bus_ambient") == "sensor.hp_rs485_sniffer_bus_ambient")
    chk("a cached pull is reused only when the recorder had passed the window's end", cache_final(f"{LAST}|200.0|0\n", 200)
        and not cache_final(f"{LAST}|199.0|0\n", 200) and not cache_final("sensor.x|300.0|1\n", 200))
    chk("cache key follows the entity ids, so a remapped name misses an old cache file",
        cache_key(0, 1, ["water_outlet"]) != hashlib.sha1("0|1|water_outlet".encode()).hexdigest()[:12]
        and cache_key(0, 1, ["water_outlet"]) != cache_key(0, 1, ["raw_water_outlet"]))
    Su, _ = parse_states(f"{entity_id(BUS_LIVE)}|1.0|24\n{entity_id(BUS_LIVE)}|2.0|unavailable\n{entity_id('ambient')}|2.0|unavailable\n",
                         [BUS_LIVE, "ambient"])
    chk("the replies counter unavailable reads 0 (bus down); other entities skip it", Su[BUS_LIVE] == [(1.0, 24.0), (2.0, 0.0)] and Su["ambient"] == [])
    chk("bus share counts rows at >= 10 replies a minute", bus_share([(0, {BUS_LIVE: 25}), (30, {BUS_LIVE: 9}), (60, {BUS_LIVE: None}), (90, {BUS_LIVE: 10})]) == 0.5
        and bus_share([]) == 0.0)
    chk("p10 nearest rank and empty", p10([5, 1, 3, 2, 4, 6, 7, 8, 9, 10]) == "2.0" and p10([]) == "-")
    Sb, _ = parse_states("sensor.hp_rs485_sniffer_bus_suction_superheat|1.0|1.3\nsensor.hp_rs485_sniffer_bus_suction_superheat|2.0|99\n",
                         ["bus_suction_superheat"])
    chk("bus entity id maps both ways; a bus superheat over 50 is dropped", entity_id("bus_suction_superheat") == "sensor.hp_rs485_sniffer_bus_suction_superheat"
        and entity_id("ambient") == "sensor.heat_pump_ambient_best" and Sb["bus_suction_superheat"] == [(1.0, 1.3)])
    bout = captured(cmd_hydro, Hb, Tt, [], "period").splitlines()
    bh, bb = bout[0].split(), next(l for l in bout if " pinned " in l).split()
    chk("hydro printed row: bSH under its header, the bus columns last", bb[len(bb) - len(bh) + bh.index("bSH")] in ("1.4", "-")
        and bh[-4:] == ["nbus", "bSH", "bSHp10", "bTe"])
    # FROM/TO with seconds; timeline codes map to roles; the grid stops at the last data
    chk("ts accepts seconds", ts("2026-12-10 07:16:45") - ts("2026-12-10 07:16") == 45)
    chk("timeline codes map to roles", timeline_key("A01") == "period" and timeline_key(" r12 ") == "floor" and timeline_key("0x0061") == "global_min"
        and timeline_key("A33") == "limit" and timeline_key("A17") == "opening" and timeline_key("P23") == "p23" and timeline_key("A18") == "a18"
        and timeline_key("A16") == "a16")
    Sd = {"x": [(0, 1.0), (100, 2.0)], "y": [(50, 1.0)], "z": []}
    chk("data_end = the recorder's last row + one grid step, never past the window", data_end(1000, 100) == 100 + GRID and data_end(60, 100) == 60)
    chk("a past window whose last in-window row is early is not cut (the recorder holds later rows)", data_end(1000, 5000) == 1000)
    chk("no recorder answer leaves the window as asked", data_end(1000, None) == 1000)
    chk("grid clipped at data_end has no row past the last data", grid(Sd, 0, data_end(1000, 100))[-1][0] <= 100 + GRID - 1)
    Sf = {"x": [(0, 1.0), (90.5, 2.0)]}
    chk("grid keeps a newest row 0-1 s after a grid point (last 90.5: the 120 row carries it)", grid(Sf, 0, data_end(1000, 90.5))[-1] == (120, {"x": 2.0}))
    hg2 = hydro_groups(H, Tt, [100], "period")
    chk("hydro post-defrost excludes running rows, keeps off", "pinned" not in next(iter(hg2.values())) and len(next(iter(hg2.values()))["off"]["hz"]) == 2)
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
    # the commands added with the ideal cycle: off periods, aux split, hourly statistics, the missing-CoolProp path, the cycle maths
    have, skipped_cycle = hp_cycle.available(), []
    def cchk(name, fn):
        if have:
            chk(name, fn())
        else:
            skipped_cycle.append(name)
    selftest_roomhold(chk)
    selftest_tariff(chk)
    selftest_room_window(chk)
    selftest_bands(chk)
    selftest_offperiods(chk)
    selftest_offdecay(chk)
    selftest_frost(chk)
    selftest_trace(chk)
    selftest_eevfloor(chk)
    selftest_aux_hourly(chk)
    selftest_weather(chk)
    selftest_rows(chk)
    selftest_check(chk)
    selftest_check_parts(chk)
    hp_instruments.selftest(chk, off_periods, runs)
    selftest_instrument_commands(chk)
    selftest_main(chk)
    selftest_alerts(chk)
    selftest_no_coolprop(chk)
    selftest_cycle(chk, cchk)
    note = cycle_cases_verdict(len(skipped_cycle), in_repo_venv())
    if note and note[0]:
        fails.append(note[1])
    print(f"selftest FAILED: {fails}" if fails else "selftest: all passed" + (f" ({note[1]})" if note else ""))
    return not fails


def selftest_bands(chk):
    """run_index, band_clean, band_table, hydro --by opening and --probe, the bands report layout."""
    Tb = {"floor": [(0, 35)], "limit": [(0, 80)], "global_min": [(0, 70)], "opening": [(0, 200)], "period": [(0, 25)], "pump": [(0, "manual 80")], "r08": [(0, 50)]}
    def br(t, hz, eev, probe, coil=-3):
        return (t, {"compressor_frequency": hz, "main_eev": eev, "ambient": probe, "evaporator_coil": coil, "heat_output": 6.0 if hz else 0.0,
                    "electrical_power": 2400 if hz else 20, "water_outlet": 45, "water_inlet": 42, "water_flow": 1.8, "pump_target": 80, "pump_actual": 32,
                    "fan_1": 500, "fan_2": 500, "low_pressure_saturation": -5})
    # run A (0..600): the stop value 350 at the first row, the band's 260 from 60 s; probe 3; boost 50 then the floor
    A = [br(0, 30, 350, 3), br(30, 50, 260, 3), br(60, 50, 260, 3), br(90, 50, 260, 3)] + [br(t, 35, 80, 3) for t in range(120, 600, 30)]
    off1 = [br(t, 0, 350, 3) for t in range(600, 900, 30)]
    # run B (900..1500): opening 200, probe 3, a defrost onset inside (valve 450, coil 16 after -3)
    B = [br(900, 30, 350, 3), br(930, 50, 200, 3), br(960, 50, 200, 3)] + [br(t, 35, 80, 3) for t in range(990, 1200, 30)] + \
        [br(1200, 35, 450, 3, 16), br(1230, 35, 450, 3, 30)] + [br(t, 35, 80, 3) for t in range(1260, 1500, 30)]
    off2 = [br(t, 0, 350, 5) for t in range(1500, 2700, 30)]   # long enough for run C to start after the 20 min post-defrost window
    # run C (2700..3300): opening 260, probe 5, a mid-run rise to 69 Hz before the floor
    C = [br(2700, 30, 350, 5), br(2730, 50, 260, 5), br(2760, 69, 260, 5), br(2790, 50, 260, 5)] + [br(t, 35, 80, 5) for t in range(2820, 3300, 30)]
    R = A + off1 + B + off2 + C + [br(3300, 0, 350, 5), br(3330, 0, 350, 5)]
    on = defrost_onsets(R)
    chk("bands fixture: one defrost onset, inside run B", on == [1200])
    idx = run_index(R, Tb, on)
    chk("run_index: three runs, opening read 60 s in (260, 200, 260), not the stop value", [r["opening"] for r in idx] == [260, 200, 260])
    chk("run_index: probe at the start, peak, point 9", [r["probe"] for r in idx] == [3, 3, 5] and [r["peak"] for r in idx] == [50, 50, 69] and idx[0]["p9"] == 50)
    chk("run_index: the defrost flag marks run B only", [r["defrost"] for r in idx] == [False, True, False])
    chk("band_clean: A clean, B defrost, C rise (69 > 50 + 5); a peak exactly 5 over passes", band_clean(idx[0]) and not band_clean(idx[1]) and not band_clean(idx[2])
        and band_clean(dict(idx[2], peak=55)))
    chk("run_index: no run is flagged cut when the flow never stopped", [r["cut"] for r in idx] == [False, False, False])
    # the same record with the circulation stopped in off2 (flow 0.0 at 1800 s): run C is 'cut', run B (before it) is not, and a clean peak does not save it
    Rc = [(t, dict(r, water_flow=0.0) if t == 1800 else r) for t, r in R]
    idc = run_index(Rc, Tb, on)
    chk("run_index: flow 0 in the off period before run C flags C only", [r["cut"] for r in idc] == [False, False, True])
    chk("band_clean: a cut run is not clean even with a clean peak", not band_clean(dict(idc[2], peak=50)) and band_clean(dict(idc[2], peak=50, cut=False)))
    Rf = [(t, dict(r, water_flow=0.29) if t == 1800 else r) for t, r in R]
    chk("run_after_cut: 0.29 (under the bound) flags, 0.3 (at the bound) does not",
        run_index(Rf, Tb, on)[2]["cut"] and not run_index([(t, dict(r, water_flow=0.3) if t == 1800 else r) for t, r in R], Tb, on)[2]["cut"])
    chk("run_after_cut: a flow 0 row inside the previous run (not in the off period) does not flag the next run",
        not run_index([(t, dict(r, water_flow=0.0) if t == 1020 else r) for t, r in R], Tb, on)[2]["cut"])
    chk("run_after_cut: a stop inside the run itself does not flag the next run's predecessor",
        not run_index([(t, dict(r, water_flow=0.0) if t == 3000 else r) for t, r in R], Tb, on)[2]["cut"])
    chk("run_at: inside a run, at its stop row none, between runs none", run_at(idx, 300) is idx[0] and run_at(idx, 600) is None and run_at(idx, 700) is None)
    recs = [dict(r, of_ideal=v, te=-3.0) for r, v in zip(idx, (0.42, 0.46, 0.40))]
    tab = band_table(recs)
    chk("band_table: only the clean run, keyed (probe, opening)", list(tab) == [(3, 260)] and tab[(3, 260)][0]["of_ideal"] == 0.42)
    chk("band_table: a run missing the probe or the opening is left out", band_table([dict(recs[0], probe=None), dict(recs[0], opening=None)]) == {})
    chk("band_table: the probe is rounded to a degree", list(band_table([dict(recs[0], probe=2.6)])) == [(3, 260)])
    hg = hydro_groups(R, Tb, on, "opening")
    chk("hydro --by opening: groups are the openings and the off rows between runs", sorted(hg) == ["off (between runs)", "open 200", "open 260"])
    chk("hydro --by opening: run A's pinned rows and run C's sit in open 260, run B's in open 200 (post-defrost 20 min excluded)",
        len(hg["open 260"]["pinned"]["hz"]) == 15 + 15 and len(hg["open 200"]["pinned"]["hz"]) == 7)   # the last on row of a run is the stop transient
    hp_ = hydro_groups(R, Tb, on, "opening", (4, 6))
    chk("hydro --probe 4 6: only run C's opening group, no off group", list(hp_) == ["open 260 probe 4..6"] and len(hp_["open 260 probe 4..6"]["pinned"]["hz"]) == 15)
    chk("hydro --probe 2 3: runs A and B, inclusive bounds", sorted(hydro_groups(R, Tb, on, "opening", (2, 3))) == ["open 200 probe 2..3", "open 260 probe 2..3"])
    chk("hydro --by period is unchanged by the opening code", "per 25" in next(iter(hydro_groups(R, Tb, on, "period"))))
    out = captured(cmd_bands, R, Tb, on).splitlines()
    rows_ = [l for l in out if l.startswith("01-01")]
    chk("bands report: one line per run, flags defrost and rise", len(rows_) == 3 and rows_[1].rstrip().endswith("defrost") and rows_[2].rstrip().endswith("rise")
        and not rows_[0].rstrip().endswith(("defrost", "rise")))
    chk("bands report: the table has the clean run at probe 3 under open 260 and the footer counts 1 defrost, 1 rise",
        any(l.startswith("    3 |") and "open" not in l for l in out) and "left out of the table: 1 with a defrost onset inside, 0 after a power cut, 1 with a rise" in out[-1])
    outc = captured(cmd_bands, Rc, Tb, on).splitlines()
    chk("bands report: a cut run prints the flag and the footer counts it, and it leaves the table",
        [l for l in outc if l.startswith("01-01")][2].rstrip().endswith("cut") and "1 after a power cut, 0 with a rise" in outc[-1]
        and not any(l.startswith("    5 |") for l in outc))


def selftest_room_window(chk):
    """room_derived: offset and mean, each None when its input is missing; el_weighted_mean: weights, missing values, no data."""
    tgt, inl, out = "sensor.heat_pump_curve_target", entity_id("water_inlet"), entity_id("water_outlet")
    off, mean = room_derived({tgt: 43.3, inl: 40.3, out: 44.3})
    chk("room offset = target - inlet", abs(off - 3.0) < 1e-9)
    chk("room water mean = (inlet + outlet) / 2", abs(mean - 42.3) < 1e-9)
    chk("room offset None without a target", room_derived({inl: 40.0, out: 44.0})[0] is None)
    chk("room mean None without an outlet, offset still given", room_derived({tgt: 43.0, inl: 40.0}) == (3.0, None))
    chk("room flag OFF at minimum flow 0.0 (DP 1 off)", room_flag(0.0) == "OFF")
    chk("room flag OFF just under the bound", room_flag(ROOM_OFF_FLOW - 0.01) == "OFF")
    chk("room flag empty at the bound", room_flag(ROOM_OFF_FLOW) == "")
    chk("room flag empty at a running hour's minimum", room_flag(1.75) == "")
    chk("room flag empty without the flow statistic", room_flag(None) == "")
    on = [({"electrical_power": 1000, "water_outlet": 40}, {}), ({"electrical_power": 3000, "water_outlet": 48}, {}),
          ({"electrical_power": 2000, "water_outlet": None}, {}), ({"electrical_power": 0, "water_outlet": 99}, {}),
          ({"electrical_power": None, "water_outlet": 99}, {})]
    chk("el-weighted outlet weights by W and skips a missing value, 0 W and a missing W", abs(el_weighted_mean(on, "water_outlet") - 46.0) < 1e-9)
    chk("el-weighted outlet None with no data", el_weighted_mean([({"electrical_power": 500, "water_outlet": None}, {})], "water_outlet") is None)
    chk("el-weighted outlet None on an empty window", el_weighted_mean([], "water_outlet") is None)


def selftest_roomhold(chk):
    room, amb, inl, out = "sensor.wifi_t_h_temperature", entity_id("ambient"), entity_id("water_inlet"), entity_id("water_outlet")
    base = ts("2026-12-18 00:00")
    H = {base + 3600 * i: {room: 24.0 - 0.1 * i, amb: 10.0, inl: 34.0, out: 36.0} for i in range(8)}
    G = hold_groups(H, set(), lambda t: "a" if t < base + 4 * 3600 else "b")
    chk("roomhold: a falling room reads -0.1 K/h, water mean 35, band 9", all(abs(x[1] + 0.1) < 1e-9 and x[3] == 35 for x in G[(9, "a")]))
    chk("roomhold: the hours touching a setting change are left out", [len(G[(9, k)]) for k in "ab"] == [2, 2])
    G = hold_groups(H, set(), lambda t: "a" if t < base + 5.5 * 3600 else "b")   # changes at 05:30, inside the last hour of the 04:00 triple
    chk("roomhold: a change inside the following hour drops the hour", len(G[(9, "a")]) == 3 and (9, "b") not in G)
    chk("roomhold: a stopped-pump hour drops itself and its neighbours", sum(map(len, hold_groups(H, {base + 3 * 3600}, lambda t: "a").values())) == 3)
    chk("roomhold: spans count stretches", spans_of([0, 3600, 7200, 18000]) == 2)
    T = {"p22": [(0, 1.0), (100, 0.0)], "p23": [(0, 38.0)], "p24": [(0, 6.0)], "p05": [(0, 39.0)]}
    chk("roomhold: curve or fixed by P22", (heating_setting(T, 50), heating_setting(T, 150)) == ("curve 38/6", "fixed 39"))
    a = ts("2026-12-21 12:50")   # Monday: 13:00 opens the lower block
    hz = [40] * 10 + [0] * 5 + [40] * 10 + [0] * 5 + [40] * 10 + [0] * 5   # 12:50 running, 12:57:30 start (high), 13:05 start (low)
    rows = [(a + GRID * i, {"compressor_frequency": v}) for i, v in enumerate(hz)]
    chk("tariff starts: by block, the run already going is not a start", tariff_starts(rows) == {"12-21": {"high": 1, "low": 1}})
    T["ha_curve"] = [(200, 1.0), (250, 2.0), (300, 0.0)]
    chk("heating_setting: 'HA curve' only between the ha_curve rows", [heating_setting(T, t) for t in (50, 199, 200, 299, 300)]
        == ["curve 38/6", "fixed 39", "HA curve 1", "HA curve 2", "fixed 39"])


def selftest_tariff(chk):
    # 2026-12-14 is a Monday, 12-12 a Saturday, 12-13 a Sunday (calendar)
    def blk(s):
        return tariff_block(ts(s))
    chk("tariff: Monday 06:59 low, 07:00 high", blk("2026-12-14 06:59") == "low" and blk("2026-12-14 07:00") == "high")
    chk("tariff: Monday 12:59 high, 13:00 low, 15:59 low, 16:00 high",
        blk("2026-12-14 12:59") == "high" and blk("2026-12-14 13:00") == "low" and blk("2026-12-14 15:59") == "low" and blk("2026-12-14 16:00") == "high")
    chk("tariff: Monday 21:59 high, 22:00 low, 23:59 low", blk("2026-12-14 21:59") == "high" and blk("2026-12-14 22:00") == "low" and blk("2026-12-14 23:59") == "low")
    chk("tariff: Saturday follows the weekday clock", blk("2026-12-12 10:00") == "high" and blk("2026-12-12 14:00") == "low")
    chk("tariff: Sunday low all day", blk("2026-12-13 10:00") == "low" and blk("2026-12-13 19:00") == "low")
    # integration: 2000 W from 06:58 to 07:02 Monday = 2 min high + 2 min low = 0.0667 kWh each; a None row is skipped; the last row is not counted
    a = ts("2026-12-14 06:58")
    rows = [(a + 30 * k, {"electrical_power": 2000.0}) for k in range(8)] + [(a + 240, {"electrical_power": None}), (a + 270, {"electrical_power": 9999.0})]
    d = tariff_kwh(rows)
    chk("tariff: kWh split at 07:00, None skipped, last row not integrated",
        list(d) == ["12-14"] and abs(d["12-14"]["low"] - 4 * 2000 * 30 / 3.6e6) < 1e-9 and abs(d["12-14"]["high"] - 4 * 2000 * 30 / 3.6e6) < 1e-9)
    two, one = tariff_cost({"high": 10.0, "low": 10.0})
    card = (REPO / "config/configuration.yaml").read_text()
    chk("tariff: the Home Assistant cost sensor uses the same two prices",
        [re.findall(rf"electricity_by_tariff_{b}'\)\|float\(0\) \* ([\d.]+)", card) for b in ("higher", "lower")]
        == [[str(TARIFF_KM_PER_KWH["high"])], [str(TARIFF_KM_PER_KWH["low"])]])
    chk("tariff: cost arithmetic", abs(two - (2.455 + 1.248)) < 1e-9 and abs(one - 3.944) < 1e-9)
    hot = [(t, {"heat_output": 7.0 if k < 4 else -20.0}) for k, (t, _) in enumerate(rows)]
    dh = tariff_kwh(hot, "heat_output", 1000.0)["12-14"]
    chk("tariff: heat in kW split at 07:00, a defrost's heat negative",
        abs(dh["low"] - 4 * 7000 * 30 / 3.6e6) < 1e-9 and abs(dh["high"] + 5 * 20000 * 30 / 3.6e6) < 1e-9)
    hi, lo, price = tariff_heat_columns({"high": 10.0, "low": 20.0}, {"high": 30.0, "low": 50.0})
    chk("tariff: COP per block and price per kWh of heat", abs(hi - 3.0) < 1e-9 and abs(lo - 2.5) < 1e-9 and abs(price - 100 * 4.951 / 80) < 1e-9)
    chk("tariff: no COP under 0.1 kWh or without heat, no price without heat",
        tariff_heat_columns({"high": 0.09, "low": 1.0}, {"high": 0.3, "low": -0.3}) == (None, None, None)
        and tariff_heat_columns({"high": 0.1, "low": 1.0}, {"high": 0.3, "low": 0.0})[:2] == (0.3 / 0.1, None)
        and tariff_heat_columns({"high": 5.0, "low": 1.0}, {"high": -2.0, "low": 1.0}) == (None, 1.0, None)
        and tariff_heat_columns({"high": 0.0, "low": 1.0}, {"high": 0.0, "low": 0.09})[2] is None)
    # the turn of the year: 2026-12-31 is a Thursday, 2027-01-01 a Friday (2026-01-01 was a Thursday)
    c, out = ts("2026-12-31 23:50"), io.StringIO()
    year = [(c + 30 * k, {"electrical_power": 2000.0, "heat_output": 5.0 if k < 20 else 6.0, "compressor_frequency": 45.0 if 4 <= k < 12 or k >= 24 else 0.0}) for k in range(60)]
    with contextlib.redirect_stdout(out):
        cmd_tariff(year)
        cmd_daily(year, {k: [(0, v)] for k, v in (("floor", 35), ("limit", 80), ("global_min", 70), ("opening", 200), ("period", 25))}, [c + 1200])
    got = [ln.split() for ln in out.getvalue().splitlines() if ln[:3] in ("12-", "01-")]
    total = next(ln.split() for ln in out.getvalue().splitlines() if ln.startswith("total"))
    chk("tariff: weekday right across the turn of the year", [g[:2] for g in got[:2]] == [["12-31", "Thu"], ["01-01", "Fri"]])
    chk("tariff: COP and price columns per day and in total, no COP for an empty block",
        [g[-3:] for g in got[:2]] + [total[-3:]] == [["-", "2.50", "4.99"], ["-", "3.00", "4.16"], ["-", "2.83", "4.41"]])
    chk("daily: a January day finds its own rows and defrost, starts/h over them (first to last row: 570 and 1170 s)",
        [(g[0], g[1], g[2], g[5]) for g in got[2:]] == [("12-31", "1", "6.32", "0"), ("01-01", "1", "3.08", "1")])
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        cmd_tariff([(t, {"electrical_power": 2000.0, "heat_output": 5.0 if t < c + 600 else None, "compressor_frequency": 45.0}) for t, _ in year])
    got = [ln.split()[-3:] for ln in out.getvalue().splitlines() if ln[:3] in ("12-", "01-")]
    chk("tariff: a day without any heat reading prints no COP and no price", got == [["-", "2.50", "4.99"], ["-", "-", "-"]])
    # a day split across midnight lands in two day keys
    b = ts("2026-12-14 23:59")
    d2 = tariff_kwh([(b, {"electrical_power": 1200.0}), (b + 30, {"electrical_power": 1200.0}), (b + 60, {"electrical_power": 1200.0}), (b + 90, {"electrical_power": 0.0})])
    chk("tariff: midnight splits the day keys", sorted(d2) == ["12-14", "12-15"] and abs(d2["12-14"]["low"] - 2 * 1200 * 30 / 3.6e6) < 1e-9 and abs(d2["12-15"]["low"] - 1200 * 30 / 3.6e6) < 1e-9)


def in_repo_venv(prefix=None):
    return pathlib.Path(prefix or sys.prefix).resolve() == (REPO / ".venv").resolve()


def cycle_cases_verdict(n_skipped, venv):
    """None when every cycle case ran. Otherwise (is_failure, text): cycle cases not run are SKIPPED-with-count under another interpreter and a
    failure under the repo's .venv, where CoolProp must import."""
    if not n_skipped:
        return None
    if venv:
        return True, f"{n_skipped} cycle cases not run: CoolProp does not import under {REPO / '.venv'}"
    return False, f"{n_skipped} cycle cases SKIPPED, CoolProp not importable here; run {hp_cycle.VENV_HINT} selftest"


def off_rows(spec):
    """spec = [(hz, valve, probe, power, flow)] one per 30 s -> grid rows."""
    return [(i * GRID, {"compressor_frequency": hz, "main_eev": v, "ambient": pr, "electrical_power": w, "water_flow": fl})
            for i, (hz, v, pr, w, fl) in enumerate(spec)]


def captured(fn, *args):
    """Everything fn prints, for the report-layout checks."""
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        fn(*args)
    return buf.getvalue()


def stub_ssh_db(tmp, sql):
    """A recorder database made from `sql` and an `ssh` that runs its command here: recorder() then runs the real query and shell quoting."""
    db = pathlib.Path(tmp) / "rec.db"
    subprocess.run(["sqlite3", str(db)], input=sql, text=True, check=True)
    ssh = pathlib.Path(tmp) / "ssh"
    ssh.write_text('#!/bin/bash\nexec bash -c "${@: -1}"\n')
    ssh.chmod(0o755)
    return db


def selftest_rows(chk):
    global DB
    import tempfile
    a, b = ts("2026-12-03 00:00"), ts("2026-12-03 01:00")
    meta = ["sensor.a_b", "sensor.aXb", "sensor.a_late", "automation.x_y"]
    #        entity, ts, state, user
    data = [(0, a - 7200, "1", None), (0, a - 60, "2", None), (0, a, "3", "x'01'"), (0, a + 90, "unavailable", None), (0, b, "9", None),
            (1, a + 5, "77", None), (2, b + 5, "5", None), (3, a + 30, "on|y' || char(10) || 'z", None)]
    sql = "create table states_meta(metadata_id integer, entity_id text); create table states(state_id integer, metadata_id integer, state text, last_updated_ts real, context_user_id_bin blob);"
    sql += "".join(f"insert into states_meta values({i}, '{e}');" for i, e in enumerate(meta))
    sql += "".join(f"insert into states values({n}, {m}, '{v}', {t}, {u or 'null'});" for n, (m, t, v, u) in enumerate(data))
    old_db, old_path = DB, os.environ["PATH"]
    with tempfile.TemporaryDirectory() as tmp:
        try:
            DB = str(stub_ssh_db(tmp, sql))
            os.environ["PATH"] = f"{tmp}{os.pathsep}{old_path}"
            span = ["2026-12-03 00:00", "2026-12-03 01:00"]
            out, err = run_main(["rows", "sensor.a_b,automation.%"] + span)
            lines = out.splitlines()
            chk("rows: the value in force, then [FROM, TO) in time order, user marked, a text state with | and a line break on one line", err is None and lines[1:5] == [
                "2026-12-02 23:59:00 | sensor.a_b | 2 | - (in force at FROM)", "2026-12-03 00:00:00 | sensor.a_b | 3 | user",
                "2026-12-03 00:00:30 | automation.x_y | on|y z | -", "2026-12-03 00:01:30 | sensor.a_b | unavailable | -"] and lines[5].startswith("# 4 rows, 2 entities"))
            out, err = run_main(["rows", "sensor.a_%"] + span)
            chk("rows: _ is literal in a wildcard, an entity without a row before TO is named", err is None and "sensor.aXb" not in out
                and "# no row before TO: sensor.a_late" in out and "3 rows, 2 entities" in out)
            out, err = run_main(["rows", "sensor.a_b,sensor.a_c,light.%"] + span)
            chk("rows: every entity that does not exist is named, nothing else printed", out == "" and err == "ERROR: no such entity in the recorder: sensor.a_c, light.%")
            out = captured(cmd_rows, ["sensor.a%"], a, b, True, a + 3690)
            chk("rows --last: the newest row before TO per entity, aged at TO when now is later", [l for l in out.splitlines() if l.startswith("2026")] == [
                "2026-12-03 00:00:05 | sensor.aXb | 77 | - | age 0 h 59 min 55 s", "2026-12-03 00:01:30 | sensor.a_b | unavailable | - | age 0 h 58 min 30 s"])
            out = captured(cmd_rows, ["sensor.a_b"], a + 600, b, True, a + 700)
            chk("rows --last: aged at now before TO, and marked when it is older than FROM", "unavailable | - (in force at FROM) | age 0 h 10 min 10 s" in out)
            out, err = run_main(["rows", "sensor.a_b"] + span + ["--last"])
            chk("rows: --last through main", err is None and out.count("| age ") == 1)
        finally:
            DB, os.environ["PATH"] = old_db, old_path
    bad = ['sensor.a"', "sensor.$x", "sensor.`x`", "sensor.a;", "sensor. a", "sensor.A", "sensor.a,", "sensor.a\n", "sensor.a'"]
    refused = []
    for x in bad:
        try:
            row_patterns(x)
        except SystemExit:
            refused.append(x)
    chk("rows: every character outside a-z 0-9 _ . % is refused", refused == bad and row_patterns("sensor.a_1,automation.%") == ["sensor.a_1", "automation.%"])
    chk("rows: a missing argument and a reversed window exit before any pull", run_main(["rows", "sensor.a_b", "2026-12-03 00:00"])[1].startswith("need ENTITY")
        and "TO must be after FROM" in run_main(["rows", "sensor.a_b", "2026-12-03 01:00", "2026-12-03 00:00"])[1])


def check_sql(periods, stats=()):
    """Recorder tables for `check`: periods = [(a, hours, v)], v(seconds) -> {entity name: value or None}; a row only where the value changes,
    electrical_power and suction_gas every 30 s (so the data reaches the end). stats = [(start_ts, room mean)]."""
    names = list(dict.fromkeys(CHECK_ENTITIES + ENTITIES + CYCLE_ENTITIES))  # `window` reads the same database
    sql = ["create table states_meta(metadata_id integer, entity_id text); create table states(state_id integer primary key, metadata_id integer,",
           "state text, last_updated_ts real, context_user_id_bin blob); create index i on states(metadata_id, last_updated_ts);",
           "create table statistics_meta(id integer, statistic_id text); create table statistics(metadata_id integer, start_ts real, mean real);",
           f"insert into statistics_meta values(1, '{CHECK_ROOM}'); begin;"]
    sql += [f"insert into states_meta values({i}, '{entity_id(e)}');" for i, e in enumerate(names)]
    for a, hours, v in sorted(periods, key=lambda p: p[0]):
        last = {}
        for s in range(0, int(hours * 3600), GRID):
            for i, e in enumerate(names):
                x = v(s).get(e)
                if x is not None and (x != last.get(e) or e in ("electrical_power", "suction_gas")):
                    last[e] = x
                    sql.append(f"insert into states(metadata_id, state, last_updated_ts) values({i}, '{x}', {a + s});")
    sql += [f"insert into statistics values(1, {t}, {m});" for t, m in stats]
    return "\n".join(sql + ["commit;"])


def check_v(runs_, **over):
    """v(seconds) for check_sql: the compressor runs in runs_ [(start, stop)], 2 min of boost then the floor at the valve's limit; over =
    {entity: [(from, to, value)]} on top."""
    def v(s):
        run = next((r for r in runs_ if r[0] <= s < r[1]), None)
        boost = run is not None and s - run[0] < 120
        d = {e: 5 for e in CHECK_ENTITIES + ENTITIES + CYCLE_ENTITIES}
        d.update({"fault_code": 0, "fault_bitmap": 0, BUS_LIVE: 20, "ambient": 1, "water_flow": 1.8, "discharge_minus_outlet": 10, "evaporator_coil": -4,
                  "compressor_frequency": 0 if run is None else 65 if boost else 35, "main_eev": 350 if run is None else 200 if boost else 80,
                  "suction_superheat": 5 if run is None or boost else 2, "discharge_gas": 60 if boost else 55, "water_outlet": 45 if boost else 44,
                  "water_inlet": 40, "low_pressure_saturation": -6 if boost else -5, "electrical_power": 25 if run is None else 2000,
                  "heat_output": 0 if run is None else 6})
        for e, spans in over.items():
            for x, y, value in spans:
                if x <= s < y:
                    d[e] = value
        return d
    return v


def check_parse(out):
    """{label: [column, ...]} of the rows `check` prints as 'label | column | column'."""
    return {c[0]: c[1:] for c in ([x.strip() for x in line.split(" | ")] for line in out.splitlines()) if len(c) > 1}


def check_run(sql, argv):
    """main() `check` against a real sqlite recorder built from sql; (stdout, exit message)."""
    global DB, CACHE
    import tempfile
    old_db, old_cache, old_path = DB, CACHE, os.environ["PATH"]
    with tempfile.TemporaryDirectory() as tmp:
        try:
            DB, CACHE = str(stub_ssh_db(tmp, sql)), pathlib.Path(tmp) / "cache"
            os.environ["PATH"] = f"{tmp}{os.pathsep}{old_path}"
            return run_main(["check"] + argv)
        finally:
            DB, CACHE, os.environ["PATH"] = old_db, old_cache, old_path


CHECK_QUIET_RUNS = [(0, 600), (900, 1200), (2400, 4800), (5100, 6900), (13800, 14400)]


def selftest_check(chk):
    """`check` end to end, one run per outcome: nothing crossed (two periods), every limit crossed, and parts that cannot be read."""
    a, ref = ts("2026-12-28 00:00"), ts("2026-12-24 00:00")
    argv = ["2026-12-28 00:00", "2026-12-28 04:00", "2026-12-24 00:00", "2026-12-24 04:00"]
    defrost = {"main_eev": [(4200, 4320, 480)], "evaporator_coil": [(4200, 4320, 20)]}
    stats = [(t + 3600 * i, m) for t in (a, ref) for i, m in enumerate((24, 23.5, 23, 24.5))]
    sql = check_sql([(a, 4, check_v(CHECK_QUIET_RUNS, **defrost)),
                     (ref, 4, check_v(CHECK_QUIET_RUNS[:2], suction_superheat=[(0, 14400, 1.5)]))], stats)
    out, err = check_run(sql, argv)
    c = check_parse(out)
    got = lambda label, col=0: c.get(label, ["missing", "missing"])[col]
    chk("check: runs, true starts only, run and off minutes, short ones", err is None and got("starts") == "4 (+1 going at FROM)"
        and got("starts per hour") == "1.00" and got("run min: min / med / max") == "5 / 30 / 40" and got("off min: min / med / max") == "5 / 12.5 / 115"
        and got("runs under 10 min") == "1" and got("off under 10 min, not after a defrost") == "1" and got("most starts in 60 min") == "2")
    chk("check: faults, alerts, defrost, valve at its limit", got("fault readings not 0") == "0" and got("alert fires: wet suction") == "0"
        and got("alert fires: discharge collapse") == "0" and got("alert fires: open valve") == "0" and got("defrosts: count, cost") == "1, 0.13 kWh el (4.2 %)"
        and got("valve at its limit: spans, min") == "5, 71.0" and got("valve limit: lowest superheat K") == "2.0" and got("valve limit: lowest discharge - outlet K") == "10.0")
    el, heat = (float(x) for x in got("electricity / heat kWh").split(" / "))
    chk("check: tariff and room", got("lower tariff share") == "100%" and abs(float(got("feninga per kWh heat")) - 12.48 * el / heat) < 0.02 and got("room C: mean / lowest hour (hours)") == "23.8 / 23.0 (4 of 4)")
    phases = {(x[0], x[1].split()[0]): x[1:] for x in ([y.strip() for y in line.split(" | ")] for line in out.splitlines())
              if len(x) == 2 and x[0] in CHECK_PHASES}
    chk("check: phase medians of each period, a phase without rows shows none", phases.get(("boost", "first"), [""])[0].split()[1:] == ["16", "5.0", "60.0", "45.0", "-6.0", "1.80"]
        and phases.get(("pinned", "ref"), [""])[0].split()[2] == "1.5" and phases.get(("descent", "first"), [""])[0].split()[1:3] == ["0", "-"])
    chk("check: the reference column is its own period", got("starts", 1) == "1 (+1 going at FROM)" and got("valve limit: lowest superheat K", 1) == "1.5"
        and got("defrosts: count, cost", 1).startswith("0, "))
    window, _ = check_window_text(sql, argv[:2])
    chk("check: electricity, heat and the rest are `window`'s own figures", [got("electricity / heat kWh"), got("COP / outlet C"), got("probe mean C")] == window)
    chk("check: nothing crossed says so with the number checked", out.splitlines()[-1] == "no limit crossed (5 of 5 limits checked, first column)")

    starts = [(600 + 480 * i, 900 + 480 * i) for i in range(7)]
    bad = check_v(starts + [(5000, 14400)], fault_bitmap=[(5000, 5090, 4)], suction_superheat=[(5200, 5500, 0.5), (7000, 8200, 5)],
                  compressor_frequency=[(7000, 8200, 50)], main_eev=[(7000, 8200, 200)], discharge_minus_outlet=[(9000, 9300, 2)])
    out, err = check_run(check_sql([(a, 4, bad)], stats), argv[:2])
    chk("check: every limit crossed is named, nothing else", err is None and out.splitlines()[-1] == "crossed: fault readings not 0: 1; wet suction fires: 1; "
        "discharge collapse fires: 1; open valve fires: 1; 7 starts in 60 min (over 6) (5 of 5 limits checked, first column)")

    gone = check_v(CHECK_QUIET_RUNS, compressor_frequency=[(3000, 3600, "unavailable")])
    absent = ("fault_code", "fault_bitmap", "discharge_gas", "water_outlet", "ambient")
    partial = lambda s: {k: v for k, v in gone(s).items() if k not in absent}
    out, err = check_run(check_sql([(a, 4, partial)]), [argv[0], "2026-12-28 05:00"] + argv[2:])
    c = check_parse(out)
    last = out.splitlines()[-1]
    chk("check: an entity or a period without data prints no data, never 0", err is None and got("fault readings not 0") == "no data"
        and got("room C: mean / lowest hour (hours)") == "no data" and all(x[1] == "no data" for k, x in c.items() if len(x) == 2 and k != "figure")
        and got("starts") != "no data")
    boost = next(x for x in out.splitlines() if x.startswith("boost      | first")).split("|")[1].split()
    chk("check: a column or cell whose entity was never read says no data and the entity is named", boost[1:] == ["20", "5.0", "no", "data", "no", "data", "-6.0", "1.80"]
        and got("COP / outlet C").endswith("/ no data") and got("probe mean C") == "no data" and got("ideal COP / of ideal") == "no data"
        and "discharge_gas 240.0 min" in last)
    chk("check: the last line says what was not checked and not read, and never 'no limit crossed'", "no limit crossed" not in last
        and last.startswith("no crossing in what was read (4 of 5 limits checked, first column)") and "not checked: fault readings" in last
        and "compressor_frequency 10.0 min" in last and "ref: no data" in last and "first: no data: faults, room" in last
        and "first: data ends 12-28 03:59" in last)

    # a fault standing since before FROM with the other fault entity never recorded; data ending 60 s into a wet suction condition
    blip = check_v(CHECK_QUIET_RUNS, suction_superheat=[(14340, 14400, 0.5)])
    standing = lambda s: {k: v for k, v in blip(s).items() if k not in ("fault_code", "fault_bitmap", BUS_LIVE)}
    out, err = check_run(check_sql([(a - 1800, 0.5, lambda s: {"fault_code": 7}), (a, 4, standing)]), [argv[0], "2026-12-28 05:00"])
    c = check_parse(out)
    chk("check: a fault in force at FROM counts, though the bitmap was never read; no bus counter is no data", err is None
        and got("fault readings not 0") == "1 (values [7.0])" and out.splitlines()[-1].startswith("crossed: fault readings not 0: 1") and got("bus share") == "no data")
    chk("check: a condition true at the last row is not carried on to TO", got("alert fires: wet suction") == "0")

    # nothing to judge from: no compressor or power reading in the period, and a fault entity that turned unavailable before FROM
    silent_from_before = lambda s: {"fault_bitmap": 0 if s < 900 else "unavailable"}
    blind = lambda s: {k: v for k, v in check_v([])(s).items() if k not in ("compressor_frequency", "electrical_power", "fault_bitmap")}
    out, err = check_run(check_sql([(a - 1800, 0.5, silent_from_before), (a, 4, blind)]), argv[:2])
    c = check_parse(out)
    chk("check: without its entities a part says no data, not 0 runs, 0 spans or 0 kWh", err is None and all(got(x) == "no data" for x in (
        "starts", "most starts in 60 min", "defrosts: count, cost", "valve at its limit: spans, min", "electricity / heat kWh", "lower tariff share",
        "alert fires: wet suction", "alert fires: discharge collapse", "alert fires: open valve", "fault readings not 0")))
    chk("check: an entity unavailable since before FROM is not carried as read", out.splitlines()[-1].startswith("nothing could be checked (0 of 5"))


def check_window_text(sql, argv):
    """The three figures `window` prints for the same data, in `check`'s cell form."""
    global DB, CACHE
    import tempfile
    old_db, old_cache, old_path = DB, CACHE, os.environ["PATH"]
    with tempfile.TemporaryDirectory() as tmp:
        try:
            DB, CACHE = str(stub_ssh_db(tmp, sql)), pathlib.Path(tmp) / "cache"
            os.environ["PATH"] = f"{tmp}{os.pathsep}{old_path}"
            out, err = run_main(["window"] + argv)
        finally:
            DB, CACHE, os.environ["PATH"] = old_db, old_cache, old_path
    row = next(x for x in out.splitlines() if x.count("|") == 4 and not x.startswith("window")).split("|")
    el, heat = row[1].split()[:2]
    cop = re.search(r"# COP all (\S+?),", out).group(1)
    probe = re.search(r"probe mean (\S+) C", out).group(1)
    return [f"{el} / {heat}", f"{cop} / {row[2].split()[-1]}", probe], err


def selftest_check_parts(chk):
    """The pure parts of `check`, with the boundaries of each limit."""
    chk("most starts in 60 min: an hour is half open", most_starts([0, 3600]) == 1 and most_starts([0, 3599]) == 2 and most_starts([]) == 0
        and most_starts([0, 1000, 3599, 4600, 9000]) == 3)
    rows_ = [(0, 1), (100, 2), (400, 3)]
    chk("unread seconds: from an unavailable row to the next value", unread_seconds(rows_, [150, 160], 0, 1000) == 250
        and unread_seconds(rows_, [500], 0, 1000) == 500 and unread_seconds(rows_, [50], 200, 1000) == 0)
    chk("unread seconds: unavailable before FROM counts from FROM; no value at all, or none yet, is unread",
        unread_seconds(rows_, [150], 200, 1000) == 200 and unread_seconds([], [], 0, 1000) == 1000 and unread_seconds([(300, 1)], [], 0, 1000) == 300)
    chk("longest silence: over all entities, edges included, rows before FROM not counted", silent_seconds({"x": [(-50, 1), (100, 1)], "y": [(800, 1)]}, 0, 900) == 700
        and silent_seconds({"x": [(100, 1)]}, 0, 900) == 800)
    chk("cache key: the extra selects are part of it, none leaves the old key", cache_key(1, 2, ["x"], "y") != cache_key(1, 2, ["x"])
        and cache_key(1, 2, ["x"], "") == cache_key(1, 2, ["x"]))
    chk("check replays the three rules Home Assistant runs, no variant or retired form", [r[0] for _, r in DEPLOYED_ALERTS] == [
        "wet suction: superheat below 1 K, 2 min", "discharge collapse: discharge - outlet below 3 K, run age >= 15 min, held 3 min",
        "open valve: 38-68 Hz, valve > 120, superheat >= 4 K, run age >= 15 min, held 15 min"])
    quiet = {"faults": [], "alerts": {"wet suction": 0, "discharge collapse": 0, "open valve": 0}, "runs": {"most": 6}}
    chk("limits: 6 starts cross nothing", check_limits(quiet) == ([], []))
    chk("limits: 7 starts cross", len(check_limits(dict(quiet, runs={"most": 7}))[0]) == 1)
    chk("limits: a part not read is not checked", len(check_limits({"faults": None, "alerts": {}, "runs": None})[1]) == 5)
    lost = lambda **over: check_limits(dict(quiet, unread={"compressor_frequency": 601}) | over)
    chk("limits: more than 10 min of an input lost is not checked, 10 min is, and a crossing found stands", lost() == ([], [
        "wet suction alert", "discharge collapse alert", "open valve alert", "starts in 60 min"]) and lost(unread={"compressor_frequency": 600}) == ([], [])
        and lost(alerts=dict(quiet["alerts"], **{"open valve": 2})) == (["open valve fires: 2"],
        ["wet suction alert", "discharge collapse alert", "starts in 60 min"]))
    chk("limits: with none checked the line says nothing could be checked", check_last_line([{"faults": None, "alerts": {},
        "runs": None, "nodata": ["all"], "unread": {}, "silent": 0}]).startswith("nothing could be checked (0 of 5"))
    chk("last line: one limit not checked is never 'no limit crossed', however short the gap", check_last_line([dict(quiet, faults=None, nodata=[],
        unread={}, silent=0)]).startswith("no crossing in what was read (4 of 5"))
    said = lambda **over: check_last_line([dict(quiet, nodata=[], unread={}, silent=0, b=ts("2026-12-03 01:00")) | over])
    chk("last line: a restart's blip is named and still no limit crossed; more than 10 min of a limit's input is only 'what was read'",
        said(unread={"fault_code": 36}).startswith("no limit crossed (5 of 5") and "fault_code 0.6 min" in said(unread={"fault_code": 36})
        and said(unread={"fault_code": 601}).startswith("no crossing in what was read") and said(unread={"water_flow": 5000}).startswith("no limit crossed")
        and said(silent=601).startswith("no crossing in what was read") and said(short=ts("2026-12-03 00:00")).startswith("no crossing in what was read")
        and said(short=ts("2026-12-03 00:55")).startswith("no limit crossed"))
    chk("last line: a silent recorder and data ending early are named", "recorder silent 35.0 min" in check_last_line([dict(quiet, nodata=[], unread={}, silent=2100)])
        and "data ends" in check_last_line([dict(quiet, nodata=[], unread={}, silent=0, short=ts("2026-12-03 00:00"), b=ts("2026-12-03 01:00"))]))


def selftest_weather(chk):
    """weather_hourly: hourly bucketing, the modal condition, a null attribute skipped, a malformed line skipped, no carry into an empty hour."""
    h0 = 1765238400.0   # 2026-12-09 00:00 UTC, on the hour
    text = (f"{h0 + 10}|cloudy|1.0|80|-2.0|5.0\n{h0 + 1800}|cloudy|2.0|null|-1.0|7.0\n{h0 + 3599}|rainy|3.0|90||6.0\n"
            f"broken line\n{h0 + 7200}|sunny|8.0|50|-1.5|3.0\n")
    H = weather_hourly(text)
    chk("weather: three rows land in hour 0, one in hour 2, nothing in hour 1 (no carry), the malformed line is dropped",
        sorted(H) == [h0, h0 + 7200] and H[h0]["n"] == 3 and H[h0 + 7200]["n"] == 1)
    chk("weather: hour means skip a null and an empty attribute (RH mean of 80 and 90, dew point of -2 and -1)",
        abs(H[h0]["humidity"] - 85) < 1e-9 and abs(H[h0]["dew_point"] + 1.5) < 1e-9 and abs(H[h0]["temperature"] - 2.0) < 1e-9)
    chk("weather: the condition is the modal state of the hour", H[h0]["state"] == "cloudy" and H[h0 + 7200]["state"] == "sunny")
    chk("weather: an attribute with no value in the hour reads None, not 0", weather_hourly(f"{h0}|cloudy|1.0|||\n")[h0]["humidity"] is None)


def selftest_offdecay(chk):
    def period(park, probe, n):  # 1 min homing sweep at 500, then the park; Te climbs 1 K a row from 0
        return [{"compressor_frequency": 0, "main_eev": 500 if i < 2 else park, "ambient": probe, "low_pressure_saturation": i, "evaporator_coil": 2,
                 "cooling_coil_condenser_liquid": 40 - i, "water_outlet": 45} for i in range(n)]
    on = [{"compressor_frequency": 35, "main_eev": 100, "ambient": 6, "low_pressure_saturation": -2}] * 2
    seq = on + period(350, 6, 14) + on + period(80, 6, 14) + on + period(80, 6, 8) + on + period(80, 0, 14) + on
    rows = [(i * GRID, r) for i, r in enumerate(seq)]
    D = off_decay(rows, (4, 9))
    chk("offdecay: one period per park, the 4 min period and the cold one left out", {k: len(v) for k, v in D.items()} == {350: 1, 80: 1})
    chk("offdecay: values are read at the minute after the stop", D[80][0][3]["te"] == 6 and D[80][0][5]["liq"] == 30)
    chk("offdecay: a minute past the period's end is absent", 10 not in D[80][0])
    chk("offdecay: without --probe the cold period counts", len(off_decay(rows)[80]) == 2)
    chk("offdecay report: a row per park and minute", "350     3    1    6.0    0.0    4.0    2.0" in captured(cmd_offdecay, rows, (4, 9)))
    cold = [dict(r, evaporator_coil=c) for r, c in zip(period(80, 1, 14), [-3, 0, 0, 0] + [0.5] * 10)]
    froze = [dict(r, evaporator_coil=0) for r in period(350, 1, 14)]
    seq2 = on * 2 + cold + on + froze + on + period(80, 6, 14) + on
    rows2 = [(i * GRID, r) for i, r in enumerate(seq2)]
    H = coil_thaw(rows2, (-5, 2))
    chk("coil thaw: minutes to the first reading above 0.25 C, None when it never came, the mild stop left out", [(h["park"], h["thaw"]) for h in H] == [(80, 2.0), (350, None)])
    chk("coil thaw: the run before the stop is the one that ended there", [h["ran"] for h in H] == [2.0, 1.0])
    txt = captured(cmd_coil_thaw, rows2, (-5, 2))
    chk("coil thaw report: never is counted per park", "# park 350: 1 stops, thaw med - min, never 1" in txt and "# park 80: 1 stops, thaw med 2.0 min, never 0" in txt)


def selftest_frost(chk):
    chk("air carnot: 0 C air against 48 + 2 C water", abs(air_carnot(0, 48) - 323.15 / 50) < 1e-9 and air_carnot(60, 40) is None)
    on = lambda n, **k: [dict({"compressor_frequency": 40, "main_eev": 100, "ambient": 0, "low_pressure_saturation": -4, "evaporator_coil": -3, "water_outlet": 48,
                               "electrical_power": 2000, "heat_output": 6}, **k)] * n
    off = lambda n, z: [{"compressor_frequency": 0, "main_eev": 350, "ambient": 0, "evaporator_coil": 0 if i < z else 1, "electrical_power": 100, "heat_output": 0} for i in range(n)]
    seq = off(2, 0) + on(20) + off(14, 4) + on(16) + on(14, heat_output=5) + off(14, 12) + on(18) + on(6, main_eev=450, heat_output=-20) + on(4) + off(14, 14) + on(40) + off(2, 0)
    rows = [(i * GRID, r) for i, r in enumerate(seq)]
    ons = defrost_onsets(rows)
    F = frost_runs(rows, ons)
    chk("frost: one record per run that follows an off period, with that period's thaw", [f["thaw"] for f in F] == [2.0, 6.0, None])
    chk("frost: 8-15 min heat is a mean of the rows in the bin", F[0]["age"][(8, 15)]["n"] == 14 and abs(F[0]["age"][(8, 15)]["heat"] - 5) < 1e-9)
    chk("frost: of air = COP over the air-to-water Carnot figure", abs(F[0]["age"][(8, 15)]["air"] - 2.5 / (323.15 / 50)) < 1e-9)
    chk("frost: the defrost run is flagged and its rows from the onset on are out", [f["defrost"] for f in F] == [False, True, False] and F[1]["age"][(8, 15)]["n"] == 2
        and F[1]["age"][(8, 15)]["heat"] == 6)
    chk("frost: runs are numbered from the last defrost", [f["nth"] for f in F] == [None, None, 1])
    mk = lambda air, d=False, el=1.0: {"start": 0, "el": el, "defrost": d, "age": {(8, 15): {"air": air}}}
    C = frost_chains([mk(0.4), mk(0.4), mk(0.3, True, 2.0), mk(0.4), mk(0.4)])
    chk("frost chain: ends at the defrost run, excess is el x the shortfall, a chain of two is left out",
        len(C) == 1 and C[0]["closed"] and C[0]["n"] == 3 and abs(C[0]["excess"] - 0.5) < 1e-9 and C[0]["last"] == 0.3)
    chk("frost: a run's electricity is its own", abs(F[0]["el"] - 2.0 * 30 * GRID / 3600) < 0.02)
    txt = captured(cmd_frost, rows, ons)
    chk("frost report: never counts as more frost", "# thaw <= 4 min, age 8-15: 1 runs" in txt and "# thaw >  4 min, age 8-15: 2 runs" in txt)


def selftest_offperiods(chk):
    # off periods: off, run 1 (with a defrost: valve 450, compressor on), gap A (heater, probe -5, opens with a shutdown stroke), run 2,
    # gap B (no heater, probe 5), run 3, gap C (circulation stopped), run 4, trailing off
    run = lambda n, v=100: [(35, v, -5, 2500, 1.8)] * n
    spec = ([(0, 80, -5, 30, 1.8)] * 3 + run(2) + [(35, 450, -5, 2500, 1.8)] * 2 + run(2)
            + [(0, 550, -5, 108, 1.8)] + [(0, 350, -5, 108, 1.8)] * 3 + run(2)
            + [(0, 350, 5, 23, 1.84)] * 4 + run(2)
            + [(0, 350, -6, 0, 0.0)] * 4 + run(2) + [(0, 350, -5, 108, 1.8)] * 3)
    rows = off_rows(spec)
    P = off_periods(rows)
    chk("off periods: only gaps between runs (leading and trailing off, and the defrost, are not gaps)", len(P) == 3)
    chk("off period minutes and start", P[0]["minutes"] == 2.0 and P[0]["start"] == 9 * GRID and P[1]["minutes"] == 2.0 and P[2]["minutes"] == 2.0)
    chk("shutdown stroke stays in its gap", P[0]["n"] == 4 and P[0]["power"] == [108] * 4)
    chk("heater share: gap A on, gap B off", heater_share(P[0]["power"]) == 1.0 and heater_share(P[1]["power"]) == 0.0 and heater_share([]) is None)
    chk("heater threshold is >= 60 W", heater_share([OFF_HEATER_W, OFF_HEATER_W - 1]) == 0.5)
    chk("off period medians", st.median(P[0]["probe"]) == -5 and st.median(P[1]["flow"]) == 1.84)
    B, stopped = off_buckets(P)
    chk("buckets split by median probe", [len(g) for _, g in B] == [1, 1] and B[0][1][0]["start"] == P[0]["start"])
    chk("a period with the circulation pump stopped is left out of the buckets", [p["start"] for p in stopped] == [P[2]["start"]])
    edge = [{"probe": [OFF_PROBE_C], "flow": [1.8]}, {"probe": [OFF_PROBE_C + 0.5], "flow": [1.8]}, {"probe": [], "flow": [1.8]}, {"probe": [1], "flow": []}]
    B2, st2 = off_buckets(edge)
    chk("probe exactly +2 is in the low bucket, no probe in neither, no flow reading is not 'stopped'",
        [len(g) for _, g in B2] == [2, 1] and not st2)
    out = captured(cmd_offperiods, rows)
    chk("offperiods report: one line per gap, both buckets, the stopped period named",
        sum(1 for ln in out.splitlines() if ln.startswith("01-01")) == 3 and "probe <= +2 C: 1 periods" in out and "probe >  +2 C: 1 periods" in out
        and "1 period(s) with flow median < 0.1" in out)
    # thermosiphoning deltas across off periods: coil_dt, te_dt, out_dt, c_pr_end
    rows_th = [(t, dict(r, evaporator_coil=(0.5 if t == 9 * GRID else (2.5 if t == 12 * GRID else 1.5)),
                        low_pressure_saturation=(4.0 if t in range(9 * GRID, 13 * GRID) else 15.0),
                        water_outlet=(44.0 if t == 9 * GRID else (39.0 if t == 12 * GRID else 41.0))))
               for t, r in rows]
    P_th = off_periods(rows_th)
    chk("offperiods thermosiphoning deltas: coil +2.0 K, Te 0.0 K, out -5.0 K, c-pr end +7.5 K on cold gap A",
        P_th[0]["coil_dt"] == 2.0 and P_th[0]["te_dt"] == 0.0 and P_th[0]["out_dt"] == -5.0 and P_th[0]["c_pr_end"] == 7.5)
    out_th = captured(cmd_offperiods, rows_th)
    chk("offperiods bucket line prints coil dT / Te dT / c-pr end / out dT medians",
        "coil dT med +2.0, Te dT med +0.0, c-pr end med +7.5, out dT med -5.0" in out_th)


def selftest_trace(chk):
    """trace_events and cmd_trace: ungridded state changes, SKEW when Hz and SH update >5..30 s apart, DERIV_MISMATCH when SH != Tgas - Te."""
    a, b = 1000.0, 1100.0
    S = {k: [] for _, k in TRACE_KEYS}
    S["compressor_frequency"] = [(900.0, 31.0), (1049.0, 0.0)]
    S["main_eev"] = [(900.0, 80.0), (1055.0, 350.0)]
    S["suction_superheat"] = [(900.0, 2.0), (1044.0, -0.8)]
    S["suction_gas"] = [(900.0, 3.0), (1044.0, 0.5)]
    S["low_pressure_saturation"] = [(900.0, 1.0), (1044.0, 1.3)]
    S["water_inlet"] = [(900.0, 42.0), (1020.0, 42.5)]
    S["cooling_coil_condenser_liquid"] = [(900.0, 38.0), (1020.0, 37.5)]
    evs = trace_events(S, a, b)
    chk("trace: 4 timestamps in [1000, 1100), pre-window values carried",
        [e["t"] for e in evs] == [1020.0, 1044.0, 1049.0, 1055.0] and evs[0]["vals"]["hz"] == 31.0 and abs(evs[0]["ret_liq"] - 5.0) < 1e-9)
    chk("trace: 1044 carries no SKEW against 900 (>30 s), 1049 (Hz=0, 5 s after SH=1044) carries no SKEW (5 s <= TRACE_SKEW_S)",
        evs[1]["flags"] == [] and evs[2]["flags"] == [])
    # Now shift Hz stop to 1051 (7 s after SH=1044) and keep Tgas - Te = +0.5 while SH = -0.8 (mismatch -1.3 K)
    S2 = dict(S, compressor_frequency=[(900.0, 31.0), (1037.0, 31.0), (1051.0, 0.0)], suction_gas=[(900.0, 3.0), (1044.0, 1.8)])
    evs2 = trace_events(S2, a, b)
    ev1044 = next(e for e in evs2 if e["t"] == 1044.0)
    chk("trace: 1044 flags SKEW(7s) against 1037 and DERIV_MISMATCH(-1.3K) when SH=-0.8 vs Tgas-Te=+0.5",
        "SKEW(7s)" in ev1044["flags"] and "DERIV_MISMATCH(-1.3K)" in ev1044["flags"])
    tout = captured(cmd_trace, S2, a, b)
    chk("trace report prints header, event rows, and flag explanation",
        "ret-liq" in tout and "SKEW(7s)" in tout and "DERIV_MISMATCH(-1.3K)" in tout)
    # raw --detail prints bus-precision ret-liq when BUS_LIVE >= 10
    R_det = [(0, {"compressor_frequency": 45, "main_eev": 180, "suction_superheat": 3.5, "evaporator_coil": -2.5,
                  "ambient": 1.0, "heat_output": 8.0, "electrical_power": 2500, "discharge_minus_outlet": 5.5,
                  "water_inlet": 40.5, "curve_target": 46, "water_outlet": 44.5, "low_pressure_saturation": -6.0,
                  "suction_gas": -2.5, "cooling_coil_condenser_liquid": 37.5, "discharge_gas": 50.0, BUS_LIVE: 25}),
             (30, {"compressor_frequency": 45, "main_eev": 180})]
    dout = captured(cmd_raw, R_det, {"floor": [(0, 35)], "limit": [(0, 80)], "global_min": [(0, 70)], "opening": [(0, 200)], "period": [(0, 25)], "r08": [(0, 45)]}, [], True)
    chk("raw --detail prints out, Te, liq, dis, ret-liq at 0.1 K on bus-live rows", "ret-liq" in dout and "  3.0 " in dout and " 44.5 " in dout)


def selftest_eevfloor(chk):
    """eevfloor_audit and cmd_eevfloor: pinned spans (EEV <= 82), SH/DmO start->end trends, defrost outcome, pre-defrost 5 min."""
    Te = {"floor": [(0, 35)], "limit": [(0, 80)], "global_min": [(0, 70)], "opening": [(0, 200)], "period": [(0, 25)], "r08": [(0, 45)]}
    row = lambda hz, eev, sh, dmo, pr=0.0, out=48.0, bus=25: {
        "compressor_frequency": hz, "main_eev": eev, "suction_superheat": sh, "discharge_minus_outlet": dmo,
        "ambient": pr, "water_outlet": out, BUS_LIVE: bus}
    # Run 1 (0..11): boost 0..1 (eev 180), pinned 2..7 (6 rows = 3.0 min, SH 2.1->1.6, DmO 10.0->8.0), defrost at 8..9 (eev 450), off 10..11
    spec = ([row(44, 180, 5.0, 5.0)] * 2
            + [row(35, 80, 2.1, 10.0), row(35, 80, 2.0, 10.0), row(35, 80, 1.9, 9.5),
               row(35, 80, 1.8, 9.0), row(35, 80, 1.7, 8.2), row(35, 80, 1.6, 8.0)]
            + [row(45, 450, 15.0, 2.0)] * 2 + [row(0, 350, 5.0, 0.0)] * 2)
    rows = [(i * GRID, r) for i, r in enumerate(spec)]
    onsets = [8 * GRID]
    spans, pre = eevfloor_audit(rows, Te, onsets)
    chk("eevfloor: 1 pinned span of 3.0 min ending in defrost, SH 2.0->1.6, DmO 10.0->8.0",
        len(spans) == 1 and spans[0]["min"] == 3.0 and spans[0]["sh_min"] == 1.6
        and abs(spans[0]["sh_start"] - 2.05) < 1e-9 and abs(spans[0]["sh_end"] - 1.65) < 1e-9
        and abs(spans[0]["dmo_start"] - 10.0) < 1e-9 and abs(spans[0]["dmo_end"] - 8.1) < 1e-9
        and spans[0]["outcome"].startswith("defr "))
    chk("eevfloor: pre-defrost 5 min captures last pinned samples and flags pinned",
        len(pre) == 1 and pre[0]["sh_min"] == 1.6 and pre[0]["sh_end"] == 1.6 and pre[0]["eev_end"] == 80)
    out = captured(cmd_eevfloor, rows, Te, onsets)
    chk("eevfloor report prints span, summary, and pre-defrost table",
        "PINNED" in out and "sag>=1.5K: 1" in out and "pre-defrost: 1 onsets (1 pinned)" in out)


def selftest_aux_hourly(chk):
    # aux_eev: each non-zero recorder row is classified by the last compressor_frequency row at or before it
    SA = {"aux_eev": [(90, 99), (95, 3), (100, 35), (150, 0), (200, 40), (250, 20), (300, 5), (400, 11)], "discharge_gas": [(10, 50), (180, 60)],
          "compressor_frequency": [(0, 0), (190, 33), (220, 0), (300, 0)]}
    ev = aux_events(SA, 95, 300)
    chk("aux rows: zero and out-of-window rows dropped (window is [a, b))", [e[0] for e in ev] == [95, 100, 200, 250])
    chk("aux rows: on = frequency > 0 at the row, by the last row at or before it", [e[2] for e in ev] == [False, False, True, False])
    chk("aux rows: discharge at the row, none before its first row", [e[3] for e in ev] == [50, 50, 60, 60] and aux_events({**SA, "discharge_gas": [(120, 5)]}, 95, 300)[0][3] is None)
    chk("aux row at the frequency row's own timestamp takes that row", aux_events({**SA, "aux_eev": [(190, 7)]}, 0, 300)[0][2] is True)
    chk("aux row before any frequency row is off", aux_events({**SA, "compressor_frequency": [(150, 33)]}, 0, 300)[0][2] is False)
    out = captured(cmd_aux, SA, 95, 300)
    chk("aux report: rows split on / off", "rows in the window: 4" in out and "compressor on : 1 rows" in out and "compressor off: 3 rows" in out
        and "discharge_gas at the rows 60..60 C" in out and "aux_eev 3..35" in out)
    chk("aux report: no discharge reading says '-'", "discharge_gas at the rows -" in captured(cmd_aux, {**SA, "discharge_gas": []}, 95, 300))
    chk("aux report: an empty side says 0 rows", "compressor on : 0 rows" in captured(cmd_aux, {**SA, "compressor_frequency": [(0, 0)]}, 95, 300))
    SP, bad = parse_states("sensor.heat_pump_aux_eev_best|1.0|35.0\nsensor.heat_pump_aux_eev_best|2.0|8410453\nsensor.heat_pump_aux_eev_best|3.0|-9000\n"
                           "sensor.heat_pump_ambient_best|1.0|-4\nsensor.heat_pump_ambient_best|2.0|900\nsensor.heat_pump_ambient_best|3.0|oops\nshort|1", ["aux_eev", "ambient"])
    SC, bad_c = parse_states("".join(f"{entity_id(e)}|1.0|900\n" for e in hp_cycle.INPUTS), list(hp_cycle.INPUTS))
    chk("parse: a corrupt reading of every cycle input temperature is dropped", bad_c == len(hp_cycle.INPUTS) and not any(SC.values()))
    chk("parse: corrupt aux and temperature rows dropped and counted, non-numeric skipped", SP == {"aux_eev": [(1.0, 35.0)], "ambient": [(1.0, -4.0)]} and bad == 3)
    # hourly statistics rows (statistics joined to statistics_meta on statistic_id)
    H = hourly_rows("a|3600.0|20.5\na|7200.0|\nb|3600.0|1.25\nc|3600.0|9\na|3600.0\nbroken", ["a", "b"])
    chk("hourly rows grouped by hour, filtered by id, empty mean skipped", H == {3600.0: {"a": 20.5, "b": 1.25}})
    global recorder
    real, queries = recorder, []
    try:
        recorder = lambda q_: queries.append(q_) or "a|3600.0|20.5\nb|3600.0|1.0\n"
        chk("hourly pull returns the rows and queries statistics joined on statistic_id",
            pull_hourly(0, 7200, ["a", "b"]) == {3600.0: {"a": 20.5, "b": 1.0}}
            and "from statistics s join statistics_meta m on m.id=s.metadata_id" in queries[0] and 'm.statistic_id in (\\"a\\",\\"b\\")' in queries[0])
        hrs = "".join(f"{i}|{t}|{v}\n" for t, ids_ in ((3600.0, ROOM_STATS), (7200.0, ROOM_STATS[1:])) for (_, i), v in zip(ids_, (20.5, -4.0, 40.0, 38.0, 42.0, 1.8)[-len(ids_):]))
        flw = entity_id("water_flow")
        recorder = lambda q_: (f"{flw}|3600.0|1.75\n{flw}|7200.0|0.0\n" if "s.min from" in q_ else hrs)
        out = captured(cmd_room, 0, 9000).splitlines()
        chk("room report: one row per hour with target-inlet and water mean, a missing statistic in an hour reads '-', OFF from the flow minimum only",
            len(out) == 4 and out[1].split()[2:] == ["20.5", "-4.0", "40.0", "38.0", "42.0", "1.8", "2.0", "40.0"]
            and out[2].split()[2:] == ["-", "-4.0", "40.0", "38.0", "42.0", "1.8", "2.0", "40.0", "OFF"])
        recorder = lambda q_: "a|3600.0|20.5\n"
        try:
            pull_hourly(0, 7200, ["a", "b"])
            chk("hourly pull exits on a statistic without rows", False)
        except SystemExit as e:
            chk("hourly pull exits on a statistic without rows", "['b']" in str(e))
    finally:
        recorder = real


def stub_recorder_text(a, n, last):
    """Recorder text for `pull`: every ENTITIES + window entity at a + 30 s * i for i < n (compressor at 35 Hz), plus the sentinel row."""
    ents = ENTITIES + CYCLE_ENTITIES + HYDRO_ENTITIES + ["water_flow", "aux_eev"]
    vals = {"compressor_frequency": 35, "main_eev": 80, "fault_code": 0, "electrical_power": 2400, "heat_output": 6}
    rows = "".join(f"{entity_id(e)}|{a + 30 * i}|{vals.get(e, 5)}\n" for i in range(n) for e in dict.fromkeys(ents))
    return rows + ("" if last is None else f"{LAST}|{last}|0\n")


def run_main(argv):
    """main() with argv; (stdout, SystemExit message or None)."""
    old, sys.argv = sys.argv, ["hp_analyse.py"] + argv
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            main()
        return buf.getvalue(), None
    except SystemExit as e:
        return buf.getvalue(), str(e.code)
    finally:
        sys.argv = old


def selftest_main(chk):
    """main() end to end on a stubbed recorder: the grid stops one step after the recorder's newest row, never earlier for a past quiet
    window, `alerts` gets no padding, a window after the data exits, and a cache file without the sentinel is pulled again."""
    global recorder, cmd_alerts, CACHE
    real_rec, real_alerts, real_cache = recorder, cmd_alerts, CACHE
    import tempfile
    a, b = ts("2026-12-03 00:00"), ts("2026-12-03 00:10")
    calls, seen = [], {}
    tmp = tempfile.TemporaryDirectory()
    try:
        CACHE = pathlib.Path(tmp.name)
        recorder = lambda q_: calls.append(q_) or stub_recorder_text(a, 6, a + 150.5)   # rows to 00:02:30, newest row 00:02:30.5
        out, err = run_main(["raw", "2026-12-03 00:00", "2026-12-03 00:10"])
        times = [l.split()[0] for l in out.splitlines() if l[:2].isdigit()]
        chk("main: one recorder query per command (rows and the newest row in one snapshot)", len(calls) == 1 and LAST in calls[0])
        chk("pull query: the newest row is the latest valid one (desc, same state filter as the rows)",
            "s3.state not in" in calls[0] and "order by s3.last_updated_ts desc limit 1" in calls[0])
        chk("last_row: an empty sentinel (no rows at all) reads None, a missing one too", last_row(f"{LAST}||0\n") is None and last_row("x|1|2\n") is None
            and last_row(f"a|1|2\n{LAST}|99.5|0\n") == 99.5)
        chk("main: the grid ends one step after the newest row, keeping the row at the fractional last (00:03:00 present, 00:03:30 absent)",
            err is None and "# grid ends at" in out and times[-1] == "00:02:30" and len(times) == 6)
        recorder = lambda q_: stub_recorder_text(a, 6, b + 3600)    # past quiet window: the recorder holds rows after TO
        out, err = run_main(["raw", "2026-12-03 00:00", "2026-12-03 00:10"])
        chk("main: a past window ending in a quiet stretch runs to TO, no notice", err is None and "grid ends" not in out
            and [l.split()[0] for l in out.splitlines() if l[:2].isdigit()][-1] == "00:09:00")
        recorder = lambda q_: stub_recorder_text(a - 7200, 3, a - 7140)
        out, err = run_main(["raw", "2026-12-03 00:00", "2026-12-03 00:10"])
        chk("main: a window after the recorder's newest row exits with that row named", err is not None and "no data in the window" in err)
        out, err = run_main(["raw", "2026-12-03 00:10", "2026-12-03 00:00"])
        chk("main: a reversed window exits as such, before any pull", err is not None and "TO must be after FROM" in err)
        recorder = lambda q_: stub_recorder_text(a, 6, a + 150.5)
        out, _ = run_main(["raw", "2026-12-03 00:00", "2026-12-03 00:10"])
        stamp = out.split("last data ")[1].split(";")[0].split()[0:2]
        chk("header `last data` carries the year and pastes as TO", ts(" ".join(stamp)) == math.floor(a + 150.5))
        cmd_alerts = lambda S_, a_, b_: seen.update(end=b_)
        recorder = lambda q_: stub_recorder_text(a, 6, a + 150.5)
        run_main(["alerts", "2026-12-03 00:00", "2026-12-03 00:10"])
        chk("main: alerts ends at the newest row itself, no grid padding", seen.get("end") == a + 150.5)
        key = cache_key(a, b, ENTITIES)
        (CACHE / f"{key}.txt").write_text(stub_recorder_text(a, 6, None))   # a cache file written before the sentinel existed
        calls.clear()
        recorder = lambda q_: calls.append(q_) or stub_recorder_text(a, 6, a + 150.5)
        run_main(["raw", "2026-12-03 00:00", "2026-12-03 00:10", "--cache"])
        chk("main: --cache pulls again when the cached file has no newest-row sentinel", len(calls) == 1)
        run_main(["raw", "2026-12-03 00:00", "2026-12-03 00:10", "--cache"])
        chk("main: --cache pulls again when the cached file ends before TO", len(calls) == 2)
        recorder = lambda q_: calls.append(q_) or stub_recorder_text(a, 21, b)
        run_main(["raw", "2026-12-03 00:00", "2026-12-03 00:10", "--cache"])
        run_main(["raw", "2026-12-03 00:00", "2026-12-03 00:10", "--cache"])
        chk("main: --cache reuses a file made after TO", len(calls) == 3)
    finally:
        recorder, cmd_alerts, CACHE = real_rec, real_alerts, real_cache
        tmp.cleanup()
    T = timeline()
    chk("timeline(): the A01 rows reach the period role (30 at 12-10 06:30, 25 at 07:30)",
        param(T, "period", ts("2026-12-10 06:30")) == 30.0 and param(T, "period", ts("2026-12-10 07:30")) == 25.0)


def selftest_instrument_commands(chk):
    """`instruments`, `running`, `degreeday`, `weather`'s mean and `window`'s COP line through main() on a stubbed recorder: whole printed rows, so a swapped column or unit shows."""
    global recorder, CACHE
    import tempfile
    real, real_cache = recorder, CACHE
    a, day = ts("2026-12-03 00:00"), ts("2026-12-04 00:00")

    def v(t):
        """Run, stop 600 to 3600 s, run; defrost onsets at 300 and 5400 s; first block at another pump command; four rows at 5 C; one wild power row."""
        s, off = t - a, 600 <= t - a < 3600
        return {"compressor_frequency": 0 if off else 35, "water_flow": 1.5, "pump_actual": 30, "pump_target": 60 if s < 300 else 80, "machine_current": 1.1 if off else 4, "supply_voltage": 230,
                "electrical_power": 23 if off else 9999 if s == 0 else 2000 if 4320 <= s < 4440 else 2346, "heat_output": 6, "ambient": 5 if 4200 <= s < 4320 else 1, "main_eev": 480 if s in (300, 330, 5400, 5430) else 80,
                "fault_code": 0, BUS_LIVE: 20, "water_outlet": 38.5 if 4320 <= s < 4560 else 42.5 if 5100 <= s < 5400 else 40.5}
    names = list(dict.fromkeys(ENTITIES + CYCLE_ENTITIES + EXTRA_ENTITIES["instruments"] + ["pump_actual"]))
    states = "".join(f"{entity_id(e)}|{t}|{v(t).get(e, 40)}\n" for t in range(int(a), int(a) + 6000, 30) for e in names) + f"{LAST}|{a + 5970}|0\n"

    def stat(q_):
        hours = range(int(a) - 3600, int(day), 3600)
        if WEATHER_ENTITY in q_:
            want = ("s.last_updated_ts", "$.temperature", f">= {a - 4 * 3600}", f"< {day}")
            return "".join(f"{h}|4\n" for h in hours) if all(w in q_ for w in want) else ""
        col = "sum" if "s.sum" in q_ else "mean"
        first = int(a) if f">= {a} " in q_ else int(a) - 3600
        out = {("sum", "sensor.heat_pump_electricity_total"): lambda h: (h - a) / 3600, ("mean", ROOM_STATS[0][1]): lambda h: 22, ("mean", entity_id("ambient")): lambda h: -2}
        return "".join(f"{i}|{h}|{f(h)}\n" for (c, i), f in out.items() if i in q_ and c == col for h in hours if h >= first)
    printed = lambda out: [x.split() for x in out.splitlines()]
    window = ["2026-12-03 00:00", "2026-12-03 01:40"]
    try:
        with tempfile.TemporaryDirectory() as tmp:
            CACHE = pathlib.Path(tmp)
            recorder = lambda q_: states
            out, err = run_main(["instruments"] + window)
            got = printed(out)
            chk("instruments: end to end, whole rows (flow; W, A and ratio; split with the post-defrost minutes out)", err is None and ["80", "19", "1.50", "0.05000", "0.00", "-", "-"] in got
                and "60 % (1)" in out and ["off", "100", "23", "1.1", "0.030"] in got and ["35-39", "Hz", "100", "2346", "4.0", "0.850"] in got and ["-0.05", "to", "+0.05", "64", "1", "40.0", "0.50"] in got)
            out, err = run_main(["running"] + window)
            chk("running: end to end, the whole row; the thin band is named, the post-defrost rows are out", err is None and "4..6 (2 min)" in out
                and ["0..2", "18", "35", "2308", "2000", "6.0", "2.60", "40.6", "38.5", "42.5", "40.0"] in printed(out))
            out, err = run_main(["window"] + window)
            chk("window: the COP and probe line", err is None and re.search(r"# COP all \d\.\d\d, compressor on \d\.\d\d; probe mean 1\.1 C", out) is not None)
            recorder = stat
            out, err = run_main(["degreeday", "2026-12-03 00:00", "2026-12-04 00:00"])
            chk("degreeday: 24 kWh, room 22, over 18 K (service) and 24 K (probe), in that order", err is None
                and ["12-03", "24", "22.0", "24.0", "|", "4.0", "1.33", "|", "-2.0", "1.00"] in printed(out))
    finally:
        recorder, CACHE = real, real_cache


def selftest_no_coolprop(chk):
    # CoolProp missing: the window columns read "needs .venv", also when every sample would be skipped before CoolProp is touched
    real_load = hp_cycle.load
    def no_coolprop():
        raise hp_cycle.CoolPropMissing("not importable")
    try:
        hp_cycle.load = no_coolprop
        unevaluable = [(0, {"compressor_frequency": 35}), (30, {"compressor_frequency": 35}), (60, {"compressor_frequency": 35})]
        chk("window columns say 'needs .venv' without CoolProp", cycle_columns(unevaluable, 1.0) == ("needs .venv", "needs .venv", "n/a"))
        try:
            need_cycle('cycle "2026-12-08 00:00" "2026-12-08 14:00"')
            chk("cycle without CoolProp exits naming the venv command", False)
        except SystemExit as e:
            chk("cycle without CoolProp exits naming the venv command",
                str(e).endswith('run .venv/bin/python -I tools/hp_analyse.py cycle "2026-12-08 00:00" "2026-12-08 14:00"') and "\n" not in str(e))
    finally:
        hp_cycle.load = real_load
    hp_cycle.load = no_coolprop
    try:
        rows_w = [(30 * i, dict(cyc_row(-8, 50, -3, 48), compressor_frequency=35 if i < 6 else 0)) for i in range(8)]
        wrow = [ln for ln in captured(cmd_window, rows_w, {"floor": [(0, 35.0)], "limit": [(0, 80.0)], "global_min": [(0, 70.0)], "opening": [(0, 200.0)],
                                                             "period": [(0, 25.0)]}, []).splitlines() if ln.count("|") == 4 and not ln.startswith("window")]
        chk("window row without CoolProp prints needs .venv in both columns", len(wrow) == 1 and wrow[0].split("|")[-2].split() == ["needs", ".venv", "needs", ".venv"])
    finally:
        hp_cycle.load = real_load
    chk("in_repo_venv compares the interpreter prefix with the repo's .venv", in_repo_venv(str(REPO / ".venv")) and not in_repo_venv(str(REPO)))
    chk("cycle-case verdicts", cycle_cases_verdict(0, True) is None and cycle_cases_verdict(3, False)[0] is False
        and cycle_cases_verdict(3, True)[0] is True and "3 cycle cases" in cycle_cases_verdict(3, False)[1])


def cyc_row(te, wo, sg, liq, w=2000, h=5.0, hz=35, dis=None, lp=None):
    return {"compressor_frequency": hz, "low_pressure_saturation": te, "water_outlet": wo, "suction_gas": sg, "cooling_coil_condenser_liquid": liq,
            "electrical_power": w, "heat_output": h, "discharge_gas": dis, "low_pressure": lp}


def selftest_cycle(chk, cchk):
    ic = hp_cycle.ideal_cycle
    cchk("saturation pressure at -8 C is 3.69 bar absolute", lambda: abs(hp_cycle.sat_pressure_bar_abs(-8) - 3.69) < 0.01)
    base = lambda: ic(-8, 50, -3, 48)
    cchk("hand values: Tc = outlet + 2 K, Carnot = Tc/(Tc-Te) = 325.15/60", lambda: base()["tc"] == 52 and abs(base()["carnot"] - 325.15 / 60) < 1e-9)
    cchk("ideal COP at Te -8, Tc 52 (a value frozen from this code, a regression pin; the independent checks are the cases around it)", lambda: abs(base()["ideal_cop"] - 4.197) < 0.005 and abs(base()["t2s"] - 63.25) < 0.1)
    cchk("ideal COP lies between 1 and Carnot and falls with condensing temperature",
         lambda: all(1 < ic(-8, wo, -3, wo - 2)["ideal_cop"] < ic(-8, wo, -3, wo - 2)["carnot"] for wo in (35, 45, 55))
         and ic(-8, 35, -3, 33)["ideal_cop"] > ic(-8, 45, -3, 43)["ideal_cop"] > ic(-8, 55, -3, 53)["ideal_cop"])
    cchk("suction gas below saturation is lifted to Te + 0.5 K", lambda: ic(-8, 50, -20, 48) == ic(-8, 50, -7.5, 48))
    cchk("condenser liquid above Tc - 0.2 K is cut to it", lambda: ic(-8, 50, -3, 60) == ic(-8, 50, -3, 51.8))
    cchk("the approach is a parameter, default 2 K", lambda: ic(-8, 50, -3, 48, approach_k=3)["tc"] == 53 and hp_cycle.CONDENSING_APPROACH_K == 2.0)
    cchk("Tc <= Te + 1 K is skipped, Te + 1.5 K is evaluated", lambda: ic(10, 9, 12, 8) is None and ic(10, 9.5, 12, 8) is not None)
    cchk("an input missing is skipped", lambda: all(ic(*a) is None for a in ((None, 50, -3, 48), (-8, None, -3, 48), (-8, 50, None, 48), (-8, 50, -3, None))))
    cchk("a corrupt reading CoolProp cannot evaluate is skipped, not raised", lambda: ic(200, 250, 210, 240) is None)
    # evaluate / summarise on a synthetic window with a known answer
    lo, hi = cyc_row(-8, 40, -3, 38, w=1000), cyc_row(-8, 55, -3, 53, w=3000)
    have = hp_cycle.available()
    cl, ch = (ic(-8, 40, -3, 38)["ideal_cop"], ic(-8, 55, -3, 53)["ideal_cop"]) if have else (0, 0)
    cchk("evaluate counts skipped samples, including a missing power or heat reading",
         lambda: hp_cycle.evaluate([(0, lo), (30, cyc_row(None, 40, -3, 38)), (60, {**lo, "electrical_power": None}), (90, {**lo, "heat_output": None})])[1] == 3)
    S = lambda: hp_cycle.summarise(hp_cycle.evaluate([(0, lo), (30, hi)])[0], GRID)
    cchk("el-weighted ideal COP: (1000 cl + 3000 ch) / 4000", lambda: abs(S()["ideal_w"] - (1000 * cl + 3000 * ch) / 4000) < 1e-9)
    cchk("of ideal = heat / (sum of W * ideal COP * dt): 2 x 5 kW over 30 s", lambda: abs(S()["of_ideal"] - (2 * 5.0 * GRID / 3600) / ((1000 * cl + 3000 * ch) * GRID / 3.6e6)) < 1e-9)
    cchk("measured COP = heat / electricity over the same samples", lambda: abs(S()["measured_cop"] - 10 / 4) < 1e-9 and S()["n"] == 2)
    cchk("empty set summarises to None", lambda: hp_cycle.summarise([], GRID) is None)
    # window columns: off-period electricity (the heater) is not in the denominator; the numerator is the window's heat
    W = [(t, dict(lo, compressor_frequency=35)) for t in (0, 30, 60)] + [(t, dict(lo, compressor_frequency=0, electrical_power=900, heat_output=0.0)) for t in (90, 120)]
    cchk("window columns: ideal and of ideal over compressor-on samples only",
         lambda: cycle_columns(W, 0.1) == (f"{cl:.2f}", f"{0.1 / (2 * 1000 * cl * GRID / 3.6e6):.3f}", 0))
    cchk("window columns: nothing evaluable reads '-' with the skipped count", lambda: cycle_columns([(0, cyc_row(None, 40, -3, 38)), (30, cyc_row(None, 40, -3, 38))], 1.0) == ("-", "-", 1))
    # the two sensor checks
    pc = lambda rows_: hp_cycle.pressure_check([(0, r) for r in rows_])
    n, dg, da, bad = pc([cyc_row(-8, 50, -3, 48, lp=2), cyc_row(-8, 50, -3, 48, lp=3), cyc_row(200, 50, -3, 48, lp=3), cyc_row(None, 50, -3, 48, lp=3),
                         cyc_row(-8, 50, -3, 48, lp=None)]) if have else (0, 0, 0, 0)
    sat = hp_cycle.sat_pressure_bar_abs(-8) if have else 0
    cchk("low-pressure check: gauge and absolute differences, bad samples counted",
         lambda: n == 2 and bad == 3 and abs(da - (2.5 - sat)) < 1e-9 and abs(dg - (2.5 - (sat - 1.01325))) < 1e-9)
    cchk("low-pressure check on nothing evaluable", lambda: pc([cyc_row(None, 50, -3, 48, lp=2)]) == (0, None, None, 1))
    cyc = hp_cycle.evaluate([(0, cyc_row(-8, 50, -3, 48, dis=50)), (30, cyc_row(-8, 50, -3, 48, dis=70)), (60, cyc_row(-8, 50, -3, 48))])[0] if have else []
    t2 = base()["t2s"] if have else 0
    ok = lambda: [(30 * i, dict(cyc_row(-8, 50, -3, 48, lp=2, dis=50), compressor_frequency=35 if i < 6 else 0)) for i in range(8)]
    rows_ok = ok()
    rows_ok[1] = (30, dict(rows_ok[1][1], low_pressure_saturation=None))
    out = captured(cmd_cycle, rows_ok) if have else ""
    cchk("cycle report: run row and total carry the skipped count, of ideal, and both checks", lambda: out.count("|       1") == 2 and f"{2.5 / base()['ideal_cop']:.3f}" in out
         and "samples with discharge below it 4 of 4" in out and "(n 4, not evaluable 1)" in out and "against gauge" in out)
    to_end = [(30 * i, dict(cyc_row(-8, 50, -3, 48, lp=2, dis=50), compressor_frequency=35)) for i in range(8)]
    cchk("cycle report: a run reaching the end of the data is marked +", lambda: "01:03+" in captured(cmd_cycle, to_end) and "01:03+" not in captured(cmd_cycle, rows_ok))
    Tw = {"floor": [(0, 35.0)], "limit": [(0, 80.0)], "global_min": [(0, 70.0)], "opening": [(0, 200.0)], "period": [(0, 25.0)]}
    h_all = integrate_kwh(rows_ok, "heat_output", unit_w=1000.0)
    ik = hp_cycle.ideal_kwh(hp_cycle.evaluate(on_samples(rows_ok))[0], GRID) if have else 1
    cchk("window row carries ideal and of ideal (heat over all samples, electricity of compressor-on samples)",
         lambda: any(ln.split("|")[-2].split() == [f"{hp_cycle.summarise(hp_cycle.evaluate(on_samples(rows_ok))[0], GRID)['ideal_w']:.2f}", f"{h_all / ik:.3f}"]
                     for ln in captured(cmd_window, rows_ok, Tw, []).splitlines() if ln.count("|") == 4 and not ln.startswith("window")))
    none_ok = [(30 * i, dict(cyc_row(None, 50, -3, 48, lp=2), compressor_frequency=35 if i < 6 else 0)) for i in range(8)]
    out = captured(cmd_cycle, none_ok) if have else ""
    cchk("cycle report: nothing evaluable says so on every line", lambda: out.count("no evaluated samples") == 2 and "low-pressure check: no evaluable samples" in out
         and "discharge check: no samples" in out)
    cchk("discharge check: median difference and the count below the isentropic temperature",
         lambda: discharge_check(cyc) == (((50 - t2) + (70 - t2)) / 2, 1, 2) and discharge_check([]) == (None, 0, 0))



def live_controls(cache):
    """Known real cases from the recorder."""
    a, b = ts("2026-12-07 15:00"), ts("2026-12-07 17:45")
    S, _ = pull(a, b, ENTITIES, cache)
    rows = grid(S, a, b)
    on = [cet(o, "%H:%M") for o in defrost_onsets(rows)]
    ok1 = "15:33" in on
    ok2 = "17:35" not in on and "17:34" not in on
    print(f"onsets 15:00-17:45: {on}; 15:33 counted: {ok1}; 17:35 stroke not counted: {ok2}")
    # the board went off at 12-11 13:06:19 (replies counter unavailable, never back): 12:00-15:00 is live for 66 of 180 min; carrying the
    # last 24 forward (the bug until 12-13) reads 100 %
    a, b = ts("2026-12-11 12:00"), ts("2026-12-11 15:00")
    sh = bus_share(grid(pull(a, b, ENTITIES, cache)[0], a, b))
    ok3 = 0.33 < sh < 0.41
    print(f"bus share 12-11 12:00-15:00 (board off from 13:06): {sh:.0%} (expected about 37 %); {ok3}")
    print("live-controls: all passed" if ok1 and ok2 and ok3 else "live-controls FAILED")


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
    if cmd == "rows":
        pos = [x for x in args[1:] if x != "--last"]
        if len(pos) != 3:
            sys.exit('need ENTITY[,ENTITY...] FROM TO [--last]  (CET "YYYY-MM-DD HH:MM")')
        patterns, a, b = row_patterns(pos[0]), ts(pos[1]), ts(pos[2])
        if b <= a:
            sys.exit(f"TO must be after FROM ({pos[1]} .. {pos[2]})")
        return cmd_rows(patterns, a, b, "--last" in args, time.time())
    if cmd == "check":
        pos = [x for x in args[1:] if x != "--cache"]
        if len(pos) not in (2, 4):
            sys.exit("need FROM TO [REF_FROM REF_TO] (CET 'YYYY-MM-DD HH:MM')")
        spans = [(ts(x), ts(y)) for x, y in zip(pos[::2], pos[1::2])]
        if any(b <= a for a, b in spans):
            sys.exit(f"TO must be after FROM ({' .. '.join(pos)})")
        return cmd_check(spans, cache)
    if len(args) < 3:
        sys.exit("need FROM TO (CET 'YYYY-MM-DD HH:MM')")
    a, b = ts(args[1]), ts(args[2])
    if b <= a:
        sys.exit(f"TO must be after FROM ({args[1]} .. {args[2]})")
    if cmd == "room":
        return cmd_room(a, b)
    if cmd == "roomhold":
        return cmd_roomhold(a, b)
    if cmd == "weather":
        return cmd_weather(a, b)
    if cmd == "degreeday":
        if "--cache" in sys.argv:
            print("# --cache: nothing is cached for degreeday, read fresh")
        return cmd_degreeday(a, b)
    if cmd == "cycle":
        need_cycle(" ".join([cmd] + [f'"{x}"' for x in args[1:3]]))
    T = timeline()
    extra_key = "raw_detail" if (cmd == "raw" and "--detail" in args) else cmd
    S, last = pull(a, b, ENTITIES + EXTRA_ENTITIES.get(extra_key, []), cache)
    end = data_end(b, last)
    if end <= a:
        sys.exit(f"no data in the window: the recorder's newest row is {cet(last, '%Y-%m-%d %H:%M:%S')}")
    if end < b:
        print(f"# grid ends at {cet(end, '%m-%d %H:%M:%S')}, one step after the last data {cet(last, '%Y-%m-%d %H:%M:%S')} (window asked to {cet(b)}); "
              f"at the live edge a recorder stall reads like a steady state")
    rows = grid(S, a, end)
    print(f"# bus share {bus_share(rows):.0%} of grid rows: there the merged *_best readings are the RS485 bus values, elsewhere Tuya's")
    neg = sign_defrost_heat(rows)
    if neg:
        print(f"# heat_output negated on {neg} defrost samples (the sensor is unsigned; the loop loses that heat during a defrost)")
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
        cmd_raw(rows, T, onsets, "--detail" in args)
    elif cmd == "trace":
        cmd_trace(S, a, b if last is None else min(b, last + 0.001))
    elif cmd == "eevfloor":
        cmd_eevfloor(rows, T, onsets)
    elif cmd == "window":
        cmd_window(rows, T, onsets)
    elif cmd == "tariff":
        cmd_tariff(rows)
    elif cmd == "starts":
        cmd_starts(rows, T, onsets)
    elif cmd == "boost":
        cmd_boost(rows, T, onsets)
    elif cmd == "rises":
        cmd_rises(rows, T, onsets)
    elif cmd == "cycle":
        cmd_cycle(rows)
    elif cmd == "offperiods":
        cmd_offperiods(rows)
    elif cmd == "frost":
        pf = args.index("--probe") if "--probe" in args else None
        cmd_frost(rows, onsets, (float(args[pf + 1]), float(args[pf + 2])) if pf is not None else None)
    elif cmd == "offdecay":
        pd = args.index("--probe") if "--probe" in args else None
        cmd_offdecay(rows, (float(args[pd + 1]), float(args[pd + 2])) if pd is not None else None)
        cmd_coil_thaw(rows, (float(args[pd + 1]), float(args[pd + 2])) if pd is not None else None)
    elif cmd == "pairs":
        cmd_pairs(rows, S)
    elif cmd == "hydro":
        pr = args.index("--probe") if "--probe" in args else None
        cmd_hydro(rows, T, onsets, args[args.index("--by") + 1] if "--by" in args else "period",
                  (float(args[pr + 1]), float(args[pr + 2])) if pr is not None else None)
    elif cmd == "bands":
        cmd_bands(rows, T, onsets)
    elif cmd == "gap":
        ag = args.index("--age") if "--age" in args else None
        pg = args.index("--probe") if "--probe" in args else None
        cmd_gap(rows, T, onsets, (float(args[ag + 1]), float(args[ag + 2])) if ag is not None else None,
                (float(args[pg + 1]), float(args[pg + 2])) if pg is not None else None)
    elif cmd == "heatcheck":
        cmd_heatcheck(rows, T, onsets)
        cmd_heatcheck_off(rows)
        cmd_poststop(rows)
    elif cmd == "instruments":
        hp_instruments.print_instruments(rows, off_periods(rows), BUS_LIVE, lambda t: in_post_defrost(t, onsets))
    elif cmd == "running":
        hp_instruments.print_running(rows, runs(rows), lambda t: in_post_defrost(t, onsets))
    elif cmd == "aux":
        cmd_aux(S, a, b)
    elif cmd == "alerts":
        cmd_alerts(S, a, b if last is None else min(b, last))  # no padding: a `for:` hold is never completed by time past the data
    else:
        sys.exit(f"unknown command {cmd}")


if __name__ == "__main__":
    main()
