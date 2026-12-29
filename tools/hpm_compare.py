#!/usr/bin/env python3
"""Place our COP among owner-submitted R290 systems of heatpumpmonitor.org at the same lift.

  hpm_compare.py fetch DIR              download the public system list and the daily statistics of the sample into a NEW directory (about 25 MB, 4 at a time)
  hpm_compare.py match DIR FLOW probe=O,service=O COP[,COP-without-cable]
                                        one window against them, every variant in one table: each source of the outside temperature, our whole-window COP as
                                        read and (optional) with the base-plate cable's energy taken out. FLOW = water outlet while running
  hpm_compare.py metering DIR           what the sample's meters include (circulation pump, controls, immersion heater)
  hpm_compare.py selftest

Sample: R290 air source, external class 2 heat meter, radiators, no underfloor heating; every system of 9 kW and over, every third (by id) of the rest.
A day counts with 20 h of data, 5 kWh of electricity and at most 5 % hot water. COP = heat / electricity of the day (starts, defrosts, standby included).
Match: lift (mean running flow - outside) within 1.5 K and outside within 3 K. The median is over systems, so one system with many days counts once.
Read the whole table, never one cell: on 2026-12-28 "10 to 17 % below" was the probe column alone, the full table ran from 0 to 17 % (findings 12-28 16:28). Our heat is
the board's (its flow is the pump's estimate, about +-10 to 20 %, findings 12-29), theirs a class 2 meter's: a gap of that size is not a fault of the unit.
COP = window's "COP all"; the board counts no heat after a stop since 12-14, their meters do: that is 2 to 4 % on our side.
"""
import csv, json, os, shutil, statistics as st, subprocess, sys, tempfile

URL = "https://heatpumpmonitor.org"
MIN_SECONDS, MIN_KWH, MAX_WATER_SHARE, LIFT_TOL, OUT_TOL, BIG_KW = 72000, 5.0, 0.05, 1.5, 3.0, 9.0
FEW = 3             # systems: a match on fewer is marked
MAX_MISSING = 0.1   # share of the sample a download may lack
HEADER = "id,timestamp,combined_elec_kwh"


def num(x, key):
    """A field of a public record as a number; anything unreadable is 0."""
    try:
        return float(x.get(key) or 0)
    except (TypeError, ValueError):
        return 0.0


def sample(systems):
    def ok(x):
        return (isinstance(x.get("id"), int) and x.get("refrigerant") == "R290" and x.get("hp_type") == "Air Source" and "class 2" in (x.get("heat_meter") or "")
                and (num(x, "new_radiators") or num(x, "old_radiators")) and not num(x, "UFH"))
    good = sorted((x for x in systems if ok(x)), key=lambda x: x["id"])
    big = [x["id"] for x in good if num(x, "hp_output") >= BIG_KW]
    return big + [x["id"] for x in good if num(x, "hp_output") < BIG_KW][::3]


def day(row):
    """(outside, flow, cop) of a usable day, else None."""
    try:
        e, h, n = (float(row[k]) for k in ("combined_elec_kwh", "combined_heat_kwh", "combined_data_length"))
        out, flow = float(row["combined_outsideT_mean"]), float(row["space_flowT_mean"])
        water = float(row.get("water_heat_kwh") or 0)
    except (KeyError, TypeError, ValueError):
        return None
    if not (n >= MIN_SECONDS and e >= MIN_KWH and 1 < h / e < 7 and water / h <= MAX_WATER_SHARE):   # written so that a nan is out
        return None
    return out, flow, h / e


def like_days(days, out, flow):
    """{system id: [cop, ...]} of the days at our lift and outside; days = {system id: [(outside, flow, cop)]}"""
    near = {i: [c for o, f, c in v if abs(f - o - (flow - out)) <= LIFT_TOL and abs(o - out) <= OUT_TOL] for i, v in days.items()}
    return {i: v for i, v in near.items() if v}


def match(days, out, flow, cop):
    near = like_days(days, out, flow)
    med = sorted(st.median(v) for v in near.values())
    if not med:
        return None
    return dict(systems=len(med), days=sum(map(len, near.values())), low=med[0], median=st.median(med), high=med[-1],
                below=sum(m < cop for m in med), gap=100 * (cop / st.median(med) - 1))


def plain(x):
    """A system piped like ours: no buffer, volumiser or fan coils."""
    return str(x.get("hydraulic_separation") or "").strip().lower() == "none" and not num(x, "volumiser") and not num(x, "fan_coil_radiators")


