"""Runs the real heating rule from config/heatpump_automations.yaml against a simulated clock, forecast, room and pump.

Run: uv run --with jinja2 --with pyyaml python tools/test_heating_rule.py [path to the automations file]
It renders templates as Home Assistant does (text, stripped, then read as a literal) and supports the action types the rule uses.
It does not prove Home Assistant's own trigger handling: the first scheduled run is still read back in the log.
"""
import ast
import datetime as dt
import pathlib
import statistics
import sys
import unittest

import jinja2
import yaml

FILE = pathlib.Path(sys.argv.pop(1)) if len(sys.argv) > 1 else (
    pathlib.Path(__file__).resolve().parents[1] / "config/heatpump_automations.yaml")
CET = dt.timezone(dt.timedelta(hours=1))
P23, P24, P05 = ("number.heat_pump_" + n for n in ("curve_ambient_point_p23", "curve_slope_p24", "heating_target"))
P22, ROOM = "switch.heat_pump_heating_curve_p22", "sensor.wifi_t_h_temperature"
AWAY, FLOOR_ON = "input_boolean.heat_pump_away", "input_boolean.heat_pump_mild_floor_enabled"
WRITES = {"script.heat_pump_write_p23": P23, "script.heat_pump_write_p05": P05, "script.heat_pump_write_p22": P22}
RULE = next(a for a in yaml.safe_load(FILE.read_text()) if a["id"] == "heat_pump_tariff_p23_schedule")


class Obj:
    def __init__(self, **kw):
        self.__dict__.update(kw)


class House:
    """when: 'YYYY-MM-DD HH:MM'; temps: hourly forecast from `when`, or None for a failed call; broken: entities whose write fails."""

    def __init__(self, when, temps=(5,) * 24, broken=(), **states):
        self.now = dt.datetime.strptime(when, "%Y-%m-%d %H:%M").replace(tzinfo=CET)
        self.temps, self.broken, self.writes = temps, broken, []
        n = "input_number.heat_pump_"
        self.s = {P23: "38", P24: "6", P05: "44", P22: "on", ROOM: "24.0", AWAY: "off", FLOOR_ON: "off", "sensor.heat_pump_ambient_best": "5",
                  n + "tariff_p23_base": "38.0", n + "tariff_p23_raise": "2.0", n + "room_high": "24.3", n + "room_low": "23.8",
                  n + "trim_ambient_max": "3.0", n + "away_p23": "25.0", n + "mild_target_floor": "38.0"}
        names = {"p23": P23, "p05": P05, "p22": P22, "room": ROOM, "away": AWAY, "floor": FLOOR_ON}
        self.s.update({names[k]: str(v) for k, v in states.items()})

        def to_float(v, default=jinja2.Undefined):
            try:
                return float(v)
            except (TypeError, ValueError):
                if default is jinja2.Undefined:
                    raise
                return default
        env = self.env = jinja2.Environment(undefined=jinja2.StrictUndefined)
        env.filters.update(float=to_float, int=lambda v, d=jinja2.Undefined: d if (f := to_float(v, d)) is d else int(f), average=statistics.mean)
        states_fn = lambda e: self.s.get(e, "unknown")
        lookup = type("States", (), {"__call__": lambda _s, e: states_fn(e)})()
        lookup.sensor = Obj(wifi_t_h_temperature=Obj(last_reported=self.now, last_updated=self.now))
        env.globals.update(states=lookup, now=lambda: self.now, timedelta=dt.timedelta, as_datetime=dt.datetime.fromisoformat,
                           is_state=lambda e, v: states_fn(e) == v, has_value=lambda e: states_fn(e) not in ("unknown", "unavailable"),
                           state_attr=lambda e, a: {"min": 0, "max": 40}[a])

    def render(self, text, v):
        out = self.env.from_string(text).render(**v).strip()
        try:
            return ast.literal_eval(out)
        except (ValueError, SyntaxError):
            return out

    def run(self, trigger="boundary", old=None, new=None):
        self.writes = []
        state = lambda x: None if x is None else Obj(state=x)
        v = {"trigger": Obj(id=trigger, from_state=state(old), to_state=state(new))}
        if not all(self.render(c["value_template"], v) is True for c in RULE["conditions"]):
            return self.writes
        for k, t in RULE["variables"].items():
            v[k] = self.render(t, v)
        self.act(RULE["actions"], v)
        self.v = v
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
            elif a["action"] == "weather.get_forecasts":
                assert a["continue_on_error"]
                if self.temps is not None:
                    v["fc"] = {"weather.home": {"forecast": [
                        {"datetime": (self.now.replace(minute=0) + dt.timedelta(hours=i)).isoformat(), "temperature": t} for i, t in enumerate(self.temps)]}}
            elif a["action"] in WRITES:
                assert a["continue_on_error"]
                entity = WRITES[a["action"]]
                value = str(self.render(str(next(iter(a["data"].values()))), v))
                self.writes.append((entity, value))
                if entity not in self.broken:
                    self.s[entity] = value
            elif a["action"] == "logbook.log":
                v["log"] = self.render(a["data"]["message"], v)
            else:
                raise AssertionError(f"unsupported action {a}")


