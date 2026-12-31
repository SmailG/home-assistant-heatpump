---
name: hp-report
description: Checklist before stating any heat-pump figure, judgement, cause or recommendation to the owner, and before writing one into a document. Use when about to report a number, judge a test cycle or a setting, attribute a change to a cause, or explain a mechanism.
---

# Before a figure, a judgement or a cause leaves the session

Each line is a mistake made and corrected in this project (findings from 12-07 17:58 on).

## Figures

- **Only `tools/hp_analyse.py` produces a figure** (subcommands: `docs/hp_analyse_reference.md`). Run `selftest` first; `live-controls` checks the predicates on known real cases.
  No ad-hoc analysis script; a throwaway check that becomes an argument gets a subcommand.
- **Read the header's `last data` and the `+` marker.** A run that reaches the end of the data is not finished and its length is not final:
  a "60-minute run" reported on 12-07 was 32 minutes when the pull caught up.
- **A surprising number is read with `raw` before it is reported.** Integer sensors, the old sun-heated probe position and a late pull all produce them.
- **The target is not the water.** A curve, hysteresis (P01) or flow question is answered from `room` (water mean, target-inlet, by probe band)
  and `window` outlet C; the target is 2–3 K above the inlet at every ambient because the pump cycles on the return (findings 12-16).
- **The right figure for a setting is `window` (kWh electricity per kWh heat over whole runs)**, start-aligned. Phase medians cannot compare
  settings because the phases' shares differ by setting. Boosts compare by `boost` at the same probe ± 1 K and return ± 2 K.
- **A band or opening question: `bands` then `hydro --by opening --probe LO HI`**, never the period-grouped `hydro` (it labels every row with A17). Read the
  probe x opening table for a step between openings at the same probe; the per-phase table names the losing phase (pinned share).
- **Settings across different weather: `of ideal`** (`window` column, `cycle` per run; run `cycle` under `.venv/bin/python -I`). It divides out the lift; the
  condensing temperature is assumed, and no compressor efficiency is ever quoted from the discharge sensor.
  Of ideal is not flat against lift (0.40–0.44 mild, 0.43–0.47 cold): bin the `cycle` rows by ideal COP and compare like regimes; a whole-day figure mixes them
  (findings 12-14 00:05). Prefer a within-day A/B, the same day split at the change, to any between-day comparison.
- **A figure in a briefing is recomputed over the whole window at the time of the briefing**, never carried from an earlier message in the
  day (12-16 23:43: "five runs" quoted from the morning while 18 were on record).
- **Two settings changed on one day are each judged on the group the other did not touch** (12-16: band 01, opening 300, was the clean
  control for the speed step; the 200 group mixed the opening step and a warmer probe).
- **A phase or run-age question is a `gap` table at matched age AND lift** (`gap --age LO HI`, `gap --probe LO HI`), never two windows'
  medians: `of ideal` takes Te from the measured saturation, so it cannot see an evaporator loss at all, and it rises with run age at every
  speed (the start transient; findings 12-17 00:1x, 00:2x). A restart after DP 1 off is a `cut` run in `bands`, out of every table.
- **Which command answers it:** what a reading is made of → `instruments`; water, power, speed by outside temperature → `running`; electricity against the weather → `degreeday` with
  `window` beside it (heat per degree moves too); against other systems → `tools/hpm_compare.py match`, the whole table. No command fits → write one, not a scratch script
  (12-28: water at 7 °C outside, the gap in percent and the degree-day proof were one-offs or memory, and each was corrected).
- **"How is the pump running" covers the whole operation, or says what was left out:** `runs` and `offperiods` (run lengths, starts in any hour), `hydro`
  (superheat, discharge gas, outlet, flow by phase), `eevfloor` (superheat at the valve limit), `alerts`, `defrosts`, `bands` against an earlier span,
  `window` and `tariff` (COP, cost), `room`. On 12-31 the first pass had cost, room, defrosts and alerts, and the owner asked again for temperatures,
  refrigerant, superheat and cycling (findings 12-31 08:59).
- **A share of a maximum says heat or power, and gives both** (12-28 05:33: 37 % of the maximum heat was 46 % of the maximum power; the owner caught it).
- **One window is not a verdict.** The spread within one setting equals the spread between
  settings. A judgement needs alternating nights, and read a sunny day with the probe in mind (at its old position, until 12-08 12:54, it read 8–13 K high with the fan off; the shaded position reads right in sun, 12-31; the owner reseated the probe about 18:25 on 12-08).

## Causes and mechanisms

- **Before saying why a setting has its value, read its rows in `docs/heatpump_param_timeline.csv` and the findings entry they cite.** 12-10:
  the main valve action period (A01) 25 s was explained as the open-valve fix; findings 12-05 16:20 and 17:25 say it was set to reach the floor sooner (a 19 % faster descent).

- **Every "so", "because", "means" names what was read**, with the command or file, or says "unchecked". A derivation inherits its premise:
  "a lower opening raises the margin" was a derivation until `boost` printed the margin by valve bucket (6 K at 200, 16 K at the limit).
- **Never attribute to the weather, the setting or the time of day without the per-day or per-setting table.** Onset correlation is not cause.
- **Elimination names no suspect.** Before "main cause" or "first suspect": which row shows this part wrong? None → "not ruled out" (water flow, 12-28).
- **Two cases are two cases.** Say so ("the superheat-at-target condition is the candidate, unverified beyond them").
- **A rule withdrawn is withdrawn everywhere**: CLAUDE.md state bullet, design doc, findings, memory lesson, in the same commit.
- **When the owner pushes back, doubt the previous answer more**: re-read the rows, run the control, then answer. The room was warmest on
  the coldest night; the "0.1 K per kelvin" fit was noise.

## Writing it down

- Findings entry first (timestamped, predictions before the data where there is a test), then the CLAUDE.md state bullet, then the
  reference doc or design doc, then commit. Documents are not deployed; a changed `config/` file is, with `bash tools/hp_deploy.sh config`, before the commit.
  The findings log is append-only; a reference doc replaces.
- **Full parameter names in prose, the code in brackets** ("the ambient reference point of the heating curve (P23)"); codes alone only in
  tables and timeline rows. The owner asked twice.
- No em-dashes in new prose. Numbers in tables, not sentences. The report leads with what changed since the last report.
