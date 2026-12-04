# Configuration plan for the heat pump (2026-12-04)

A dated plan: which settings to run, why, in what order, and how to see whether each one worked. Live
values and Tuya positions stay in `heatpump_manuals_and_parameters.md`; the 48 h behaviour study is
`heatpump_findings_2026-12-04_cycling.md`. Figures below come from the Home Assistant recorder
(2026-12-02 03:00 to 2026-12-04 08:50 CET, analysed with scripts over a copy of the database) and from
live parameter reads and two change-and-restore tests on 2026-12-04 08:49–08:53.

## Objective and assumptions

- **Optimise for electricity per unit of heating need** (kWh per degree-day), at the comfort the house has
  now (indoor 23.1–23.8 °C, one sensor `sensor.wifi_t_h_temperature`), with compressor starts kept well
  under the manual's 4 per hour. Nothing else is known to constrain the schedule: **if the house is on a
  two-tariff meter or has quiet hours, say so**, because the Smart Life scene (see below) looks like a
  time-of-day schedule and may encode exactly that.
- **The pump's own energy figures are the instrument** for every comparison here: heat, flow and COP are
  uncalibrated (all compensation offsets 0), electrical power is computed from current and voltage.
  Ratios between two states of the same pump are meaningful; absolute COP is not. The metric that judges a
  change is the pump's **electricity per degree-day** (new sensor, § HA additions), never its heat or COP.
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
| Controller rule | boost to 70 Hz (60 in Silent) until **return = target**; then floor at 40 Hz; **stop at return = target + 2**; restart at **target − 3 with P01 = 2** and **target − 4 with P01 = 5** | 47 cycles at P01 = 5, 6 clean cycles at P01 = 2 (12-04 02:44–07:15, pump in Manual) |
| P01 effect | moves the restart point by 1 K; boost length unchanged (10 min) | same cycles |
| Output at the 40 Hz floor | 6.3 kW settled (5.9 median over all 40 Hz minutes) at 3.0 kW in | minute samples |
| Output at 70 Hz / 60 Hz | 10.5 kW at 5.5 kW in / 7.5 kW at 4.6 kW in (COP by the pump 1.89 / 1.64) | steady samples ≥ 3 min at one frequency |
| Silent vs Smart in the settled 40 Hz phase | same fan speed (517 rpm), same approach, COP 2.09 vs 2.16 | 84 vs 304 settled minutes |
| Water flow follows the circulation pump linearly | 20 % → 1.11 m³/h, 27 % → 1.53, 37 % → 2.07 (max) | pump "actual" vs flow |
| Auto pump mode | runs the pump at maximum (2.07 m³/h) in every off period, 40 % while settled | pump target series, 12-02 to 12-03 20:00 |
| Manual 75 % (since 12-04 00:52) | 1.53 m³/h continuously, ΔT 3.5 K at 40 Hz and 5.6 K at 70 Hz | overnight cycles |
| P22 = 1 acts at once and does not rewrite P05 | compressor stopped within a minute of P22 on, return 2 K below P05; DP 118[4] unchanged | test 08:50–08:52, restored |
| P23 is DP 118[12] | changed 23 → 24 → 23, only that index moved | test 08:49 |
| The Smart Life scene leaves the rest of DP 118 alone | P01 = 2 still there after the scene's morning run | DP 118 read 08:48 |
| The Smart Life scene is a time schedule | target 43 at about 13:00, 45–47 at 06–07 and 18–20 h, Silent 00:00–06:15 and 15:45–18:40, Smart otherwise; outdoor stayed −4 to 0 °C throughout | target and mode change log |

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
longer runs; electricity is the same within the model's precision.

**Capacity** (same instrument: 70 Hz output scaled with the rated ratios, against the need line):

| Outdoor | Need | 70 Hz (Smart) | 85 Hz (Power) |
|---|---|---|---|
| −8 °C | 6.7 | 9.0 | 10.9 |
| −10 °C | 7.2 | 8.4 | 10.3 |
| −12 °C | 7.6 | 7.9 | 9.6 |
| −15 °C | 8.2 | 7.1 | 8.6 |

Smart mode runs out at about −12 °C; Power mode covers the design day with a 5 % margin before defrost.
Silent (60 Hz, 7.5 kW at −2 °C) runs out at about −7 °C. A capped mode on a cold day is also when P26/P27
would switch on an electric backup heater, if one is wired (unknown; the power data shows no sign of one).