# 2026-12-21 is a Monday, 12-26 a Saturday, 12-27 a Sunday
class HeatingRule(unittest.TestCase):
    def p23_at(self, when, **kw):
        h = House(when, p23=1, **kw)
        h.run()
        return int(h.s[P23])

    def test_away_heats_only_in_the_lower_tariff(self):
        expected = {"2026-12-21 07:00": 0, "2026-12-21 13:00": 25, "2026-12-21 16:00": 0, "2026-12-21 22:00": 25, "2026-12-22 03:00": 25,
                    "2026-12-26 07:00": 0, "2026-12-26 13:00": 25, "2026-12-26 22:00": 25,
                    "2026-12-27 07:00": 25, "2026-12-27 16:00": 25, "2026-12-28 03:00": 25}
        for room in (24.0, 19.0, 25.0):
            self.assertEqual({w: self.p23_at(w, away="on", room=room, temps=(0,) * 24) for w in expected}, expected)

    def test_home_values_by_block_and_room(self):
        expected = {"2026-12-21 07:00": 38, "2026-12-21 13:00": 40, "2026-12-21 16:00": 38, "2026-12-21 22:00": 40,
                    "2026-12-26 13:00": 40, "2026-12-26 22:00": 38, "2026-12-27 07:00": 38, "2026-12-27 22:00": 40}
        self.assertEqual({w: self.p23_at(w) for w in expected}, expected)
        self.assertEqual(self.p23_at("2026-12-21 07:00", room=23.7), 40)
        h = House("2026-12-21 07:00", room=23.0)
        h.s["input_number.heat_pump_tariff_p23_base"] = "39.0"
        self.assertEqual(h.run(), [(P23, "40")])  # 41 is over the entity's maximum
        self.assertEqual(self.p23_at("2026-12-21 07:00", room=24.3, temps=(2,) * 24), 37)
        self.assertEqual(self.p23_at("2026-12-21 07:00", room=24.3, temps=(8,) * 24), 38)

    def test_away_on_and_off_in_a_higher_block(self):
        h = House("2026-12-21 10:20", p23=40, room=23.0)
        h.s[AWAY] = "on"
        self.assertEqual(h.run("away"), [(P23, "0")])
        h.s[AWAY] = "off"
        self.assertEqual(h.run("away"), [(P23, "40")])

    def test_away_turns_the_curve_back_on_when_the_floor_held_it_off(self):
        h = House("2026-12-21 10:20", temps=(12,) * 24, p22="off", p05=38, floor="on", away="on")
        self.assertEqual(h.run("away"), [(P23, "0"), (P22, "on")])
        h = House("2026-12-21 10:20", temps=(12,) * 24, p22="off", p05=38, floor="on", away="on", broken=(P23,))
        h.run("away")
        self.assertEqual(h.s[P22], "on")

    def test_away_needs_the_curve_even_with_the_floor_off(self):
        self.assertEqual(House("2026-12-21 10:20", p22="off", away="on").run("away"), [(P23, "0"), (P22, "on")])

    def test_floor_is_off_by_default_and_leaves_the_curve_alone(self):
        self.assertEqual(House("2026-12-21 07:00", temps=(15,) * 24).run(), [])
        self.assertEqual(House("2026-12-21 07:00", temps=(15,) * 24, p22="off").run(), [])

    def test_floor_writes_the_target_first_then_the_curve_off(self):
        h = House("2026-12-21 07:00", temps=(12,) * 24, floor="on")
        self.assertEqual(h.run(), [(P05, "38"), (P22, "off")])
        self.assertEqual(h.run(), [])
        h.temps = (3,) * 24
        self.assertEqual(h.run(), [(P22, "on")])

    def test_floor_keeps_the_curve_when_one_hour_needs_more_or_the_room_is_warm_or_the_forecast_is_missing(self):
        for kw in ({"temps": (12, 12, 12, 7, 12, 12)}, {"temps": (12,) * 24, "room": 24.4}, {"temps": None}):
            self.assertEqual(House("2026-12-21 07:00", floor="on", **kw).run(), [])

    def test_unconfirmed_target_never_turns_the_curve_off(self):
        self.assertEqual(House("2026-12-21 07:00", temps=(12,) * 24, floor="on", broken=(P05,)).run(), [(P05, "38")])

    def test_switching_the_floor_off_returns_the_curve(self):
        self.assertEqual(House("2026-12-21 10:00", temps=(12,) * 24, p22="off", p05=38).run("floor"), [(P22, "on")])

    def test_no_write_without_a_change_or_a_reading(self):
        self.assertEqual(House("2026-12-21 07:00").run(), [])
        self.assertEqual(House("2026-12-21 13:00", p23="unavailable").run(), [])
        self.assertEqual(House("2026-12-21 13:00").run("helper", "unavailable", "38.0"), [])
        self.assertEqual(House("2026-12-21 13:00").run("helper", "37.0", "38.0"), [(P23, "40")])

    def test_triggers_are_the_boundaries_edits_and_real_switches(self):
        self.assertEqual({t["trigger"] for t in RULE["triggers"]}, {"time", "state"})
        self.assertTrue(all("from" in t and "to" in t for t in RULE["triggers"] if t.get("id") in ("away", "floor")))


if __name__ == "__main__":
    unittest.main()
