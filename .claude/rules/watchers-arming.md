# Arming a watcher or a waiter

Applies to every session: a watcher is armed through `ssh`, so this rule has no `paths` (`watchers.md` covers editing the scripts). The
checklist is `.claude/skills/hp-watch/SKILL.md`; use `/hp-watch` before arming any watcher or waiter.

## Where it runs

- **A staged watcher runs ON THE ODROID with `LOCAL=1`, never on the Mac:** the ZeroTier link dropped three times on 12-07 and twice on the
  morning of 12-08 while the Odroid ran on, and the Mac sleeps.
- **The Odroid reboots at 05:00 on odd days (root cron) and a watcher does not survive it:** arm it right after an odd-day reboot, or arm it again
  after the reboot and read the log's last line before saying it ran its span (A16 ended 12-17 04:38, A42 12-19 04:34; neither ran its 24 h).
- **`tools/` is not synced.** Copy `param_watch.sh` (and its wrapper `a18_watch.sh`), `param_write.py` and `shadow_read.py` to
  `/srv/nvme/docker-apps/homeassistant/tools/`; logs land in `tools/logs/` there.
- **One watcher at a time on the device:** two watchers each read the other's revert as a side effect (findings 12-05 18:23). Never overwrite a running watcher's file (bash reads a script as it executes): deploy under a new
  name or after the run ends.
- **Detach on macOS with `( nohup cmd >/dev/null 2>&1 & )`** (no `setsid`).
- **Never `pkill -f` with a pattern that matches your own ssh command.**
- **Watcher and test logs kept in the repo live in `logs/`:** `config/*.log` is gitignored (findings 12-07 10:20).
- **A Monitor expires after 30 min and cannot write, so it never guards a write.**

## Before arming

- Run `selftest`, then the dry `replay` at a recorded defrost, a recorded start and the forced must-fire instant, then `history` over the
  whole recorded span on the Odroid with 0 revert episodes (commands: the skill).
- **A bound that fires on normal operation in that replay is demoted or dropped, never kept with a wider window.**
- Before a waiter: `bash tools/hp_wait.sh test`, which proves it on recorded instants.

## What a watcher does

- It reverts the last change first, excludes the 20 min after a defrost onset on every bound except the fault code, gates on the compressor
  running, and logs a failed poll instead of deciding on empty values.
- **The recorder stores a state row only on change:** a waiter for two equal consecutive rows never fires. Detect transitions and first
  crossings.
- **An HA template trigger's `for:` resets on any momentary false:** replay a notification rule on the raw state rows, not on the 30 s grid.

What triggered this: `docs/heatpump_findings_2026-12-04_cycling.md` entries 2026-12-08 09:50 and 11:10 (two false reverts; 121 fire
episodes over 107 starts), 2026-12-07 22:45 (the waiter that never fired, "Instrument lesson"); `docs/heatpump_potential_optimisations.md` § What a valve or
frequency test identifies.