def variants(days, flow, outs, cops, like):
    """[(source, "as read" / "cable out", "all" / "like ours", match)] for every outside source x COP x group of systems. outs = {source: C},
    cops = [as read, optional without the cable], like = ids of the systems piped like ours."""
    groups = (("all", days), ("like ours", {i: v for i, v in days.items() if i in like}))
    return [(src, lab, who, match(d, o, flow, c)) for src, o in outs.items() for lab, c in zip(("as read", "cable out"), cops) for who, d in groups]


def model_spread(days, names, flow, out, least=3):
    """{model: (systems, spread % of the lowest)} at the same match, for models with `least` systems: what identical units differ by."""
    by = {}
    for i, v in like_days(days, out, flow).items():
        if names.get(i):
            by.setdefault(names[i], []).append(st.median(v))
    return {n: (len(v), 100 * (max(v) / min(v) - 1)) for n, v in by.items() if len(v) >= least}


def pairs(text):
    out = {}
    for part in text.split(","):
        name, eq, val = part.partition("=")
        if not eq:
            sys.exit(f"outside is NAME=C[,NAME=C], got {part!r}")
        out[name] = float(val)
    return out


def our_cops(text):
    c = [float(x) for x in text.split(",")]
    if len(c) > 2 or c[-1] < c[0]:
        sys.exit("COP is AS-READ[,WITHOUT-THE-CABLE], the second not under the first")
    return c


def report(d, flow, outs, cops):
    listed, days, missing = load(d)
    print(f"# {len(days)} of {len(days) + len(missing)} systems of the sample read" + (f"; no usable file for {missing[:9]}" if missing else ""))
    print(f"{'outside from':14} {'C':>5} {'COP':>10} {'group':>10} {'systems':>7} {'days':>5} {'low':>5} {'median':>6} {'high':>5} {'below us':>8} {'gap %':>6}")
    gaps, matched = [], set()
    for src, lab, who, m in variants(days, flow, outs, cops, {x["id"] for x in listed if plain(x)}):
        if m is None:
            print(f"{src:14} {outs[src]:5.1f} {lab:>10} {who:>10} no system matches")
            continue
        gaps.append(m["gap"])
        matched.add(src)
        print(f"{src:14} {outs[src]:5.1f} {lab:>10} {who:>10} {m['systems']:7} {m['days']:5} {m['low']:5.2f} {m['median']:6.2f} {m['high']:5.2f} {m['below']:8} {m['gap']:6.0f}"
              + (f"  under {FEW} systems" if m["systems"] < FEW else ""))
    if gaps:
        print(f"range over the variants: {min(gaps):.0f} to {max(gaps):.0f} %" + ("" if len(matched) > 1 else "; ONE outside source matched: not a result"))
        print("# our board counts no heat after a stop since 2026-12-14, their meters do: 2 to 4 % of the gap is that, unless the COP given has it added")
    names = {x["id"]: "".join(c for c in f"{x.get('hp_manufacturer')} {x.get('hp_model')} {x.get('hp_output')} kW" if c.isprintable()) for x in listed if isinstance(x.get("id"), int)}
    for src, o in outs.items():
        for n, (k, sp) in sorted(model_spread(days, names, flow, o).items()):
            print(f"# {src}: {k} x {n} differ by {sp:.0f} % among themselves")


def metering(systems, ids):
    """{field: share of the sample whose meters include it}"""
    wanted = set(ids)
    mine = [x for x in systems if x.get("id") in wanted]
    return {} if not mine else {k: sum(num(x, k) for x in mine) / len(mine) for k in ("metering_inc_central_heating_pumps", "metering_inc_controls", "metering_inc_immersion")}


def load(d):
    """(system list, {id: usable days}, [ids of the sample without a usable file]). Only the sample's own files are read: anything else in day/ is not ours."""
    with open(f"{d}/list.json") as fh:
        listed = json.load(fh)
    out, missing = {}, []
    for i in sample(listed):
        path = f"{d}/day/{i}"
        if not os.path.isfile(path):
            missing.append(i)
            continue
        with open(path, errors="replace") as fh:
            if not fh.readline().startswith(HEADER):
                missing.append(i)
                continue
            fh.seek(0)
            out[i] = [x for x in map(day, csv.DictReader(fh)) if x]
    return listed, out, missing


