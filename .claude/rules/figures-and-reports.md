# Figures, causes and reports to the owner

Applies to every session: a report is written in the chat, not in a file, so this rule has no `paths`. The checklist is
`.claude/skills/hp-report/SKILL.md`; use `/hp-report` before any figure, cause or judgement.

## Figures

- **Only `tools/hp_analyse.py` produces a figure** (against other owners' systems: `tools/hpm_compare.py`). Run `selftest` first. A new kind of check becomes a subcommand with selftest cases and
  killed mutants, never an ad-hoc script. Its docstring fixes the definitions.
- **Read `raw` before reporting a surprising number.** Integer sensors, a probe reading high and a late pull all produce them.
- **A per-row or per-boost COP carries about ± 5 % because the heat sensor is an integer** (8.7 kW is a median of 8 and 9); a boost-to-floor
  transition shows one row at COP 2.7 to 3.0 (power drops a row before heat). Three boost speeds (69, 59, 54 Hz) read 2.09 to 2.17 on 12-09 in
  no order: a speed or valve step worth 2 to 4 % is judged only by `window` kWh integration over many runs at matched probe, never by one run.
- **The grid ends one step after the recorder's newest row** (since 12-10; before, a window past it was forward-filled and a 16 min run read
  29 min): read the header's `last data` (that row) and the "grid ends" line, never wait on row counts; wait with `hp_wait.sh data-after` (12-09 02:45).
- **A derived figure (a phase COP, coil − Te, probe − Te) comes from `hydro`'s columns, not from dividing or subtracting medians by hand** (12-10).
- **A figure quoted in a briefing is recomputed over the whole window at the time of the briefing, never carried from an earlier message** (12-16 23:43: five runs quoted, 18 on record).
- **coil − Te is the superheat at the coil sensor (within 1 K of the gas at boost speeds, 2–3 K under at the floor, `gap` c-gas, 12-16), not an evaporator loss; the air-side approach is probe − suction gas, and probe − Te is that plus the superheat.** A difference that shares Te with the superheat (probe − Te, coil − Te) cannot show that the superheat causes anything: use the gas columns. A per-state question (does X lower the boost's Te) is a `gap` table (Hz bin × superheat, Hz bin × valve bin, with the control cell at the floor's state), never a comparison of two windows' medians. **A valve bin is a clock in a normal run** (the valve closes at a fixed rate from its opening): a valve effect is read inside one run-age bin (`gap --age LO HI`), and a cell's distinct-runs count says whether it is a population or one episode (12-16).
- **A phase's efficiency is its `ofid` column (lift-normalised), never its raw COP:** run 1 at 45 Hz read a 4 % boost COP gain that was 2 K less water (ofid 0.449 against 0.449, findings 12-16 09:4x, 09:5x). Every running row carries a phase: the 39–40 Hz rows are `ramp-up` / `step-down`, a quarter to a third of a short run, and read 0.39–0.44 (whether that is a real loss or the ofid bias of a cold start is open, spec `docs/heatpump_boost_loss_hypotheses_2026-12-16.md`); a table that drops them compares the wrong shares (12-16). Compare ofid across settings on the same phase, never across phases.
- **The pump's heat sensor is unsigned: a defrost's heat extraction read as +21 to +25 kW** until 12-09 07:40 (`sign_defrost_heat` negates it now). Every `window` or `cycle` figure quoted before then that contains a defrost is inflated by about 1 kWh heat per defrost (all-time el/heat 0.495 → 0.512); defrost-free windows stand. Re-run before quoting an old figure from a window with defrosts.
- **Read the header's `last data` and the `+` marker.** A run that reaches the end of the data is not final.
- **One stream per reading (12-11): figures read the `*_best` sensors, bus where live, Tuya elsewhere.** Read the header's bus share before comparing a
  threshold share (rows at or below 1 K, a p10) across 12-10 13:25: whole degrees before, 0.1 / 0.5 K after.
- **A by-probe room table leaves out `room`'s `OFF` hours (the circulation stopped inside the hour; DP 1 off) and names the P23 in force per row:** the 12-16 15:2x reading "the mild end is short under every curve" was three outage hours and a 38 read against 39-hour controls, and a column filter on the wrong field (the room instead of the probe) let it through; a filter is checked on one row it must pass and one it must drop before its output is read (12-16).
- **Judge a curve, hysteresis or flow change by the water, never by the target:** `room` water mean and target-inlet by probe band for the
  house side, `window` outlet C for the compressor side (both since 12-16). The target is what the pump aims at; the offset under it is the
  cycling, and it is the same at every ambient (findings 12-16 07:3x).
- **A band question (which opening served, is one band worse) is answered by `bands` (per-run of ideal by probe x opening, defrost and rise runs
  left out) and `hydro --by opening --probe LO HI` for the phase, never by `hydro`'s period groups, which label every row with band 03's A17
  and mix the bands (12-16). A step between two openings at the same probe is the band; a step within one opening is the lift trend. A join of
  two subcommands' outputs by hand is an ad-hoc figure: make it a subcommand first (the 08:13 table became `bands`).
- **Compare settings with `window`** (kWh electricity per kWh heat over whole runs, aligned to run starts), never with phase medians: the
  phases' shares differ by setting.
- **`of ideal` (`window`, `cycle`) is the lift-normalised efficiency: compare settings across different weather with it.** The condensing temperature is
  assumed (water outlet + 2 K, no high-pressure sensor), so quote it with that. Never quote a compressor efficiency from the discharge sensor: it reads at or
  below the isentropic discharge temperature (`cycle` prints the check).
