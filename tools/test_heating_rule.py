"""Runs the real heating rule from config/heatpump_automations.yaml against a simulated clock, outdoor probe, room and pump.

Run: uv run --with jinja2 --with pyyaml python tools/test_heating_rule.py [path to the automations file]
     ... tools/test_heating_rule.py replay OUTDOOR ROOM [SLOPE SHIFT SWING]   (two files of "unix_ts|value" recorder rows): the rule over the record
It renders templates as Home Assistant does (text, stripped, then read as a literal) and supports the action types the rule uses.
It does not prove Home Assistant's own trigger handling: the first scheduled run is still read back in the log.
"""
import ast
import bisect
import datetime as dt
import pathlib
import sys
import unittest
import zoneinfo

import jinja2
import yaml

REPLAY = sys.argv[2:7] if sys.argv[1:2] == ["replay"] else None
FILE = pathlib.Path(sys.argv.pop(1)) if len(sys.argv) > 1 and not REPLAY else (
    pathlib.Path(__file__).resolve().parents[1] / "config/heatpump_automations.yaml")
CET = dt.timezone(dt.timedelta(hours=1))
LOCAL = zoneinfo.ZoneInfo("Europe/Sarajevo")  # the clock Home Assistant shows and triggers on
P23, P24 = ("number.heat_pump_" + n for n in ("curve_ambient_point_p23", "curve_slope_p24"))
OUT, ROOM, AWAY = "sensor.heat_pump_ambient_best", "sensor.wifi_t_h_temperature", "input_boolean.heat_pump_away"
COLD, COOL, MILD, SHIFT, TARGET, SWING, CUT = ("input_number.heat_pump_" + n for n in (
    "water_at_minus_5", "water_at_plus_5", "water_mild", "tariff_shift", "room_target", "room_swing", "away_cut"))
P22 = "switch.heat_pump_heating_curve_p22"
WRITES = {"script.heat_pump_write_p23": P23, "script.heat_pump_write_p22_on": P22}
RULES = {a["id"]: a for a in yaml.safe_load(FILE.read_text())}
RULE, ALERT = RULES["heat_pump_tariff_p23_schedule"], RULES["heat_pump_alert_external_change"]
IDLE = RULES["heat_pump_alert_curve_idle"]
METERS = RULES["heat_pump_tariff_block"]
STALE = next(a for a in RULES.values() if "no reading has changed" in a["alias"])
BUS = "sensor.hp_rs485_sniffer_bus_block_0x0000_replies_per_minute"
STAMP = "input_datetime.heat_pump_last_ha_write"


class Obj:
    def __init__(self, **kw):
        self.__dict__.update(kw)


class States(dict):
    """Home Assistant's `states`: called with an entity id it gives the state, subscripted the object, None when there is none."""

    def __init__(self, value):
        super().__init__()
        self.value = value

    def __call__(self, entity):
        return self.value(entity)

    def __missing__(self, entity):
        return None


