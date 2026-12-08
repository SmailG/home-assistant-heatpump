# Editing a watcher or waiter script

Loads every session (no `paths`): the scripts are edited with shell commands, which do not trigger a path-scoped rule (code.claude.com/docs/en/memory § Path-specific rules).

- `decide()` and `selftest()` change together; a bound added or changed gets its selftest cases (fire, no-fire, inside each blind window).
- After any edit: `selftest`, the dry replays (a recorded defrost, a recorded start, the forced must-fire instant) and a `history` run over
  the whole recorded span on the Odroid with 0 revert episodes on normal operation. The checklist is `.claude/skills/hp-watch/SKILL.md`.
- Never overwrite the copy running on the Odroid (bash reads a script as it executes); deploy under a new name or after the run ends.
- The recorder stores rows only on change: detect transitions and first crossings, never equal consecutive rows.
- `date -j -f "%Y-%m-%d %H:%M"` (macOS) fills the seconds from the clock; `date -d` (Linux) reads :00. Keep both forms.
- These scripts are read-only on the recorder except the one revert write, which always reads back and retries.