def fetch(d, run=subprocess.run):
    """Into a temporary directory first; it becomes DIR only when at most MAX_MISSING of the sample is missing. curl removes a file it could not finish."""
    if os.path.exists(d):
        sys.exit(f"{d} exists: give a new directory (two downloads in one would mix samples)")
    parent = os.path.dirname(os.path.abspath(d))
    tmp = tempfile.mkdtemp(prefix=".hpm_", dir=parent)
    try:
        os.mkdir(f"{tmp}/day")
        curl = ["curl", "-fsS", "--remove-on-error", "-m", "60"]
        run(curl + [f"{URL}/system/list/public.json", "-o", f"{tmp}/list.json"], check=True)
        with open(f"{tmp}/list.json") as fh:
            ids = sample(json.load(fh))
        run(["xargs", "-P", "4", "-I{}"] + curl + [f"{URL}/system/stats/daily?id={{}}", "-o", f"{tmp}/day/{{}}"], input="\n".join(map(str, ids)), text=True)
        missing = load(tmp)[2]
        if not ids or len(missing) > MAX_MISSING * len(ids):
            sys.exit(f"{len(missing)} of {len(ids)} systems could not be read: nothing kept")
        os.rename(tmp, d)
        print(f"{len(ids) - len(missing)} of {len(ids)} systems" + (f"; missing {missing}" if missing else ""))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def selftest_files():
    """load, report and fetch on files: strangers, a missing system, an error body, the printed warnings."""
    import contextlib, io
    base = dict(refrigerant="R290", hp_type="Air Source", heat_meter="class 2", new_radiators=1, hp_output=9, hydraulic_separation="None", hp_manufacturer="Ma\x1bker", hp_model="M")
    listed = [{**base, "id": i} for i in (1, 2, 3, 4)]
    text = HEADER + ",combined_heat_kwh,combined_data_length,combined_outsideT_mean,space_flowT_mean\n1,x,10,{h},80000,1,44\n"

    def fill(d, files):
        os.makedirs(f"{d}/day", exist_ok=True)
        with open(f"{d}/list.json", "w") as fh:
            json.dump(listed, fh)
        for n, t in files.items():
            with open(f"{d}/day/{n}", "w") as fh:
                fh.write(t)

    def said(f, *a, **k):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            try:
                f(*a, **k)
            except SystemExit as e:
                buf.write(f"EXIT {e.code}")
        return buf.getvalue()
    good = {str(i): text.format(h=h) for i, h in ((1, 20), (2, 25), (3, 30))}
    with tempfile.TemporaryDirectory() as t:
        fill(f"{t}/a", {**good, "4": '{"error": 1}', "999": text.format(h=60), ".DS_Store": "x"})
        _, days, missing = load(f"{t}/a")
        assert days == {1: [(1, 44, 2.0)], 2: [(1, 44, 2.5)], 3: [(1, 44, 3.0)]} and missing == [4], (days, missing)
        out = said(report, f"{t}/a", 44, {"probe": 1, "service": -20}, [2.25])
        rows = [l.split() for l in out.splitlines()]
        assert ["probe", "1.0", "as", "read", "all", "3", "3", "2.00", "2.50", "3.00", "1", "-10"] in rows, out
        assert "3 of 4 systems" in out and "[4]" in out and "ONE outside source matched" in out and "2 to 4 %" in out and "under 3" not in out, out
        assert "# probe: 3 x Maker M 9 kW differ by 50 % among themselves" in out, out
        out = said(report, f"{t}/a", 44, {"probe": 1, "service": 1}, [2.25])
        assert "ONE outside" not in out, out
        fill(f"{t}/b", {"1": good["1"]})
        assert "under 3 systems" in said(report, f"{t}/b", 44, {"probe": 1}, [2.25])

        def web(files, fail=False):
            def run(cmd, **k):
                if fail:
                    raise subprocess.CalledProcessError(22, cmd)
                assert "--remove-on-error" in cmd
                fill(os.path.dirname(cmd[-1]) if cmd[0] == "curl" else os.path.dirname(os.path.dirname(cmd[-1])), {} if cmd[0] == "curl" else files)
            return run
        assert "nothing kept" in said(fetch, f"{t}/n", run=web(good)) and sorted(os.listdir(t)) == ["a", "b"], os.listdir(t)
        assert "4 of 4 systems" in said(fetch, f"{t}/n", run=web({**good, "4": good["1"]})) and sorted(os.listdir(t)) == ["a", "b", "n"]
        assert "exists" in said(fetch, f"{t}/n", run=web(good))
        try:
            fetch(f"{t}/m", run=web({}, fail=True))
            raise AssertionError("a failed list download went on")
        except subprocess.CalledProcessError:
            assert sorted(os.listdir(t)) == ["a", "b", "n"]