- **A curve change's prediction covers every probe band the next night can run in**, from a by-probe table of old against new targets. Compute the
  crossing, (s1·P1 − s2·P2)/(s1 − s2), never assume it: 7/34 → 6/38 crosses at +10 °C, not +1, and took 0.4–0.9 K off the 1–6 °C band (findings 12-14 15:04).
- **Of ideal is not flat against lift: compare like regimes.** 0.40–0.44 at ideal COP ≥ 5.8 (mild), 0.43–0.47 at 4.8–5.4 (cold), 12-09 to 12-13. Bin the `cycle` rows by ideal COP
  before comparing days or settings; a whole-day figure mixes regimes and hid a 4 % daytime difference behind equal nights (findings 12-14 00:05). `weather` gives the hour's
  humidity, dew point and wind for the weather side; a within-day A/B (the same day split at the change) beats any between-day comparison.
- **Days are compared with `window` over the same clock hours at matched probe, never by `COP today` readings:** it restarts at midnight and first covers only one run's start-up (findings 12-27 08:39).
- **One window is not a verdict.** The spread within one setting equals the spread between settings; judge by alternating nights.
- **What a reading is made of comes before what it shows** (`instruments`): flow = the circulation pump's own estimate, so heat and COP carry its unknown scale. Fine for this unit
  against itself at one pump setting; no evidence of a fault against other systems (12-29).
- **A comparison percentage is quoted as the whole table's range, never one cell** (`hpm_compare.py match` prints every outside source, cable in and out, and the spread within one model): "10 to 17 % below" was one column of a table that ran 0 to 17 % (12-28).
- **Water, power and speed at an outside temperature come from `running`, never from memory:** "45 to 48 °C at 7 °C outside" and "it runs under 2 kW" were both corrected by the owner (12-28).
- **Two measures are independent only if neither moves with something else:** electricity per degree-day was called a second proof of the gain, but the heat per degree had moved too; the proof is electricity against the radiators' water and room temperature (12-29).
- **Never attribute a change to the weather, a setting or the time of day without the per-day or per-setting table** (probe ambient, coil,
  HA `weather.home`). Onset correlation is not cause: the 12-07 defrosts looked like weather (findings 12-07 15:40) and were the P14 rule on a
  sun-warmed probe (12-07 17:00).
- **The ambient probe moved to the shaded intake side at 12-08 12:54.** Every probe-binned figure (band at start, defrost entries, curve
  target, boost pairing by probe) changes its input there: compare across the move only with that stated, and in sun the new
  position reads right (0.3 to 0.9 K under the weather service, 12-29 and 12-30; findings 12-31). The owner reseated the probe again about 18:25 (statement 18:26, findings 18:30): rows around then may be handling.

## Reports

- **Judge a setting or change in the conditions it was made for: first read the findings entry or session that made it** (2026-12-25: the standby
  valve position (A42) verdict from mild weather was withdrawn 18 min later; it was made for cold stops).
- **Name a parameter by its full name with the code in brackets** ("the ambient reference point of the heating curve (P23)"). Codes alone only
  in tables and timeline rows (owner, asked twice).
- **What is left after ruling out the rest is "not ruled out", never the "main suspect"**: name the row that shows it wrong, or say none does (the water flow, 12-28: withdrawn; the evidence came only from checking what the reading is made of, 12-29).
- **An outside source is quoted after reading all that author's posts, with its direction:** a flow complaint cited for "our heat reads low" said the unit reads twice too high (12-28).
- **A proposed value is checked against the setting's own range and frequency steps first** (25 Hz was discussed for a setting that starts at 30, 12-28).
- **Never propose asking Power World (the manufacturer) to settle an unknown: they do not answer** (owner, 2026-12-08 14:13). Settle it from
  the recorder, a controlled test, the display or app, the board's Modbus register map, a photo at the unit or a public datasheet.
- **Every "so", "because", "means" names what was read** (command or file), or says "unchecked".
- **When the owner pushes back, doubt the previous answer more:** re-read the rows, run the control, and grep the findings log for the
  condition's recorded fix before answering (12-09 04:25: an objection to point 10 at 65 cited the 12-08 open-valve run while the findings held
  its fix, the 7 K band targets, since 16:50 the same day).
- **Never compare unsynchronized sensors across a start, stop, or defrost on `30 s` grids or independent publish throttles:** run `hp_analyse.py trace` first and verify `SKEW` / `DERIV_MISMATCH` flags before treating an apparent intra-frame contradiction (`SH` vs `Tgas - Te` or `SH` vs `Hz`, such as `12-18 13:50:44`) as physical behaviour.
- **Check EEV causality and `P_c/P_e` before explaining an intra-cycle trend:** when `SH` falls while the EEV closes at fixed compressor speed, the valve is chasing higher mass-flow-per-step (`P_c` rising or density shift) or lower evaporator load (frost), never causing the fall; when comparing `DmO` across seasons or minutes, compute `P_c/P_e` and `ret - liq` (`raw --detail` / `gap`) before claiming absence of ambient bias or liquid-seal fill.
- **Verify raw `2.4 s` Modbus frames (`sniffer_trace.py`) before interpreting fast EEV or parameter jumps:** `0..500` step motion (`87 -> 363 -> 350`) can be a counter-reset homing sweep aliased by a `10 s` publish gate, and `compressor_frequency == 0` with the circulation pump running and EEV at `350` does not mean zero refrigerant migration (check `offperiods` `coil dT`, `Te dT`, `c-pr end`).

What triggered this: `docs/heatpump_findings_2026-12-04_cycling.md` entries 2026-12-07 18:20 (figures only from the tool) and 2026-12-08 13:00
(probe move); `docs/powerworld_email_2026-12-04.md` (questions sent 12-04); git commit 1e372c7 (follow-up dropped, owner: they do not answer).
