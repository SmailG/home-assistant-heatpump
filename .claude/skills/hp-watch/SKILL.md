---
name: hp-watch
description: Design, prove and arm a staged watcher (automatic revert on bounds) or a waiter (wait for a run end, a start, a threshold) on the heat pump's recorder. Use before arming any watcher or waiter, when a bound is proposed by a review, and when a watcher has fired.
---

# Watchers and waiters on the heat pump

The recorder stores a state row only on change. A watcher reads it once a minute and reverts one parameter when a bound is crossed;
a waiter reports one event. Both have failed in this project in ways that read as success, so each step below exists because of a
recorded failure (findings 12-08 09:50, 11:10; `.claude/rules/watchers-arming.md`).

## Before writing a bound

1. **Name the failure path of THIS change** that the bound alone stops, in the change's direction. A closing valve step raises the
   discharge margin, so "discharge − outlet < 5 K" could only fire on the baseline (it did: 121 episodes in 107 starts). No path, no bound.
2. **Windows:** every bound except the fault code is blind for 20 min after a defrost onset (superheat reads 23–36 K, margin 2 K, valve
   450–550, also at 0 Hz) and for 20 min after a compressor start (the discharge gas is cold: margin 0–4 K), and is gated on the
   compressor running. A sun-heated probe (the old position, until 12-08 12:54; the shaded position is not yet characterised) drives the P14 defrost rule: an onsets bound must not count daytime defrosts at a
   probe reading above the band under test.
3. **Two consecutive reads** for a value bound; the fault code acts on one.

## Prove, then arm (every item, every time)

```bash
bash tools/param_watch.sh GROUP INDEX REVERT_STORED selftest                       # predicates on fixed values
bash tools/test_param_watch.sh                                                     # end to end on a stub recorder and cloud (about 10 s); after any edit
AT="<CET defrost>" DRY=1 bash tools/param_watch.sh GROUP INDEX REVERT_STORED replay # must print "decision: none"
AT="<CET start>"   DRY=1 bash tools/param_watch.sh ... replay                        # must print "decision: none"
ONSET_WINDOW=18000 AT="2026-12-05 00:05" DRY=1 bash tools/param_watch.sh ... replay  # must print a REVERT (the must-fire control)
# then on the Odroid, the whole recorded span; 0 revert episodes on normal operation or the bound is wrong, not the pump:
ssh odroid 'cd /srv/nvme/docker-apps/homeassistant/tools && LOCAL=1 FROM="<CET>" TO="<CET>" nohup bash param_watch.sh ... history > logs/history_<name>.log 2>&1 &'
```

- A replay at two chosen instants is not a proof: the 12-08 09:50 watcher passed one and reverted falsely twice.
- Run the watcher **on the Odroid** (`LOCAL=1`, copy `param_write.py` and `shadow_read.py` next to it). The ZeroTier link from the Mac
  dropped three times on 12-07 and twice on the morning of 12-08 while the Odroid ran on; the Mac sleeps. Detach with `( nohup cmd >/dev/null 2>&1 & )`: macOS has no `setsid`.
- After arming, read the first lines of its log: "armed: ... reads N now". "NOT ARMED" names what is missing.
- One watcher at a time on the device. It is armed before the first start that can exercise the change, and it is named in the
  timeline row of the write. A Monitor expires after 30 min and cannot write: it never guards a write.
- Never overwrite a running watcher's file on the Odroid (bash reads a script as it executes); deploy under a new name or after it ends.

## When a watcher fires

Read the raw rows at the instant (`hp_analyse.py raw`) before believing it. If the pump was fine, the bound was wrong: fix it, re-prove
(selftest, replays, history), re-write the parameter with the whole-set diff, add timeline rows for the revert and the re-write, and
record the false revert in the findings. If the pump was not fine, the revert stands and the owner decides what comes next.

## Waiters

Use `tools/hp_wait.sh` (events: run-end, run-start, ge SENSOR V, le SENSOR V, fault; `SINCE=`, `TIMEOUT_MIN=`, `LOCAL=1`). It detects
transitions and first crossings, never "two equal rows" (which cannot exist in a change-only recorder: the 12-07 waiter never fired).
Run `bash tools/hp_wait.sh test` first: it finds recorded instants and must not find events in spans that have none. A waiter is
read-only; it reports, the session acts.