class House:
    """when: 'YYYY-MM-DD HH:MM'; out, room, p23, slope, away and any helper by keyword; broken: entities whose write fails."""

    def __init__(self, when, broken=(), **states):
        self.now = dt.datetime.strptime(when, "%Y-%m-%d %H:%M").replace(tzinfo=LOCAL)
        self.broken, self.writes = broken, []
        self.s = {P23: "0", P24: "8", P22: "on", OUT: "5", ROOM: "24.0", AWAY: "off",
                  COLD: "46.5", COOL: "40.5", MILD: "38.0", SHIFT: "0.6", TARGET: "24.0", SWING: "0", CUT: "8.5"}
        names = {"p23": P23, "p22": P22, "slope": P24, "out": OUT, "room": ROOM, "away": AWAY, "cold": COLD, "cool": COOL, "mild": MILD, "shift": SHIFT,
                 "target": TARGET, "swing": SWING, "cut": CUT}
        self.s.update({names[k]: str(v) for k, v in states.items()})

        def to_float(v, default=jinja2.Undefined):
            try:
                return float(v)
            except (TypeError, ValueError):
                if default is jinja2.Undefined:
                    raise
                return default
        env = self.env = jinja2.Environment(undefined=jinja2.StrictUndefined)
        env.filters.update(float=to_float, int=lambda v, d=jinja2.Undefined: d if (f := to_float(v, d)) is d else int(f))
        states_fn = self.states = States(lambda e: self.s.get(e, "unknown"))
        states_fn.sensor = Obj(wifi_t_h_temperature=Obj(last_updated=self.now - dt.timedelta(minutes=50), last_reported=self.now - dt.timedelta(minutes=5)))
        states_fn.input_datetime = Obj(heat_pump_last_ha_write=Obj(last_changed=self.now - dt.timedelta(minutes=2)))
        states_fn.number = Obj(heat_pump_curve_ambient_point_p23=Obj(last_changed=self.now - dt.timedelta(hours=1)))
        env.globals.update(states=states_fn, now=lambda: self.now, utcnow=lambda: self.now.astimezone(dt.timezone.utc), timedelta=dt.timedelta, as_datetime=dt.datetime.fromisoformat, is_state=lambda e, v: states_fn(e) == v,
                           has_value=lambda e: states_fn(e) not in ("unknown", "unavailable"), state_attr=lambda e, a: {"min": 0, "max": 40}[a])

    def render(self, text, v):
        out = self.env.from_string(text).render(**v).strip()
        try:
            return ast.literal_eval(out)
        except (ValueError, SyntaxError):
            return out

    def run(self, trigger="weather", old=None, new=None):
        self.writes, self.v = [], None
        state = lambda x: None if x is None else Obj(state=x)
        v = {"trigger": Obj(id=trigger, from_state=state(old), to_state=state(new))}
        if not all(self.render(c["value_template"], v) is True for c in RULE["conditions"]):
            return self.writes
        self.v = v
        self.act(RULE["actions"], v)
        return self.writes

    def act(self, actions, v):
        for a in actions:
            if "variables" in a:
                for k, t in a["variables"].items():
                    v[k] = self.render(t, v)
            elif "condition" in a:
                if self.render(a["value_template"], v) is not True:
                    return
            elif "if" in a:
                if self.render(a["if"], v) is True:
                    self.act(a["then"], v)
            elif a["action"] in WRITES:
                assert a["continue_on_error"]
                entity = WRITES[a["action"]]
                value = str(self.render(str(next(iter(a["data"].values()))), v)) if "data" in a else "on"
                self.writes.append((entity, value))
                if entity not in self.broken:
                    self.s[entity] = value
            elif a["action"] == "logbook.log":
                v["log"] = self.render(a["data"]["message"], v)
            else:
                raise AssertionError(f"unsupported action {a}")


# 2026-12-21 is a Monday, 12-26 a Saturday, 12-27 a Sunday. From 12-26 22:00 to 12-27 22:00 the tariff is lower with no higher block next.
PLAIN, HIGHER, BEFORE = "2026-12-27 10:30", "2026-12-21 10:30", "2026-12-21 14:30"