## The configuration

### A. User parameters (display or Smart Life app; P01, P22–P24 also from the HA dashboard now)

| Setting | Now | Set to | Why |
|---|---|---|---|
| **P22** heating curve | 0 | **1** (after step 2 of the rollout) | The controller then sets the target from its own outdoor sensor, continuously, offline, instead of a cloud schedule that changes the target in the middle of cycles (12-03 22:44: target dropped while running, compressor stopped at once). Lower water in mild weather is the main saving available: the schedule holds 43–47 °C at all outdoor temperatures seen. |
| **P24** curve slope | 6 | **8** (0.8 K per K) | With P23 below: 45 °C at −2 °C (measured anchor), 39 at +5, 35 at +10, 51 at −10, 55 at −15. The radiator law wants 45 / 38 / 35 / 48.5 / 51.5: the line fits the mild side, where the hours are, and runs 2–4 K warm on the few cold days (safe side). |
| **P23** curve ambient point | 23 | **29** | Anchor: 20 + 0.8 × (29 + 2.3) = 45. Range 0–40 leaves 11 steps each way. **This is the comfort knob**: one step of P23 is 0.8 K of water and about 0.5 K of room (room sensitivity 0.6 K per K of water, from the loss and radiator constants). For a 22 °C house start at **P23 = 26**. |
| **P05** heating target | 45 (scene) | leave 45 | Ignored while P22 = 1; stays the fallback if the curve is switched off. |
| **P01** restart differential | 2 | **5** (optional, step 4) | Measured: 2 gives a restart 3 K below target, 5 gives 4 K; the boost is 10 min either way. 5 means 6–13 % fewer starts for the same electricity. Second-order; skip if the extra 1 K water swing is not wanted. |
| P25 frequency after target | 0 | keep 0 | 1 was tested on 12-03: 70 Hz held, runs halved, more energy at the worst COP. |
| P09–P16 defrost | factory | keep | 4 defrosts in 48 h at −2 °C, 1–2 min each. Nothing to gain. |
| P17 disinfection | 0 | keep 0 | No tank. |
| P26 backup heater below | 0 °C | **−20 if a heater is wired**, else irrelevant | With P27 = 30 min it would add resistive heat whenever a boost takes longer than 30 min below 0 °C. Check the wiring (terminals for the pipeline heater, technical manual § 6.2). |
| **F04 / F06** circulation pump | Manual, 75 % | **keep** | 1.53 m³/h gives ΔT 3.5 K at the floor and 5.6 K in the boost (manual: 4–7 K normal), 1.5 K lower flow temperature than Auto's 5 K for the same return, and the pump runs through the off period so the return sensor stays live. Auto ran the pump at maximum during every off period and at 1.1 m³/h while settled. Raise to 80 % only if the boost ΔT exceeds 7 K in cold weather. |
| F02 pump after target | ? | 1 (keep running) if F04 ever goes back to Auto | A stopped pump in the off period made the controller read stagnant water (12-03 23:20–00:22: off periods of 17–18 min, restarts at target − 7). |
| **Frequency mode** | scene: Smart by day, Silent at night and 15:45–18:40 | **Smart**; **Power below −9 °C** (automation, step 5); **Silent only where noise matters** | Silent has no settled-phase advantage (same fan speed, COP 2.09 vs 2.16) and its 60 Hz boost reports COP 1.64 against 1.89 at 70 Hz; it also runs out of capacity at about −7 °C. If night quiet is wanted, the pump's own "Timing Silent" (display, § 11.4.5 of the manual) does it offline; cost about 2 % of the night's electricity. |

### B. The Smart Life scene

Retire its **heating-target** action once P22 is on (it would still write P05, harmlessly, but muddles the
history) and its **mode** action (replaced by the automation). If it exists for a tariff or noise reason,
keep that reason and tell me: the curve can carry a night offset only through P23, which the HA automation
could schedule.

### C. Factory parameters (password 4180): change nothing without Power World

The remaining losses sit here, and the two mechanisms interact:

- **"Frequency low limit in constant" = 40 Hz** (DP 120[2], meaning inferred from the name and the 40 Hz floor
  seen in every cycle; unconfirmed). The speed table starts at 30 Hz. At 30 Hz the model gives continuous
  running down to −2 °C and 1.5 instead of 2.1 starts per hour at +5 °C.
