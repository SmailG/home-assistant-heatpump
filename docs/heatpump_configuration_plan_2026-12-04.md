# Configuration plan for the heat pump (2026-12-04)

> Dated plan of 12-04, kept for its reasons. What runs now is in `CLAUDE.md` § Current state (the ambient reference point of the heating curve (P23) is written by the hourly heating curve since 12-27), open steps in `TODO.md` and `heatpump_potential_optimisations.md`, how the pump compares with other systems in `heatpump_manuals_and_parameters.md` § Rated performance. Its judge, electricity per degree-day, is no longer used alone: a setting is judged by `hp_analyse.py window` / `cycle` of ideal at matched probe, since the heat the house takes per degree moves (findings 12-29 16:34).

A dated plan: which settings to run, why, in what order, and how to see whether each one worked. Live
values and Tuya positions stay in `heatpump_manuals_and_parameters.md`; the 48 h behaviour study is
`heatpump_findings_2026-12-04_cycling.md`. Figures below come from the Home Assistant recorder
(2026-12-02 03:00 to 2026-12-04 08:50 CET, analysed with scripts over a copy of the database) and from
live parameter reads and two change-and-restore tests on 2026-12-04 08:49–08:53.

## Objective and assumptions

- **Optimise for electricity per unit of heating need** (kWh per degree-day), at the comfort the house has
  now (indoor 23.1–23.8 °C, one sensor `sensor.wifi_t_h_temperature`), with compressor starts kept well
  under the manual's 4 per hour. Nothing else is known to constrain the schedule: **if the house is on a
  two-tariff meter or has quiet hours, say so** (answered 2026-12-15: two-tariff EPBiH meter; `hp_analyse.py tariff`; findings 12-15). The Smart Life target automations reacted to outdoor
  temperature, one automation per step (owner, screenshot 2026-12-04 09:44); the 48 h could not show it, because
  outdoor stayed within −4 to 0 °C and peaked at about 13:00, exactly when the 43 °C target appears.
- **The pump's own energy figures are the instrument** for every comparison here: heat, flow and COP come from the pump with
  no external meter (all compensation offsets 0, except the in/out difference: −0.6 K since 11:45, § C), electrical power is
  computed from current and voltage. Cross-checked 2026-12-04 without a meter: power about right (utility monthly figures), heat
  unverified (the radiator inventory cannot settle it, tracker item 5). Heat and COP figures before and after 11:45 are not comparable. The metric that judges a
  change is the pump's **electricity per degree-day** (`sensor.heat_pump_electricity_per_degree_day_weather`; § HA additions), never its heat or COP.
- The house is in central Bosnia (January mean about +1 °C, mean daily minimum −2 to −3 °C, record −22 °C;
  weatherapi.com and aqi.in climate pages for Doboj). Design outdoor temperature taken as **−15 °C
  (unverified; no national design table found)**.

## What the data established