def selftest():
    r = dict(combined_elec_kwh="10", combined_heat_kwh="25", combined_data_length="80000", combined_outsideT_mean="1", space_flowT_mean="44", water_heat_kwh="1")
    assert day(r) == (1.0, 44.0, 2.5)
    for k, v in (("combined_data_length", "71000"), ("combined_elec_kwh", "4"), ("water_heat_kwh", "2"), ("space_flowT_mean", ""), ("combined_heat_kwh", "80"), ("combined_heat_kwh", "9"), ("water_heat_kwh", "null"),
                 ("water_heat_kwh", "nan"), ("combined_data_length", "nan")):
        assert day({**r, k: v}) is None, k
    assert day({**r, "combined_heat_kwh": "9", "water_heat_kwh": "0"}) is None   # COP under 1
    d = {1: [(1, 44, 2.0)] * 9, 2: [(1, 44, 3.0)], 3: [(1, 47, 9.0)], 4: [(5, 48, 9.0)]}   # 3 fails the lift, 4 the outside; 1's nine days count once
    m = match(d, 1, 44, 2.25)
    assert (m["systems"], m["days"], m["low"], m["median"], m["high"], m["below"], round(m["gap"])) == (2, 10, 2, 2.5, 3, 1, -10), m
    assert match(d, -20, 44, 2) is None
    s = dict(refrigerant="R290", hp_type="Air Source", heat_meter="x (class 2)", new_radiators=1, old_radiators=0, UFH=0)
    ids = sample([{**s, "id": i, "hp_output": 5} for i in range(1, 8)] + [{**s, "id": 9, "hp_output": 9}, {**s, "id": 10, "hp_output": 9, "UFH": 1},
                                                                          {**s, "id": 11, "hp_output": 9, "refrigerant": "R32"}, {**s, "id": 12, "hp_output": 9, "heat_meter": "integration"},
                                                                          {**s, "id": 13, "hp_output": 9, "hp_type": "Ground Source"}, {**s, "id": 14, "hp_output": 9, "new_radiators": 0},
                                                                          {**s, "id": "../15", "hp_output": 9}, {**s, "id": 16, "new_radiators": "1.0"}])
    assert ids == [9, 1, 4, 7], ids   # 16 has no output given: small, and the eighth by id
    v = variants(d, 44, {"probe": 1, "service": 5}, [2.25, 2.5], {1})
    assert [(a, b, w, m and round(m["gap"])) for a, b, w, m in v] == [
        ("probe", "as read", "all", -10), ("probe", "as read", "like ours", 12), ("probe", "cable out", "all", 0), ("probe", "cable out", "like ours", 25)] + [
        ("service", c, w, None) for c in ("as read", "cable out") for w in ("all", "like ours")], v
    assert len(variants(d, 44, {"probe": 1}, [2.25], {1})) == 2
    y = dict(hydraulic_separation="None", volumiser=0, fan_coil_radiators="0")
    assert plain(y) and not any(plain({**y, k: w}) for k, w in (("hydraulic_separation", "Buffer"), ("volumiser", 1), ("fan_coil_radiators", 2), ("hydraulic_separation", None), ("volumiser", "25.5")))
    sp = model_spread({**d, 5: [(1, 44, 2.5), (5, 48, 50.0)], 6: [(1, 44, 5.0)], 7: [(1, 44, 6.0)]}, {1: "A", 2: "A", 5: "A", 6: "B", 7: "B", 3: "A"}, 44, 1)
    assert sp == {"A": (3, 50.0)}, sp
    assert pairs("probe=1.7,service=-2") == {"probe": 1.7, "service": -2.0}
    m = metering([{"id": 1, "metering_inc_controls": "1"}, {"id": 2, "metering_inc_controls": None}, {"id": 3, "metering_inc_controls": 1}], [1, 2])
    assert m["metering_inc_controls"] == 0.5, m
    assert metering([], [1]) == {}
    assert our_cops("2.2") == [2.2] and our_cops("2.2,2.3") == [2.2, 2.3]
    for f, bad in ((our_cops, "2,2.1,2.2"), (our_cops, "2.3,2.2"), (pairs, "probe=1,2")):
        try:
            f(bad)
            raise AssertionError(bad)
        except SystemExit:
            pass
    selftest_files()
    print("selftest: all passed")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["selftest"]:
        selftest()
    elif a[:1] == ["fetch"] and len(a) == 2:
        fetch(a[1])
    elif a[:1] == ["match"] and len(a) == 5:
        report(a[1], float(a[2]), pairs(a[3]), our_cops(a[4]))
    elif a[:1] == ["metering"] and len(a) == 2:
        L = json.load(open(f"{a[1]}/list.json"))
        for k, share in metering(L, sample(L)).items():
            print(f"{100 * share:4.0f} %  {k}")
    else:
        sys.exit(__doc__)