- **"Heating main valve automatic adjustment lower limit"** band 03 = 90 steps (DP 122[15]): the valve stops
  at 90 in every cycle while the computed suction superheat sits at 1–3 K, below the 4–7 K targets. A lower
  compressor speed with the same valve floor would push superheat towards 0 (liquid to the compressor), so
  the floor cannot be lowered alone.
- "Heating main valve initial opening" band 03 = 250: the valve starts fully open and needs 30 min to close,
  which is the slow low-output phase of every cycle.

Questions for `technical@powerworld-e.com` (with the two findings files attached): (1) Which parameter sets
the heating floor of 40 Hz, and is 30 or 35 Hz allowed for this compressor at −5 to +10 °C? (2) Which outdoor
bands do valve entries 00–07 cover, and are 250 / 90 right for band 03 given superheat 1–3 K at 40 Hz?
(3) Can the heating maximum be set per mode? (4) Is the water-flow figure from DP 140 calibrated, and
what does "Power linear compensation coefficient 75" scale?

### D. HA additions (deployed 2026-12-04, repo commit of the same date)

- `number.heat_pump_restart_differential_p01`, `number.heat_pump_curve_ambient_point_p23`,
  `number.heat_pump_curve_slope_p24`, `switch.heat_pump_heating_curve_p22` (DP 118 indexes 0, 12, 13, 11);
  dashboard section "Heating curve and cycling".
- `sensor.heat_pump_curve_target`: what the curve computes now, for checking the pump follows it.
- **Metric**: `sensor.heat_pump_degree_hours_total` (integral of indoor − outdoor), daily meter
  `sensor.heat_pump_degree_hours_today`, `sensor.heat_pump_electricity_per_degree_day`. Baseline from the
  48 h before any change: **2.59 kWh per degree-day** (133.5 kWh over 48 h, mean difference 25.8 K).
- Automations (`heatpump_automations.yaml`): mode by outdoor temperature, **shipped disabled**; notification
  on a fault or more than 3 starts in an hour.
- `tools/param_write.py`: one-index write with read-back, for settings the dashboard does not expose.

## Rollout, each step with its check

1. **Done:** entities, metric and automations deployed; P22 off; nothing on the pump changed (test values
   restored, verified by read-back).
2. **Owner:** disable the Smart Life scene (or delete its target and mode actions). Check: no target change in
   HA history at 05–07, 13 or 18–20 h the next day.
3. **Curve on**, in the morning: set P24 = 8, then P23 = 29, then P22 on (dashboard). Checks within the hour:
   `sensor.heat_pump_curve_target` reads 45 ± 1 at −2 °C; the pump stops at return = curve target + 2 and
   restarts 3–4 K below it. Over 24 h: indoor within 0.5 K of before. Then the pivot rule: room steadily
   low or high → P23 ± 2 per K of room; right at −2 °C but low on colder days → P24 + 1 and P23 − 3 (keeps the
   anchor). Mild days need the opposite sign.
4. **P01 = 5** (optional), a day later. Check: starts per hour and run length against the model table.
5. **Enable the mode automation** once step 2 is done. Check at the first cold spell below −9 °C: mode flips to
   Power within 30 min, and back to Smart above −6 °C.
6. **Judge** with kWh per degree-day over at least 3 whole days per state, same instrument, days with similar
   wind and sun. Expect the saving to appear in mild weather (target 39 instead of 43–47 at +5 °C) and almost
   none at −2 °C, where the anchor keeps the target where it was. A reasonable season estimate is 8–12 % on
   electricity; it is an estimate, not a measurement.
7. **Later:** external heat and electricity meters; Power World's answers; then, and only then, the floor and
   valve experiment, one change at a time with superheat and discharge temperature watched.

## Unverified or open

- The loss coefficient was measured over a 4 K span of outdoor temperature; the curve's cold end is
  extrapolated from it and from the radiator law. The first week below −5 °C is the test.
- Whether a backup heater is wired (P26/P27 relevance).
- The restart rule's exact form: target − 3 at P01 = 2 and − 4 at P01 = 5 are measured; what P01 = 8 would give
  is not.
- The meaning of the factory entries named in § C.
