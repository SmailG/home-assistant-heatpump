---
name: hp-write
description: Protocol for any write to the heat pump (user parameter, factory parameter, frequency mode, power switch). Use before every write, when asked to change a setting, and when a reviewer or the owner proposes a change.
---

# Writing to the pump

## Decide

1. **The owner decides every device change.** A standing go covers exactly what it named (the 08:42 go covered the reviewed design § 7, not
   a bound removal or a second factory write the same night). **A revert is itself a write** and needs the same go, unless a watcher's
   bound or the agreed fallback already covers it. When in doubt, report and wait.
2. **One change a night** unless the owner widens it; two changes in one window cannot be told apart afterwards. When the owner does widen it
   (12-16: A16 and R08 within five minutes), name before the second write the group neither change touches, which is the only control
   left (band 01 for the speed step), and the observable each is judged on (A16 on the floor phase, R08 on the boost).
3. **Groups:** DP 118 user parameters by `tools/param_write.py`; DP 119–123 only as an owner-requested test, by cloud, with the whole-set
   diff; **DP 124 never by cloud** (every cloud write sets [1] from 5 to 16, display-only repair); **DP 125 never**. Valve openings are
   stored at half the displayed value. Confirm an index by a change test before relying on it (band 04 target superheat = DP 121[9] ✔).
4. **Name the failure path** of the change and what bounds it (`/hp-watch`), and write the predictions for both outcomes into the findings
   before the write.

## Write

```bash
printf "%s,<code>,<value>,<why; owner go HH:MM>\n" "$(date +"%Y-%m-%d %H:%M")" >> docs/heatpump_param_timeline.csv   # row FIRST
ssh odroid 'docker exec -i homeassistant python3 - parameter_group_N <index> <value>' < tools/param_write.py            # before / landed / after, SIDE EFFECTS
ssh odroid 'docker exec -i homeassistant python3 - smart|mute|strong' < tools/mode_write.py                              # DP 2
ssh odroid 'docker exec -i homeassistant python3 - on|off' < tools/power_write.py                                        # DP 1 (stops the circulation pump too)
```

- **No DP 118 write within 2 min of the full or half hour:** the heating curve writes P23 then, and both send the whole array, so one can undo the other (12-27). A
  changed P23 in the diff is the curve's.
- A side effect in the diff is reported before anything else is written.
- Read the pump's state at the write from `raw` (off period, boost, floor) and record it; a write in an off period acts at the next start,
  and a band's opening acts only at a start in that band (the probe at the start instant decides the band; −5 or colder = 04).
- A watcher is armed before the first start that can exercise the change (`/hp-watch`); a write made from the display or the app is followed
  by a full shadow read diffed against the last snapshot.

## Record

Findings entry (what, why, prediction, the pump's state), CLAUDE.md state bullet (live table and pending line), design doc or plan item,
reference doc live value, commit (documents are not deployed; a changed `config/` file is, with `bash tools/hp_deploy.sh config`). The report to the owner names the write with the parameter's full name and the
code in brackets, the pump's state, the watcher, and the one-line undo.
