"""The Odroid half of tools/hp_health.sh, piped into the host's python3 (never installed): python3 -I - SINCE_EPOCH ROOT DISK < this file.

Reads only: files under ROOT, the recorder database (sqlite, mode=ro), `uptime`, `docker inspect` and `param_watch.sh status`. No pump contact.
Each section ends with "@@ NAME CODE" (0 nothing to look at, 1 look at it, 2 could not be read); hp_health.sh counts a section without its
line as not read. Every other line is indented, so no log text can pass for one.
"""
import datetime as dt
import json
import os
import re
import sqlite3
import subprocess
import sys
import time
import zoneinfo

OK, LOOK, UNREAD = 0, 1, 2
CET = dt.timezone(dt.timedelta(hours=1))
LOG_ZONE = "Europe/Sarajevo"  # the container's TZ (compose.yml): the log's clock
LOG_FILES = ("home-assistant.log.1", "home-assistant.log")  # Home Assistant keeps the previous run's log only
MAX_LINES = 40
SILENT_S = 600  # no state row of any entity for longer: the recorder is not writing (a normal gap is seconds)
RULE_S = 65 * 60  # the heating rule runs at half past every hour
LINE_CHARS = 500  # the reason of a failed call is at the end of its line
P23 = "number.heat_pump_curve_ambient_point_p23"
NOTIFY = "script.heat_pump_notify"
RULE_ID = "automation.heat_pump_curve_ambient_point_p23_by_tariff_block"  # its state row is rewritten at every run
UNIT_STATES = ("active", "inactive", "failed", "activating", "deactivating", "reloading")
ANSI = re.compile(r"\x1b\[[0-9;]*m")
# "2026-12-31 05:02:07.803+01:00 WARNING " (read on the Odroid 12-31); a stamp without the offset is the container's local time
STAMP = re.compile(r"^(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d)(?:\.\d+)?([+-]\d\d:\d\d)? (\w+) ")
RULE = re.compile(r"heat_pump_heating_curve|heat_pump_write_p2|Heat pump: (heating curve|write the curve|switch the heating curve)|curve_ambient_point_p23")
ENTRY = re.compile(r"^P23 (\S+) -> (\S+), reads ([^\s;:]+)(?:; curve \(P22\) was off, reads ([^\s:]+))?:")
SECRET = re.compile(r"""(?i)\b((?:\w+_)?(?:token|secret|password|passwd|key|access_id|authorization|bearer|sign))\b(?!\s+(?:invalid|expired|refused|status)\b)(["']?(?:\s*[:=]\s*|\s+)["']?(?:bearer\s+)?)[^\s"',&}]+""")
CUSTOM = "We found a custom integration"


def cet(t):
    return dt.datetime.fromtimestamp(t, CET).strftime("%m-%d %H:%M:%S")


def say(text):
    print("  " + str(text).replace("\n", "\n  "))


def mask(line):
    """A log line with anything credential-shaped blanked, then cut. Patterns, not a proof: it never reads secrets.yaml."""
    x = ANSI.sub("", line).rstrip()
    x = re.sub(r"(https?://)[^/\s'\"@]+@", r"\1***@", x)
    x = re.sub(r"(https?://[^\s'\"?]+\?)[^\s'\"]+", r"\1***", x)
    x = SECRET.sub(lambda m: m[1] + m[2] + "***", x)
    x = re.sub(r"[A-Za-z0-9+=]{16,}", lambda m: "***" if re.search(r"\d", m[0]) and re.search(r"[A-Za-z]", m[0]) else m[0], x)
    return x[:LINE_CHARS]


def run(*cmd, **kw):
    out = subprocess.run(cmd, capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL, **kw)
    if out.returncode:
        raise RuntimeError(f"{cmd[0]} exit {out.returncode}: {mask(out.stderr.strip())}")
    return out.stdout


class Ctx:
    def __init__(self, since, root, disk):
        self.since, self.root, self.disk = since, root, disk
        self.runs, self.records, self._db = None, None, None

    def q(self, sql, *args):
        if self._db is None:
            self._db = sqlite3.connect(f"file:{self.root}/config/home-assistant_v2.db?mode=ro", uri=True, timeout=10)
        return self._db.execute(sql, args).fetchall()


def host(c):
    say(run("uptime").strip())
    return OK


