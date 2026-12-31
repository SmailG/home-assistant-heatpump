# Writing to the pump

Applies to every session: a write goes out through `ssh`, not through a file edit, so this rule has no `paths`. The step-by-step protocol is
`.claude/skills/hp-write/SKILL.md`; use `/hp-write` before any write.

## Who decides

- **Every device change is the owner's decision.** A recommendation stays a recommendation until the owner says go; the decision is a quoted
  owner sentence in `docs/heatpump_param_timeline.csv`. A standing go covers exactly what it named. A revert is itself a write.
- **One parameter write a night**, so each effect is attributable, and the observable that judges each write is named before the next one
  (`docs/heatpump_band_design_2026-12-08.md` § 7).
- **Every parameter change, cloud or display, gets a row in `docs/heatpump_param_timeline.csv` first.** The heating curve's own hourly P23 writes are the exception (owner, 2026-12-26 17:38): the timeline gets the switch-over and each change of a curve helper (`ha_curve` = the next number); Home Assistant's recorder holds every P23 write. `hp_analyse.py` reads the keys
  case-insensitively (`P23` and `p23` are one parameter).

## Never

- **Never set a held speed whose held frequency sits on or within 1 Hz of the compressor's natural frequencies 15.3 / 20.4 / 29.1 / 33.3 Hz**
  (maker's spec, `docs/heatpump_compressor_WHP32900VSKTQ9JK_spec_20221028.pdf`: "try to avoid or pass quickly"; the 1 Hz margin is ours, the
  spec gives none). Judge the held frequency from `hydro` (pinned Hz median), not the setting: R12 35 holds at 34 Hz, 0.7 Hz above 33.3, inside
  that margin; the owner keeps 35 with that stated (12-10 08:38 "Ok"). R12 30 is out (0.9 Hz above 29.1); 32 sits 1.3 Hz under 33.3 as a setting, probably needs
  frequency point 1 (R00) at 32 too (inference), and is the owner's call with that stated. The boost points (R08 / R09) are held speeds too.

- **Never expose or write DP 125** (`reset`, factory defaults), never press "Reset" in the app's Factory Parameters nor "Factory data reset"
  on the display (the "data reset" button on the R pages).
- **Never start the stopped Mac copy of Home Assistant** (`~/docker-apps/homeassistant`) while the Odroid one runs: the Tuya session tokens are
  shared, so there is one HA instance only.

## Checking a write

- **"reads X after writing Y" says what Tuya holds, not what the pump holds:** Tuya can lose the pump's report (12-31 09:30: Tuya 27, pump 29). Read the pump's own registers on
  the bus before calling a write lost (listening only; P23 is 0x00CE, the other addresses are in the Modbus map):
  `cd docs && timeout 40 esphome logs heatpump_rs485_sniffer.yaml --device hp-rs485-sniffer.local > LOG 2>&1; python3 -I ../tools/sniffer_trace.py --params LOG`
- **Every write is followed by a whole-set diff** (owner rule, 2026-12-04 22:30). `tools/param_write.py` snapshots all parameter groups (DP 118-124, 126) before and after
  and prints every index that moved outside the target as `SIDE EFFECTS`. A write made any other way (the display, the app) is followed by
  `bash tools/shadow_snapshot.sh`, which saves every group to `logs/shadow/` and diffs it index by index against the previous snapshot. A side effect is reported before anything else is written.
- **An automated write (an HA automation or script) is unverified until its first scheduled run is read back** in `home-assistant.log` and
  the recorder: the 12-15 tariff schedule failed twice on "outside valid range" and the docs said 41 was live for 17 h. An entity's min / max
  is a contract (P23 0–40, the manual's range): compute a value with a clamp to the entity's attributes, never base + step by hand (findings 12-16).
- **Test a write by change, read back, restore.** A write of the same value cannot fail, so it proves nothing. Changing one setting and seeing
  which array index moves is also how a Tuya position is confirmed.

## Factory groups

- **Factory groups (DP 119-126) are never written from outside**, except a test the owner asked for on a DP 119-123 index, with the whole-set
  diff. `tools/param_write.py` is for DP 118 (user parameters) and for such a test; it refuses DP 124.
- **DP 124 is never written by cloud:** every cloud write to it sets [1] (B63, assistant valve closing difference) from 5 to 16 whatever the
  array carries, and neither the API nor the app can set it back; only the unit's display can. DP 124 changes go through the display.
- **A factory change otherwise goes through the display's Factory parameters menu**, which works with the unit running (the app's needs it
  off). The fan table D03-D08 is display-only. Factory parameters take effect without a restart.
- **Factory password: 4180** (app Factory Parameters and the display's factory menu).
- **Valve openings (EEV steps) are stored at half the displayed value.**

## Power switch (DP 1)

- **DP 1 off also stops the circulation pump** (flow and pump "actual" read 0, power 0 W at 12-08 07:58, findings 12-08 14:00). The restart after it begins at
  29 Hz on a stagnant return sensor: read such a start as "after a power cut", not as a natural restart.

What triggered this: `docs/heatpump_findings_2026-12-04_cycling.md` entries 2026-12-04 12:15 and 13:00 (the DP 124 side effect on B63);
`docs/heatpump_potential_optimisations.md` item 14.