class HeatingCurve(unittest.TestCase):
    def water(self, when=PLAIN, **kw):
        h = House(when, **kw)
        h.run()
        return h.v["water"]

    def idle(self, **kw):
        return all(House(PLAIN, **kw).render(c["value_template"], {}) for c in IDLE["conditions"])

    def test_the_log_gives_the_age_of_the_last_room_report(self):
        h = House(PLAIN)
        h.run()
        self.assertIn("read 5 min ago", h.v["log"])

    def test_water_follows_the_line_and_never_goes_under_the_mild_water(self):
        for out, water in ((-15, 52.5), (-5, 46.5), (0, 43.5), (5, 40.5), (9, 38.1), (10, 38), (16, 38)):
            self.assertAlmostEqual(self.water(out=out), water, msg=out)

    def test_p23_gives_that_water_at_the_live_slope(self):
        for slope in (6, 7, 8):
            for out in (-10, -3, 0, 3, 5):
                h = House(PLAIN, out=out, slope=slope)
                h.run()
                self.assertLessEqual(abs(20 + slope / 10 * (int(h.s[P23]) - out) - h.v["water"]), slope / 20 + 1e-9, (slope, out))

    def test_p23_falls_as_it_gets_colder_and_stays_in_range(self):
        got = {out: House(PLAIN, out=out).run()[0][1] for out in (25, 14, 8, 3, -3)}
        self.assertEqual(got, {25: "40", 14: "36", 8: "31", 3: "30", -3: "29"})
        h = House(PLAIN, p23=20, out=-30, cold=36, cool=35, mild=30, cut=15, away="on")
        self.assertEqual(h.run(), [(P23, "0")])

    def test_tariff_shift_by_block(self):
        higher = ("2026-12-21 07:00", "2026-12-21 12:30", "2026-12-21 16:00", "2026-12-21 21:30", "2026-12-26 07:00", "2026-12-26 21:30")
        preload = ("2026-12-21 13:00", "2026-12-21 15:30", "2026-12-21 22:00", "2026-12-22 06:30", "2026-12-26 13:00", "2026-12-25 22:00",
                   "2026-12-26 06:30", "2026-12-27 22:00", "2026-12-28 00:30")
        plain = ("2026-12-26 22:00", "2026-12-27 03:30", "2026-12-27 07:00", "2026-12-27 14:30", "2026-12-27 21:30")
        for k, whens in ((-0.6, higher), (0.6, preload), (0, plain)):
            for w in whens:
                self.assertAlmostEqual(self.water(w) - 40.5, k, msg=w)

    def test_room_correction_is_proportional_and_capped(self):
        for room, k in ((24.0, 0), (23.6, 0.6), (24.4, -0.6), (21.2, 2), (26, -2), ("unavailable", 0)):
            self.assertAlmostEqual(self.water(room=room) - 40.5, k, msg=room)

    def test_the_room_aim_moves_with_the_tariff(self):
        kw = {"shift": 1.5, "swing": 0.4}
        for when, room, k in ((BEFORE, 24.0, 2.1), (BEFORE, 24.4, 1.5), (HIGHER, 24.0, -2.1), (HIGHER, 23.6, -1.5), (HIGHER, 23.0, -0.6),
                              (PLAIN, 24.0, 0), (PLAIN, 23.6, 0.6)):
            self.assertAlmostEqual(self.water(when, room=room, **kw) - 40.5, k, msg=(when, room))

    def test_corrections_reach_the_mild_water_too(self):
        self.assertAlmostEqual(self.water(BEFORE, out=12, room=23.8), 38.9)

    def test_away_heats_only_in_the_lower_tariff_and_ignores_the_room(self):
        for room in (19, 24, 26):
            self.assertEqual(House(HIGHER, p23=30, away="on", room=room).run("away"), [(P23, "0")])
            h = House(BEFORE, away="on", room=room, out=0)
            self.assertEqual((h.run(), h.v["water"]), ([(P23, "19")], 35.0))

    def test_away_off_returns_the_curve_at_once(self):
        h = House(HIGHER, p23=30, away="on")
        h.run("away")
        self.assertEqual(h.run(), [])  # already off: nothing is sent again
        h.s[AWAY] = "off"
        self.assertEqual(h.run("away"), [(P23, "30")])
        self.assertEqual(h.run(), [])

    def test_no_write_without_a_change_or_a_reading_or_a_filled_in_curve(self):
        h = House(PLAIN, p23=31)
        self.assertEqual((h.run(), "log" in h.v), ([], False))
        for kw in ({"p23": "unavailable"}, {"slope": "unknown"}, {"p22": "unavailable"}, {"out": "unavailable"}, {"cold": 35, "cool": 35}, {"cold": 40, "cool": 41},
                   {"cold": "unknown"}, {"cool": "unknown"}):
            self.assertEqual((House(PLAIN, **kw).run(), self.idle(**kw)), ([], True), kw)
        self.assertFalse(self.idle())
        for old, new in (("unavailable", "46.5"), ("46", "unknown"), ("46.5", "46.5"), (None, "46.5"), ("46", None)):
            self.assertEqual(House(PLAIN).run("helper", old, new), [])
        self.assertEqual(House(PLAIN).run("helper", "46", "46.5"), [(P23, "31")])

    def test_small_differences_are_left_but_never_the_away_stop(self):
        self.assertEqual(House(PLAIN, p23=30, out=5.2).run(), [])  # wants 30.68
        self.assertEqual(House(PLAIN, p23=30, out=6).run(), [])  # 30.88
        self.assertEqual(House(PLAIN, p23=30, out=6.5).run(), [(P23, "31")])  # 31.0
        self.assertEqual(House(PLAIN, p23=33, out=5).run(), [(P23, "31")])  # 30.6: down as well as up
        self.assertEqual(House(HIGHER, p23=16, away="on", out=-10).run(), [(P23, "0")])  # the lower-tariff value would be 16

    def test_the_curve_is_switched_on_when_it_is_off(self):
        self.assertEqual(House(HIGHER, p23=30, away="on", p22="off").run("away"), [(P23, "0"), (P22, "on")])
        self.assertEqual(House(PLAIN, p23=31, p22="off").run(), [(P22, "on")])
        self.assertEqual(House(PLAIN, p23=20, p22="off", broken=(P23,)).run(), [(P23, "31"), (P22, "on")])

    def test_a_boundary_and_an_edit_write_inside_the_tolerance(self):
        h = House("2026-12-21 15:30")
        h.run()
        self.assertEqual(h.s[P23], "31")
        h.now = h.now.replace(hour=16, minute=0)  # the shift goes from +0.6 to -0.6
        self.assertEqual(h.run("boundary"), [(P23, "30")])
        h = House(PLAIN, p23=30, out=6)  # wants 30.88
        self.assertEqual(h.run("helper", "40", "40.5"), [(P23, "31")])

    def test_nothing_is_read_before_a_queued_run_gets_its_turn(self):
        """Home Assistant renders top-level variables at the trigger, before the queue; action steps are rendered when the run starts."""
        self.assertNotIn("variables", RULE)
        self.assertEqual((RULE["mode"], ["condition" in a for a in RULE["actions"][:2]], "variables" in RULE["actions"][1]), ("queued", [True, False], True))
        self.assertNotIn("states(", str(RULE["conditions"]))

    def test_water_at_the_p23_limit(self):
        for slope, last in ((6, 10), (8, 17.5)):
            for out, short in ((last, 0), (last + 2, slope / 5)):
                h = House(PLAIN, out=out, slope=slope)
                h.run()
                self.assertAlmostEqual(h.v["water"] - (20 + slope / 10 * (int(h.s[P23]) - out)), short, msg=(slope, out))

    def test_away_heats_all_night_before_a_weekday(self):
        self.assertEqual(House("2026-12-22 03:30", away="on", out=0).run(), [(P23, "19")])

    def test_the_change_alert_excuses_only_what_the_rule_writes(self):
        def fires(entity, new="7", age=2, **s):
            h = House(PLAIN)
            h.env.globals["states"].input_datetime.heat_pump_last_ha_write.last_changed = h.now - dt.timedelta(minutes=age)
            h.s[STAMP] = "2026-12-27 10:28:00"
            h.s.update(s)
            v = {"trigger": Obj(entity_id=entity, from_state=Obj(state="6"), to_state=Obj(state=new))}
            return all(h.render(c["value_template"], v) is True for c in ALERT["conditions"])
        self.assertEqual([fires(e) for e in (P23, P22, P24, "number.heat_pump_restart_differential_p01")], [False, False, True, True])
        self.assertTrue(fires(P23, **{STAMP: "unknown"}))
        self.assertEqual((fires(P23, age=9), fires(P23, age=11), fires(P24, new="6")), (False, True, False))

    def test_the_write_scripts_stamp_first_and_write_the_right_entity(self):
        class Loader(yaml.SafeLoader):
            pass
        Loader.add_multi_constructor("!", lambda loader, tag, node: None)
        scripts = yaml.load((FILE.parent / "configuration.yaml").read_text(), Loader)["script"]
        for name, action, entity in (("heat_pump_write_p23", "number.set_value", P23), ("heat_pump_write_p22_on", "switch.turn_on", P22)):
            self.assertEqual([(a["action"], a["target"]["entity_id"]) for a in scripts[name]["sequence"]],
                             [("input_datetime.set_datetime", STAMP), (action, entity)])

    def test_a_failed_write_is_tried_again_at_the_next_run(self):
        h = House(PLAIN, broken=(P23,))
        self.assertEqual((h.run(), h.run()), ([(P23, "31")], [(P23, "31")]))

    def test_the_retry_runs_only_when_the_last_write_did_not_land(self):
        h = House(PLAIN)
        self.assertEqual(h.run("retry"), [(P23, "31")])  # stamped 2 min ago, P23 last changed an hour ago
        h = House(PLAIN)
        h.states.number.heat_pump_curve_ambient_point_p23.last_changed = h.now - dt.timedelta(minutes=2) + dt.timedelta(seconds=8)
        self.assertEqual(h.run("retry"), [])
        self.assertEqual(h.run("weather"), [(P23, "31")])

    def blocks(self, day):
        """{(wall clock, block the meters select)} at every boundary trigger of the meters, and the rule's boundary runs with their tariff sign."""
        meters, rule = {}, {}
        for at in METERS["triggers"][0]["at"]:
            low = House(f"{day} {at[:5]}").render(METERS["actions"][0]["choose"][0]["conditions"][0]["value_template"], {})
            meters[at[:2]] = "lower" if low is True else "higher"
        for at in next(t for t in RULE["triggers"] if t["id"] == "boundary")["at"]:
            h = House(f"{day} {at[:5]}")
            h.run("boundary")
            if h.v:
                rule[at[:2]] = h.v["tariff_sign"]
        return meters, rule

    def test_the_blocks_move_one_hour_later_in_summer_time(self):
        winter = {"07": -1, "13": 1, "16": -1, "22": 1}
        summer = {"08": -1, "14": 1, "17": -1, "23": 1}
        for day, sign in (("2027-03-26", winter), ("2027-03-29", summer), ("2027-10-29", summer), ("2027-11-01", winter)):
            meters, rule = self.blocks(day)
            self.assertEqual(rule, sign, day)
            for hour, block in meters.items():
                last = max((h for h in sign if h <= hour), default="22")
                self.assertEqual(block, "higher" if sign.get(last, 1) < 0 else "lower", (day, hour))

    def test_sunday_is_lower_all_day_around_both_clock_changes(self):
        for day in ("2027-03-28", "2027-10-31", "2026-12-27"):
            self.assertEqual(set(self.blocks(day)[0].values()), {"lower"}, day)

    def test_the_half_hour_run_uses_the_same_clock(self):
        for when, low in (("2027-03-29 07:30", True), ("2027-03-29 08:30", False), ("2027-03-29 22:30", False), ("2027-03-29 23:30", True), ("2026-12-28 07:30", False)):
            h = House(when)
            h.run()
            self.assertEqual(h.v["low_tariff"], low, when)
        sunday = House("2027-04-04 00:30")  # still Saturday 23:30 CET: no higher block follows, so no extra heat
        sunday.run()
        self.assertEqual(sunday.v["tariff_sign"], 0)

    def test_the_tariff_triggers_are_the_same_in_both_automations_and_the_meters_follow_a_start(self):
        self.assertEqual(METERS["triggers"][0]["at"], next(t for t in RULE["triggers"] if t["id"] == "boundary")["at"])
        self.assertEqual(METERS["triggers"][1], {"trigger": "homeassistant", "event": "start"})
        chosen, default = METERS["actions"][0]["choose"][0]["sequence"][0], METERS["actions"][0]["default"][0]
        self.assertEqual((chosen["data"]["option"], default["data"]["option"]), ("lower", "higher"))
        self.assertEqual(chosen["target"], default["target"])

    def stale(self, ages, replies):
        h = House(PLAIN)
        h.s[BUS] = replies
        for name, age in zip(("electrical_power", "compressor_frequency", "water_inlet"), ages):
            if age is not None:
                h.states[f"sensor.heat_pump_{name}_best"] = Obj(last_changed=h.now - dt.timedelta(minutes=age))
        return h.render(STALE["triggers"][0]["value_template"], {})

    def test_the_stale_alarm_is_silent_while_the_bus_answers(self):
        for minutes, replies, fires in ((46, "0", True), (46, "unavailable", True), (46, "9", True), (46, "10", False), (46, "25", False), (44, "0", False)):
            self.assertEqual(self.stale([minutes] * 3, replies), fires, (minutes, replies))
        self.assertEqual(STALE["triggers"][0]["for"], {"minutes": 5})

    def test_one_changing_reading_of_the_three_keeps_the_stale_alarm_silent(self):
        for ages in ((1, 46, 46), (46, 1, 46), (46, 46, 1)):
            self.assertEqual(self.stale(ages, "0"), False, ages)
        self.assertEqual(self.stale((None, 46, 46), "0"), True)

    def test_triggers(self):
        t = {x["id"]: x for x in RULE["triggers"]}
        self.assertEqual(set(t), {"weather", "boundary", "helper", "away", "retry"})
        self.assertEqual([(x["trigger"], x["minutes"]) for x in RULE["triggers"] if x["id"] == "retry"], [("time_pattern", 5), ("time_pattern", 35)])
        self.assertEqual((RULE["initial_state"], RULE["max"], IDLE["initial_state"]), (True, 10, True))
        self.assertEqual(IDLE["triggers"], [{"trigger": "time_pattern", "minutes": 45}])
        self.assertEqual((IDLE["actions"][:2], IDLE["actions"][2]["action"]), ([{"delay": {"minutes": 20}}, IDLE["conditions"][0]], "script.heat_pump_notify"))
        self.assertEqual((t["weather"]["trigger"], t["weather"]["minutes"]), ("time_pattern", 30))
        self.assertEqual(t["helper"]["for"], {"seconds": 5})
        self.assertEqual(t["boundary"]["at"], [f"{h:02d}:00:00" for h in (7, 8, 13, 14, 16, 17, 22, 23)])
        self.assertEqual(set(t["helper"]["entity_id"]), {COLD, COOL, MILD, SHIFT, TARGET, SWING, CUT, P24})
        self.assertEqual([(x["from"], x["to"]) for x in RULE["triggers"] if x["id"] == "away"], [("off", "on"), ("on", "off")])

    def test_every_helper_exists_and_nothing_of_the_old_rule_is_left(self):
        conf = (FILE.parent / "configuration.yaml").read_text()
        dash = (FILE.parent / "heatpump_dashboard.yaml").read_text()
        low = {n: int(conf.split("\n  " + e.split(".")[1] + ":\n")[1].split("min: ")[1].split()[0]) for n, e in (("cold", COLD), ("cool", COOL))}
        self.assertLessEqual(low["cold"], low["cool"])  # new helpers start at their minimum: the rule must stay idle
        for e in (COLD, COOL, MILD, SHIFT, TARGET, SWING, CUT, AWAY):
            self.assertIn("\n  " + e.split(".")[1] + ":\n", conf)
            self.assertIn(e, dash)
        for old in ("mild_floor", "mild_target_floor", "tariff_p23_base", "tariff_p23_raise", "room_high", "room_low", "trim_ambient_max", "away_p23",
                    "write_p05", "write_p22:"):
            self.assertFalse(old in conf + dash + FILE.read_text(), old)


