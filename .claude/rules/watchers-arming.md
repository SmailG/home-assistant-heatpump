# Arming a watcher or a waiter

Applies to every session: a watcher is armed through `ssh`, so this rule has no `paths` (`watchers.md` covers editing the scripts). The
checklist is `.claude/skills/hp-watch/SKILL.md`; use `/hp-watch` before arming any watcher or waiter.

## Where it runs

- **A staged watcher runs ON THE ODROID with `LOCAL=1`, never on the Mac:** the ZeroTier link dropped three times on 12-07 and twice on the
  morning of 12-08 while the Odroid ran on, and the Mac sleeps.
- **Arm with `param_watch.sh GROUP INDEX REVERT_STORED arm HOURS`, never with a bare `nohup`** (12-26): it runs the selftest and the three replays, starts the
  one systemd user unit (`hp-watch.service`) and reads back "armed". The unit goes on with the watch after the 05:00 reboot (odd days, root cron) until its
  end time and finishes a revert the reboot interrupted. Before 12-26 a reboot ended every watcher (A16 12-17 04:38, A42 12-19 04:34).
- **`tools/` is not synced: `bash tools/hp_deploy.sh tools` installs it** (watcher, helpers, unit) in `/srv/nvme/docker-apps/homeassistant/tools/`, always
  under the same names; logs land in `tools/logs/` there. A copy under another name (`_v5`, `_v6`) left the old, faulty script under the name the docs use.
- **One watcher at a time on the device:** two watchers each read the other's revert as a side effect (findings 12-05 18:23); the lock refuses a second one.
  Never write into a running watcher's file (bash reads a script as it executes): `hp_deploy.sh` replaces it by rename.
- **What is running: `param_watch.sh status`** (it sees the unit only, not a copy started by hand: `ps -eo pid,args | grep "[b]ash param_watch"`). A `pgrep -f` over ssh matches its own command line (12-26: it stopped an arming that way).
- **A long `history` replay runs on the Mac through `tools/hp_replay.sh`** (a copy of the recorder, 2 parts at background priority), never as hand-started parts (12-26: they overloaded the Mac).
- **Never `pkill -f` with a pattern that matches your own ssh command.**
- **Watcher and test logs kept in the repo live in `logs/`:** `config/*.log` is gitignored (findings 12-07 10:20).
- **A Monitor expires after 30 min and cannot write, so it never guards a write.**

## Before arming

- `arm` runs `selftest`, the dry `replay` at a recorded defrost, a recorded start and the forced must-fire instant. After any change to the script, `history`
  over the whole recorded span with 0 revert episodes comes first (commands: the skill); `arm` does not run it.
- **A bound that fires on normal operation in that replay is demoted or dropped, never kept with a wider window.**
- Before a waiter: `bash tools/hp_wait.sh test`, which proves it on recorded instants.

## What a watcher does

- It reverts the last change first. Discharge and superheat need the compressor on and are blind for 20 min after a defrost onset; the standby-park bound acts 2 to 8 min after a start; the fault code always acts,
  the defrost count on every minute that can be judged (`judge()`, `decide()`). A missing reading switches off only the bounds that need it and is logged as a failed poll.
- **The recorder stores a state row only on change:** a waiter for two equal consecutive rows never fires. Detect transitions and first
  crossings.
- **An HA template trigger's `for:` resets on any momentary false:** replay a notification rule on the raw state rows, not on the 30 s grid.

What triggered this: `docs/heatpump_findings_2026-12-04_cycling.md` entries 2026-12-08 09:50 and 11:10 (two false reverts; 121 fire
episodes over 107 starts), 2026-12-07 22:45 (the waiter that never fired, "Instrument lesson"); `docs/heatpump_potential_optimisations.md` § What a valve or
frequency test identifies.
