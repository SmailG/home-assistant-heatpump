# Open items

One line per open item with where it is tracked; the detail, verdicts and evidence stay there. Replace a line when its state changes; remove it when closed.

## Pending owner decisions (device changes)

- **Curve judge, restated** (findings 12-09 17:22): both sides read 0.1–0.3 K under 23.8–24.0 on 12-09; the step is a parallel shift (P23 36), not "P24 6 / P23 38"; held until two clean days are read. P01 5: `window` 1.44 starts/h on day one at probe 2–9 (predicted < 1.5), the matched-probe pair still to come.
- Restart differential (P01): 5 since 12-09 08:55 (owner); judge starts/h and run length at matched probe against the P01 4 runs: `docs/heatpump_cycling_plan_2026-12-09.md` § 4.
- Floor frequency (R12) 35 → 32 with the low-side watcher (30 is out: 0.9 Hz above the 29.1 Hz natural frequency); the suction-gauge gate and the 33.3 Hz natural frequency: same plan § 2.
- Smart boost points R08 / R09 50 / 65 live since 12-09 04:4x (55 / 70 from 03:33, 60 / 65 from 02:22; every run at probe +1 on prediction A, findings 03:10, 04:05, 04:30): judge the 50 Hz boosts over the 12-09 daytime by `window` kWh at matched probe; the first cold start at 65 by pinned minutes and the open-valve notification; next candidate point 9 → 45 / 40 (the boost as a floor run, findings 04:1x reasoning in chat, plan § 5a) (`hydro` boost Te against pinned, `runs` descent reaches the floor, boost superheat, starts/h), then 55 / 70 if it reads well: plan § 5a; the initial opening and target (A17, A05) become the next levers if the boost's superheat falls (findings 02:25). Revised 12-09 07:05: at 50 Hz the boost COP sits within 4–7 % of pinned, so this step is now worth about 1 % of run electricity (findings 07:05).
- Demand-gated, room-bounded pause (built on the Odroid, replayable) once the room-hour count justifies it: same plan § 3.
- Band 04: forced DP 1 off / on at probe ≤ −5 for the first start at 160; `DMO_REVERT=1`; A06 6 K later; band 03 A17 → 160 after a start at 160: `docs/heatpump_band_design_2026-12-08.md` § 7.
- Defrost difference P14 7 after two nights; A01 20 s and the opening steps on alternating nights: `docs/heatpump_potential_optimisations.md` items 16, F6.
- The floor (R12 35) holds at 34 Hz (`hydro` pinned median, 12-10), 0.7 Hz above the compressor's 33.3 Hz natural frequency: inside the 1 Hz margin of `.claude/rules/pump-writes.md` (our margin; the maker's spec says only "avoid or pass quickly"). Owner: keep 35 with that stated, or R12 36 (held about 35, 1.7 Hz clear). Whether 34 is a real held speed or an integer display of 34.x is unchecked.

## Judgements waiting for data

- Curve step P24 7 / P23 33 (12-08 23:42): hourly `room` against 23.8–24.0 on the next night ≤ −5 and the next day ≥ +3; `docs/heatpump_potential_optimisations.md` items 3, 4.
- Band 03 / 04 target superheats 7 K (12-08 16:46): the first cold night with long floor runs, `phases`; findings 12-08 16:50 predictions A / B.
- Band 04 initial opening (A18) 160: the first start at probe ≤ −5, `starts`, paired `boost`; the watcher must be re-armed before it (it ended 12-09 11:45 at the latest).
- The ambient probe's new position: the first sunny off period (tracker item 17).

## Repo and tooling


- `tools/hp_wait.sh` lines 10–11: the `data-after` comment still says a `raw` window past the last data is forward-filled; `hp_analyse.py` ends its grid there since 12-10. Edit it once no waiter runs the script (bash reads a script as it executes; the defrost waiter started 12-09 17:27 runs until about 11:27).
- Old-position probe lines still to update after the move: tracker 127/147, plan 97/242, band design 20, reference 386/706, skills hp-report, hp-watch (handoff 12-08).
- Post-defrost starts read the probe warm (defrost heat on the intake side) and may pick a wider band (06:29: +2 → band 02, opening 260, of ideal 0.407). Count the band and the run figure at the next five post-defrost starts before judging (findings 12-09 07:05).
- Historical `window` / `cycle` figures that contain a defrost were inflated by about 1 kWh heat per defrost until 12-09 07:40 (heat sensor unsigned; all-time el/heat 0.495 → 0.512). Re-derive before reusing any of them: the 12-07 night comparisons, the spread figure 0.47–0.51, the daily table in the tracker (findings 12-09 07:40).
- Defrost exit temperature (P13, 15 °C, DP 119[6]): the coil overshot to 39 °C at the 06:22 defrost; about 0.3 of the 0.91 kWh extracted came after the crossing. Candidate factory step after more defrosts are read with the armed detector (findings 12-09 07:40).