def load(path):
    """Recorder rows as (first ts, last ts, value at a time)."""
    rows = [ln.strip().split("|") for ln in open(path)]
    rows = [(int(float(t)), float(v)) for t, v in rows if v not in ("", "unknown", "unavailable")]
    keys = [t for t, _ in rows]
    return keys[0], keys[-1], lambda t: rows[max(0, bisect.bisect_right(keys, t) - 1)][1]


def replay(outdoor, room, slope=8, shift=0.6, swing=0):
    """The rule over the record, a run at every scheduled time. The room is the recorded one: its answer to the new water is not in it.
    Heat share: 0.097 kW x (water - 1 K - room)^1.3 (radiator constant, configuration plan), weekdays only; compare settings, not days."""
    first, end, out_at = load(outdoor)
    first_room, _, room_at = load(room)
    start = max(first, first_room) // 3600 * 3600 + 3600
    h, writes, days, regions = House(PLAIN, slope=slope, shift=shift, swing=swing), 0, {}, {}
    heat = {True: 0.0, False: 0.0}
    for t in range(start, end, 120):
        h.now = now = dt.datetime.fromtimestamp(t, CET)
        h.s[OUT], h.s[ROOM] = str(out_at(t)), str(room_at(t))
        if now.minute == 30 or (now.minute == 0 and now.hour in (7, 13, 16, 22)) or t == start:
            n = len(h.run("boundary" if now.minute == 0 else "weather"))
            writes += n
            days[now.date()] = days.get(now.date(), 0) + n
        if now.minute % 10 == 0:
            p23 = h.s[P23]
            h.run()  # what the rule wants at this minute; its write is undone
            h.s[P23] = p23
            if now.weekday() < 5:
                heat[h.v["low_tariff"]] += max(20 + float(slope) / 10 * (int(p23) - out_at(t)) - 1 - room_at(t), 0) ** 1.3
            region = "under 8 C" if out_at(t) < 8 else "8 C and over"
            regions.setdefault(region, []).append(20 + float(slope) / 10 * (int(p23) - out_at(t)) - h.v["water"])
    print(f"slope {slope}, shift {shift}, swing {swing}: {100 * heat[True] / sum(heat.values()):.1f} % of the weekday heat in the lower tariff; {(end - start) / 86400:.1f} days, {writes} writes, {writes * 86400 / (end - start):.1f} a day, most in one day {max(days.values())}")
    for name, e in sorted(regions.items(), reverse=True):
        print(f"{name:13} {len(e) / 6:4.0f} h: water minus wanted {sum(e) / len(e):+.2f} K on average, over 1 K off "
              f"{100 * sum(abs(x) > 1 for x in e) / len(e):.0f} % of the time, worst {min(e):+.1f} / {max(e):+.1f} K")


if __name__ == "__main__":
    replay(*REPLAY) if REPLAY else unittest.main()