| Fact | Value | How |
|---|---|---|
| House heat loss (pump's heat figure) | **0.214 kW per K** of indoor − outdoor | 48 h, 265.6 kWh heat over a mean difference of 25.8 K, indoor steady; outdoor only −4 to 0 °C, so the slope is untested over a wider range |
| Heating need | 5.5 kW at −2 °C, about 8.2 kW at −15 °C (23.5 °C indoor) | from the line above |
| Radiator constant | Q = 0.097 kW · ΔT^1.3 (water mean − room) | hourly heat vs water temperature, median over 48 h; equals about 15.7 kW at the 75/65/20 rating point |
| A return target of 45 °C holds 23.5 °C at −2 °C | anchor point of the curve | 48 h of targets 43–47 around that, indoor flat |
| Circuit thermal mass (water + radiators) | about 570 kJ/K (136 L water equivalent) | return drop during 56 off periods against radiator emission |
| Controller rule | boost to 70 Hz (60 in Silent) until **return = target**; then the floor (40 Hz; 35 Hz since 12-05 08:41); **stop at return = target + 2**; restart at **return = target − P01 − 1** (42 at 45 with P01 = 2; 40 at 44.0 with P01 = 3; 38 at 44–44.8 with P01 = 5) | 6 clean cycles at P01 = 2 (12-04 02:44–07:15), 4 restarts 08:38–10:42 at P01 = 2 and 5, and the 13:56–14:07 off period at P01 = 3 (stop at 46, target 44.8; restart at 40, target 44.0, off 10.5 min); the 12-03 "target − 4" at P01 = 5 came from the Auto-pump period and is superseded |
| P01 effect | moves the restart point 1 K per K of P01 (the rule above); boost length unchanged (10 min) | same cycles |
| Output at the 40 Hz floor | 6.3 kW settled (5.9 median over all 40 Hz minutes) at 3.0 kW in | minute samples |
| Output at 70 Hz / 60 Hz | 10.5 kW at 5.5 kW in / 7.5 kW at 4.6 kW in (COP by the pump 1.89 / 1.64) | steady samples ≥ 3 min at one frequency |
| Silent vs Smart in the settled 40 Hz phase | same fan speed (517 rpm), same approach, COP 2.09 vs 2.16 | 84 vs 304 settled minutes |
| Water flow follows the circulation pump linearly | 20 % → 1.11 m³/h, 27 % → 1.53, 37 % → 2.07 (max) | pump "actual" vs flow |
| Auto pump mode | runs the pump at maximum (2.07 m³/h) in every off period, 40 % while settled | pump target series, 12-02 to 12-03 20:00 |
| Manual 75 % (12-04 00:52 to 10:29; ran as target 70) | 1.53 m³/h continuously, ΔT 3.5 K at 40 Hz and 5.6 K at 70 Hz | overnight cycles |
| Manual 80 % (since 12-04 10:29) | target 80, 1.82 m³/h, pump "actual" 32; the controller applies the setting in 10 % steps (factory step 10, DP 121[2]); the pump draws about 100 W at any speed (owner) | live reading after the change |
| P22 = 1 acts at once and does not rewrite P05 | compressor stopped within a minute of P22 on, return 2 K below P05; DP 118[4] unchanged | test 08:50–08:52, restored |
| P23 is DP 118[12] | changed 23 → 24 → 23, only that index moved | test 08:49 |
| The Smart Life scene leaves the rest of DP 118 alone | P01 = 2 still there after the scene's morning run | DP 118 read 08:48 |
| What the Smart Life automations did | target 43 at about 13:00, 45–47 at 06–07 and 18–20 h, Silent 00:00–06:15 and 15:45–18:40, Smart otherwise. The target followed outdoor temperature (one automation per step, owner); the mode followed a time schedule set for noise reduction | target and mode change log; the owner's screens 09:44 and 09:58 |

**Cycle model** (measured constants above; boost and floor output scaled to other outdoor temperatures with the
rated table's ratios). It reproduces the −2 °C day (run 53 min, off 9, 1.0 start/h, 24 settled minutes per
cycle; measured 43–55, 7–10, 1.1). Elsewhere:

| Outdoor | Need kW | Run / off min | Starts/h | Settled minutes per cycle |
|---|---|---|---|---|
| −5 °C | 6.1 | continuous | | all |
| −2 °C | 5.5 | 53 / 9 | 1.0 | 24 |
| +2 °C | 4.6 | 24 / 10 | 1.7 | 0 |
| +5 °C | 4.0 | 16 / 12 | 2.1 | 0 |
| +10 °C | 2.9 | 11 / 16 | 2.2 | 0 |

So above about 0 °C, which is most of the season, every run is boost plus the slow valve phase and the
efficient settled state is never reached. That is the cost of the 40 Hz floor (a factory parameter, § C), and it
is also why a lower water temperature in mild weather matters more than anything the user menu can do about
cycling. With P01 = 5 instead of 2 the model gives 6–13 % fewer starts (6 % at −2 °C, 13 % at +10 °C) and 1–2 min
longer runs (? not recomputed with the measured 3 K shift of the restart point); electricity per unit of heat differs by less than 1 % (phase COPs 1.8 ramp, 1.89 boost, 1.6 → 2.1
valve phase, 2.1 settled, from the measurements above).

**Capacity** (same instrument: the measured 10.5 kW at 70 Hz, −2 °C, 49 °C flow, scaled with the rated table's
ratios across outdoor temperature **and** across flow temperature, 45 and 55 °C columns; the flow temperature is
the curve's target plus the measured spread at 1.53 m³/h, 5.6 K at 70 Hz and 7.1 K at 85 Hz):

| Outdoor | Need | Curve target / flow at 70 Hz | 70 Hz (Smart) | 85 Hz (Power) |
|---|---|---|---|---|
| −8 °C | 6.7 | 50 / 56 | 8.4 (+24 %) | 10.0 (+49 %) |
| −10 °C | 7.2 | 52 / 58 | 7.8 (+9 %) | 9.3 (+30 %) |
| −12 °C | 7.6 | 54 / 59 | 7.2 (−5 %) | 8.6 (+13 %) |
| −15 °C | 8.2 | 56 / 62 | 6.3 (−23 %) | 7.6 (−8 %) |

Smart mode runs out at about −11 °C, Power at about −13 °C: **the −15 °C design day is marginal even in Power
mode**, before defrost. The house would then drift below 23.5 °C by a degree or so until the cold passes, which
in this climate is a few days a decade (record −22 °C). Silent (60 Hz, 7.5 kW at −2 °C) runs out at about −7 °C.
A capped mode on a cold day is also when P26 would switch on the electric backup heater's output (heater not confirmed)
(owner, 2026-12-04; § A, P26 row).

## The configuration

**Values chosen on 2026-12-04, kept for their reasons. Several have changed since (P23, P24, P01, P26, P14): do not write from these tables. What runs now: `CLAUDE.md` § Current state.**

### A. User parameters (display or Smart Life app; P01 and P24 also from the HA dashboard, which shows P22 and P23 without buttons)

| Setting | Before 2026-12-04 | Set to | Why |
|---|---|---|---|
| **P22** heating curve | 0 | **1** (on since 2026-12-04 09:25) | The controller then sets the target from its own outdoor sensor, continuously, offline, instead of a cloud scene that changes the target in the middle of cycles (12-03 22:44: target dropped while running, compressor stopped at once). Lower water in mild weather is the main saving available; how much lower than the scene depends on what the automations set above 0 °C (not observed: outdoor stayed −4 to 0 °C, § B). In the 48 h seen it held 43–47 °C. |
| **P24** curve slope | 6 | **8** (0.8 K per K), **loaded 2026-12-04 09:10** | With P23 below, computed at the live 29 (0.8 K higher at the loaded 30): 45.0 °C at −2.3 °C (anchor, see P23), 39.2 at +5, 35.2 at +10, 51.2 at −10, 55.2 at −15. The radiator law wants 45 / 38 / 35 / 48.5 / 51.5 for the Auto-mode spread: the line fits the mild side, where the hours are, and runs 2–4 K warm on the few cold days (safe side, and the capacity limit above). |
| **P23** curve ambient point | 23 | **30**, **loaded 2026-12-04 09:10**; **29 since 2026-12-06** (owner; findings 12-06 23:00) | Anchor at the live 29: 20 + 0.8 × (29 + 2.3) = 45.04, so 45.0 (45.8 at the loaded 30). The measured anchor (return 45 holds 23.5 °C) was taken with the pump in Auto at a 5 K spread; in Manual the spread is 3.5 K, so the same return gives 0.75 K lower mean radiator water, hence one step up. Range 0–40 leaves 10 steps each way. Since 12-27 08:08 the hourly heating curve writes P23, so comfort is set by the curve's values, not here; one step of P23 is 0.8 K of water and about 0.5 K of room (room sensitivity 0.6 K per K of water, from the loss and radiator constants). For a 22 °C house the plan's start was P23 = 27. Both are inert until P22 = 1. |
| **P05** heating target | 45 (scene) | **45** (restored at the display 12-07 17:50; it had drifted 45 → 48 → 51 at 12-04 17:09 and 12-05 07:30, most likely the display's arrow keys, unverified, findings 12-07 17:10) | Ignored while P22 = 1; stays the fallback if the curve is switched off. |
| **P01** restart differential | 2 | **3** (5 from 09:25, 3 from 13:10) | Measured rule: restart at return = target − P01 − 1, stop at target + 2. The plan was designed for a restart 4 K below target, which the manual's rule (target − P01) gave at P01 = 5; the measured rule gives it at **P01 = 3**, a 6 K band. At 5 the band was 7 K and the cycle-mean return about 1.5 K lower than the anchor assumed, which costs room temperature over a day; at 2 the band is 5 K with starts about every 20 min. Owner chose to set the band before judging comfort (13:06). Judge over 24 h by the indoor sensor, then P23 if needed. |
| P25 frequency after target | 0 | keep 0 | 1 was tested on 12-03: 70 Hz held, runs halved, more energy at the worst COP. |
| P09–P16 defrost | factory | keep; P14 6 since 12-08 (tracker item 16) | 4 defrosts in 48 h at −2 °C, 1–2 min each. Entry rule P10 45 min, P11 −3 °C, P14 5 K probe − coil: 18 of 25 onsets 12-02 to 12-07 sit exactly at the P14 threshold (findings 12-07 17:00). |
| P17 disinfection | 0 | keep 0 | No tank. |
| P26 backup heater below | 0 °C | **keep 0** | Whether a backup heater is fitted is not confirmed (owner's "yes but" of 2026-12-04 was read as yes). Technical manual (`heatpump_manual_EN_technical_PW030-070-E.pdf`, auxiliary heater for space heating, enable conditions 1–5): heating mode; ambient < P26 (or ambient sensor fault); heating demand and **return ≤ target − P01**; pump running; **compressor has run for P27 (30) min**. The operating manuals and the earlier transcription list only the first four; with condition 5 the heater starts only when 30 min of running have not lifted the return above target − P01, the undersized case the capacity table predicts near −13 °C and colder. That is the right time for it, so the design day has a backstop. Whether it has ever drawn power is unknown (the pump's meter would not see an externally fed heater, and no heater status bit is known in the DP map). Whether "target" means the curve target when P22 is on: unchecked. |
| **F04 / F06** circulation pump | Manual, 75 % (ran as 70: the controller applies the setting in 10 % steps) | **keep Manual; 80 % since 2026-12-04 10:29 (owner)** | At 75 (target 70), 1.53 m³/h gave ΔT 3.5 K at the floor and 5.6 K in the boost (manual: 4–7 K normal); at 80, 1.82 m³/h, expect about 2.9 and 4.7 K and a slightly lower flow temperature for the same return. Against Auto's 5 K the flow temperature is 1.5 K lower for the same return, but the radiators' mean temperature is 0.75 K lower too, so after the return target is raised to compensate the net gain is about 0.75 K of flow temperature. The pump runs through the off period so the return sensor stays live. Auto ran the pump at 95–100 % during every off period and at 40–50 % (1.1 m³/h) while settled. The owner set 80 % at 10:29; measured at 80 %: ΔT 3–4 K at the floor and 5–6 K in the boost (findings 12-09 01:20). |
| F02 pump after target | ? | 1 (keep running) if F04 ever goes back to Auto | A stopped pump in the off period made the controller read stagnant water (12-03 23:20–00:22: off periods of 17–18 min, restarts at target − 7). |
| **Frequency mode** | scene: Smart by day, Silent at night and 15:45–18:40 | **Smart**; **Power below −9 °C** (automation, step 5); **Silent only where noise matters** | Silent has no settled-phase advantage (same fan speed, COP 2.09 vs 2.16) and its 60 Hz boost reports COP 1.64 against 1.89 at 70 Hz; it also runs out of capacity at about −7 °C. If night quiet is wanted, the pump's own "Timing Silent" (display, § 11.4.5 of the manual) does it offline; the cost is the boost at COP 1.64 instead of 1.89 for the night's cycles, not quantified further. |

### B. The Smart Life automations: off

Two parts, both switched off by the owner on 2026-12-04. **Target:** one Smart Life automation per outdoor step
(<−8, −8, −6, −4, −2, 0 °C …), each writing P05; off at 09:44 (screenshot). **Mode:** a time schedule set for
noise reduction among the app's Comfort Space routines (the menu changed with an app update; the owner found and disabled it at 09:58). The owner
finds the noise similar in both modes, which matches the fan-speed data: Silent lowers the compressor ceiling,
not the fan. Nothing in the cloud writes to the pump any more. **Check from HA history:** the schedule's
writes would have been Silent at 15:45 and Smart at 18:40 on 12-04, Silent at 00:00; a mode change at those
times with no HA context means a migrated routine still runs (look in the app's Comfort Space routines, or ask
Tuya support). **Passed** (findings 12-07 17:10): the schedule did write on 12-02/03 at those times (the control), and no Silent follows after 12-03 06:15. Why they stay off: with P22 on, target writes to P05 are overridden by the curve but muddle the
history, and mode writes fight the HA automation (two controllers on one setting). If night quiet is ever
wanted, use the pump's own "Timing Silent" (display, § 11.4.5) or an HA schedule, not the cloud.

### C. Factory parameters (password 4180): changed only on the owner's decision, one at a time, with the whole-set diff

The remaining losses sit here, and the mechanisms interact:

- **The floor is R12** (display group R, DP 120[2], "Lower limit of constant-temperature operating"; reference doc § Modbus
  protocol): 40 Hz factory, **35 Hz since 2026-12-05 08:41**. The speed table starts at 30 Hz. At 30 Hz the model gives continuous
  running down to −2 °C and 1.5 instead of 2.1 starts per hour at +5 °C. 30 Hz is out since 12-10 (0.9 Hz above the compressor's 29.1 Hz natural frequency; tracker F5).
- **"Heating main valve automatic adjustment lower limit"** band 03 (A33 = DP 122[16]) was 90 steps, is 80 since 2026-12-06 23:12
  (12-05: 70 from 11:49 to 18:23, 80 from 18:55, 76 from 19:12 to 12-06 23:12); together with the global minimum opening 0x0061 (DP 123[3], 70 since 15:03)
  and bands 02/04 at 80 (122[15], 122[17], since 12-05 16:42) it sets the valve's floor, and the strictest floor wins (binding: 80). At 90 the valve stopped at its limit in every cycle while the computed suction superheat sat at 1–3 K, below the
  4–7 K targets, so a lower compressor speed needs the valve to close further: the floor and the valve floors were lowered
  together. At 35 Hz with the valve pinned at 80 the suction superheat median is 1–2 K, never 0 (findings 12-07 18:00, 18:20).
- "Heating main valve initial opening": factory ladder (bands 00–07) 350, 300, 300, 250, 200, 190, 120, 100; **live 350, 300, 200, 200, 160, 190, 120, 100** (band 02 200 since 12-16 08:40, 260 from 12-07 12:18; band 03 200 since 12-07 12:00; band 04 160 since 12-08 17:31; 250 → 220 on 12-06 21:40) and adjustment period A01 = 25 s (30 factory). After the boost the valve re-opens to the band's opening and closes to its floor at about 7 steps/min at 25 s: at 40 Hz and 250 it needed 35 min to close to 90 (run 12:56–13:56), heat rising 4.8 → 6.8 kW at a constant 2.9 kW input (about 0.5 kWh per cycle, about 8 %). At 35 Hz with 200 the valve is at 148–160 at the first floor sample and reaches the 80 limit in 9–11.5 min (findings 12-07 15:40, 16:35; 18 min at 250, 13.5 at 220). A01 is DP 121[4] (protocol 0x0047, 20–90 s), a DP 119–123 index; Power World question 2; tracker step F6.
- **Discharge superheat is low at the floor** (pump's own sensors, 03:00–07:00 on 12-04 while at 40 Hz:
  discharge gas 57 °C mean, water outlet 48.7, so the condensing temperature is about 51 and the discharge
  superheat about 6 K; suction superheat reads 2.6 K mean, 0 at times). A discharge superheat this small means
  the suction reading is not a sensor offset: the compressor is close to wet suction already. That is the
  reason the floor and valve tests run with relative abort rules (tracker F1) and a watched first cycle, not against a safe-side
  number: the superheat figure already sits near its limit, from uncalibrated sensors that read whole degrees.

Questions for `technical@powerworld-e.com` (sent 2026-12-04, text in `powerworld_email_2026-12-04.md`; the
owner doubts a full reply; with the two findings files attached): (1) Which parameter sets
the heating floor of 40 Hz, and is 30 or 35 Hz allowed for this compressor at −5 to +10 °C? (2) Which outdoor
bands do valve entries 00–07 cover, and are 250 / 90 right for band 03 given suction superheat 1–3 K and
discharge superheat about 6 K at 40 Hz? (3) Can the heating maximum be set per mode? (4) Is the water-flow
figure from DP 140 calibrated, and what does "Power linear compensation coefficient 75" scale?

A consolidated follow-up (capacity 25–30 % below the datasheet table, why R12 = 40, the label of 0x0061; `powerworld_email_2026-12-04.md`
§ Follow-up) was drafted and dropped on 12-08, never sent.

What was done without them, on the owner's decisions (state 2026-12-07 17:00; every cloud write followed by a whole-set diff): R12 40 → 35
(live since 12-05 08:41), A33 90 → 80 (band 03 limit), bands 02/04 limits 90 → 80, 0x0061 80 → 70, A01 30 → 25 s, A17 250 → 200, band 02 opening 300 → 260,
in/out compensation −0.6 K, and D06 70 → 80 → 70 (the fan trial, no effect, reverted). The DP 120[2] tests of 12-04 10:14–11:03 (39, 38) were no negative: 38 is not a step of the 5 Hz table R00–R11. What 30–35 Hz does to
oil return is still the manufacturer's question (email sent 2026-12-04, `powerworld_email_2026-12-04.md`).

**Factory parameters take effect at once, no restart needed** (owner's hypothesis, tested 2026-12-04 11:45):
"Inlet & outlet water temp difference compensation" (DP 124[17]) set to −0.6 K (stored −6) while running; the
pump's heat figure moved within 30 s (implied ΔT 5.1 → 4.7 K), and the display's C10 shows −0.6. The off period from
12:01 proves nothing: the unit was switched off then, flow 0. Confirmed in the 13:56–14:07 off period with the pump
circulating: heat figure 0.6 → 0.4 → 0.0 kW, against 1.2–1.7 kW before. **The write also changed DP 124[1] ("exhaust gas
temperature difference of closing assistant expansion valve") from 5 to 16 as a side effect**, although the array
sent carried 5 at that position; 5 could not be restored from the API or the app, only from the unit's display
(owner, 12:44, B63 = 5; the cloud followed within a minute). Every other group index equals the 12-03 snapshot
except the intended P22/P23/P24 and 124[17]. Consequence: **no cloud write to DP 124** (it always sets [1] = 16); other factory groups only as an owner-requested test on a DP 119–123 index with the whole-set diff
(12-04 22:35 to 12-07 12:18: DP 120[2], 121[4], 121[19], 122[0], 122[15–17], 123[3], each diff-clean per its findings entry); the fan table D03–D08 is in no Tuya array and is changed at the display. The assistant valve it governs reads 0
whenever the compressor runs, defrosts included (6 in 12-02 to 12-04, discharge peak 73 °C against the valve's 95 °C
target); its only non-zero readings are a one-sample stroke 2–3 min after each compressor stop. Lesson: every cloud write to DP 124 sets [1] = 16, whatever it sends (reproduced 12:50: [17] −6 → −5 flipped [1] 5 → 16 again, −5 → −6 left it at 16); the cloud read 5 again at 12:58, after a restore on the display. The heat/COP figures before and after 11:45 are not comparable; the kWh-per-degree-day
metric is unaffected.

### D. HA additions (deployed 2026-12-04, repo commit of the same date)

- `number.heat_pump_restart_differential_p01`, `number.heat_pump_curve_ambient_point_p23`,
  `number.heat_pump_curve_slope_p24`, `switch.heat_pump_heating_curve_p22` (DP 118 indexes 0, 12, 13, 11);
  on the dashboard's Settings view since 12-27 (P22 and P23 without buttons).
- `sensor.heat_pump_curve_target`: what the curve computes now, for checking the pump follows it.
- **Metric**: `sensor.heat_pump_degree_hours_total` (integral of indoor − outdoor), daily meter
  `sensor.heat_pump_degree_hours_today`, `sensor.heat_pump_electricity_per_degree_day`. Baseline from the
  48 h before any change: **2.59 kWh per degree-day** (133.5 kWh over 48 h, mean difference 25.8 K).
- Automations (`heatpump_automations.yaml`): mode by outdoor temperature, kept on through restarts by
  `initial_state: true` (without the key HA restores the last state, which was "off" from the staged rollout;
  community.home-assistant.io thread 17334). Park it by setting the key to false and restarting. Notification
  on a fault or more than 3 starts in an hour.
- Dashboard: since 12-27 neither P05 (inert while P22 = 1) nor P23 (the heating curve writes it) has a control; P23
  shows on the Settings view as "P23 (set by the curve)".
- `tools/param_write.py`: one-index write with read-back (`parameter_group_N` ↔ DP 118+N−1), for DP 118 settings the
  dashboard does not expose. The script accepts DP 119–123 for a factory index, used only as an owner-requested test (§ C), and refuses DP 124.

## Rollout, each step with its check

1. **Done (2026-12-04 09:00–09:10):** entities, metric and automations deployed; P24 = 8 and P23 = 30 loaded on
   the pump; the two test writes restored and verified by read-back. The P22 test stopped one compressor run
   early at 08:51; the pump restarted on its own.
2. **Done (owner, 09:44 and 09:58):** target automations off; the mode schedule found among the Comfort Space
   routines and disabled. Check passed from history: no mode change at 15:45, 18:40 or 00:00 after 12-03 06:15 (findings 12-07 17:10).
3. **Done (09:25):** P22 on, written and read back. Live at 09:28: curve target 45.6 at −2 °C, pump settled at
   40 Hz, P05 still 45 (unchanged, now inert). Checks: the pump stops at return = curve target + 2 and restarts
   at target − P01 − 1; over 24 h indoor within 0.5 K of before. At −2 °C the curve and the old target coincide by
   design, so the behaviour test is the first mild day (+5 °C: target 40). The by-hand pivot rule (the ambient
   reference point of the heating curve (P23) ± 2 per K of room; low only on colder days, the curve slope (P24) + 1 and
   P23 − 3) no longer applies: the heating curve writes P23, and a miss is corrected by its water at -5 °C or at +5 °C (`CLAUDE.md` § Current state).
4. **Done (09:25, revised 13:10):** P01 = 5 at 09:25; measured 09:52–11:23: restart at return 38 = curve target − 6
   (the rule is target − P01 − 1), off 16–18 min, runs 34–41 min, about 1 start per 55 min. **P01 = 3 since 13:10**
   (read back), to get the 4 K restart the plan was designed for. Confirmed 13:56–14:07: stop at 46 (target 44.8),
   restart at 40 (target 44.0, i.e. target − 4), off 10.5 min. Indoor over 24 h still to judge.
5. **Done (09:30):** mode automation on with `initial_state: true`. Check at the first cold spell below −9 °C:
   mode flips to Power within 30 min, and back to Smart above −6 °C.
6. **Judge** with kWh per degree-day over at least 3 whole days per state, same instrument, days with similar
   wind and sun. **2026-12-04 itself is not a valid day**: electricity counts from midnight, degree-hours only
   from 09:06; the first whole day is 2026-12-05, the check in step 2 passed (no cloud mode change at 00:00, findings 12-07 17:10), so the Silent schedule did not shape the night. **The 2.59 baseline cannot show the curve's saving**: it was taken at −4 to
   0 °C, where the curve was fitted to leave the target unchanged. The saving lives on mild days (the curve
   asks 40 °C at +5 °C and 36 at +10, against the 43–47 the scene held), so the test is alternation: on a run
   of mild days, P22 on and off on alternate days (with the heating curve automation off, or it turns P22 back on), kWh per degree-day compared. The commonly quoted 2 % less
   electricity per K of flow temperature (Kensa, 2015, one vendor source) would make 4–11 K worth 8–20 % on such
   days. Measure it; do not quote it.
7. **Factory steps (one change at a time, log judged between; state 2026-12-07 18:55):** F1, F3, F3b, F4 and F6 are done and F2 is judged (findings 12-07 18:55)
   (step table and queue: tracker § The plan, rethought). **Live:** R12 35 (since 12-05 08:41), A33 80, bands 02/04 limits 80, 0x0061 70
   (binding valve floor 80), A01 25 s, A17 200 (12-07 12:00), band 02 opening 200 (A16, 12-16 08:40; 260 from 12-07 12:18), frequency points 9 / 10 45 / 65 (12-16 08:45), D06 70, in/out compensation −0.6, P24 8 with P23 by the hourly heating curve since 12-27 08:08, P01 5 (12-09 08:55).
   A33 stands at 80 because 70 gave the hottest defrost recovery (margin 24 K, 12-05 18:14) and 76 gave no measurable gain (findings 12-06 23:12).
   One staged watcher (`archive/f2_trial.sh`: last change reverted first, 20-min defrost exclusion) replaced the two parallel watchers that
   aborted everything at 12-05 18:23 (findings 18:23, 18:55); the A16 watcher (`param_watch.sh parameter_group_4 19 130`) ran on the Odroid until 12-17 04:38 (reboot, no revert), and the next write gets its own.
   **Judged 12-07 18:55 (findings entry):** safe (superheat ≤ 0 K never, discharge − outlet 10–11 K, no fault); floor power −15…−17 % at
   −7…−13 % heat with no demonstrated COP gain against 40 Hz (2.06–2.35 by day); kWh per degree-day not judgeable yet (one whole day,
   milder days, P23 29, the probe as denominator); 1.47 starts/h at opening 250 and 1.67 at 220 after dark against 1.00 at 40 Hz, from the
   lower target and the opening steps, not from R12. **Recommended course (owner's decision pending, findings 20:10):** keep the live values, no write
   tonight; the whole-window kWh electricity per kWh heat (`hp_analyse.py window`, checked against the meters) reads 0.47–0.51 at every
   setting tried (40 Hz / 250, 35 Hz / 250, 220, 200), so none is separable on single windows; A01 25 → 20 s, the band 04 opening and a
   60 Hz boost are decided, if at all, by alternating nights (three each) with that figure; P01 3 → 4 only for fewer starts (the boost runs
   until return = target, so the extra restart depth is heated at 70 Hz; kWh effect unmeasured); band 02 at 260 (probe 3–7) read 10 % under band 03 per run and never pinned, and at 200 since 12-16 08:40 day one met prediction A and later runs kept the level (findings 12-16, 12-17 00:0x, 12-31 08:59; tracker item 2); P14 is 6 since 12-08
   (tracker items 16, 17); F5 (R12 = 30) is out (0.9 Hz above the 29.1 Hz natural frequency). Cloud
   writes carry the whole-set diff; the fan table (D03–D08) is display-only. The parameters are identified (reference doc § Modbus
   protocol and § Display factory menu).
8. **Later:** a technician's gauge check (subcooling and superheat at the floor and boost speeds, written as 40 and 70 Hz then; tracker item 15); Power World's answers
   (email sent 2026-12-04, unanswered, the follow-up was dropped 12-08: they do not answer; asks why R12 = 40, whether 0x0061's label is narrower than its function, and whether the coil approach of 4.0 / 8.6 K is expected); the heat figure is
   still unverified (the radiator check was withdrawn on 12-28); a heat meter with paired temperature sensors would settle it (tracker item 5).

## Unverified or open

- The loss coefficient was measured over a 4 K span of outdoor temperature; the curve's cold end is
  extrapolated from it and from the radiator law. The first week below −5 °C is the test.
- The backup heater (output present, heater not confirmed): whether § 11.10's "target" is P05 or the curve target with P22 on; whether it
  drew power on 12-03/12-04 (no status bit, no meter on its feed).
- P08 = 1: which sensors it offsets (reference doc, § Settings).
- The restart rule (target − P01 − 1) is measured at P01 = 2, 3 and 5; what P01 = 8 would give is not.
- Capacity 25–30 % below the datasheet table at 40 and 70 Hz: cause unknown, gauge check pending (tracker item 15).
- Comfort: the curve is P24 8 with P23 written by the hourly heating curve since 12-27 08:08; the room by probe band, OFF hours left out, decides the next step; it is judged after five weekdays, from 01-02 (`TODO.md`; tracker items 3, 4, 26).
- At its old position the ambient probe read 8–13 K high after a sunny off period and drove band choice, curve target and the P14 defrost rule; the owner moved it to the shaded intake side at 12-08 12:54 and reseated it about 18:25 (tracker item 17, findings 12-07 12:20, 17:00, 12-08 13:00, 18:30).
- The meaning of the factory entries named in § C.
