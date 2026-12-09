# Open items

One line per open item with where it is tracked; the detail, verdicts and evidence stay there. Replace a line when its state changes; remove it when closed.

## Pending owner decisions (device changes)

- Restart differential (P01): 4 since 12-09 00:56 (owner); judge starts/h at matched probe against the P01 3 evenings before any step to 5: `docs/heatpump_cycling_plan_2026-12-09.md` § 4.
- Floor frequency (R12) 35 → 32 → 30 with the low-side watcher; the suction-gauge gate and the 33.5 Hz resonance point: same plan § 2.
- Smart boost points R08 / R09 60 / 65 live since 12-09 02:22: judge the first boosts (`hydro` boost Te against pinned, `runs` descent reaches the floor, boost superheat, starts/h), then 55 / 70 if it reads well: plan § 5a; the initial opening and target (A17, A05) become the next levers if the boost's superheat falls (findings 02:25).
- Demand-gated, room-bounded pause (built on the Odroid, replayable) once the room-hour count justifies it: same plan § 3.
- Band 04: forced DP 1 off / on at probe ≤ −5 for the first start at 160; `DMO_REVERT=1`; A06 6 K later; band 03 A17 → 160 after a start at 160: `docs/heatpump_band_design_2026-12-08.md` § 7.
- Defrost difference P14 7 after two nights; A01 20 s and the opening steps on alternating nights: `docs/heatpump_potential_optimisations.md` items 16, F6.

## Judgements waiting for data

- Curve step P24 7 / P23 33 (12-08 23:42): hourly `room` against 23.8–24.0 on the next night ≤ −5 and the next day ≥ +3; `docs/heatpump_potential_optimisations.md` items 3, 4.
- Band 03 / 04 target superheats 7 K (12-08 16:46): the first cold night with long floor runs, `phases`; findings 12-08 16:50 predictions A / B.
- Band 04 initial opening (A18) 160: the first start at probe ≤ −5, `starts`, paired `boost`; the watcher must be re-armed before it (it ended 12-09 11:45 at the latest).
- The ambient probe's new position: the first sunny off period (tracker item 17).

## Repo and tooling

- `tools/param_write.py` and `shadow_read.py` keep no snapshot file: write every read to `tools/logs/shadow_<timestamp>.json` so an owner's app or display write gets a mechanical whole-set diff (found 12-09 01:30, P01 4 checked by known values only).

- The compressor's documentation (33.5 Hz resonance point, owner 12-09 00:50) is not in the repo: add it under `docs/`.
- Old-position probe lines still to update after the move: tracker 127/147, plan 97/242, band design 20, reference 386/706, skills hp-report, hp-watch (handoff 12-08).
