#!/usr/bin/env python3
"""Place our COP among owner-submitted R290 systems of heatpumpmonitor.org at the same lift.

  hpm_compare.py fetch DIR              download the public system list and the daily statistics of the sample (about 25 MB, 4 at a time)
  hpm_compare.py match DIR O FLOW COP   compare one window: mean outside, water outlet while running, our whole-window COP
  hpm_compare.py selftest

Sample: R290 air source, external class 2 heat meter, radiators, no underfloor heating; every system of 9 kW and over, every third (by id) of the rest.
A day counts with 20 h of data, 5 kWh of electricity and at most 5 % hot water. COP = heat / electricity of the day (starts, defrosts, standby included).
Match: lift (mean running flow - outside) within 1.5 K and outside within 3 K. The median is over systems, so one system with many days counts once.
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
    print("selftest: all passed")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["selftest"]:
        selftest()
    elif a[:1] == ["fetch"] and len(a) == 2:
        fetch(a[1])
    elif a[:1] == ["match"] and len(a) == 5:
        print(match(load(a[1]), *map(float, a[2:])) or "no system matches")
    else:
        sys.exit(__doc__)
