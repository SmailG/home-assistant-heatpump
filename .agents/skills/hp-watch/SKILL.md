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
2. **Windows** (after a defrost onset superheat reads 23–36 K, margin 2 K, valve 450–550, also at 0 Hz; after a start the margin is 0–4 K):
   discharge and superheat need the compressor on and are blind for 20 min after a defrost onset; the standby-park bound acts 2 to 8 min after a start; the fault code always acts, the defrost count on every minute that can be judged; the discharge − outlet margin is also blind for 20 min after a start. A sun-heated probe (the old position, until 12-08 12:54; the shaded position reads right in sun, 12-31) drives the P14 defrost rule: an onsets bound must not count daytime defrosts at a
   probe reading above the band under test.
3. **Two consecutive reads** for a value bound; the fault code acts on one.

## Prove, then arm

```bash
bash tools/test_param_watch.sh                                                     # after any change to the script, with the case for the change
bash tools/hp_deploy.sh tools                                                      # installs script, helpers and unit; not while a watch is recorded (`status`): it would resume with an unproven script
# after any change to the script: the whole recorded span; a pass is exit 0 (a "NOT A PROOF" prints 0 revert episodes too). A revert on normal operation: the bound is wrong, not the pump
bash tools/hp_replay.sh copy <scratch>/rec.db                                       # once per proof; read-only on the Odroid
bash tools/hp_replay.sh run <scratch>/rec.db "<CET>" "<CET>" GROUP INDEX REVERT_STORED   # in the background; `stop` ends it, a rerun goes on
ssh odroid 'cd /srv/nvme/docker-apps/homeassistant/tools && LOCAL=1 LABEL=<code> bash param_watch.sh GROUP INDEX REVERT_STORED arm 24'
ssh odroid 'cd /srv/nvme/docker-apps/homeassistant/tools && LOCAL=1 bash param_watch.sh status'
```

- `arm` refuses unless the selftest passes, two recorded instants decide "none" on good data (`QUIET_AT`) and a recorded defrost cluster fires (`FIRE_AT`). The
  recorder keeps 60 days: when it says an instant is not good data, pick a newer one and change the default in the script.
- Good only when it prints the "armed: … reads N now" line and the end time. It is named in the timeline row of the write it guards, and armed before the
  first start that can exercise the change.
- To re-prove a late edit that can only change some minutes (for example those with a missing reading), list those minutes from the copy and run
  `hp_replay.sh run` over a short span round each, once with `WATCHER=<old copy>` and once with the new script; the decisions must match. It proves
  only what the edit cannot reach, so say which minutes and why in the findings entry (12-26: 6 minutes).
- A replay at two chosen instants is not a proof: the 12-08 09:50 watcher passed one and reverted falsely twice. Hence `history` after a change.
- It resumes after the 05:00 reboot by itself. It tells Home Assistant (persistent notification) when it is armed, when it reverted, when a revert does not land, when it cannot
  resume, when it has been blind for 30 min, when the watch ends after 30 min or more blind or while not guarding, and when the owner changed the parameter meanwhile (seen at a revert or a
  resume, not at once). **A normal end sends nothing**, it is only in the log: read `status`, silence is not guarding.
- `stop` ends the watch and writes nothing to the pump. A Monitor expires after 30 min and cannot write: it never guards a write.

## When a watcher fires

Read the raw rows at the instant (`hp_analyse.py raw`) before believing it. If the pump was fine, the bound was wrong: fix it, re-prove
(selftest, replays, history), re-write the parameter with the whole-set diff, add timeline rows for the revert and the re-write, and
record the false revert in the findings. If the pump was not fine, the revert stands and the owner decides what comes next.

## Waiters

Use `tools/hp_wait.sh` (events: run-end, run-start, defrost, ge SENSOR V, le SENSOR V, fault, data-after "YYYY-MM-DD HH:MM"; `SINCE=`, `TIMEOUT_MIN=`, `LOCAL=1`). It detects
transitions and first crossings, never "two equal rows" (which cannot exist in a change-only recorder: the 12-07 waiter never fired).
Run `bash tools/hp_wait.sh test` first: it finds recorded instants and must not find events in spans that have none. A waiter is
read-only; it reports, the session acts.
