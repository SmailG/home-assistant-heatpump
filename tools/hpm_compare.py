#!/usr/bin/env python3
"""Place our COP among owner-submitted R290 systems of heatpumpmonitor.org at the same lift.

  hpm_compare.py fetch DIR              download the public system list and the daily statistics of the sample (about 25 MB, 4 at a time)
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
"""
import csv, json, os, statistics as st, subprocess, sys

URL = "https://heatpumpmonitor.org"
MIN_SECONDS, MIN_KWH, MAX_WATER_SHARE, LIFT_TOL, OUT_TOL, BIG_KW = 72000, 5.0, 0.05, 1.5, 3.0, 9.0


def sample(systems):
    def ok(x):
        return (x.get("refrigerant") == "R290" and x.get("hp_type") == "Air Source" and "class 2" in (x.get("heat_meter") or "")
                and (int(x.get("new_radiators") or 0) or int(x.get("old_radiators") or 0)) and not int(x.get("UFH") or 0))
    good = sorted((x for x in systems if ok(x)), key=lambda x: x["id"])
    big = [x["id"] for x in good if float(x["hp_output"] or 0) >= BIG_KW]
    return big + [x["id"] for x in good if float(x["hp_output"] or 0) < BIG_KW][::3]


def day(row):
    """(outside, flow, cop) of a usable day, else None."""
    try:
        e, h, n = (float(row[k]) for k in ("combined_elec_kwh", "combined_heat_kwh", "combined_data_length"))
        out, flow = float(row["combined_outsideT_mean"]), float(row["space_flowT_mean"])
    except (KeyError, TypeError, ValueError):
        return None
    water = float(row.get("water_heat_kwh") or 0)
    if n < MIN_SECONDS or e < MIN_KWH or not 1 < h / e < 7 or water / h > MAX_WATER_SHARE:
        return None
    return out, flow, h / e


def match(days, out, flow, cop):
    """days = {system id: [(outside, flow, cop)]}"""
    near = {i: [c for o, f, c in v if abs(f - o - (flow - out)) <= LIFT_TOL and abs(o - out) <= OUT_TOL] for i, v in days.items()}
    med = sorted(st.median(v) for v in near.values() if v)
    if not med:
        return None
    return dict(systems=len(med), days=sum(map(len, near.values())), low=med[0], median=st.median(med), high=med[-1],
                below=sum(m < cop for m in med), gap=100 * (cop / st.median(med) - 1))


def plain(x):
    """A system piped like ours: no buffer, volumiser or fan coils."""
    return str(x.get("hydraulic_separation")).strip().lower() == "none" and not int(x.get("volumiser") or 0) and not int(x.get("fan_coil_radiators") or 0)


def variants(days, flow, outs, cops, like):
    """[(source, "as read" / "cable out", "all" / "like ours", match)] for every outside source x COP x group of systems. outs = {source: C},
    cops = [as read, optional without the cable], like = ids of the systems piped like ours."""
    groups = (("all", days), ("like ours", {i: v for i, v in days.items() if i in like}))
    return [(src, lab, who, match(d, o, flow, c)) for src, o in outs.items() for lab, c in zip(("as read", "cable out"), cops) for who, d in groups]


def model_spread(days, names, flow, out, least=3):
    """{model: (systems, spread % of the lowest)} at the same match, for models with `least` systems: what identical units differ by."""
    by = {}
    for i, v in days.items():
        near = [c for o, f, c in v if abs(f - o - (flow - out)) <= LIFT_TOL and abs(o - out) <= OUT_TOL]
        if near and names.get(i):
            by.setdefault(names[i], []).append(st.median(near))
    return {n: (len(v), 100 * (max(v) / min(v) - 1)) for n, v in by.items() if len(v) >= least}


def pairs(text):
    out = {}
    for part in text.split(","):
        name, eq, val = part.partition("=")
        if not eq:
            sys.exit(f"outside is NAME=C[,NAME=C], got {part!r}")
        out[name] = float(val)
    return out


def report(d, flow, outs, cops):
    days = load(d)
    with open(f"{d}/list.json") as fh:
        listed = json.load(fh)
    print(f"{'outside from':14} {'C':>5} {'COP':>10} {'group':>10} {'systems':>7} {'days':>5} {'low':>5} {'median':>6} {'high':>5} {'below us':>8} {'gap %':>6}")
    gaps = []
    for src, lab, who, m in variants(days, flow, outs, cops, {x["id"] for x in listed if plain(x)}):
        if m is None:
            print(f"{src:14} {outs[src]:5.1f} {lab:>10} {who:>10} no system matches")
            continue
        gaps.append(m["gap"])
        print(f"{src:14} {outs[src]:5.1f} {lab:>10} {who:>10} {m['systems']:7} {m['days']:5} {m['low']:5.2f} {m['median']:6.2f} {m['high']:5.2f} {m['below']:8} {m['gap']:6.0f}")
    if gaps:
        print(f"range over the variants: {min(gaps):.0f} to {max(gaps):.0f} %" + ("" if len(outs) > 1 else "; ONE outside source: not a result, add the weather service"))
    names = {x["id"]: f"{x.get('hp_manufacturer')} {x.get('hp_model')} {x.get('hp_output')} kW" for x in listed}
    for src, o in outs.items():
        for n, (k, sp) in sorted(model_spread(days, names, flow, o).items()):
            print(f"# {src}: {k} x {n} differ by {sp:.0f} % among themselves")


