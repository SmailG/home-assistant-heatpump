# Editing a watcher or waiter script

Loads every session (no `paths`): the scripts are edited with shell commands, which do not trigger a path-scoped rule (code.claude.com/docs/en/memory § Path-specific rules).

- `decide()` and `selftest()` change together; a bound added or changed gets its selftest cases (fire, no-fire, inside each blind window).
- After any edit: `selftest`, the dry replays (a recorded defrost, a recorded start, the forced must-fire instant) and a `history` run over
  the whole recorded span (`tools/hp_replay.sh`) with 0 revert episodes on normal operation. The checklist is `.claude/skills/hp-watch/SKILL.md`.
- **A change to a script that can write to the pump gets an independent review before it is armed or deployed** (owner, 2026-12-25: "launch a
  review against its code, I want it bug free"): the reviews of 12-25 and 12-26 each found serious faults in scripts whose own tests passed (findings 12-25 06:04, 12-26 13:59).
- `bash tools/test_param_watch.sh` covers the live path, the resume after a reboot and `arm`; a new branch gets its case and a killed mutant (`tools/mutate.py`). Its stub `ssh`
  fails the case that calls it: no test may reach the Odroid (12-26: a mutant without the `LOCAL` check ran 20 s against it).
- Install with `bash tools/hp_deploy.sh tools` (replaced by rename, same name), never by copying over the running file.
- The recorder stores rows only on change: detect transitions and first crossings, never equal consecutive rows.
- `date -j -f "%Y-%m-%d %H:%M"` (macOS) fills the seconds from the clock; `date -d` (Linux) reads :00. Keep both forms.
- These scripts only read the recorder; their one write is the revert to the pump, which always reads back and retries.