def home_assistant(c):
    with open(f"{c.root}/config/.HA_VERSION") as f:
        version = f.read().strip()
    state, started, restarts = run("docker", "inspect", "homeassistant", "--format", "{{.State.Status}} {{.State.StartedAt}} {{.RestartCount}}").split()
    t = dt.datetime.fromisoformat(started[:19] + "+00:00").timestamp()
    h, m = divmod(int(time.time() - t) // 60, 60)
    say(f"Home Assistant {version}; container {state}, started {cet(t)} ({h} h {m:02d} min ago), restarts by Docker {restarts}")
    return OK if state == "running" else LOOK


def recorder(c):
    """The recorder runs that reach past SINCE (times are stored as UTC text)."""
    utc = lambda s: dt.datetime.fromisoformat(s).replace(tzinfo=dt.timezone.utc).timestamp() if s else None
    rows = [(utc(s), utc(e), bad) for s, e, bad in c.q("select start, end, closed_incorrect from recorder_runs order by start")]
    if not rows:
        raise LookupError("no recorder run at all")
    c.runs = [r for r in rows if r[1] is None or r[1] >= c.since]
    status = OK
    for i, (start, end, bad) in enumerate(c.runs):
        unclean = bad or (end is None and i < len(c.runs) - 1)
        status = LOOK if unclean else status
        say(f"run from {cet(start)} to {cet(end) if end else '-'}: {'NOT CLOSED CLEANLY' if unclean else 'running' if end is None else 'closed cleanly'}")
    if rows[-1][1] is not None:
        say("no run is open: the recorder is not running")
        status = LOOK
    newest = c.q("select max(last_updated_ts) from states")[0][0]
    if newest is None:
        raise LookupError("no state row at all")
    say(f"newest state row at {cet(newest)}")
    if time.time() - newest > SILENT_S:
        say(f"NOT WRITING: no state row for {(time.time() - newest) / 60:.0f} min")
        status = LOOK
    return status


def log_records(c):
    """[(epoch, level, line)] of the stamped lines of both log files, how many files there are, how many lines, and the first of them."""
    zone, records, files, lines, first = zoneinfo.ZoneInfo(LOG_ZONE), [], 0, 0, ""
    for name in LOG_FILES:
        path = f"{c.root}/config/{name}"
        if name != LOG_FILES[-1] and not os.path.exists(path):
            continue
        files += 1
        with open(path, errors="replace") as f:
            for line in f:
                lines, first = lines + 1, first or line
                m = STAMP.match(ANSI.sub("", line))
                if m:
                    at = dt.datetime.fromisoformat(m[1] + (m[2] or ""))
                    records.append(((at if m[2] else at.replace(tzinfo=zone)).timestamp(), m[3], line))
    return records, files, lines, first


def log(c):
    records, files, lines, first = log_records(c)
    if not records:
        raise LookupError(f"no timestamped line in the log ({files} file(s), {lines} lines, the first: {mask(repr(first))[:100] if first else 'none'})")
    c.records = [(t, line) for t, level, line in records if t >= c.since and level in ("WARNING", "ERROR", "CRITICAL") and CUSTOM not in line]
    shown = [line for _, line in c.records if "gree_custom" not in line]
    say(f"{len(shown)} WARNING / ERROR lines since SINCE; gree_custom lines, counted only: {len(c.records) - len(shown)}")
    for line in shown[-MAX_LINES:]:
        say(mask(line))
    if len(shown) > MAX_LINES:
        say(f"({len(shown) - MAX_LINES} earlier lines not shown)")
    if c.runs is None:
        say("cannot read: without the recorder runs it is unknown whether these files reach back to SINCE")
        return UNREAD
    if len(c.runs) > files:
        say(f"cannot read: the log of {len(c.runs) - files} earlier Home Assistant run(s) since SINCE is gone ({files} file(s) kept)")
        return UNREAD
    return LOOK if shown else OK


def confirmed(message):
    """A logbook entry of the heating rule: did P23 read what was written, and is the curve on?"""
    m = ENTRY.match(message)
    if not m:
        return False
    try:
        same = float(m[2]) == float(m[3])
    except ValueError:
        return False
    return same and m[4] in (None, "on")


def p23_last(c):
    """(value, since when) of the newest numeric value of P23; restarts' unavailable rows do not count as a write."""
    rows = c.q("select s.state, s.last_updated_ts from states s join states_meta m using(metadata_id) where m.entity_id = ? "
               "and s.state not in ('unknown', 'unavailable') order by s.last_updated_ts desc limit 500", P23)
    if not rows:
        raise LookupError(f"no value of {P23} in the recorder")
    since = rows[0][1]
    for state, t in rows:
        if state != rows[0][0]:
            break
        since = t
    return rows[0][0], since


def heating_rule(c):
    rows = c.q("select e.time_fired_ts, d.shared_data from events e join event_types t using(event_type_id) join event_data d using(data_id) "
               "where t.event_type = 'logbook_entry' and d.shared_data like ? order by e.time_fired_ts", f"%{P23}%")
    if not rows:
        raise LookupError("no logbook entry of the heating rule in the recorder at all: a run whose write was not confirmed would not show")
    entries = [(t, json.loads(data).get("message", "")) for t, data in rows]
    recent = [(t, msg) for t, msg in entries if t >= c.since]
    failed = [(t, msg) for t, msg in recent if not confirmed(msg)]
    say(f"{len(recent)} logbook entries of the rule since SINCE; the newest of all at {cet(entries[-1][0])}")
    for t, msg in failed:
        say(f"NOT CONFIRMED {cet(t)} {mask(msg)}")
    if failed:
        say("Home Assistant did not read the new value back; the pump may have it (.claude/rules/pump-writes.md: read it on the bus)")
    value, at = p23_last(c)
    say(f"Home Assistant reads P23 {value} since {cet(at)} (its last change)")
    row = c.q("select s.state, s.last_updated_ts from states s join states_meta m using(metadata_id) where m.entity_id = ? order by s.last_updated_ts desc limit 1", RULE_ID)
    if not row:
        raise LookupError(f"no {RULE_ID} in the recorder")
    state, ran = row[0]
    stopped = state != "on" or time.time() - ran > RULE_S
    say(f"{'THE RULE DOES NOT RUN: ' if stopped else ''}automation {state}, last row at {cet(ran)}")
    if c.records is None:
        say("cannot read: the log, where a run that errored leaves its lines")
        return UNREAD
    lines = [line for _, line in c.records if RULE.search(line)]
    say(f"{len(lines)} WARNING / ERROR log lines of the rule since SINCE")
    for line in lines[-MAX_LINES:]:
        say(mask(line))
    return LOOK if failed or lines or stopped else OK


def notify(c):
    """Runs of the notify script, each with the automation that shares its context."""
    if not c.q("select 1 from states_meta where entity_id = ?", NOTIFY):
        raise LookupError(f"no {NOTIFY} in the recorder")
    runs = c.q("select s.context_id_bin, min(s.last_updated_ts) from states s join states_meta m using(metadata_id) "
               "where m.entity_id = ? and s.state = 'on' and s.last_updated_ts >= ? group by s.context_id_bin order by 2", NOTIFY, c.since)
    say(f"{len(runs)} runs of {NOTIFY} since SINCE")
    for context, t in runs:
        causes = c.q("select distinct m.entity_id from states s join states_meta m using(metadata_id) "
                     "where s.context_id_bin = ? and m.entity_id like 'automation.%'", context)
        say(f"{cet(t)} by {', '.join(x for x, in causes) or 'cause not recorded'}")
    return LOOK if runs else OK


def watcher(c):
    out = run("bash", f"{c.root}/tools/param_watch.sh", "status", env=dict(os.environ, LOCAL="1"))
    for line in out.splitlines():
        say(mask(line))
    unit = re.search(r"^unit: (\S+)$", out, re.M)
    recorded = re.search(r"^state: ", out, re.M)
    if not unit or unit[1] not in UNIT_STATES or not (recorded or "nothing is recorded" in out):
        raise LookupError("param_watch.sh status does not say what the unit does and what is watched")
    return LOOK if recorded and unit[1] != "active" else OK


def disk(c):
    s = os.statvfs(c.disk)
    say(f"{c.disk}: {s.f_bavail * s.f_frsize / 1e9:.1f} GB free of {s.f_blocks * s.f_frsize / 1e9:.1f} GB ({100 * s.f_bavail / s.f_blocks:.0f} %)")
    return OK


# in this order: the log section needs the recorder's runs, the heating rule needs the log
SECTIONS = (("host", host), ("home-assistant", home_assistant), ("recorder", recorder), ("log", log), ("heating-rule", heating_rule),
            ("notify", notify), ("watcher", watcher), ("disk", disk))


def main():
    c = Ctx(int(sys.argv[1]), sys.argv[2], sys.argv[3])
    for name, section in SECTIONS:
        print(f"== {name}")
        try:
            code = section(c)
        except Exception as e:
            say(f"cannot read: {type(e).__name__}: {mask(str(e))}")
            code = UNREAD
        print(f"@@ {name} {code}", flush=True)


if __name__ == "__main__":
    main()