def metering(systems, ids):
    """{field: share of the sample whose meters include it}"""
    mine = [x for x in systems if x["id"] in set(ids)]
    return {k: sum(int(x.get(k) or 0) for x in mine) / len(mine) for k in ("metering_inc_central_heating_pumps", "metering_inc_controls", "metering_inc_immersion")}


def load(d):
    out = {}
    for name in os.listdir(f"{d}/day"):
        with open(f"{d}/day/{name}") as fh:
            out[int(name)] = [x for x in map(day, csv.DictReader(fh)) if x]
    return out


def fetch(d):
    os.makedirs(f"{d}/day", exist_ok=True)
    subprocess.run(["curl", "-fsS", "-m", "60", f"{URL}/system/list/public.json", "-o", f"{d}/list.json"], check=True)
    ids = sample(json.load(open(f"{d}/list.json")))
    subprocess.run(["xargs", "-P", "4", "-I{}", "curl", "-fsS", "-m", "60", f"{URL}/system/stats/daily?id={{}}", "-o", f"{d}/day/{{}}"],
                   input="\n".join(map(str, ids)), text=True, check=True)
    print(len(ids), "systems")


def selftest():
    r = dict(combined_elec_kwh="10", combined_heat_kwh="25", combined_data_length="80000", combined_outsideT_mean="1", space_flowT_mean="44", water_heat_kwh="1")
    assert day(r) == (1.0, 44.0, 2.5)
    for k, v in (("combined_data_length", "71000"), ("combined_elec_kwh", "4"), ("water_heat_kwh", "2"), ("space_flowT_mean", ""), ("combined_heat_kwh", "80")):
        assert day({**r, k: v}) is None, k
    d = {1: [(1, 44, 2.0)] * 9, 2: [(1, 44, 3.0)], 3: [(1, 47, 9.0)], 4: [(5, 48, 9.0)]}   # 3 fails the lift, 4 the outside; 1's nine days count once
    m = match(d, 1, 44, 2.25)
    assert (m["systems"], m["days"], m["median"], m["below"], round(m["gap"])) == (2, 10, 2.5, 1, -10), m
    assert match(d, -20, 44, 2) is None
    s = dict(refrigerant="R290", hp_type="Air Source", heat_meter="x (class 2)", new_radiators=1, old_radiators=0, UFH=0)
    ids = sample([{**s, "id": i, "hp_output": 5} for i in range(1, 8)] + [{**s, "id": 9, "hp_output": 9}, {**s, "id": 10, "hp_output": 9, "UFH": 1},
                                                                          {**s, "id": 11, "hp_output": 9, "refrigerant": "R32"}, {**s, "id": 12, "hp_output": 9, "heat_meter": "integration"}])
    assert ids == [9, 1, 4, 7], ids
    v = variants(d, 44, {"probe": 1, "service": 5}, [2.25, 2.5], {1})
    assert [(a, b, w, m and round(m["gap"])) for a, b, w, m in v] == [
        ("probe", "as read", "all", -10), ("probe", "as read", "like ours", 12), ("probe", "cable out", "all", 0), ("probe", "cable out", "like ours", 25)] + [
        ("service", c, w, None) for c in ("as read", "cable out") for w in ("all", "like ours")], v
    assert len(variants(d, 44, {"probe": 1}, [2.25], {1})) == 2
    y = dict(hydraulic_separation="None", volumiser=0, fan_coil_radiators="0")
    assert plain(y) and not any(plain({**y, k: w}) for k, w in (("hydraulic_separation", "Buffer"), ("volumiser", 1), ("fan_coil_radiators", 2)))
    sp = model_spread({**d, 5: [(1, 44, 2.5)], 6: [(1, 44, 5.0)], 7: [(1, 44, 6.0)]}, {1: "A", 2: "A", 5: "A", 6: "B", 7: "B", 3: "A"}, 44, 1)
    assert sp == {"A": (3, 50.0)}, sp
    assert pairs("probe=1.7,service=-2") == {"probe": 1.7, "service": -2.0}
    m = metering([{"id": 1, "metering_inc_controls": "1"}, {"id": 2, "metering_inc_controls": None}, {"id": 3, "metering_inc_controls": 1}], [1, 2])
    assert m["metering_inc_controls"] == 0.5, m
    print("selftest: all passed")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["selftest"]:
        selftest()
    elif a[:1] == ["fetch"] and len(a) == 2:
        fetch(a[1])
    elif a[:1] == ["match"] and len(a) == 5:
        report(a[1], float(a[2]), pairs(a[3]), [float(x) for x in a[4].split(",")])
    elif a[:1] == ["metering"] and len(a) == 2:
        L = json.load(open(f"{a[1]}/list.json"))
        for k, share in metering(L, sample(L)).items():
            print(f"{100 * share:4.0f} %  {k}")
    else:
        sys.exit(__doc__)
