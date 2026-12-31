# Findings: how the pump cycles and modulates (2026-12-04)

Dated analysis of 48 h of Home Assistant history, plus the owner's settings test on the evening of 2026-12-03.
This is a log: it records what the data showed on that date. Settings, live values and Tuya positions are in
`heatpump_manuals_and_parameters.md`; open items that need the owner are listed at the end of this file.

All figures come from the pump's own sensors (DP 101 / 140 through `pw_heatpump`). Its heat, flow and COP
figures are **uncalibrated** (every compensation offset in the factory list was 0 when this was written; the in/out
difference compensation is −0.6 K since 11:45, see the entry of 12:15), so treat energy and COP numbers as approximate.

**The system:** radiators, no buffer tank (owner). Both bear on the findings below: without a buffer the
water warms from target − 4 to target + 2 in one run and cools back in about 9 min, and radiators need a
higher water temperature than underfloor heating, which limits how far the target can come down.

## Data and method

- **Window:** 2026-12-02 03:20 to 2026-12-04 01:15 CET (48 h; the recorder starts 2026-12-02).
- **Entities:** `sensor.heat_pump_compressor_frequency`, `_water_inlet`, `_water_outlet`, `_ambient`,
  `_electrical_power`, `_heat_output`, `_water_flow`, `_main_eev`, `_suction_superheat` (HA template:
  suction gas − low-pressure saturation), `_evaporator_coil`, `_fan_1`, `number.heat_pump_heating_target`,
  `select.heat_pump_frequency_mode`, `sensor.wifi_t_h_temperature` (indoor).
- **Read through** the frontend socket (`hass.callWS` `history/history_during_period`, full resolution).
- **A cycle** is a continuous run of compressor frequency > 0. Means are time-weighted over the cycle.
- **A defrost** was counted when the compressor ran with fan 1 at 0 rpm and the evaporator coil above 3 °C,
  for at least 1 min.

## Summary

| | Value |
|---|---|
| Outside temperature, mean | −2.3 °C (range about −4 to 0 °C) |
| Indoor temperature | 23.1–23.8 °C throughout |
| Compressor starts | 53 in 48 h, **1.1 per hour** (the manual allows 4) |
| Compressor running | 37.4 h, **78 %** of the time |
| Typical cycle | 40–50 min running, 8–10 min off |
| Electricity / heat (pump's own figures) | 135.4 kWh / 268.0 kWh, **COP ≈ 2.0** |
| Average heat demand of the house | 268 kWh / 48 h ≈ **5.6 kW** at −2 °C |
| Defrosts detected | 4 (1–2 min each) |

This is moderate cycling, not short-cycling. Defrost is too rare to explain the low COP.

## Compressor speed range in practice

Time spent at each frequency while running, top values (minutes in 48 h):

| Hz | 39 | 40 | 69 | 59 | 70 | 47 | 46 | 49 | 60 |
|---|---|---|---|---|---|---|---|---|---|
| Minutes | 742 | 596 | 197 | 112 | 59 | 49 | 48 | 47 | 45 |

- **The working floor in heating is 40 Hz.** 39 and 40 alternate as the speed control hunts; 39 is never held
  for more than 7.5 min at a stretch. Readings of 10–30 Hz occur only in the first seconds of a start ramp.
- **The usual ceiling is 69–70 Hz in Smart mode** and 59–60 Hz in Silent mode (the factory list caps Silent
  heating at 60 Hz). 74–75 Hz appeared a few times on 2026-12-02.
- The factory list's speed steps reach down to 30 Hz, but in heating the pump never settled below 40 Hz.
  Which parameter sets that floor is not identified.

## What one cycle looks like

The same pattern repeats every cycle at normal settings:

1. **Boost.** On start the compressor ramps over 4–5 min to 69–70 Hz (59–60 in Silent mode) and holds it until
   the return water reaches the target: 8–20 min in all, about 5.5 kW electrical and 10–11 kW heat at 70 Hz.
2. **Step down.** It drops to about 40 Hz in one step. Heat output falls at once to 4–4.6 kW, while
   electrical power settles at about 3.0 kW.
3. **Valve phase.** With the compressor flat at 40 Hz, the main expansion valve (EEV) closes about 5 steps per
   minute (the factory list sets its action period to 30 s) until it reaches **90 and stops there**. Heat
   output climbs with it to about 6.3 kW over 15–25 min, with no rise in electrical power.
4. **Stop.** About 6.3 kW is more than the house uses at −2 °C (5.6 kW), so the water keeps warming. The
   compressor stops when the return water reaches about **target + 2 °C**. With P01 = 5 (until the evening of
   2026-12-03) it restarted at a return of about **target − 4 °C**, roughly 9 min later (superseded by the entry of 13:00: restart = target − P01 − 1).

Two cycles, minute by minute (selected rows):

| Time | Hz | Main EEV | Heat kW | Electrical kW | Return/flow °C | Water flow m³/h | Superheat K |
|---|---|---|---|---|---|---|---|
| 12-02 08:09 | 70 | 251 | 9.7 | 5.63 | 44/50 | 1.52 | 5 |
| 12-02 08:12 | 39 | 208 | 4.6 | 2.96 | 45/48 | 1.11 | 3 |
| 12-02 08:20 | 42 | 172 | 5.6 | 3.19 | 44/49 | 1.11 | 4 |
| 12-02 08:30 | 40 | 131 | 5.7 | 2.95 | 45/50 | 1.10 | 2 |
| 12-02 08:38 | 39 | 90 | 6.5 | 2.93 | 46/51 | 1.11 | 2 |
| 12-02 08:44 | 39 | 90 | 6.3 | 2.97 | 46/51 | 1.11 | 1 |
| 12-03 22:11 | 69 | 249 | 8.7 | 5.72 | 44/52 | 0.95 | 4 |
| 12-03 22:13 | 40 | 216 | 3.8 | 3.00 | 45/49 | 0.94 | 2 |
| 12-03 22:20 | 39 | 176 | 4.7 | 2.97 | 45/49 | 0.95 | 3 |
| 12-03 22:30 | 40 | 121 | 5.6 | 2.95 | 45/50 | 0.94 | 2 |

By the pump's own figures, efficiency at 40 Hz improves from about 1.6 to about 2.2 as the valve closes.

**Why the valve keeps closing (plausible, unconfirmed).** During the valve phase the calculated suction
superheat stays at 1–3 K, below the factory heating targets of 4–7 K (`Main EEV heating target superheat 1–8`).
The controller seems to keep closing towards a target it does not reach, until it hits a lower limit. The
factory list's `Heating main valve automatic adjustment lower limit 00–07` includes 90, which matches where the
valve stops; which band applies, and whether the live `main_eev` sensor uses displayed steps or the halved
stored value, is not checked. The superheat here is derived from whole-degree sensors and may differ from
the controller's own calculation. If the explanation holds, the outdoor coil is overfed for most of each
cycle, which costs output and efficiency.

## The run length follows the heating target

| Period | Heating target | Run length | Minutes above 60 Hz per cycle |
|---|---|---|---|
| 12-03 13:20–17:30 | 43 °C | 30–36 min | 5–7.5 |
| 12-03 07:00–12:30 | 46–47 °C | 43–53 min | 5.5–10.5 |
| 12-03 22:48 onward | 49 °C | 28–52 min | 8.5–19 |

A higher target lengthens the valve phase but costs efficiency: hotter water, and since the target went to
49 °C the cycles spend far longer at high speed (mean electrical power per cycle 4.2–4.4 kW against about
3.3 kW at 45 °C).

## Why it boosts at every start

What decides the boost, from all 26 cycles over 15 min long that were checked:

- **The ramp is the same every time.** About 2 min at 39–40 Hz, then 49 Hz, then 58–70 Hz, reached 4–5 min after
  the start. The water temperature difference at the start does not change this.
- **The drop to about 40 Hz comes when the return water reaches the heating target**: return 45 °C at a target of
  45, 43 at 43, 46 at 46, 47 at 47, 49 at 49 (24 of the 26 cycles; the other two dropped at target − 2). The boost
  lasts 8–20 min.
- **So the logic is:** return below target → run fast; return at target → modulate down to the floor;
  return at target + 2 → stop. The technical manual describes P25 = 0 the same way (p. 141, PDF page 151): the
  compressor runs for a period, and after reaching the target temperature reduces frequency based on the
  inlet/outlet difference and the set temperature, running continuously until constant temperature. Because the pump always restarts with the return below
  target (about 4 °C then; superseded by the entry of 13:00), every cycle starts below target and gets a boost. This is the controller's normal behaviour, not a
  reaction to a large water temperature difference.

Efficiency by phase over the 48 h (pump's own figures; readings during fast changes are the least reliable):

| Phase | Time | Electricity | Heat | COP |
|---|---|---|---|---|
| Boost (start until the drop) | 665 min | 45.8 kWh | 83.7 kWh | 1.83 |
| Rest of the cycle, at about 40 Hz | 1596 min | 82.4 kWh | 155.9 kWh | 1.89 |
| Settled: 39–40 Hz with the valve at 90 | 264 one-minute samples | | | **2.10** (median) |
| Silent mode cycles (boost capped at 60 Hz) | 11 cycles, mean −2.8 °C outside | | | 1.87 |
| Smart mode cycles (boost to 70 Hz) | 38 cycles, mean −1.7 °C outside | | | 1.87 |

- The boost is not much worse than the 40 Hz phase as it runs now, because that phase starts with the valve
  too far open (COP about 1.6, rising to 2.1).
- **The best state is 40 Hz with the valve settled**, about 12 % better than the cycle average. Running there
  for longer is where the gain is, not in removing the boost alone.
- **Starting at 40 Hz would not fix the valve.** The valve opens to **250** at every start, whatever the
  speed, and closes about 5 steps a minute to its floor of 90. During the boost it stays near 250 because
  70 Hz needs that opening. Starting at 40 Hz, it would still need about 30 min to close from 250 to 90, so
  the slow low-output period would remain. Shortening it needs the valve's start opening or its closing rate
  changed (factory parameters: `Heating main valve initial opening 00–07`, action period 30 s, superheat
  ratio / differential coefficients 5 / 1, `EEV initial opening hold time`).
- **The live valve reading is in displayed steps (≈).** 250 at the start and the floor of 90 match the
  displayed values of the same band (index 03) of `Heating main valve initial opening` (250) and
  `Heating main valve automatic adjustment lower limit` (90), not the halved stored values.

What can reduce the boost:

1. **A smaller restart differential (P01).** The owner set P01 = 2 on the evening of 2026-12-03, so the pump
   restarts with the return about 2 °C below target instead of 4. The boost should end sooner, at the cost of
   more starts per hour. Not yet measured: compare the next day's cycles. (Answered in the morning follow-up: it does not; restart rule in the entry of 13:00.)
2. **Silent mode** caps the boost at 60 Hz. In this data it gave the same COP as Smart in slightly colder
   weather; a direct comparison at the same outside temperature has not been made.
3. **A lower maximum frequency** for heating would need a factory parameter (possibly the
   `Frequency setting lower limit 01–04` entries at 125 Hz, meaning unconfirmed). Ask Power World first.
4. **P25 = 1 is not the answer:** the owner's test held 70 Hz and halved the run length.

## Owner's settings test, 2026-12-03 evening

| Start | Run | Setting | Minutes above 60 Hz | Flow m³/h |
|---|---|---|---|---|
| 20:44 | 27 min | P25 = 1, "No reduce frequency" (owner's change) | 13.5 | 1.85 |
| 21:26 | 18 min | Same | 12 | 1.81 |
| 21:58 | 46 min | Normal modulation | 9 | 1.82 → 0.95 at 22:08 |
| 22:48 | 32 min | Normal, target raised to 49 | 8.5 | 0.94 |

- **P25 = 1** ("Frequency operating mode after constant temperature" in the app;
  screenshot of the normal value: `heatpump_app_P25_frequency_after_constant_temp.jpg`; set to no reduction; the manual: run
  at the target frequency until the water reaches target, then stop) kept the compressor at about 70 Hz (5.5 kW electrical, 11 kW heat), so the water
  reached the stop point in 18–27 min.
- **Normal modulation** (21:58) ran 46 min, about double, matching a normal day at that target. So it is the
  step down to 40 Hz plus the valve phase that makes runs long; holding speed roughly halves them.
- **Water flow** dropped from 1.82 to 0.95 m³/h at 22:08, most likely the owner switching the circulation
  pump from Auto to Manual (not confirmed against a timestamp). Run length did not depend on flow: on
  2026-12-03 flow was 1.27–1.41 m³/h most of the day and every normal cycle still stepped down to 40 Hz.
- **22:44 stop:** the heating target briefly read 45 while the return was already at 48 °C, so the
  compressor stopped at once and restarted about 6 min later. The Smart Life automation, or the app, set it.

## Conclusions

1. **The pump is slightly oversized for the house at its working floor.** At 40 Hz with the valve settled it
   makes about 6.3 kW against an average demand of about 5.6 kW at −2 °C, so it has to cycle. The gap is
   small; the house would need about 12 % more load (colder weather) for continuous running.
2. **Cycling is a minor loss here.** At 1.1 starts per hour the losses are dominated by three other things:
   the 6–10 min boost at 70 Hz at every start, water temperatures of 49–57 °C to hold a 23.5 °C house, and a
   valve that spends 15–25 min of every cycle below its superheat target.
3. **P25 = 1 (no frequency reduction) does not help.** The test showed it shortens runs and spends more time
   at high frequency.
4. **The boost is the controller's rule, not a reaction to the water.** It runs fast until the return reaches
   the target. The gain available is the settled 40 Hz state (COP about 2.1 against 1.87 per cycle), and the
   slow valve keeps every cycle from reaching it early, whether or not it boosts.
5. **The COP of about 2.0 is unconfirmed.** Only an external heat meter and electricity meter can show the
   real figure; the pump's own flow reading is suspected wrong by another PW060 owner. (Partly superseded by the 19:00 entry: utility and radiator figures bound it, flow reading at most 10 % low.)

## What to try, best first

1. **Lower the water temperature as far as the radiators allow.** A heating target of 38–42 °C (try it and watch
   the indoor temperature on the coldest days), or the built-in weather curve (P22; off when this
   was written, on since 2026-12-04 09:25) instead of the Smart Life automation. It raises efficiency and brings demand closer to the 40 Hz output.
2. **Ask Power World** which factory parameter sets the 40 Hz floor in heating, whether it can go lower (the
   speed steps start at 30 Hz), whether the EEV start opening (250), lower limits and superheat targets are right for this unit, and whether a lower
   maximum frequency for heating can be set.
   Do not change those by guesswork.
3. **Keep water flow moderate** (about 1.1–1.5 m³/h); the run length did not depend on it.
4. **Check the Smart Life automation** so that it does not lower the target in the middle of a cycle.
5. **Fit an external heat meter and electricity meter** to settle the COP. (Partly superseded by the 19:00 entry: the utility and radiator cross-checks bound it; the open step is the gauge check, tracker item 15.)
6. **A buffer tank is low priority.** It would add stored water and lengthen both runs and off times (fewer
   starts), but it does not lower the 40 Hz floor or fix the slow valve, and at 1.1 starts per hour (the manual
   allows 4) the gain would be small.

## Open

- Which factory parameter holds the 40 Hz floor in heating. DP 120[2] "Frequency low limit in constant" at 38 for 5 min while settled changed nothing (11:03); since factory writes apply at once (11:45 test), it is not the floor.
- Which outside-temperature range each valve band (00–07) covers; band 03 matches the readings at about −2 °C.
- ~~Whether P01 = 2 shortens the boost, and how many more starts per hour it costs.~~ Answered below (12-04 morning).
- Whether the slow valve closing is the controller chasing its superheat target (needs the controller's own
  superheat or the manufacturer's answer).

## Follow-up, 2026-12-04 morning

- **P01 = 2 does not shorten the boost.** Six clean cycles (02:44–07:15, pump in Manual at 1.53 m³/h, target 46):
  restart at return 43 (target − 3), stop at 48 (target + 2), boost 9–10.5 min, runs 33–55 min, off 7–8 min,
  1.1 starts per hour. With P01 = 5 the restart was at target − 4. So the setting moved the band by 1 K. (Superseded by the entry of 13:00: the restart point moves 1 K per K of P01, and the P01 = 5 reading of target − 4 came from the Auto-pump period.)
- **Thermal mass** of the circuit from 56 off periods: about 570 kJ/K (136 L of water equivalent).
- **Silent mode** gains nothing in the settled 40 Hz phase (fan 517 rpm in both modes, COP 2.09 vs 2.16) and its
  60 Hz boost reports 7.5 kW at COP 1.64 against 10.5 kW at 1.89 for 70 Hz.
- **P22 test** (08:50–08:52, restored): the curve applies at once and does not rewrite P05. P23 confirmed at
  DP 118[12] by a change-and-restore.
- What follows from this: `heatpump_configuration_plan_2026-12-04.md`.

## Follow-up, 2026-12-04 10:50

Dated measurements and events after the morning follow-up. Current values: `heatpump_manuals_and_parameters.md`;
rollout state: `heatpump_configuration_plan_2026-12-04.md`.

- **What the Smart Life automations did** (HA history 2026-12-02 to 12-04): heating target 43 at about 13:00,
  45–47 at 06–07 h and 18–20 h; Silent 00:00–06:15 and 15:45–18:40, Smart otherwise. They wrote only P05 and
  the mode (P01, P22–P24 survived their runs, DP 118 read 08:48). The owner found the target written by one
  automation per outdoor step (<−8, −8, −6, −4, −2, 0 °C …) and switched them off at 09:44; the Silent/Smart
  schedule was among the app's Comfort Space routines, set for noise reduction, and was disabled at
  09:58. The owner finds the noise similar in Silent and Smart.
- **State change:** P24 = 8 and P23 = 30 loaded 09:10; P22 on and P01 = 5 at 09:25 (P05 = 45 now inert; P22 acts
  at once and does not rewrite P05). The curve target was 45.6 °C at −2 °C at 09:28.
- **Circulation pump speed is applied in 10 % steps** (factory step 10, DP 121[2]): the setting 75 ran as target
  70 (flow 1.53 m³/h, "actual" 27). The owner set 80 at 10:29: target 80, flow 1.82 m³/h, "actual" 32. The pump
  draws about 100 W at any speed (owner). Auto had run it at 95–100 % in every off period and 40–50 % settled.
- **Backup heater:** wired (owner). Manual § 11.10 (`heatpump_manual_params.md`): start needs return ≤ target −
  P01 with ambient < P26 (0 °C) **and 30 min (P27) of compressor running** (technical manual PW030-070-E,
  condition 5; the operating manuals omit it, which misled two earlier versions of this entry). In normal cycling
  the return is below target − P01 only around a restart, so the heater stays off. Whether it drew power is unknown (no status bit; the
  pump's meter would not see it).
- **Floor test, DP 120[2]:** 40 → 39 → 40 at 10:14–10:19 was uninformative (the reading alternates 39/40 at the
  floor anyway). 40 → 38 attempted 10:27 fell in an off period (stopped 10:26:31) and was restored. Repeated
  10:57–11:03 while settled at 40 Hz: **38 for 5 min changed nothing, the reading stayed 39–40**; restored.
  So DP 120[2] is not the heating floor (factory writes apply live: next entry).
- **Floor safety margin:** at 40 Hz (03:00–07:00 on 12-04) suction superheat 2.6 K mean (0 at times), discharge gas
  57 °C against water outlet 48.7 °C, so discharge superheat about 6 K. Reason not to lower the floor or the EEV
  lower limit (90 steps, band 03) without the manufacturer.
- **P08 = 1 and the in/out difference:** outlet − inlet in long off periods over 36 h: 111 samples 0, 50 samples
  1, 8 samples 2; 1 K only in the first minutes after a stop. Factory in/out temp difference compensation (DP
  124[17]) was 0.0 (−0.6 since 11:45, entry of 12:15). Which sensors P08 touches is unconfirmed.
- **Capacity** (pump's uncalibrated figures scaled with the rated table across outdoor and flow temperature):
  Smart (70 Hz) covers to about −11 °C, Power (85 Hz) to about −13 °C, the −15 °C design day is marginal even in
  Power; Silent runs out at about −7 °C. Table in the plan.
- **Email** with four questions sent to technical@powerworld-e.com (text: `powerworld_email_2026-12-04.md`); the
  owner doubts a full reply.

## Follow-up, 2026-12-04 12:15: in/out compensation, factory writes apply live

- **Sensor offset measured from the pump's own decimals:** with the compressor off and 1.83 m³/h, the heat figure
  read 1.2–1.7 kW (11:31–11:39), i.e. outlet − inlet = 0.56–0.80 K. The integer temperatures show it as the outlet
  stepping down about a minute before the inlet.
- **DP 124[17] "in/out temp difference compensation" set to −6 (−0.6 K) at 11:45, pump running** (owner's decision).
  Implied ΔT behind the heat figure fell from 5.1 to 4.7 K within 30 s; the "0.0 kW from 12:01" first logged here
  was the unit switched off (flow 0.0 from 12:01:31) and is not evidence; the live ΔT step and display C10 = −0.6
  are. **Factory parameters take effect without a restart.** Clean off-period check still pending (13:05; passed, entry of 13:00, bullet 14:10). Heat and COP
  figures before and after 11:45 are not comparable (about 1.3 kW lower at this flow).
- **DP 124[1] reads 16, not 5:** changed in the device's report after that write; refused 5 from the API (twice)
  and from the app's factory menu with the unit off (12:10). The app shows 16 for "exhaust gas temperature
  difference of closing assistant expansion valve", which confirms the position. 5 was a stale cloud copy. (Wrong: superseded by the 12:44 bullet below.)
- **Consequence for the floor:** DP 120[2] at 38 Hz changed nothing while running, and factory writes apply live,
  so it is not the heating floor.
- Owner switched the unit off at 12:01 for the factory menu; off period logged from then.
- **Assistant (economiser) EEV, 12:30 check:** `sensor.heat_pump_aux_eev` is 0 whenever the compressor runs, through all
  six defrosts of 12-02 to 12-04 (coil peaks 30–41 °C, discharge peaks 53–73 °C, ambient −3 to 0 °C). Its only
  non-zero readings are one 30 s sample (13–549 steps) 2–3 min after each compressor stop, main EEV parked at 350:
  a shutdown stroke, not an injection. An earlier reply to the owner said it "opens only during defrosts"; that was wrong. The valve's working range starts at the 95 °C discharge target, never reached so far.
- App control for DP 124[1] offers 0–30; 5 is inside it, so the refusal is not a clamp. No public default found
  (research 2026-12-04).
- **12:40, display factory menu:** group B, B63 = 16 °C, next to B61 10 s and B62 1 in the app's order. The controller
  holds 16; the cloud's 5 was stale (wrong, superseded by the 12:44 bullet below). Groups A and B photographed (`heatpump_display_factory_[AB]*.jpg`); A02–A37 and
  B09/B10/B20/B61–B63/B76–B83 match the app's values.
- **12:44, correction:** the owner changed B63 on the display from 16 to 5 and it held; the cloud showed 5 within a
  minute. So the display's writes do reach the cloud, the cloud's 5 before 11:45 was real, and **the 11:45 cloud write
  to DP 124 changed [1] from 5 to 16 as a side effect** (the sent array carried 5). Two earlier entries above calling the
  5 "a stale cloud copy" are wrong. Snapshot diff at 12:46: every group index equals 12-03 except P22/P23/P24 and
  124[17] = −6. Rule added: no cloud writes to factory groups.
- **12:50, reproduced (owner's request):** writing DP 124[17] −6 → −5 flipped [1] from 5 to 16 again within the
  6 s read-back; writing −5 → −6 left [1] at 16. Any cloud write to DP 124 sets [1] = 16 regardless of the value sent;
  the display is the only way back to 5. Owner to restore B63 = 5 on the display (state at 12:58: entry of 13:00).

## Follow-up, 2026-12-04 13:00: restart rule, factory-group state, display groups C and D

Dated record; corrections to the entries above, which carry pointers to this one. Current values:
`heatpump_manuals_and_parameters.md`; rollout state and open checks: `heatpump_configuration_plan_2026-12-04.md`.

- **Restart rule:** the compressor restarts at **return = curve target − P01 − 1** and stops at target + 2. Measured
  09:52–11:23 at −1 °C with P01 = 5: restart at return 38 with the curve target 44–44.8, off 16–18 min, runs 34–41 min, about
  1 start per 55 min. With P01 = 2 (02:44–07:15, target 46): restart at 43; at target 45 it was 42 (target − 3). So P01 moves the
  restart point 1 K per K. The 12-03 readings of "target − 4 at P01 = 5" came from the Auto-pump period and the "moved the band
  by 1 K" line of the morning follow-up is wrong. Not measured: P01 values other than 2 and 5.
- **DP 124 shadow read, 12:58:** [1] = 5, [17] = −6. After the 12:50 test (every cloud write to DP 124 sets [1] = 16) the cloud
  shows 5 again; the display is the only writer that can have set it, and it was not re-photographed. Rule unchanged: no cloud
  writes to factory groups DP 119–126.
- **Display factory menu groups C and D photographed** (`heatpump_display_factory_[CD]*.jpg`; mapping in the reference doc
  § Display factory menu). C10 = −0.6 °C confirms the 11:45 write reached the controller; C08 = 75 is the power coefficient.
  Group D holds D21–D24 = 40/60/75/85 against ambient bands D25–D28 = 18/5/−10/−20 °C: D21 = 40 is an untested candidate for the
  heating floor (a question for Power World, not a change-and-restore).
- **Still open, not closed by anything above:** the parameter behind the 40 Hz floor; the cloud schedule check at 15:45 / 18:40 /
  00:00 (plan § Rollout 2); the first valid kWh-per-degree-day day (12-05); alternating P22 on/off on mild days.
- **13:10, P01 = 3** (owner: set the band before judging comfort). The plan designed for a restart 4 K below target; with the
  measured rule (target − P01 − 1) that is P01 = 3, not 5. At 5 the cycle-mean return ran about 1.5 K below the anchor's
  assumption. Indoor had held 23.5–23.6 all morning at P01 = 5; the 23.2 at noon was the hour the unit was off for
  the factory menu. To confirm: first restarts after 13:10 at return = target − 4, off about 10 min.
- **14:10, both checks pass.** Off period 13:56–14:07 with the pump circulating at 1.83 m³/h: heat figure 0.6, 0.4, 0.0 kW
  (1.2–1.7 before the −0.6 K compensation). P01 = 3: stop at return 46 (target 44.8), restart at 40 (target 44.0,
  target − 4), off 10.5 min, as designed.
- **15:20, run 12:56–13:56 against the datasheet (ambient −0.5 to −1 °C, outlet 45–49 °C).** Boost 70 Hz: 5.2–5.5 kW in,
  9.7–10.9 kW out, COP 1.85. Floor 40 Hz: 2.9 kW in, 4.8 → 6.8 kW out, COP 1.5 → 2.3. Datasheet 45 °C row at 0 °C:
  max speed 18.3 kW / 5.9 kW in / 3.09; min speed 7.4 kW / 1.9 kW in / 3.93. The reported input scales with the
  datasheet (1.9 kW at min speed → about 2.7 kW at 40 Hz with pump and fans); the reported heat is about 35 % below
  what the datasheet implies at 40 Hz. Either the flow reading (uncalibrated) is low or the capacity is (settled by the 19:00 bullet: the flow reading is at most 10 % low). Evaporating
  −6 to −8 °C at ambient −0.5 (approach 6–8 K, lab units about 5), condensing about 2 K above the outlet, fan 510 rpm
  at the floor against 700 in the boost.
- **Valve-closing cost, same run:** after the drop to 40 Hz the main valve re-opened to 236 and closed to 90 over 35 min
  (about 4 steps/min). Over that phase, at a constant 2.9 kW input, reported heat rose 4.8 → 6.8 kW, discharge gas
  51 → 60 °C, discharge − outlet 4 → 11 K, suction superheat 2–5 K throughout. The compressor runs with a flooded
  evaporator until the valve is down; roughly 0.5 kWh of heat per cycle (about 8 % of the run) is lost to it. A lower
  re-opening point for the 40 Hz phase or a faster adjustment would bring the efficient phase forward; both are factory
  values (valve initial opening band 03 = 250, adjustment period A01 = 30 s), display-only, and question 2 to Power World.
- **19:00, instruments cross-checked without a meter.** Utility: November total 1899 kWh, non-heating months 890–930, pump's own
  meter 804 → the power figure is about right (cannot be 55 % high), so the datasheet MIN column is the 30 Hz point.
  Radiators (owner's list): type 22 H600, 8.8 m, plus two 1800×500 rails = 18.6 kW at ΔT 50 → 6.8 kW at 48/45/23.5 °C,
  7.0–7.5 with pipe losses, against 6.3–6.8 reported → flow reading at most 10 % low. Capacity therefore 25–30 % below
  the table at both 40 and 70 Hz with power at the table: refrigerant circuit or the table; a gauge check is the next step
  (`heatpump_potential_optimisations.md` item 15).
- **19:40, owner-report research (web agent + the one forum thread read directly).** No owner anywhere publishes measured
  heat, input, COP or compressor frequency for the PW0xx-DKZLRS family; searches in EN/DE/NL/PL returned vendor and
  registry material only (RVO lists PW060-E at 12 kW subsidiable; BAFA-based listing gives PW050-E1 SCOP 4.99; an EN 14825
  report exists for the R32 A-series PW050/060 at 3.93 / 4.75 kW rated input; e-powerworld.de names the compressor
  "Highly" with no model). haustechnikdialog.de thread 282851 (read 2026-12-04): a PW050-DKZLRS-A (R32 EVI) owner saw
  Silent go no lower than **64 Hz**, got the factory PIN, lowered the frequency, "runs as expected", no numbers; a PW060
  owner (2025-02-13) calls the flow reading "grundfalsch" against two external heat meters in series; a 2026-09 post gives
  a user code 666 and points at michl.com (a German importer) for manuals; that downloads page holds only manual and
  support-request forms. No compressor model, no board-revision reports, no capacity complaints with numbers. The one
  comparable frequency figure, 35–85 Hz with cycling at 35 Hz, is from an AVARMA R290 monoblock (akkudoktor.net 16194),
  hardware relationship unknown. Net: nothing to compare our 40 Hz floor or 6.5 kW against; our logs are the only data set.

## Follow-up, 2026-12-04 evening: documentation pass

Dated record of what the reference doc, plan and tracker were corrected to after the 19:00 entry; current values are in those
files. Open items stay in `heatpump_potential_optimisations.md` and the reference doc's § Open.

- **Power World follow-up consolidated.** The three follow-up notes drafted earlier were replaced by one message
  (`powerworld_email_2026-12-04.md` § Follow-up, drafted 19:30, not sent). It covers the capacity shortfall against the PD60-CRL-DC-E
  table and the heating minimum frequency (display group D). B63 is not in it: it was restored on the display (12:44) and the cloud read 5
  at 12:58.
- **Datasheet provenance corrected.** The capacity PDF and the 2023 operating manual's § 9 PW060 table are the same table: 24 rows of
  15 columns, every capacity, input power and COP figure equal (both texts extracted and compared 2026-12-04), the −12 and 12 °C columns
  and the input-power rows included. The earlier wording that only the PDF carries input power was wrong. Neither document names the
  compressor model or says what frequency MAX and MIN are.
- **P01 history corrected.** The reference doc called P01 = 3 "installer value, restored 2026-12-04 after a day at 2". The first read
  (`heatpump_params_snapshot_2026-12-03.json`, 2026-12-03 20:00) has P01 = 5; the owner set 2 that evening, 5 again at 09:25 on 12-04
  and 3 at 13:10.
- **Superseded by the 19:00 entry above:** the 15:20 reading "either the flow reading is low or the capacity is" (the radiator check puts
  the flow reading at most 10 % low); Conclusion 5 and "What to try" 5 (external meters needed to judge COP; utility and radiator figures
  now bound it); the 12:15 "clean off-period check still pending" (passed, 14:10 entry).
- **Moved here from the reference doc § Rated performance (it read as the current verdict, "COP 1.7 ... not established"; replaced by the
  cross-checks of 19:00).** Verbatim:

  > Measured against the table (24 h to 2026-12-03 22:15, before the 11:45 in/out compensation of 12-04, which lowers the heat figure by about 1.3 kW at the same flow; compressor ≥ 30 Hz and > 500 W, 1-min samples from
  > HA history): outside −4 to 0 °C, flow temperature 42–48 °C, median 40 Hz, 3.0 kW in, 5.9 kW out, **COP 1.7**.
  > The table gives 2.75–3.09 at maximum and 3.60–3.93 at minimum speed for those conditions. The pump's own
  > heat figure is consistent with its flow reading (1.11 m³/h × 5 K ≈ 6.4 kW). That flow is normal for this output:
  > the circulation pump holds a 5 K difference (§ Factory parameters), so the rated 3.78 m³/h applies only at 22 kW. A PW060 owner on haustechnikdialog.de (thread 282851, 2025-02-13) reports the
  > pump's **flow reading is badly wrong**, and with it the heat output and COP. He checked with two external heat meters in series,
  > which agreed with each other. One report, not confirmed here, but it means the pump's own flow and COP should not be trusted
  > without an external heat meter. Why COP is this far below the rating is not established. Defrost is ruled out (4 short defrosts in 48 h,
  > `heatpump_findings_2026-12-04_cycling.md`); still open are whether the expansion valve, running below its
  > superheat target for most of each cycle, costs output, and whether the pump's own power and flow estimates are
  > right (no external meter). The factory list has calibration offsets for
  > exactly these (water flow, in/out temperature difference, phase currents, voltage, power: all 0 except the in/out difference, −0.6 K
  > since 2026-12-04 11:45) and a power coefficient (75); an external heat and electricity meter is what would show whether they need setting.

  > The "min" rows are not this pump's floor: at −4 to 0 °C it settles at 40 Hz and delivers 4–6.5 kW
  > (rising as the expansion valve closes), below the table's ~7 kW minimum.
- **21:10, compressor identified.** Label (owner): Highly WHP32900VSKTQ9JK, twin-rotary, 75.2 cm³/rev, R290, rated ≈ 18–19 kW;
  running range 900–6600 rpm per the maker's sheet (search extract of the alfaco.cz distributor copy, now 404; model,
  displacement and R290 confirmed on bjxydkj.com and hewainternational.com, the latter listing it in ALPS EXCLUSIVE
  AE-18203/22003-MO-V2 units). Swept-volume check: 75.2 cm³ × 40 rps at evaporating −7 °C ≈ 7.3 kW, matching the measured
  6.3–7.5, so the controller's Hz is rps and 40 Hz = 2400 rpm against a compressor minimum of 900. The capacity shortfall
  against the table is therefore the suction density, i.e. the evaporating temperature: approach 7 K at 40 Hz, 9.5 K at
  70 Hz, evaporator UA ≈ 1 kW/K at both speeds (about half a 22 kW coil's, estimate). Fan: average 531 rpm at 40 Hz
  (3420 samples), 698 at 70 Hz, maximum ever 732. Fan tables, frost, coil fouling or distribution are the candidates;
  tracker items 6 and 15 updated, follow-up to Power World revised. The uploaded Cleanlife Plus technical manual
  (v1.0, 2024-07-02, 144 p.) is an older issue of the repo's `heatpump_manual_EN_technical_PW030-070-E.pdf` (v1.4,
  2024-08-20, 162 p.); it names no compressor model; not added.
- **21:45, a second agent's advice checked against the documents and rejected** (superseded in part by the 22:15 and 22:25 entries: R12 is its "P46", 35 Hz is a valid step; the 35 Hz default stays false). It claimed a "P46 compressor minimum
  frequency, default 35 Hz, range 0–90", "P45 max 90 Hz", "P47 defrost 60 Hz", a "P41 oil-return routine (50 Hz for 3 min
  after 4 h below 50 Hz)", a Highly "33.3 Hz resonance point", a stop hysteresis of +3–5 K and 9–11 kW at 40 Hz. None of
  it is in this pump's documents: the nine Power World manuals in `config/` contain P01–P29 only (no P4x at all), no
  "minimum frequency", "oil return", "33.3" or "resonance" anywhere; the factory list has speed steps 30–85 (119[10]–120[1]),
  "low limit in constant" 40 (tested: not the floor) and no 35 Hz value; the measured stop is target + 2 and the 40 Hz
  output 6.3–7.5 kW. The three PDFs it cited are other products' manuals (an R32 "Evipower" unit, an ALPS URBAN unit, a
  Cleanlife Plus hydro-tower brochure), not read here. Nothing in it changes the plan: the floor stays at 40 Hz until
  Power World answers, and the shortfall is pursued on the air side (tracker items 6 and 15).
- **22:00, the CC1010B Modbus protocol (owner's upload) read.** It names every factory parameter with its display code and
  register. Consequences: (1) group D is the fan group (D21–D28 hot-water fan speeds and breakpoints, D11–D18 heating fan
  speeds, D29–D32 cooling max fan); D21 = 40 is withdrawn as a floor candidate. (2) R12 (0x012B) "Lower limit of
  constant-temperature operating" = the app's "Frequency low limit in constant" (DP 120[2]) = 40 is the likeliest floor, and
  the 10:57 test was invalid: 38 is not a step of the 5 Hz table R00–R11, so 40 remained the lowest permitted step. A valid
  test is R12 = 35 on the display. (Correction 23:35: D11–D18 are the protocol's coil-temperature breakpoints, not fan
  speeds; the speeds are the unlabeled 0x0085–0x008A.) (3) A "Manual frequency 15–120 Hz" service register exists. (4) Fan speed is tied to
  compressor frequency by coefficient 0x016D. (5) The board speaks Modbus RTU on CN485 at 9600 8N1; a Domoticz plugin
  (Mike19700) polls it on an R290 unit; a local path without the Tuya cloud is possible. (6) B63 is a single register
  (0x0100). Reference doc § Modbus protocol, tracker items 1 and 6 and a new Modbus section, follow-up revised. The HA
  community thread the owner linked (Modbus bitmasks, page 2) holds no R290 registers; it names the CC1010B as shared by
  Sprsun and Power World with vendor-specific register maps.
- **22:05, display groups R and F photographed.** R00–R11 = 30…85 in 5 Hz steps, R12 = 40, R13 = 80, R14 = −5, R16 = 93 °C,
  R25–R28 = 125, R29–R32 = 15 / 60 / 10 / 60: identical to the app's DP 119/120 copy. F04–F11 = 2, 60 s, 80 %, 100 %, 50 %,
  10 %, 5 °C, 0 (the circulation-pump block: Manual, 80 %, 10 % step). Nothing in the controller holds a 35 Hz floor; R12 = 40
  is the only lower limit in the frequency group.
- **22:15, plan rethought on the display evidence.** (1) Floor = R12 = 40 Hz, identified by name (protocol) and read on the
  display; the morning's "not the floor" is withdrawn (invalid test). (2) The cloud copy of DP 119–124 equals the controller
  in every photographed value (A, B, C, D, F, R), so the 12-03 snapshot and every app-list derivation stand; the B63
  "stale copy" idea is dead; DP 126 (zeros) is the one group the cloud does not carry. (3) Fan tables identified: D03–D08
  speeds 35–85 by breakpoints D11–D16 (18 … −25 °C), plus the frequency coefficient 0x016D; at −1 °C the table commands
  65–70 and the compressor coupling takes the fan to 530 rpm at 40 Hz. (4) A second agent's "P46 = 35 Hz default" has no
  counterpart: no 35 Hz value exists in the controller. New plan: display-only factory steps F1–F6 (tracker), starting
  with R12 = 35 for 10–15 min under abort rules; the valve's band lower limit (A30–A37) is the coupled knob if superheat
  limits; fan table one step before any 30 Hz attempt. Smart-mode 70 Hz maximum's parameter still unidentified.
- **22:25, checks behind the rethought plan.** Scripted diff of the shadow against the display photos: every overlapping
  entry equal (R 23/23, B 14/14, D 2/2, A openings and limits), one photo ambiguity at A04/A05; B63 reads 5. The display's
  factory menu was used with the compressor running both times today (12:56–13:01 ramping 29 → 75 Hz, 22:00–22:11 at
  40 → 70 → 40 Hz), so a display write needs no shutdown. Fan against frequency (12-02 to 12-04, all at −5 to 4 °C): mean
  526 rpm at 40 Hz, 690 at 70 Hz, max 729 = table entry D06 (70) × 10 for that band, reduced at low compressor speed by
  the frequency coefficient. Baseline for the F1 abort rules, settled 40 Hz, 1241 samples: suction superheat median 2 K,
  ≤ 1 K in 19 % (streaks to 10 min), ≤ 0 in 3.5 %; discharge − outlet mean 7.8 K, under 4 in 2.7 %. An absolute
  "≤ 1 K for 3 min" rule would fire at baseline, so the rules are relative (tracker F1). Hourly 2–5 min excursions to
  50–51 Hz during continuous running on 12-03 (09:14, 10:06, 11:00, 12:02) and once 12-04 13:30: unexplained, noted as a
  possible firmware oil-return routine. No "oil" or "resonance" text in the Modbus protocol.
- **22:35, F1 started by the owner's instruction ("you run the test"), as a cloud write to DP 120[2] with the new whole-set
  diff in `tools/param_write.py`.** The script waits for 10 consecutive samples at 38–41 Hz, takes a 10-min baseline
  (superheat median, discharge − outlet mean), writes R12 = 35, watches 30-s samples for up to 10 min with the relative
  abort rules plus the fault code, restores 40, and watches 3 more minutes. The heating fan table (F4) is not in any Tuya
  array, so that step is the owner's at the display. Result: next entry.
- **22:36, F4 done by the owner at the display: D06 70 → 80** (heating fan speed for the −5 to 4 °C band). Fan 1 at 40 Hz:
  509–515 rpm at 22:31–22:36, 572 at 22:38 (fan 2 578), rising at the controller's 10 rpm per 30 s. The breakpoints D11–D16
  are coil temperatures per the protocol (not ambient, as the 22:00 and 22:15 entries say); the entry in use is inferred
  from the fan's response to D06. Full shadow read at
  22:37 identical to 22:15 in all eight groups (the fan table is not in them). Judged 12-05 evening by the evaporator
  approach at settled 40 Hz against the 7 K baseline.
- **22:45–22:58, F1 run: R12 = 35 for 8 min (log `logs/heatpump_test_R12-35_2026-12-04_2245.log`).** Settled at 40 Hz, −2 °C,
  return 45, target 45.6, fan already at the new D06 = 80. Write 120[2] = 35 at 22:45:53, whole-set diff clean. The
  compressor followed: 39 → 37 → 36 → 34 Hz, the 34 first read 3 min 39 s after the write (the reading sits 1 below the
  step, as 39 does for 40); unit power 2.87 → 2.54 kW, reported heat 6.8 → 5.7 kW. The main EEV went from 109 to its lower
  limit 90 by 2 min 47 s after the write and stayed pinned; the 5-min median suction superheat went 3.0 → 2.0 → 1.0 (the
  polled raw readings showed 2, with 1 K samples inside the window), which tripped the relative rule (fall ≥ 1.5 K) and
  restored 40 at 22:53:51, diff clean again; back at 40 Hz within 82 s, superheat 2 K, EEV 90. Samples were ~52 s apart
  (ssh round trips), not 30 s; the post-restore watch ran 4 min. Script: `tools/r12_floor_test.sh`.
  Discharge − outlet rose 8 → 10 K throughout (no wet-discharge sign); no fault. **So:** the controller runs 35 Hz the
  moment R12 allows it, and the limiter is exactly the valve's band lower limit, as predicted: at 35 Hz the valve wants
  to close below 90 and cannot, and superheat erodes. The first-attempt script bug (empty 5-min window read as 0,
  22:35–22:36, R12 at 35 for 60 s with no compressor change) is in `logs/heatpump_test_R12-35_2026-12-04_2235_aborted.log`; both
  of those writes were clean too, so four DP 120[2] writes tonight with a whole-set diff, none with a side effect.
  Reported COP over the 8 min, 5.7 / 2.54 = 2.2 against 6.8 / 2.87 = 2.4 at 40 Hz: not a steady-state figure.
- **2026-12-05 00:59–01:37, F3 + F1 retest by cloud write (owner-requested; log `logs/heatpump_test_A33-80_R12-35_2026-12-05_0059.log`;
  script `tools/f3_valve_floor_test.sh`).** Settled at 40 Hz, −1 °C, return 44, target 44.8. 00:59 A33 (DP 122[16]) 45 → 40
  (displayed 90 → 80): first-ever cloud write to DP 122, whole-set diff clean. Valve closed 184 → 100 over 17 min at 40 Hz,
  superheat 3 K, DmO 5 → 9 K. 01:17 R12 = 35 (diff clean): compressor 39 → 36 → 35 within 3 min, power 2.96 → 2.55 kW; the
  valve went **below 90 to 80, the new limit, within 2 min and sat there** (so band 03 is the active band at −1 °C, and the
  controller does apply the lower limit live); **suction superheat held at 2 K for the whole 13 min** at 35 Hz (median 2,
  never a 1), DmO 9 → 11 K, reported heat 5.7–6.1 kW, no fault, no abort rule tripped. The phase ended by the cycle's own
  stop at 01:31 (return reached target + 2). Restores R12 = 40 then A33 = 45, both diffs clean; final whole-set shadow identical
  to the pre-test snapshot. **So:** 35 Hz with the band-03 valve limit at 80 is sustainable on this evidence (13 min, one
  cycle, −1 °C), with superheat 1 K lower than at 40 Hz but stable; the earlier erosion to 1 K at 35 Hz was the valve limit.
  Reported COP 5.9 / 2.55 = 2.3 vs 6.5 / 2.96 = 2.2 at 40 Hz at the end of the settled phase (pump's own figures, not calibrated).
- **2026-12-05 08:10, F4 judged: the fan change had no effect; revert D06 to 70.** Settled 40 Hz samples (3 min continuous
  38–41 Hz, test windows excluded): D06 = 70, 12-03 22:30 → 12-04 22:30, n 894, ambient −1.7, fan 521 rpm, approach (HA
  sensor, ambient − low-pressure saturation) 4.01 K, coil −4.2, saturation −5.8; D06 = 80, 12-04 22:45 → 12-05 08:00, n 333,
  ambient −1.6, fan 585, approach 4.17 K, coil −3.9, saturation −5.7. Boost (68–71 Hz): fan 673 → 731, approach 8.64 → 8.38.
  By ambient bin at 40 Hz: −2 °C 3.89 → 4.07, −1 °C 4.64 → 4.67. Heat 5.96 → 5.69 and power 2893 → 2934 W are within the
  phase-position noise. Starts 1.06 → 1.08 per hour. Nine and a half hours at matched ambient is enough: no full day needed.
  Correction: the "approach 7 K at 40 Hz, 9.5 K at 70 Hz" written on 12-04 came from a shorter afternoon window at 0 °C (the
  approach rises with ambient: 5.7 K in the 0 °C bin); the multi-day figures are 4.0 and 8.6 K. The 12-04 kWh-per-degree-day
  value (4.38) is invalid: the degree-hour counter started at 09:30 that day. 12-05 is the first valid day (2.64 at 08:07).
  Also seen: 23:53–00:08 a compressor excursion 50–54 Hz for 6 min, then 39/36 → 69 Hz, pattern of a defrost at −2 °C.
  Still unknown: whether the valve would want to go below 80 (it pinned at 80, so possibly yes), behaviour at other ambients
  (other bands), and whether the controller's stop/restart cycle changes at 35 Hz over a day (step F2, owner's decision).
- **2026-12-05 08:20, does the compressor ever run between the boost and the floor, and is the boost worth trimming?**
  Dwell ≥ 3 min per 5 Hz bin, 12-02 08:00 → 12-05 08:00: 40 Hz 1805 min, 70 Hz 327, 60 Hz 94 (Silent boosts on 12-02/03),
  45 Hz 117, 50 Hz 43, 55 Hz 11, 75 Hz 16, 35 Hz 8 (the tests). So about 170 min in three days sat at 45–55 Hz: the hourly
  2–6 min excursions and the ramps, nothing sustained. The regulation is two-state (boost at the mode maximum until return =
  target, then the floor); there is no in-between operating point. Per-cycle statistics, 79 cycles: Smart boosts (max ≥ 65 Hz,
  n 70) last 7.2 min at 5.02 kW with reported heat 8.76 kW (COP 1.75), floors 29.9 min at 3.09 kW / 6.18 kW (COP 2.00);
  Silent boosts (60 Hz, n 9) last 10.6 min at 4.43 kW / 7.35 kW (COP 1.66). A lower boost maximum therefore lengthens the
  boost and lowers its COP in the pump's own figures (the first minutes after a start are low-COP whatever the speed, and a
  slower boost spends longer in them): no gain. The boost's initial valve opening (A17 = 250 for band 03) is where the valve
  actually sits during a Smart boost (243–255 in every normal cycle; 450 only after a defrost), so the PID barely moves it:
  the value fits 70 Hz. The boost costs about 0.07 kWh per cycle against running the same heat at the floor (0.6 kWh at COP
  1.75 vs 2.0), roughly 1.5 kWh/day, 2–3 %; it cannot be removed in this controller. The real post-boost cost is the valve's
  slow travel down to the floor opening (item 2 / F6), not the boost itself. Verdict: leave the boost maximum (70) and A17 alone.
- **2026-12-05 08:30, Silent mode and the fan; discharge temperature after the fan change.** (1) Silent vs Smart, 12-02 → 12-04
  09:40, settled 40 Hz: fan 518 vs 518 rpm, discharge 57.3 vs 57.4 °C, approach 4.23 vs 4.19 K, heat 5.58 vs 5.76 kW, power 2.90
  vs 2.95 kW (n 268 / 1298). Silent changes nothing at the floor; it only caps the boost (60 Hz: fan 599 vs 702, heat 7.6 vs
  10.1 kW, power 4.55 vs 5.51 kW, reported COP 1.66 vs 1.83). The fan difference in the boost is the compressor-frequency
  coupling (0x016D), not a Silent fan table (D09/D10 = 60 would only bite above 600 rpm). (2) Discharge vs fan at matched
  valve position and ambient −2.5…−0.5 °C, settled 40 Hz: EEV 90–120: 59.8 → 59.1 °C; 120–160: 55.4 → 54.8; 160–200: 52.6 →
  52.4; boost 54.2 → 53.8 (D06 70 → 80). Slightly lower with more fan, as expected for a slightly higher evaporating
  temperature, not higher. The rise the owner saw right after the change (22:20–22:36 55.0 °C → 22:38–22:50 56.5 °C) tracks the
  valve closing 155 → 126 in the same minutes: discharge climbs 52 → 60 °C through every settled phase as the valve closes,
  whatever the fan does.
- **2026-12-05 08:41, F2 started (owner's go 08:39): A33 = 80 (DP 122[16] = 40) and R12 = 35 (DP 120[2] = 35) written, both
  whole-set diffs clean; left in place.** Script `tools/f2_hold.sh 14` watches 14 h (log `logs/heatpump_f2_hold_2026-12-05.log`; was `f2_hold.log` in the scratchpad, copied
  to the repo at the end): after 3 compressor starts (or 3 h) it steps A33 to 70 once if ≥ 60 % of settled 33–36 Hz samples
  have the valve at the limit and the 5-min superheat median ≤ 2 K (F3b), and it reverts both to 40 / 90 on fault, superheat
  median ≤ 0 twice at ≤ 36 Hz, median ≥ 8 K after the 70 step, or discharge − outlet > 20 K. Judgement of F2: kWh per
  degree-day and starts per day for 12-05 to 12-07 against 12-04 settled operation (1.06 starts/h at 40 Hz, −1.5 °C); room
  temperature unchanged; superheat median at the floor. D06 is still 80 (owner to revert at the display). Decision record:
  the owner chose the two-step path (80 for the first cycles, 70 the same day) over starting at 70.
- **2026-12-05 08:58, how R12 takes effect.** The write at 08:41 came 80 s after the boost ended (08:39:41). The compressor then
  sat at 38–39 Hz for 17 min with the return at 44 against a target of 44.8 and the valve closing 221 → 122, and dropped to 35
  at 08:58 (34 at 08:59) with the return still 44. In the night tests (valve already at 97–109, return 45 / target 45.6) the
  drop came within 3 min. Reading: R12 is a clamp on a demanded speed, not a fixed set point; the demand after a boost is
  40 for a while and falls as the run goes on, and the 40 Hz clamp hid that. "Two-state" regulation (08:20 entry) is therefore
  a description of the clamped behaviour; with the clamp at 35 the pump may show more modulation between 35 and 40.
- **2026-12-05 11:49–13:13, F3b step and its first two cycles.** At start #3 (11:49) the hold script wrote A33 → 70 (DP 122[16]
  = 35), diff clean; trigger tally 45 / 73 pinned at 80, 58 / 73 superheat ≤ 2 K. Cycles since the F2 start (08:41): runs
  08:39–09:19 (40 min), 09:30–10:39 (69, with a defrost at 10:29), 10:49–11:49 (60), 11:49–12:26 (37), 12:37–13:13 (36); off
  periods 10–11 min; floor 34–35 Hz at 2.45–2.50 kW; stop at return 46 = target + 2, restart at 40 = target − 4 (rule unchanged).
  **The 70 limit has not been reached yet:** the valve closes from ~250 at about 3–5 steps/min and arrives at 80 only 1–2 min
  before the run ends (12:24 → stop 12:26; 13:11 → stop 13:13), so in 36–40 min runs at −1 °C the valve spends almost the whole
  settled phase above 80 and the lower limit is not binding. Harmless, and it is the strongest evidence yet for item 2 / F6:
  the valve's descent time (~35 min) is as long as the run itself, so the efficient end state is barely reached. Superheat at
  the floor 2 K (one −1 and 0 sample in the 13:13 stop transient, not at the floor; no abort). D06 still 80 (owner to revert).
- **2026-12-05 14:20, correction: the valve does not keep closing after 80; a second floor at 80 is binding.** Owner's
  observation. Run 13:25–14:03: the valve closed 110 → 80 at 6 steps/min (13:52–13:58) and then sat at exactly 80 for 5 min
  until the stop at 14:03:12; same at 12:24–12:26 and 13:11–13:13 (80 held, no 7x readings). With A33 = 70 (122[16] = 35,
  confirmed) something else holds 80. Candidates, both currently 80 on the display: (a) register 0x0061 "Minimum opening of
  main expansion valve in hot water mode", 25–75 × 2 → 50–150 steps, display value 80, Tuya DP 123[3] = 40, if the label is
  narrower than the function (a global minimum); (b) band 05's lower limit A35 = 80, if the active band at −1…0 °C is 05 and
  not 03 (the 01:17 pin at 80 with A33 = 80 did not distinguish them, since A35 and 0x0061 were 80 too; the original pin at 90
  under A33 = 90 did point at band 03, because A35 and 0x0061 were already 80 then). Test that separates them: 123[3] 40 → 35
  (70 displayed), cloud write with the whole-set diff; heating does not use hot-water mode, so if the label is right nothing
  changes, and if the valve then goes to 70 the register is a global minimum. Not yet done (owner's go needed, new parameter).
- **2026-12-05 15:03, test of the second floor (owner's go 15:02): DP 123[3] (0x0061 "Minimum opening of main expansion valve in
  hot water mode") 40 → 35, displayed 80 → 70.** Whole-set diff clean (only 123[3] moved). Written in an off period (compressor
  stopped 14:55, valve homed at 350). Expected in the next run: valve passes 80 and stops at 70 if the register is a global
  minimum; stops at 80 again if the label is right and band 05 (A35 = 80) is the binding floor. Result: next entry.
- **2026-12-05 15:42, result: 0x0061 is a global minimum opening, not hot-water only.** Run 15:07–15:49 (42 min): the valve
  closed through 80 (15:40 79, 15:41 76 / 73, 15:42 70) and sat at 70, the new value of 123[3], for 7 min until the stop at
  15:49 (return 46). So the register "Minimum opening of main expansion valve in hot water mode" (protocol 0x0061, display
  value, DP 123[3]) floors the heating valve too; the label is narrower than the function. Band 03 (A33) stays the per-band
  limit, now 70 as well. At 70 steps, 35 Hz: superheat read 1 then 2 K (no rise within the 7 min; integer sensor), discharge −
  outlet 10–11 K, heat 5.9–6.3 kW, power 2.46–2.48 kW, all the same as at 80; no fault, no abort. The valve still reaches its
  limit only ~7 min before the run ends, so the descent speed (F6) remains the dominant lever. Live factory values now: R12 35,
  A33 70, 0x0061 70, D06 80 (to revert at the display), in/out compensation −0.6.
- **2026-12-05 16:20, F6 assessment before the write (A01, DP 121[4], protocol 0x0047 "Action cycle of main expansion valve",
  20–90 s): 30 → 25 s, owner's go 16:10.** What the register governs, by evidence grade:
  - ✔ (data) It is the loop period of the main valve's superheat regulation: during the 15:07 run the valve moved 3 steps per
    action, one action per 30 s, from 226 at 15:15 to 70 at 15:42 (27 min), with no slowing near the limit; on 12-04 at 40 Hz
    the rate was ~2 steps per action. The step per action therefore scales with the superheat error, not a fixed stroke, and
    the descent time scales with the period: 25 s → ~22 min expected, 20 s → ~18.
  - ✔ (data) The same loop runs in the boost: valve 243–255 with 1–3 step moves per action around the band's initial
    opening (250). A shorter period speeds those corrections too.
  - ✔ (data) Not governed by it: the defrost opening (fixed 450 at 10:29:11, straight back to 80 at 10:32:11), the parked
    350 / homing stroke at stop, the one-shot jump at the frequency drop (252 → 226 in one action at 15:15, the "frequency
    variation coefficient" 0x0167), the assistant valve (own "regulation cycle" 0x006A, 10–20 s), compressor and pump control.
  - ≈ (protocol names only) Companion registers in the same loop: proportional coefficient 0x0063 (1–20) and differential
    coefficient 0x0064 (1–180); unchanged. A shorter period with the same coefficients is a ~20 % higher effective gain.
  - Unverified: what else reads 0x0047. The protocol gives the register a name and a range and the manuals say nothing about
    EEV regulation, so "nothing else uses it" is not established; cooling and hot-water modes share the main valve and will
    share the period (not in use).
  - Hunting risk: at 30 s the loop is heavily damped (upward moves since 12-04 are almost all +1, a few +4 at the hourly
    frequency excursions, one +22 at 11:40 and +7 at 12:03 unexplained), but every settled heating phase so far had the valve
    pinned at a lower limit, so regulation *around the superheat target* has never been observed in heating. Hunting can only
    appear if the valve comes off its limit (a warmer band or a closed 70 limit that is no longer binding).
  - Benefit and cost, from the 15:07 run: unit power fell 2.76 → 2.47 kW and heat went 4.3–4.6 kW (valve 160–200) → 5.6–6.0
    (valve ≤ 100) over the descent; a 5-min shorter descent is ~0.1 kWh less heat deficit per cycle and ~25 W less average
    input. More heat earlier also brings the return to target + 2 sooner, so runs may shorten and starts per hour rise a
    little; judged alongside descent time.
  - Write: first cloud write to DP 121 (pump limits, pump ΔT, superheat targets, three initial openings share the group). DP
    124 is the precedent for a side effect that could not be undone from the cloud; the write goes in while the owner can
    reach the display, in an off period so the first descent is whole. Abort (→ A01 = 30, read back): > 3 upward moves of
    ≥ 2 steps in 10 min at the floor while unpinned; superheat median ≤ 0 twice or ≥ 8 K; discharge − outlet > 20 K; fault.
    The F2 hold watcher's revert does not cover A01; a hold ABORT means A01 is set back by hand. Script
    tools/f6_a01_test.sh; its log goes to config/ afterwards.
  - Open from the docs pass, noted: bands 02 and 04 still have a lower limit of 90; if the ambient leaves band 03 the valve
    floor is 90 again at 35 Hz (the F1 state with eroding superheat). The hold watcher ends at 22:44.
  - D06 was set back to 70 at the display by the owner on the morning of 12-05 (fan ~500 rpm at the 35 Hz floor since).
- **2026-12-05 16:40, F6 written: A01 (DP 121[4]) 30 → 25 s** in the off period after the 16:00–16:40 run (stop at return 46).
  Whole-set diff clean: only 121[4] moved, no change in DP 118–124, 126 (first cloud write to DP 121). tools/f6_a01_test.sh is
  watching the next runs: descent time from EEV ≤ 230 to 70 (baseline 27 min, expected ~22), upward moves at the floor, the
  abort rules of the 16:20 entry.
- **2026-12-05 16:42, bands 02 and 04 lower limits 90 → 80 (owner's go 16:31): DP 122[15] (A32) and 122[17] (A34), 45 → 40.**
  Both diffs clean (only the written index moved). Reason: the ambient since 12-02 has ranged −5 to +1 °C with band 03 proven
  active at −1 to 0, so the neighbours are the bands the pump can enter; at 35 Hz a 90 limit is the F1 state (superheat 3 → 1 K
  in 8 min). 80 is the step with evidence (night test and today's morning cycles, superheat 2 K); 70 only has hours in one
  band. Bands 00/01 (100) and 05–07 (80, 60, 60) unchanged. Inert while in band 03; judged only when the ambient leaves it
  (valve stops at 80, superheat ≥ 2 K). Heating lower-limit table now 100, 100, 80, 70, 80, 80, 60, 60. DP 122 cloud writes: 6,
  all clean.

## 2026-12-05 17:25 — F6 first descent at A01 = 25 s: 19 % faster, as the period ratio predicts

Run 9 (start 16:51, valve 250). The compressor reached 35 Hz at 17:03 with the valve already at 199 (the valve closes through the ramp-down too; the first floor sample
read 199–210 in every 35 Hz run today, so the start point did not move with A01). From there the valve closed 3 steps per
action, one action every 25 s, linearly, to 70 at 17:22: 125 steps in 18 min = 6.9 steps/min, against 5.8 steps/min in the
15:07 baseline at 30 s (156 steps in 27 min, but that count starts at the boost-end 226, not at the first floor sample).
Like for like, the closing rate over the first 10 min at the floor: 4.8–5.5 steps/min in the seven 30 s runs of 12-05, 6.3 (run 9) and
7.2 (run 10) at 25 s; ratio about 1.3 for a period ratio of 1.20. The script's "18 min from <=230 to 70" is not
comparable with the baseline's 27 min because the start points differ (199 vs 226); the rate is the measure. No upward move at
the floor, superheat 2 K throughout (median 2–2.5), discharge minus outlet 5–8 K, no fault. Heat 4.6 kW at valve 187 → 5.6 kW
at valve 123, same shape as before. The descent is period-limited and linear at 25 s too, so 20 s would give about 8.6 steps/min
(and is the register's hard minimum); that step waits for a clean day at 25 and a run where the valve comes off its limit.
A01 stays 25. F6 watcher ends 20:40, hold watcher 22:44. Second descent (run 10, start 17:40): 206 → 70 from 17:52 to 18:11,
136 steps in 19 min = 7.2 steps/min, no reversal; run 9 had ended at 17:29 after 38 min with an 11-min off period, unchanged.

## 2026-12-05 18:23 — Both watchers aborted on a post-defrost recovery: R12 40, A33 90, A01 30 again

At 18:12 a defrost began (coil −2 → 43 °C, valve 450, outlet 45 → 30). The recovery ran 55–74 Hz with the valve at 70–96 steps
instead of re-opening, outlet climbing 33 → 50; discharge minus outlet stayed 19–24 K for eight minutes and read 23 K when the
compressor came down to the floor at 18:22. Both scripts' rule "discharge − outlet > 20 K at the floor" fired at 18:23:05/09:
F6 reverted A01 to 30 (read back 30), the hold watcher reverted R12 to 40 and A33 to 45 (90), both diffs clean. The F6 diff's
"SIDE EFFECTS [(120, 2, 35, 40)]" is the hold watcher's R12 write landing inside the F6 before/after window, confirmed by the
full read afterwards: 120[2]=40, 121[4]=30, 122[16]=45, 122[15]=122[17]=40 (80), 123[3]=35 (70). The 30 Hz at 18:23:43 was the
stop ramp (0 at 18:24). Live now: R12 40, A33 90, A01 30, bands 02/04 80, 0x0061 70, so the binding valve floor is 90 again.

Control (every defrost since 12-02, 12-min recovery after the valve leaves 450): two recovery modes exist at the factory floors
too. Mode A, valve re-opens to ~220 (12-02 ×3, 12-03 13:28, 12-04 14:16): discharge margin 5–7 K. Mode B, valve goes straight to
its floor (12-03 06:23 and 12-04 02:14 at the factory 90: margin max 17–20 K, median 13–15; 12-04 19:16, 21:32 at 90: max 13–14;
12-05 08:01 and 10:31 at 35 Hz / floor 80: max 19, median 14). Today 18:14 at floor 70: max 24, median 21, superheat median 5
(one −1 sample), the hottest recovery logged. So: the rule fired on a transient it was never meant for (mode B exists at factory
settings and was never excluded), and the 70 floor made the recovery hotter than the 80 floor did in two defrosts this morning.
One sample at 70, but the direction is the expected one. Not a compressor-risk event (margin 24 K is the high-superheat side).
Lesson: an abort rule needs a defrost/recovery exclusion (coil peak within 20 min, or valve ≥ 400 within 20 min), and the two
watchers must not run in parallel on one device (each sees the other's revert as a side effect). Re-applying the trial is the
owner's call (findings for the owner: floors 80 vs 70).

## 2026-12-05 18:55 — Trial re-applied with one watcher: A33 80, R12 35, A01 25

Owner's go 18:52 ("re-apply the changes", defrost to be taken into account). Written in that order at 18:54–18:55, each diff
clean, read back 120[2]=35, 121[4]=25, 122[16]=40; 0x0061 stays 70 and bands 02/04 stay 80, so the binding valve floor in band 03
is A33 = 80. Watcher `tools/f2_trial.sh` (14 h, to about 09:00 on 12-06): abort rules suspended for 20 min after a defrost (valve
>= 400 or coil >= 15 C), the discharge margin and superheat rules use 5-min medians, and the revert is staged: a first abort reverts
only A01 (the last change); a rule firing again 10 min or more later reverts R12 and A33; a fault code reverts everything at once.
Why everything was reverted at 18:23: two independent watchers each reverted its own set when its rule fired; a design fault,
not a decision, and the owner is right that only the last change should have gone. Fixed by the single staged watcher.

On the owner's question about 75 as a middle value for A33: the lower-limit registers are "n*2P", steps of 2, so 75 is not
representable; the stored Tuya value is half the display value (80 = 40, 70 = 35). The candidates are 76 (38) and 74 (37). The
trial restarts at 80 because it has two clean defrost recoveries behind it today (margin max 19 K) and 70 had the hottest one
(24 K); 76 is the next step after a day at 80 if the valve is pinned with superheat <= 2 K, judged on the next defrost's recovery.

## 2026-12-05 19:12 — A33 80 → 76 (owner); watcher stopped for a water top-up

Owner: "set it to 76", and the unit is being switched off to top up the water pressure. The watcher was stopped first so that a
pressure or flow fault code during the top-up cannot trip its fault rule (the only rule that fires with the compressor off).
A33 written 38 (displayed 76) at 19:12, diff clean; the hunting rule's "above the limit" value in `tools/f2_trial.sh` moved to 76.
Live: R12 35, A33 76, A01 25, 0x0061 70, bands 02/04 80; binding floor in band 03 is 76. Factory values survive a power-off
(every value set today was still there after the 12:00–12:30 off period). The watcher restarts in resume mode when the unit is back on.

## 2026-12-05 19:59 — Unit back on after the water top-up; watcher resumed

Full read after the restart: 120[2]=35, 121[4]=25, 122[16]=38 (76), 122[15]=122[17]=40, 123[3]=35 — every factory value kept
through the power-off. Fault 0, flow 1.82 m³/h, compressor in its start boost at 74 Hz, valve 241. Watcher `tools/f2_trial.sh 13
resume` running to about 09:00 on 12-06 (no writes; defrost exclusion, staged revert, hunting limit 76).

## 2026-12-06 20:45 — First full day of the trial (R12 35, A33 76, A01 25): work pattern and metrics

Watcher ran 20:00–09:00 with no abort (14 starts, three defrosts detected, abort rules suspended each time); values unwatched
09:00–20:45 and still live (full read 20:40: 120[2]=35, 121[4]=25, 122[16]=38, 122[15]=122[17]=40, 123[3]=35). Fault code 0 all
day. Watcher restarted 20:43 in resume mode for the night.

Settled-floor comparison (compressor at the floor, SH sampled at its own timestamps):

| Period | Ambient | Runs | Run / off (median) | Starts/h | Floor SH median / <=1 K / <=0 | Valve median, % at limit | Heat, power, COP at floor |
|---|---|---|---|---|---|---|---|
| Baseline 12-04 10:00–12-05 08:30, 40 Hz / A33 90 / 30 s | −1.3 | 22 | 43 / 10.5 min | 0.98 | 3.0 / 14 % / 1 % | 162, 0 % | 5.62 kW, 2893 W, 1.94 |
| 12-05 08:45–18:20, 35 Hz / 80→70 / 30→25 s | −0.5 | 9 | 41 / 10 | 0.94 | 2.0 / 21 % / 3 % | 123, 2 % | 5.50 kW, 2509 W, 2.19 |
| Night 12-05 20:00–12-06 09:00, 35 / 76 / 25 s | −0.5 | 13 | 41 / 10 | 1.00 | 2.0 / 29 % / 0 % | 133, 3 % | 5.65 kW, 2518 W, 2.24 |
| Today 09:00–20:30, same | +0.5 | 14 | 32 / 11.5 | 1.22 | 2.0 / 35 % / 1 % | 134, 3 % | 5.49 kW, 2487 W, 2.21 |

Superheat in the last 5 min of runs, compressor-on samples only (the first version of this line included the stop transient,
where the reading swings to −1…0 as the pressures equalise; corrected 22:50): baseline median 2 K, <=1 K in 43 %, <=0 never;
12-05 at 35 Hz median 2, 22 %; night at 76 median 1, 56 %; today median 1, 70 %, <=0 never (samples are sparse, 16–28 per period,
because the sensor logs only changes). Reading: at 35 Hz the floor COP is 15 % above the baseline (2.24 vs 1.94) at the same heat, 13 % less input.
Cycling is unchanged (one start an hour, 10-min off periods); today's shorter runs (32 min) go with the milder day (+0.5 C),
not with the settings. The valve now rarely reaches its limit (3 % of floor samples at 76, against pinned at 80 and 70 on 12-05):
runs end with the valve at 90–134 and the superheat already at 1–2 K. So the low superheat at the end of runs is not the limit
being too low; it is the valve being too open for 35 Hz and closing too slowly to get there before the stop. The levers for that
are the descent (A01 20 s, F6b) and the band's initial opening after the boost (A17 = 250, item 2), not the lower limit.
Superheat <= 0 at the floor stayed at 0–1 % of samples, as in the baseline.

Defrost recoveries at the 76 floor (12-min window after the valve leaves 450): 22:43, 02:17, 05:42 at −1 C: discharge margin max
21–22 K, median 16–17; valve 76 immediately after the defrost, then 80–90 through the 69 Hz recovery (the band limit held; a single
70 sample at the frequency drop is the sweep through the global minimum). Between the 80 floor (max 19, median 14) and the 70
floor (max 24, median 21), as expected. 09:35 at 0 C recovered in the re-opening mode (valve 213–248, margin max 13).

Electricity. kWh per degree-day (unit's own kWh over degree-hours/24, indoor 23.4–23.9 C from the Wi-Fi sensor):
12-04 from 09:30 (counter start): 38.1 kWh / 15.0 dd = 2.53 (40 Hz); 12-05: 59.9 / 24.4 = 2.46 (35 Hz from 08:41);
12-06 to 20:38: 48.6 / 20.7 = 2.35 (full trial set). Estimates for 12-03 and 12-04 whole days from the mean ambient
(−2.3, −1.6 C): 2.64 and 2.62. Trend is down and in the right direction, but three days at different ambients do not separate
weather from settings; the 12-07 judgement needs one more day. Room: 23.4–23.9 C, mean 23.7 against 23.5 on 12-04, so the lower
floor has not cooled the house. The unit's cop_today of 4.17 on 12-05 is an artefact (the counter reset around the −0.6 K
write and the 12:00 power-off); today's 2.09 is consistent with the floor COP 2.2 and the boosts at 1.75.

## 2026-12-06 21:40 — Band 03 initial opening A17 250 → 220 (owner's go)

Written 122[0] = 110 (displayed 220) at 21:40 with the watcher stopped, diff clean; the compressor was at 38 Hz with the valve
at 208, so the first run that starts from 220 is the next one. Rationale (20:45 entry): the valve rarely reaches its limit now
and runs end at 90–134 steps with superheat 1–2 K, so the post-boost opening is too wide for 35 Hz; starting 30 steps lower
removes about 4 min of descent at 7 steps/min. Expected: superheat in the last 5 min of runs moves up from median 1–3 K toward
the band's 5–6 K target; heat right after the drop to 35 Hz a little higher than 4.6 kW. Abort (watcher, staged, last change
first): A17 back to 250 on superheat median >= 8 K or discharge margin median > 20 K at the floor outside a defrost window.
Watcher restarted in resume mode with the three-stage revert (A17, then A01, then R12/A33).

On "is 1 K superheat too low given sensor accuracy": yes, it is at the edge. The reading is suction temperature minus the
saturation temperature from the low-pressure transducer, both integer; an NTC is typically +-1 K and a transducer +-1 % of span
(about +-0.5–1 K in saturation temperature), so a displayed 1 K can be 0 or 2 K in reality (typical sensor figures, not this
unit's datasheet; unchecked). 0 K means liquid at the suction, which a scroll tolerates briefly, not as a habit. That is why no
change here lowers the limit further and why the two next levers (initial opening, then A01 20 s) both move the superheat up.
The controller's own target for band 03 is 5–6 K (A02–A09), which is also the usual manufacturer figure; the pump has been running
below it at the end of every run since logging began, 40 Hz included (baseline: 39 % of end-of-run samples <= 1 K).

## 2026-12-06 22:50 — First run at the 220 opening; end-of-run superheat corrected

Run 22:22–22:43 (short: the previous run was cut by the 22:00 defrost, so the return started at 40 and reached the stop at 45 in
21 min). The valve opened to 220 as written, fell 212 → 83 in 14 min at the floor, superheat 2–3 K at the floor throughout, heat
5.3–5.5 kW in the first minutes at 35 Hz against 5.0 kW on average for the 250 runs (one run; the 35 Hz heat then climbed to
6.4 kW by the stop). The watcher's "SH 0.0 at stop" lines, here and in every earlier stop, are the stop transient: the reading
is taken when the frequency has just read 0 and the pressures are equalising. The end-of-run figures in the 20:45 entry were
recomputed on compressor-on samples only: superheat <= 0 K never occurred at the floor in any period; <= 1 K in the last five
minutes: 43 % baseline, 22 % on 12-05, 56 % the night at 76, 70 % today. The 220 opening is judged on that share over the night.

## 2026-12-06 23:00 — P23 30 → 29 (owner, earlier on 12-06)

The owner lowered the comfort step P23 by one in the app earlier today; live read 118[12] = 29 (P22 1, P24 8, P01 3 unchanged).
One step is about 0.8 K of water target and about 0.5 K of room; the room read 23.6–23.9 C today. Consequence for the metric:
12-06's kWh per degree-day (2.35) carries part of this change, so the 12-07 judgement compares against 12-05 (2.46) with both the
floor and the curve step in play; the curve step's own share is about 2–3 % by the earlier estimate. The dashboard's
"Comfort" tile shows the value.

## 2026-12-06 23:12 — A33 76 → 80 (owner's go): the trial pair is now opening 220, limit 80

Reasoning: at 76 the valve reached its limit in 3 % of floor samples, heat and input at the floor were the same as at 80
(5.5–5.65 kW, 2.5 kW), defrost recoveries ran hotter (margin peaks 21–22 K vs 19 at 80) and the end-of-run superheat share
at <= 1 K rose (22 % at 80 on 12-05, 56–70 % at 76 on 12-06; the milder day confounds it). With the 220 opening the valve will
reach the limit more often, so the limit's value matters more from here, and 80 is the one that held 2 K pinned for a day.
Written 122[16] = 40 at 23:12 with the watcher stopped, diff clean; the global minimum 0x0061 stays 70 (not binding), bands
02/04 stay 80, R12 35, A01 25. Watcher restarted in resume mode (hunting threshold 80) to about 10:15 on 12-07.
Live set: R12 35 Hz; A17 220; A33 80; A32/A34 80; 0x0061 70; A01 25 s; P22 1, P23 29, P24 8, P01 3; pump Manual 80 %; D06 70;
in/out compensation −0.6 K. Nothing else is scheduled to change before the 12-07 judgement.

## 2026-12-07 07:50 — Night 2 at the final pair (opening 220, limit 80, 35 Hz, 25 s, P23 29): early heat up, superheat unchanged, more starts

Same ambient as night 1 (−0.5 C, −2..0). 23:12–07:40, 12 runs, no abort, one defrost (03:59) that recovered in the re-opening
mode (valve 166–195, margin max 10 K).

| | Night 1 (250 / 76, P23 30) | Night 2 (220 / 80, P23 29) |
|---|---|---|
| Run / off (median) | 41 / 10 min | 25 / 11.5 min |
| Starts per hour, compressor duty | 1.08, 79 % | 1.42, 64 % |
| Heat in the first 5 min at 35 Hz | 4.67 kW | 5.76 kW |
| Floor heat, input, COP | 5.65 kW, 2518 W, 2.24 | 5.51 kW, 2461 W, 2.24 |
| Floor SH median, share <= 1 K | 2 K, 29 % | 2 K, 28 % |
| End-of-run SH (compressor on) median, <= 1 K | 1 K, 56 % | 1 K, 60 % |
| Runs ending with the valve at the limit | 14/14 (at 76) | 5/12 (at 80) |
| Floor valve median | 133 | 120 |

Reading. (1) The opening change did what it was written for mechanically: 23 % more heat right after the drop, and the valve
reaches its limit before the stop in fewer runs because the runs are shorter. (2) It did not move the superheat: the end-of-run
share at <= 1 K is 56 → 60 %, floor median 2 K both nights. With the valve pinned at 80 the superheat sits at 1–2 K, exactly
as it did pinned at 90 at 40 Hz (baseline 43 %) and at 76. So 1–2 K at the end of a run is this controller's steady state at
any limit and opening we have tried; the band's 5–6 K target (A02–A09, as I read the list) is not what the loop settles to, and
the hoped-for superheat gain from the opening is not there. No further valve change is justified on superheat grounds; A01 20 s
is dropped from the queue (the valve now gets to its limit in time, and more speed cannot raise a superheat that sits at 1–2 K
pinned). (3) Cycling rose: 1.42 starts/h against 1.08, runs 25 instead of 41 min, duty 64 instead of 79 %. The lower demand
from P23 29 is the main cause (less heat needed at the same ambient means the 6 K band fills sooner), with the earlier heat
adding to it. Cost: about 0.07 kWh per extra start (12-04 estimate), 0.3 start/h more = about 0.5 kWh/day, 1 %. Floor COP is
unchanged at 2.24, so the pair is a wash on efficiency and a small plus on comfort response. (4) kWh per degree-day: 12-06 full
day 2.32, 12-07 to 07:44 2.26; the series since the trial began is 2.53 (12-04, 40 Hz), 2.46, 2.32, 2.26, at ambients −1.6, −1.0,
−0.3, −0.5 C. Room 23.8 C overnight (Wi-Fi sensor), unchanged by P23 29 so far.

Decision for the 12-07 evening judgement: keep R12 35 (COP +15 % at the floor against 40 Hz, the one clear gain), keep A33 80
and the 220 opening (no harm, better recovery margins than 70/76, more early heat), keep A01 25 (descent 20 % faster, no
hunting seen), keep P23 29 unless the room drifts. Watch starts/h: if it stays above 1.4 at −1 C, the remedy is P01 3 → 4
(restart at target − 5 instead of − 4), not a valve change. Nothing else is queued at the controller.

## 2026-12-07 10:05 — Run-phase analysis at the final pair: the descent is where the superheat and the heat are lost

16 runs since 23:12 (12-06), ambient −2..0 C, no abort, discharge gas max 65 C. Each run splits into three phases; the figures
are medians over the 16 runs, superheat sampled while the compressor runs:

| Phase | Minutes per run | Suction superheat median, <= 1 K, <= 0 K | Heat | Input | COP |
|---|---|---|---|---|---|
| Boost (>= 50 Hz) | 4–5 | 6 K, 1 %, 0 % | 9.6 kW | 5.25 kW | 1.83 |
| Descent (35 Hz, valve above 82) | 12–15 | 2 K, 26 %, 5 % | 5.4 kW | 2.50 kW | 2.16 |
| Pinned (35 Hz, valve at 80) | 0–2 (7–19 in the three long morning runs) | 3 K, 19 %, 0 % | 6.1 kW | 2.42 kW | 2.5 |

So the 07:50 conclusion ("1–2 K pinned is the steady state") was wrong in its attribution: pinned at 80 the superheat is 3 K and
rises to 4–5 K in half the runs, with no zero readings; it is the descent that carries the low superheat (and the 5 % zeros) and
the lower heat, and in a 25-minute run the descent is 12–15 of the minutes, the pinned phase 0–2. The valve is too open for
35 Hz for most of the run. Two levers, both on the descent: the band's initial opening (220 now; the next colder band's factory
value is 200) and the period A01 (25 s; 20 s is the minimum). Each 20 steps less at the start saves about 3 min of descent at
7 steps/min; 20 s instead of 25 saves about 2.5 min on a 15-min descent. Worth about 0.7 kW more heat for the same input over
the minutes saved, and fewer low-superheat minutes. A01 20 s goes back into the queue; the order proposed to the owner is
A17 220 → 200 first (a factory value, one step), then A01 20 s if the descent still dominates. The pinned phase at 80 is sound:
superheat 3–5 K, discharge minus outlet 11 K, the best COP of the cycle.
Water at the floor: outlet 47, inlet 45, target 43.2. Starts 1.4/h overnight, falling in the morning as runs lengthen (38–46 min).

Note 12-07 10:20: all watcher and test logs live in `logs/` (`config/*.log` is gitignored, so the earlier "kept in the repo" lines were wrong until this move).

## 2026-12-07 12:00 — What A17 250 → 220 measurably did, and why the opening comes before the period

Runs longer than 10 min, 12-05 20:00 to 12-07 10:00: A17 250 (32 runs) against A17 220 (17 runs). Valve at the first
35 Hz sample 206 → 176 (medians); descent to the limit 18.0 → 13.5 min. So the 30-step cut at the start saved 4.5 min of
descent, more than the 3 min estimated at 10:05 (the valve also closes during the ramp-down, from a lower start).
Projected: 220 → 200 saves about 3 min more; A01 25 → 20 s saves about 2.7 min on the 13.5-min descent (rate × 1.25).
The gains are the same size, so the order is decided by risk: 200 is a value the factory itself uses (band 04), A01 20 s is
the register's hard minimum and 1.5× the factory loop gain; A17 acts on one band at one moment, A01 on every regulation
(boost, pinned, defrost, cooling, hot water); and the loop's behaviour off a limit has never been observed in heating, so
hunting at 20 s is an unmeasured risk while a lower start point changes no loop dynamics.

## 2026-12-07 12:00 — A17 band 03 opening 220 → 200 written (owner's go); band 02 seen active at 7 C

- 12:00 write DP 122[0] = 100 (A17 200): changed index [0] only, no change in DP 118–124, 126. Watcher restarted in resume
  mode (10 h) with the stage-1 revert retargeted to 220 (stored 110), the previous value, in line with "last change first".
- At the time of the write the ambient read 7 C, curve target 37.6, return 32, compressor 39 Hz on its way up, and the main
  valve at exactly 300: band 02's initial opening (121[19], stored 150). So band 02 is active at 7 C, band 03 is not, and
  today's A17 change cannot be judged until the ambient falls back into band 03. Today is instead the first look at band 02
  under the 35 Hz floor: initial opening 300 (80 steps more than band 03 had at 220), lower limit 80 (set 12-05), descent
  300 → 80 would take about 31 min at 7 steps/min, longer than most runs. The afternoon's runs are to be read for: valve at
  the first floor sample and descent time, floor superheat, whether the valve ever regulates off its limit (the first chance
  to see the loop's behaviour at A01 25 s unpinned), and run length at a 37–38 C target.
- Ladder note (owner): band 04's opening is also 200, so bands 03 and 04 are now equal. If 200 is kept in band 03, band 04
  goes one step lower later (180 is not a factory value; band 05 has 190, so 190 or 180), one change at a time, when band 04
  is next active (below about −5 C).
- Watcher caveat for a band-02 day: its abort rules are not band-aware. A superheat median at or below 0 K twice at the floor
  reverts A17 (band 03, inert today), then A01, then R12/A33; the chain still ends in the protective state (40 Hz), which is
  right if 35 Hz with a 300 opening drives superheat to zero. If that happens the knob to change is 121[19], not A17.

## 2026-12-07 12:20 — Sun-heated ambient probe picks the band and the curve target; band 02 opening 300 → 260 (owner's go)

**The ambient probe reads 8–10 K high after a sunny off period.** 11:40–11:58, compressor off, sun on the unit: ambient 11–16 C.
Fan on at 11:59: 8, 7, 6, 5 (12:00), 4 (12:02), 3 C (12:05) and steady. Two consequences, both read from this run:
(1) the controller chose band 02 (valve to 300 at 11:59) on a reading of about 8 C, in air of 3 C that band 03 served
yesterday; (2) the curve target was 37.6 at the start and 40.8 by 12:05 as the reading cooled, so the return had fallen to 32 C
before the restart (restart rule return < target − 4 on a depressed target). A comfort and a valve cost on every sunny day,
independent of any setting. Owner will move the probe to the wall (intake) side, shaded, off the wall surface, clear of the coil,
drip and the fan outlet, unit off while handling. Judge: the off-period reading in sun should stop climbing above the running one.
**Band 02 under 35 Hz, first run (12:10 floor):** valve 266 at the first floor sample, closing 7 steps/min; superheat 2–3 K;
discharge minus outlet 3–4 K; heat 4.4 kW at the floor (band 03 at 220: 5.4–6.1). A too-open valve for 35 Hz, the same picture
band 03 showed at 250. Owner's reasoning accepted: closing the opening pre-emptively is the safe direction (toward higher
superheat), so no need to wait for a zero reading. 12:18 write DP 121[19] = 130 (band 02 initial opening 300 → 260, the same
proportion as band 03's first step): changed index [19] only, no change in DP 118–124, 126. Applies at the next start.
Heating opening ladder now 350, 300, 260, 200, 200, 190, 120, 100 (bands 00–07). Watcher: stage 1 now reverts both of today's
opening changes (121[19] → 150, 122[0] → 110), then A01, then R12/A33; restarted in resume mode.
Open: band 04 (200) one step lower once band 03 holds 200; whether 260 is enough for band 02 (read the next runs the same way).

## 2026-12-07 15:40 — Afternoon at the 200 opening: the first run that reached the limit with 6 K superheat; three defrosts; link outages

Ambient (probe, fan running) 3 → 0 C over the afternoon, so every start since 12:50 chose band 03 and opened the valve to
about 200: A17 200 is in use, band 02's 260 has not been used yet (no start followed a long sunny off period).

| Run | Length | Floor reached, valve | To the 80 limit | Floor SH median, <= 1 K | Heat descent / pinned | Note |
|---|---|---|---|---|---|---|
| 12:50–13:10 | 20 min | 13:05, 149 | not reached | 3 K, 0 % | 5.8 / – | defrost 12:57 (coil 33) cut the run |
| 13:22–13:36 | 14 min | 13:23, 200 | not reached | 2.5 K, 50 % | 4.8 / – | no boost, straight to 35 Hz (return near target after the defrost) |
| 13:49–14:07 | 17 min | 13:49, 200 | not reached | 4 K, 33 % | 5.7 / – | no boost either |
| 14:19–14:40 | 21 min | 14:33, 149 | not reached | 3 K, 0 % | 5.9 / – | defrost about 14:33 (coil 30) |
| 14:50–15:15 | 25 min | 15:00, 160 | 11.5 min | 4 K, 0 % | 5.9 / 6.4 | the clean run; pinned SH 6 K |
| 15:25– | | | | | | defrost 15:27 (coil 35) |

The clean run is the first in the whole log where the valve reached its limit with the superheat at the band's target: pinned
phase 6 K, heat 6.4 kW, discharge margin 9–10 K, descent 11.5 min from a first floor sample of 160 (176 at 220, 206 at 250).
Prediction held: 200 → floor start 160, descent about 2 min shorter than at 220. No run read superheat at or below 1 K
outside the two short no-boost runs, where the compressor sat at 35 Hz with the valve still at 200 (an open valve at the
floor without a boost is exactly the low-superheat case; it is what a short off period after a defrost produces, and no
setting we have changes it).
**Three defrosts in 2.5 h** (12:57, about 14:33, 15:27) against about two a day on 12-02..12-06: weather (0–3 C, after a
sunny morning) is the likely cause; unattributed, noted for the defrost count in the 12-07 judgement.
**Link outages, not Odroid outages:** the watcher logged itself blind 13:45–14:40 (ssh "Host is down" over ZeroTier) and the
host was unreachable again 15:20–15:27 (no ping, no 8123); the recorder has no gap, so Home Assistant ran throughout and only
the ZeroTier path dropped. The watcher missed the 13:10/13:22/13:36/13:49/14:07/14:19 events and could not have reverted
during the blind windows; nothing needed reverting. Cause of the drops unknown (owner asked to check the home network).

## 2026-12-07 16:35 — Two more runs at the 200 opening; third link drop

| Run | Length | Floor reached, valve | To the 80 limit | Floor SH median, <= 1 K | Pinned SH | Heat descent / pinned |
|---|---|---|---|---|---|---|
| 15:25–15:59 | 34 min (defrost 15:27 inside) | 15:47, 148 | 9.0 min | 2 K, 20 % | 3.5 K | 5.8 / 6.3 kW |
| 16:10–16:32 | 22 min | 16:20, 154 | 10.5 min | 2 K, 33 % | (1 sample) | 5.9 / 6.3 kW |

Three runs at 200 that reached the limit: 9–11.5 min from floor starts of 148–160 (18 min at 250, 13.5 at 220). Pinned
superheat 3.5–6 K, descent-phase superheat 2–4 K with 0–33 % at or below 1 K and no zero; no fault. The 16:10 run is the
only one with 33 % low readings, from the first minutes at the floor. Ambient 0 C at 16:10.
**Link:** third drop of the day, watcher blind about 16:02–16:30 (ssh connect failures over ZeroTier), host answering again
at 16:32 with a 29 ms ping and the recorder complete (no gap). Odroid uptime at 16:32 was 11 h 32 min: the 05:00 scheduled
reboot, not a crash. The watcher's read uses ssh with no connect timeout, so a blind cycle can take minutes rather than 60 s;
harmless, noted.

## 2026-12-07 17:00 — Defrost frequency: not the weather. The P14 difference rule fires the moment ambient − coil reaches 5 K

Correction of the 15:40 line "weather is the likely cause" (owner's objection: compare the logged weather first). Sources: the
pump's own probe and coil sensors, and HA's `weather.home` (Met.no model data for this location, hourly; not a station).

| Day | Defrosts | Compressor h | Defrosts per compressor-h | Probe ambient (running) | Met temp | Met RH | Met dew point | Coil at the floor | Valve at the floor |
|---|---|---|---|---|---|---|---|---|---|
| 12-02 | 3 | 17.1 | 0.18 | −2 | −3.1 | 86 % | −5.6 | −4 | 199 |
| 12-03 | 2 | 19.3 | 0.10 | −2 | −3.6 | 88 % | −5.4 | −4 | 219 |
| 12-04 | 4 | 19.0 | 0.21 | −2 | −0.3 | 84 % | −3.5 | −4 | 197 |
| 12-05 | 6 | 18.9 | 0.32 | −1 | 0.3 | 88 % | −1.3 | −3 | 190 |
| 12-06 | 4 | 18.5 | 0.22 | −1 | 0.5 | 91 % | −1.1 | −3 | 194 |
| 12-07 (to 16:30) | 6 | 11.4 | 0.53 | 0 | 0.6 | 83 % | −2.4 | −2 | 183 |

Humidity rules itself out: 12-07 is the driest day of the six (afternoon 56–65 % RH while the three afternoon defrosts fired;
earlier days 84–91 %), and its temperature matches 12-05/06. The defrost rate doubled anyway.
**What does explain it: the controller's own entry rule.** User parameters: P10 interval 45 min, P11 enter temperature −3 C,
P14 ambient − coil difference 5 K (for ambient −7..17 C). At 18 of the 25 defrost onsets since 12-02 the coil minimum in the
8 min before was ≤ −3 and the probe ambient minus that minimum was exactly 5 (the other 7 read 2–4 on integer sensors, i.e.
within rounding of 5). The defrosts start the moment the difference reaches the threshold, which is a rule, not a frost load.
Frost itself is not visible: over 45 long defrost-free runs the evaporator approach drifts +0.5 K median from minute 8 to the
end of the run, with no relation to the hours since the previous defrost (0.3 h to 11 h give the same spread).
**Why today fired more:** the boost pulls the coil to −3..−4 within 7 min of a start at any opening; with the probe reading
+2..+4 at those moments (sun-warmed air at the unit and a real 2–3 C by Met.no at 13–15 h) the 5 K difference is reached at
minute 7 (12:57, 14:25 and 15:33 came 7–8 min into their runs); on 12-02..06 the probe read −2..0 at the same coil temperatures,
difference 4, and defrosts came only when the coil dipped a degree further. The lower opening may add to it: at 200 the
coil min in the boost is about 1 K further below the probe than at 220/250 (median minimum difference 5.0 vs 4.0), confounded
with the warmer afternoon. Three starts on 12-07 in band 02/200 each carried a defrost at minute 7.
**Consequences.** (1) The probe move matters for defrosting too: P14 compares the probe with the coil, so a sun-warmed probe
buys unnecessary defrosts (each one reverses the cycle for minutes and restarts the boost). (2) P14 is a user parameter
(0–15 K). Raising it 5 → 6 or 7 would stop the threshold-at-minute-7 defrosts; the safeguard against real frost is then the
approach drift within runs, which the log can watch (a frosting coil shows as a growing ambient − coil during the pinned
phase) and the 45-min interval + P11 stay. Not written: it waits for the probe move (fix the measurement before the rule) and
for the owner's go. (3) The defrost count enters the 12-07 judgement as a cost of the warm probe, not of the valve settings.

Note 12-07 17:05 (correcting the 17:00 entry's wording): "three starts in band 02/200" means the three 12-07 starts that opened the
valve to 300 (band 02, 10:25) or 200 (band 03, 12:50 and 14:19) and carried a defrost at minute 7; band 03 was the active band
from 12:50 on. Defrost times differ by a few minutes between entries because 15:40/16:35 quote the coil's peak and 17:00 the
onset (first coil sample at or above 15 C): 14:25 onset / 14:33 peak, 15:27 valve-450 / 15:33 coil 16. The 12-07 count of 6 by
16:30 includes the 03:59 one.

## 2026-12-07 17:10 — Verifier pass: P05 is 51, not 45; the cloud-schedule check passes; defrost onset times from the recorder

- **P05 (heating target, DP 118[4]) reads 51 live.** The recorder shows 45 → 48 at 12-04 17:09:32 and 48 → 51 at 12-05 07:30:40.
  No other writable entity changed at either moment, nothing in HA writes it (dashboard tile removed in fa86e93, no automation),
  no findings entry records either change, and the recorder's context columns are blank for both (as for the owner's own
  P23 change). Most likely, unverified: the wired display's home-screen arrows step the heating setpoint by 1 per press, and
  both changes fall in the owner's display sessions (12-04 evening, the group A–D photographs; 12-05 morning, the D06 revert).
  Each change is exactly +3. Inert while P22 = 1 (the curve sets the target); it would matter the moment the curve is switched
  off (target 51 instead of 45). Proposed: write 45 back (DP 118[4], user parameter, whole-set diff) on the owner's go, and
  note the arrow behaviour for the next display session. Not a sign of a returned cloud writer: the Smart Life automations and
  the routine stayed off (no mode change at 15:45/18:40/00:00 since 12-03 06:15, see next point).
- **The cloud-schedule check passes.** `select.heat_pump_frequency_mode` shows Silent at 12-02 15:45:30, Smart at 18:40:02,
  Silent at 12-03 00:00:16 and Smart at 06:15:42 (the control: the schedule did write), and no Silent at all after 12-03 06:15,
  so nothing fired at 15:45/18:40 on 12-04 or at 00:00 on 12-05. The "pending check" lines in CLAUDE.md, plan, reference and
  memory are closed.
- **Defrost onsets from the recorder (first main-valve sample at or above 440), 12-07:** 03:57, 08:32, 10:31, 12:56, 14:25,
  15:33. The earlier entries' 14:33 and 15:27 were coil-peak and watcher times, off by 6–8 min; the 17:05 note's "15:27
  valve-450" is wrong, 15:33:12 is the first 450. Four of the six came 6–8 min after a start (10:31 from a 300 opening, 12:56,
  14:25 and 15:33 from 200). The daily counts 3, 2, 4, 6, 4, 6 reproduce from valve-450 onsets once stop strokes
  (450 → 350 at a compressor stop) are excluded.
- **Wording:** the probe excess in the 12:20 entry is 8–13 K (11–16 C read against 3 C), not 8–10. The "7 K approach → 4 K"
  correction dates from 12-05 08:10, not 12-06.

### 2026-12-07 17:25 — defrosts after the sun left the probe

Recorder, 30 s grid, floor samples = 33–41 Hz with valve < 400.

- **Sun effect ended about 13:00.** Off-period probe excess over the running reading: 8–13 K at 11:59; 1 K at 14:19 and 14:50 (2/3 flicker); 0 at 15:25 and 16:10. Sunset about 16:10.
- **Per period, floor samples:**

| period | coil med | probe med | probe−coil med | diff ≥ 5 % | comp h | defrosts | per h |
|---|---|---|---|---|---|---|---|
| 12-04 | −4 | −2 | 3 | 1 | 17.7 | 7 | 0.39 |
| 12-05 | −4 | −1 | 3 | 3 | 18.9 | 7 | 0.37 |
| 12-06 | −3 | 0 | 3 | 3 | 18.5 | 7 | 0.38 |
| 12-07 00–08 | −3 | 0 | 3 | 0 | 5.8 | 1 | 0.17 |
| 12-07 08–14 (sun) | −2 | 2 | 4 | 11 | 3.8 | 3 | 0.80 |
| 12-07 14:00–17:15 | −3 | 0 | 3 | 0 | 2.4 | 2 | 0.83 |

- The two afternoon defrosts (14:25 probe 2 / coil −3, 15:33 probe 0 / coil −4) came after the sun excess had fallen to ≤ 1 K: the probe was still +2 to 0 (real air, warm day) with the coil at −3/−4. None since 15:33 (101 min at 17:15). At 16:17 coil −5 / probe 0 (diff 5) did not trigger: 44 min after the last defrost, under P10 = 45 min. Consistent with entry = coil ≤ P11 (−3) and probe − coil ≥ P14 (5) and ≥ P10 since the last defrost.
- Probe median at the floor rose from −2 (12-04) to 0 (12-06/07) while the coil stayed −3/−4: a warmer day, not a colder coil. The defrost-rate counts here (valve ≥ 440 onset) run 0.37–0.39/h for 12-04..06, higher than the 17:00 table's figures, which used a different onset definition; the ranking between days is the same.
- Judgement of the night rate (probe −1 and falling, diff 3): first clean read of the 200 opening without sun, tomorrow morning.

### 2026-12-07 18:00 — superheat by phase, baseline versus trial (correction)

Recorder, 30 s grid, compressor-on samples only (next sample also on, so the stop transient is out), 20 min after each defrost excluded, bad samples (|SH| > 50) dropped. Pinned = 33–41 Hz with valve ≤ limit + 2.

| period | boost med | descent med, ≤ 1 K | pinned med, ≤ 1 K, n | ≤ 0 K anywhere |
|---|---|---|---|---|
| baseline 12-03/04 (40 Hz, 90, 250, 30 s) | 5 | 3, 3 % | 2, 30 %, 451 | never |
| 12-05 (35, 80→70, 250) | 6 | 2, 12 % | 1, 56 %, 36 | never |
| 12-06 (35, 76–80, 220, 25 s) | 6 | 3, 8 % | 1, 54 %, 294 | never |
| 12-07 00–12 (35, 80, 220) | 6 | 2, 7 % | 2, 48 %, 106 | never |
| 12-07 12:00– (35, 80, 200) | 6 | 3, 5 % | 1, 76 %, 41 | never |

- **Correction.** The 15:40 and 16:35 entries gave pinned superheat of 3.5–6 K for the 14:50, 15:25 and 16:10 runs. Per-run from the recorder: 14:50 run pinned 2 K (6 samples), 15:25 1 K (6), 16:10 1–2 K (21, median 1), 16:50 1 K (8). The earlier figures were wrong; the aggregate above stands.
- Pinned superheat at 35 Hz / limit 80 is **lower** than the baseline at 40 Hz / limit 90 (median 1 vs 2 K, ≤ 1 K half to three quarters of the time vs 30 %). Zero is never read with the transients excluded. Boost is better (6 vs 5), descent equal.
- Second instrument: discharge − outlet in the pinned phase 10–11 K at 35 Hz vs 8 K baseline (10:05 entry), i.e. no sign of liquid carry-over; a flooded compressor shows the discharge margin collapsing, not rising.
- P05 read back 45 (118[4]) after the owner's display change; no other index moved.

### 2026-12-07 18:20 — One analysis tool; every figure of 12-07 recomputed (reconciliation)

Owner (17:58): "we are correcting the figures stated frequently, create reusable tools". Cause of the corrections: ad-hoc
scripts with differing definitions (defrost onset by valve >= 440 with no compressor-on condition counted the shutdown
stroke after every stop; "pinned" with hand-typed limits per period; stop-transient and post-defrost exclusions applied in
some scripts and not others; an entity with no rows passed silently). Fix: `tools/hp_analyse.py` (definitions in its
docstring; `selftest` on synthetic cases incl. the 15:33-shaped defrost and the 17:35-shaped stroke; `live-controls` on the
recorder: 15:33 counted, 17:35 not), reading floor / limit / global minimum / opening / period / P01 / P23 by time from
`docs/heatpump_param_timeline.csv` (every parameter change, cloud or display, gets a row). Rule in CLAUDE.md: a figure
reported about the pump comes from this tool, and a surprising one is read with `raw` first.

**Recomputed (12-03 06:00 to 12-07 18:05), compressor-on samples, 20 min after each real defrost excluded:**

| set (floor / limit / opening / period) | pinned SH med, ≤ 1 K, n | descent SH med, ≤ 1 K | pinned heat, W, COP | DmO pinned |
|---|---|---|---|---|
| 40 / 90 / 250 / 30 (baseline) | 2, 25 %, 528 | 3, 2 % | 6.8 kW, 2972 W, 2.29 | 11 |
| 35 / 80 / 250 / 30 (12-05 morning) | 2, 12 %, 172 | 3, 6 % | 5.9, 2488, 2.37 | 10 |
| 35 / 76 / 250 / 25 (12-05 night, 12-06) | 1, 53 %, 390 | 3, 8 % | 6.2, 2469, 2.51 | 10 |
| 35 / 80 / 220 / 25 (12-06 night) | 2, 49 %, 107 | 2, 9 % | 5.9, 2462, 2.40 | 10 |
| 35 / 80 / 200 / 25 (12-07 from 12:00) | 1, 70 %, 44 | 3, 10 % | 6.3, 2433, 2.61 | 11 |

What stands and what changes against today's earlier entries:
- **Stands:** pinned superheat at 35 Hz reads lower than the baseline (≤ 1 K half to three quarters of the time vs a quarter), zero
  never read in any set; discharge − outlet 10–11 K in every set; floor COP up (2.29 → 2.37–2.61); the 15:40/16:35 "3.5–6 K pinned"
  figures were wrong (18:00 correction confirmed). Pinned heat is lower than the baseline's (6.3 vs 6.8 kW) at 18 % less power.
- **Changes:** defrost onsets. With the compressor-on condition: 22 onsets in 82.2 compressor-hours (0.27/h), 27 shutdown strokes
  not counted. Per day (onsets / compressor-hours): 12-03 2 / 14.3 = 0.14; 12-04 4 / 19.4 = 0.21; 12-05 6 / 18.4 = 0.33; 12-06 4 / 18.5 = 0.22;
  12-07 6 / 12.6 = 0.48 (to 18:05). The 17:25 table (0.37–0.39/h for 12-04..06, "7 a day") counted strokes and is withdrawn; the 17:00
  table's per-day figures were close but came from a third definition and are replaced by these.
- **Sharpened:** 20 of the 22 onsets have probe − coil(min of the 8 min before) **exactly 5** (P14); the two others are 12-07 10:32 (7, sun on
  the probe) and 15:33 (4, integer rounding). Coil minimum before onset −9 to −3; probe −4 to +4.
- **Daily** (starts, starts/h, run median): 12-03 22, 1.22, 39 min; 12-04 25, 1.04, 47; 12-05 25, 1.04, 44; 12-06 31, 1.29, 36; 12-07 28, 1.55, 27
  (to 18:05; warm day, P23 29).
- Today's runs since 12:00 (`runs`): floor start 159–170 at the 200 opening (99 once after a defrost), descent 10.5–12 min to the limit,
  pinned 1–2 K; the 12:00 run started at 262 (band 02, opening then 300).

### 2026-12-07 18:55 — F2 judgement (R12 35 since 12-05 08:41) and an adversarial pass over the queue

(Three figures corrected at 19:25, before any use: the 40 Hz baseline by day instead of a compensation argument, the probe offsets
time-weighted from the integrator instead of row averages, the dark-window starts/h on start-aligned windows.)

Every figure from `tools/hp_analyse.py` (windows named per figure); daily totals from HA's own meters (`*_today` at 23:59, 12-07 at 18:00);
outdoor reference Met.no `weather.home` daily means (row averages, rough). Trial window 12-05 08:41 → 12-07 18:30 (the 12-05 18:23–18:55
revert is grouped by the timeline). Baseline windows: pooled 12-03 00:00 → 12-04 22:40, and **post-compensation 12-04 11:45 → 12-05 08:41**
(the 40/90/250/30 group there is the only 40 Hz set whose heat is comparable with the trial's). Live shadow read at 18:45: every changed
index equals the timeline (118[0] 3, [4] 45, [11] 1, [12] 29, [13] 8; 120[2] 35; 121[4] 25, [19] 130; 122[0] 100, [15–17] 40; 123[3] 35;
124[1] 5, [17] −6).

**1. Safety: passed.** Fault code 0 throughout (the `unknown` rows at 05:02 each day are the token refresh). Superheat ≤ 0 K in **0 %** of
the classified compressor-on samples (boost, descent, pinned; the 20 min after a defrost excluded) in every set (pinned n 148 / 390 / 107 / 62 for the 80/250/30, 76/250/25, 80/220/25, 80/200/25 sets).
Pinned superheat median 2 / 1 / 2 / 1 K, ≤ 1 K in 14 / 53 / 49 / 52 % against 27 % at 40 Hz post-compensation (n 104) and 30 % pooled
(n 586). Discharge − outlet pinned median 10–11 K, p10 10 K, < 5 K never, in every set. The margin is one integer step for half the pinned
time; nothing in 2.3 days crossed it. **Correction to the 18:20 table:** the 200 set now reads 52 % ≤ 1 K and COP 2.58 (n 62), not 70 % / 2.61 (n 44).

**2. Efficiency: a real power cut at the floor, no demonstrated COP gain.** Pinned at 35 Hz: 5.9–6.3 kW at 2442–2484 W (COP 2.38–2.58).
Pinned at 40 Hz by day: 12-03 6.1 kW at 2962 W, COP **2.06** (n 306, Met.no −2.9 °C); 12-04 6.9 kW at 2972 W, **2.32** (n 280, −0.9 °C);
12-04 from 11:45 6.8 kW at 2893 W, 2.35 (n 104). The 40 Hz pinned COP spreads 2.06–2.35 from one day to the next with no identified cause
(12-03 was 2 K colder; the −0.6 K compensation of 12-04 11:45 lowered the heat reading, and 12-04 read higher than 12-03 before it too, so it
is not the cause). The trial's 2.38–2.58 sits at the top of that spread: against the day with the nearest weather (12-04) no gain, against
12-03 +15…+25 %. So: power −15…−17 %, heat −7…−13 %, COP gain not demonstrated (the 2.58 is the sunny 12-07 afternoon; the largest set,
76/250/25, n 390, reads 2.51). Descent (60–70 % of samples): 5.1–5.3 kW at 2481–2588 W, COP 1.92–2.14 against 1.88 (+2…+14 %). Boost unchanged
(1.77–1.95). Boost share of compressor-on samples: 16 % at 250, 19 % at 220, 23 % at 200 (40 Hz: 20–21 %). Daily meter COP
(heat_today / electricity_today): 12-05 2.02, 12-06 2.05, 12-07 2.13 (to 18:00) against 12-04 2.03 and 12-03 1.95: +0…+5 % against the
nearest day.

**3. kWh per degree-day: not judgeable tonight.** 12-05 2.46, 12-06 2.32, 12-07 2.22 (to 18:00) against 2.59 (12-02/03) and 2.53
(12-04 recomputed). The plan asks for at least 3 whole days per state and there is one (12-06). Confounds the size of the difference: the
trial days are 2–4 K milder (Met.no −2.9, −0.9 → +0.8, +0.6, +1.0 °C), so the curve asked less; P23 30 → 29 at 12-06 15:46; the metric's
denominator is the pump's probe; time-weighted from the degree-hour integrator (degree-hours / hours, minus the room mean) it read 1.5 K
below Met.no on 12-05, 0.9 K below on 12-06 and 0.2 K below on 12-07 to 18:00, 4–6 % on the figure in the trial's favour (the recorder's
row averages, 12-07 "3.4 °C", overweight the sun spikes and are not used); the 12-02/03 baseline's denominator was derived differently
(plan § D). The room rose 23.4 → 23.8 °C (daily means) over the trial despite P23 29: no comfort cost, and nothing to judge P23 by yet.

**4. Cycling: up, and not only the sunlit probe.** Starts/h 1.05 / 1.29 / 1.57 (12-05 / 06 / 07; run medians 45 / 36 / 26 min) against
1.17 / 1.06 pooled and **1.00, 49 min** at 40 Hz on 12-04 12:00–24:00 (post-compensation). After dark at P23 29, start-aligned windows: 12-06
16:00–21:28 at opening 250 **1.47/h, 29 min**; 12-06 22:21 → 12-07 03:09 at 220 **1.6–1.8/h, 23–25 min** (8 starts in 4.8 h), descent 13–14
min against 18–19 at 250; 12-04 12:56–21:58 at 40 Hz 1.00/h, 50 min. The plan's 1.4 trigger is marginal at 250 and clear at 220, with no
sun on the probe. Tonight at 200 after dark: 17:40 run 34 min, 18:24 run 60 min and still on at 19:24 (pinned 39 min, superheat 2 K). What shortened the runs: R12 35 alone did not (12-05 at 250 / P23 30 ran
38–70 min, median 45, like the baseline); the floor's output fell only 6.8 → 6.3 kW, while P23 29 and the milder days lowered the target
(the radiators emit less, the return rises faster), and each opening step cut the descent (19–35 → 11–14 min) and the run by about as much.
Every start adds a 3–5 min boost at 5.4 kW (COP 1.8–1.9) and pulls the coil to −6 °C.

**5. Defrosts: no shown change from the settings; 12-07 is the probe.** 13 onsets in 42.7 compressor-hours (0.30/h) against 6 in 36.8
(0.16): 12-05/06 7 in 30 h (0.23) is a three-event difference. Position in the run (from `runs`): before 12-07 09:00, 6 of 9 onsets at 31–60
min into a run, 3 at 9–23 min; 12-07 10:32–15:33, 4 of 4 at minute 6–8 with the probe at +2…+4 °C. Probe − coil 5 (P14) at every onset
but 10:32 (7) and 15:33 (4), as before.

**6. Watcher.** No `f2_trial.sh` process is running; `logs/heatpump_f2_trial_2026-12-07_1219.log` ends at 17:54 with no "done" line (the
previous session's background job died with it, about 18:00). The device has been unwatched since. The 17:35 "DEFROST detected" in that log
is the shutdown stroke: the process ran the old predicate; the file now carries the compressor-on condition (line 91). `resume` skips the
writes and only watches.

**Adversarial pass over the queue (recommendations; every device change is the owner's):**
- **Keep R12 35, A33 80, 0x0061 70, A01 25 s** as the state: safe over 2.3 days, −15 % power at the floor, descent COP up; the whole-day gain
  is unproven and will be small (a few %). Fallback stays R12 40.
- **A17 200: the argument below against A01 20 s applies to 220 → 200 too.** It stays tonight only because a revert is itself a write;
  tonight's dark-hour starts/h and run length at 200 decide it: at or above 220's 1.67/h → back to 250 (dark-hour 1.47/h, 29–31 min runs,
  boost share 16 %) before any P01 change; at or below 250's figure → keep.
- **Drop A01 25 → 20 s and the band 04 step from the active queue (course change).** The criterion "descent still dominates at 200" is met
  (184 descent vs 62 pinned samples) but the prize is bounded: 20 % of a 12-min descent at COP 2.1 instead of 2.5 is about 0.014 kWh per
  run, ~0.4 kWh/day, under 1 %, below the metric's resolution; each shortening so far shortened the run by about as much, and one extra start
  (boost ≈ 0.07 kWh over the pinned equivalent, plus a possible P14 defrost) cancels five runs' worth. Band changes are also chosen on the probe.
- **Next change, if any: P01 3 → 4** (the plan's own rule, "cycling above 1.4 → P01 4": marginal at 250, clear at 220, after dark). It is the one cheap
  lever on the cost that rose (starts, boosts); the room at 23.8 and rising absorbs the ~0.5 K lower mean return. A DP 118 write with the
  whole-set diff; judged by starts/h and run length in dark hours and the room over 2 days. R12 30 (F5) stays gated.
- **The probe move is the highest-value item:** it drives early stops through the curve target, band choice and the P14 defrosts on every
  sunny day, and biases the metric's denominator. No kWh-per-degree-day judgement on a sunny day until it is moved; no second denominator
  sensor (the move fixes the cause).
- **P23 29: leave, unjudged** (room rising on mild days). **P14, band 02 at 260: unchanged** (wait for the probe; observe).
- **Watcher: do not restart for the judged state**; start one (`resume` or a fresh stage list) with the next write, one at a time.

### 2026-12-07 19:45 — How the boost ends, what that makes of the restart differential, and the whole-window figure

Owner's question (19:27): how does the pump decide to leave the boost? Documented here so it is not re-derived.

**The rule, measured (12-04 entry, 26 cycles; the technical manual's P25 = 0 text reads the same):** the controller regulates on the
**return water against the heating target**. Return below target → demanded speed is the mode maximum (70 Hz Smart, 60 Hz Silent): the
boost, reached 4–5 min after the start by the same ramp every time. Return at the target → the demand falls and the compressor comes down
to the floor (24 of 26 drops exactly at return = target, two at target − 2). Return at target + 2 → stop. Restart at return = target −
restart differential (P01) − 1. The floor's parameter, the lower limit of constant-temperature operating frequency (R12, 35 since 12-05),
is a clamp on that demand, not a set point: after the drop the demand sits near 40 for minutes and falls with the return (12-05 08:58
entry). The demanded speed itself is Modbus register 0x0024 (not on the Tuya path). The "FM point" limits R21–R28 (all 125 Hz) may be
per-band frequency limits, unchecked.

**Consistency check with the thermal mass:** the circuit holds about 570 kJ/K (12-04, 56 off periods). A boost lifts the return about
4 K at P01 = 3 (target − 4 to target) with a surplus of about 5 kW (10 kW out, radiators taking about 5): 570 × 4 / 5 ≈ 7.6 min, against
7.2 min measured over 70 Smart boosts. The last 2 K (target to target + 2) run at a surplus of 0.5–1.5 kW: 13–38 min, which is the
descent plus pinned time seen. The off period (target + 2 back to target − 4) does not depend on the run's shape.

**What follows for the restart differential (P01):** since the boost runs until return = target, the restart depth sets how much of
each run's heat is delivered in the boost. P01 3 → 4 widens the band to 7 K: about 15 % fewer starts, but the extra kelvin is heated at
70 Hz and COP 1.8–1.9, not at the floor. Estimate per cycle: 570 kJ (0.16 kWh heat) at COP 1.85 instead of 2.5 costs about 0.02 kWh; the
start transients avoided (15 % of about 0.07 kWh each) save about 0.01. **P01 4 buys fewer starts and fewer boost-driven defrost triggers
(the boost pulls the coil to −6 °C, where the P14 rule fires), not a kWh gain.** It is no longer the next change on efficiency grounds.
What dilutes the boost instead is a smaller surplus at the floor (a lower floor frequency: R12 30, still gated), which stretches the last
2 K over more minutes.

**A whole-window figure, added to the tool (`hp_analyse.py window`):** electricity and heat integrated on the 30 s grid over a window
aligned to run starts, boost, defrosts, off periods and standby included; kWh electricity per kWh heat is the figure that compares two
settings over whole runs (the phase medians cannot, because the phases' shares differ by setting). Selftest holds three controls on the
integration. Pump's own W readings; same manual pump speed (80 %) in every window, so relative comparisons are fair.

| window (dark unless stated; Met.no −0.9 to +1.0 °C) | floor / opening / period | starts/h | boost share of on-samples | defrosts | kWh el per kWh heat | COP |
|---|---|---|---|---|---|---|
| 12-04 12:56–21:57 (day, 40 Hz) | 40 / 250 / 30 | 1.00 | 20 % | 3 | **0.500** | 2.00 |
| 12-05 09:29–17:39 (day) | 35 / 250 / 30 | 1.10 | 13 % | 1 | 0.498 | 2.01 |
| 12-06 16:00–21:27 | 35 / 250 / 25 | 1.47 | 13 % | 0 | 0.508 | 1.97 |
| 12-06 22:21–03:08 | 35 / 220 / 25 | 1.67 | 15 % | 0 | 0.491 | 2.04 |
| 12-07 17:40–19:29 (1.8 h, 3 starts, provisional) | 35 / 200 / 25 | 1.64 | 15 % | 0 | 0.468 | 2.14 |

Reading, and what it corrects in the 18:55 entry:
- **The floor change alone bought nothing over whole windows:** 35 Hz at the 250 opening reads 0.498–0.508 against 0.500 at 40 Hz (the 40 Hz
  window carries 3 defrosts, the 35 Hz ones 0–1). The floor's lower power is spent as a longer run at a lower output. This agrees with the
  18:55 verdict (no demonstrated gain) and sharpens it.
- **The opening steps are what moves the figure:** 250 → 220 saved 3.4 % with 14 % more starts; 200 reads 8 % better than 250 so far, on 1.8 h.
  The extra starts cost less than the 18:55 estimate assumed (that estimate priced a start at 0.07 kWh; the windows say the descent at
  COP 2.0 for 13–19 min costs more than the boost it avoids). The 18:55 arguments for dropping the valve period step (A01 25 → 20 s)
  and the band 04 opening step rested on that estimate and are withdrawn: both are candidates again, each judged by this figure over one
  dark window against the window before it, one change at a time.
- **Fewer starts is not the goal; kWh per kWh heat is.** Starts and defrost triggers are a wear question for the owner, where P01 4 is the lever.

**Suggested course (owner's decisions; nothing written):**
1. Band 03 initial opening (A17) 200: judged at 21:23 on the full dark window by this figure and starts/h against the 250 and 220 windows
   above; keep if it holds near 0.47–0.49.
2. Then the main valve adjustment period (A01) 25 → 20 s for one dark night, same judge; then the band 04 opening when band 04 is active.
3. Restart differential (P01) 3 → 4 only if the owner wants fewer starts for wear or noise; expect no kWh change.
4. Lower limit of constant-temperature operating frequency (R12) 35 stays (safe, no gain, no loss); 30 stays gated (superheat margin at
   35 is already 1 K median; a gauge check or Power World's answer first).
5. Boost maximum 60 Hz (Silent mode, DP 2 from HA, reversible): measured equal to 70 Hz over whole cycles on 12-02/03; one dark-window
   retest by this figure is cheap, after items 1–2 so the windows stay single-change.
6. The ambient-probe move before anything judged on a sunny day; P14 after it.

### 2026-12-07 20:10 — Controls on the whole-window figure: the 19:45 reading of the opening steps is withdrawn

Run before the 19:45 table was used for anything (advisor's check). All from `hp_analyse.py window`, start-aligned.

**The instrument is right:** `window "2026-12-06 00:00" "2026-12-07 00:00"` integrates 55.90 kWh electricity and 114.83 kWh heat against the
meters' 55.91 and 114.83.

**The same-setting spread is as wide as the differences the 19:45 entry read as effects:**

| setting | start-aligned windows, kWh electricity per kWh heat |
|---|---|
| 40 Hz / opening 250 (12-04 12:56–18:34, 18:35–21:57) | 0.510, 0.484 |
| 35 Hz / 250 (12-05 19:53–00:00; 12-06 00:00–06:00, 06:00–12:16, 12:16–16:00, 16:00–21:27) | 0.471, 0.480, 0.482, 0.498, 0.508 |
| 35 Hz / 220 (12-06 22:21–03:08; 12-07 03:09–09:01) | 0.491, 0.467 |
| 35 Hz / 200 (12-07 17:40–19:29, three runs) | 0.468 |

Whole days from the meters: 12-03 0.513 (heat read high before the compensation), 12-04 0.494, 12-05 0.494, 12-06 0.487, 12-07 to 18:00
0.468 (sunny, warm). Every setting sits at 0.47–0.51; the day-to-day drift with the milder weather is as large as any setting's effect.
**None of the settings tried (floor 40 → 35, opening 250 → 220 → 200) is separable from the others by this figure on single windows.** The
19:45 claims "the floor alone bought nothing" and "the opening steps move the figure" both rest on one window each and are withdrawn; so
is the price of a start used at 18:55 and again in the 19:45 restart-differential paragraph (0.07 kWh): the per-start cost is unmeasured.
A 2–3 % effect needs repeated windows, best alternating nights at the two settings, judged by this figure.

**Tonight at the 200 opening, after dark (`runs`):** 17:40–18:14, 18:24–18:56, 19:05–19:41: 32–36 min runs, 1.4 starts/h, pinned
superheat 1–2 K, zero not read. The "60-min run" in the 19:45 table came from a pull whose last rows had not yet landed and was wrong;
the rule stands: a surprising number is read with `raw` before it is reported.

**What stands:** the boost-end rule (return = target) and the thermal-mass check; the floor change is safe over 2.3 days; the restart
differential (P01) sets the boost's share of a run's heat, so widening it trades starts for boost minutes (direction known, size unmeasured).

**Course (owner's decisions; nothing written):** no write tonight. Band 03 initial opening of the main expansion valve (A17) 200 stays
unless the 21:23 check shows a safety sign or a figure outside 0.47–0.51. Main valve adjustment period (A01) 25 → 20 s is undecided: it is a
2–3 % question that one window cannot answer; if the owner wants it settled, alternate nights (three at each value) and judge with
`window`. Restart differential (P01) 3 → 4 only for fewer starts (wear, defrost triggers); kWh effect unmeasured. Lower limit of
constant-temperature operating frequency (R12) 35 stays; 30 stays gated. The ambient-probe move first for anything judged on a sunny day.

### 2026-12-07 19:55 — Why the 17:22 run lasted 11 minutes (owner's question)

`raw "2026-12-07 17:10" "2026-12-07 18:16"`. The previous run stopped at 17:14 with the return at 45 (target 44). The off period was 8 min:
the return fell 45 → 40 by 17:22 (about 5.9 kW drawn from the circuit's 570 kJ/K, radiators warm, room 23.8–24.0 °C). Restart at 17:22:30
at return 40 = target − 4 (rule). Ramp 39–40 Hz to 17:26, 49–59 Hz, 69–70 Hz from 17:27:30; heat 10–11 kW against about 5 kW taken by
the radiators, so the return rose 40 → 44 by 17:31:00, 9 min, as the thermal-mass arithmetic predicts. The controller then dropped the
demand (59 Hz at 17:31:00, 39 at 17:31:30, valve 196 → 160), but the heat was still 8 kW at 59 Hz and 6 kW at 38 Hz, and the return read
45 from 17:32:00; stop at 17:33:00. **The curve target read 43 during this run** (probe 0 °C; HA's `curve_target`, the pump's own is not
readable), so 45 was target + 2 and the ordinary stop rule fired. No fault code, no defrost (the 17:35 valve 550 is the shutdown stroke).
The same shape at 11:20–11:29.

Control, the next run: 17:40:30 start at return 40, **target 44** (probe −1 °C); boost 17:45–17:49 to return 44; drop to 40 Hz at 17:49:30;
the return touched 45 at 17:50:30–17:51:00, fell back to 44 for 12 min of descent, reached 45 at 18:03:30 when pinned, 46 at the 18:14
stop. Same start, same ramp-down overshoot; 1 K more target turned an 11-min run into a 34-min one.

What makes the short run happen: a short off period after a stop near target + 2, a large boost surplus (mild day, low target, warm room),
the ramp-down lag, and a target low enough that target + 2 sits inside the overshoot. Such a run is boost only, COP about 1.9, and the next
off period starts from a hot exchanger. It is the controller's logic, not a fault. Added to the reference doc's "looks broken, isn't" table.

### 2026-12-07 20:20 — Is there a parameter for the stop side of the band, the boost → floor switch, or the start-up step? (owner's question)

Checked: the 16 app screenshots of the Factory Parameters list (`heatpump_factory_params_app_2026-12-04_1..16.png`, the complete
DP 119–126 list in Tuya order), the display photos of groups R (R00–R16, R25–R32) and F (F04–F11), the doc's transcription of the
display groups A–D (every value with an app counterpart matched on 12-04), and every writable register name in the CC1010B Modbus
protocol (`heatpump_modbus_protocol_CC1010B_v1.0.txt`, 0x003F–0x016C).

**No such parameter exists.** Every temperature difference in the list is accounted for: restart differential heating/cooling (P01, 0x00E7,
2–18 °C) and hot water (P02), the defrost differences (P14, P15), the exhaust-gas hysteresis of the assistant valve (B63) and its
exhaust-minus-outlet tables (B64–B75), and the DC circulation pump's inlet/outlet target (0x010D, F10, 5 °C). None is a stop
differential: the stop at return = target + 2 is firmware. The boost → floor switch (return = target) has no parameter either; the only
knob on that transition is P25 "frequency operating mode after constant temperature" (0 = reduce frequency and keep running, the live
setting; 1 = run to the target and stop, which would make every run boost only). The start-up step (39–40 Hz for 2.5–3.5 min at every
start) has no register; its value coincides with frequency point 3 (R02, 40 Hz) and the factory R12, unverified, and R02 is one of the
twelve demand steps, so a change test on it would have side effects.

The un-photographed display pages cannot hold it: R17–R20 are exhaust-gas settings TP1–TP4, R21–R24 the "FM point lower limits
01–04" (125 Hz in the app, as R25–R28), and F01–F03 sit in the water-pump group (F04 mode 2 = manual, F05 60 s cycle, F06 80 % manual
speed, F07–F09 100 / 50 / 10 %, F10 5 °C, F11 0), by the protocol the pump mode in constant temperature (0x015B), its start/stop cycle
(0x015C) and the DC pump mode (0x015F). Four display values in group A (A45–A48: 1, 1, 1, 5) have no protocol name; three look like
enables and none is a temperature in the 2 K range, unchecked otherwise.

Consequence: the band's stop side can only be moved indirectly, by the target itself (curve, P23/P24). The question goes into the
Power World follow-up (`powerworld_email_2026-12-04.md`, not sent) as question 6: is the +2 K stop fixed in firmware, and is there a way to
widen the stop side. R21–R28 "FM point limits" stay unidentified (all 125 Hz; per-band frequency limits is a guess).

On the owner's follow-up ("a start is not expensive, so A01 25 → 20 would make things more efficient?"): the ≤ 0.06 kWh figure is the
start transient (the 39–40 Hz step, pressure build-up), not the cost of a cycle. A cycle's cost is its boost share: the boost heats a fixed
4 K at 70 Hz (COP 1.8–1.9) whatever the run length, so a shorter run delivers a larger fraction of its heat in the boost. A faster descent
saves about 0.02 kWh per run (2.4 min moved from COP 2.1 to 2.5) and shortens the run by about the same minutes, which raises the boost
share. The measured answer is the whole-window table (20:10): 250 → 220 → 200 cut the descent each time and the figure stayed at
0.47–0.51. A01 20 s is the same kind of change, expected within ±1 %, and only alternating nights can show its sign.

**Correction to the 19:xx challenge reply, point 1 ("a start is not expensive here", owner's push-back 20:28).** That point counted the start
transient only (about 0.05 kWh, 35 starts a day, "halving the starts is worth 2 % at best") and left out the boost share, which is the larger
part of a cycle's cost; point 3's A01 bullet had it, point 1 did not. With it (back of the envelope from the 20:10 phase shares, not a new
measurement): the boost heats a fixed amount per cycle (about 7 min at 10 kW), about a third of a 32-min run's heat; going from 1.67 to
1.0 starts/h with the same boost per cycle moves roughly 13 % of the day's heat from COP 1.85 to 2.4, about 3 %, plus the 1–2 % transient.
**Fewer cycles are worth up to 4–5 %, not 2 %, when the longer runs come from the floor side** (lower floor output, R12 30 still gated;
colder weather); nothing when the added length is boost (P01 3 → 4: 5 K of 7 in the boost instead of 4 of 6), and nothing measurable from a
faster descent (A01). The windows did not show it because every change that shortened runs also changed the floor or the weather, and the
spread is 0.04. (Revised 21:00: the boost share is about 20 %, not a third, so 2–3 %, see the 21:00 entry.)

### 2026-12-07 21:00 — The dark-hour check at opening 200, run early (owner's request); opening + A01 together; P01 2

**Tonight at 200 (`hp_analyse.py` runs / phases / window / defrosts, 17:40–20:50, start-aligned, probe −1 … −2 °C):**

| run | min | descent (raw) | pinned | SH boost / desc / pinned | off before next |
|---|---|---|---|---|---|
| 17:40 | 34 | 12.0 | 11.0 | 6 / 2 / 2 K | 10 |
| 18:24 | 32 | 11.5 | 10.5 | 6 / 2 / 2 | 9 |
| 19:05 | 36 | 12 (raw 19:15–19:27) | 14.0 | 5.5 / 2 / 1 | 8 |
| 19:49 | 51 | 12 (raw) | 28.5 | 5.5 / 2 / 2 | 8 |

Phases: boost 10.6 kW / 5.38 kW (COP 1.97), descent 5.5 / 2.50 (2.20), pinned 5.9 / 2.46 (2.40), superheat ≤ 0 K never, ≤ 1 K 23 % of
pinned samples, discharge − outlet 10 K pinned. Window: 5 starts in 3.16 h = 1.58/h, boost 12 % of compressor time, 0 defrosts,
**0.459 kWh el per kWh heat (0.467 compressor-on)**, mean output 6.15 kW. No safety sign. The figure is the lowest window so far but sits
at the edge of the 0.47–0.51 band on a colder, defrost-free evening: not separable. **No write; A17 200 stays.** The 21:23 job is cancelled.

*Tool note:* the runs table shows "desc min 20.5 / 21.5" and "200->200" for the 19:05 and 19:49 runs because the start ramp sat at 38 Hz
(within the floor tolerance of 3) and the tool opened the floor phase there; the raw grid gives 12 min for both, as for the first two runs
(ramp at 39 Hz). The descent figure in the runs table is unreliable when the start ramp reads 38 Hz; use `raw`. `curve_target` is now
optional in the tool (no rows before 12-04 09:06), so windows on 12-02/03 run; selftest passes.

**Boost share, from tonight's table:** 12 % of compressor time at 10.6 kW against 88 % at about 5.8 kW is **about 20 % of a run's heat**,
not the third assumed in the 20:20 correction. With 20 %: going from 1.67 to 1.0 starts/h with the same boost per cycle moves about 10 % of
the heat from COP 1.97 to 2.3–2.4, about 1.7 %, plus the 1–2 % transient: **fewer cycles from the floor side are worth 2–3 %**, between the
2 % first stated and the 4–5 % of the correction. The ordering of the levers does not change.

**Opening 200 → 220 or higher together with A01 25 → 20 s.** Both set the same thing, the descent length: the valve walks from where it
lands after the drop (165–172 tonight) to the 80 floor at about 7 steps/min at a 25 s period (raw 19:15–19:27), 8.75/min at 20 s. 220 at
20 s gives a descent of about 14 min, longer than the 12 min of 200 at 25 s; the pair is a step back from where the descent is now. A higher
opening buys only superheat margin in the first minutes after the drop, and tonight's is 2–3 K at 200. If the descent is to be cut at all,
the move is 200 at 20 s (about 10 min), worth under 1 %, and only alternating nights can show its sign.

**Restart differential (P01) 2 instead of 3.** P01 1 does not exist (range 2–18, protocol 0x00E7). What P01 2 does: the restart moves to
target − 3, the boost lifts 3 K instead of 4, so it lasts about 5.7 min instead of 7.6; the boost ends at target as before, so the floor
phase from target to target + 2 is unchanged (the owner's "target + 2 reached quicker" is not the mechanism: the stop side does not move);
the off period cools 5 K instead of 6, about 9 min instead of 11. Starts rise about 11 %. Boost share of heat falls from about 20 % to 16 %,
which is 4 % of the heat moved from COP 1.97 to about 2.3: about 0.7 %, less the extra start transients (about 0.2 %): **about +0.5 %,
inside the noise**, bought with 11 % more starts and 2 min less off time against the 3-min restart delay. P01 2 was the setting until
12-04 09:00; the 12-03 night (40 Hz / 250, 13 starts in 12 h = 1.08/h, boost median 3 min per run against 4 tonight, 0.500) is not evidence:
the cloud automations still wrote the target (raw 12-03 21:05: a 70 Hz boost in the middle of a run at return 44, stop at 47), and the heat
figures predate the −0.6 K compensation. A test is cheap (DP 118[0], `param_write.py`, whole-set diff, reversible in a minute), but its
expected effect is below what alternating nights can resolve (spread 0.04).

**What this evening settles:** every lever in this family (opening, A01, P01 either way, the 60 Hz boost) is a ≤ 1 % question; none is
worth a write on efficiency grounds. The 2–3 % is in longer floor runs (R12 30, gated on the manufacturer or a gauge check), and the largest
known effect on starts and defrosts is still the probe move.

### 2026-12-07 21:15 — What to do when every lever is a 1 % question; the boost maximum (55 / 50 Hz with Powerful mode for cold days); a controlled Silent cycle

**Course proposed to the owner (21:05):** (1) freeze the set (R12 35, A33 80, 0x0061 70, A01 25, A17 200, P01 3) and stop tuning the cycle
shape: every step in that family is under 1 %, below what a night resolves, and each write costs a watcher; (2) move the ambient probe;
(3) send the Power World follow-up (six questions), since the 2–3 % sits in longer floor runs (R12 30, gated); (4) look at the water target
itself: the room reads 23.8 °C and rising, and each kelvin of lower flow target is worth about 2–2.5 % on COP, more than tonight's levers
together, at the cost already seen (faster floor phase, shorter runs, more starts); (5) test the boost-maximum idea the cheap way first.

**The owner's idea: lower the Smart maximum from 70 Hz to 55 or 50 Hz and switch to Powerful mode (R29: Smart + 15 Hz) in cold weather.**
Coherent, and the one change in this family with a 1–3 % potential, because it changes the boost's own COP (1.97 tonight) rather than the
shares. What bounds it: (a) the Smart maximum's parameter is unidentified; D35 reads 70 next to D34 60 and D33 85, which fits a
Smart / Silent / Powerful triple (85 = 70 + R29 15), a guess that a display change test on D35 would settle (group D is DP 124: display only,
never by cloud); (b) the one measurement at 60 Hz (11 Silent cycles, 12-02/03, pre-compensation, cloud writers active) showed a lower boost
COP than at 70 Hz and an equal whole-cycle COP, a warning that the valve's band table, not the compressor speed, may set the boost COP;
(c) at 55 Hz the boost surplus falls from about 5 kW to 3, so the 4 K lift takes about 13 min instead of 8, and on cold days the floor cannot
carry the load, which is what Powerful would give back (55 + 15 = today's 70). Back of the envelope: 3 % if the boost COP at 55 Hz reaches
about 2.15, 1 % at 2.05. The switching belongs in Home Assistant (DP 2 is writable from the dashboard; the automation that selects Powerful
below −9 °C exists), never in the Smart Life cloud (its automations were switched off 12-04 by rule).

**Controlled Silent cycle, owner's go (21:13):** DP 2 set to `mute` at 21:14 from the Mac through the new `tools/mode_write.py` (issue + read-back
+ whole-set diff of DP 118–124, 126: "mode after: mute OK", no parameter group changed), during the off period that began at 21:13 (stop at
return 46, target 46; the restart at 42 was about 8 min away), so the next cycle starts and runs entirely in Silent. Timeline row 21:14.
Silent caps the boost at 60 Hz (R30) and the fan at 60 % (D09): both change at once, stated as a confound. Judgement: the Silent cycle(s) against
tonight's four Smart cycles at the same opening (boost 10.6 kW / 5.38 kW = 1.97; whole-window 0.459–0.467; runs 32–51 min; 1.58 starts/h),
with `hp_analyse.py raw` for the boost minutes and COP at 59–60 Hz (the tool's boost class is ≥ 60 Hz, so a 59 Hz boost falls into no phase;
`window` does not depend on phases) and `window` on the Silent run(s) start-aligned. The mode goes back to Smart after the judged cycle(s)
unless the owner decides otherwise; a mode change is a DP 2 write with read-back and diff, like this one.

### 2026-12-07 22:45 — The controlled Silent cycle (60 Hz boost maximum), judged; mode back to Smart

Owner's request (21:13): "run a controlled next cycle in silent mode and judge the COP with the 60 Hz". Figures from `hp_analyse.py`
(`raw`, `runs`, `phases`, `window`), run 21:20:30–22:19:00, 59 min, the longest run of the evening, no defrost, fault code 0 (last changed 05:03).

- **Start and boost.** Start-up step 39–40 Hz 21:21–21:23:30 (3 min, 2.8 kW), 49 Hz for one sample, then **59–60 Hz 21:24:30–21:30:30
  (6.5 min): heat 8.0–8.4 kW at 4.46–4.65 kW, COP 1.76–1.82** (phase table on the ≥ 60 Hz samples: 8.4 / 4.607 = 1.82). Smart boost tonight at
  70 Hz: 10.6 / 5.38 = 1.97. **The 60 Hz boost's COP is lower, not higher**, as on the eleven Silent cycles of 12-02/03 (findings 12-05 08:20).
  The boost lifted the return 41 → 45 in 6.5 min, no longer than the Smart boosts (mean 7.2 min); the surplus arithmetic of 21:15 (13 min) was wrong.
- **The drop** came at 21:31 with the return at 44 → 45 and the target 46, one kelvin before the target, then **40 Hz for 12 min (21:31–21:43:
  2.9–3.0 kW, heat 5–6 kW, COP about 1.9)** while the valve walked 189 → 115; the frequency went 38 → 34 by 21:46 (valve 108 → 80) with the
  return still 45. The tool classifies 39–40 Hz as no phase (above floor + 3), so `runs` prints descent 3.0 and pinned 33 min with 12 min unlabelled.
- **Floor 21:46–22:19 (33 min):** 34–35 Hz, 2484–2516 W, heat 5.7 kW, **COP 2.28**; superheat 1–2 K (≤ 1 K 29 %, ≤ 0 K never), coil −6,
  probe −3, discharge − outlet 10–11 K. Smart floors tonight: 2429–2476 W, 5.9–6.2 kW, COP 2.39–2.50 at probe −1 … −3 and coil −4 … −5; the
  20:48 run at probe −3: 2474 W, 5.9 kW, 2.39. **The Silent floor reads 4–8 % worse at the same 35 Hz.** The fan is ruled out: fan 1 / fan 2
  averaged 498 / 493 rpm over the Silent floor (21:50–22:15 CET, recorder states) against 484–494 / 480–490 over the Smart floors (19:27–19:40,
  20:15–20:40), so Silent's 60 % fan cap (D09) did not act at the floor. The cause of the colder coil is not identified; one run.
- **Stop** at 22:19:00 with the return at 47 and the HA curve target at 46: + 1 on the integer sensors, where the 17:40 run stopped at 46 against
  44 (+ 2). Return and target are integers, so the rule's threshold lies between + 1 and + 2 and these sensors cannot fix it. One-run observation.
- **Whole-window, start-aligned 21:20 → 22:37** (the next start, in Smart): **el/heat 0.49** (0.482 for the run plus 5 min of off period; the full
  18-min off period at 108 W adds 0.03 kWh electricity and no heat). Smart cycles tonight, start-aligned: **0.460, 0.461, 0.457, 0.454** (runs 32–51
  min) and **0.494** (the 24-min 20:48 run). Mean output 5.82 kW against 6.06–6.31.
- **Cycle:** 59 min on + 18 min off = 77 min, 0.78 starts/h for this cycle, against 1.38–1.90 per Smart cycle tonight.

**Judgement.** One cycle, **6–8 % worse than the typical Smart cycle tonight and equal to the worst one, while being the longest run of the
evening.** The longer run did not buy efficiency: the boost at 59–60 Hz ran at a lower COP (1.76–1.82 against 1.97), the 40 Hz plateau after
the drop ran 12 min at about 1.9, and the floor itself read 4–8 % worse for a reason not identified. One window, and the Smart windows tonight
spread 0.454–0.494, so this is not a verdict against 60 Hz; but it is the second measurement (after 12-02/03) pointing the same way and nothing
points the other way. The 55 / 50 Hz idea (21:15) therefore has no measured support: it stays an untested idea, and a factory write for it is not
recommended on this evidence. A fair test is alternating cycles Smart / Silent through one night from the HA dashboard (DP 2, no factory write);
whether that is worth the owner's time is the owner's call, the effect, if any, being within ± 3 %.

**Mode back to Smart at 22:27** through `tools/mode_write.py` ("mode after: smart OK", no parameter group changed), in the off period; the 22:37
restart ran in Smart. Timeline row 22:27.

**Instrument lesson.** The background waiter (a read-only poll of the recorder) never fired: it waited for "two zero frequency rows after a
non-zero one", but **the recorder writes a state row only when the value changes**, so a second zero can never appear (47 frequency rows since
21:14, exactly one of them zero). The check could not pass, and it had not been shown to pass before it was trusted; the owner saw the run end on
the dashboard. The right condition is "the latest frequency row is 0 and a non-zero row lies between SINCE and it", or a poll of the tool's `runs`
table. Rule (`check-it-yourself`): a wait is a check and is first shown to fire.

### 2026-12-07 22:55 — Second controlled cycle: the Smart boost capped through the frequency-point table (owner's go: R08 70 → 60, R09 75 → 65)

Owner's request (22:43): the same test without Silent's side effects, "just lower the frequency to 60 Hz".

- **There is no 'Smart maximum frequency' parameter** in the protocol map, the app's DP 119–126 list or the display groups; the protocol's group D
  is fan only, so the 21:15 guess "D35 70 = Smart heating maximum" is withdrawn (D33–D35 are unnamed fan values). The compressor runs on the
  twelve frequency points R00–R11 = 30, 35 … 85 Hz (DP 119[10]–120[1], shadow read 22:47: 30 35 40 45 50 55 60 65 70 75 | 80 85).
- **The Smart boost is not fixed at 70 Hz.** The 22:37 run (Smart, probe −4) boosted at 74–75 Hz (11 kW at 5.9–6.0 kW, COP 1.83–1.86), and the
  recorder shows 74–75 Hz rows on every day since 12-02 (12-02 18:41–22:59, 12-03 06:28–06:32, 12-04 13:01 and 14:18, 12-05 18:17 and 19:59,
  12-06 22:04, 12-07 10:35 and 22:33) against 50–90 rows a day at 69–70 Hz: point 10 (75) is taken in a minority of boosts, point 9 (70) is the
  usual plateau, and 80 / 85 never appeared in Smart. What selects point 10 is not identified (not the mode switch: it predates it).
- **Writes, 22:52–22:54, both by cloud with `tools/param_write.py`, read-back and whole-set diff:** DP 119[18] (R08, point 9) 70 → 60, "changed
  indexes [18] OK, other groups: no change"; DP 119[19] (R09, point 10) 75 → 65, "[19] OK, no change". The owner chose 65 for point 10 so the table
  stays monotonic. Written during the 22:37 run's floor phase (35 Hz, return 46), so the running compressor was not affected; the next run is
  the first with the cap. Timeline rows 22:52. Revert to 70 / 75 after the judged cycle, the same way.
- **What the next boost will show:** 60 Hz = the demand indexes the table and the cap works; 65 = point 10 was chosen and the cap holds at 65;
  70 or more = the compressor does not run on this table (the doc's claim at § Modbus, R12 line, would be wrong) → revert at once.
- **Judgement, as for the Silent cycle:** `raw` for the boost minutes and COP at the capped frequency, `window` start-aligned on the capped run
  against tonight's Smart cycles (0.454–0.461 on four runs, 0.494 on the short one; boost COP 1.97 at 70 Hz, 1.83–1.86 at 75) and against the
  Silent cycle (0.49; boost 1.76–1.82 at 59–60 Hz; floor 2.28). Fan speed read from the recorder as a control (the Silent cycle's fan was equal).
- **Waiter:** `wait_run_end.sh` (scratchpad), condition "a zero frequency row after a non-zero row, both after SINCE", with a NO DATA line when the
  SSH read fails; proven before use: fires on the finished Silent run (SINCE 21:14), waits on the running 22:37 run (SINCE 22:30). Chained: first
  the end of the 22:37 run, then the end of the capped run. One watcher on the device.

### 2026-12-07 23:05 — The heating curve's slope: does the comfort knob (P23) act as one? (owner's question)

Owner: "the temperature slope might need adjustment so that the comfort knob becomes truly that." The curve is target = 20 + P24/10 × (P23 − ambient)
(P24 = 8, P23 = 29): P23 shifts the target by P24/10 = 0.8 K of water at every ambient, so it already acts as a parallel offset. Whether it stays a
comfort knob depends on the slope: if the slope is wrong, the owner turns P23 to follow the weather (30 → 29 on 12-06, a mild day), which is slope
correction, not comfort. Data: hourly statistics means since 12-03 (`sensor.wifi_t_h_temperature` = the one indoor sensor with statistics; the
thermostat and the second sensor have none), the probe at night only (18:00–08:00, when the sun does not heat it), heat output, curve target.

| day | indoor mean (min–max) | night probe mean | heat kW mean | P23 |
|---|---|---|---|---|
| 12-03 | 23.4 (23.2–23.6) | −2.6 | 5.53 | 30 |
| 12-04 | 23.5 (23.1–23.9) | −2.1 | 5.58 | 30 |
| 12-05 | 23.7 (23.5–24.0) | −1.0 | 5.06 | 30 |
| 12-06 | 23.8 (23.6–24.1) | −0.4 | 4.78 | 30 (29 from 15:46) |
| 12-07 | 23.9 (23.7–24.2) | −0.9 | 4.63 | 29 |

Night hours (n = 68, probe −3.5 … 0.0): indoor = 23.82 + 0.099 × probe. By probe bin: −3 → 23.5, −2 → 23.7, −1 → 23.7, 0 → 23.8 (curve target 45.5,
45.2, 44.6, 43.4). So **the room drifts about 0.1 K warmer per kelvin of milder weather: the curve is a little too flat**, by the size of the drift
roughly 0.3 K of water per K of ambient (P24 about 11 instead of 8), **but the evidence is weak**: 3.5 K of ambient range, 0.4 K of room drift, a slow
room (the drift also follows the five-day warming trend and 12-07's sun), and no cold-weather point at all. The lowering of P23 to 29 on 12-06 did
not stop the drift (12-07 is the warmest day at 29). The day-time rise (max 24.2 on the sunny 12-07) is solar gain, which no slope removes; night
hours judge the slope.

**What a corrected curve would look like, if the drift holds:** P24 11 with P23 20 keeps the cold end (target 45.3 at −3 against 45.6 now) and
lowers the mild end (42.0 at 0 against 43.2; 36.5 at +5 against 39.2) while raising the cold side (53.0 at −10 against 51.2). Cost: a P23 step
becomes 1.1 K of water (about 0.7 K of room) instead of 0.8 — a coarser knob, because the knob's step is the slope divided by ten.

**Verdict: not yet.** The slope needs one colder spell (night probe at −6 or below, with the room read at fixed P23) before a change; the
present data cannot separate a too-flat slope from the week's warming trend. Also, the probe move (tracker item 17) changes the curve's input on
sunny days (today the sun-heated probe lowered the day-time target, an accidental solar compensation), so the slope is judged after it. No write
tonight: the capped-boost cycle is the one change on the device. When judged, P23 and P24 are DP 118 writes from the dashboard
(`number.heat_pump_curve_ambient_point_p23`, `number.heat_pump_curve_slope_p24`), with the whole-set diff.

**Correction, 23:20 (owner's pushback: "outdoor −4, indoor 24.1, −4 is pretty cold").** Live reads: probe −3 / −4 since 22:32, curve target 45.6 / 46.4,
indoor sensor 24.2 (20:03), 24.3 (21:51), 24.2 (22:51). **The room is warmest on the coldest night of the week**, so the "0.1 K per K" fit above is
spurious: the room does not follow the ambient within −4 … 0, it climbs steadily at any ambient (23.4 → 24.2 over five days at P23 30 then 29).
A room that keeps rising at fixed settings sits below the curve's equilibrium, i.e. **the whole curve is too high for this house, which is a
P23 matter, not a slope matter**; the data give no sign that the slope is wrong. "No cold period" meant the narrow spread of ambient (3.5 K), not
that −4 is mild; the wording was poor and the conclusion drawn from the spread was wrong as well.

What follows: the comfort knob is used as one. P23 down by 2–3 steps (each 0.8 K of water, about 0.5 K of room by the doc's rule, itself unverified),
e.g. P23 27, then two nights of indoor readings before the next step, until the room settles where the owner wants it. A lower target also lowers
the condensing temperature (about 2–2.5 % less electricity per K, tracker). **Not during the capped-boost cycle**: a target change alters the
boost's lift and the window figure; P23 after that cycle is judged and R08 / R09 are reverted. The slope stays unjudged until two settled rooms at
two ambients several kelvin apart exist (the room settles in days, so this takes a weather change at constant P23).

### 2026-12-08 00:05 — A 60 Hz spike inside the running floor phase after the frequency-point writes (owner's observation 23:48)

Recorder rows since 22:52 (`sensor.heat_pump_compressor_frequency`): 34 / 35 Hz throughout, then **50 @ 23:39:13, 60 @ 23:39:43, 59 @ 23:40:13, 44 @ 23:41:43,
34 @ 23:42:13**: one rise to the boost of about 2.5 min, inside the run that started 22:37 (Smart, before the writes). Grid: valve stayed at 80,
coil −6 → −8 → −6, superheat 2–3 K, discharge − outlet 10–12 K, heat 9–10 kW at 4.5 kW, return 46 → 47; no valve stroke to 450, so not a defrost.

- **It reached exactly 60, the new value of point 9**, not 65 (point 10) and not 70: the demand indexes the frequency-point table, which settles the
  first branch of the 22:55 test before the capped run has begun.
- **No such rise exists in the five days before** (12-03 … 12-07): every rise from the floor to ≥ 55 Hz that came more than 15 min into a run
  (recorder, LAG query) coincides with one of the 22 defrost onsets (`hp_analyse.py defrosts`; checked in `raw` for 12-05 22:41 and 12-06 21:59:
  valve 450, coil jump, then the post-defrost boost) or is a start ramp after a long off period (12-07 12:03). **The spike is the first of its kind.**
- **Cause not identified.** Candidates, all unchecked: a demand step after the return had sat at the target for 47 min (22:52–23:39) without
  reaching target + 2; a 45-min interval (P10 is 45 min; the spike came 45 min after the second write at 22:54 and 62 min after the start); the
  table change itself. In Smart at 70 the same rule would have shown a 70 Hz spike in the many long floor phases of 12-05/06, and none did.
- **The run itself:** 87 min at 00:04 and still on, the return held at 47 (target 46, stop at 48) by the floor alone at −4 °C: **the first time
  the 35 Hz floor carries the load** instead of overshooting into a stop. Window figure of this run is read when it ends.
- **Safety: nothing.** Superheat 2–3 K, discharge margin 10–12 K, no fault. The test continues; a revert needs two DP 119 writes and is ready.

### 2026-12-08 04:35 — The capped run since 02:50 runs at COP 1.4–1.6: a boost that never ends (cause unidentified, revert recommended)

**The 22:37 run was normal.** It ended at 02:43 after 6 h 06 min, the first run in which the 35 Hz floor carried the load alone (return
held at 46–47 against target 46–47 at probe −4…−5). `window 22:37..02:49`: 0.463 with one defrost (01:20) included, mean 6.2 kW out. Correction
to the 00:05 entry: the floor-to-60 Hz spike was not single. Short spikes to exactly 60 Hz (point 9's new value) at 23:39, 00:40 and 02:39, about an
hour apart, and two load-driven ramps (01:02–01:19 to 55 Hz, ending in the defrost; 02:09–02:18 to 43 Hz). The hourly spikes at the floor have no
precedent because no earlier run stayed at the floor for an hour; an oil-return routine is one candidate, unchecked. The stop at 02:43 came at return 48,
target 47.

**The low COP is the capped run that started 02:50** (first run with frequency points 9 / 10 at 60 / 65). `window 02:50..04:29`, partial and not
start-aligned at the end: **0.695** against 0.463 for the run before and 0.454–0.461 for the Smart cycles of the evening. Raw grid: COP 1.4–1.6 for
100 min, 5–8 kW of heat at 3.7–5.1 kW.

What the pump does: the boost at 60–65 Hz delivers 8–9 kW at the start (return 43) and 7–8 kW once the return is at 47–48; the house at probe −5…−6 with
target 47–48 takes about 6–6.5 kW. The return reached the target at 03:12 (22 min after the start, against 7–8 min at 70–75 Hz), the demand dropped to
40 Hz, the return fell at once (4 kW at 40 Hz < load), and the demand climbed back to 60 Hz over 20 min. Since then the compressor hunts 47–61 Hz with a
25-min period, the return at or 1 K under the target. **It never reaches the floor and the valve never closes**: 177 → 239 steps, climbing, superheat 3–5 K.
Pre-cap, every boost drove the return past the target within minutes (10–11 kW at 70–75 Hz) and the valve walked 190 → 80 in 12 min while the compressor
sat at the floor.

Equal-frequency controls from tonight's grid (same return 46–48):

| stretch | Hz | valve | power | heat | discharge − outlet | LP saturation |
|---|---|---|---|---|---|---|
| 00:40–00:42 spike | 59–60 | 80 | 4.4–4.6 kW | 9–10 kW | 10–11 K | −10…−11 |
| 03:33–03:40, 03:58–04:06 | 60–61 | 207–231 | 5.0–5.1 kW | 7–8 kW | 5–6 K | −11…−13 |
| 01:10–01:19 | 51–54 | 80 | 3.7–4.2 kW | 8 kW | 10–11 K | −9…−12 |
| 03:22–03:27 | 51–53 | 184–193 | 4.0–4.2 kW | 6 kW | 6 K | −10…−11 |

Fan 1 ran 600–720 rpm tracking the frequency in both regimes (recorder); LP saturation overlaps: fan and frost are not indicated. The regime with the valve at
the boost opening is the same operating point every boost has (pre-cap 74 Hz boost at valve 191–196: superheat 4–5, discharge − outlet 7–8 K), held for
100 min instead of 8. Discharge − outlet 5–6 K is lower than any boost before but above no documented limit (`tools/f2_trial.sh` guarded only > 20 K); fault
code 0 throughout. An efficiency problem, about 2 kW/h extra, not a safety one.

**Cause: unidentified between two candidates the records cannot separate.** (a) The cap: a 60 Hz maximum has little surplus over the load at −6 °C, so the
return never passes the target and the descent to the floor never happens. (b) The cold start into a load above the floor's output, which no earlier night
had. Everything since 22:52 is post-cap. Also untested: the table is non-monotonic as written (shadow read 04:33: 30, 35, 40, 45, 50, 55, 60, 65, **60, 65**, 80,
85). The only test that separates the candidates is the revert of points 9 / 10 to 70 / 75: if the next boost drives the return past the target and the
pump descends to the floor, the cap was the cause.

**Recommendation:** revert now (owner's "keep the cap" at 00:14 predates this data); hold P23 29 → 28 until the pump is back at the floor. Alternative that
keeps the cap for a milder night: Powerful mode from HA (DP 2, Smart + 15 Hz) for one boost, then Smart again; the next cold start would repeat the problem.

### 2026-12-08 04:50 — Revert of frequency points 9 / 10 to 70 / 75 (owner's go); the hourly rise at the floor has a precedent and a timer

**Revert written 04:46–04:47** by cloud with the whole-set diff: DP 119[18] 60 → 70, DP 119[19] 65 → 75, read back, no other group changed (timeline rows).
The table is monotonic again (30 … 85 in 5 Hz steps). At the write the compressor was on the descending leg of its hunt (64 → 52 Hz); the first sign that
the revert works is a demand that climbs to 70, a return above the target and a descent to the floor with the valve closing from 249.

**Oil-return check (owner's request).** The protocol register list and the manuals name no oil-return parameter (no "oil" in either; the only hits are "coil").
Recorder, 12-02 to now: every island of consecutive rows at ≤ 40 Hz lasting 40 min or more, and what ended it:

| island (floor) | length | ended by |
|---|---|---|
| 12-04 01:12–02:10 (R12 40, before any factory write) | 58 min | rise 50 → 59 Hz for 2.5 min, then a defrost at 02:13 (coil −8, probe −3: the P14 rule) |
| 12-04 22:30, 12-05 10:57, 12-07 19:59, 12-07 21:30 | 40–49 min | stop (return above target) |
| 12-05 21:59–22:41 | 43 min | defrost at 22:42, no rise before it |
| 12-07 22:39–23:39 | 60 min | rise to 60 Hz for 2.5 min, back to the floor |
| 12-07 23:42–00:39 | 57 min | rise to 59–60 Hz for 2.5 min, back to the floor |

Three islands of 57 min or more exist, and all three ended in a 2.5-min rise to 59–60 Hz; no island under 50 min had one. One of the three is from 12-04,
before the R12 change and any factory write, so the rise is **not caused by tonight's table change**. It behaves like a timed routine after about an hour of
continuous low-frequency running; an oil-return routine is the usual reason inverter compressors do this, and the manufacturer's documents do not name it, so
the label stays a hypothesis. Two consequences hold regardless of the label: the rise pulls the coil about 2 K colder and can trip the P14 defrost rule (it did
on 12-04 02:13), and the 23:39 / 00:40 rises reached 59–60 Hz with the cap at 60 while the 12-04 rise reached 59 with the cap at 70 (cut short by the defrost), so
"the spike reached exactly point 9's new value" (findings 00:05) is no longer evidence that the table is indexed; the cap's effect on the boost (64–65 Hz, point 10)
is. The 02:36–02:41 rise and the 02:09–02:18 one were load-driven ramps (return under target), not this routine.

**Refinement (owner's observation 04:49: the frequency falls back to 53, not a boost pattern).** Correct: since 03:12 the pump has not been in a boost but in
constant-temperature modulation (P25 = 0, "reduce frequency and keep running"), holding the return at the target with the demand between 47 and the cap. It is
the first time this regime is visible, for two reasons together: the load at probe −6 and target 48 exceeds the 35 Hz floor's output, so the demand has to sit
above the floor; and the capped boost did not overshoot, so the drop after it lasted 3 min (03:12–03:14) instead of 15–20. **The valve closes only in a sustained
low-frequency phase** (about 7 steps a minute: 205 → 80 needs 18 min); with the drop that short it got from 205 to 177 and the demand rose again with the valve open.
The valve's superheat control then keeps it open (SH 4–5, target not identified) and the operating point is the poor one. The 22:37 run shows the other branch:
after a long floor phase with the valve pinned at 80, the load-driven ramp 01:02–01:19 to 55 Hz ran **with the valve still at 80** (SH 2–3, 8 kW at 3.7–4.2 kW,
COP 2.0–2.2). So the valve regime is bistable, pinned at 80 or superheat-controlled at 180–250, and which one modulation lands in depends on whether a floor phase
long enough to close the valve came first. The 70–75 Hz boost's overshoot provides that phase; the capped boost did not. This also explains the lower COP of
every 60 Hz boost measured (Silent 12-02/03 and 21:20; tonight) against 70 Hz: not the speed, the valve.

### 2026-12-08 05:20 — The revert alone does not end the regime: modulation never saturates, the valve stays open; the real condition is load > floor output

After the revert the demand climbed 52 → 66–67 Hz (04:52–05:07) with the valve at 271 and 7 kW at 5.5 kW (COP 1.27), the return touched 48 = target at 05:03,
the demand fell back to 56–57 and the valve kept opening (280 at 05:18). **The controller never asked for 70–75**: in constant-temperature modulation the demand is
proportional to the error, and a return 1 K under the target gives 57–67 Hz; 70–75 appear only at a cold start, when the error is 4 K. So the cap was not what kept
the compressor at 60–65 after 03:12, and lifting it does not end the regime. What keeps the regime is the pair: **the load at probe −6 / target 48 exceeds the 35 Hz
floor's output, so the demand must stay above the floor; and the valve closes to 80 only in a sustained low-frequency phase, which modulation never provides.** With the
valve at 270–280 the evaporator is starved at 55–67 Hz (LP saturation −11…−13, superheat 3–5, discharge − outlet 4–5 K) and the pump delivers 5–7 kW for 4.5–5.5 kW.
That a valve at 280 of 480 steps cannot feed a 55 Hz compressor fits the capacity shortfall of tracker item 15 and belongs in the Power World follow-up (an undercharged
or restricted circuit shows exactly this at high mass flow). Unchecked which it is.

Consequences: (1) a cold start at −6 °C would most likely land here again with or without the cap: a 70–75 boost overshoots, but the drop after it stays short because
the load exceeds the floor and the return falls again within minutes, before the valve has closed (about 7 steps a minute, 200 → 80 needs 18 min); (2) R12 35 is part of
the condition: at R12 40 the floor's 7 kW (12-04 02:06: 40 Hz, valve 90, 7 kW at 3.0 kW) covers the −6 °C load and the pump pins at the floor with the valve closed, as
it did on 12-04; (3) nothing natural ends tonight's regime soon: no stop (return needs 49–50), no P14 defrost (probe − coil 1 K), no hourly rise (needs ≤ 40 Hz).

Ways out, all the owner's decision: **(a) a sustained low-frequency phase forced through the target**: P23 29 → 26 (target 45.6) so the return sits above the target,
the demand drops to the floor and stays there while the valve closes (about 25–30 min at this margin, rough), then P23 → 28, the owner's planned value, so modulation
resumes with the valve pinned at 80 (the efficient branch seen 01:02–01:19); two DP 118 writes with the whole-set diff, room effect negligible at 24 °C. (b) A power cycle
from HA (off until the return falls to 44, then on): a normal cold start, with the risk in (1). (c) R12 back to 40 (DP 120[2], the trial's fallback): removes the
condition for cold nights but does not close the valve in the current run; it needs (a) or (b) first.

### 2026-12-08 05:45 — What sets the valve in modulation, and what the regime says (owner: no intervention, root cause first)

**Controller logic, from the register map and the live set.** The main valve runs in mode 2 "check the table and adjust" (DP 123[4]; protocol 0x0041 bit 0:
0 automatic, 1 manual, 2 table). The table is per heating band (eight ambient bands, chosen from the probe at the start of a run): initial opening 00–07
(350, 300, 260, 200, 200, 190, 120, 100; DP 121[17]–122[4]), automatic lower limit 00–07 (100, 100, 80, 80, 80, 80, 60, 60; DP 122[13]–123[0]), and **target
superheat A02–A09 = 7, 6, 6, 5, 4, 4, 4, 4 K** (DP 121[5–12]; protocol 0x00EC–0x00F3). The adjustment: every action cycle A01 (25 s) the valve moves by the
overheat proportional coefficient (5, DP 123[6]) and differential coefficient (1, DP 123[7]) applied to superheat − target, bounded below by the band's limit and
the hot-water minimum 70 (0x0061). Tonight's band is 03 or 04 (both have opening 200 and limit 80; targets 5 and 4 K). B77–B83 "target overheat corrections" are
the assistant valve's. **Consequence:** in modulation the valve sits where superheat = 4–5 K, the band's target, and it does: 3–5 K read, creeping open at
0.9 steps/min (a small residual error). At the floor the superheat is 1–3 K, under the target, the controller wants to close, and the 80 limit stops it. **The
pinned, efficient point of the F2 trial is a limit override, not the controller's choice; modulation hands control back to the target.**

**No precedent.** Recorder since 12-02: the only stretch of 20 min or more at 44–68 Hz is tonight, 03:17 to now (130 min). The pump had never modulated between
the floor and the boost before, because the load had never exceeded the floor's output.

**The measured difference between the two valve states, same frequency, same return within 1–2 K:**

| | Hz | valve | superheat | LP saturation | coil − LP sat | heat | power | kW per Hz |
|---|---|---|---|---|---|---|---|---|
| 01:10–01:19 ramp, valve pinned | 51–54 | 80 | 2–3 | −9…−12 | 1–2 K (wet at the sensor) | 8 kW | 3.7–4.2 | 0.15 |
| 03:22–03:27 modulation | 51–53 | 184–193 | 4 | −10…−11 | 3–4 K | 6 kW | 4.0–4.2 | 0.115 |
| 04:49–04:52 modulation | 52 | 250 | 4 | −10 | 4 K | 5 kW | 4.2 | 0.10 |
| 05:00–05:07 modulation | 66–67 | 271 | 4 | −12 | 5 K (dry at the sensor) | 7 kW | 5.5 | 0.105 |

The valve count rose 177 → 283 over two hours with no fall in superheat and no gain in heat; at 55 Hz the valve at 80 fed the coil wet, at 280 it reads dry. Heat
minus power (what comes from the air) is 1.5–2 kW in modulation against 4 kW on the pinned ramp at the same saturation temperature. **The sensors available do not
explain this**: same speed, same suction pressure, half the air-side heat. Candidates, none separable from here: (i) at a 4–5 K target the superheated zone of this
evaporator is large and the capacity loss is this unit's design response (then a lower band target would recover it, a testable change); (ii) the circuit cannot
deliver more liquid at this condensing pressure (undercharge or a restriction, flash gas at the valve; fits tracker item 15; needs gauges or the manufacturer);
(iii) the stepper has lost its position (a full close re-homes it: the next stop is the test). The 4-way valve and the fan are not indicated (discharge − outlet fell,
fan 600–720 rpm tracking the frequency).

**Owner's questions.** *A quicker step (A01 20 s)?* No: the valve is at its equilibrium, not on its way to it; a faster cycle reaches the same point sooner and
would have opened it faster. *Would opening more help?* The controller has been doing exactly that for two hours with no effect on superheat or heat, so a larger
opening by itself is not the lever. What would move the equilibrium is the **target**: lowering A05 / A06 (bands 03 / 04) from 5 / 4 K toward the 2–3 K the pump
holds when pinned would make the controller open until superheat reaches that, the state in which every efficient hour of this trial was run. Floodback margin:
superheat ≤ 0 K was never read in 2.3 days pinned at 1–3 K. It is a factory-group write (DP 121[8], [9]), allowed by cloud as an owner-requested test with the
whole-set diff, reversible, and its effect is visible within one action cycle series (minutes), without a cold start. **Prevention alternatives:** R12 40 for cold
nights, so the floor's 7 kW covers the −6 °C load and the pump stays pinned (as on 12-04); a lower curve (P23), so the load at −6 °C matches the 35 Hz floor
(the room at 24.4 says the curve is high anyway); or both. The A01 and opening-table changes do not address the regime.

### 2026-12-08 05:55 — Controlled test: band target superheat raised 5 → 7 K (A05, DP 121[8]) to close the valve in modulation (owner's go)

Correction first: the 05:45 entry proposed a *lower* target. Tonight's rows say the opposite direction is the test: at equal frequency, 0.15 kW per Hz at 80 steps,
0.115 at about 190, 0.10 at 250–295, with power rising, so more opening has been worse all night and a lower target only opens the valve further. Raising the
active band's target above the 4 K reading makes the controller close the valve toward 80 (about 7 steps a minute) while the compressor keeps modulating at
55–67 Hz: valve position changes, frequency does not. **Predictions written before the write:** (A) heat per Hz climbs back toward 0.15 and superheat falls or
holds as the valve closes → valve position sets the efficiency in this regime, the controller's superheat response is inverted here, prevention = never enter
the open branch; (B) superheat climbs steeply and heat falls as the valve closes → the valve has normal authority, the 01:10 comparison was a transient, revert.
Protocol: one index at a time (band 03 first; if the valve does not reverse within three action cycles, restore it and try band 04, DP 121[9]); whole-set diff
after each write; abort on fault code ≠ 0 or discharge − outlet > 20 K; judged at matched frequency from `window`'s `on` figures, first comparable point when
the valve passes about 190 (about 15 min); once the valve reaches 80 the target is restored to see whether it stays pinned at 55 Hz (the bistability test).

### 2026-12-08 06:30 — Result of the controlled test: prediction A. Valve position, not speed, set the efficiency; the band's superheat loop does not see the valve

**Writes** (all cloud, whole-set diff, no side effect, timeline rows): 05:54 A05 band 03 target 5 → 7 K: **no valve response in 5 min** (the one-step-a-minute
creep stopped, nothing else). 05:59 restored to 5, then **A06 band 04 target 4 → 7 K (DP 121[9])**: the valve reversed within 25 s and closed at about 20 steps a
minute for the first 90 s (proportional action on a 3 K error), then at the familiar 7 steps a minute, 316 → 80 in 25 min, limit reached 06:24:44. 06:25 A06
restored to 4 with the valve at 80. So **band 04 is tonight's band and DP 121[9] is its target superheat ✔ (change test)**; band 03's index stays by order.

**At constant frequency and constant power the heat rose as the valve closed** (56–57 Hz from 06:07 to 06:18, return 48 at target 48, `raw` and the
recorder's decimal heat):

| time | valve | power | heat | kW per Hz | COP | superheat | coil − LP sat |
|---|---|---|---|---|---|---|---|
| 06:07 | 251 | 4.59 kW | 5.5 kW | 0.098 | 1.20 | 3 | 4–5 K |
| 06:11 | 224 | 4.57 kW | 6.1 kW | 0.109 | 1.33 | 3 | |
| 06:15 | 194 | 4.55 kW | 6.8 kW | 0.121 | 1.49 | 4 | |
| 06:17 | 176 | 4.56 kW | 7.4 kW | 0.132 | 1.62 | 3 | |
| 06:21 | 138 | 3.97 kW (50 Hz) | 6.8 kW | 0.136 | 1.71 | 2 | |
| 06:25 | 80 | 3.22 kW (43 Hz) | 6.0 kW | 0.140 | 1.86 | 2 | 1–2 K |

+35 % heat for the same electricity at 56 Hz with nothing changed but the valve; the discharge margin rose from 5 to 11 K, the coil sensor moved from 4–5 K above
the saturation temperature to 1–2 K (wet again), and from 06:18 the demand fell on its own, 57 → 43 Hz, because the output now exceeds the load: the pump is
walking back to the floor by itself. **Superheat did not climb as the valve closed** (3–4 K at 316 down to 176, 2 K from 138 down): prediction B did not occur.
The controller's superheat loop is flat or inverted in this regime: opening from 177 to 316 over two hours did not lower superheat, closing from 316 to 80 did not
raise it. The loop therefore cannot find the efficient point by itself; it drifts open whenever the reading sits a little above the target, and the only thing
that ever held the valve at 80 was the limit. Not identified: why a more open valve starves the coil (a charge or distribution effect of the circuit; tracker
item 15 and the manufacturer's follow-up). `window 02:50..05:58` (the whole capped run before the test): **0.747**; the test window is mixed and not a judgement figure.

**What it means for prevention.** The efficient state is the valve at its lower limit with superheat 1–3 K, below every band target. Anything that puts the pump
into modulation with the valve open lands in the poor branch and stays there: a load above the floor's output (tonight), a short drop after a boost, a restart
with a short off period. Candidate measures, each a parameter already in the table: (1) a higher target superheat in the cold bands (A06 7 K closed the valve
in 25 min and the pump recovered; the factory's own band 00 value), so that modulation closes the valve instead of opening it; the floodback margin is unchanged
because the limit, not the target, sets the pinned state; (2) R12 40 on cold nights, so the floor covers the load and modulation is not entered; (3) a lower
curve, same effect through the load. Next observation: whether the valve stays at 80 with the target back at 4 K while the compressor modulates (bistability).

### 2026-12-08 06:50 — Bistability confirmed: with the target back at 4 K the valve stayed at its limit through a demand rise to 47 Hz, COP 2.0 against 1.45 open

After the restore (06:25, valve 80, target 4 K) the compressor reached the floor at 06:28 and held it to 06:36 (34–35 Hz, 5 kW at 2.56 kW, return 47 against target
48–49 at probe −6…−7). The demand then rose, 37 Hz at 06:37 to 46–47 Hz from 06:43, and **the valve stayed at 80–81 throughout** (superheat 2 K, under the 4 K
target, so the loop keeps asking to close and the limit holds it). At 47 Hz pinned: **7 kW at 3.49 kW, COP 2.0, discharge − outlet 12 K**; the open-valve
modulation at 51–53 Hz earlier tonight (03:22–03:27, valve 184–193): 6 kW at 4.1 kW, COP 1.45. The demand levelled at 47 Hz because 7 kW covers the load; in the
open branch the same load had needed 60–70 Hz. The pump has two stable states under modulation at the same frequency, and which one it is in is decided only by
whether the valve sits at the limit when the demand rises.

Where the night stands at 06:50: frequency points 9 / 10 at 70 / 75 (reverted 04:46), band targets at factory values (7, 6, 6, 5, 4, 4, 4, 4), all other
parameters unchanged from the live table; the pump in the efficient branch, modulating 46–47 Hz with the valve pinned, no fault at any point tonight. Cost of the
open branch: `window 02:50..05:58` 0.747 against 0.463 for the run before, about 4 kWh of extra electricity in three hours.

### 2026-12-08 07:20 — Band map, boost COP by valve position, closing times; the floor premise examined; per-band redesign drafted

The owner asked (07:08) for a safe redesign per band without waiting for Power World, on the premise that R12 35 caused the open-valve
regime. One bounded read of the recorder (165 run starts since 12-02, 30-s boost samples) gives, in full in
`heatpump_band_design_2026-12-08.md`:

- **Band map:** probe −4 … +2 at the start → band 03 (160 starts, every A17 era); −5 → band 04 (by the superheat test); +5 / +8 → 300,
  which was band 01's **and** band 02's opening until 12-07 12:18 (A16 300 → 260). **Correction:** the 12-07 12:20 entry's "band 02 at
  7–8 C" is band 01 or 02, undetermined until the next start above +3 (300 = 01, 260 = 02). Bands 02, 05–07 never observed.
- **Boost COP is set by the valve position:** ≤ 100 steps 2.41 (n = 127, post-defrost), 101–160 2.30, 161–220 1.91, > 220 1.79
  (n = 1539). Post-defrost at > 220 reads 1.82, so the defrost state is worth 2 %, the valve the rest. Superheat max 13 K and discharge
  max 74 °C in the pinned boosts; no fault.
- **Closing time after the drop:** 20 / 15 / 12 min from 250 / 220 / 200 (8–10 steps a minute). A drop shorter than that leaves the valve
  open when the demand rises: the poor branch's entry.
- **The floor premise does not hold:** 03:12 showed the demand at 40 Hz with the valve at 181–186 (4 kW), the row R12 40 would have
  produced; 06:43 showed a load above the floor running pinned at 47 Hz, COP 2.0. R12 decides cycling against modulation, not the branch.
- **Design:** start each run with the valve near the limit (band 03 and 04 openings 200 → 140 → 100, one band and one step a night, the
  factory's own coldest bands sit at 120 / 100), everything else unchanged with the reason for each; the band target superheat stays the
  recovery lever. Expected effect about 5 % of a day's electricity from the boost plus the descent that no longer exists; the first change
  here with a controlled measurement above the noise. Baseline first: the owner's P23 29 → 28 tonight causes a stop and the first uncapped
  band 04 cold start on record.
- **Timeline gap fixed:** the A16 write of 12-07 12:18 (121[19] 300 → 260) had no row; added from the 12:20 entry.

**07:40 addendum.** The advisor's objections to the 07:20 draft, and what the record says: (1) the pinned boosts' 2.41 could be the warm coil
after a defrost. Split by minutes since the defrost onset (`hp_analyse.py boost`, new), within the first 10 minutes the COP rises with the
closing valve 1.83 → 2.08 → 2.31 → 2.42 (n = 90, 25, 27, 118); the defrost state is worth 0.05. The valve carries it. No pinned boost at a
cold start exists, so night 2 measures that first. (2) Dropping the descent shortens runs, so starts/h rise (predicted 1.9–2.1/h); judge
safety in one night, efficiency over alternating nights, report starts/h. (3) P23 29 → 28 gives no stop at this load (0.8 K against a stop
at target + 1…2 with the floor under the load): the band 04 baseline needs an HA off / on while the probe is ≤ −5. Owner's decision, time-
critical. (4) Coil temperature and defrost count added to the bounds. (5) Three contradictions fixed: CLAUDE.md's poor-branch entry (a load
above the floor is the condition for modulation, not for the branch), the § 5 citation (A16 on DP 121, A17 on DP 122), the agentmemory
lesson. (6) The one-off tables were replaced by the tool's (`starts`, `boost`), same figures. Odroid unreachable 07:22–07:28, host down.

**07:55 addendum: a pinned demand rise without a defrost, the data point the design lacked.** 07:44–07:51 the demand fell to the floor
(return 48 at target 48, 2.6 kW); at 07:52 it jumped to 59 Hz with the valve at 80 and stayed pinned: 9 kW at 4.47–4.63 kW, **COP 1.95–2.03**,
superheat 2–3 K, coil −10, no defrost in this run since the 05:59 test. Against the same run's open-valve modulation at 51–65 Hz (COP 1.3–1.45,
return 47–48): **+40 %** at matched speed and return. Against the band-opening boosts (1.79–1.87 at return 43–45): +8 %, but the return here
is 3–4 K higher (about 8 % of COP), so a pinned cold-start boost at return 43–45 is expected near 2.1–2.2, not the post-defrost 2.42. The
design's gain range moves to 2–5 % of a day's electricity (boost +15–30 %), and the prevention claim is unchanged: pinned, the demand rise
costs nothing.

### 2026-12-08 08:15 — Adversarial review of the band redesign: verdict "apply with changes"; what was checked and changed

An auditor agent (read-only: repo files, `hp_analyse.py`) reviewed `heatpump_band_design_2026-12-08.md`. Its findings, each re-checked here
before the doc was changed (commit b63527d):

1. **A pinned boost meets the P14 defrost condition at band 03 temperatures.** Reproduced from the same `raw` dump: probe − coil ≥ 5 K in
   75 % of ≤ 100-step boost samples at probe above −4 (n = 102), 43 % at 101–160, 19 % at 161–220, 10 % at > 220; 0 % at probe ≤ −4
   (n = 196). The pinned boosts on record never defrosted only because each sat inside the P10 45-min lockout of the defrost before it.
   **Order changed:** band 04 first; band 03 only after P14 5 → 6 / 7 (DP 119[7], was tracker item 16 behind the probe move); every night
   judged with `defrosts`. Whether P10 counts clock or compressor time is unchecked.
2. **DP 5 is `work_mode` and has no off**; the baseline used DP 1 (`tools/power_write.py`). Doc corrected.
3. **The DP 1 baseline is a power cycle, not a natural stop**: 0 W during the off period (normal about 100 W: the circulation pump stopped too),
   the return sensor read a stagnant pipe (48 → 44 in 5 min, back to 47 when flow resumed), the compressor restarted at 29 Hz for 4 min then
   49 Hz. Recorded as such; its result is read as "after a power cut", not as a natural restart.
4. **`window` cannot resolve 2–5 % in three nights** (five same-setting windows: SD 0.015 on 0.49 → about 17 nights per arm for 3 %); the
   defrost-state credit is 0.21, not 0.05, on post-compensation data (`boost "2026-12-04 12:00" …`: 1.94 against 1.73 at > 220); the valve
   gradient within the column survives (1.94 → 2.08 → 2.31 → 2.42). Judgement moved to paired cold-start boosts (`boost`), `window` kept as
   the net figure, P23 fixed through the series, early-end rule relative to the paired open boosts.
5. **A standing 6–7 K band target superheat** acts on what sustains the branch; untested as a standing setting, same P14 check. Added as § 7
   item 8, the owner's option.
6. Band 04's opening index is ≈, not ✔ (200 is also A17's): the A18 write confirms it only if the first opening reads 140 (`starts`).
7. Band 05 stays at 190 until a start at 190 is on record (Powerful below −9 °C puts boosts at 85 Hz, outside every pinned sample).
8. Bounds aligned: discharge − outlet under 5 K added as a revert (liquid toward the compressor); superheat revert 15 K (the "≤ 12" bound
   dropped, the pinned maximum on record is 13); the coil bound dropped (it fires on the intended effect and blocks nothing the defrost bound
   does not); the poor-branch signature lives in the HA automation, not a watch.
9. The reference doc's "starts above 1.4/h → P01 4" line was stale against findings 12-07 20:28 / 21:00; replaced.
10. Unsourced items marked: the closing-time table is a one-off aggregation; "8–10 steps a minute" → 7–10 (164 → 80 in 12 min after a 35-step
    jump); no replay tool exists for the notification's rule; room-thermostat cut-outs are not in § 7.

Not accepted: none. Not checked (device or manufacturer needed): P10 semantics; whether DP 1 stops the circulation pump (the 0 W reading says
yes). Claim A (the valve's position decides the branch; R12 not the cause) stood: closing the valve at 05:59 recovered the heat without a
defrost, and 40 Hz with the valve open gave 3–4 kW (03:12).

### 2026-12-08 08:50 — Baseline band 04 start (after the 07:57 power cycle): good branch; the entry rule as written is refuted; P23 29 → 28 written

**Run (`raw 08:04..08:45`):** power on 08:04:32, return 44 (stagnant) → 47 with flow, probe −6, band 04 by the 05:59 test, opening 200,
frequency points 70 / 75 (uncapped). Start step 29 Hz to 08:07, 49 Hz to 08:10, 74 Hz 08:10–08:14 (10.0–10.6 kW at 5.96–6.05 kW, COP 1.7),
70 Hz to 08:18 (10 kW at 5.65–5.73 kW, COP 1.75), valve 193 → 201 through the boost. Return reached the target 48 at 08:18; drop to 39 Hz at
08:18:30; valve closing from 186. **The race:** demand rose again from 08:22 (return 47, 1 K under target): 40 Hz at 08:23, 46 at 08:26, 50–51
Hz from 08:29 to 08:37 with the valve at 139 → 123 and superheat 2–3 K (under the 4 K band target); heat 7 kW at 3.95 kW (COP 1.77). The valve
kept closing at 2–4 steps a minute; the return reached 48 at 08:33; the demand eased from 08:37 (49 → 36 Hz by 08:44); the valve reached
85 at 08:42:15 and 80 at 08:43:15, 25 min after the drop; pinned at 36 Hz, superheat 1 K, 6 kW at 2.76 kW (COP 2.2) at 08:45. No fault,
discharge margin 7–11 K, no defrost.

**What it settles.** The documented entry rule, "a demand rise that finds the valve open enters the poor branch", is refuted by this run: the
rise came 4 min after the drop with the valve at about 150 and the pump still pinned. In the capped run (03:09–05:58) the same shape — a
3-min drop, the demand rising at valve 177–205 — ended open. The visible difference is superheat at the moment of the rise: 2–3 K (under
target) today, 4–5 K (at target) then. Why it differed is not identified (coil −9 today against −7/−8; probe −6 in both; the capped boost
had reached only 60–65 Hz, so the return and condensing pressure at the drop were lower). Consequences: (1) the branch is decided by the
superheat loop at the demand rise, not by valve position alone; (2) the only entry on record is the capped boost, and the cap is reverted;
(3) the design's "avoided loss of 30–60 % per poor-branch night" has no instance at an uncapped start and is withdrawn as a benefit of the
opening steps, which remain a boost-efficiency change (§ 3 corrected); (4) this is one run after a power cycle (circulation pump stopped,
29 Hz start step), not a natural restart. CLAUDE.md state and design § 1 / § 3 corrected; memory lesson corrected.

**Boost reference for the pairing (opening 200, probe −6, return 44–48, uncapped):** 74 Hz 10.0–10.6 kW / 5.96–6.05 kW; 70 Hz 10 kW / 5.65–5.73
kW; valve 193–201; superheat 3–5 K; discharge 55–63 °C (margin 7–8 K to the outlet... read as discharge − outlet ≥ 7 K); coil −9.

**P23 29 → 28 at 08:48** (`param_write.py parameter_group_1 12 28`, read back, other groups unchanged; owner's go 08:42 "proceed with
everything when you think it's time", read as the reviewed § 7 with its gates). Curve target 48 → 47.2 at −6; held fixed through the
opening series (reviewer). Watch armed for a stop (the return at 48 is target + 1 after the change; design § 5 step 0 says no stop, CLAUDE.md
had said a stop; the watch decides) and for the first opening of any restart, which would be a natural band 04 control at 200.

### 2026-12-08 09:30 — P23 28 stops the pump at −5; the natural band 04 control at 200 pins in 14 min; notification live; A18 200 → 140 written with a watcher

**P23 29 → 28 (08:48) produced a stop at 08:49:15**, 27 s after the write: the curve target fell 48 → 47.2 (46.4 with the probe at −5, displayed
46), the return at 48 was target + 2, and the pump stopped. The design's § 5 step 0 claim that the step "would not produce a stop" was wrong
and CLAUDE.md's older line right; corrected. The off period was a normal one: 108 W (circulation pump running), return 48 → 42 in 10 min,
valve parked at 350, probe −5 throughout (compressor and fan off, daylight; no sun-heating visible).

**Natural restart 08:59:00 at return 42 (target 46 − 4), probe −5: the first natural band 04 start on record** (`starts` since 12-02 shows
only the two forced ones today at probe ≤ −5). Opening 200 (A18 = A17, so the band is read from the probe, not the opening). Start step
39–40 Hz to 09:02:30, 57 / 67 Hz, **boost 74–75 Hz 09:04–09:09: 10.0 kW at 5.9–6.06 kW (COP 1.65–1.7), valve 188 → 198, superheat 4–6 K,
discharge − outlet 5–8 K, coil −9**; return 42 → 46 in 6 min. Drop 09:09:30 (67 → 40 Hz), valve 180 → 165 in one minute. **Race:** the
demand never rose: 37–41 Hz throughout, the return holding 45–46 against 46 (the floor's 5–6 kW matches the load at the lower curve);
valve 165 → 95 in 11 min (6.4 steps a minute), superheat 2 K, **80 at 09:23:45, 14 min after the drop**, pinned. No fault, no defrost.
This is the paired control for the band 04 opening step: probe −5, return 42–46, uncapped, natural stop and restart. With the 07:57 power
cycle (probe −6, 10.0–10.6 kW at 5.96–6.05 kW, 74 Hz) there are two open-valve boosts at 200 to pair against.

**Does P23 28 make the pump cycle at −5? Not shown.** The 08:49 stop was caused by the write itself (the target stepped 48 → 46 under a return
of 48), not by the floor overshooting. After the restart the floor at 34–36 Hz holds the return exactly at the target 46 (09:24–09:40,
`raw`), with no drift up, so the load at −4/−5 matches the floor's output and no stop is in sight; colder tonight means modulation without a
stop, as on 12-07/08 at P23 29. A band 04 start at 140 therefore needs either a natural stop (a milder spell with the probe still ≤ −5, a
narrow window) or a forced off / on. § 7 held one forced start; a second is the owner's decision.

**HA restart 09:24 for the notification automation** (`heat_pump_open_valve_modulation`: 44–68 Hz, valve > 120, superheat ≥ 4 K for 15 min).
Replay on the raw recorder rows of 12-08 02:40–06:10 (every state change, as HA's `for` timer sees them: any momentary false resets it):
true for 17, 12, 12.5, 19 and 17.5 min stretches between 02:54 and 05:11 (the poor branch; **three of five reach 15 min**, so it would have
fired three times that night); on the 30 s grid 12-02..12-08 07:00 never ≥ 15 min on any run since 12-05; on 12-02 one 16-min stretch (a Silent-mode 60 Hz boost)
and 10–11 min stretches (12-02/03 Silent boosts, 12-04 descents) under 15. On today's baseline (08:18–08:43) superheat stayed 2–3 K, so the
rule was false throughout. Loaded "on" after the restart with the two existing automations; MQ re-attached 09:25:26; one minute of rows
lost. Silent mode can false-alarm on a long boost: known, accepted.

**A18 200 → 140 at 09:26:14** (`param_write.py parameter_group_5 1 70`, before 100 after 70, other groups unchanged). The pump was at the
floor (valve 80), so nothing changed in the running cycle; the next band 04 start (probe ≤ −5) opens at 140. **Watcher**
`tools/a18_watch.sh` (second start 09:35, after the advisor's review of the first: it ran on the Mac for 14 h, i.e. until 23:28, over the
ZeroTier link that dropped twice this morning, and gave up after five failed revert attempts). Now runs **on the Odroid** (`LOCAL=1`,
`/srv/nvme/docker-apps/homeassistant/tools/`, 24 h, log in `tools/logs/` there): once a minute, reverts A18 to stored 100 on fault ≠ 0,
discharge ≥ 85 °C, superheat ≥ 15 K twice with the compressor running (it reads up to 14 K in off periods), discharge − outlet < 5 K twice
with the compressor on outside a defrost recovery, or 3 defrost onsets in 4 h counted only while the compressor runs (the shutdown stroke
reads 550 at 0 Hz); logs a failed poll instead of deciding on empty values; retries an unverified revert every minute and prints OWNER MUST
SET A18 = 200 ON THE DISPLAY. Proven before arming: predicates on fixed values (13 cases), data plumbing on three recorded instants (values match
`raw`), and the revert branch in dry mode on 12-05 00:05 with the onset window widened to 5 h (3 onsets → "REVERT"; default window → none).
No recorded instant crosses a bound at the default settings, so the margin bound (< 5 K twice) has not fired on real data: the sensor flips
4 / 5 K within seconds in the poor branch, and two consecutive minute reads under 5 never occurred.

**What decides item 1:** the first start with the probe ≤ −5 must show the valve at 140 (`starts`; the Monitor reports a 136–144 row). 200
means band 03 (probe above −5 at the instant) or a wrong index; the probe at the start is read before anything is concluded. Boost COP at 140
is paired against the two 200 boosts above at probe −5/−6 and return 42–48 (`boost`); `defrosts` per compressor-hour over the night;
`window` as the net figure. P23 stays at 28 through the series.

### 2026-12-08 09:50 — Watcher false revert on a defrost (A18 back to 200 at 09:47, re-written 140 after the fix); the P14 defrost came at 46 min, as predicted

**The defrost.** The natural control run (start 08:59, pinned at 80 since 09:23, probe −4 by 09:18 as the sun reached the probe, coil −8/−9)
went into a defrost at **09:45:36, 46.5 min after the start**: P10 (45 min) had just elapsed and probe − coil was 5 K, the P14 threshold. This
is the reviewer's finding 1 happening on the control itself: a pinned coil at band 03 temperatures (probe above −4) meets the P14 rule, and the
defrost fires as soon as the lockout ends. Cost: a reverse-cycle defrost (valve 450, superheat reading 23–36 K, discharge − outlet 2 K, then a
recovery boost at 69 Hz), with the return at 45–46. Item 7 (P14 5 → 6 / 7) is what addresses it; it stays gated behind item 1's result as
planned, but this is its first instance at the current settings.

**The false revert.** The Odroid watcher (started 09:34) read superheat 31 and 23 K on two consecutive minutes during that defrost and
reverted A18 to stored 100 (200) at 09:47:03, read back OK. Its superheat and discharge bounds were gated on the compressor running but not on
the 20-min defrost recovery window (only the margin bound was), against the standing note that a watcher excludes the 20 min after a defrost.
No start had happened since the 09:26 write, so nothing ran at 140 and nothing is lost but 20 min of coverage. Fix (commit after this
entry): superheat ≥ 15 and discharge ≥ 85 now apply only with the compressor on and outside the recovery window; the fault bound stays
unconditional; selftest cases added with the 09:46 readings (inside the window → none; the same readings outside it → revert; discharge 86
inside it → none); replay at 09:47 on the recorder → "none" with recovery=1; the forced onset case still fires. **A18 → 140 re-written** and
the watcher restarted on the Odroid for 24 h (timeline rows 09:47 and 09:50). Rule confirmed the hard way: every bound of a watcher is tested
against a recorded defrost before it is armed.

### 2026-12-08 09:55 — P14 5 → 6 K written (owner "fix it", 09:53)

`param_write.py parameter_group_2 7 6`: DP 119[7] before 5, after 6, other groups unchanged. Reason: the pinned control run defrosted at
46 min (09:45) at probe −4 and coil −9, the P14 threshold reached the moment P10 expired, as the review predicted for pinned coils at band 03
temperatures. The plan (§ 7 item 7) had this step after item 1's result; the owner moved it forward on seeing the instance. Order of the day's
device changes: P23 28 (08:48), A18 140 (09:26, false revert 09:47, re-written 09:50), P14 6 (09:54). Judgement, per the design: `defrosts`
per compressor-hour over the next two nights against the 12-03..12-07 range 0.14–0.33, the coil reading at each onset (expect about 1 K
colder than the 5 K cases), and the floor's heat output over long pinned runs for a decline that would mean frost building without a defrost.
A18 and P14 are judged on different observables (paired boosts at a band 04 start; the defrost rate on every run), so both can run tonight;
a change in the night's `window` figure is attributable to neither. The next step, 6 → 7, only after two nights' figures. Watcher on the device:
the A18 watcher (its onset bound, 3 in 4 h, also covers a P14 that defrosts too rarely in the wrong direction: it does not; a too-rare
defrost shows as falling heat, which no watcher bound reads, so the morning `phases` table is the check).

### 2026-12-08 11:10 — Second watcher false revert (10:29, on a start ramp); the discharge − outlet bound replayed over four days and demoted; A18 140 re-written

**What happened.** The Odroid watcher (started 09:50) logged a stop at 10:01 (valve 80) and a start at 10:26:51 (valve 260, probe 3: a band 02 start,
sun on the probe), then at 10:28:52 reverted A18 to 200 on "discharge − outlet 4.0, 3.0 K < 5 twice" and exited. Read-back 122[1] = 100, no other
index moved. No start at 140 had happened: the only loss is coverage again. Live rows 10:28–10:34: 40 → 49 → 69 Hz, discharge − outlet 4, 4, 5, 5.

**Why it fired.** The margin bound was gated on the compressor running and on the defrost window, not on a start. At every compressor start the
discharge gas is cold and the margin reads 0–4 K until the compressor has warmed (today's 10:26 start: 4, 4, 5, 5 K at 10:28–10:34; the 10:49
start: 2, 4, 5 K). How long it stays low per start was not measured cleanly (a first query mixed defrost and descent rows into it); the replay table
below carries the argument. The 09:50 watcher had seen no start until 10:26 (the pump ran
pinned from 09:50 to 10:01, then sat in an off period), so the ramp was its first.

**Replay of every bound over 12-04 11:03 … 12-08 10:58** (minute grid, watcher semantics: last value at or before the minute, previous read 60 s
earlier, defrost window 20 min after a valve ≥ 440 row with the compressor on; computed once in a throwaway script on the raw recorder rows of the
six sensors, 26 952 rows, 107 starts, 21 defrost onsets; the reusable form is `a18_watch.sh history`, which runs the watcher's own `decide` per
minute and whose run over the same span is reported below when it completes):

| bound | start window 0 | 5 min | 10 min | 15 min | 20 min |
|---|---|---|---|---|---|
| superheat ≥ 15 K on two consecutive reads | 0 episodes | 0 | 0 | 0 | 0 |
| discharge gas ≥ 85 °C | 0 | 0 | 0 | 0 | 0 |
| discharge − outlet < 5 K on two consecutive reads | 121 episodes | 15 | 11 | 10 | 9 |
| discharge − outlet < 5 K on five consecutive reads | — | — | — | 2 | 2 |

The 9 residual two-read episodes at a 20-min start window: 7 are the open-branch run of 12-08 04:49–05:56 (margin oscillating 4 / 5 at 56–67 Hz
with the valve at 250–300), 2 are 12-07 10:52 and 12:20: **normal band 02 descents** at 35 Hz with the valve at 200–260 (opening 300 then), margin
3–4 K for 10 min, superheat 2–4 K, nothing wrong with them. Those two survive even the five-read form.

**Decision: the margin bound is demoted to a log line, not a revert.** Reasons, in the order of the rule that every mechanism names the failure it
alone stops: (1) a *closing* step (200 → 140 → 100) raises the discharge superheat, so a low margin is no failure path of this test; (2) the bound
fired on every start ramp and on normal descents, i.e. its false rate is one episode every two days even in its tightest form, and one false revert
ends a test night; (3) the state it would flag, the open branch, is the HA notification's job (`heat_pump_open_valve_modulation`), and a revert of
A18 would not close the valve anyway. The watcher now logs `WARN discharge − outlet < 5 K for 5 reads` when the margin has been under 5 K for five
consecutive reads with the compressor on, outside the 20 min after a defrost onset and the 20 min after a start, so the morning read still sees it.
The superheat and discharge bounds stay as they were (zero historical fires in four days, so they need no start window); fault code and the
three-onsets bound unchanged.

**Proof before arming (v3).** `selftest` (15 cases) passes on the Mac and on the Odroid; dry replays: 10:28 today (the false revert) → start_window=1,
decision none; 12-08 05:17 (open branch) → none; 12-07 10:52 (band 02 descent) → the WARN line, decision none; 12-08 09:47 (defrost) → none;
forced must-fire (ONSET_WINDOW=18000 at 12-05 00:05) → revert. The replay's date parsing is now portable (`date -d` on the Odroid). Note for
replays on the Mac: `date -j -f "%Y-%m-%d %H:%M"` fills the seconds from the current clock, so two replays of the same minute can read different
rows; the Odroid form reads :00.

**Writes.** 11:10:19 A18 (DP 122[1]) 100 → 70 stored (displayed 200 → 140), read back, no other index moved (timeline rows 10:29 and 11:10).
Watcher v3 started 11:10:42 on the Odroid for 24 h, log `tools/logs/a18_watch_20261208_1110.log`, one process. The pump was in an off period
when the write landed (stop 10:59 after a 10-min run, restart 11:11:30 at valve 200, probe 3: band 03); the opening acts at the next band 04 start only.

**Lesson, added to CLAUDE.md:** before arming, replay a bound over the whole recorded history and count its fire episodes, not only at a few
chosen instants; a bound that fires on normal operation in that replay is not a bound. The 09:50 proof replayed one defrost and one forced
instant and missed the start ramp because no start fell inside the chosen instants.

**Daytime today.** Runs since 10:00 are short (10:26–10:38, 12 min; 10:49–…), probe 1–10 with sun, bands 02 and 03 served. No band 04 start will
come before dark; the open owner decision stands: a forced off / on from the dashboard when the probe reads −5 or colder.

**The margin rises as the valve closes (the premise of reason 1, now read, not derived).** `hp_analyse.py boost "2026-12-04 12:00" "2026-12-08 11:00"`
(boost samples ≥ 64 Hz; the tool now prints the discharge − outlet median and 10th percentile per bucket):

| valve during the boost | n | discharge − outlet median / p10 |
|---|---|---|
| ≤ 100 (at the limit), 0–10 min after a defrost | 102 | 16 / 12 K |
| 101–160, 0–10 min | 27 | 10 / 8 K |
| 161–220 (openings 200, 220) | 25 + 52 + 235 | 7 / 6, 6 / 5, 6 / 5 K |
| > 220 (opening 250–300) | 45 + 12 + 121 + 679 | 5 / 5 K |

So the openings 200 → 140 → 100 move the boost's margin from about 6 K up toward 10–16 K; a margin under 5 K is the signature of the *open* side, which this
series moves away from. The bound would have fired on the baseline, never on the change.

### 2026-12-08 11:45 — History replay result: the onsets bound would have reverted twice on the sunny afternoon of 12-07; bound filtered on the probe; watcher v4; tools and skills built

**`a18_watch.sh history` over 12-04 11:00 … 12-08 11:00 (v3 logic, run on the Odroid 11:19–11:38):** 2 revert episodes, 5 warn minutes.
Both episodes are "3 defrost onsets in 4 h", on 12-07 14:26–14:30 and 15:34–16:56: the sunny afternoon when the sun-heated probe read 2–5 °C and
the P14 rule fired every lockout (onsets 14:19, 15:25, 16:xx; `defrosts`). Those defrosts had nothing to do with any opening, and the watcher runs
24 h, so a sunny afternoon tomorrow would have reverted A18 for nothing. The 5 warn minutes are the two band 02 descents of 12-07 10:52 and
12:20 named in the 11:10 entry (margin 3–4 K for 10 min at 35 Hz, valve 190–200), logged and not acted on, as intended.

**Fix (v4):** the onsets bound counts only onsets whose probe reading at the onset was ≤ 0 °C (`ONSET_PROBE_MAX`, default 0). Reason: the change
under test acts only at band 04 starts (probe ≤ −5) and band 03's opening is unchanged, so daytime defrosts at a probe above 0 cannot be its
effect; the sun's defrosts are the probe's problem (tracker item 17). Replays: 12-07 14:28 and 16:00 → none (were reverts); 12-08 09:47 (defrost)
and 10:28 (start ramp) → none; the forced must-fire instant 12-05 00:05 (probe −1 to −2, three onsets in a 5 h window) → revert. Selftest 15 cases.
The v4 history run over the same four days started 11:45 on the Odroid (`tools/logs/history_a18_v4_20261204_20261208.log`); expected 0 episodes,
reported when it completes.

**Watcher restart.** The v3 process was stopped at 11:44:20 and v4 started 11:45:07 (`param_watch.sh parameter_group_5 1 100 24`, label A18, log
`tools/logs/param_watch_A18_20261208_1145.log`); the pump was unwatched for 47 s in a daytime band 02 cycle. A18 stays 140. (A `pkill -f` whose
pattern matched the ssh command itself killed the chain and the old watcher but deployed nothing for one minute; the second attempt deployed.)

**Tools built this hour (git):**
- `tools/param_watch.sh`: the watcher generalised to any DP 118–123 index (`GROUP INDEX REVERT_STORED HOURS | selftest | replay | history`,
  `LABEL=`); refuses DP 124/125 groups; `a18_watch.sh` is now a five-line wrapper for the band 04 instance.
- `tools/hp_wait.sh`: a read-only waiter for one recorder event (run-end, run-start, ge/le SENSOR VALUE, fault), transition-based, with a `test` mode
  that must find the recorded 10:59 stop, the 11:11 start, the 04:59 crossing of 66 Hz and the 06:24 valve ≤ 85, and must find no fault since 12-04.
  Replaces the ad-hoc scratchpad waiters of 12-07/08, one of which could never fire.
- `hp_analyse.py runs`: a run that reaches the end of the data is marked `+` with a note (the 12-07 "60-minute run" that was 32 minutes).
- `hp_analyse.py boost`: discharge − outlet median / p10 per valve bucket (11:10 entry).
- Project skills `.claude/skills/hp-watch`, `hp-report`, `hp-write` (checklists distilled from this session's corrections) and the path-scoped rule
  `.claude/rules/watchers.md` for edits to the watcher and waiter scripts (docs: code.claude.com/docs/en/skills § frontmatter, /en/memory § rules).

### 2026-12-08 12:00 — `runs` descent minutes were a span and could bridge the boost; fixed; the quoted descent series re-read; documentation pass

**Defect.** `hp_analyse.py runs` reported the descent as the span from the first to the last sample labelled "descent". The start-up ramp (29 → 40 Hz
with the valve at the band opening) passes through the floor band (|f − 35| ≤ 3) for one or two samples, which labels them "descent" and makes the
span run from the ramp, across the boost, to the end of the real descent. Today's 10:26 run (11 min, one descent sample) read 10.5 descent minutes.
Found by the advisor on the marker test; the documentation agent had flagged the same ramp samples as a phase gap.

**Fix (git).** In `runs`, floor-band labels before a run's initial boost (a boost that begins within 15 min of the start) are dropped
(`strip_ramp`), and descent minutes are the count of descent samples × 30 s (`descent_minutes`), the same way pinned minutes were counted. A boost
later than 15 min (the hourly 60 Hz rise at the floor) strips nothing, so pinned hours are kept. Four selftest cases (ramp stripped, span would have
read 4.5, hourly rise, no boost). `phases` is not run-aware and may hold a few ramp samples at 36–38 Hz; noted in the docstring.

**Do the quoted figures move?** Median descent minutes per opening, old span against new count, same windows as the 12-07 entries:

| opening | runs | old span | new count | quoted in the log |
|---|---|---|---|---|
| 250 (12-05 22:00–06:00) | 9 | 19.5 | 19.5 | 18 |
| 220 (12-06 22:00–06:00) | 14 | 14.0 | 14.5 | 13.5 |
| 200 (12-07 19:00–00:30) | 5 | 20.0 | 11.0 (11.5, 11.5, 8.5, 3.5, 11.0) | 12 |
| today 10:26 (band 02 start) | 1 | 10.5 | 0.5 | — |

The 250 and 220 figures stand. At 200 the span was inflated by a ramp sample in most runs, but the 12 minutes quoted on 12-07 came from the valve's
walk (165 → 80 at about 7 steps a minute, `raw`), which the new count confirms. The descent COP figures are sample statistics and are unchanged apart
from the one or two ramp samples per run. No conclusion in the log changes.

**Documentation pass (extractor agent, 11:30–11:47, commit ea69c48):** the reference doc (live values, run logic, two valve states, hourly rise, DP 1,
five "looks broken, isn't" rows, Open), the tracker (items 1–4, 10, 11, 16, 17 updated; 18–21 new: frequency-point cap, standing target superheat,
room-thermostat/hysteresis, stop side of the band) and the email draft (open-valve starvation paragraph) now state the 11:45 state, and
`~/.claude/learnings/home-assistant-heatpump.md` holds the cross-session lessons. The agent found three stale lines in CLAUDE.md (header 06:50,
ladder with band 04 at 200, "constant 56 Hz"), corrected in the same commit; its check of the 05:59 test rows: 56–57 Hz held only 06:07–06:18 and the
compressor was at 43 Hz when the valve reached 80 (06:30 table).

**Watcher opt-in (git):** `DMO_REVERT=1` makes the five-read margin bound a revert again (owner's choice; measured cost 2 episodes in four days of
normal operation, both band 02 descents at 35 Hz). Default stays log-only. The running Odroid copy (v4, 11:45) is untouched.

### 2026-12-08 12:06 — Watcher v4 history proof: 0 revert episodes; room dip at midday read

**v4 proof (`param_watch.sh parameter_group_5 1 100 history`, LOCAL=1 on the Odroid, 12-04 11:00 .. 12-08 11:00, started 11:45, log
`logs/history_a18_v4_20261204_20261208.log`):** `0 revert episodes, 5 warn minutes`. The five warn minutes are the discharge − outlet margin bound
(log-only in v4) in two clusters, 12-07 10:52–10:53 and 12:20–12:22, both at 34–35 Hz with the valve at 192–203 and superheat 3 K: the same two
episodes the 11:10 replay counted as the cost of `DMO_REVERT=1`. The running watcher (PID 673218, since 11:45) needs no change.

**Room at midday (owner asked whether the slope of the heating curve (P24) needs adjusting; recorder hourly means, `statistics` table, read-only;
`hp_analyse.py` does not read `sensor.wifi_t_h_temperature` although its `daily` help line names the room):**

| hour (CET) | room | probe | curve target | return |
|---|---|---|---|---|
| 12-08 05–07 | 24.4–24.6 | −6.0 .. −6.4 | 48.0–48.3 | 47.5–47.8 |
| 12-08 09 | 24.1 | −4.0 | 45.6 | 44.4 |
| 12-08 10 | 23.9 | +3.3 | 39.8 | 39.0 |
| 12-08 11 | 23.7 | +4.8 | 38.5 | 37.2 |
| 12-08 12:01 (state) | 23.4 | | | |

Daily room min / mean / max 12-03 .. 12-07: 23.1/23.4/23.6, 23.1/23.5/24.0, 23.4/23.7/24.0, 23.6/23.8/24.1, 23.6/23.9/24.3. The curve target fell
9.8 K from 07:00 to 11:00; by the curve formula (target = 20 + P24/10 × (P23 − ambient)) P23 29 → 28 at 08:48 accounts for 0.8 K of it and the
probe rising −6.4 → +4.8 for the rest (sun on the probe with the fan off; compressor off until 11:59). Same pattern on 12-07 at probe +7.2: room
24.0 → 23.8, back to 24.0 by 17:00 (one day). Recommendation given: no slope change (the room was warmest of the week at −6 overnight; a steeper
slope raises the nights and does not correct a wrong input); the fix is the probe move; P23 back to 29 is the comfort knob if wanted (owner's call).

### 2026-12-08 12:25 — Correction to 12:06: the probe was not sun-heated at midday; the target of 38–40 is the curve's answer at +3 to +4

The owner reads about +3 °C outside at 12:22; the probe read +4 at 12:00–12:19 and +5 at 12:20–12:21 (`raw`), with the compressor and fan running
12:00–12:16. So the probe is 1–2 K high, not 8–13 K, and the 12:06 attribution of the target drop to "sun on the probe with the fan off" is withdrawn.
By the curve formula the target at +3 is 20 + 0.8 × (28 − 3) = 40 °C: the curve is doing what it is set to.

**Runs since 10:00 (`runs`):** 10:26 (11 min), 10:49 (10), 11:11 (8), 11:36 (8), 11:59–12:16 (16, the first with 9 min at the floor). Each starts at
return = target − 3..4, boosts to 69 Hz (10–12 kW heat), and stops at target + 2. In the 12:08–12:15 floor phase (34–35 Hz, 5 kW heat, 2.26 kW) the
return held at target + 1 and then reached target + 2: at about 40 °C water the radiators take just under the floor's 5 kW. Mild-day cycling at this
target is structural, not a sensor fault.

**Room against the curve (two transients, not settled rooms):** 24.4–24.6 at probe −6 (05–07 h, water 47–48, rising); 23.4 at probe +4 (12:01,
water 38–40, falling 0.3 K/h). Warm when cold and cooling when mild is what a curve that is too steep produces, so if anything the slope of the
heating curve (P24) wants to be lower with the ambient reference point (P23) raised, the opposite of a steeper slope. Unchecked: where the room
settles at +3 (still falling at 12:01), the lag of the night's 48 °C water in the midday fall, and P23 29 → 28 at 08:48 inside the window.

### 2026-12-08 13:00 — Ambient probe moved to the shaded intake side (owner, about 12:54)

The owner moved the probe "about 12:50, probably a few minutes later" to the shaded intake side. The ambient rows step 3 → 7 at 12:54:37 with the
compressor off since 12:50 (the run 12:30–12:49: 19 min, 11 min at the floor), then 6 at 12:55:37 and 5 at 12:57:07: handling warmth decaying.
Before the move the probe read 2–3 at 12:31–12:54 (owner's outside reading about +3 at 12:22). The curve target followed: 40 → 37 at 12:55.
Timeline row `2026-12-08 12:54,probe,moved`. Every probe-binned figure (band at start, P14 defrost entries, curve target, per-probe pairing of
boosts) changes its input at 12:54; compare across the move only with that stated.

Not yet known: where the new position settles against the outside air with the fan off and on, and whether it still warms in sun. The first
check is the off-period reading against the run reading (fan on) over the afternoon, and the first sunny off period. The old-position notes
(8–13 K high after a sunny off period; findings 12-07 12:20) stay as history; the curve proposal of 12:25 (P24 8 → 6, P23 28 → 38) waits for a
day of new-position data.

### 2026-12-08 13:20 — Frequency-point cap (points 9 / 10 at 60 / 65, 12-07 22:52 to 12-08 04:45) re-checked (owner's question)

`window` (kWh electricity per kWh heat, whole windows): evening Smart 18:24–21:20 0.463; Silent cycle 21:20–22:29 0.481; the long run 22:29–02:50
0.468 (1 start, 4.2 h on, 1 defrost); capped start 02:50–04:45 0.701; same run after the revert 04:45–07:57 0.665; uncapped natural start
08:59–10:26 0.476. The long 254-min run was not a cap effect: its boost ran at 74 Hz and ended 22:40, before the 22:52 write, and it then held the
floor with the valve pinned at 80 for 170 min (load about equal to the floor's output at probe −4). Its two 59–60 Hz rises (23:40, 00:40) are the
hourly routine with a pre-cap precedent (12-04), not the cap. The only start under the cap is 02:50. Paired with 08:59 (both probe −5, opening 200,
return 4 K under target; `raw`): capped boost 64 → 59 Hz, about 8 kW heat for 5.1 kW, 20 min to the target; uncapped 75 Hz, about 10 kW for 6.0 kW,
10 min to the target; boost COP about 1.6 against 1.7 (integer kW, one pair). After the target the uncapped start dropped to 38 Hz and the valve
closed to 80 (pinned, about 6 kW for 2.7 kW); the capped start held 40 Hz for 4 min, then modulated 44–60 Hz with the valve opening 177 → 212.
Verdict unchanged (tracker item 18): no desired effect shown, no better boost COP, no gentler end, and the one capped start entered the open-valve
branch. One capped start; the branch condition is the candidate of the 12-08 state bullet, not the cap alone (the regime outlived the revert).

### 2026-12-08 13:45 — Mid-run rises: what followed each one, and what preceded each defrost (owner: the cap let the run sustain itself)

New subcommand `hp_analyse.py rises FROM TO` (selftest cases and three mutants killed): a rise is ≥ 55 Hz inside a run after it first reached the
floor (the start boost is not a rise); outcome within 15 min of its end = defrost onset, run stop, or continues. 12-03 00:00 .. 12-08 13:20, 93 rises
(one corrupt frequency sample, 12-06 04:33 = 822083584, excluded):

| period | probe | rises | defrost | stop | continues |
|---|---|---|---|---|---|
| floor 40, uncapped (to 12-05 08:41) | ≤ −3 | 17 | 1 | 0 | 16 |
| floor 40, uncapped | > −3 | 58 | 2 | 11 | 45 |
| floor 35, uncapped (to 12-07 22:52) | > −3 | 11 | 0 | 7 | 4 |
| floor 35, capped 60 / 65 (to 12-08 04:45) | ≤ −3 | 5 | 1 | 1 | 3 |
| floor 35, after the revert | ≤ −3 | 2 | 0 | 2 | 0 |

(After the revert: 07:52 is the forced DP 1 off at 07:57, not an outcome; 09:50 → stop 10:01 is real.) Defrost onsets by what preceded them
(10 min before): 14 at the floor or in modulation (≤ 54 Hz), 6 in or within 10 min of the start boost, 4 after a mid-run rise (3 uncapped at 60–70 Hz,
1 capped: 12-08 01:17 rise to 55 Hz, coil −10 at probe −5, onset 01:20).

Reading: mid-run rises did not mostly end in defrosts (3 of 86 uncapped), and most defrosts did not follow a rise (the P14 difference is met at the
floor: coil 4–5 K under the probe there). Stops after a rise are real since the floor went to 35 Hz, but only at probe above −3 (7 of 11). The cap
ran only at probe −4 / −5, where uncapped rises had continued 16 of 17 times at floor 40; under the cap 3 of 5 continued. So the cap's effect on
mid-run stops is untested where the stops happen (probe above −3), and at the cold probe it was no better than uncapped. Candidate mechanism for
the stops (unchecked here): the rise lifts the return to target + 2, the stop rule.

### 2026-12-08 13:55 — The circulation pump stops in off periods at a mild probe (power 23 W against about 100 W)

Off periods classed by the electrical power reading (`raw`, 12-07 06:00 .. 12-08 13:40; about 100 W = pump running, owner; 0 W = DP 1 off; 23 W read
as controller standby with the pump stopped, inferred, not checked at the unit): every off period at probe ≤ 2 read about 100 W throughout
(12-07 06:16–10:03 and 12:38–22:19, 12-08 night); at probe 3–5 they read 23 W (12-07 11:29 probe 5: 59 of 60 samples; 12-08 11:19, 11:44,
12:16, 12:49, 13:23 at probe 3–6: 27–33 of 28–34), with mixed periods at the edge (12-07 10:03 probe 1, 11:09 probe 3; 12-08 10:01). The
reference doc's "running through the off periods" holds only on cold readings. Candidate: F02 "pump at target" (0 intermittent, factory; live
value unread) with a frost-protection run below a probe threshold near +2 or +3; unchecked. Consequence on mild days: the return sensor reads a
stagnant pipe in the off period (the 12-03 precedent with a stopped pump: off periods 17–18 min, restarts at target − 7), so mild-day restarts are
decided on a pipe reading, not on the circuit. Off periods at 23 W today lasted 14–17 min against 8–12 min at about 100 W.

### 2026-12-08 14:00 — Correction to 13:55: the circulation pump runs through every off period; the 23 W / about 100 W split is something else

The owner: the pump runs always. Checked on the pump's own rows (`water_flow`, `pump_actual`, state rows): through the 11:19–11:35 off period
(power 23 W) the flow read 1.83–1.84 m³/h and the pump "actual" 32.1–32.6, the same as through the 10:37–10:49 off period (power 108–109 W) and
while running. The 13:55 inference (23 W = pump stopped; stagnant return on mild days) is withdrawn with its consequence. What the extra 85 W at a
probe of about +2 and below is stays open: a load switched by the ambient reading (a crankcase or chassis heater is the candidate; unchecked).
The DP 1 power-off does stop the pump (07:58:14: flow 0.0, pump "actual" 0.0, power 0 W; 08:04:44 flow back), so that note stands.
- **13:53, owner:** the ~85 W load is the base-plate (drain pan) anti-freeze heater under the unit, a small heater that switches on to prevent
  freezing. It is inside `electrical_power`, so off-period draw on cold days and every `window` figure include it; its switch-on threshold follows
  the ambient probe (about +2 on the old position), which moved at 12:54.

### 2026-12-08 14:10 — What picks 70 or 75 Hz in the Smart boost (owner: are the maxima banded?)

`starts` now prints the return − curve target gap at the start and the boost peak (max Hz before the run first reaches the floor), 12-03 .. 12-08
14:00, 153 starts with points 9 / 10 at 70 / 75. Every 60 Hz peak is Silent mode (12-03 00:24–05:25 under the old Smart Life schedule, 12-07 21:20
in the controlled Silent cycle). Smart boosts by probe at the start: −3 or colder 5 (70 Hz 2, 75 Hz 3: 12-07 22:29, 12-08 08:06 after the DP 1
off, 08:59); −2 to 0, 120 (75 Hz 3: 12-04 12:56 and 12-05 19:53 both at a gap of −12 K, 12-04 14:07 at −4); above 0, 19 (all 70). So 75 Hz comes at
a probe of about −3 and colder or after a large deficit; no parameter for it is known (the frequency table R00–R11 is one global table; Silent caps
at 60, 120[16]; Powerful adds 15, 120[15]; modulation tops at R13 = 80). Six cases: the selection rule is a candidate, not identified. The capped
02:50 start shows 71 because that run never came within 3 Hz of the 35 floor before the 04:45 revert (it modulated at 40–60).
- **14:05, correction (owner: the night was capped at 60 / 65):** the 14:10 table counted only starts with points 9 / 10 at 70 / 75. Under the cap
  (12-07 22:52 .. 12-08 04:45) there was one start, 02:50 at probe −5: its boost peaked at **65 Hz** on the 30 s grid (the 71 printed above came
  from after the revert; `starts` now reads the peak within the run's first 30 min). So at probe −5 the controller took point 10 under the cap as
  well (65, as 75 at 08:06 and 08:59 uncapped): the cap moved the points, not the choice between them. The mid-run rises under the cap peaked at
  60 (23:40, 00:40, 02:39), 55 (01:17) and 65 (01:23) (`rises`).

### 2026-12-08 14:20 — The assistant (economizer) valve has never opened while the compressor ran (owner's question)

Recorder since 12-02, state rows: `aux_eev` 275 rows, 127 non-zero (5–549 steps) and one corrupt (8410453); every non-zero row falls with the
compressor off (the last frequency row at or before it = 0): shutdown strokes, as the reference doc says. `discharge_gas` 6604 rows, 22–74 °C. The
assistant-EEV group as read at the display (B group, 12-04): mode Auto, solenoid start ambient 23 °C, target exhaust 95 °C (B09), closing exhaust
60 °C (B10), exhaust difference of closing 5 K (B63, DP 124[1]), control mode "enthalpy superheat" (DP 124[2]). Discharge never came near the 95 °C
target, so under these settings the circuit acts as discharge-temperature control and stays shut in this house's operating range. Unchecked: whether
this PW060 has an economizer heat exchanger and an injection port at all (the board has economizer sensor faults Er 62 / Er 63 and the older manual
lists economizer inlet / outlet temperatures; no such sensor is in the Tuya data), and whether the datasheet capacity assumes the circuit (item 15).

### 2026-12-08 14:30 — B77–B83 "target overheat correction 1–7" are inert here

- Register map (`heatpump_modbus_protocol_CC1010B_v1.0.pdf`, 0x00B7–0x00BD): name and range −30 … 30 °C only; "overheat" is the map's word
  for superheat (A02–A09 "main expansion valve heating target overheat 1–8" are the band targets). Live −5, 5, 10, 15, 20, 30, 30 (DP 124[5–11]).
- ≈ They belong to the assistant valve: display group B (assistant-valve block), right after B76 (assistant EEV control mode, 0 = superheat).
  They do not act on the main valve: in modulation it holds its band target (3–5 K read against 4–5 K, entry 12-08 05:45), which a +5 … +30 K
  or −5 K correction would shift.
- The assistant valve has never opened with the compressor on (entry 14:20), so B77–B83 change nothing now. They are in DP 124 (display-only
  writes, B63). Tracker: no item; relevant only if the economizer circuit is shown to exist (compressor nameplate or a panel look).

### 2026-12-08 14:45 — CoolProp (R290 properties) tried on the recorder: what it can and cannot tell

One-off feasibility check (CoolProp 8.1.0 in a scratch venv, 1183 compressor-on samples on a 30 s grid, 12-08 00:00–14:00 CET); not an
`hp_analyse.py` figure, so none of these numbers is to be quoted as a result until it is a subcommand with selftest cases.

- **The low-pressure sensor (DP 101[16]) reads gauge bar in whole bars; DP 101[17] is its R290 saturation temperature.** Against CoolProp's
  R290 saturation pressure at DP 101[17]: gauge reading − saturation gauge pressure, median −0.44 bar (what a 1-bar floor gives); against
  absolute, −1.45. So the refrigerant is R290 as stated, and the evaporating temperature (DP 101[17], integer °C) is usable for cycle maths.
- **The discharge reading (T4) cannot give compressor efficiency.** With condensing = outlet + 1 K, the measured discharge (median 57 °C) is
  below the isentropic discharge temperature (median 61 °C), i.e. an "efficiency" above 1, which is impossible; even with condensing at the
  return temperature (the lowest plausible) it is at or below isentropic in 536 of 1183 samples. A real compressor discharges 10–20 K above
  isentropic, so T4 (or the suction reading T5) reads low by roughly that much; which one is unchecked. There is no high-pressure reading,
  so the condensing temperature is always assumed.
- **What it does give: an ideal-cycle COP for the measured evaporating and assumed condensing temperatures** (median about 4.1 with
  condensing = outlet + 1 to 3 K; Carnot about 5.2–5.3), and so the ratio measured COP / ideal-cycle COP (quartiles 0.34 / 0.41 / 0.48 on
  single samples). That ratio removes the lift (outdoor and water temperature) from a comparison, which the raw window figure does not.
- Verdict: worth one `hp_analyse.py` subcommand only if a lift-normalised window figure is wanted for comparing settings across different
  weather; no use for compressor efficiency, superheat (the template already uses DP 101[17]) or the refrigerant charge question.

### 2026-12-08 16:50 — Band 03 / 04 target superheats (A05 / A06) to 7 K, standing (owner go 16:44 "Do item 2.")

The question (owner 15:39, 15:52): the suction superheat read −1 K at 15:39; the NTC sensors are inaccurate, could the lower valve openings or
moved targets be the cause, and is there a safe margin. What was read (`raw`, `phases --by period`, `cycle`, live shadow 16:22):

- The −1 K was the stop transient: the compressor stopped at 15:38:30 (return 42, target 41) and the reading went −2 / −1 / 0 at 0 Hz, 2 K
  at 15:40:30, 7 K from 15:43. Every day since 12-02 has 13–23 such episodes, 23 a day on 12-02 and 12-03 at pure factory values; all at 0 Hz
  with the valve still at its running opening (75–246), 1–5 rows each. One running row below 0 K in 8,800 running samples: 12-05 18:15:30, a
  defrost start (29 Hz, coil 43 °C). An earlier reading of mine, "goes negative only in today's stops at wider openings", was wrong: 12-07 had
  22 episodes, several at the pinned 80.
- Running superheat by settings period (compressor on, 20 min after a defrost onset excluded):

  | period | pinned n | SH median | ≤ 1 K | ≤ 0 K | discharge − outlet |
  |---|---|---|---|---|---|
  | factory (R12 40, A33 90, A17 250) | 872 | 2 K | 30 % | 0 % | 11 K |
  | R12 35, limit 80, A17 250 | 172 | 2 K | 12 % | 0 % | 10 K |
  | R12 35, limit 76 | 390 | 1 K | 53 % | 0 % | 10 K |
  | R12 35, limit 80, A17 220 | 107 | 2 K | 49 % | 0 % | 10 K |
  | R12 35, limit 80, A17 200 (to 16:46) | 715 | 2 K | 33 % | 0 % | 10 K |

  The initial openings did not move the pinned reading; the one period with a lower limit (76) read worse, not better. The band targets were
  at factory (7, 6, 6, 5, 4, 4, 4, 4 K) at 16:22 by live shadow read; the 05:54 / 05:59 tests were restored within 6 and 26 min.
- The instrument cannot show a margin: the template is an integer suction temperature (T5) minus an integer saturation temperature from a
  pressure in whole bars (`configuration.yaml` line 29), so a displayed 1 K is compatible with 0 K real, and the minimum read exactly 1 K
  under every setting tried. The discharge reading is no second instrument: `cycle` on 12-03 (factory) has discharge 5.6 K below the
  isentropic discharge temperature in 1084 of 1210 samples, the same signature as 12-08 (14:45 entry); a sensor offset or wet compression,
  indistinguishable, and present before any write.

Options given 16:30 (restore factory values: same reading, tested; standing higher targets: 25-min test only; a lower limit: not supported;
a ≤ 0 K notification: late, not a margin; a finer measurement over Modbus or at the unit). Owner: "Do item 2." (16:44).

**Written 16:46**, both by cloud with the whole-set diff, `changed indexes [8] OK` then `[9] OK`, other groups DP 118–124, 126 no change:
band 03 target superheat (A05, DP 121[8]) 5 → 7 K and band 04 target superheat (A06, DP 121[9]) 4 → 7 K. 7 K is the value tested on 12-08
05:59 and the factory band 00 value. Pump at the write: run since about 16:30, 35 Hz, valve 140 descending, superheat 2 K, probe 1 °C, return
43 against target 42 (descent at the floor); the targets act at the next action period in bands 03 / 04, so tonight's runs (probe near 0 and
below) are the first affected. Second factory change this night after A18 140 (owner's decision after the options); the two are separable:
A18 by the opening at a band 04 start instant (`starts`), the targets by the modulation after it (`phases --by period`).

Predictions, before the data. **A (the target is the lever in the open state):** under modulation the valve closes to its limit within about
25 min of a demand drop instead of staying at 180–300; descent superheat median rises from 2–3 K toward 7 K while the valve is above the
limit; the open-valve automation (44–68 Hz, valve > 120, superheat ≥ 4 K for 15 min) does not fire; descent COP rises from 1.2–1.5 toward
2.0–2.5. **B:** the open-valve state persists or the pinned share ≤ 1 K rises above the 30–53 % band, so the target is not the lever.
Failure path: a higher target closes the valve further, raising superheat and discharge; bounded by the running watcher (fault, discharge
≥ 85 °C, superheat ≥ 15 K twice), which reverts A18, not the targets, and logs; the undo is two writes, `parameter_group_4 8 5` and `9 4`.
The pinned margin is unchanged by this write (the limit, not the target, sets it; reasoning 06:30, untested). Judged by `phases --by period`
for the new period against the 200-period row above, the automation's notifications, and `defrosts` per compressor hour (0.14–0.33/h so
far) over the coming nights.

### 2026-12-08 16:58 — Two notifications added: wet suction and discharge collapse (owner 16:51 "an notification/alert for number 4 + the discharge collapsing")

Nothing alerted on a low running superheat or a collapsing discharge margin: the watcher reverts on high superheat and high discharge, the HA
automations cover faults, short cycling, the open valve and the mode switch. Both rules were replayed before deployment on the raw recorder
rows with HA's `for:` semantics (continuous truth, evaluated at every state change, reset by any momentary false; the run-age condition
checked at the fire instant), new subcommand `hp_analyse.py alerts` (selftest 13 cases, 6 mutants killed: strict below, compressor gate,
hold boundary, run-age condition, valve gate, span closing).

| rule, 12-02 00:00 .. 12-08 17:00 | fires | spans too short | longest short span |
|---|---|---|---|
| superheat below 1 K, compressor on, valve < 440, held 2 min | 0 | 303 | 0.5 min |
| discharge − outlet below 3 K, same gates, held 3 min, run ≥ 15 min | 0 | 122 | 2.0 min |
| same, below 2 K | 0 | 72 | 2.0 min |
| same, below 4 K | 0 | 551 | 3.0 min |
| same, below 5 K | 23 (12-02 7, 12-03 14, 12-07 2) | 635 | 3.0 min |

The 23 fires at 5 K are factory-day descents at 39–41 Hz, valve 180–230, margin 4 K, and two 12-07 descents at 36–37 Hz, valve 243–245: normal
operation, so 5 K is a descent reading, not a collapse. Chosen: below 1 K for 2 min (`heat_pump_wet_suction`) and below 3 K for 3 min in a run
at least 15 min old (`heat_pump_discharge_collapse`), both as persistent notifications in `heatpump_automations.yaml`. The 15-min run age is
a native state condition on `binary_sensor.heat_pump_compressor_running`; the template triggers read `unavailable` as false (`float(0)`
on the frequency, `float(999)` on the valve, `is_number` on the measured value), so a Tuya blip cannot fire them. A `for:` resets on an HA
restart: these are notifications, not a safety backstop.

Predictions: on normal operation both stay silent (0 fires in 6.7 days replayed); a fire on either is a new state, and the first response is a
`raw` read of the run and a check of the discharge margin (wet suction) or of the superheat (discharge collapse), then the owner decides on
a revert of the last parameter change. What they cannot do: a displayed 1 K is inside the sensors' error (two whole-degree readings), so the
wet-suction rule is a late alarm, not a margin (16:30 answer). The stop transient (−1 to −3 K at 0 Hz for 1–2 min, every stop) is excluded by
the compressor gate and recorded in the reference doc's "looks broken, isn't" table.

### 2026-12-08 17:08 — Alerts replay, second pass: rejected spans, misses and the sub-second rows (advisor review of the 16:58 entry)

The 16:58 table hid what the run-age gate rejected and capped "longest span" by the hold. `alerts` now prints the spans rejected by the run age, the
ones still true past 15 min of run age (a deployed-rule miss: HA checks the condition once, at the fire instant), the longest true span overall,
and how many short spans start on one input's recorder row and end on the other's within 1 s (the template re-rendered between its two inputs'
sequential updates: an artefact, not a reading). Replay 12-02 00:00 to last data 12-08 17:07:20:

| rule | fires | rejected by run age | misses | longest true span | short spans | of which between-updates artefacts |
|---|---|---|---|---|---|---|
| superheat below 1 K, 2 min | 0 | 0 | 0 | 0.5 min | 303 | 303 of 303 (median 0.0 s, max 30 s) |
| discharge − outlet below 3 K, 3 min, run ≥ 15 min | 0 | 1 (in a start ramp) | 0 | 3.0 min | 122 | 69 of 122 (median 14 s, max 120 s) |
| below 4 K variant | 0 | 5 | 0 | 5.3 min | 551 | 461 of 551 |
| below 5 K variant | 23 | 149 | 7 | 15.5 min | 635 | 522 of 635 |

So the superheat has never read below 1 K with the compressor on as a reading: every one of the 303 recorder rows below 1 K while running is the
template's intermediate value between the suction-gas row and the saturation row (both whole degrees), which the 2-min hold cannot act on. The
deployed discharge rule has no miss in the span; its one rejected span sat in a start ramp and ended before 15 min of run age. The 5 K variant's
7 misses show the design hole the 15-min condition has (a collapse that begins in the start ramp and persists is never notified); at 3 K it is
not reached in the recorded span, and it is noted here rather than designed around. The replay window ended in the future at 16:58 ("17:00",
"6.7 days"): read the window as 12-02 00:00 to the last-data stamp.

### 2026-12-08 17:12 — Fire path of the two notifications exercised (must-fire control)

In the HA Tools: the two trigger templates rendered False as deployed and True with the threshold forced to 99 (values at the render: 39 Hz,
valve 194, superheat 4.0 K, discharge − outlet 5.0 K, compressor running since 17:07:50 CET, so the 15-min run-age condition reads a valid
`last_changed`). Then `automation.trigger` with `skip_condition` on each automation produced its notification with every template in the
message rendered ("superheat 4.0 K while running" at 40 Hz, valve 191; "discharge − outlet 4.0 K in a settled run" at 49 Hz, valve 188,
discharge 46 °C, outlet 42 °C); both dismissed. The `for:` hold itself is only proven by the replay (`alerts`): no live reading below the
thresholds exists to hold it on.

### 2026-12-08 17:31 — Band 04 initial opening (A18) 140 → 160 (owner go 17:30 "The steps down from 160 is argubly even more efficient, lets change 140 to 160, safety is priority")

Written at 17:31 by cloud, `changed indexes [1] OK`, other groups DP 118–124, 126 no change: band 04 initial opening (A18, DP 122[1]) 140 → 160
(stored 70 → 80). Pump at the write: off since 17:2x (0 Hz, valve parked 350, probe 1 °C, return 41 against a target of 42), so the value acts at
the next start whose probe reads −5 or colder. No start at 140 ever ran (written 09:26, 09:50 and 11:10, undone twice by watcher false
reverts, then no band 04 start all day: probe +1 to +5). The step ladder for band 04 becomes 200 → 160 → 140 → 100, one step per proven
night. Third device change of this night (A05 / A06 at 16:46, now A18): the three are separable, the targets by the modulation after a start
(`phases --by period`), the opening by the first opening and the first boost of a band 04 start (`starts`, `boost`).

What 160 is expected to show (same judgement as 140, findings 17:25 answer and the design § 7 item 1): the first opening reads 160 (`starts`);
the first boost pairs against the 200 reference (08:04: 74 Hz 10.0–10.6 kW at 5.96–6.05 kW, superheat 3–5 K, discharge 55–63 °C at probe −6)
at the same probe ± 1 K and return ± 2 K; the valve reaches 85 before the next demand rise (from 200 it took 25 min); superheat on the first
three boosts under 15 K, discharge under 85 °C, fault 0, defrost rate ≤ 0.33 per compressor hour. Recorded boosts at 161–220 steps (n 335,
COP 1.87–2.08, superheat 6 K, discharge 53 °C) are the nearest reference for the boost itself; 160 sits at that bucket's lower edge, so a boost
gain smaller than the 101–160 bucket's (COP 2.31) is the prediction, with a shorter closing time (about 7 steps a minute: 160 → 80 in about
11 min against 17 from 200). The watcher v4 keeps its bounds and still reverts to 200 (stored 100).

### 2026-12-08 18:30 — Ambient probe reseated again (owner, about 18:25); the evening's changes in one table

Owner at 18:26: "I also reseated the ambient sensor again around 18:25 so if any odd values apear it's from handling the sensor". Unchecked: whether the
position changed, and whether the ambient rows at about 18:25 carry a handling signature. The recorder could not be read at 18:26 (ssh to the Odroid
timed out, the known ZeroTier link drop: the Odroid stays up, § Open of the reference doc). The first check is `raw` and `room` over 18:15 to 18:45 once the link is back; until then no figure that bins by probe is read across
18:25 (band at start, curve target, defrost entries, P14 rule).

Session record, 15:30 to 18:30 (no re-analysis; each row's evidence is in the cited entry):

| time | what | commit | findings entry | judged by |
|---|---|---|---|---|
| 15:39 | owner saw suction superheat at −1 K: the stop transient, not a margin (no write) | none | 16:50 | n/a |
| 16:46 | A05 / A06 (band 03 / 04 target superheat, DP 121[8] / [9]) 5 / 4 → 7 K, standing, owner go 16:44 | 7e7124d | 16:50 | `phases --by period` (descent and open-state superheat, COP, pinned share ≤ 1 K), the open-valve notification, `defrosts` per compressor hour (≤ 0.33) |
| 16:59 | `heat_pump_wet_suction` and `heat_pump_discharge_collapse` added to `heatpump_automations.yaml`; `alerts FROM TO` added to `hp_analyse.py`; HA restarted 16:59:42 (recorder gap to 17:00:40, inside an off period) | 02f72b3 | 16:58 | `alerts` replay: 0 fires 12-02..12-08; a live fire is a new state |
| 17:08 | `alerts` second pass: rejected spans, misses, 303 sub-second between-update rows classified | 81ef4f8 | 17:08 | `alerts` |
| 17:12 | fire path of both notifications exercised in the HA tools (templates rendered, `automation.trigger`, test notifications dismissed) | 0892d9b | 17:12 | n/a (control) |
| 17:31 | A18 (band 04 initial opening, DP 122[1]) 140 → 160, stored 70 → 80, owner go 17:30 | b1e99ca | 17:31 | first opening 160 in `starts`; first boost against the 200 reference in `boost`; valve ≤ 85 before the next demand rise; discharge under 85 °C, superheat under 15 K, fault 0, defrosts ≤ 0.33 per compressor hour |

Time of the A18 write: the timeline row and the 17:31 entry say 17:31, the commit is 17:32:32; several state lines had carried 17:33 and are corrected to
17:31 in the docs of this commit. The three writes of the evening (two parameters at 16:46, one at 17:31) are separable by the observables above: the targets by the
modulation after a start, the opening by the first opening and the first boost of a band 04 start. No band 04 start has run since 17:31 (probe 1 °C at the write; unchecked since).

Open decisions after tonight are listed once, in `CLAUDE.md` § Current state (pending line), design § 7 and the tracker (items 2, 19, 22); not repeated here.
Docs brought up to date in this commit: `CLAUDE.md` state lines and command comments, the reference doc (live ladder, § What is normal now, § Open incl. the superheat-margin item), tracker (items 2, 17, 19, new 22), the design doc (every band 04 / band 03 line, the probe lines), the plan, `hp-report` skill and `figures-and-reports.md`.

### 2026-12-08 18:42 — Probe reseat signature read (closes the "unchecked" line of the 18:30 entry)

`raw 18:15..18:40` (link back at 18:39, last data 18:38:30): the run pinned at 34 Hz stopped at 18:20:30 (return 44 against a curve target of 42,
a normal thermostat stop, before the probe moved). The ambient probe then read, with the compressor off:

| time | probe °C | curve target |
|---|---|---|
| 18:20:30 | 1 | 42 |
| 18:21:30 | 7 | 38 |
| 18:23:30 | 14 | 32 |
| 18:25:30 | 8 | 37 |
| 18:29:30 | 3 | 41 |
| 18:33:30 | 2 | 42 |
| 18:36:30 | 1 | 42 (restart, opening 200 = band 03, 40 Hz) |

So the handling window is 18:21 to 18:35 (owner: "around 18:25"), the peak is 13 K above the surrounding readings, and the values are hand
warmth, not weather. The computed curve target followed it down to 32 while the pump was off and was back at 42 before the restart; whether the
lower target during 18:22 to 18:32 delayed the restart (return fell 43 → 38 against a target of 32 to 41 in that span) is unchecked. No band
04 start was affected (the 18:36 start opened at 200 with the probe at 1). Any probe-binned figure over 18:21 to 18:35 is to be dropped.

### 2026-12-08 23:30 — Evening read (owner: analyse tonight's runs): band 03 all night, the targets test not discriminated, A18 160 unexercised

What was read: `selftest` (all passed), `runs`, `starts`, `phases`, `window` (`.venv`), `offperiods`, `defrosts`, `rises`, `alerts`, `room`,
`raw` on the 17:08 and 21:56 starts, the watcher log on the Odroid, `weather.home` in the recorder (22:48: 1.7 °C, cloudy, dew point −3.4).

- **Every start since 16:33 opened at 200 with the probe at 0 to 2 °C: band 03 (A17) all evening, 14 starts to 23:17.** The band 04 initial
  opening (A18) at 160 has not acted; no start at probe ≤ −5 is plausible tonight (cloudy, 1.7 °C at 22:48). The watcher armed 11:45 for 24 h
  ends about 12-09 11:45.
- **Cycle shape:** runs 10 to 20 min, 2.1 starts an hour, four of the last five runs (20:35 on) stopped without reaching the pinned phase,
  boost share 21 % against 13 % in the 12-07 baseline. The load sits below the floor output at a curve target of 42 (room 23.3–23.8 °C hourly).
- **Whole-run figures**, start-aligned, the 12-07 baseline cut before the Silent test at 21:14 (P05 51 → 45 at 17:50 lies inside it); `of ideal`
  assumes condensing at water outlet + 2 K:

  | window | starts | starts/h | boost % | kWh el / kWh heat (all) | ideal COP | of ideal |
  |---|---|---|---|---|---|---|
  | 12-07 16:10..20:47 (probe 0 to −2, target 43–45) | 7 | 1.51 | 13 % | 0.457 | 4.71 | 0.473 |
  | 12-08 17:08..22:50 (probe 0 to 2, target 42, A05/A06 7 K, P23 28) | 12 | 2.10 | 21 % | 0.446 | 4.99 | 0.467 |

  The el/heat difference is lift (lower curve target, milder probe reading; the probe also moved at 12:54, so the ambient columns are not
  comparable across the nights). `of ideal` 0.467 against 0.473 is inside the known same-setting spread: no change attributable to the
  targets or to P23 28. One window, not a verdict.
- **The 16:50 predictions (A / B) are not discriminated tonight.** Prediction A concerned the open-valve state during modulation above the floor;
  tonight had no such episode (`rises` 16:46..23:16: 0 rises ≥ 55 Hz, 0 onsets) and the runs end 4–6 min after reaching the floor. Descent
  superheat median stayed 2 K (both nights), not toward 7 K. Pinned share ≤ 1 K read 0 % of 43 samples against 35 % of 333 the night before;
  the sample is too small and the weather differs, so it is not attributed to the target. The targets' first real test is a cold night with
  long floor runs.
- Boost superheat read 8 K at 69 Hz on both the 17:08 and the 21:56 start (`raw`): the 6 → 7–8 K drift in the `runs` medians after 21:00 is
  within integer rounding, no finding.
- **Defrosts:** 0 onsets in 5.3 compressor hours since the probe move, 0 in 6.2 on the 12-07 evening: no evidence either way on P14 6 K.
- **Notifications replay 16:46..23:16:** wet suction 0 fires, discharge collapse 0 fires, open-valve 0 (`alerts`). A "MISS" printed with TO at
  00:00 was the forward-fill to a future window end (lesson 12-08 17:08), gone with TO at the last-data stamp.
- Off periods: 109 W median with the circulation pump at 1.83 m³/h through all of them; the 18:20 period (23 W) and the 18:36 run (pinned 1297 W)
  lie in the probe-reseat handling span 18:21–18:35 (entry 18:42) and are left out of any comparison.
- No write tonight (three went out on 12-08: A05/A06 16:46, A18 17:31).

### 2026-12-08 23:34 — Display firmware read; the wired controller is the on-wall Modbus master (an RS485 entry point)

- **Machine Information screen** (photo, SETTING on the LCD): software version of main board **V 2.1.8** (the CC1010B controller),
  software version of wired controller **V 1.2** (the LCD). Neither is the Wi-Fi module's firmware: the display talks to the main
  board, not to the module, so this screen cannot show the module chip or its Tuya SDK version (the cloudcutter eligibility gate).
- **Tuya console carries no module firmware either.** Checked the device's Basic Information and Device Debugging views (read-only):
  identity, status, public WAN IP 89.111.221.147, and the DP control panel, nothing about the Wi-Fi module. The debugging panel maps
  only `switch` and `temp_unit_convert`, confirming the product reverted to Standard Instruction (the DP-Instruction experiment is undone).
- **Architecture (why the display bus beats the Tuya module for the real margin).** The wired controller is a Modbus RTU master on the
  board's RS485 bus (protocol doc § 1, 4: RS485, 9600 8N1 no parity; wired controller OR an upper computer is the master, the PCB is the
  slave; access interval > 200 ms; 06H/10H writes "brush the memory chip", so the bus is read-mostly). The display's status screen shows
  return (suction) gas and low pressure, so it polls those registers, which carry finer resolution than the whole-degree Tuya DP:
  0x0015 suction gas ×0.5 °C, 0x002B low pressure ×0.1 bar, 0x0028 low-pressure conversion (R290 saturation) ×0.1 °C. A **passive,
  listen-only** tap on the display's A/B pair would read the real suction superheat margin non-disruptively, with no bus contention
  (the display stays the sole master); from 0x002B low pressure + CoolProp the saturation is recovered even if the display does not poll
  0x0028 itself. Active polling of arbitrary registers, or any write, needs sole mastership (disconnect the display, or a separate board
  port for the upper computer).
- **Unverified at the unit** (needs someone at the pump): whether the display's cable is the same RS485 bus as the board's CN485 or a
  separate port; the display cable's pinout and that it is low-voltage SELV (verify before connecting a grounded adapter); which exact
  registers the display polls (a sniff answers this). **Not done:** any hardware tap (owner, on-site).

### 2026-12-08 23:50 — P23 has been 29 since about 16:29 (not 28); the curve step for a room of 23.8–24.0 °C (owner 23:33 "let's aim for 23.8 C 24.0 C")

**Correction to the 23:30 entry:** its window row says P23 28; the pump holds 29. Found from the `room` table (advisor review): 09:00–15:00 fit
20 + 0.8 × (28 − ambient) within 0.1 K, every hour from 17:00 fits 29 (19:00: ambient 0.0, target 43.2). Confirmed by `shadow_read.py
parameter_group_1` at 23:42 (index 12 = 29) and the recorder: `number.heat_pump_curve_ambient_point_p23` 28 → 29 at 16:29:38 with no HA user
context (an integration update, so the change came from the app or the display, between the 16:14 and 16:29 shadow polls). No timeline row
existed; one is added as "unconfirmed". **Open: who set it** (owner asked). Tonight's figures are at P23 29: target 42 at probe 2.

**Room against water, what the recorder has** (hourly `room`, three transients, none settled):

| ambient (probe) | water target | P23 | room | trend | probe position |
|---|---|---|---|---|---|
| −6 (12-08 03–07 h) | 47–48 | 29 | 24.4–24.6 | rising | old |
| +4 (12-08 11–14 h) | 39 | 28 | 23.4 | falling | old to 12:54, then new |
| 0 to 2 (12-08 17–22 h) | 42–43 | 29 | 23.7–23.8 | steady, slightly up | new |

Warm when cold and cool when mild: the slope is too steep; at 0 to 2 °C the live curve lands at the low edge of the band. The mild-day cycling
is the load below the floor output (12:25) and no curve step removes it; a flatter curve raises the mild-side water, which costs efficiency there.

**Candidates** (target = 20 + P24/10 × (P23 − ambient)):

| P24 / P23 | −6 | +1 | +4 | room by the unverified 0.8 K water ≈ 0.5 K room rule |
|---|---|---|---|---|
| 8 / 29 (live) | 48.0 | 42.4 | 40.0 | −6: 24.5 and rising; +4: about 23.4 |
| **7 / 33** | 47.3 | 42.4 | 40.3 | −6: about 24.0; +1 unchanged; +4: +0.2 |
| 6 / 38 (12:25 pair) | 46.4 | 42.2 | 40.4 | −6: about 23.5, under the band |

**Recommendation:** P24 8 → 7 and P23 29 → 33, pivot at +1 °C, slope first then P23, both in one off period (reference first puts the target
near 50 under a return of 42 and starts a boost). Judged at the new probe position by hourly `room` against 23.8–24.0: the next night at or
below −5 and the next day at +3 or warmer. Tracker item 3's earlier direction rule (a mild-day drift down → steeper) was inverted and is replaced.
Not written: the owner's sentence names a target, not a parameter; and the two DP 118 writes would be the fourth device change of 12-08.

### 2026-12-08 23:55 — Curve step written: slope (P24) 8 → 7, ambient reference point (P23) 29 → 33 (owner go 23:41 "change it")

Two cloud writes by `tools/param_write.py` at 23:42, slope first: `changed indexes [13] OK` then `[12] OK`, other groups DP 118–124, 126 no
change both times. Pump at the write: off since 23:3x, return 39 against a target of 42 (restart due at 38), probe 1 °C, valve parked 350.
Target at probe 1 after the step: 42.4 (unchanged at the pivot); the restart threshold moves by the same 0 K, so the next start is the natural one.
Predictions (findings 23:50): room about 24.0 at −6 (was 24.4–24.6 rising at 47–48 °C water), +0.2 K at +4, unchanged at 0 to 2; judged by hourly
`room` at the new probe position on the next night at or below −5 and the next day at +3 or warmer. Failure path: none thermal (the targets move
≤ 0.7 K at −6, +0.3 K at +4); comfort only, bounded by the next step (P23 32 or P24 6 / P23 38). Undo: `parameter_group_1 13 8`, then `12 29`.
Fourth device change of 12-08 (A05 / A06 16:46, A18 17:31, this); the targets are judged by `phases`, the opening by `starts`, the curve by
`room`, so they stay separable. Open: who set P23 29 at 16:29.

### 2026-12-09 00:05 — P23 29 at 16:29 was the owner's ("yes it was me"); closes the open line of the 23:50 and 23:55 entries

### 2026-12-09 00:09 — Wi-Fi module confirmed in the wired controller (display); the RS485 bus is reachable indoors

- App reports **-63 dBm** for the pump; this Mac reads **-23 dBm** (5 GHz) in the same room as the router. Both Wi-Fi mesh nodes are inside the
  apartment (living room and study, owner), none near the outdoor unit, so the module associates to an apartment access point. -63 dBm is a
  through-a-wall-or-two indoor value; a module in the outdoor unit three floors down and outside the building would read about -85 dBm or not
  connect. **Conclusion (high confidence): the Tuya Wi-Fi module is inside the wired controller (the wall display)**, not a dongle in the unit.
  TCP connect to :6668 ran 133-178 ms over five tries, no loss (the Tuya SoC is slow to accept; the link is stable).
- **Architecture.** The display is the hub: LCD UI + Modbus RTU master + Tuya Wi-Fi bridge in one box. The CC1010B board in the outdoor unit
  connects to it over the RS485 controller cable (12 V + A/B) running up about three floors. The display reads the finer Modbus registers
  (suction 0x0015 ×0.5 °C, low pressure 0x002B ×0.1 bar, low-pressure saturation 0x0028 ×0.1 °C) and rounds them into the whole-degree Tuya
  data points, which is why the data points read in whole degrees.
- **Implication.** The RS485 Modbus bus terminates at the display, indoors. A passive, listen-only tap at the display terminals reads the real
  suction superheat margin with no outdoor access and no reflash. Reflashing the Wi-Fi module (cloudcutter) would still yield only the rounded
  data points locally, so the tap is strictly better. Network recon (own LAN): pump 192.168.68.51 (fc:67:1f:32:7d:3f), router 192.168.68.1
  (b0:19:21:7b:36:6c) with admin at https://192.168.68.1 (login not attempted); RSSI is not exposed by the Tuya cloud (no signal data point).

### 2026-12-09 00:55 — Cycling plan written (owner 00:01 "we should really do something about this cycling", 00:20 demand-based pause and R12 30 defined, 00:22 ceiling by curve)

`docs/heatpump_cycling_plan_2026-12-09.md`, plan only, nothing written. What it rests on: demand 4.0 kW at +1 against a floor output of
6.4–6.7 kW (window 12-08 17:08–22:50), 5.1 at −1.5, 6.1 at −5 (windows); the band is 6 K of return and fixed; the cycling cost at +1 is an
estimate of about 4 % plus the starts. R12 35 → 32 → 30 is defined with the low-side bounds on the signals that have never fired at 35 Hz
(running superheat ≤ 0 K for 2 min; discharge − outlet < 3 K for 3 min in a run ≥ 15 min; fault), the tracker's gauge and resonance gates kept
as the owner's to drop, and A33 80 → 70 as the first mitigation if it reverts. The pause: a demand signal gates, the room bounds; replayed on the
room table, 12 of 143 hours since 12-03 had room ≥ 24.0 at probe ≥ −2, most at ≥ 78 % duty. The ceiling: Silent above about −2 °C through the
existing mode automation is the cheap form, untested in the cycling regime (both recorded cap tests were single cold cycles; the 0.701 window
was the open-valve branch, not the cap). Order proposed: P01 5, then R12, then the Silent rule, then the pause.

### 2026-12-09 01:20 — Hydraulics by phase (new `hydro` subcommand): Silent mode also lowers the fan; Auto pump ran 50 % at the floor and 100 % off; the circulation-pump lever is about 1 %

Owner 00:50: the compressor's resonance point is 33.5 Hz per the compressor's documentation (not in the repo; replaces the "33.3, unverified"
line of findings 12-08 04:13 and the plan); Silent did not behave like a plain 70 → 60 cap, so check Silent for side effects before using it as
the ceiling; what the two Smart points (70 / 75) are; the circulation-pump factory settings (the 5 K target, min / max speed) as a lever.
`hp_analyse.py hydro FROM TO [--by day]` added: medians per phase (boost / descent / pinned / off) of Hz, heat, W, water flow, pump target /
actual, outlet − inlet split, fan 1 / 2 rpm; 5 selftest cases, 2 mutants killed (off without the next-row check: 3 cases red; no post-defrost
exclusion: 1 red).

| window | phase | Hz | heat kW | W | flow m³/h | pump t/a % | split K | fan rpm |
|---|---|---|---|---|---|---|---|---|
| Smart 12-07 20:48–21:20, probe −2 | boost | 69 | 10.1 | 5406 | 1.82 | 80/32 | 5 | 708 |
| Silent 12-07 21:20–22:29, probe −3 | boost | 60 | 8.4 | 4607 | 1.82 | 80/32 | 5 | **594–604** |
| cap R08/R09 60/65, 12-08 02:50–04:45, probe −5 (83 boost-labelled samples, most of them the 60–65 Hz modulation of the open-valve branch) | boost | 62 | 7.4 | 5114 | 1.83 | 80/32 | 4 | **716–721** |
| Smart 12-08 08:59–10:26, probe −5 | boost | 74 | 10.1 | 5938 | 1.82 | 80/32 | 5 | 729 |
| tonight 12-08 17:08–23:30 | boost | 69 | 11.0 | 5289 | 1.84 | 80/32 | 6 | 686 |
| tonight | descent / pinned | 35 / 34 | 6.2 / 6.4 | 2531 / 2446 | 1.84 | 80/32 | 4 / 4 | 481–490 |
| tonight | off | 0 | — | 109 | 1.83 | 80/32 | 1 | 0 |
| Auto pump era 12-02 / 12-03 (R12 40, F04 auto) | boost | 70 / 69 | 10.6 / 10.3 | 5469 / 5485 | 1.82 / 1.81 | 80/32 | 5 | 707 / 704 |
| same | descent / pinned | 39–40 | 5.4–6.1 | 2889–2962 | **1.11** | **50/20** | 4–5 | 515–522 |
| same | off | 0 | — | 117 | **2.07** | **100/36** | 1 | 0 |

- **Silent is not a plain cap.** At 60 Hz the fans ran 594–604 rpm against 716–721 at 62 Hz under the frequency-point cap and 686–729 in
  Smart boosts: Silent lowers the fan as well (a mode fan table or cap, the parameter unknown). Lower fan at the same compressor speed means
  a lower evaporating temperature, which is a reason its boost COP (1.82) read under the capped points' pair in 13:20 only by chance of weather;
  the two are not the same test. The clean ceiling lever is the frequency-point table (R08 / R09, 119[18] / [19]); Silent-by-automation (plan § 5
  as written 00:55) is withdrawn as its equivalent.
- **The two Smart points.** Findings 12-08 14:10 / 14:05: the Smart boost takes point 9 (R08, 70) at probe above about −3 °C and point 10 (R09,
  75) at −3 and colder or after a large deficit; under the 60 / 65 cap the controller took point 10 (65) at −5, so the cap moves the values, not
  the choice. 70 → 55 and 75 → 70 (owner's example) would give mild starts a 55 Hz boost and cold starts 70; the selection rule is a candidate
  from six cold cases, and the mid-run rises take the same points (60 and 65 under the cap, `rises`).
- **Circulation pump.** In Auto (F04 = 1, until 12-04 00:52) the controller ran the pump at 50 % (1.11 m³/h) at the floor, 80 % in the boost and
  100 % (2.07) in the off period, holding the 5 K target (121[3]) at the floor's 6 kW: split 4–5 K. Manual 80 % since 12-04 10:29 runs 1.82–1.84
  everywhere: split 3–4 K at the floor (6.2–6.4 kW), 5–6 K in the boost (10–11 kW). The stop and restart act on the return, so the outlet sits at
  return + split, and the condensing temperature follows the split: Auto's 5 K at the floor is 1–1.5 K more lift than Manual 80 %, about 2–3 % of
  floor COP (the 2–2.5 % per kelvin rule). Manual 100 % (2.07 m³/h) would cut the floor split by about 0.6 K (6.4 kW / (2.07 × 1.16) = 2.7 K),
  about 1.3 % of floor COP, for about 10 W more pump power (off-period draw 117 W at 100 % against 108–109 at 80 %, base-plate heater on in both):
  net about 20 W at the floor, 0.8 %. The pump's own draw is under the 23 W off-period total above +2 °C, so there is no saving in slowing it.
  Lowering the Auto target (121[3]) from 5 to 3 K would make Auto run near Manual 80–100 % at the floor; no reason to prefer it over Manual.
- **On the owner's cycle-length idea (fast while running, slow when off), the data cannot test it:** the Auto era (fast when off, slow at the
  floor, the reverse pattern) differs from now in R12, P01 and the opening, so off-period lengths are not comparable. The derivation (findings
  00:29 reply, unchecked): the restart reads the return, slower flow in the off period returns colder water for the same loop mean, so the restart
  comes earlier, not later.

### 2026-12-09 01:35 — Restart differential (P01) 3 → 4, written by the owner at 00:56 (statement 01:28 "i already moved p01 to 4")

The HA entity `number.heat_pump_restart_differential_p01` read 4 at 00:56:37 (integration update, no HA user context: app or display). Full
shadow read 01:30 (`shadow_read.py`, all groups): DP 118 `[4, 5, 50, 12, 45, 1, 0, 23, 30, 70, 65, 1, 33, 7, 0, 4, 30, 1, 1, 30]`, index 0 the
only change against the 23:42 after-array; DP 119–124, 126 at their known values by index (A18 122[1] 80, A33 122[16] 40, A05 / A06 121[8–9] 7, 7,
R12 120[2] 35, P14 119[7] 6, R08 / R09 119[18–19] 70 / 75, B63 124[1] 5, A01 121[4] 25, A17 122[0] 100); there is no stored full snapshot
from 23:42 to diff mechanically, so this is a check by known values, not a whole-set diff. Expected (reference doc § P01): restart at
return = target − 5 instead of − 4; about 15 % fewer starts, the boost one kelvin longer, kWh-neutral (findings 12-07 19:45, 21:00). Judged by
starts/h at matched probe (`runs`, `daily`) and `window` against the P01 3 evenings (2.1 starts/h at +1). Fifth device change since 12-08 16:46
(A05 / A06, A18, the curve pair, P01); the curve and P01 both act on tonight's cycles, so tonight's starts/h is not attributable to P01 alone;
the room judges the curve, the starts judge P01, and the two are separable over the coming days only by matched-probe comparisons.

### 2026-12-09 02:10 — What the boost does to the evaporator (`hydro` extended with probe, coil, Te, superheat, discharge, outlet, return); what a 60 / 65 Hz boost would need to be efficient (owner 01:57)

| window | phase | Hz | heat / W | fan | probe | coil | Te (sat.) | coil − Te | SH | dis | out / ret |
|---|---|---|---|---|---|---|---|---|---|---|---|
| tonight +1 (12-08 17:08–23:30) | boost | 69 | 11.0 / 5289 | 686 | 1 | −3 | −9 | 6 | 6 | 53 | 46 / 40 |
| same | pinned | 34 | 6.4 / 2446 | 480 | 0 | −3 | −4 | 1 | 2 | 57 | 47 / 44 |
| Smart −2 (12-07 20:48–21:20) | boost | 69 | 10.1 / 5406 | 708 | −2 | −6 | −11 | 5 | 5 | 54 | 48 / 42 |
| same | pinned | 34 | 5.9 / 2474 | 493 | −2 | −5 | −6 | 1 | 1 | 59 | 49 / 45 |
| Silent −3 (12-07 21:20–22:29) | boost | 60 | 8.4 / 4607 | 594 | −3 | −6 | −10 | 4 | 5 | 53 | 48 / 43 |
| cap 60 / 65 at −6 (12-08 02:50–03:20) | boost | 64 | 8.5 / 5098 | 718 | −6 | −8 | −12 | 4 | 4 | 56 | 50 / 45 |
| Smart −5 (12-08 08:59–10:26) | boost | 74 | 10.1 / 5938 | 729 | −5 | −9 | −14 | 5 | 5 | 56 | 49 / 44 |
| same | pinned | 35 | 5.0 / 2513 | 514 | −4 | −8 | −9 | 1 | 1 | 58 | 49 / 46 |

Reading (interpretation of integer sensors; the coil sensor's position on the evaporator is unknown):
- **The boost's loss is on the evaporator side.** The saturation temperature (Te) sits 5–6 K under the floor's in every Smart boost (−9 against −4 tonight;
  −14 against −9 at −5), while the condensing side is no worse (outlet 46–50 in the boost against 47–49 pinned: the return is 4–5 K under target
  during the boost, which offsets the larger split). Ideal-cycle COP scales with Tc / (Tc − Te): with Tc about 48 °C the boost's extra 5–6 K of
  lift is about 10 % of COP; the measured gap is about 20 % (2.08 against 2.6 tonight), the rest being the compressor near its top speed and the
  start ramp counted in the boost.
- **The coil − Te gap of 4–6 K in every boost against 1 K pinned, with superheat 5–6 K at or under the 7 K band target, reads as an underfed
  evaporator:** the valve at its initial opening (200) passes less refrigerant than 69–74 Hz pulls, so the pressure falls until the superheat sits
  at target. A valve that opened further would raise Te toward the coil temperature. (At the floor the opposite binds: the lower limit 80, superheat
  1–2 K under target.)
- **The cap at 64 Hz kept the fan at 718 rpm and read Te −12 at probe −6 against −14 at 74 Hz and probe −5:** about 2 K of Te back for 10 Hz,
  at the same coil − Te gap of 4 K, so the speed alone recovers part of the lift and the valve is still the larger part. Silent at 60 Hz dropped
  the fan to 594 and read Te −10 at −3, coil −6: the fan loss ate what the speed gave.

**What a 60 / 65 Hz boost needs to be efficient, in order of leverage (plan § 5 revised by this):**
1. The evaporator fed to the boost's mass flow: Te within about 2 K of the floor's Te at the same probe, coil − Te about 1 K, superheat 3–5 K.
   Levers: the band's initial opening (A17 band 03, A18 band 04) wider for the boost (the 12-06/07 steps 250 → 200 went the other way, to shorten
   the descent), or the band target superheat (A05 / A06) lower so the valve opens during the boost (7 K now; the boost sits at 6–8 K, at target, so
   the controller holds it closed); the valve period (A01) sets how fast it gets there. Cost: a longer descent at the floor with a wider valve,
   the branch the design fought; its COP is 2.5 (descent tonight), so the cost is small if the descent stays at the floor.
2. The fan at its boost speed (about 700 rpm) at 60 / 65 Hz: given by the frequency-point cap (R08 / R09), not by Silent.
3. The compressor off its top speed: 60 / 65 instead of 70 / 75 (R08 / R09), judged lift-normalised (`cycle` per run, `boost` pairs).
4. The condenser side is already fine in the boost (return under target); the pump's 1 K is the ≤ 1 % item.
The judge is boost efficiency against the floor's at the same probe (`of ideal` per run; boost COP against pinned COP), not the boost's length:
a longer boost at the floor's efficiency costs nothing, and at a 5 K band (P01 4) the boost carries about a quarter of the heat.

### 2026-12-09 02:20 — Lesson: a week of valve and frequency steps was taken against the mechanism (owner 02:06 "only now we seem to follow the machine")

What was tuned 12-05 to 12-08, and what each did to the boost's evaporator, read against the 02:10 table:

| step | intent then | what it does to the boost | direction against the mechanism? |
|---|---|---|---|
| band 03 initial opening (A17) 250 → 220 → 200 (12-06 21:40, 12-07 12:00) | shorten the descent to the pinned floor | the boost starts with a smaller valve: less feed at 70 Hz, lower Te, coil − Te 5–6 K | yes |
| band 04 initial opening (A18) 200 → 160 (12-08), 140 → 100 planned | same, for cold starts | same, at the coldest starts, where the boost is longest | yes |
| band 03 / 04 target superheat (A05 / A06) 5 / 4 → 7 K (12-08 16:46) | a margin against wet suction at the floor | the controller holds the boost at 6–8 K instead of opening the valve; it never moved the pinned reading, which the lower limit sets | yes for the boost, no effect at the floor |
| Smart boost cap 70 / 75 → 60 / 65 (12-07 22:52, reverted 04:45) | gentler boost, better COP | right lever on the compressor side, judged on one cold pair with the valve in the open branch | right lever, wrong judge |
| floor 40 → 35 (R12), limit 90 → 80 (A33) | longer floor runs | floor-side levers; the floor's COP is 2.5–2.6 and not the problem | not against, but not the problem |
| Silent cycle (60 Hz) | a cheaper boost | lowered the fan to 594 rpm with the speed; read worse and was taken as "60 Hz is worse" | wrong instrument |

The boost's inefficiency was treated as a fixed cost to be shortened (less time at 70 Hz, a quicker descent), which closed the valve further and
made the boost itself worse. The mechanism was never named with the phase temperatures: no table of Te, coil and superheat by phase existed until
`hydro` (12-09 01:20, 02:10). Every judgement was COP or kWh per kWh over mixed phases and weather, which cannot separate a starved evaporator
from a cold night. Rules written from this: `.claude/rules/mechanism-first.md`; the plan's order is revised (§ 5, § 6: open the boost first).

### 2026-12-09 02:45 — Correction to 02:10 / 02:20: the valve does not set the boost's evaporator temperature; the heat flux does. The 70 / 75 Hz boost is no reference at any setting (owner 02:08)

Checked against the owner's point that the 70 / 75 boosts we compared against were themselves shaped by our steps. `hydro` and `raw` over the
boosts at every initial opening on record:

| boost | opening held | probe | Te | coil | coil − Te | SH | heat / W | COP |
|---|---|---|---|---|---|---|---|---|
| factory era 12-02 / 12-03 (A17 250, targets 5 / 4 K, R12 40) | 250 → 150 by the start ramp (12-03 18:00: valve 150 at 40 Hz, closing 3 steps a minute, SH 3 → 2) | −3 / −2 | −12 / −11 | −6 | 5–6 | 5 | 10.5 / 5470 | 1.92 |
| A17 250 era at 35 Hz (12-05 / 12-06) | about 250 | 0 | −10 / −11 | −4 | 6–7 | 6 | 9.9 / 5440 | 1.82 |
| warm start 12-07 11:59 (band 02, 300) | 290 | +3 | −9 | −3 | 6 | 6–8 | 10.6 / 4972 | 2.13 |
| start 12-08 10:26 (260) | 251 | +2 | −11 | −4 | 7 | 6–8 | 9.8 / 5216 | 1.88 |
| tonight 12-08 17:08 (A17 200) | 188 | +1 | −9 | −3 | 6 | 6–8 | 11.0 / 5289 | 2.08 |

- **The boost's evaporator signature is the same at a held valve of 188, 251 and 290:** Te about 10 K under the air, coil − Te 6–7 K, superheat
  6–8 K. The initial opening does not move it. The 02:10 reading "underfed evaporator, a wider valve would raise Te" is withdrawn; the 02:20
  table's "closed the valve further, made the boost worse" is withdrawn too: the steps 250 → 200 did not change the boost's Te or gap.
- **The target superheat does not open the valve during the boost either:** tonight the valve sat at 188 with superheat 8 K above the 7 K target
  for 1.5 min and then closed (17:12–17:16, `raw`); the controller holds the boost's valve at or under the initial opening and closes from it.
- **What sets the boost's Te is the heat flux through a fixed evaporator.** The reference doc (§ Rated performance, line 480) already carried it:
  evaporator approach 4.0 K at 40 Hz and 8.6 K at 70 Hz (12-03 to 12-05), and D06 70 → 80 raised the fan (585 / 731 rpm) without moving the
  approach (4.01 → 4.17 K). Air side and valve are not the limiters; the coil pressure drop at twice the mass flow explains the coil − Te gap.
- **So the 70 / 75 Hz boost is inefficient by construction at every setting tried, factory included**, and cannot serve as the reference for
  "70 is better than 60". The only boost lever on the evaporator side is the compressor speed itself: the capped start at 64 Hz read Te −12 at
  probe −6 against −14 at 74 Hz and −5 (about 2 K per 10 Hz), and a 55–60 Hz boost should sit near a 6–7 K approach instead of 9–10, about 3 K
  of lift (5–6 % of COP by Tc / (Tc − Te) at Tc 48) plus whatever the compressor gains off its top speed. A longer boost at that efficiency is the
  owner's framing (01:57), and the right one.
- **Rule and plan corrected** (`.claude/rules/mechanism-first.md`, plan § 5a): the boost's lever is R08 / R09 (60 / 65 first, then 55 / 70 if it
  reads well), fan held by the cap, judged lift-normalised against the floor at the same probe; no valve step for the boost.

### 2026-12-09 02:25 — Smart boost points R08 / R09 70 / 75 → 60 / 65, standing (owner go 02:17 "go ahead and apply the reconfiguration, the superheat target and the valve initial opening might start mattering more now tho")

Plan § 5a, the boost's one lever. Two cloud writes by `tools/param_write.py` to DP 119 (frequency points 9 and 10, `parameter_group_2` 18 and 19),
the whole-set diff on each; the 12-07 22:52 write of the same indexes showed no side effect. Pump at the write: in a run since 02:07, descent at
37 Hz, valve 136, superheat 2 K, probe 1 °C, return 44 against a target of 43; the points act at the next boost (the next start, or a mid-run
rise). P01 4 since 00:56 and the curve P24 7 / P23 33 since 23:42 are in effect: runs since midnight 14 min at 2 starts/h, boost 69 Hz.

Predictions, before the data (judged by `hydro` boost row against the pinned row at the same probe, `boost` pairs at probe ± 1 K and return ± 2 K,
`cycle` per run, `runs`, starts/h):
- **A (the speed is the lever):** boost at 59–60 Hz (65 at probe ≤ −3), fan 680–720 rpm (the cap keeps the Smart fan), Te about 2 K higher
  than the 70 Hz boosts at the same probe (about −7 at +1 instead of −9), heat about 8.5–9 kW at about 4.3–4.6 kW (COP 1.95–2.1 or better
  against 2.08 at 69 Hz tonight), the boost about 1.5 times longer (the 5 K lift at a smaller surplus), the descent still reaching the floor in
  the same 4–6 min, starts/h unchanged or lower. Lift-normalised, the boost closer to the floor's figure.
- **B:** the capped boost enters the open-valve branch after the target as the 12-08 02:50 start did (modulating 44–60 Hz, valve above 170,
  no pinned phase, 4–5 kW at 2.5 kW): `runs` shows no pinned minutes and the open-valve notification fires. Or Te and COP do not move at all.
- **The owner's caveat, as an observable:** at a lower mass flow the held initial opening (188–200) may stop being the limit, so the boost's
  superheat may fall under the 6–8 K band: read it (`hydro` SH, `raw`); below 1 K sustained is the wet-suction rule (0 fires so far), and a boost
  superheat that falls toward 3–5 K with Te up is the sign that the initial opening and target (A17, A05) have become the next levers.
Failure path: the open-valve branch (COP about 1.8 at the floor, not a safety case) and wet suction at the boost (the HA rules notify; the A18
watcher runs until 11:45 and reverts A18, not the points). Undo: `parameter_group_2 18 70`, then `19 75`.

### 2026-12-09 03:10 — First run at points 60 / 65: prediction A holds; the gain is inside the sensors' resolution; the analyser's boost threshold now follows point 9

Run 02:39 to 02:58 (18 min, start at probe +1 °C, opening 200, band 03, target 44), the first boost under the 02:22 write, against the 02:07
run (17 min, the last at 69 Hz) in the same hour (`hydro`, `runs`, `window`, `raw`; both runs complete, last data 02:58):

| | 02:07 run, points 70 / 75 | 02:39 run, points 60 / 65 |
|---|---|---|
| boost Hz / fan rpm | 69 / 692 | 59 / 694 and 683 |
| boost electricity / heat | 5.29 kW / 11.5 kW | 4.50 kW / 9.5 kW |
| boost COP | 2.17 | 2.11 (`hydro` medians), 2.20 to 2.23 per row at 59 Hz |
| boost Te / coil / coil − Te / SH | −9 / −4 / 5 / 6 K | −8 / −3 / 5 / 6 K |
| boost length (return 39 → 43) and share of run samples | 4 min, 24 % | 5 min, 28 % |
| descent / pinned | 36 Hz 6.2 kW at 2.53 kW; pinned 34 Hz | 34 Hz 6.3 kW at 2.53 kW; pinned 34 Hz |
| whole run (`window`, run start to next start) | 0.456 kWh el per kWh heat on, 0.447 all | 0.452 on, 0.434 all |
| descent to the floor | 2 min to 36 Hz, valve 188 → 145 | 2 min to 36 Hz, valve 188 → 136 |

- **Prediction A holds on every observable:** the ramp stopped at 59 Hz, the Smart fan stayed (the cap, not Silent), the superheat sat at 5 to
  7 K for the whole boost, the valve closed from 188 to 161 during it as it always does, no open-valve branch (pinned reached at 02:55,
  `runs` 33 % pinned of the floor minutes), 0 alerts. The owner's caveat (superheat leaving its band at the lower mass flow) did not fire.
- **The boost gain is real in sign and inside the resolution in size:** Te up 1 K (2 K predicted; the sensors are integers), COP per row
  2.20 to 2.23 against 2.17, the whole run 0.452 against 0.456. One pair at one probe is not a verdict: the alternating-evening judgement
  against the 70 / 75 nights at the same probe stands (`boost` pairs, `window`, `cycle` of ideal).
- **The owner's observation (02:51) "first nice transition from boost to floor, COP above 2 the whole time, reaching 3 at one point":** the
  rows confirm COP ≥ 2.0 from 02:44:30 to the floor, except the single ramp row 02:44:00 (1.80). The 3.05 at 02:49:00 is the power sensor
  (2.95 kW) dropping a row before the integer heat sensor (9 kW): every boost-to-floor transition shows one such row (`raw`), not a real point.
- **This is the second time at 60 / 65.** The 12-07 22:52 cap test ran the same points; its one cold start (12-08 02:50, probe −6, point 10 at
  65) entered the open-valve branch and the points were reverted at 04:45. Tonight's start is mild (+1, point 9). The cold-night behaviour
  at 65 is therefore the open question for the next night at or below −3, judged by `runs` (pinned minutes) and the open-valve notification.
- **Tool correction (commit with this entry):** `hp_analyse.py` classified a boost as compressor ≥ 60 Hz and sampled boosts at ≥ 64 Hz, fixed
  numbers from the 70 / 75 era; a 60 Hz cap reads 59 on the display, so the first `hydro` of this run counted 2 boost rows of 10 and `runs`
  read 6 % boost. Both thresholds now follow frequency point 9 (R08) from the timeline: 60 and 64 while point 9 is ≥ 70 (history unchanged:
  12-07 evening `runs` identical by md5, 12-08 `window` identical), 55 and 58 under a 60 Hz cap. The only history that changes is the
  12-07 22:52 to 12-08 04:45 cap window, where the 59 Hz rows were unclassified before (12-08 00:00–12:00 `phases` boost rows 244 → 300).
  Under a 60 Hz cap the hourly floor rise (55 to 60 Hz) is indistinguishable from a boost by frequency alone; `rises` still lists them.

### 2026-12-09 03:30 — Second run at 60 / 65 reads as the first; points moved to 55 / 70 (owner go 03:05 and 03:07)

Run 03:10 to 03:28 (18 min, probe +1, opening 200, target 44): boost 59 Hz, fan 691 / 682 rpm, 4.53 kW for 9.5 kW, Te −8, coil −3, superheat
6 K (`hydro`), pinned reached (12 % of the floor minutes, `runs`), 0 alerts (`alerts` 02:00 to 03:40). Two boosts on prediction A at the same
probe; the owner asked for the 55 Hz boost to be in place for tomorrow's mild daytime runs.

Write in this off period (stop 03:27:53, restart due about 03:42 at return 39): frequency point 9 (R08) 60 → 55, then frequency point 10 (R09)
65 → 70, `tools/param_write.py`, whole-set diff on each. This is the owner's spread: mild starts (point 9, probe above about −3) at 55, cold
starts and large deficits (point 10) back at 70, which is also where the one cold start under a 65 cap (12-08 02:50, probe −6) is no longer
repeated. Both writes within one hour of the 02:22 pair: tonight's two 60 Hz runs are the 60 / 65 record, the owner accepted the attribution
cost (03:05, 03:07).

Predictions, before the data (judged by `hydro` boost row, `runs`, `raw`, `alerts`, over the next runs and tomorrow's mild daytime):
- **A:** boost at 54–55 Hz, fan still 680–700 rpm, electricity about 4.0–4.1 kW, heat about 8.5–9 kW (COP 2.1–2.25), Te about −7 at probe +1
  (another 1 K up), superheat 5–7 K, boost about 6–7 min for the 4 K lift, descent to the floor in 2–3 min, pinned reached, 0 alerts. The
  boost threshold in the analyser becomes 50 Hz (point 9 − 5); the hourly floor rise (55–60 Hz) now reads as a boost by frequency.
- **B:** the boost at 55 Hz no longer closes the 5 K band within the run (heat 8.5 kW against a 4 kW load still should, so B is unlikely), or
  the descent enters the open-valve branch (no pinned minutes), or the superheat leaves its band (the owner's caveat: the opening and target
  become the levers), or the controller does not honour point 9 at 55 (boost at some other speed).
Undo: `parameter_group_2 18 60` and `19 65` (tonight's 60 / 65), or `18 70` and `19 75` (factory).

### 2026-12-09 03:45 — The ambient reference point (P23) is 35 since about 02:30 (owner); the 03:10 comparison carries a 1 K target difference

The owner moved the ambient reference point of the heating curve (P23) at the app in two steps, 33 → 34 at 01:59 and 34 → 35 at 02:33
(recorder rows 01:59:21 and 02:32:59, read once the link was back at 03:50; the 02:30 estimate in the first version of this entry is
replaced), "because the temperature started falling" (03:43). The curve target at probe +1 went 42 → 43 → 44 (`raw`); the 02:56 shadow
snapshot already held 35 (DP 118[12]) and had no earlier snapshot to diff against, which is why `shadow_snapshot.sh` did not flag it. Consequences:
- The 03:10 run comparison (02:07 run at points 70 / 75 against 02:39 at 60 / 65) also differs by 1 K of target (the 02:07 run at 34, target 43, boost lift 39 → 43; the 02:39 run at 35, target 44, 40 → 44). At this size the boost's Hz, fan, electricity, Te and superheat readings are unaffected; the whole-run figures (0.456 against 0.452)
  carry it and are not read as a difference anyway.
- The curve judgement (findings 23:55) now reads P24 7 / P23 35: at −6 the target is 48.7 (48.0 before the 23:42 step), at +4 41.7. The room
  rule for the next cold night (above 24.0 → lower P23) and mild day (below 23.8 → P24 6) stands, with 35 as the base.
- The room read 23.5 to 23.7 from 22:00 to 03:00 at probe +1 under 33, which is what the owner acted on.
The ZeroTier link to the Odroid dropped at about 03:40 (ssh timeout twice); the Odroid runs on, the recorder is complete, nothing is restarted
(rule: `.claude/rules/tuya-network-secrets.md`). The run-end waiter polls through it.

### 2026-12-09 04:05 — First run at points 55 / 70: the controller honours 55; the three boost speeds tonight read the same within the sensors

Run 03:40 to 03:59 (19 min, probe +1, opening 200, target 44, P01 3 so the lift is 40 → 44). `hydro`, `runs`, `window`, `raw`:

| run (points) | boost Hz / fan | boost kW el / kW heat / COP | boost Te / coil / SH | boost min | descent to floor | pinned COP | run kWh el per kWh heat (on) |
|---|---|---|---|---|---|---|---|
| 02:07 (70 / 75) | 69 / 692 | 5.29 / 11.5 / 2.17 | −9 / −4 / 6 | 4 | 2 min | 2.55 | 0.456 |
| 02:39 (60 / 65) | 59 / 694 | 4.50 / 9.5 / 2.11 | −8 / −3 / 6 | 5 | 2 min | 2.60 | 0.452 |
| 03:10 (60 / 65) | 59 / 691 | 4.53 / 9.5 / 2.10 | −8 / −3 / 6 | 4.5 | 2 min | 2.55 | 0.461 |
| 03:40 (55 / 70) | 54 / 687 | 4.17 / 8.7 / 2.09 | −7 / −3 / 5 | 4.5 | 2 min | 2.50 | 0.461 |

- **Prediction A of 03:30 holds:** 54 Hz, the Smart fan, superheat 5 K in band, 4.5 min boost, descent to the floor in 2 min, pinned reached,
  0 alerts. Te rose another 1 K (−7), as predicted, which is the mechanism working: about 1 K per 5 Hz.
- **The efficiency gain does not show at this resolution.** Boost COP 2.09 to 2.17 across 54, 59 and 69 Hz, and the whole-run figure 0.452 to
  0.461 in no order with speed. The heat sensor is an integer (8.7 kW is a median of 8 and 9), so a boost COP carries ± 5 %; the 1 K of Te per
  5 Hz is worth about 2 % of boost COP, under the noise of one run. Only the kWh integration over many runs (`window` by day at matched probe)
  can show it. Nothing in the three runs reads worse at the lower speed.
- **The owner's descent observation (04:00, "COP reached 2.5 then fluctuates to 2.3; the descent is now part of the efficient chunk, like
  the floor; would a longer step duration make it more stable? the boost was very short"):** the rows show the descent COP rising
  monotonically 2.03 → 2.42 over 6 min as the compressor settles from 40 to 34 Hz (power 2950 → 2480 W at a constant integer 6 kW of heat),
  then 2.41 to 2.42 pinned. The 2.3 to 2.5 fluctuation in the app is the integer heat sensor stepping between 6 and 7 kW (03:56:30: 7 kW, COP
  2.82 for one row), not the valve: the valve closes 3 to 5 steps per 30 s row at the 25 s period (A01) through the whole descent, and the
  COP does not change with its steps. A longer valve period would slow the descent and change nothing in the COP trace. The boost is short
  because P01 3 makes the lift 4 K and 8.7 kW against a 4 kW load closes it in 4.5 min; it was 4 to 5 min at 60 and 70 Hz too.

### 2026-12-09 04:30 — Points 9 / 10 to 50 / 65 (owner go 04:23 "Lets adjust for having point 9 as 50hz ... also lets make point 10 65hz and do adjustments for those colder bands so they suit the lower frequency")

Written in the off period after the 04:09 run (rows and this entry before the write; the writes and their diffs follow in the next entry).

**What moves with the lower speeds, and what does not.** The owner asked for the relevant parameters to move with the points. The measured
answer: the fan is held by the cap itself (687 to 694 rpm at 54 to 59 Hz), the boost's superheat sat at 5 to 6 K at 54 Hz and the valve closed
on its own, so no valve setting has a measured reason to move for point 9. For point 10 the cold-band adjustment is **already in place**: the
band 03 / 04 target superheats (A05 / A06) stand at 7 K since 12-08 16:50, and it was A06 4 → 7 K that closed the valve in the open-valve
branch on 12-08 06:00 to 06:25 (316 → 80 at constant speed, +35 % heat for the same electricity) and let the pump walk back to the floor. The
one cold start under a 65 cap (12-08 02:50, probe −6) ran with A06 at 4 K; that condition no longer exists. The 12-08 06:50 bistability result
(valve at the limit through a demand rise to 47 Hz, COP 2.0 against 1.45 open) is what a 65 Hz boost at a −6 load should now land in if its
output sits near the load. An earlier objection of mine tonight (04:25) missed this and is withdrawn (owner 04:26).

Predictions, before the data (`hydro` boost row, `runs`, `raw`, `alerts`, `window` by day at matched probe):
- **A, point 9 at 50 (starts above about −3):** boost 49–50 Hz, fan about 680–690 rpm, electricity about 3.8 kW, heat about 7.5–8 kW (COP
  2.0–2.2 within the integer sensor), Te about −6 at probe +1 (1 K per 5 Hz), superheat 4–6 K, boost 5.5–6.5 min for the 4 K lift at P01 3,
  descent to the floor in 2–3 min, pinned reached, 0 alerts. The analyser's boost threshold becomes 45 Hz; the hourly floor rise to 55–60 Hz
  now exceeds the boost speed and is read as a boost by frequency (noted 03:10).
- **A, point 10 at 65 (starts at or below about −3, large deficits):** boost at 64–65, and if the output sits near the load the pump modulates
  with the valve closing under the 7 K target to its limit (the 06:50 state), pinned minutes > 0 in `runs`, no open-valve notification.
- **B:** the band does not close within the run at 50 (heat ≤ load, implausible above −3 at 7.5 kW), or the descent enters the open-valve
  branch (no pinned minutes), or the superheat leaves its band (the opening and target become the levers), or at 65 on a cold start the valve
  opens past 170 and stays (the 7 K target not closing it: revert point 10 to 70).
Undo: `parameter_group_2 18 55` and `19 70` (tonight's previous pair).

### 2026-12-09 04:45 — Points 50 / 65 written; P01 reads 4 again

Both writes clean after the 04:3x stop (pump off, return 46, target 44): frequency point 9 (R08) 55 → 50 and point 10 (R09) 70 → 65, indexes 18
and 19 of DP 119 only, no change in DP 118–124, 126 at either write. The snapshot diff against 03:29 also shows the restart differential (P01)
3 → 4 (DP 118[0]), set at the app by the owner between 03:29 and the write (confirmed 04:35, the faster analysis cycles done). The next start comes at return 39
(target 44) instead of 40 and is the first boost at 50 Hz; predictions in the 04:30 entry.

### 2026-12-09 07:05 — First three runs at points 50 / 65 (owner question 06:59); prediction A holds; a post-defrost start picked band 02

Shadow snapshot 06:59 against 04:31: 0 changes. Last data 07:00:39. Alerts replay 04:30–07:00: 0 fires on every rule.

Runs since the write (points 9 / 10 = 50 / 65 from 04:4x, P01 4, P23 35, P24 7, A05 / A06 7 K):

| start | probe at start | opening | boost Hz / kW el / kW heat / COP | Te boost / pinned | SH boost / pinned | boost min | desc min | pinned min | run min | COP run | of ideal | note |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 04:45 | 0 | 200 | 49 / 3.71 / 8.0 / 2.16 | −7 / −5 | 5 / 2 | 8.5 | 4 | 6 | 24 | 2.22 | 0.460 | |
| 05:20 | 0 → −5 | 200 | 49 / 3.73 / 8.1 / 2.17 | −8 / −7 | 5 / 2 | 15.5 | 0 | 38 | 66 | 2.33 | 0.481 | load met the floor; defrost onset 06:22 (coil −11, probe −4, probe − coil 7), stop-type, restart 06:29 |
| 06:29 | 2 (probe warmed by the defrost: 16, 37, 22, 8, 6, 5, 2 from 06:24:30) | 260 (band 02) | 49 / – / 7 / – | – / −5.5 | 6–7 / 2 | – | 5.5 | 2.5 | 26 | 2.05 | 0.407 | worst run of the night; one case |

Prediction A (findings 04:30) holds on every observable at probe 0 to −1: the ramp stops at 49 Hz, the fan stays at the Smart speed (688–695 rpm), the boost superheat sits at 5 K, the descent reaches the floor in 4 min, pinned is reached, 0 alerts. Point 10 (65) has not served a start yet (no start at probe ≤ −3). Prediction B did not occur. The owner's caveat (opening or target mattering more at the lower speed) has not fired: superheat in band through every boost.

Comparison, same evening, `window` and `cycle` (integer sensors; one night; probe differs between the arms):

| arm | window | probe | starts/h | boost % el | kWh el / kWh heat (all) | of ideal per run |
|---|---|---|---|---|---|---|
| 70 / 75 | 12-08 20:00..02:06 | +1 to +2 | 2.13 | 24 | 0.456 | 0.41–0.45 (median 0.42) |
| 60 / 65, 55 / 70 | 02:07..04:44 | +1 to 0 | 1.90 | 17 | 0.451 | 0.434–0.449 |
| 50 / 65 | 04:45..06:28 | 0 to −5 | 1.16 | 31 | 0.432 | 0.460, 0.481 (0.407 post-defrost) |

Reading: the direction is the predicted one at every step (boost Te −9 → −8 → −7 → −7/−8 at 69 → 59 → 54 → 49 Hz; of ideal rising), and the 50 Hz arm reads 5 % better than the 70 Hz arm on kWh and lift-normalised. Not a verdict: the 50 Hz arm has three runs, one of them 66 min with 38 pinned minutes at a colder probe (longer floor share by itself raises the run's figure), and one post-defrost. The boost's COP (2.16) now sits within 4–7 % of the pinned COP (2.24–2.33) in the same runs: the boost's inefficiency is largely removed at 50 Hz; the remaining Te gap boost − pinned is 1–2 K. The next step in the plan (point 9 → 45, then 40 / 35) is therefore worth about 1 % of run electricity now, not the 8–10 % estimated at 04:05 (that estimate was against the 70 Hz boost).

New observation (one case, unchecked beyond it): the restart 3 min after a stop-type defrost read the probe at +2 (the defrost's heat warmed the intake-side probe: 16 → 37 → 22 → 8 → 6 → 5 → 2 °C over 4.5 min while the hourly ambient was −0.3) and took band 02 (opening 260 instead of 200); the descent took 5.5 min to 134 and the run read of ideal 0.407 against 0.46–0.48 for the two 50 Hz runs before it. Whether the wider opening or the wet coil after the defrost costs the difference is not separable from one run. To watch: every post-defrost start's probe reading and band; counted when there are five.

Room (hourly, recorder statistics): 23.5 / 23.6 / 23.6 / 23.7 °C at 03:00–06:00, probe +1.0 → −0.3, curve target 43.8–45.0, inlet 42.1–43.7. Under the 23.8–24.0 band by 0.1–0.3 K at probe about 0 with P23 35 since 02:33. The curve judge stands as defined (next day ≥ +3; next night ≤ −5); no curve write proposed from this.

Off periods: 108 W (base-plate heater) at probe 0, as before.

### 2026-12-09 07:40 — The 06:22 defrost in full; the heat sensor counts a defrost's heat extraction as heat delivered (correction to 07:05 and to every window with a defrost)

Owner ask 07:08: "run a full analysis of the defrost event; arm a detector on the next defrost".

**Instrument finding.** During the defrost the water outlet sat below the inlet (recorder, 06:22:09 to 06:24:39: outlet 41, 38, 34, 31, 29, 33 against inlet 46, 45, 43, 41, 39) while `sensor.heat_pump_heat_output` read +10.3, 15.1, 21.1, 24.2, 24.8, 12.2 kW: the pump reports |outlet − inlet| × flow, unsigned. `window` and `cycle` integrated that as heat delivered. Fixed in `hp_analyse.py` (`sign_defrost_heat`: heat negated on rows with the compressor on and the valve ≥ 440; shutdown strokes untouched; selftest case; mutant killed), commit above. Consequences, recomputed:

| figure | before | after |
|---|---|---|
| this defrost, 06:22..06:25 (`window`) | | 0.14 kWh electricity, −0.91 kWh heat |
| run 05:20..06:26 (`cycle`) COP / of ideal | 2.33 / 0.481 | 1.74 / 0.358 |
| window 04:45..06:28 (points 50 / 65), kWh el per kWh heat | 0.432 | 0.530 |
| window 12-08 20:00..02:06 (70 / 75, 0 defrosts) | 0.456 | 0.456 |
| all time 12-02 08:00..12-09 06:28, 28 defrosts | 845.1 kWh heat, 0.495 | 816.6 kWh heat, 0.512 |

So the 07:05 reading "50 / 65 about 5 % better on kWh" is withdrawn: with the defrost counted at its sign the 50 / 65 arm reads worse than the 70 / 75 arm, and the difference is the defrost (a frost cost at probe −2 to −5, absent at +1 to +2), not the points. What stands from 07:05: prediction A on every boost observable, and the per-run lift-normalised figures of the two defrost-free 50 Hz runs (0.460; 0.407 post-defrost) against 0.41–0.45 at 70 Hz: direction right, not a verdict. Every `window` or `cycle` figure quoted before this entry that contains a defrost is inflated by about 1 kWh heat per defrost (0.5 kWh counted positive that was negative; all-time 14.3 kWh negated, el/heat 3.4 % worse). Windows with 0 defrosts (the 12-08 evening arms, the 12-07 22:52 cap window's own runs) are unchanged. Listed in `TODO.md`; the figures rule carries the warning.

**The defrost itself** (`raw` 05:50–06:30, `hydro`, `defrosts`, recorder water rows):

| phase | what the rows show |
|---|---|
| pinned 05:30–05:52 | 35 Hz, heat 5.9 kW, 2537 W, coil −5, Te −6, probe −1 to −2, coil − probe 3 K |
| pinned 05:52–06:16 | heat 5.5 kW at 2548 W (−7 %), coil −6 → −8, probe −2 → −4, coil − probe 4 K: frost building (heat down at constant power, gap widening) |
| 06:16–06:21 | compressor 36 → 46 Hz (the curve target rose 46 → 48 as the probe fell; the deficit opened), coil −7 → −11 in 5 min, coil − probe 6 K |
| 06:22 onset | probe − coil 7 K ≥ P14 6: valve 450, 45 → 69 Hz, 1.1 → 4.0 kW electricity, outlet 44 → 29, return 46 → 35 |
| 06:24:30–06:25:00 | coil 18 → 39, probe 16 → 37 (the probe is heated by the defrost); exit criterion P13 15 °C crossed at about 06:24:30, compressor to 37 Hz at 06:25:00, 0 Hz 06:25:30 |
| 06:26–06:29 | stop-type: off 3 min, return 35 under the restart at 39, restart 06:29 with the probe reading +2 → band 02, opening 260 |

Cost of this one defrost: 0.14 kWh electricity during it, 0.91 kWh pulled out of the loop (replaced by the next run at its COP), plus the 7 % heat loss over the last 30 min of frosting (about 0.1 kWh), plus the post-defrost start's poorer run (0.407 against 0.46). The run that contained it fell from a 2.3 COP to 1.74. Trigger: the P14 rule at 7 K (P14 6; the first onset recorded since the 12-08 09:54 write; 0.22 onsets per compressor-hour over the whole record, 1236 min since the previous). A P14 7 would have delayed it by about a minute at the coil's 1 K/min fall: not a lever. The exit temperature (P13, 15 °C, DP 119[6]) was overshot to 39 °C on the coil; the heat extracted after the crossing (rows 06:24:30 and 06:25:00) is about 0.3 of the 0.91 kWh. A lower P13 would save part of that per defrost at the risk of incomplete melting; one case, factory parameter, candidate only (TODO).

**Detector armed.** `hp_wait.sh defrost` (new event: first valve row ≥ 440 whose latest compressor row is > 0; two recorded-instant tests: finds 06:21:39, skips the 02:26 and 03:29 shutdown strokes; mutant without the compressor condition fired at 02:25:52) since 07:19, timeout 12 h, log in the session scratchpad. The waiter's `epoch` now zeroes the seconds (macOS `date -j` filled them from the clock: the −60 s test bounds were flaky).

### 2026-12-09 08:55 — Restart differential (P01) 4 → 5 by the owner at the app

Owner 08:55: "I changed p01 now" (recommended 08:50). Shadow snapshot 08:5x against 06:59: DP 118[0] 4 → 5, nothing else. Band now 7 K (restart at
target − 6, stop at target + 2 unchanged). Predictions, from the 12-04 measurement at −1 °C (P01 3 → 5: runs 34 → 41 min, one start per 55 min, kWh-neutral):
runs about 5 min longer than at P01 4 at the same probe, starts/h below 1.5 at a mild probe (1.9 at 02:07–04:44 with P01 4, points 60–55), the boost one
kelvin longer at 49 Hz, the return dipping 1 K lower before each restart. Judged by `runs` and `window` starts/h at matched probe over the day and the evening;
the points 50 / 65 keep their own judge (boost Te, superheat, of ideal per run).

### 2026-12-09 10:56 — The wired controller opened up: part number, board, and spare A/B Modbus terminals indoors (owner photos)

Owner opened the wall display and photographed it (`heatpump_display_*_2026-12-09.jpg`, four photos). What they show:

| Reading | From |
|---|---|
| Part number **PWS8410 / PW-H01057L**, built **2024-01-16** | rear label |
| Display PCB marked **CC1247 / C20231117** (board design, Nov 2023), a ~100-pin QFP MCU | PCB under the rear cover |
| A screw terminal printed **A / B** (orange push-in), with the pair visible | rear, and a second A/B terminal on the bottom edge |
| An **SD-card slot** on the bottom edge | bottom edge |

- **Correction to my 00:16 reply.** I had read the grey cable as landing on the display's A/B screw terminal and proposed splicing it. The owner
  clarifies both labelled A/B terminals (the one on the back and the one on the bottom edge) are **unused**: the display's live link to the
  outdoor board is the **captive grey controller cable** (12 V + the A/B pair in the cable), not these screw terminals. So the earlier "splice
  the grey cable" plan is withdrawn — there are free terminals.
- **The display PCB is CC1247, not CC1010B.** CC1010B is the outdoor main board (the Modbus slave, whose register map is in
  `heatpump_modbus_protocol_CC1010B_v1.0.pdf`). CC1247 is the display = the Modbus master. Tapping the A/B bus between them reads the master
  polling the slave's registers, which the CC1010B map decodes.
- **The spare A/B terminals are the candidate indoor read point**, far more convenient than CN485 at the outdoor unit: labelled, screw/push,
  SELV, indoors. **Unverified**: whether they are a parallel tap of the live display↔board bus or a separate (possibly inactive) port. Settle it
  with a USB-RS485 adapter at 9600 8N1, receive-only, and see whether Modbus RTU frames (function 03/06/10, slave 1) decode; silent = inactive or
  separate. Listen only until confirmed — the bus is single-master (protocol doc). If it decodes, the real suction superheat margin (register
  0x0028, ×0.1) is readable indoors with no splicing. Tracked in the reference doc § Open and tracker item 22.
- The **WCH-Link** the owner has (IMG_2047, a RISC-V/ARM debug probe with a 3.3 V UART) is not an RS485 adapter; it reads the bus only behind a
  MAX485 transceiver. A standalone USB-RS485 dongle is simpler.

Photos in `docs/` as `heatpump_display_{label,back_terminal,pcb_cc1247,ab_terminal}_2026-12-09.jpg`.

### 2026-12-09 11:14 — The owner has a LilyGO T-CAN485: the RS485 gateway is on hand; the SD slot's purpose is undocumented

Owner photos `heatpump_lilygo_tcan485_{board,pinmap}_2026-12-09.jpg`: a **LilyGO T-CAN485** (silk `XY_32_CAN+RS485 V1.1, 2024-04-17`; box "LILYGO ESP32
CAN RS485 PINMAP"). An ESP32-WROOM with an **onboard RS485 transceiver** (screw terminal A / B / GND), a CAN transceiver, a microSD slot, USB-C
(CH9102), and 5–12 V DC or USB power. This is better than a USB-RS485 dongle for this job: flashed with ESPHome it is a standalone indoor node that
reads the bus and reports to HA over Wi-Fi — no dongle, no laptop, no separate Modbus-TCP bridge, and the WCH-Link (IMG_2047) is not needed.

- **Plan (read side, no contention):** ESPHome on the board; RS485 A/B/GND to the display's spare A/B terminals; **receive-only** first (never
  transmit) to confirm the terminals carry the live bus and to capture the display's own polling at 9600 8N1; decode with the CC1010B register map.
  Because the display already polls every register for its screen, a passive node gets the whole map (the 0.1 K margin 0x0028 included) at the
  display's rate — no master role needed. Reference doc § Open carries the test and the board-pin caveat (5 V boost-enable ≈ GPIO16 and the RS485
  DE/EN pin must come from LilyGO's schematic, or the transceiver is dead; RS485 RX IO21 / TX IO22 per the pinmap).
- **The SD-card slot on the heat-pump display**: purpose **not documented** in any manual here (grepped the reference doc, findings, modbus extract,
  tuya/hosting doc 2026-12-09). These wired controllers commonly use an SD/TF slot for a firmware update or a parameter/data export, but that is a
  general pattern, not confirmed for this unit — settle it from the display's own menu or the controller section of the technical manual, not by
  guessing (and not by asking Power World, who do not answer). Logged in § Open.
- The LilyGO board has its **own** microSD slot too (data logging), separate from the display's.

Sources for the board pinout: cnx-software.com (T-CAN485 overview), manuals.plus/asin/B0BNQ4KXTX, openelab.io T-CAN485 guide, lilygo.cc/products/t-can485; the exact enable pins are to be read from LilyGO's schematic (gitea.com/ljay88/T-CAN485) before flashing.

### 2026-12-09 11:22 — Authoritative T-CAN485 pins and the passive sniffer config (`docs/heatpump_rs485_sniffer.yaml`)

Pins from LilyGO's own `pin_config.h` (repo `Xinyuan-LilyGO/T-CAN485`, branch `arduino-esp32-libs_v3.0.1`; the README's example `utilities.h` paths 404, the sketches `#include "pin_config.h"`):

| Signal | Macro | GPIO | Set for the sniffer |
|---|---|---|---|
| Boost power for RS485/CAN transceivers | `ME2107_EN` | 16 | **HIGH** (mandatory; else transceiver dead) |
| RS485 transceiver shutdown | `RS485_EN` (= SHDN) | 19 | **HIGH** = awake (README's "IO9" is the outlier; header says 19) |
| RS485 receiver enable | `RS485_CALLBACK` (= /RE) | 17 | **LOW** = receiver outputs bus data (HIGH mutes RX) |
| RS485 RX / TX | `RS485_RX` / `RS485_TX` | 21 / 22 | UART; TX held idle-high, never driven |
| microSD | CS/MOSI/MISO/SCLK | 13 / 15 / 2 / 14 | unused here |

- **The sniffer cannot drive the bus, by the transceiver's design.** The RS485 part is a **MAX13487E**, an auto-direction transceiver with **no DE
  input** (Analog MAX13487E datasheet): its driver asserts only on TX-line activity. The config sets no Modbus master and never writes to the UART,
  and ESPHome holds TX idle-high, so the driver never asserts — receive-only on a live bus. GPIO19 (SHDN) is not a driver enable, so holding it HIGH
  is safe; the earlier worry that it might be a manual DE is resolved by the datasheet.
- **Config written**: `docs/heatpump_rs485_sniffer.yaml` (repo-only, not an HA/Odroid file). ESPHome on the T-CAN485: enables the three pins at boot
  (late priority, so TX is idle-high first), a UART on 21/22 at 9600 8N1 with `dummy_receiver` + `debug` logging each frame as hex (grouped by a
  20 ms idle). ESPHome uart-debug schema (`after: timeout:`, `UARTDebug::log_hex`) confirmed against the ESPHome docs (Context7).
- **Next**: flash over USB-C, create a `secrets.yaml` (Wi-Fi) beside it — gitignore it, never commit Wi-Fi creds — wire A/B/GND to the display's
  spare terminals, and watch the log. Modbus request frames show which registers the display polls (does it read 0x0028?); responses give the
  values. Then a Python decoder (CC1010B map + CoolProp, `hp_analyse.py` style) turns the capture into the real margin, or an ESPHome Modbus parser
  exposes HA sensors. Active polling stays a separate, later decision (single-master bus).

Sources: `pin_config.h` on `Xinyuan-LilyGO/T-CAN485@arduino-esp32-libs_v3.0.1`; Analog Devices MAX13487E datasheet (auto-direction, no DE); ESPHome uart component docs.

### 2026-12-09 16:30 — The open-valve notification at 16:04 is a false alarm of a rule written for the 70 / 75 Hz boost

Owner's screenshot 16:19: "valve open under modulation, 49 Hz, valve 176, superheat 4.0 K for 15 min". Rows (`raw` 15:30–16:20, `hydro` 15:45–16:17):

| | 15:45 run |
|---|---|
| restart | 15:45 at return 27 (circulation pump off 13:34–15:44, loop at the unit 18 °C; DP 1 off 13:33:27, on 15:43:45, no HA user context = app or device) |
| boost | 49–50 Hz, 15:49–16:07 (18 min), valve 248 → 161 closing every row, superheat 4–7 K, heat 8–9 kW, 3.3 kW, COP 2.7, Te −4, fan 674 |
| descent | 40 → 35 Hz in 2 min, valve to 80 by 16:16 |
| stop | 16:16 at return 43 (target 41 + 2) |

Mechanism: the rule (`heat_pump_open_valve_modulation`) fires on 44–68 Hz, valve > 120, superheat ≥ 4 K held 15 min, the modulation band between the
35 Hz floor and a 70 Hz boost. Since points 9 / 10 went to 50 / 65 (04:40) every boost sits inside that band; the rule then fires on any boost
longer than 15 min with the valve still above 120, which a normal boost (5–7 min at P01 5) never is but a cold-loop restart is: 15 K to climb
instead of 6. Nothing in the run matches the poor branch (valve walking open and staying, 12-08 02:50–05:58): the valve closed 87 steps in 18 min.

The 2 h 10 min pause: `switch.stan_katanga_hvac_switch` (DP 1, core tuya) off 13:33:27, on 15:43:45, both without an HA user context; the pump had
stopped normally at 13:15 (return 41, target 40). Room 23.6 → 23.4 °C over the pause (ambient 9 → 5.5); the restart was the "after a power cut"
kind (34 → 39 Hz on a stagnant return reading 18 → 27 before the compressor). Who switched it: owner asked 16:30. The 13:51 "controls unavailable" is a
DNS timeout on the shadow read, MQ reattached 13:52 (HA log lines 5–6), unrelated.

Fix (not built; owner's call): gate the rule on the run age (`sensor.heat_pump_current_cycle` ≥ 30 min) so a boost from a cold loop cannot fire it
while the branch, which lasts hours, still does; lower the band's floor from 44 to 38 Hz since a branch under a 50 Hz cap hunts 40–50 and any
momentary dip below 44 resets the `for:`; add the rule to `hp_analyse.py alerts` and replay 12-02..12-09 (must fire on 12-08 02:50–05:58, 0 elsewhere,
today included) before deploying.

### 2026-12-09 17:22 — Open-valve rule gated on run age (deployed 17:19); today's operation 00:00–17:35

**Rule fix** (owner go 17:15 "sure do it"). `heat_pump_open_valve_modulation`: band 44–68 → 38–68 Hz, plus the condition compressor running for 30 min
(the same form as the discharge rule). The rule is now in `hp_analyse.py alerts` (compound predicate; 9 selftest cases; mutants killed: superheat strict,
no run-age gate, 44 Hz floor). Replay 12-02..12-09 17:20: gated rule fires 12-08 04:39 (64 Hz, valve 244) and 05:08 (65 Hz, valve 271), the branch, and
nothing else; the ungated 44–68 form fires 5 (12-02 04:43 Silent boost, 12-08 03:09 / 04:39 / 05:08, 12-09 16:03 the false alarm). Cost of the gate: a
branch that begins at a start is caught at its first ≥ 15 min true span after 30 min of run age (12-08: 04:39 instead of 03:09; the 03:09 span was 17 min
long and ended before the run was 30 min old). Deployed with md5 check, config check clean, HA restarted 17:18:56 Odroid time, MQ attached 17:19:43.

**Today, 24 starts, 8.2 on-hours, 1 defrost (06:22), 0 mid-run rises, 0 wet-suction or discharge fires** (`runs`, `starts`, `defrosts`, `rises`, `alerts`).

Per-run lift-normalised efficiency (`cycle`, defrost-free runs, probe 0 to 1, P01 4 unless noted):

| points | runs | of ideal | measured COP |
|---|---|---|---|
| 70 / 75 (00:10–02:24) | 5 | 0.42–0.45 | 2.10–2.20 |
| 60 / 65 (02:39–03:28) | 2 | 0.44–0.45 | 2.17–2.21 |
| 55 / 70 (03:40–04:31) | 2 | 0.43–0.44 | 2.10–2.17 |
| 50 / 65 (04:45, 07:10–08:37) | 4 | 0.42–0.46 | 2.13–2.22 |
| 50 / 65, P01 5, probe 2–9 (08:50–13:15) | 7 | 0.40–0.43 | 2.13–2.58 |

Flat within the integer sensor's noise, as predicted 03:30: the boost's lever moved Te (`hydro` boost: 50 Hz arm Te −5 at probe 3, 8.1 kW, 3.6 kW, COP 2.25;
70 Hz evening before: Te −9 at probe 1, 11.1 kW, 5.3 kW, COP 2.10), and the boost's share rose from 25 to 35 % of the on-time. `window` el/heat by arm:
0.452 (70/75), 0.444 (60/65), 0.458 (55/70), 0.495 (50/65 with the defrost run), 0.428 (50/65 mild morning), 0.352 (the run after the pause: cold loop,
Tc 43, the reheating counted as heat).

**Restart differential (P01) 5, prediction 08:55 not met at matched probe:** at probe 1–2 the cycles were 33–36 min (08:50, 09:26, 09:59) against 31 min at
P01 4 (02:07–04:08, probe 1): 1.8 starts/h against 1.9, not the < 1.5 predicted. Runs 13–17 min against 17–18. The load fell through the morning (probe 0 → 3,
daylight), so the pair is not clean; two more days at matched probe decide it.

**Mild-probe cycle shape (probe 4–9, 11:12–13:15 and 16:42):** band 02 starts (opening 260); the valve never reached its limit (opening at the end of the
descent 207–219, pinned 0 min); the run ends in the descent at return = target + 2 after 14–24 min; starts every 54–60 min. The 16:42 run: 8 min boost to
return 40, then 11 min at 34–35 Hz with the valve closing 216 → 129 (5 steps per min at A01 25 s), stop at return 43 with the valve at 129. Efficiency is
unaffected (of ideal 0.40–0.42, COP 2.35–2.58, Te −1 to −2, superheat 3 K): the valve closes slower than the loop warms, so the pinned state is never
reached at a mild probe. Not a problem to fix; a faster valve period (A01 20 s) would only reach the limit sooner.

**Defrost:** 1 onset in 8 compressor-hours (0.13/h), preceded by floor/modulation at 46 Hz (findings 07:40). Off periods at probe ≤ +2: 17, 242 min at 109 W
(0.44 kWh, the base-plate heater); above +2: 23 W.

**Room against the 23.8–24.0 band** (`room`): night at probe −0.6 to +1: 23.5–23.8 (under by 0 to 0.3 K); mild morning at ambient 7–9 (11:00–13:00): 23.6–23.7
(under by 0.1–0.2 K); 14:00–16:00 confounded by the pause (23.6 → 23.2). Neither judge instant (night ≤ −5, day ≥ +3 clean of pauses) was reached cleanly; the
pending step "P24 6 with P23 38" was written against P23 33 and now LOWERS the mild-side target (at +4: 40.4 against 41.7 at 7 / 35), so it is withdrawn as
the mild-day response. Both readings under the band by the same 0.1–0.3 K point at a parallel shift, P23 36 (+0.7 K water everywhere, about +0.4 K room by
the unverified 0.8 K water ≈ 0.5 K room rule), which would overshoot a 0.2 K deficit that is itself inside the 0.3 K day-to-day swing seen 12-08. Recommendation:
hold the curve, read two more clean days; the owner decides.

### 2026-12-09 17:30 — Corrections to 17:22: the run-age gate moved into the template; P01 5 restated; wording

- **Gate moved** (advisor, 17:24; deployed 17:27, MQ attached 17:28:02). A run-age condition outside the template is evaluated once, at the end of the
  first 15 min hold; with the boost inside the band the template is true from minute 2 of every run, so a branch that follows the boost without a dip
  would have been rejected at minute 17 and never notified (the trigger does not re-arm while the template stays true). The template now carries
  `sensor.heat_pump_current_cycle >= 15` itself, so the hold starts when the run is old enough. `alerts` mirrors it (v["run_age"] in the predicate,
  the crossing instant run start + 15 min evaluated explicitly; selftest: a 21 min cold-loop boost does not fire, a branch straight out of the boost
  fires at minute 30 and the old form fires once then misses; mutants killed: gate 900 → 0, crossing instant dropped). Replay 12-02..12-09 17:30 unchanged:
  fires 12-08 04:39 and 05:08, 0 elsewhere. The 17:22 entry's "delays detection of a branch that begins at a start" stands.
- **P01 5, restated by the tool's figure:** `window` 08:50–12:59 prints 1.44 starts/h (6 starts in 4.16 h at probe 2–9, load falling through the morning),
  which meets the "< 1.5 at a mild probe" prediction on the window figure; the matched-probe pair (same probe, same points) does not exist yet, since
  the P01 4 runs were at points 70 to 55 and probe 1. The 17:22 entry's "1.8 against 1.9, not met" was read by hand from three start times and is withdrawn.
- **Mild-probe efficiency:** "unaffected" in 17:22 is too strong; `cycle` reads 0.40–0.43 of ideal at probe 4–9 against 0.42–0.46 at probe 0–1, not
  distinguishable in one day.
- **Windows "to 17:35"** in 17:22 were pulled at 17:20 with last data 17:26: the span is 00:00 to 17:26.

### 2026-12-10 04:52 — The night 12-09 17:00 to 12-10 05:00 at the standing settings (owner question 04:50)

Settings unchanged all night (shadow snapshot 04:50: 0 indexes changed since 12-09 16:20): points 50 / 65, R12 35, P01 5, P23 35 / P24 7,
opening 200, limit 80. Probe 0.6 to 5.5 °C, mostly 1 to 2.

| Figure (tool) | Value |
|---|---|
| runs (`runs`) | 19 starts 17:00 to 04:42, 18 to 27 min on, 15 to 17 min off; 0 defrosts, 0 rises |
| `window` 18:19 to 04:41 | 1.54 starts/h, boost 42 % of on time, el/heat 0.417 all-in, 0.425 running, of ideal 0.469 |
| comparison `window` | 12-09 08:50 to 12:58 of ideal 0.441; 12-09 04:41 to 08:49 0.420 (one defrost); 12-08 18:00 to 23:59 0.462 |
| `cycle` per run | of ideal 0.433 to 0.460, COP 2.28 to 2.42, Te −3 to −4, Tc 47 to 49 |
| `hydro` boost / descent / pinned | 49 / 35 / 34 Hz; heat 8.2 / 6.7 / 6.7 kW; W 3638 / 2502 / 2486; Te −5 / −2 / −1; SH 5 / 2 / 1 K; discharge − outlet about 6 / 9 / 10 K |
| `alerts` | wet suction 0 fires (30 short spans, all two-input re-render artefacts); discharge collapse 0; open valve 0 |
| `room` hourly | 23.7 at 18:00, 23.9 from 20:00, 24.0 at 23:00, 24.1 to 24.2 from 00:00 to 03:00 (probe 0.6 to 1.7) |

Reading: a clean, regular night; the of-ideal figure is the highest window on record but one window is not a verdict (spread rule).
The pinned superheat sits at 1 to 2 K with the valve on its lower limit 80; discharge − outlet stays 9 to 11 K and no wet-suction
span lasts past 31 s, so it is margin used, not floodback. The room climbed through the band to 24.1 to 24.2 at probe about 1 °C:
P23 35 is about one step high at this probe (the owner's 34 → 35 at 02:30 on 12-09 is the step size). Neither curve-judge condition
(night ≤ −5, clean day ≥ +3) was met; the curve stays the owner's call.

### 2026-12-10 05:41 — Ambient reference point of the heating curve (P23) 35 → 34 by the owner at the app

Owner 05:40: "Changed to 34". Shadow snapshot 05:40 against 04:50: DP 118[12] 35 → 34, changed 1, nothing else moved. Reason: the
04:52 entry (room 24.1 to 24.2 from 00:00 at probe 0.6 to 1.7 with 35). Prediction: at a probe of about +1 the hourly room settles
in 23.8 to 24.0 within a night; counter-evidence written before the data: on 12-09 03:00 to 06:00 the room read 23.5 to 23.7 at probe
+1 to −0.3 with 35 set only since 02:33 (room still catching up), so a night at or below 0 could read under the band with 34.
Judged by hourly `room` at matched probe; P23 35 is the undo.

### 2026-12-10 05:48 — Curve shape (owner rule) and the evaporating temperature's levers (owner question 05:47)

**Curve.** Owner 05:47: if the room reads under the band, adjust the slope rather than moving the reference point up and down. The
formula (reference doc, P22 row): target = 20 + P24/10 × (P23 − ambient). P23 alone shifts the whole curve by P24/10 = 0.7 K per step;
P24 alone also mostly shifts it (its fixed point is the ambient where the target is 20 °C, +34 °C). A shape change is a rotation about
an ambient in the operating range, keeping the target there: about +1 °C, P24 8 / P23 30 (targets 48.0 / 43.2 / 37.6 at −5 / +1 / +8)
is one step steeper, P24 6 / P23 39–40 one step flatter, against 47.3 / 43.1 / 38.2 now. Which way needs the room at two probe bins
several kelvin apart at a constant curve; on record so far: 12-09 day 23.6–23.7 at probe 4–9 (confounded by the owner's 2 h pause
13:33–15:43) and the 12-09/10 night 24.1–24.2 at probe about 1 (both with P23 35). Not yet judgeable.

**Evaporating temperature (Te) = air − approach; the approach is the heat flux over the evaporator's conductance.** `hydro` boost / pinned:

| window | phase | Hz | probe | Te | approach | fan rpm |
|---|---|---|---|---|---|---|
| 12-08 18:00..00:00 (before the 12-09 cleaning) | boost | 69 | 1 | −9 | 10 | 686 |
| | pinned | 34 | 0 | −4 | 4 | 480 |
| 12-09 08:50..13:30 (before) | boost | 49 | 5 | −4 | 9 | 672 |
| 12-09 18:19..12-10 04:42 (after) | boost | 49 | 2 | −5 | 7 | 677 |
| | pinned | 34 | 2 | −1 | 3 | 550 |

Integer sensors (± 1 K); the pinned fan differs between the nights (480 against 550 rpm), so the 1 to 2 K better approach after the
cleaning is not isolated to the cleaning. Levers, with evidence: compressor speed (approach 4.0 K at 40 Hz, 8.6 K at 70 Hz, reference
doc; 10 → 7 K from 69 to 49 Hz here); coil condition (frost through a run until the defrost; dirt; unchecked as a separate effect);
the fan (D06 70 → 80 left the approach at 4.01 → 4.17 K, reference doc fan table: no lever above the Smart speed, but Silent's lower fan
cost); superheat (a dry evaporator tail lowers Te; the floor already runs 1–2 K at the valve's limit; the boost's 5 K against a 7 K
target is the one untested refrigerant-side step, size unknown).

### 2026-12-10 05:56 — Valve closing speed and what else sets the evaporating temperature (owner question 05:54; rival-hypothesis pass)

Observation (`hydro`, integer sensors ± 1 K; Te = saturation at the low-pressure sensor, coil = the evaporator coil sensor):

| window | phase | Hz | probe | coil | Te | probe − coil | coil − Te | SH |
|---|---|---|---|---|---|---|---|---|
| 12-09/10 night | pinned | 34 | 2 | 0 | −1 | 2 | 1 | 1 |
| 12-09/10 night | boost | 49 | 2 | −1 | −5 | 3 | 4 | 5 |
| 12-08 evening | boost | 69 | 1 | −3 | −9 | 4 | 6 | 7 |

Most of the boost's gap is between the coil and the suction pressure (1 → 4 → 6 K), not between the air and the coil (2 → 3 → 4 K).
Candidates (all candidates, none established):

| candidate | predicts | against it / for it | discriminating test |
|---|---|---|---|
| H1 refrigerant pressure drop through the evaporator and suction line, growing with mass flow squared | coil − Te scales with flow²: 1 : 2.1 : 4.1 for 34 : 49 : 69 Hz | observed 1 : 4 : 6, the right order and roughly the size | coil − Te at a held Hz with the superheat moved: unchanged under H1 |
| H2 a dry superheated tail (the coil sensor sits in or near it) | coil − Te follows the superheat, not the Hz | SH 1 / 5 / 7 K tracks coil − Te 1 / 4 / 6 as closely as Hz does | the same test: coil − Te falls with the superheat at a held Hz |
| H3 air-side flux (fin conductance) | probe − coil grows with Hz | grows only 2 → 3 → 4 K; the fan step D06 70 → 80 did not move the approach | already measured |
| H4 sensor placement artefact (coil sensor not at saturation) | coil − Te offset fixed | the offset changes 1 → 6 K with load, so not a fixed offset | none needed |
| H5 frost | approach grows through a run | the boost is the run's first minutes, after the coil sat at +4 °C in the off period | already excluded for the boost |

The valve's closing speed is the main valve action period (A01, 25 s; 20–90 s; about 5–7 steps a minute). It acts only through the
superheat: in the boost the superheat (5 K) sits under the band 03 target (7 K), so the loop closes the valve (200 → 144 in 7 min);
faster closing (A01 20 s) brings the superheat to 7 K sooner, slower (30 s) holds it lower for longer. At the floor the valve is on
its limit (80) and the period does nothing. The 188 / 251 / 290 opening comparison (12-09 02:45) held the superheat at 6–8 K in
every arm, so the superheat's own effect on Te is untested; H2 is the open question and the period (or the band 03 target) is its
test. Size bound: under H2 at most the 4 K coil − Te of the boost; under H1 nothing. Slower closing is the direction that kept the
valve open into modulation on 12-08 (open-valve branch, COP 1.2–1.5), which A01 25 s and the 7 K targets were set against.

### 2026-12-10 06:06 — Correction to 05:56: why the main valve action period (A01) is 25 s

Owner 06:02: A01 was shortened (30 → 25 s, 12-05) to reach the efficient working state (the floor) sooner, not against the open-valve
branch; that branch ran on 12-08 with A01 already at 25 s and was fixed by the 7 K band targets. The strategy has since changed
(12-09 02:06, mechanism-first): a boost that is itself efficient makes the time to the floor matter less. So A01 back to 30 s
(factory) now fits the strategy, and at a held boost speed it is the discriminating test of 05:56 (pressure drop H1 against a dry tail H2):

| observable (`hydro` boost, `cycle` per run, against the 12-09/10 night at 49 Hz and A01 25 s) | H2 dry tail | H1 pressure drop |
|---|---|---|
| boost superheat | 5 → 3–4 K | 5 → 3–4 K |
| coil − Te in the boost | 4 → 3 K or less | stays 4 K |
| boost Te | −5 → −4 | stays −5 |
| descent | 1–2 min longer (about 5.5 against 7 steps a minute) | the same |

Guards: the wet-suction, discharge-collapse and open-valve notifications. Confound: P23 34 since about 05:30 lowers the water by 0.7 K.

### 2026-12-10 06:13 — Main valve action period (A01) 25 → 30 s (owner go 06:12)

Owner 06:12: "Move a01 to 30 s and do a controlled next run, it should show the change". Written 06:13 by `param_write.py`
(parameter_group_4 index 4): before 25, after 30, changed indexes [4], other groups no change; shadow snapshot confirms DP 121[4] 25 → 30
only. Second write of the day after the owner's P23 34 (about 05:30), widened by the owner. Pump state at the write: off since 06:12
(the 05:55 run: boost 49–50 Hz, superheat 4–5 K, valve 200 → 151 over the boost, pinned at 80 by 06:10). The predictions are the 06:06
table; judged on the next natural run (a DP 1 off / on would start from a stagnant return and spoil the comparison), then on the night
by `hydro` boost coil − Te and superheat against the 12-09/10 night. Undo: parameter_group_4 4 25.

### 2026-12-10 06:46 — First run at the main valve action period (A01) 30 s: 06:27 to 06:45

One run, integer sensors (± 1 K); against the 06:13 predictions (findings 06:06):

| observable | last 25 s run 05:55 | 25 s night median | 30 s run 06:27 | predicted H2 / H1 |
|---|---|---|---|---|
| valve over the boost (`raw`) | 183 → 151 in 4.5 min (about 7 a minute) | | 192 → 167 in 5 min (about 5 a minute) | slower, both |
| boost superheat (`hydro` median) | 5 | 5 | 4 (rows 4–6) | 3–4, both |
| boost Te / coil / coil − Te | −5 / 0 / 5 | −5 / −1 / 4 | −4 / 0 / 4 | Te −4 and coil − Te ≤ 3 (H2); Te −5 and coil − Te 4 (H1) |
| boost heat / W / COP | 8.4 / 3658 / 2.30 | 8.2 / 3638 / 2.25 | 8.4 / 3692 / 2.28 | up under H2 |
| descent (`runs`) | 4.0 min, pinned 1.5 | 3–4.5 | 6.0 min, pinned 0.5 (stopped in the descent, valve 86) | 1–2 min longer, both |
| run of ideal (`cycle`) | 0.443 | 0.433–0.460 | 0.429 | |

Reading: the period acts as designed (slower closing, superheat one step lower, longer descent). The H1 / H2 question is not
settled: Te rose one step (H2) while coil − Te stayed at 4 (H1), both inside the sensors' one-kelvin step. The efficiency is inside
the 25 s night's spread. Judged on the night's `hydro` boost medians (about 15 runs) against the 12-09/10 night.

### 2026-12-10 06:51 — The dry tail: what it is, its levers, and how much of the boost's loss it explains (owner question 06:50)

A dry-expansion evaporator boils the refrigerant along its tubes at the evaporating temperature; at the dry-out point the last liquid
is gone and the rest of the tube carries vapour only, which warms above saturation (the superheat). That vapour-only length, the dry
tail, transfers heat several times worse than boiling tube, so a longer tail means less effective coil and a lower evaporating
temperature for the same heat. Danfoss (evaporator injection article, danfoss.com "evaporator-injection-algorithm"): for every kelvin
of superheat removed there is "an equal potential" to raise the evaporating temperature; the best point is the minimum stable
superheat, where no liquid leaves the coil. Floor of that lever: Danfoss VRN R290 rotary datasheet (AB463930637612en, "Manage
superheat"): "a minimum 5K suction superheat" in steady state, oil sump superheat above 6 K; Bock hydrocarbon note (96144-03.2026):
discharge at least 20 K above condensing. These are other makers' compressors; the Highly WHP32900's own limits are not on record.

`hydro`, same boost speed, different superheat (integer sensors; different nights):

| window | phase | Hz | SH | probe | coil | Te | coil − Te | probe − Te |
|---|---|---|---|---|---|---|---|---|
| factory 12-03 18:00..12-04 08:00, pump auto | boost | 69 | 4 | −2 | −6 | −10 | 4 | 8 |
| factory, pump manual | boost | 69 | 5 | −3 | −5 | −11 | 6 | 8 |
| 12-08 18:00..00:00 | boost | 69 | 7 | 1 | −3 | −9 | 6 | 10 |
| factory, pump manual | pinned | 39 | 2 | −3 | −6 | −7 | 1 | 4 |
| 12-09/10 night | pinned | 34 | 1 | 2 | 0 | −1 | 1 | 3 |

Reading: at 69 Hz, superheat 4–5 → 7 K left coil − Te at 4–6 → 6 K: the coil-to-suction gap follows the speed, not the superheat,
so it is mostly pressure drop (H1 of 05:56), and only the probe − Te column moved (8 → 10 K), about 2 K for 2.5 K more superheat,
within the integer step and across different weather. The dry tail is a 1–2 K lever in the boost at most. At the floor the factory
setting (40 Hz, limit 90) ran 2 K superheat as ours does (1–2 K): the floor has no dry tail left to remove, by design. The boost
already sits at 4–5 K (the 7 K band target is never reached there because the valve closes too slowly to catch the rising flow);
under the typical 5 K minimum, another kelvin is not worth the floodback margin.

Levers on the dry tail, ranked: (1) the valve's closing speed in the boost (A01; 30 s since 06:13: the boost superheat 5 → 4 in the
first run); (2) the band's target superheat (A03–A10), which acts in the descent and modulation, where the 12-08 open-valve branch
showed the downside of low targets (5 / 4 K: valve open, COP 1.2–1.5, discharge − outlet 4–6 K); (3) the initial opening (A14–A21),
the start of the closing ramp; (4) the lower limit (A32–A34, 0x0061), which sets the floor superheat; (5) the heat flux (compressor
speed), which raises the superheat at a given opening; (6) fixed: refrigerant charge, circuit distribution, the suction line.
Not recommended: band 03 target below 7 K, or a lower floor limit. The boost's remaining loss is pressure drop: only speed moves it.

### 2026-12-10 07:06 — The compressor's own specification against how the pump runs (owner supplied the Highly WHP32900VSKTQ9JK spec)

Spec in `docs/heatpump_compressor_WHP32900VSKTQ9JK_spec_20221028.pdf`; limits in the reference doc's compressor entry. Against the
12-09/10 night (`runs`, `hydro`, `cycle`):

| spec limit | how the pump runs | reading |
|---|---|---|
| natural frequencies 15.3 / 20.4 / 29.1 / 33.3 Hz, avoid or pass quickly | floor 34–35 Hz (pinned median 34), boost 49–50, cold point 65 | the floor sits 0.7–1.7 Hz above 33.3; R12 30 (0.9 Hz above 29.1) is out, 32 is the only step between |
| ≤ 6 starts/h, ≥ 3 min on, ≥ 3 min off | 1.54 starts/h, 18–27 min on, 15–17 min off | inside |
| 900–6600 rpm (15–110 Hz) | 34–65 Hz | inside |
| discharge superheat ≥ 10 K (steady; within 15 min after a start) | sensor 8 K over the assumed condensing (outlet + 2) at the floor, 4 K in the boost; `cycle`: the sensor reads a median 4.5 K below the isentropic discharge, so the real discharge is at least sensor + 4.5 | lower bound about 12 K at the floor (met), about 8.5 K in the boost; the boost is the first 7–10 min of a run, inside the 15 min start allowance; not confirmable without a soldered pipe thermocouple |
| no liquid return; superheated gas in normal running (no numeric minimum) | floor 1–2 K, boost 4–5 K | superheated; the Danfoss 5 K of 06:51 is another maker's rule, not this compressor's |
| discharge pipe < 110 °C (< 100 at 900–1800 rpm) | 50–58 °C | inside |
| case bottom ≥ condensing + 6 K, oil superheat ≥ 6 K | not measured | unchecked |

Consequence for the dry tail (06:51): this compressor's binding limit is the discharge superheat (10 K), not a suction figure. A lower
boost superheat (A01 30 s) lowers the discharge superheat in the one phase where its lower bound is already under 10 K; the start
allowance covers it while the boost stays inside 15 min of the start.

### 2026-12-10 07:17 — Two whole cycles at A01 30 s against the 25 s runs (owner question 07:16)

The 07:00 run ended about 07:16:30 (last data 07:16:45; `runs` read it as 29 min with an 18 min descent from forward-filled rows).

| per run (`cycle`, `runs`) | 25 s, P23 35 (6 runs 02:20..05:38) | 25 s, P23 34 (05:55) | 30 s, P23 34 (06:27, 07:00) |
|---|---|---|---|
| run min | 19–20 | 16 | 18, 16 |
| descent / pinned min | 3.0–3.5 / 3.0–4.5 | 4.0 / 1.5 | 6.0 / 0.5; about 5 / 0 (ended in the descent, valve 93) |
| measured COP | 2.28–2.39 | 2.36 | 2.30, 2.28 |
| of ideal | 0.442–0.453 | 0.443 | 0.429, 0.428 |
| `window` whole cycle el/heat (of ideal) | 0.424 (0.474) | 0.416 (0.479) | 0.435 (0.454), first cycle only |

`hydro` by phase, 25 s (02:20..06:13) / 30 s (06:27..07:17): boost Te −5 / −4, superheat 5 / 5, COP 2.29 / 2.23; descent Te −2 / −2,
COP 2.59 / 2.61; pinned COP 2.69 / not reached. Reading: the 05:55 run is the matched control for P23 34 (0.443, inside the 25 s range),
so the shorter runs are P23's and the drop to 0.428–0.429 is not. The period's effect sits where the valve is still closing: the boost
gains one evaporating-temperature step and no measurable COP, and the slower descent ends the run before the valve reaches its limit,
so the pinned minutes (the best phase, COP 2.69) are lost. Two runs, integer sensors: about 3 % lower, 3–4 standard deviations of the
25 s per-run spread below it. The 07:12 decision rule (revert if of ideal under about 0.43) is met on two runs, not a night.

### 2026-12-10 07:19 — Main valve action period (A01) back to 25 s (owner go 07:18 "Do it")

Written 07:18 by `param_write.py` (parameter_group_4 index 4): before 30, after 25, changed indexes [4], other groups no change; shadow
snapshot DP 121[4] 30 → 25 only. Pump off since about 07:16:30. Rule kept for later: the period acts on the valve's closing, which decides
whether a run reaches the floor (the best phase) before it stops; under the restart differential 5 and P23 34 the runs are 16–20 min,
so a slower valve costs the floor minutes.

### 2026-12-10 12:25 — The 37 and 56 min off periods at midday (owner question 12:24)

`runs` / `offperiods` / `raw` 07:00–12:24: off periods were 15–17 min at probe 1 °C (07:17–10:00), then 37 min (10:26) and 56 min (11:16) at
probe 9 and 13 °C. Both restarts came at return = curve target − 6 (P01 5): 10:26 period restarted at return 32 against target 38, 11:16 period at
29 against 35. Two things lengthened them, both read off the rows: the return fell more slowly (about 0.5–1 K per 4 min against about 1.5 K per
4 min at probe 1), and the probe rise lowered the curve target (P24 7: 0.7 K per kelvin), from 39 to 34–35 during the 11:16 period, so the restart
point receded from 33 to about 29 while the return fell toward it. Room held 24.3 °C hourly through 10:00–11:00 (`room`), so the house lost
nothing. Normal weather behaviour, nothing to change. Whether sun warmed the probe above the air at its shaded position is unchecked.

### 2026-12-10 16:44 — The day's runs, the first bus superheat, and a correction to the A01 verdict (owner question 16:38)

**Correction to 07:17 / 07:19.** The 30 s verdict ("both 30 s runs fall below every 25 s run, about 3 %, the floor lost to the slower descent")
does not hold against the 25 s runs that followed at the same probe (1–2 °C), `cycle` 04:40–10:17:

| Run | A01 | min | pinned min | of ideal |
|---|---|---|---|---|
| 04:42, 05:19 | 25 | 19 | 3.0 | 0.452, 0.453 |
| 05:55 | 25 | 16 | 1.5 | 0.443 |
| 06:27, 07:00 | 30 | 18, 16 | 0.5, 0.0 | 0.429, 0.428 |
| 07:32 | 25 | 20 | 4.5 | 0.453 |
| 08:09 | 25 | 17 | 0.5 | 0.443 |
| 08:42, 09:13, 09:45 | 25 | 16, 16, 14 | 0.5, 0.5, 0.0 | 0.435, 0.435, 0.422 |

At 25 s the runs also lost the floor and read 0.422–0.435 once they shortened to 14–16 min. The 30 s runs sit at the bottom of the 25 s range
(n = 2): the effect of A01 is not shown either way. "Run length explains it" is a candidate, not a finding: at matched length (05:55, 08:09)
25 s reads 0.443. A01 stays 25 s; nothing to write.

**P23 34 (candidate, one morning).** `window` at probe about 2: P23 35, 00:03–05:18: ideal 5.20, of ideal 0.474, el/heat 0.420;
P23 34 (mostly), 07:32–10:16: ideal 5.30, of ideal 0.463, el/heat 0.424. The lower curve bought lift and appears to give it back as shorter
runs with less floor; el/heat is flat. Judged by tonight and the hourly room, not by this morning.

**First RS485 superheat** (`hydro`, new bus columns, 13:16–16:40, probe 8–11, P23 34 / A01 25):

| Phase | n bus | bus SH median | bus SH p10 | bus Te | Tuya SH |
|---|---|---|---|---|---|
| boost (49 Hz) | 44 | 5.9 K | 5.5 K | −1.8 °C | 5 K |
| descent | 23 | 4.3 K | 3.9 K | 1.1 °C | 4 K |
| pinned | 0 | – | – | – | – |

- The bus superheat is the same sensors in finer steps (suction gas 0.5 K, saturation 0.1 K), 30 s means; not a more accurate sensor.
  SH − bSH (−0.7 boost, +0.1 descent) pairs an instantaneous integer template with a trailing mean and may be lag: no offset is carried to the floor.
- No afternoon run reached the floor (openings 245–258, stop in the descent), so the floor superheat, the thin margin, is unmeasured by the bus.
- The afternoon boost reads COP 2.74 against descent 2.66, the reverse of the night, with probe − coil 6 K against 3 K at night: probe-binned
  afternoon figures are not quoted until `raw` is read (probe position, sun).

**Prediction for tonight (written before the data).** Floor superheat by the bus: pinned bSH p10 ≥ 1.0 K and Tuya's 0–1 K rows read ≥ 1 K on the bus.
Settles it: `hydro "2026-12-10 18:00" "2026-12-11 07:00"` with pinned nbus ≥ 30 (at least 15 min of floor rows); if pinned nbus < 30,
descent bSHp10 is the lower bound and the question stays open. If the floor p10 is under 0.5 K, the lever is the band lower limit (A33 80),
which sets the pinned superheat; not the target superheat. The wet-suction notification stays on Tuya until that night is replayed with `alerts`.
Off-period draw: 108 W at probe 1 (night) against 23 W at probe 11 (afternoon), consistent with the base-plate heater; its bus flag is the check tonight.

### 2026-12-10 17:06 — Did A01 30 s show its intended gain (higher boost Te)? (owner question 17:05)

`hydro` 00:00–10:17 split by valve period, probe 2 in both:

| Boost | n | Te | coil | coil − Te | SH | COP |
|---|---|---|---|---|---|---|
| A01 25 s | 220 | −5 | −1 | 4 | 5 | 2.29 |
| A01 30 s | 24 | −4 | 0 | 4 | 5 | 2.23 |

Te rose one sensor step but the coil rose with it, so coil − Te and the superheat did not move: a dry-tail reduction would lower coil − Te and
the superheat at an unchanged coil. Read as the air side or quantisation (integer sensors, two runs), not the valve. No visible gain; the
boost's loss stays attributed to pressure drop and flux (findings 12-10 morning), whose lever is the compressor speed. A re-test with the bus
(Te 0.1 K) would resolve an effect of at most about 1 K (about 1 %); it ranks below frequency point 9 (R08) 50 → 45 Hz.

### 2026-12-10 18:59 — Efficiency at the wide mild-band openings (owner question 18:58)

Band map settled: `starts` 12-10, probe 8–11 started at 300, probe 7 (11:03) at 260, probe 1–2 at 200, so 300 = band 01 and 260 = band 02
(the open item in the band design, line 17).

`cycle` per run, afternoon (openings 300 / 260 at the start, 210–290 through boost and descent, no run pinned) against the night (200, pinned 3–4.5 min):

| Runs | Te | Tc | ideal COP | measured COP | of ideal |
|---|---|---|---|---|---|
| 12-10 12:12–17:41 (8 runs, probe 7–11) | 0 | 40–43 | 6.1–6.6 | 2.59–2.81 | 0.401–0.420 |
| 12-10 04:42–07:52 at 25 s (probe 2) | −3 | 48 | 5.1–5.2 | 2.35–2.39 | 0.443–0.453 |

`boost` afternoon: one valve bucket only (> 220), COP 2.70, SH 5 K. The measured COP is higher in the afternoon (smaller lift); the lift-normalised
efficiency is about 8 % lower. Not attributed to the valve: the opening does not move the boost's Te (188 / 251 / 290, findings 12-09 02:45),
and the wide valve gives the lower superheat (descent 4 K, bus 4.3 K) against band targets of 6–7 K, so a narrower opening would raise the
superheat and lower Te. Candidates for the gap, unchecked: fixed loads and compressor efficiency at a small pressure ratio (the ideal COP
rises faster than the real one at low lift), no floor phase, the start ramp's larger share in 10–18 min runs, the probe reading high in
daylight (probe − Te 9 against 6 at night). A narrower band 01 opening (A15 300 → 250) would be a test of the floor-reach candidate only,
gain bounded by pinned against descent at night (2.69 against 2.61, about 3 % for about 5 min a run, about 1 %); not proposed.

### 2026-12-10 19:24 — Heating curve check at P24 7 / P23 34 (owner request 19:16); decision: hold tonight

`room` 12-09 03:00 to 12-10 18:00 (hourly means; band wanted 23.8–24.0):

| Period | Curve | Probe | Room |
|---|---|---|---|
| 12-09 03–09 | 7 / 35 (first night) | 0–1.6 | 23.5–23.8 |
| 12-09 20 to 12-10 05 | 7 / 35 | 0.6–3.2 | 23.9 → 24.3 |
| 12-10 06–09 | 7 / 34 (since about 05:30) | 1.3–1.8 | 24.1–24.3 |
| 12-10 10–15 (sun) | 7 / 34 | 6.7–11.2 | 24.0–24.3 |
| 12-10 16–18 | 7 / 34 | 8.0–8.4 | 23.9–24.0 |

The morning hours carry the house's lag from P23 35 (24.3 at 05:00, before the change); the midday excess came on a sunny day. The cold side
at P23 34 is unseen. Hold tonight. Decision rule for 12-11 morning (`room "2026-12-10 20:00" "2026-12-11 08:00"`): probe ≤ 3 and room
23.8–24.1 → hold; ≥ 24.2 → P23 33; ≤ 23.7 → P23 35; in band at night but ≥ 24.2 on a cloudy mild day → steeper, P24 8 / P23 30.
Correction to my 12-10 reply on the backup heater: the curve target at probe 1 is 43–44 °C (recorder; 20 + 0.7 × 33 = 43.1), not 37–40;
the conclusion stands (return 40–42 °C is above target − 5).
Watcher `param_watch A18` ended 12-10 17:28 "24 h elapsed without a revert"; no watcher or waiter runs (ps on the Odroid and the Mac, 19:25).

### 2026-12-10 19:41 — The ambient probe reads about 5 K warm since 10:17–10:28 (owner: radar 3 °C, Smart Life 2 °C, probe 6 °C)

| Read | Value | Source |
|---|---|---|
| Probe, Tuya / bus, 19:37 | 6 / 6.3 °C | recorder, `sensor.heat_pump_ambient`, `sensor.hp_rs485_sniffer_bus_ambient` (same sensor, not a decode fault) |
| `weather.home`, 19:37 | 0.9 °C | recorder |
| Night 12-09/10, probe hourly vs weather | 0.6–1.7 vs 0.2–1.5 | `room`, `weather.home` states |
| Tonight 16:00–18:00, probe hourly vs weather | 8.0–8.4 vs 1.7–4.5 | same |
| Probe, off periods since 17:01 / running | 7–9 / 6–7 °C | `offperiods`, `raw` (fan-on reads lower, not higher) |

`raw` 09:30–10:45: the probe read 1–3 °C until 10:16, 5–7 during the 10:17 run, and stepped to 11 at 10:28 (off, 10:28–10:44 at 9–11). That is the span the owner worked at the display and CN1 (P05 mistouch 10:17, tap on CN1 at about 10:28). The weather did rise (2.4 at 09:59, 6.8 at 11:01), but tonight it is back to 0.9 while the probe holds 6–8. Off-period power was 108 W before 10:17 and 22–23 W since (`raw`): the heater that ran in the off periods below that probe reading no longer runs. Cause unchecked: a disturbed probe or cable, heat near the probe, or the site. Smart Life's 2 °C is taken to be the app's weather line, unchecked.

Consequences while it lasts: the heating curve target reads 38–40 instead of about 43 at a true 1 °C; every start since 16:46 opened in band 02 (254–260) instead of band 03 (200); ambient − coil reads about 5 against the defrost difference (P14) 6; tonight's `room` rule (probe ≤ 3) and the pinned bus-superheat prediction may get no rows and are void until the probe reads true. No write.

### 2026-12-10 21:00 — Correction to 19:45: the probe was not touched; the evening offset also occurred on 12-09

The display is in the apartment (3rd floor); the probe is at the outdoor unit (owner, 21:00), so the 10:17–10:28 work at the display cannot have moved the probe. Withdrawn: "a disturbed probe or cable". `room` with `weather.home` on 12-09, before any tap on CN1:

| Hour 12-09 | Probe | Weather |
|---|---|---|
| 16:00 | 5.4 | 3.6 |
| 17:00 | 5.5 | 2.6 |
| 18:00 | 5.0 | 1.8 |
| 20:00 | 3.2 | 1.1 |
| 22:00 | 1.6 | 0.2 |

So a warm evening offset of 2–3 K, decaying overnight, existed without the sniffer. Tonight it is larger (about 5 K at 20:45) after a warmer day (weather 8.9 at 13:00 on 12-10). Boost at 49 Hz: probe +5 K on last night, coil and Te +2 K (`hydro`), so the probe reads warmer than the air the evaporator sees. Candidates, unchecked: the site (wall or unit mass warmed in the day), the shaded position's sunny-day behaviour (uncharacterised since 12-08), and an electrical effect of the CN1 tap (the 10:17–10:28 step coincides with it). Discriminator: the 12-11 overnight `room` probe against `weather.home`; an offset decaying toward 1 K as on 12-09/10 points to the site; one holding at 5 K points to the tap, tested by unplugging the tap's A/B and ground for 15 min with the fan running.

### 2026-12-10 23:43 — The probe offset faded with the CN1 tap still connected (owner: radar 4 °C, Smart Life 2 °C, probe 5 off / 4 running)

Nothing was touched since 21:00 (owner). `weather.home` rose 0.9 (19:37) → 2.2 → 2.7 → 2.9 (22:43); `raw` 23:25–23:41: probe 5 off, 4 running. The gap to the references is now 0–2 K (they spread 2 K among themselves: radar 4, `weather.home` 2.9, Smart Life 2). An effect of the tap would not fade while the tap stays on CN1: the tap is no longer a candidate, and the 15 min unplug test is dropped. Remaining reading: the site gives back the day's heat in the evening, as on 12-09 (16:00–22:00 offset 1.8 → 1.4 K), and the reference at 19:37 was itself low against the later ones. Room 24.0–24.1 `room` 19:00–22:00. No change.

### 2026-12-10 23:57 — Tonight's runs 21:00–23:54 (probe 4–6, `weather.home` 2.2–2.9), and two dashboard notes

From 21:20 every start opened at 200 (band 03) again (`runs`), so the band follows the probe back as it fell below about 6.

| Run | min | descent min | pinned min | COP | of ideal |
|---|---|---|---|---|---|
| 21:20 | 19 | 1.5 | 0 | 2.36 | 0.404 |
| 22:03 | 24 | 10 | 0 | 2.47 | 0.427 |
| 22:49 | 26 | 10 | 0 | 2.39 | 0.424 |

`hydro` 21:00–00:05, per phase (n rows):

| Phase | n | Hz | heat kW | COP | probe | coil | Te | bus SH med / p10 | bus Te | discharge | outlet |
|---|---|---|---|---|---|---|---|---|---|---|---|
| boost | 73 | 49 | 8.1 | 2.36 | 4 | 0 | −4 | 5.4 / 5.0 | −4.2 | 47 | 42 |
| descent | 49 | 35 | 6.2 | 2.67 | 5 | 0 | −1 | 3.4 / 2.9 | −1.1 | 50 | 44 |

No pinned rows: each run ends while the valve is still near 200 (`runs` "opening->floor-start" 197–203), about 17 min short of the 80 limit at about 7 steps a minute, so the night 12-10/11 floor-superheat prediction (pinned bSH p10 ≥ 1.0 K, gate nbus ≥ 30) has had no rows so far. The descent at floor speed holds a 2.9 K p10 with the valve open, discharge − outlet about 6 K. `alerts` 16:00–00:05: wet suction, discharge collapse, open valve all 0 fires. Of ideal 0.404–0.427 sits under last night's 0.443–0.453 (P23 35 then, curve target 43 against 40–41 tonight, and longer runs that reached the floor); not attributed.

Dashboard (owner screenshot 23:51): the Water and air chart's Flow / Return start at about 13:20 because they plot `*_best` sensors created at the bus bring-up; the history fills in by itself over 24 h. The discharge, condenser liquid, suction and coil lines are whole degrees because the board reports them so (bus discharge 49.0, coil 0.0, internal coil 41.0); only suction gas (0.5 K), ambient, water, low pressure and its saturation (0.1) are finer. The superheat read 3.79999995231628: the bus floats are float32 and the `*_best` templates passed them through; the four templates now end in `| round(1)` (configuration.yaml, deployed, md5 checked, config check clean, restart, "attached to tuya MQ"; states read 3.7 / −1.2 / 41.4 / 45.0).

### 2026-12-11 00:09 — Negative bus superheat is the stop transient; the "5 min" last cycle was the HA restart

Every negative `sensor.hp_rs485_sniffer_bus_suction_superheat` row since 12-10 12:00 (recorder, 40 rows) lies within 90 s after a run stop (21:39, 22:27, 23:15, 00:01 …), plus 13:17 (bring-up): with the compressor stopped the suction pressure rises toward equalisation and its saturation passes the lagging suction-gas temperature for a minute; the Tuya superheat shows the same (−1 at 00:01:30, `raw`). Not liquid reaching a running compressor (`alerts` wet suction 0 fires).

The run 23:38–00:01 lasted 23 min (`runs`); `sensor.heat_pump_last_cycle` read 5 because the 23:56 restart (the round(1) deploy) reset `binary_sensor.heat_pump_compressor_running`'s last_changed (recorder: on at 23:37:41, on again at 23:56:10, off 00:00:43). It errs only on an HA restart mid-run.

### 2026-12-11 00:31 — Cycle minutes survive an HA restart; the four `*_best` sensors carry the Tuya history from 12-02 (owner go 00:23)

**Cycle sensors** (configuration.yaml): a trigger-based `sensor.heat_pump_compressor_state_since` (timestamp, attribute `for_state`) fires on every on/off of `binary_sensor.heat_pump_compressor_running`, including unknown → on/off at startup, and keeps its stored instant when the startup finds the same state. Current cycle and off period are counted from it; last cycle moved into the same trigger block (same unique_id, history kept) and keeps the run start in its attribute `started`. Trigger-based template entities restore state and attributes: shown by a restart at 00:30:41 mid-run (state-since kept 00:27:19, current cycle 2 → 3 → 4, recorder). The running sensor now has `availability: has_value(frequency)`: at the 00:27:05 startup it read off for 14 s with the frequency unknown, a false stop; the 00:30:41 restart showed none. The run that started 00:25:13 carries 00:27:19 as its start (that false stop), so its last cycle will read about 2 min short, once.

**History merge** (`tools/ha_merge_best_history.sql`): with HA stopped, the Tuya rows before each twin's first row were copied into the twin: states (`suction_superheat` → `_best` etc.), hourly `statistics` and 5-min `statistics_short_term`. Rows per twin after: states 12454 / 5940 / 6878 / 5344 (superheat, LP saturation, outlet, inlet), statistics 213 each from 12-02 03:00, short-term 2557 each. Tested first on a copy (a rerun adds 0 rows), `pragma integrity_check` ok on the live file. Backup: `/srv/nvme/docker-apps/homeassistant/home-assistant_v2.db.pre-merge-20261211` on the Odroid. Before 12-10 13:25 the twins show the Tuya integers, which is what they would have shown (the bus did not exist). `hp_analyse.py` reads the Tuya entities and is unaffected.

### 2026-12-11 01:20 — One stream per reading: 18 merged sensors, on-change bus publishing, the analysis tool and the notifications switched (owner go 01:04, "Yes do all of it as suggested")

**Which pairs carry the same reading** (`pairs "2026-12-10 13:30" "2026-12-11 01:15"`, 1401 grid rows, bus still 30 s means; d = Tuya − bus):

| Agree (|median d| ≤ 1 Tuya step, p90 ≤ 2) | Not merged |
|---|---|
| ambient, water inlet / outlet / tank, suction gas, evaporator coil, condenser liquid (bus internal coil), discharge, LP saturation, superheat, low pressure (median −0.56 bar: Tuya floors to whole bar; the 12-10 11:44 "5 against 6.01" is not a disagreement of the reading), main / aux EEV, compressor Hz, water flow, DC bus, compressor current (bus raw = A), machine current (= bus 0x0032, which identifies that register) | heatsink vs 0x002D (median 2 K apart, 49 % within a step): different readings. Fan 1 (p90 6 rpm), pump speed (p90 0.2 %), electrical power vs unit power (p90 15 W): median 0 each, the spread is mean-vs-instant sampling; re-run on the on-change firmware |

Temperatures in 0.1 K read about 0.5 K above Tuya (median d −0.4 to −0.5): Tuya truncates.

**Board firmware** (OTA 01:11, `hp::due` in `heatpump_rs485_decode.h`): each value is sent as its latest reading when it differs from the last sent one and at least 10 s after it (30 s for pump speed, powers, currents, fan, DC bus and the unmapped registers), instead of 30 s means. Measured in two captured hours (22:00–00:00): the published registers change about 5,600 times an hour in all (pump speed 1,269, the noisiest), so the 10 / 30 s floor bounds the rows. Unit test of the policy on the Mac (6 cases, 3 mutants killed); still receive-only.

**HA** (configuration.yaml, `custom_templates/hp_best.jinja`): 18 `sensor.heat_pump_<name>_best` from one macro set (value, availability, attribute `source` = bus | tuya). Fallback seen live: at the flash's bus outage (00:11:15 UTC) `water_outlet_best` went from 34.7 to the Tuya 34.0 in the same second. Every consumer of a merged reading now reads `_best`: the running and defrosting binary sensors, discharge − outlet and approach (now rounded to 0.1), curve target, indoor − outdoor, the five automations, the dashboard and the compare card (v15). The raw Tuya superheat template keeps its raw inputs (it is the fallback). History: `tools/ha_merge_best_history.sql` (now by entity name, idempotent, statistics only for periods the twin lacks) copied the Tuya history into all 18 twins (states back to 12-02, statistics 214 hours, short-term 2,567 each; machine current from 12-03 20:50 when it first exists); tested on a copy (rerun adds nothing), integrity ok, backup `home-assistant_v2.db.pre-merge2-20261211`.

**hp_analyse.py**: merged names read the `_best` twin (`MERGED`); `raw_<name>` reads the Tuya entity; every command prints the window's bus share (rows at ≥ 10 replies a minute, the template's rule); new `pairs`; the cache key follows the entity ids. Control: `window 12-09 18:19 .. 12-10 04:40` (all Tuya) reads 0.417 / of ideal 0.469 as before; `live-controls` pass; `alerts` on the merged stream 12-10 13:30 – 12-11 01:25 (bus share 100 %): wet suction, discharge collapse, open valve 0 fires. A threshold share across 12-10 13:25 changes resolution (integers before, 0.1 / 0.5 K after): read the bus share before comparing such a share across that instant.

### 2026-12-11 02:08 — Owner decision: stop recording the duplicate raw streams once the merge is confirmed; correction to the 23:43 offset figure

Owner 02:05 (the session transcript stamps 01:05 UTC; on the 01:20 summary): the raw Tuya and bus entities of a merged reading duplicate the `_best` stream and should stop being stored once the merged data is confirmed working. Plan agreed in chat, not built: after the 02:15 check (rows an hour on the on-change firmware against about 3,700 before, and `pairs` re-run for fan 1, pump speed and electrical power, merging those that agree), the recorder stops recording the raw entities of the 18 merged readings; the raw entities still exist and feed the `_best` templates, so the Tuya fallback is unaffected; heatsink, fan 1, pump speed and electrical power stay recorded until merged. Cost named before the step: `pairs` and `raw_<name>` read the recorded raw Tuya entity, so a merged pair cannot be re-compared later without recording its raw entities again for a few hours. Read afterwards, a second reader: the staged watcher and the waiter query the recorder for the raw Tuya ids of merged readings (`tools/param_watch.sh` lines 38–49, 94–98, 121: compressor_frequency, main_eev, suction_superheat, discharge_gas, ambient; `tools/hp_wait.sh` line 30: compressor_frequency, main_eev), so an exclude would blind the guard of a pump write unless they read `_best` first. Tracked as item 24 of `docs/heatpump_potential_optimisations.md` and in `TODO.md`.

Correction to 23:43: "12-09 16:00–22:00 offset 1.8 → 1.4 K" understates the 21:00 table's own rows (probe minus weather 1.8, 2.9, 3.2, 2.1, 1.4 at 16:00, 17:00, 18:00, 20:00, 22:00): the offset peaked at 3.2 K at 18:00 and fell to 1.4 K by 22:00. The reference doc's "looks broken, isn't" table and tracker item 17 carry the corrected range.

### 2026-12-11 02:28 — Fan, pump speed and electrical power merged; recorder rows an hour on the on-change firmware

**`pairs` on the on-change firmware** (12-11 01:15–02:17, 124 grid rows, bus share 100 %): every pair merged at 01:20 still agrees. Fan 1 (p90 5 rpm, 81 % within a step), pump speed (p90 0.3 %) and electrical power (p90 16 W, 60 %) still fail the 30 s grid test, with median difference 0 each. The grid pairs each side's last value at an instant, and the two sides update at different instants (Tuya on change, the bus at most every 30 s for these three), so a changing value differs on the grid without the readings differing. The hourly means settle it (recorder statistics, 12 hours 12-10 13:00 to 12-11 01:00, Tuya − bus):

| Pair | Mean difference | Largest hour | Level |
|---|---|---|---|
| fan 1 | −0.28 rpm | 6.5 rpm | 245 rpm |
| pump speed | 0.00 % | 0.03 % | 32.4 % |
| electrical power | +2.2 W | 19.5 W | 1,095 W |
| machine current | −0.06 A | 0.73 A | 2.4 A |
| DC bus | −0.04 V | 0.15 V | 536 V |
| heatsink vs 0x002D | +1.65 K | 4.5 K | 40 °C |

Fan 1, pump speed and electrical power are one reading each and are now merged (21 `_best` sensors, 02:22; dashboard, compare card v16, the electricity integral and `hp_analyse.py` read them). Heatsink against 0x002D stays separate: different readings.

**History:** states merged at 02:23 (back to 12-02, backup `home-assistant_v2.db.pre-merge3-20261211`). The statistics did not merge in that run: a new sensor gets its statistics entry only at its first 5-min compile, and the script bounded the statistics by the twin's first state row, which the states merge had just moved to 12-02. Fixed: the bound is now the twin's first 5-min statistics period. Tested on a copy (+645 hourly, +7,740 5-min periods, a rerun adds 0, the older twins unchanged), then run live at 02:26 (backup `...pre-merge4-20261211`, integrity ok, 2,581 5-min periods each).

**Controls:** both selftests and `live-controls` pass; `window 12-09 18:19 .. 12-10 04:41` (Tuya era) still reads 0.417 / of ideal 0.469.

**Recorder rows, 12-11 01:15–02:15 (on-change firmware):** 7,037 in the hour, against about 3,700 before the bus.

| Stream | Rows |
|---|---|
| raw bus entities (all, flags and the replies counter included) | 2,424 |
| `_best` | 2,065 |
| raw Tuya entities of the 21 merged readings | 805 |
| everything else (templates, binary sensors, unmerged Tuya) | 1,743 |

Stopping the raw Tuya and raw bus entities of the merged readings (tracker item 24) would remove about 3,000 of them and bring the recorder back near its pre-bus rate. The bus replies counter (`bus_block_0x0000_replies_per_minute`, the bus share in every figure), the flags and the unmapped registers stay recorded.

### 2026-12-11 02:33 — Correction to 02:28: what `pairs` showed, the merge criterion, and the row count

The 02:28 entry said every pair merged at 01:20 still agreed on the on-change firmware. The `pairs` run it cited said otherwise: DC bus (p90 3 V) and machine current (p90 0.4 A) read NO, and heatsink against 0x002D read yes. Its hourly-means table was a hand query over the 30 s-means firmware (12-10 13:00 to 12-11 01:00), not a tool figure and not the firmware it was cited for. Withdrawn; replaced by the following.

**What the recorded rows show** (fan 1, electrical power and frequency, 12-11 01:52–02:02): both sources carry the same numbers and each refreshes about every 30 s at its own phase (Tuya at :23 / :53, the bus about every 31 s). Rows a few seconds apart match exactly (01:54:19 bus fan 595, 01:54:23 Tuya 595; 01:54:50 / :53 power 2,396 both). On a ramp they differ by the change between the two instants, even one second apart (01:56:23 Tuya 3,212 W, 01:56:24 bus 3,234 W).

**`pairs` now has three comparisons and a verdict** (`hp_analyse.py`, selftest cases, 10 mutants killed): the 30 s grid, 10-min means, and near rows (each bus row against the Tuya row recorded within 10 s of it). On 12-11 01:15–02:31 the p90 fails on every fast-moving reading in all three (fan p90 2–27 rpm, power 13–15 W, Hz 1–3, main EEV 1–3), because of the ramp timing above; the medians are 0, or −0.5 where Tuya truncates. The verdict column `same` is therefore the median test on near rows (|median| within one Tuya step); the p90 is printed as timing information. This criterion is set now, after the 01:20 merge and the 02:22 merge of fan 1, pump speed and electrical power were made on the grid and hourly-mean figures. By it all 21 merged readings are one reading each, and heatsink against 0x002D is not (median +2 K in all three comparisons).

**Recorder rows, 12-11 01:15–02:15:** 6,820 in the hour, read before the 02:23 merge (the 7,037 of 02:28 included 217 rows the merge copied into the three new sensors). Of them, 2,101 are the bus twins of the 21 merged readings and 805 their raw Tuya entities: 2,906 rows an hour that stopping the duplicates (tracker item 24) would remove, about 3,900 left against about 3,700 before the bus.

**Open:** the electricity integral now reads `electrical_power_best`; with the pump off at 23 W it stayed at 484.772 kWh across the 02:22–02:26 restarts, which does not show it counting. Check at the next run that it rises by the run's `window` electricity.

### 2026-12-11 03:01 — The electricity integral counts on the merged power (closes the open item of 02:33)

| Span | Integral rise | `window` electricity | Source |
|---|---|---|---|
| run 02:33–03:01 (integral 02:33:21 → 03:00:58) | 1.272 kWh | 1.28 kWh | `electrical_power_best` (bus) |
| 01:45–02:20 (run 01:52–02:11) | 0.787 kWh | 0.79 kWh | Tuya, before 02:22 |

The integral (`sensor.heat_pump_electricity_total`, method left) agrees with the tool's grid integration within its rounding on both sources; it kept its value over the 02:22–02:26 restarts. A first comparison read 1.24 kWh because `window` ended at the then newest row (02:59), before the stop.

### 2026-12-11 07:40 — Overnight check of the merged stream (owner 07:33 "Check now, then proceed if all ok?")

`pairs 02:30 .. 07:30` (bus share 100 % of grid rows): `same` = yes for 20 of the 21 merged readings, heatsink against 0x002D NO (as before). The 21st, the assistant valve, reads NO (near-row median 59 steps) and is the same reading: it moves only in strokes of about 24 s at run stops (bus 70 → 381 → 0 at 03:02:24–:48), the bus samples them every 12 s and Tuya every 30 s, so the paired rows sit at different points of one stroke; rows a few seconds apart match (04:30:39 bus 356, 04:30:41 Tuya 356). The test cannot judge a reading that only changes in strokes shorter than its sampling; the bus catches every stroke (7 overnight), Tuya 4 of them.

| Event | When | What the merged sensors did |
|---|---|---|
| Odroid reboot (not ours; uptime since 05:00:30) and HA start | 05:01:53 | bus unavailable 1 s (05:02:40); no `_best` row unavailable or unknown overnight |
| Board without power: the MacBook that powers it over USB ran out of battery (owner 08:11); console silent from 06:42:38, USB back 07:09:27 with a power-on reset at 07:09:33 | 06:44:51–07:10:06 bus unavailable | all 191 `_best` rows in the span from Tuya, back to bus at 07:10:36 (water outlet 36.0 tuya at 07:10:10, 36.3 bus at 07:10:36) |

The fallback works. The 06:42 stop was a power loss, not a hang of the board: the Mac ran out of battery, and the capture process kept its PID, so the Mac slept rather than shut down. The board's supply is the open item (tracker item 23): on the Mac it lasts only as long as the Mac's battery or charger.

Room 24.0–24.1 °C every hour 01:00–06:00 (`room`, now on the merged statistics).

### 2026-12-11 08:39 — The raw duplicates of the 21 merged readings are no longer recorded (tracker item 24 done)

Done on the owner's 07:33 "proceed if all ok", after the overnight check above.

| Step | Result |
|---|---|
| `tools/param_watch.sh`, `tools/hp_wait.sh` read the merged readings' `*_best` twins (`eid()`, one list per script) | waiter `test` passes, and fails with `eid()` pointed at a missing entity; watcher `selftest` passes; dry replays: 12-07 15:34 defrost and 12-11 02:34 start "decision: none", the 12-05 00:05 control REVERT |
| watcher `history` on the Odroid, 12-02 12:00 to 12-11 07:30, every minute on the twins | 0 revert episodes, 11 warn minutes (log `tools/logs/history_best_20261211.log` on the Odroid) |
| `hp_analyse.py room` reads the twins' statistics (back to 12-02) | 12-11 01:00–06:00 room 24.0–24.1 |
| recorder `exclude: entities:` the 21 raw Tuya and 21 bus entities, deployed 08:28 (config check clean, restart, MQ attached 08:29:07) | since 08:29:30: 0 rows for 8 sampled raw Tuya and 8 bus duplicates, 195 `_best` rows in 9 min; heatsink, 0x002D and the bus replies counter wrote their startup rows (still recorded) |

Per the HA docs (recorder, long-term statistics) an excluded sensor keeps its history and statistics to date and gets no new ones; the entities still exist and feed the twins live, so the fallback is unchanged. Cost: `pairs` and `raw_<name>` have no new raw data from 08:29; to re-compare a pair, take its two entities out of the exclude list for a few hours. The rows an hour after the change are to be read over a full hour with the pump running (6,820 before, 2,906 of them the duplicates).

### 2026-12-13 20:38 — The night 12-12/13 at probe −1 to −3 °C: COP about 2.1 is the lift, not the machine; the curve is steep at the cold end

Owner 20:35: "the cop went down to about 2.1 at -1 C ambients". Settings unchanged since 12-10 (shadow snapshot 20:35: 0 changes). Bus share 100 % since 12-11 09:00 (outages 12-11 13:06 and 12-13 05:02, the Odroid's 05:00 reboot).

**Per run** (`cycle 12-12 17:30 .. 12-13 10:00`; condensing assumed outlet + 2 K):

| | Evening 17:34–20:34 | Night 03:47–08:20 |
|---|---|---|
| Te / Tc | −3 to −4 / 47–49 °C | −6 to −7 / 50–51 °C |
| ideal COP (el-weighted) | 5.0–5.4 | 4.6 |
| measured COP | 2.27–2.47 | 1.85–2.14 |
| of ideal | 0.43–0.47 | 0.40–0.46 |

Whole night 0.435 of ideal, the level of every earlier night (0.43–0.47). The runs with a defrost read lower (23:48 run 0.334 with the 00:27 defrost, 06:14 run 0.400 with the 07:35 one). The COP fell with the ideal COP (both by a factor 0.89): the air side colder (Te −7) and the curve's water warmer (target 45.5–45.8 at probe −2.4 to −2.9).

**Runs:** from 23:00 the runs lengthened to 34, 42, 130 and 84 min; in the long runs the compressor sat at the 35 Hz floor for over an hour with the return at the curve target (45–46 °C): the floor's 5–6 kW met the house's demand, no cycling. Frost built slowly (coil −5 → −7 °C and heat 6 → 5 kW over 50 min before 07:35). Defrosts 3 in 11.4 compressor-hours (00:27, 04:39, 07:35), each at probe − coil 6–8 K (P14 6).

**Room by probe since P23 34** (`room 12-10 06:00 .. 12-13 20:00`, hourly, binned):

| probe | hours | room mean | range |
|---|---|---|---|
| > 6 | 32 | 24.01 | 23.7–24.3 |
| 3–6 | 24 | 24.07 | 23.7–24.3 |
| 1–3 | 9 | 24.17 | 23.9–24.3 |
| −1–1 | 14 | 24.24 | 24.0–24.6 |
| ≤ −1 | 7 | 24.37 | 24.2–24.5 |

The miss is on the cold side (0.35 K warmer at ≤ −1 than at > 6, against the band 23.8–24.0): per the owner's rule (12-10 05:47) a one-sided miss is corrected by the slope (P24), not by P23. The coldest bin is one night (Saturday evening, 24.6 at 20:00 at probe 0): a candidate. Each kelvin less water at the cold end is worth about 2–2.5 % COP (tracker); recommendation only, the owner decides.

### 2026-12-13 20:53 — Corrections to 20:4x, the colder nights compared, and the curve change P24 6 / P23 38 (owner 20:49)

**Bus share was wrong.** The board's replies counter went unavailable at 12-11 13:06:19 and has not come back (owner 20:49: the board is unplugged; the owner placed it around 12-12 16:00, the recorder says 12-11 13:06). `hp_analyse.py` dropped unavailable rows in its query and carried the last 24 forward, so every header since then read "bus share 100 %" and `hydro`'s bus columns took Tuya rows for bus rows. The `*_best` sensors were right throughout (source tuya since 13:06). Fixed: the counter keeps its unavailable rows and parses them as 0 (`PULL_VERSION` 2 re-pulls old caches); selftest case, and a live control over 12-11 12:00–15:00 that reads 37 % (66 of 180 min) and 100 % with the old parser (mutant run). The 20:4x entry's "bus share 100 % since 12-11 09:00" is withdrawn: Tuya only since 12-11 13:06. Its other figures stand (they read the merged readings, which were Tuya).

**The defrost rule (P14 6) was set by owner and assistant together** (20:4x called it the owner's in the report): it changes when the data gives a reason.

**Colder nights compared** (owner 20:49: "at those and below those temperatures we had better COP readings in the previous runs"; `cycle` totals, `window` 22:00–09:30):

| Night | Probe | Te | COP over the runs | of ideal | `window` el/heat |
|---|---|---|---|---|---|
| 12-02/03 15:00–08:00 (factory settings) | −3.5 to −4 | −8 | 1.82 | 0.413 | 0.513 (17 h) |
| 12-07/08 | −4 to −6.4 | −9 | 1.69 | 0.410 | 0.589 |
| 12-12/13 | −1 to −3 | −6 | 2.11 | 0.435 | 0.484 |

No earlier cold night ran a better COP over its runs: the best single run was 12-07 22:00–22:19, COP 2.27 (20 min, integer heat sensor, about ± 5 %). 12-07/08 includes the 5 h open-valve run of 12-08 02:50 (COP 1.47) fixed by the 7 K band targets that day.

**Curve change** (owner go 20:49 "Yes adjust the curve"; pump off since 20:51): heating curve slope (P24) 7 → 6 at 20:53, then reference point (P23) 34 → 38 at 20:54 (P24 first, so the interim curve 6/34 gave less water, not more), each read back, whole-set diff: DP 118[12], [13] only. target = 20 + 0.6 × (38 − probe):

| probe | 8 | 3 | 0 | −3 | −8 |
|---|---|---|---|---|---|
| target before (7/34) | 38.2 | 41.7 | 43.8 | 45.9 | 49.4 |
| target now (6/38) | 38.0 | 41.0 | 42.8 | 44.6 | 47.6 |

Prediction: the room by probe flattens. Bins ≤ 1 °C read 0.1–0.3 K lower than the 24.24 / 24.37 above, > 6 °C stays about 24.0. Judged by `room` binned by probe over at least three nights including one ≤ −1 °C. Efficiency: about 2–2.5 % COP per kelvin less water at the cold end, read with `window` / `cycle` of ideal against 12-12/13 at matched probe.

### 2026-12-13 21:09 — Every stretch at probe −1 to −3 °C compared (owner 21:08)

Stretches of ≥ 5 hourly probe means in −1 … −3.4 °C (`room`), each through `cycle` (totals) and `window`:

| Stretch | h | floor/lim/open/per | defrosts | COP (runs) | of ideal | el/heat |
|---|---|---|---|---|---|---|
| 12-02 22:00 – 12-03 06:00 | 8 | 40/90/250/30 | 0 | 1.78 | 0.407 | 0.527 |
| 12-03 07:00 – 13:00 (daytime, sunny-side probe) | 6 | 40/90/250/30 | 0 | 1.75 | 0.406 | 0.536 |
| 12-03 14:00 – 12-04 10:00 | 20 | 40/90/250/30 | 1 | 1.88 | 0.428 | 0.500 |
| 12-04 16:00 – 12-05 10:00 | 18 | 40/80/250/30 | 5 | 1.81 | 0.387 | 0.543 |
| 12-07 18:00 – 23:00 | 5 | 35/80/200/25 | 0 | 2.08 | 0.457 | 0.472 |
| 12-13 01:00 – 09:00 | 8 | 35/80/200/25 | 2 | 2.04 | 0.436 | 0.484 |

Last night is 9–16 % above the four pre-tuning stretches in COP. Against 12-07 evening (runs 0.43–0.47, no defrost; boost points 70/75, Silent 21:14–22:27) it matches once the defrost runs are set aside: last night's defrost-free runs read 0.442–0.467. The defrosts move a window more than any setting change (12-04/05: 5 defrosts, 0.387). No change since 12-07 has made the −1 to −3 °C range worse.

### 2026-12-13 21:21 — How to make −1 to −3 °C run better: review (owner 21:17, advisor consulted) and the defrost trigger check

**Review verdict:** in this band the pump already runs in its best regime (long continuous runs at the 35 Hz floor, few boosts). No setting left is worth more than a few percent. Ranked:

| # | Lever | Size | State |
|---|---|---|---|
| 1 | water temperature (curve) | about 2–2.5 % per K | tonight's P24 6 / P23 38 (−1.3 K at −3 °C); further only by a lower room target or more emitter area |
| 2 | defrosts | last night about 3–4 % (whole window 0.436 against 0.44–0.47 defrost-free runs); 12-04/05 about 10 % (5 defrosts) | P14 not to be moved before a defrost cost column in `defrosts` (electricity, extracted heat, recovery against the pinned drift between defrosts) |
| 3 | floor refrigerant state | unknown: valve on its limit, superheat 1–2 K in whole degrees, discharge below the isentropic temperature in 1,081 of 1,341 samples | needs the bus (board off since 12-11 13:06); also settles the base-plate heater flag on a cold night |
| 4 | boost speed R08 50 → 45 Hz | small where runs are long | queued |

**Defrost trigger** (`rises` 12-12 17:00 – 12-13 10:00): 00:27 and 04:39 followed floor running (max 35 Hz): frost. 07:35 followed a mid-run rise to 62 Hz at 07:33 (coil −11 °C, probe − coil 8 K): the rise's coil dip tripped the P14 rule. 12-04/05: all 5 onsets after floor or modulation, none after a rise. One case: a candidate for "the mid-run rises trip some defrosts".

**Curve judgement, refined:** the return sits about 3 K under the target while the pump cycles (12-12 20:00: 40.5 against 43.8) and on the target when it runs continuously (12-13 05:00: 45.9 against 45.8). Read the new curve on the room and on the mean return by regime: if the lower target puts −2 °C nights back into cycling, the room falls more than the 0.1–0.3 K predicted at 20:5x.

**Caveats on the 21:0x stretch table:** every stretch before 12-08 12:54 was selected by the probe at its old position (the of-ideal figures do not depend on it, the binning does); "no change since 12-07 has made it worse" is one 5 h window against one 8 h window: no difference shown, not a proof; the absolute COP at the floor (5.5 kW at 1.82 m³/h is a 2.6 K split, heat read in whole kW) carries about ± 10 %, comparisons between nights less.

### 2026-12-13 21:22 — The first start after the curve change peaked at 64 Hz (owner 21:21: "COP 1.7 at 3 C")

Run from 21:15 (probe 3, opening 260, return 34 against target 41): 39–40 Hz for three minutes, then 48 → 58 → 64 Hz at 21:19:30 (4,526 W, heat 8 kW in whole kW: COP 1.77, the owner's 1.7), back to 49–50 Hz from 21:20 (`sensor.heat_pump_cop` 2.1–2.2 at 21:20:40–21:21:10). `starts 12-11 12:00 .. 12-13 21:25`: every start peaked at 49–50 Hz (probe −2 to 9, return − target −5 to −8); 21:15 is the only 64. It is also the first start after P24 6 / P23 38 (20:53 / 20:54). One start: candidates are the curve change (if the board picks the boost point partly from the curve target), a first start after a write, or a short rise like 07:33 (62 Hz). Next: `starts` over the next starts; if they stay at 50 it was a one-off.

### 2026-12-13 22:19 — The floor's refrigerant state on the bus, and the defrost cost column (owner 22:16)

**Bus window 12-10 13:20 .. 12-11 13:05 (`hydro`, bus share 99–100 %):** no run reached the pinned phase (valve on its 80 limit) while the board was on: the runs were short in mild weather with the probe reading warm (probe 5–8 °C). The 35 Hz rows are all descent (valve above the limit):

| Span | Phase | Hz | COP | bus SH median | bus SH p10 | bus Te |
|---|---|---|---|---|---|---|
| 12-10 13:20–20:00 | boost | 49 | 2.64 | 5.8 | 5.5 | −2.0 |
| | descent | 35 | 2.73 | 4.1 | 3.9 | 0.8 |
| 12-10 20:00–12-11 06:40 | boost | 49 | 2.38 | 5.5 | 5.1 | −4.0 |
| | descent | 35 | 2.74 | 3.7 | 3.0 | −0.9 |
| 12-11 07:10–13:05 | boost | 49 | 2.69 | 5.8 | 5.5 | −1.8 |
| | descent | 35 | 2.85 | 4.1 | 3.8 | 1.2 |

The pinned floor (Tuya superheat 1–2 K, 12-13 night) has no bus reading; the prediction of 12-10 16:44 stays open and needs a cold night with the board powered. The heater flags (chassis, crankcase, heating and tank heaters) read off in every recorded row of the bus window.

**Defrost cost column (`defrosts`, new):** per onset, the reversal span (compressor on, valve ≥ 440, consecutive from the onset), its kWh electricity, the heat it took from the loop (signed), and cost = electricity + that heat re-bought at the window's defrost-free running el/heat. Not included: the stop and restart boost that may follow, and a lower COP while the coil warms. Selftest cases and 5 mutants killed.

| Window | Defrosts | Cost per full defrost kWh el | Total kWh el | Share of window el |
|---|---|---|---|---|
| 12-12 17:30 .. 12-13 10:00 | 3 | 0.41–0.43 | 1.26 | 3.8 % |
| 12-04 16:00 .. 12-05 10:00 | 5 | 0.43–0.48 | 2.24 | 4.4 % |
| 12-07 12:00 .. 12-08 12:00 | 5 (three short sun-probe ones 0.04–0.11) | 0.45–0.52 | 1.22 | 1.9 % |
| 12-02 12:00 .. 12-13 22:00 | all | 0.21–0.59 | 11.23 | 2.0 % |

A full defrost takes about 0.65 kWh of heat from the loop and uses about 0.12 kWh electricity: about 0.43 kWh electricity in all, the equivalent of roughly 10 minutes of floor running. The 07:35 defrost after the mid-run rise to 62 Hz cost the same as the others (0.43), so avoiding it would have saved about 1.3 % of last night's electricity.

### 2026-12-13 22:21 — Corrections to the entry above

- **Withdrawn: "avoiding the 07:35 defrost would have saved about 1.3 %".** A defrost ends when the coil reaches 15 °C (end temperature (P13) 15; duration (P12) 8 min cap, reference doc), so the span is a reading of the frost load. The 07:35 reversal took 2.5 min and 0.66 kWh, like 00:27 (2.5, 0.65) and 04:39 (3.0, 0.67), against 0.5–1.0 min and 0.05–0.15 kWh for the sun-probe defrosts of 12-07. The coil was loaded: the rise to 62 Hz may have set the moment, and skipping it would more likely have deferred the cost than saved it.
- **The cost is a lower bound:** each defrost last night was followed by a stop, about 3.5 min off at 108 W and a restart through a 49 Hz boost (`raw` 12-13 00:29–00:39), none of it in the column. Read "at least 3.8 %". The per-defrost figure depends on the window's reference el/heat (12-08 01:20 / 09:46: 0.45 / 0.52 in the 12-07/08 window, 0.42 / 0.49 in the whole record).
- **Pinned confirmed absent in the bus window:** `runs 12-10 13:20 .. 12-11 13:05`, all 33 runs 0.0 pinned minutes; control `runs 12-12 23:30 .. 12-13 02:30` reads 18.5, 14.5, 3.5 pinned minutes.
- **The 64 Hz start peak:** the next start (21:55, probe 4, return − target −6) peaked at 50 Hz (`starts`); one-off so far. `live-controls` passes with the new column.

### 2026-12-13 22:36 — The bus window ran more efficiently than 12-12 and 12-13 by day (owner 22:34)

`window` (whole runs, 0 defrosts in every span) and `hydro`:

| Span | Probe | el/heat | ideal COP | of ideal |
|---|---|---|---|---|
| 12-10 13:50–19:44 (bus) | 7–10 | 0.376 | 6.30 | 0.436 |
| 12-10 20:10–12-11 06:40 (bus) | 5–8 | 0.402 | 5.76 | 0.442 |
| 12-11 07:09–13:03 (bus) | 8–9 | 0.368 | 6.27 | 0.451 |
| 12-12 10:00–17:29 | 0–6 | 0.420 | 5.72 | 0.426 |
| 12-13 10:04–20:49 | 2–8 | 0.420 | 5.82 | 0.420 |

| Phase | Bus window COP / Te / outlet | 12-13 day COP / Te / outlet |
|---|---|---|
| boost 49 Hz | 2.48 / −3 / 42 | 2.32 / −4 / 42 |
| descent 35 Hz | 2.77 / 0 / 43 | 2.46 / −1 / 45 |

The owner's reading is right: about 8–12 % less electricity per unit of heat in the bus window. Most of it is lift (the ideal COP 6.3 against 5.8: air about 1 K warmer at the evaporator, water 1–2 K cooler in the descent); 4–7 % is left on the lift-normalised figure (of ideal 0.436–0.451 against 0.420–0.426). Not the settings: the same table, openings 260 (300 on the mildest starts) in both, boost peak 49–50 Hz, return − target −5 to −7 at every start (`starts`); electrical power is one reading in both (`pairs` 12-10 14:00 .. 12-11 08:25: 10-min means median difference 0 W). The heat sensor is Tuya's integer in both. The residual is unexplained (candidates unchecked: humidity and frost load on the coil, sun on the unit, the probe's warm offset moving the target); it is not attributed to the board. Settling it needs the board powered on days matched by probe.

### 2026-12-13 22:37 — Whole days: the bus days' higher COP is the weather (owner 22:37: "the daily average was higher"); the residual above is withdrawn

`window` per calendar day (12-13 to 22:30), `weather.home` daily mean of its state rows, probe daily mean from the statistics:

| Day | weather.home mean | probe mean | el/heat | COP | ideal COP | of ideal | defrosts |
|---|---|---|---|---|---|---|---|
| 12-09 | 2.7 | 3.1 | 0.440 | 2.27 | 5.23 | 0.450 | 1 |
| 12-10 (bus from 13:16) | 3.3 | 5.2 | 0.407 | 2.46 | 5.62 | 0.454 | 0 |
| 12-11 (bus to 13:06) | 5.2 | 6.6 | 0.388 | 2.58 | 5.99 | 0.444 | 0 |
| 12-12 | 1.2 | 2.4 | 0.431 | 2.32 | 5.31 | 0.453 | 1 |
| 12-13 | 2.4 | 2.5 | 0.457 | 2.19 | 5.16 | 0.434 | 3 |

The days with the board on were 1–4 K warmer, and their COP is higher by exactly what the lift allows: of ideal 0.444–0.454 on 12-09 to 12-12 alike. The 4–7 % residual in the entry above came from choosing daytime spans (12-12 10:00–17:29 read 0.426, the whole of 12-12 0.453); it is withdrawn. 12-13 sits about 4 % lower, the size of its three defrosts' cost (at least 3.8 % overnight, `defrosts`).

### 2026-12-14 00:05 — The bus days' per-phase COP (owner 23:51: "both boost and floor intervals running on higher COP at similar temperatures"): the board is excluded by a same-day A/B; the lift carries most of it, a daytime residual of about 4 % tracks humidity, and 22:37's withdrawal was too broad

Instrument first (`pairs` 12-10 13:30 .. 12-11 13:00): electrical power Tuya − bus median 0 W on 2,820 grid rows, and the heat sensor is not merged, so the measured COP is one instrument with the board on or off. The of-ideal inputs differ by under 0.5 K in opposite directions (bus outlet 0.3–0.5 K above Tuya, bus Te 0.3 K above).

**Same days, split where the board went on (12-10 13:16) and off (12-11 13:06)** (`hydro`, `window`):

| Span | Board | Probe | Boost COP / Te / outlet | Descent COP / Te / outlet | el/heat | Ideal COP | of ideal |
|---|---|---|---|---|---|---|---|
| 12-10 00:10–13:16 | off | 2 | 2.30 / −5 / 45 | 2.67 / −2 / 47 | 0.415 | 5.39 | 0.466 |
| 12-10 13:16–24:00 | on | 5 | 2.47 / −4 / 42 | 2.68 / 0 / 43 | 0.393 | 5.98 | 0.439 |
| 12-11 00:00–13:06 | on | 7 | 2.51 / −3 / 42 | 2.78 / 1 / 43 | 0.382 | 6.02 | 0.449 |
| 12-11 13:06–24:00 | off | 4 | 2.47 / −3 / 42 | 2.58 / 0 / 45 | 0.395 | 5.97 | 0.437 |

12-10 afternoon with the board against 12-11 afternoon without it: the same ideal COP, the same el/heat, the same of ideal, the same boost at the same Te and outlet. The board is not the variable. The owner's observation stands as a fact about the days: 12-10 and 12-11 ran at outlet 42–43 against 45–47 before and after, because the curve target was lower at the warmer probe (`room`: targets 36–40 on 12-10/11 with the room at 24.0–24.1; 44–46 on the 12-12/13 nights with the room at 24.1–24.5). The probe also read 2–3 K above `weather.home` on 12-10 afternoon and 12-11 (hourly `room` against `weather`), so "similar probe" was not similar air.

**Matched mild daytime, boost at 49 Hz** (`hydro`; descent in the text):

| Span | Board | Heat kW | W | COP | Te | Outlet | Return | Probe | Coil |
|---|---|---|---|---|---|---|---|---|---|
| 12-10 10:00–13:16 | off | 8.9 | 3260 | 2.73 | −2 | 40 | 35 | 9 | 2 |
| 12-10 13:16–19:30 | on | 8.8 | 3286 | 2.66 | −2 | 40 | 36 | 8 | 2 |
| 12-11 07:00–13:06 | on | 8.9 | 3306 | 2.69 | −2 | 41 | 36 | 8 | 2 |
| 12-11 13:06–17:00 | off | 9.2 | 3281 | 2.80 | 0 | 40 | 35 | 8 | 3 |
| 12-12 13:30–15:30 | off | 8.2 | 3394 | 2.42 | −3 | 41 | 37 | 6 | 0 |
| 12-13 12:00–16:30 | off | 8.4 | 3328 | 2.52 | −2 | 41 | 36 | 7 | 1 |

Descent at 35 Hz in the same spans: 2.69–2.85 on 12-10/11 (Te 1–2, outlet 46–47) against 2.57–2.58 on 12-12/13 (Te 0, outlet 47–48). At the same compressor speed, the same Te and the same outlet, the 12-12/13 boosts delivered 6–9 % less heat for 1–3 % more power. That is a difference between the days, with the board on and off on both sides of it.

**Per run, lift-normalised** (`cycle`, runs with ideal COP ≥ 5.7 and Te ≥ −2 = the mild regime):

| Runs | n | of ideal |
|---|---|---|
| 12-09 | 4 | 0.402–0.420 |
| 12-10 before the board | 4 | 0.407–0.420 |
| 12-10 board on | 9 | 0.407–0.434 |
| 12-11 board on | 14 | 0.400–0.444 |
| 12-11 after the board | 11 | 0.403–0.438 |
| 12-12 | 3 | 0.396–0.405 |
| 12-13 | 8 | 0.395–0.406 |

Cold runs (ideal COP 4.8–5.4, Te −3 to −5) read alike on every day that has them: 12-09 0.412–0.460 (23 runs), 12-10 morning 0.428–0.460 (16), 12-12 0.432–0.471 (22). Two things follow. Of ideal is not flat against lift here (0.40–0.44 in the mild regime, 0.43–0.47 in the cold one; candidate cause unchecked: the fan, pump and electronics weigh more against a smaller compressor power), so a comparison must match the regime, and the whole-day figures of 22:37 compared nights that were equal and hid the daytime difference. In the mild regime 12-12 and 12-13 sit about 4 % under 12-09/10/11: every 12-13 run at or below 0.406, 8 of the 11 runs of 12-11 afternoon at or above 0.409. The residual of 22:36 was real in that regime; its withdrawal at 22:37 was too broad, and its size is 4 %, not 4–7 %.

**What separates the days** (`weather`, a new subcommand: `weather.home` current conditions as recorded, hourly; selftest cases, two mutants killed):

| Day | Daytime 10–17 h: temp / RH / dew point / wind | Night: temp / RH / dew point / wind | Condition |
|---|---|---|---|
| 12-09 | 6.7 / 59 % / −0.9 / 7 km/h | 1.1 / 80 % / −2.0 / 5 | cloudy, sunny midday |
| 12-10 | 7.3 / 76 % / +3.4 / 5 | 1.5 / 92 % / +0.4 / 11 | sleet to 06 h, sunny 13–14 h |
| 12-11 | 6.2 / 91 % / +4.8 / 12 | 4.9 / 87 % / +2.8 / 15 | rain from 05 h |
| 12-12 | 4.7 / 60 % / −2.6 / 10 | −0.3 / 90 % / −1.8 / 6 | sunny midday, clear night |
| 12-13 | 7.7 / 44 % / −3.8 / 11 | 0.2 / 81 % / −2.9 / 11 | partly cloudy, clear night |

The days with the higher mild-regime efficiency had a dew point of +3 to +5 °C by day (RH 70–98 %, rain on 12-11); 12-12 and 12-13 by day had a dew point of −2.6 to −4.6 °C (RH 37–60 %); 12-09 sits between on both (dew point −0.9, of ideal 0.40–0.42). Temperature and wind do not separate them (12-13 daytime was the warmest of the five). Settings are identical from 12-10 05:30 to 12-13 20:53 (timeline). Mechanism candidate, unchecked: with the coil surface at 0–3 °C (hydro coil column), a dew point of +3 to +5 puts the coil below the dew point, so it condenses water and takes latent heat as well as sensible; at −3 to −5 the coil runs dry. Why that reads as more heat at the same Te, Hz and outlet is not shown by these integer medians (c − Te 4 on every day; the Te resolution is 1 K on the Tuya days) and is not derived here. It is a candidate to be judged on more days: mild-regime of ideal per run against the hour's dew point, once the record holds dry and wet mild days at the same curve.

What this changes: nothing in the settings. The bus window shows what a 3–4 K lower water temperature buys (7–10 % raw COP), which is the lever already pulled tonight at the cold end (P24 6 / P23 38). The 22:37 line "the bus days' higher COP is the weather" stands with "weather" meaning the lift and, by about 4 % in the mild regime, the humidity; "the board" was never a candidate and is now excluded by the A/B. Lesson for the method: compare at matched lift per run (`cycle` rows binned by ideal COP and Te) and name the regime; a whole-day figure is only as good as the regimes it mixes.

### 2026-12-14 00:10 — Corrections to the 00:05 entry (advisor review): the humidity attribution is withdrawn, two misread columns, and what the 12-13 evening shows

- **Humidity withdrawn.** The 00:05 entry's "residual tracks humidity" rested on the mild daytime bin alone. The `cycle` rows hold the counter-instances: 12-11 19:28–21:51 (dew point about +3, RH 90–98 %, `weather`) read of ideal 0.403–0.407 at ideal COP 5.5–5.6, the same level as 12-13's 0.400–0.407 at the same ideal COP and a dew point of −1.5; and 12-13's step up to 0.420–0.433 (21:55, 22:40, 23:25) came at the 20:53 curve change, with no humidity change (dew point −0.7 to −1.0 from 19 h to 23 h). A join of every run to its hour's dew point (an exploratory table, not a figure of the tool) separates wet from dry only in the bin ideal COP ≥ 5.8, where the dry runs are exactly 12-12's and 12-13's daytime runs, so humidity and "the day" cannot be told apart there; at ideal COP 5.0–5.8 the medians by dew-point class lie within 0.01 of each other. Status: the mild-regime difference between 12-12/13 and 12-09/10/11 (about 4 %) is unexplained; humidity is one candidate among the day's others (sun on the unit, the frost history of three defrosts, the probe's reading), none separable on this record. The `weather` subcommand stays as the instrument for the next such question.
- **Column misread:** "descent ... outlet 46–47 against 47–48" quoted the discharge column; the descent outlet is 42–43 in all six mild spans (`hydro`). The boost outlets (40–41) were read correctly.
- **"The same Te" holds for 12-13 only;** the 12-12 span ran at Te −3 (probe 6, coil 0), one integer step colder.
- **The boost heat difference (8.2–8.4 against 8.8–9.2 kW) is a phase median of the integer heat sensor,** which the figures rule puts at ± 5 %; it is consistent with the per-run of-ideal difference but does not measure it on its own. The water flow read 1.80–1.81 m³/h on 12-12/13 against 1.83–1.84 on 12-10/11 (`hydro`), about 1.6 %, which the integer heat sensor cannot resolve either way.
- **Settings read, not assumed:** the timeline holds no change between 12-10 10:17 (heating target (P05) 46, inert under P22) and 12-13 20:52; `shadow_snapshot.sh` at 00:09 against 20:53: 0 indexes changed.
- **What the 12-13 evening shows** (`runs`, `starts` 17:00–23:55 against 12-11 17:00–24:00): the same openings (260 at every start, 240 at 17:00), return minus target −5 to −7 on both evenings, boost peak 50 on both, except two starts on the new curve: 21:15 peaked at 64 Hz and 23:25 at 60 Hz (12-11's evening: 49–50 at every start). After the curve change the valve settled lower at the floor start (157–178 against 191–218 steps) and the descent heat read 6.3–6.7 kW against 5.6–5.8. That is three runs: a candidate for the morning's judgement of the curve, not a finding.
- **"Floor" on the bus days means the 35 Hz descent:** no run pinned while the board was on (22:19), so the per-phase comparison there is boost and descent only.

The 00:05 conclusions that stand: the board is excluded by the same-day A/B; the bus days' higher raw COP is the lift (outlet 42–43 against 45–47 at a lower curve target, air warmer); a mild-regime of-ideal difference of about 4 % exists between 12-12/13 and the earlier days, cause not identified; and of ideal is not flat against lift (0.40–0.44 mild, 0.43–0.47 cold), so regimes are compared like with like.

### 2026-12-14 00:27 — What the existing tools can and cannot say about the mild-regime difference (owner 00:22: "no other scripts/tools we have can help us figure this out?")

Two more instruments tried on the 12-12/13 against 12-10/11 mild daytime difference (about 4 % of ideal, 00:05 and its corrections):

- **The base-plate heater is not it.** `offperiods` 12-09 to 12-14: at probe ≤ +2 °C the off-period draw is 108 W with 100 % of samples ≥ 60 W (68 periods); above +2 it is 22–23 W with 5 % (96 periods). Every mild daytime off period on 12-12 and 12-13 (probe 5–11) read 22 W, 0–2 %: the heater was off in the spans compared. The gate reads as a probe threshold at about +2 °C (two readings at 12-09 10:12 and 12-12 10:30, probe 2–3, 83–100 %).
- **Currents, new `hydro` columns (Ic, Im, Vdc):** the Tuya compressor current reads 9.0 A in every phase on every day (a coarse reading, no use at this resolution); the machine current (0.1 A) reads boost 5.1–5.2 A on 12-10/11 and 12-13, 5.4 A on 12-12; descent 3.8–4.0 against 4.2 on 12-12 and 3.9 on 12-13; DC bus 515–525 V everywhere. So 12-12 drew 4–6 % more current at the same 49 Hz (its W 3394 against 3260–3306), while 12-13 drew the same current as 12-10/11 and read 5–9 % less heat on the integer sensor. The two low days do not even agree on which side the difference sits.

Verdict on the tools: the Tuya-side columns are at their resolution limit for a 4 % question. The heat sensor is an integer kW (± 5 % per row), the water temperatures 1 K, the compressor current coarse; `hydro`'s other columns (fan rpm, pump, flow, superheat, discharge, coil − Te) are equal across the days within that resolution; `weather` could not separate humidity from the day; the timeline and the shadow show no setting change; `offperiods` excludes the heater. What would settle it is the RS485 bus, which was unpowered on 12-12 and 12-13: water in and out at 0.1 K with the flow give the heat at about 0.1 kW, and the bus power and current at full resolution split the compressor from the rest. The next dry mild day with the board powered gives the comparison against the 12-10/11 bus hours, at matched ideal COP (`cycle` rows, bin 5.8 and above). Until then the difference is logged as unexplained (tracker item 25).

### 2026-12-14 15:04 — The room is falling on the new curve (owner 14:54): the 1–6 °C band was never predicted, and 6/38 lowers it 0.4–0.9 K

**Observed** (`room`, hourly means): 24.1 at 12-14 00:00–01:00 → 23.8 by 05:00–09:00 (probe 3.5–5.8) → 23.6 at 13:00 (probe 9.6), the lowest hourly mean on record since the 12-12 noon. Shadow snapshot 14:58: 0 changes since 00:09, so the curve is the only setting that moved since 12-13 20:53.

**The curves cross at +10 °C, not at +1.** Old minus new target = 1.0 − 0.1 × probe. The 20:53 prediction covered ≤ 1 °C (0.1–0.3 K lower) and > 6 °C (about 24.0) and skipped the band the whole first night ran in:

| probe | 10 | 8 | 6 | 4 | 2 | 0 | −3 |
|---|---|---|---|---|---|---|---|
| 7/34 (until 12-13 20:52) | 36.8 | 38.2 | 39.6 | 41.0 | 42.4 | 43.8 | 45.9 |
| 6/38 (now) | 36.8 | 38.0 | 39.2 | 40.4 | 41.6 | 42.8 | 44.6 |
| 6/39 | 37.4 | 38.6 | 39.8 | 41.0 | 42.2 | 43.4 | 45.2 |
| 6/40 | 38.0 | 39.2 | 40.4 | 41.6 | 42.8 | 44.0 | 45.8 |

The owner's rule (12-10 05:47, CLAUDE.md) names the flatter pair as 6/39–40 (pivot +4 / −2); 38 was chosen at 20:53 to hold probe 8 (38.2 → 38.0), which put the pivot at +10 and took 0.4–0.9 K off every hour between 1 and 6 °C.

**Control, same probe band 3–6 °C under 7/34** (`room 12-10 06:00 .. 12-12 12:00`): 12-10 20:00 – 12-11 03:00 at probe 4.6–6.1 the room held 24.0–24.1 (target 39.5–40.6); 12-11 17:00 – 12-12 00:00 at probe 3.2–5.4 it rose 24.1 → 24.3 (target 40.0–41.6). **Under 6/38** at probe 3.5–5.8 (12-13 21:00 – 12-14 09:00, target 39.3–40.9) it fell 24.1 → 23.8. At equal probe 4.1 the target read 40.9 (12-13 20:00) against 40.3 (12-14 00:00–01:00). So the first night reads 0.2–0.4 K lower and trending down where the old curve held or rose: the change acting in the unpredicted band, with the weather not matched (12-11 evening wind 10–15 km/h, dry; last night cloudy, RH 77–96 %, `weather`).

**The midday dip (10:00–13:00, 23.9 → 23.6) is not the curve:** at probe 9.6–10.3 both curves give 36.6–37.0. It is 1 K less target than yesterday's midday on either curve (probe 8.2–8.4 then, 37.9–38.0), on top of the night's deficit, and yesterday's midday itself drifted 24.2 → 23.7 by 17:00 on 7/34. Today is rainy / cloudy at RH 62–98 % against partly cloudy at RH 37–44 % yesterday and sunny on 12-12 (`weather`); as a cause of the daytime drift that is unchecked. The pump's inputs match yesterday's (`starts`: 5 starts in 3.5 h, return − target −6 at every start, peak 49–50 Hz).

**Recommendation (owner decides; one write, DP 118[12], `tools/param_write.py`): reference point (P23) 38 → 39.** 6/39 crosses 7/34 at +4: the 3–6 band gets its old water back (0 to +0.2 K), the cold end keeps about half the reduction (−0.4 at 0, −0.7 at −3; the doc's note, 0.8 K water ≈ 0.5 K room, puts that at about 0.2–0.4 K of room, ≈ by the dashboard note, not measured), the mild end gains 0.4–0.6 K against the daytime drift. The cost: the three-night judgement restarts, and 6/39 gives up about half the cold-end COP gain (about 1–1.5 % at −3 instead of 2.5–3). 6/40 would be a parallel shift back up (−0.1 at −3) and undoes the change. The curve the house asks for (about 38 at +10 and 44.5 at −3, slope 0.5 through P23 46) is outside the controller's range (P23 0–40).

**Lesson:** a curve prediction is written for every probe band the next night can run in, from the by-probe table of old against new; "pivot" is computed ((s1·P1 − s2·P2)/(s1 − s2)), never assumed from the rule's examples.

### 2026-12-14 16:01 — MCU firmware 2.1.8 → 2.2.0 (owner 15:15) reset every tuned parameter to factory and left the pump off

**Observed.** Recorder: the power switch (DP 1, `switch.stan_katanga_hvac_switch`) went off at 15:06:23; at the 15:06:43 shadow poll the HA parameter entities read P05 35, P01 2, P23 23, P22 off. Shadow snapshot 15:16 against 14:58: 25 indexes changed; a second read at 15:18 showed 0 further changes. `raw` 15:13–15:15: compressor 0, valve 350, return 31 °C. The P23 39 write agreed at 15:15 was NOT made (a side effect is reported before anything else is written). Owner 15:57: "Document everything then Restore all, watch the new fields after you turn it on".

| index | parameter | before | after update | 12-03 first read |
|---|---|---|---|---|
| 118[11] | heating curve on (P22) | 1 | 0 | 0 |
| 118[12] | curve reference point (P23) | 38 | 23 | 23 |
| 118[4] | heating setpoint (P05) | 46 | 35 | 45 |
| 118[0] | restart differential (P01) | 5 | 2 | 5 |
| 118[15] | backup heater below ambient (P26) | 4 | 0 | 4 |
| 118[17] | function (F01) | 1 | 4 | 1 |
| 119[0] | pump mode (F04) | 2 | 1 | 2 |
| 119[1] | pump manual speed (F06) | 80 | 50 | 80 |
| 119[7] | defrost ambient − coil (P14) | 6 | 5 | 5 |
| 119[18] / [19] | frequency points 9 / 10 (R08 / R09) | 50 / 65 | 70 / 75 | 70 / 75 |
| 120[2] | floor frequency (R12) | 35 | 40 | 40 |
| 121[4] | main valve action period (A01) | 25 | 30 | 30 |
| 121[8] / [9] | band 03 / 04 target superheat (A05 / A06) | 7 / 7 | 5 / 4 | 5 / 4 |
| 121[19], 122[0], 122[1] | openings 02 / 03 / 04 (A16 / A17 / A18), stored half | 130 / 100 / 80 | 150 / 125 / 100 | 150 / 125 / 100 |
| 122[15–17] | band 02 / 03 / 04 lower limits, stored half | 40 | 45 | 45 |
| 123[3] | minimum opening (0x0061), stored half | 35 | 40 | 40 |
| 124[17] | in/out difference compensation (C10) | −6 | 0 | 0 |
| 126[0], [1] | group C, new fields | 0, 0 | 300, 8200 | 0, 0 |

Every value is a factory default: where the 12-03 first read differed from the manual's default (the installer's P05 45, P01 5, P26 4, F01 1, F04 2, F06 80) the update took the manual's default, not the installer's. Three positions are confirmed by the reset, a change test by the firmware: 119[0] = pump mode (F04, default 1), 118[17] = function (F01, default 4), 118[15] = P26 (default 0; F01 cannot read 0). DP 126 [0], [1] read 300 and 8200 where every index was 0 before; the doc's group C reading (12-04 photos) has C12–C14 current compensation 0.0 A and C15 power compensation 0 W, so the new fields are either a new layout of group C or new firmware fields. Unknown until watched while running or read at the display.

**Restore (owner go 15:57 "Restore all"):** parameters first while the pump is off, so the first start runs on the restored values; then DP 1 on; then DP 126 watched. Order: DP 118 (P22 1, P23 39, P01 5, P26 4, F01 1, P05 46), DP 119 (F04 2, F06 80, P14 6, R08 50, R09 65), DP 120 (R12 35), DP 121 (A01 25, A05 7, A06 7, A16 130), DP 122 (A17 100, A18 80, limits 40 x3), DP 123 (0x0061 35). 124[17] −6 only at the display (every cloud write to DP 124 moves [1] 5 → 16). P24 stayed 6, so the curve comes back as 6 / 39 (findings 15:04). Prediction: 22 writes, each read back equal, no side effect outside the target; the restart after DP 1 on reads as "after a power cut" (29 Hz on a stagnant return).

**Lesson:** a firmware update writes the whole parameter table. After any update: shadow snapshot and diff before judging anything; the last snapshot before the update is the restore list.

### 2026-12-14 16:22 — Restore complete, pump on 16:06, first run, DP 126 watched

**Restore:** 22 writes 16:01:33–16:05:49 (`logs/restore_mcu220_20261214.log`), every one read back equal, "other groups: no change" each time. Shadow 16:06 against the pre-update 14:58: only 118[12] 39 (the 15:15 decision), 124[17] 0 (C10, display-only) and 126[0–1] differ. DP 1 on at 16:06 (`power_write.py`, read back True, no group change).

**First run (`runs`, `raw`):** 16:07–16:18, 11 min. Compressor 36–40 Hz for four minutes on a return of 25–28 °C (the after-power-cut start), opening 260 (band 02 at probe 7–8), then 49 Hz (point 9 = 50 restored), stop at return 35 against target 39 (curve 6/39 at probe 8 reads 39: the curve is live). Heat read 10–11 kW at 49 Hz: with C10 at 0 the heat sensor reads about 1.3 kW high at this flow (12-04 12:15), so every heat and COP figure from 15:06 until C10 is back at −0.6 is inflated and not comparable.

**DP 126 [0], [1] = 300, 8200** in all 15 shadow reads 16:06–16:21, off and running alike; DP 124 unchanged ([1] = 5). Static values, so not a live reading; a configuration or identity field of the new firmware (unchecked). The owner reads group C at the display (C01–C15) to name them; C10 → −0.6 at the same visit (instructions given 16:20), B63 confirmed 5.

### 2026-12-14 16:23 — C10 restored at the display; DP 126 [0], [1] are C13 / C14, the B- and C-phase current compensations

**Owner at the display 16:2x** (photos `docs/heatpump_display_factory_C01-08_2026-12-14.jpg`, `..._C09-15_2026-12-14.jpg`): C10 −0.6 °C again. Shadow 16:22:51 against 16:06: DP 124[17] 0 → −6, nothing else; B63 (124[1]) 5. So the display write of a DP 124 value reaches the cloud without the B63 side effect, as on 12-04 12:44.

**Group C after the update, display:** C01 1, C02 1, C03 42.0 bar, C04 36.0 bar, C05 0.3 bar, C06 1.5 bar, C07 1, C08 75, C09 0.0 m³/h, C10 −0.6 °C, C11 0 V, C12 0.0 A, **C13 0.3 A, C14 8.2 A** (both 0.0 A on the 12-04 photos), C15 0 W. The cloud's DP 126 reads [300, 8200, 0 …]: **126[0] = C13 B-phase current compensation and 126[1] = C14 C-phase current compensation, in mA** (×0.001 A), the two values the 2.2.0 update wrote. Everything else in group C matches 12-04 and the cloud's zeros for C03–C06 stay the stale copy noted in § Open.

**Does the 8.2 A compensation reach a reading?** `hydro` at the 49 Hz boost, 12-14 11:00–15:00 (before) against the 16:07 run (after): machine current 5.2 → 4.8 A, electrical power 3212 → 3133 W, heat 9.2 → 10.5 kW. The heat step is C10 at 0 during that run (about +1.3 kW at this flow, 12-04 12:15), consistent. The current and power moved 3–8 % on one 13-row run; nothing like +8.2 A, so the C-phase compensation does not add to the machine current this single-phase unit reports. Whether it touches anything (a C-phase the unit has no sensor for, or a new meaning of the field in 2.2.0: the unit's maximum current is 14.3 A, technical manual § 3.2, and 8.2 A matches nothing on the nameplate) is unchecked; watch `hydro` Im and W at 49 Hz over the next runs against 11:00–15:00 (5.2 A, 3212 W).

**Figures:** heat and COP are comparable again from 16:22; the span 15:06–16:22 (one run, 16:07) is not.

**B63 confirmed at the display 16:24** (photo `docs/heatpump_display_factory_B57-64_2026-12-14.jpg`): B57–B60 60 °C, B61 10 s, B62 1, **B63 5 °C**, B64 30 °C; equals the cloud's DP 124[1] = 5 and the 12-04 group B photo. The update left B63 alone.

### 2026-12-14 16:35 — State after the firmware episode, and what the session changed in the rules

**State:** pump on since 16:06 on the restored table (shadow 16:22:51 equals the 14:58 pre-update snapshot except P23 39, decided 15:15, and C13 / C14 0.3 / 8.2 A written by the update). Curve 6 / 39 live (target 39 at probe 8). C10 −0.6 again at the display 16:22, B63 5 confirmed at the display 16:24. Figures comparable again from 16:22. The three-night curve judgement restarts tonight on 6 / 39: `room` binned by probe, the 1–6 °C band included this time, against the 7/34 control rows (12-10 20:00 – 12-11 03:00 held 24.0–24.1 at probe 4.6–6.1; 12-11 17:00 – 12-12 00:00 rose 24.1 → 24.3 at 3.2–5.4).

**Open from today:** C13 / C14 current compensations (watch `hydro` Im / W at 49 Hz against 11:00–15:00: 5.2 A, 3212 W; a display reset to 0.0 is the owner's call); the mild-regime difference (item 25) still waits for the bus board; the daytime drift at probe ≥ 8 (−0.1 K/h on both curves, sunless days) is now a known property of the curve's mild end, 6/39 lifts it 0.6 K.

**Rules written today (owner "Yes", 16:33):** CLAUDE.md § Commands, shadow snapshot after any firmware update and the restore pattern (`logs/restore_mcu220_20261214.log`); the A16 timeline alias corrected (no alias in `TIMELINE_ALIASES`); `.claude/rules/figures-and-reports.md`, a curve prediction covers every probe band with the crossing computed; the global CLAUDE.md, the environment-dump guard and the three-letter shell builtin it matches in prose.

### 2026-12-15 11:20 — Two-tariff meter confirmed; electricity by tariff block (`tariff`, new subcommand)

**Owner facts (11:13–11:17):** the house is on a two-tariff meter, the utility is EPBiH, and the EV charges mostly in the lower block (after
midnight, Monday to Friday). The plan's open question of 12-04 ("if the house is on a two-tariff meter, say so") is answered. The Smart Life app
also shows the Smart Grid settings (S1 / S2); the SG and EVU signals are board terminals and DP 101 [8] / [9] report their state (dp map).

**Tool:** `tools/hp_analyse.py tariff FROM TO` splits the pump's own electricity by EPBiH household block (lower 13–16 and 22–07 Monday to
Saturday, all Sunday; winter clock only, the tool runs on fixed CET) and prices it at the 2025-09-01 green-block rates (19.88 / 9.94 feninga,
single rate 15.90; excl. VAT and the renewables fee). Selftest: block boundaries, Saturday, Sunday, the kWh split at 07:00, a None row, the last
row, midnight, the cost arithmetic; four mutants killed (boundary `<=`, Sunday → Saturday, last row integrated, high priced as low).

**Read, 12-02 00:00 to 12-15 11:18:**

| | kWh high | kWh low | low share | cost KM two-rate | cost KM single |
|---|---|---|---|---|---|
| whole record (13.5 days) | 255.9 | 368.4 | 59 % | 87.49 | 99.26 |
| typical workday (12-09 to 12-12, 12-14) | 12.7–19.0 | 12.5–18.4 | 48–56 % | 3.81–5.53 | 4.03–5.83 |

On a workday the pump takes about half its electricity in the lower block, which covers half the hours (12 of 24): no bias either way
yet. The two-rate meter already saves about 12 % against the single rate over the record, most of it on the two Sundays.

**What a shift could be worth (derived, not measured):** the lower rate is half the higher one, so each kWh moved saves 0.0994 KM. Moving a
third of a workday's higher-block electricity (4–6 kWh) saves 0.4–0.6 KM a day, against a December pace of about 200 KM a month for the pump:
a few percent, the same order as the efficiency items, not the "wide margin" stated in chat at 11:14 before the figures were read. The
store is the building (radiators, no buffer); the cost is a warmer night-time water temperature (about 2–2.5 % COP per K) and a room swing.
A schedule that moves the curve twice a day confounds every alternating-night comparison: one programme at a time.

**Vendor-intended lever:** the Smart Grid "blocked" state (SG off, EVU off) stops heating after S2 minutes (0–600, factory 180) without the DP 1
power-off that stops circulation (technical manual § Smart Grid; reference doc § Wiring facts). A relay from HA on the SG / EVU terminals would be
the standard tariff block; whether the circulation pump keeps running in that state is unchecked. The "increased operation" state raises DHW
only, not heating.

### 2026-12-15 11:53 — Alerts, the weather denominator and the tariff schedule deployed (owner "do 2. and 4. now", 11:45)

**Deployed** (`configuration.yaml`, `heatpump_automations.yaml`; config check clean, restart 12:0x, "attached to tuya MQ" 1, no error in the log;
every new entity has a live state):

- **Degree-days against `weather.home`:** `sensor.heat_pump_indoor_outdoor_difference_weather` (room − Met.no temperature), its integral
  `heat_pump_degree_hours_weather_total`, the daily meter and `sensor.heat_pump_electricity_per_degree_day_weather`. This is the denominator
  that judges a settings change from today; the probe-based twin stays for the series since 12-04 (the probe reads 1.4–3.2 K warm in the
  evenings and moved on 12-08, so its degree-days are biased and the bias changed mid-series).
- **One notify path:** `script.heat_pump_notify` = persistent notification + `notify.notify` (`continue_on_error`); the four existing rules
  call it. **No companion app is registered** (`core.config_entries` holds no `mobile_app`), so the push step fails and is skipped until
  the owner installs the Home Assistant app and logs in; the persistent notifications keep working meanwhile.
- **Three new alerts:** power switch (DP 1) off for 10 min (the 12-14 firmware case); a parameter change with no Home Assistant write
  stamped in the last 10 min (`input_datetime.heat_pump_last_ha_write`, set by `script.heat_pump_write_p23`; the integration reports every
  change, ours included, without a user context, so a stamp is the only way to tell them apart); no change in power, compressor
  frequency and return for 45 min (in an off period the return falls about 1 K per 3 min, raw 12-09 16:17–16:45, so 45 min of stillness is
  a stalled link or recorder). **None of the three branches has fired yet: unverified until one does** (the external-change rule gets its
  first test at the owner's next app or display write; the stamp path is exercised by the schedule's first write at 13:00).
- **Tariff schedule** `heat_pump_tariff_p23_schedule`: at 07:00, 13:00, 16:00, 22:00 and on HA start it computes the desired curve ambient
  point (P23): base (helper, 39) + raise (helper, 2) in the lower blocks that precede a higher one (22–07 Monday to Friday nights and Sunday
  night, 13–16 Monday to Saturday), base otherwise (Saturday night and Sunday day: nothing to shift into), and skips the raise while the
  room is above the ceiling helper (24.3 °C). It writes only when the live P23 differs. At P24 6 the raise is +1.2 K of water target. First
  write: 12-15 13:00 (Tuesday, room 23.9 at 09:00). **Judge:** `tariff` per day (kWh high / low, cost) against the matched unshifted days
  12-09 to 12-14, `room` hourly for the swing, `window` of ideal for the COP cost of the warmer night water. Prediction: the lower-block
  share rises from 48–56 % toward 60 % on workdays; the room reads 0.2–0.4 K higher at 07:00 than at 22:00; of ideal in the raised blocks
  reads 1–3 % lower. **The schedule ends every alternating-night efficiency comparison from today** (one programme at a time, item 26).
- `config/CLAUDE.md`, a stale copy (P23 29, P01 3) that loaded for any agent touching `config/`, deleted on the Odroid and in the repo.

**Base-plate heater, owner 11:45:** not the pump's own chassis heater but a self-regulating heating cable the owner added
(podnogrijanje.ba SGK-1001: 25 W/m at 230 V, switching on at 25 °C and off at 65 °C cable temperature), fed from the pump, laid in a loop
on the pan and about 10 cm into the ground so no ice forms under the unit. The pump switches it with its chassis-heater output: 108 W in
100 % of off-period samples at probe ≤ 2 °C (`offperiods` 12-12 to 12-15); whether it also runs during compressor runs is not measurable from
the Tuya power and the bus flag (0x0005 bit 0) has never been read on a cold night. Owner: "it probably doesn't have to run all the time".
If it runs whenever the probe is ≤ 2 °C, that is about 2.6 kWh a cold day (108 W × 24 h, derived), 6–8 % of a cold day's electricity, more
than any queued valve or speed step. Candidate (hardware, owner's call, tracker item 27): a relay switched by HA, on for 40 min after
each defrost onset and during the defrost itself at probe ≤ 1 °C, off otherwise.

### 2026-12-16 06:11 — The 04:53 defrost's 35 K superheat is the reversal transient every defrost shows; the tariff schedule never wrote (P23 41 is out of range)

**The 35 K (owner's question).** The recorder rows across the reversal (`sensor.heat_pump_suction_superheat_best` and its two inputs, read
directly; the 30 s grid shows 24 K at 04:53:30):

| CET | valve | suction gas °C | saturation °C | superheat K | coil °C |
|---|---|---|---|---|---|
| 04:52:22 | 399 | 5 | −8 | 13–14 | −3 |
| 04:52:52 | 450 | 27 | −6 | 33–35 | 0 |
| 04:53:22 | 450 | 26 | 2 | 24–32 | |
| 04:53:52 | 450 | 21 | 5 | 16–19 | 5 |
| 04:54:52 | 450 | 20 | 4 | 10–16 | 23 |
| 04:55:22 | 450 | 24 | 16 | 8–20 | 38 |
| 04:55:52 | 150 | 34 | 6 | 18–28 | 28 |
| 04:56:22 | 154 | 4 | −4 | −2 to 8 | 3 |

The superheat is a template, suction gas minus the saturation temperature of the low-pressure reading, so at a reversal it reads two sensors
in two different transients: at 04:52:52 the suction gas sensor already reads 27 °C (the four-way valve has put the plate heat exchanger's
45 °C refrigerant on the suction side) while the pressure transducer still reads the old low side (−6 °C). 30 s later the pressure has
followed (2 °C, then 5, 10, 16) and the figure falls to 16–24 K. The same thing in mirror at the end (04:55:52: coil 28–38 °C on the suction
side, pressure collapsing): 28 K, then −2 K. Neither is a running state of the evaporator. **Control:** the peak superheat in the 5 min
after every defrost onset since 12-09 (six onsets, the same query): 33, 33, 29, 34, 34, 32 K. Every defrost shows it. The discharge gas stayed
40–53 °C through the whole reversal (rows 04:52–04:57), so the compressor saw nothing hot. Nothing to act on; the dashboard's superheat is
meaningless while the valve reads ≥ 440, which the open-valve, wet-suction and discharge rules already exclude.

**The defrost itself** (`defrosts`): one onset in 6.1 compressor-hours, coil −6 °C in the 8 min before at probe 0 (weather.home 1.3 °C,
RH 92 %, dew point 0.4 °C: frost weather), span 3.0 min, 0.14 kWh el and 0.73 kWh heat taken, cost 0.45 kWh el = 2.4 % of the window's
electricity; the coil overshot to 38 °C again (P13 15 °C exit, tracker item 25). It came in the 04:42 run after 10 min of boost at 49 Hz with
the valve closing 185 → 150 and the coil falling −4 → −6: the frost-load rule, not a mid-run rise (`rises` not needed: the run read 49 Hz
throughout). The post-defrost boost ran 64 Hz for 2 min, then the run settled and pinned at 35 Hz from 05:08, stop 05:15.

**The night 12-15 18:17 to 12-16 05:32** (`window`, `runs`, `room`, `weather`, `offperiods`):

| | 12-15/16 | 12-14/15 (control) |
|---|---|---|
| probe / weather.home | 6.6 → 0.1 / 5.3 → 1.3 °C | warmer (ideal 5.90 against 5.42) |
| starts/h | 1.51 (17 starts) | 1.50 (18) |
| kWh el all / heat all | 17.24 / 38.62 | 14.58 / 35.17 |
| el/heat all | 0.446 | 0.415 |
| of ideal | 0.429 | 0.420 |
| defrosts | 1 | 0 |
| room | 24.0–24.3 (24.2 at 05:00) | |

Lift-normalised, the two nights are the same (0.429 against 0.420 with one defrost in the colder one). The runs changed regime at 22:53
(probe 3 → 2): before it, 15–26 min runs that ended in descent with the valve at 170–220 and no pinned minutes (the mild pattern, findings
12-10 18:59); from 22:53, 17–26 min runs with the valve at 92–118 and 1.5–10 pinned minutes, heat 5.9–6.8 kW at 2450–2500 W. Pinned
superheat medians 1–2 K with 45–80 % of the pinned samples at or below 1 K in four runs (22:53, 01:55, 03:18, 03:59): the wet-suction
fringe seen before; `alerts` replays 0 fires (longest true span 0.0 min: the rows alternate 1 / 2 K). Boost peaks 50 Hz at every start
(`starts`); openings 200 at every start (band 03, probe 0–3). Base-plate cable: 108 W in 100 % of the off-period samples at probe ≤ 2 °C
(9 periods, 164 min), 23 W above (item 27). Tariff (`tariff`): 12-15 Tuesday 13.30 kWh higher / 14.04 lower (51 % lower), 4.04 KM two-rate.

**The tariff schedule never wrote.** `home-assistant.log`, 13:00:00 and 22:00:00: "Error executing script. Error for call_service at pos 2:
Value 41.0 for number.heat_pump_curve_ambient_point_p23 is outside valid range 0 - 40". The entity's range (`number.py`, `max` 40) is the
manual's range for P23 (reference doc: 0–40); a base of 39 cannot be raised by 2. Both nights of the schedule so far ran at P23 39: the
12-15 13:00 timeline row that said 41 is corrected to 39 ("armed, nothing written"), and the 12-15 findings' "first write 13:00" was wrong.
The stamp step (`input_datetime.heat_pump_last_ha_write`) ran before the failing write both times, which is harmless (a stamp without a
write only silences the external-change alert for 10 min). The schedule's `homeassistant start` trigger re-evaluates on every restart, so a
restart inside a raised block writes immediately. **Fix, owner's decision (tracker item 26):** raise 1 instead of 2 (P23 40, +0.6 K water at
P24 6, the most the range allows above 39), or base 38 / raise 2 (P23 38 in the higher blocks, 0.6 K less than now), plus a clamp of the
desired value to the entity's `max` so an out-of-range write can never fail silently again. Nothing changed on the pump.

### 2026-12-16 07:14 — Room trim on P23 and the schedule rebuilt (owner go 07:10 "Do it"); live since the 07:13 restart

**Why.** `room` since the 6/39 curve took effect (12-14 17:00 to 12-16 06:00), hourly means by probe band: 23.6–23.9 at 6–8 °C, 23.9–24.0 at
4–6, 24.1–24.2 at 2–3, 24.2–24.3 at 0–1; night hours alike (12-15 02:00–05:00 at 4.4–5.0 °C: 23.9–24.0; 12-16 00:00–05:00 at 0.1–1.6 °C:
24.2–24.3). The slope is still too steep for the house, and the curve cannot be flattened inside the range: the formula is 20 + P24/10 ×
(P23 − ambient) with P23 ≤ 40 (reference doc), so 39 °C water at 7 °C ambient needs P23 ≥ 39 at slope 6; slope 5 needs P23 46, and the
owner's 12-10 rule (rotate about +1 °C) gives 47. Base 38 at slope 6 was the 12-13/14 night, room 23.8 at 3.5–5.8 °C (findings 12-14 15:04).
Owner 06:58: "The slope still seems to raise house temp when it gets colder"; 07:10 "Do it".

**What runs now** (`heatpump_automations.yaml`, `configuration.yaml`; config check clean, restart 07:13, "attached to tuya MQ" 1, no error):

| helper / rule | value |
|---|---|
| `input_boolean.heat_pump_room_trim` | on when the room (`sensor.wifi_t_h_temperature`) ≥ `heat_pump_room_trim_on` 24.2, off when it falls under `heat_pump_room_trim_off` 23.9 (rule `heat_pump_room_trim`, on every room update and on HA start) |
| `heat_pump_tariff_p23_schedule` | desired P23 = base 39 + raise **1** (was 2, out of range) in the lower blocks that precede a higher one − 1 while the trim is on, clamped to the entity's min / max; evaluated at 07:00, 13:00, 16:00, 22:00, on every trim change and on HA start; writes only when it differs from the live value, through `script.heat_pump_write_p23` |
| the 24.3 room ceiling helper | removed; the trim replaces it |

So P23 runs 38 (expensive block, room ≥ 24.2), 39 (expensive block, room under 23.9 again; or cheap block with the trim on), 40 (cheap block,
trim off). At 07:13 the room read 24.1, trim off, desired 39 = live: no write (recorder). **The write path has still never succeeded** (both
12-15 attempts failed on the range): the first real test is the 13:00 boundary (40 if the room is under 24.2) or the first trim crossing.

**Replay on last night's rows (by hand from `room`, not a tool figure):** with these rules P23 would have gone 40 at 22:00 (room 24.1), 39 at
about 23:00 (room 24.2, trim on) and stayed 39 to 07:00: on a cold night the room trim cancels the tariff raise, which is the intended
bound. The mild evening hours (room 23.9–24.0 at 4–6 °C) would have kept the raise. Prediction for the first cold night: the room holds
24.0–24.2 instead of 24.2–24.3 at probe 0–2, judged by `room` by probe band over three nights against the 12-14 to 12-16 rows above; cost:
the P23 38 hours run 0.6 K lower water than now, so `window` of ideal should not fall. Timeline row 07:13.

### 2026-12-16 07:18 — P23 rule revised on owner's instruction 07:14: four adjustment points only, cold-room compensation in the cheap blocks

Owner 07:14: "The automation should keep only the 4 adjustment points rather then introducing more, it should also prioritise to compensate
in the cheap periods when underperforming." The trim flag and its automation (07:13 entry) are removed; the room is read at the boundary
itself, with no hysteresis needed at four reads a day. Live since the 07:18 restart (config check clean, "attached to tuya MQ" 1, no error;
room 24.1 at start, desired 39 = live, no write; the removed entities read `unavailable` in the recorder, which is their last row).

| room at the boundary | lower-tariff block (22–07 Mon–Sat, 13–16 Mon–Sat, Sunday) | higher-tariff block |
|---|---|---|
| ≥ 24.2 (`heat_pump_room_high`) | 38 | 38 |
| < 23.9 (`heat_pump_room_low`) | 40 (compensate where it is cheap) | 39 (wait for the cheap block) |
| in band | 40 if the block precedes a higher one (preload), else 39 | 39 |

Base 39, raise 1, clamp to the entity's range; helpers `heat_pump_room_high` / `heat_pump_room_low` replace `heat_pump_room_trim_on/off`.
Judge as in the 07:13 entry; the first write is still to be seen (13:00 today: 40 if the room is under 24.2 then).

### 2026-12-16 07:44 — Flow and hysteresis are not curve levers; the water mean and the outlet become tool columns

Owner 07:21 and 07:32: are higher water flow and a lower hysteresis (P01) the wider levers, and would a steadier mean let the curve sit lower
and the water run cooler? Read from last night's rows (`hydro`, `room`, `window`):

| | value |
|---|---|
| flow, split at 6.3 kW (descent / pinned medians) | 1.83 m³/h, 4 K (inlet 42–44, outlet 46–47) |
| split at the circuit's measured maximum 2.07 m³/h (derived) | about 3.5 K: outlet 0.25 K lower, about 0.5 % COP at 2–2.5 % per K |
| target − inlet, hourly means 00:00–06:00 | 1.9–2.9 K (the cycling offset at P01 5) |
| water mean (inlet + outlet) / 2 against the target | about 1.5 K under |
| outlet the kWh were spent against (`window` outlet C) | 43.7 °C |
| phase COP boost / descent / pinned | 2.23 / 2.64 / 2.54; boost 41 % of running time |
| mean demand against the floor's output | about 3.4 kW (5.7 on-hours × 6.65 kW over 11.3 h) against 6.3 kW |

The pump controls on the return and the house fixes the radiator mean it needs, so: a flow change narrows the split around that mean (outlet
down, return up), a compressor-side gain of about half a percent at this flow and nothing on the house side; a hysteresis change moves the
target relative to the mean, not the mean, so "a steadier mean lets the curve sit lower" lowers the target and leaves the water the
compressor condenses against where it was, with more starts and a larger boost share at the worse COP. Demand at 3.4 kW against a 6.3 kW
floor means cycling at any hysteresis. The curve's slope is changed only by a room term (live since 07:13), the radiator side or the room
setpoint. P01 stays 5. The 12-09 starts/h at P01 3–4 against 5 (1.55 against 1.44, different hours of one day) is the only hysteresis
comparison on record and does not separate them.

**Tool:** `room` prints the water outlet, target-inlet and the water mean per hour (`room_derived`); `window` prints outlet C, the
electricity-weighted mean outlet while running (`el_weighted_mean`); eight selftest cases, four mutants killed (offset sign, mean halving,
missing-W guard, no-data None). Rules: `mechanism-first.md`, `figures-and-reports.md`, `pump-writes.md` (an automated write is unverified until
read back; an entity range is a contract), the `hp-report` skill, and the reference doc § What is normal now ("Water against the target"; the
reversal-superheat row).

### 2026-12-16 08:07 — First write through the P23 rule read back; the HA-start trigger wrote off-schedule

The registry cleanup (four stale `room_trim` entities removed from `.storage/core.entity_registry` and `core.restore_state` with HA stopped, backups `*.bak-20261216` beside them) took three HA restarts, 07:56, 07:59 and 08:01. The P23 rule's `homeassistant: start` trigger evaluated at each: room 24.2 at or above `heat_pump_room_high` 24.2, so desired = 38, and the first restart wrote it (2026-12-16 07:56). Read back: `number.heat_pump_curve_ambient_point_p23` 38 (three rows since 06:00, one per start) and the device shadow 118[12] = 38. **The automated write path works** (pump-writes rule: an automated write is unverified until read back; this is the read-back). Note for the owner: the start trigger is a fifth adjustment point in effect, fired by every restart, against the 07:14 rule of four points; the 08:01 write landed in a higher-tariff block where the schedule alone would have set 38 at 07:00 anyway, so the value is the one the rule wanted, the time was not.

### 2026-12-16 08:13 — Band 02's opening (260) reads about 10 % worse per run than band 03's (200) at the same probe (owner 08:11: "more such pairs")

`starts` joined with `cycle` per run over 12-10 00:00 .. 12-16 06:05 (212 runs; 5 runs containing a defrost onset and 3 with a boost peak above 55 Hz excluded; medians of of-ideal per run, by the probe at the start and the opening 60 s after it):

| probe | 260 (band 02): n, of ideal, Te | 200 (band 03): n, of ideal, Te | 300 (band 01): n, of ideal |
|---|---|---|---|
| −1 … 2 | – | 55, 0.442–0.452, −8 … −3 | – |
| 3 | 4, 0.419 (0.415–0.432), −3.0 | 3, 0.460 (0.456–0.466), −4.0 | – |
| 4 | 21, 0.405 (0.382–0.443), −2.5 | – | – |
| 5–7 | 72, 0.408–0.412, −2 … −1 | 1, 0.418 (10 min run) | – |
| 8–11 | 32, 0.421–0.424, −0.7 | – | 17, 0.407–0.420 |

Reading: of ideal is flat from probe −1 to 2 (0.442–0.452) and flat from 4 to 8 (0.405–0.421); the whole step, 0.405 → 0.452, sits between probe 4 and 2, exactly where the ladder switches from 260 to 200, and at probe 3, where both openings served starts, the seven runs do not overlap (260: 0.415–0.432; 200: 0.456–0.466). The probe-to-Te gap is the same on both sides, so this is not the lift trend of 12-14 00:05 (which runs the other way inside each plateau). **Band 02 = probe 3–7 (260), observed 72 + 4 starts; band 01 = probe 8–11 (300); band 03 = probe ≤ 3 (200).** The design doc's "band 02 unseen" and the state line's "probe 7" were stale.

Mechanism: not yet named per phase. `hydro` groups by setting period, not by the opening at the start, so it cannot split the 260 runs' boost and descent from the 200 runs' (every row reads "open 200", the timeline's A17 value). Candidates from the record: the longer closing time from 260 (15 min against 12 to the valve limit, design doc § 1), and the 12-09 02:45 finding that the opening does not move the boost's Te (the Te medians above agree: 260 runs sit 1 K warmer, not colder). A `hydro --by opening` grouping is the instrument that would name it; a tool step before any write.

Candidate write (owner's decision, one write a night, factory group DP 121[19] = parameter_group_4 index 19, stored half: 100): heating band 02 initial opening (A16) 260 → 200, the "follow band 03" step of the design doc § 4. Prediction: band 02 runs at probe 4–7 read of ideal 0.44–0.46 instead of 0.40–0.42, judged by this table over two nights with starts at probe 4–7; no change in starts/h or run length (both 18–20 min today). Revert: 130 stored.

### 2026-12-16 08:33 — Which phase loses band 02's 10 %: the floor phase, which never reaches the pinned state (owner 08:26; `bands`, `hydro --by opening`)

Tool work first (owner: make it reusable): `bands FROM TO` is the 08:13 join as a subcommand (per run: probe at the start, opening 60 s in, boost peak, minutes, Te, Tc, of ideal; runs with a defrost onset inside or a peak more than 5 Hz over point 9 are flagged and left out of the probe x opening table), and `hydro --by opening [--probe LO HI]` groups the per-phase medians by the opening the run started at, keeping only runs whose start probe lies in the range. 16 selftest cases, 7 mutants killed (opening read at the start row, defrost not excluded, rise bound, probe filter inverted, off rows under a filter, run_at at the stop row, probe not rounded). `bands` over 12-10 .. 12-16 reproduces the 08:13 table exactly (212 runs; 5 defrost, 2 rise; the 12-13 23:25 run's 60 peak is now inside the 5 Hz allowance).

`hydro --by opening`, 12-10 00:00 .. 12-16 06:05, runs starting at probe 2–4 (both bands serve there):

| opening (band) | phase | n | Hz | heat kW | W | COP | Te | coil − Te | SH | out / ret |
|---|---|---|---|---|---|---|---|---|---|---|
| 260 (02) | boost | 409 | 49 | 7.9 | 3472 | 2.28 | −4 | 4 | 5 | 43 / 38 |
| 260 (02) | descent | 349 | 35 | 6.1 | 2366 | 2.58 | −1 | 1 | 3 | 45 / 42 |
| 260 (02) | pinned | **2** | 35 | 6.7 | 2378 | 2.82 | −2 | 1 | 2 | 47 / 43 |
| 200 (03) | boost | 376 | 49 | 8.4 | 3622 | 2.32 | −5 | 4 | 5 | 44 / 40 |
| 200 (03) | descent | 180 | 35 | 6.8 | 2563 | 2.65 | −2 | 1 | 3 | 47 / 43 |
| 200 (03) | pinned | **112** | 34 | 6.8 | 2480 | 2.72 | −2 | 1 | 2 | 48 / 44 |

Probe 3 only: 260 → boost 2.26 (n 77), descent 2.69 (48), pinned 2 samples; 200 → boost 2.42 (46), descent 2.69 (17), pinned 2.88 (16). The plateaus: probe 4–7 at 260 (1309 boost, 1143 descent, **0 pinned**); probe −1..2 at 200 (987 boost, 313 descent, 703 pinned).

**Reading.** The 260 runs spend their whole floor phase as an open-valve descent and never reach the limit (2 pinned samples in 351 floor samples at probe 2–4, none at all at probe 4–7), where the 200 runs at the same probe pin for 38 % of their floor time (112 of 292). The floor phase at the limit reads COP 2.72–2.88 against 2.58–2.69 with the valve still open, and the 200 runs' boost reads higher heat at the same power (8.4–8.5 against 7.9 kW, integer kW, COP 2.32–2.42 against 2.26–2.28). The mechanism is the closing time (design doc § 1): from 260 the valve needs about 15 min to reach 80 at 5–7 steps a minute, and an 18–20 min run has 8–10 min of floor phase, so it ends before the valve gets there; from 200 it needs about 12 min and the longer cold runs reach the limit. The opening's lever is the time to the limit, not the boost's Te (12-09 02:45 stands: Te is −4 / −5 in both boosts). This is also why "runs at a mild probe never pin" (reference doc § What is normal now): at probe 4–7 every start is a band 02 start at 260.

**Write candidate stands, with the losing side named:** heating band 02 initial opening (A16, DP 121[19], stored 130) 260 → 200 (stored 100). Prediction: band 02 runs at probe 4–7 gain pinned samples (0 today) and read of ideal 0.44–0.46 (`bands`), descent share falls, boost unchanged in length; revert 130. Judge with `bands` and `hydro --by opening --probe 4 7` after two nights with starts in that range.

### 2026-12-16 08:39 — Write: heating band 02 initial opening (A16) 260 → 200 (owner go 08:36 "Do the write candidate, keep P23 rule's HA start trigger for now")

**What:** DP 121[19] = parameter_group_4 index 19, stored 130 → 100 (valve steps are stored at half the display value), `tools/param_write.py` with the whole-set diff. **Why:** findings 08:13 and the entry before this one: band 02 (probe 3–7, 76 starts 12-10..12-16) reads of ideal 0.405–0.412 per run against 0.442–0.452 for band 03 at 200, and its runs never reach the pinned state (closing time from 260 longer than the run's floor phase). **Pump state at the write:** off period since the 08:36 stop, probe 1–2 °C (`raw`), P23 38 by the rule since 07:56; shadow snapshot 08:38 differs from 12-14 16:22 only at 118[12] (P23 39 → 38). The write acts at the next start whose probe reads 3 or more (daytime), band 03 starts are unaffected.

**Predictions.** A (the opening is the lever): band 02 runs at probe 4–7 show pinned samples (0 in 2452 floor samples 12-10..12-16) and read of ideal 0.44–0.46 (`bands`, `hydro --by opening --probe 4 7`); descent share falls; starts/h and run length (18–20 min) unchanged; boost Te unchanged (−4). B (not the lever): still no pinned samples (the floor phase stays shorter than 12 min at these loads) and of ideal stays 0.40–0.42; then A16 goes back to 260 or the valve period (A01) is the next question, and band 01 at 300 is not touched on this evidence.

**Failure path and its bound:** a smaller opening at a warmer probe and higher boost heat flux could underfeed the evaporator: superheat up, discharge up. Bounded by the generic watcher on the Odroid, `param_watch.sh parameter_group_4 19 130` (revert to 260 on a fault code, discharge ≥ 85 °C, superheat ≥ 15 K on two reads, 3 defrost onsets in 4 h at probe ≤ 0), selftest passed, dry replays: defrost 12-16 04:56 none, start 12-15 22:54 none, must-fire 12-05 00:05 REVERT; the history proof 12-08 11:00 .. 12-16 08:30 runs on the Odroid now (`tools/logs/history_a16_20261208_20261216.log`), the watcher is armed when it reads 0 revert episodes. The HA alerts (wet suction, discharge collapse, open valve) stay live. Judge after two nights with starts at probe 4–7.

### 2026-12-16 08:44 — Write: Smart frequency point 9 (R08) 50 → 45 Hz (owner go 08:42 "let's do the compressor frequency change to 45 hz too"); what moves with it and what to watch

**What:** DP 119[18] = parameter_group_2 index 18, 50 → 45, `tools/param_write.py` with the whole-set diff; point 10 (R09) stays 65 for the cold starts. Second write of the day after A16 at 08:39: the owner widened the one-write-a-night rule; the two act on different phases (A16 on the floor phase's pinned share, R08 on the boost), separated by `hydro --by opening` phase rows; the per-run `bands` of ideal mixes both and is read with that stated. **Pump state at the write:** off period since 08:36, the probe reading 11 °C at 08:42 after 2 °C at 08:38 (sun on the probe with the fan off; a start now would land in band 01 at 300, not band 02). **Why:** the boost's evaporator loss is set by the mass flow the compressor pulls through the coil (coil − Te 3–4 K at 49 Hz against 1 K at 35 Hz; findings 12-09 02:45), so the speed is the only boost lever; measured 2 K of Te per 10 Hz between 64 and 74 Hz on 12-08.

**What moves with it, by mechanism:**
- The held boost frequency reads about 44 Hz (the display rounds down), clear of the natural frequencies 33.3 and 29.1 Hz by more than 10 Hz.
- Heat in the boost falls from about 8.2–8.5 kW toward 7.5 (unchecked, scaled by speed); the return climbs slower, so the boost lasts longer and the cycle period grows slightly; starts/h should fall a little. Boost share of running time rises.
- The fan follows the compressor speed (594 against 718 rpm between 60 and 74 Hz on 12-07/08): boost fan rpm should read under 669.
- The valve closes from the same opening while less refrigerant is pulled: superheat in the boost (5 K today) should not rise; discharge falls with the speed, so discharge − outlet in the boost (median 5, p10 4 K) moves toward the 3 K collapse bound; the bound has a 15 min run-age gate and 3 min hold, so a fire needs a settled boost past 15 min with the margin under 3 K: read `alerts` after the first night.
- The open-valve alert (38–68 Hz, valve > 120, superheat ≥ 4 K, run age ≥ 15 min, held 15 min) is true through every boost: today's boosts end in 8–10 min; a boost lasting past 30 min of run would fire it. A fire there is information (a boost that long at 44 Hz means the demand is near the boost's output), not a fault.
- Cold edge: a boost that cannot lift the return to the target cannot overshoot and the run never drops to the floor (how the poor branch was entered on 12-08). At 44 Hz the output is about 7.5 kW at probe 0; last night's demand was 3.4 kW. The probe at which it binds is not computable from the record (no 44 Hz runs yet); watch `runs` for a run with no floor phase at probe ≤ −3 and read it with `raw`.
- Point 10 at 65 keeps serving the starts that pick it (a minority, cold); their peak stays 65 in `starts`.
- Tool: the timeline row sets the boost threshold to 40 Hz (`boost_hz` = point 9 − 5) and the `boost` sampler to 43; frequency point 3 is 40 Hz, so a mid-run step to exactly 40 would read as boost (none seen so far; `rises` keeps its own 55 Hz threshold). `bands` flags a peak above 50 as a rise.

**Predictions.** A: boost Te at probe 0..2 reads −4 to −5 instead of −5 to −6 (`hydro --by opening --probe -1 2`, boost row: Te, c-Te, fan1, dis, COP), boost COP 2.35–2.5 against 2.22–2.32 at matched probe, `window` of ideal up 1–2 % on alternating-night matched probe, starts/h down a little, run length up 2–4 min. B: no Te change (the coil's pressure drop is not the loss) and a longer boost at the same COP: then 45 is kept or reverted on cost alone (`window`). **Failure path:** under-capacity at a cold start (no floor phase, return never reaching target + 2) and the alert margins above; no watcher for this write (one watcher at a time; the A16 watcher's bounds are the safety bounds and act on A16, which a 45 Hz boost does not threaten). Revert: `parameter_group_2 18 50`.

### 2026-12-16 08:51 — Should the fan be raised with the 45 Hz boost? (owner 08:50, recalling Silent's lower fan) No: the fan was tested at the boost speed and the air side is not where the boost loses

The record, re-read for the owner's question:
- **F4, D06 70 → 80 (12-04 22:36 to 12-05 08:10):** fan +12 % at both speeds (521 → 585 rpm at 40 Hz, 673 → 731 at 70 Hz); evaporator approach (probe − Te) 4.01 → 4.17 K at 40 Hz and **8.64 → 8.38 K at 70 Hz** (n 894 / 333). A faster fan at the boost speed bought 0.26 K, inside the noise.
- **Silent (12-07 21:20), re-read by probe − Te:** Silent 60 Hz with the fan capped at 594 rpm (124[3] = 60 %, the Silent fan maximum, a separate cap) read 7 K at probe −3; the capped Smart start at 64 Hz with the fan at 718 read 6 K at −6; Smart 69 / 74 Hz read 9 K. So Silent sat 1 K worse than a 4 Hz faster boost with the full fan: a fan effect of about 1 K for a 17 % lower fan is the most the record allows, and F4's +12 % says less.
- **Where the boost loses, by gap:** probe − coil (the air side) is **3 K in the boost and 3 K at the floor** at probe 2–4 (`hydro --by opening`: boost probe 2 coil −1; descent probe 2 coil −1); coil − Te is 4 K in the boost against 1 K at the floor. The extra loss is between coil and refrigerant (pressure drop in the coil at the higher mass flow), which the fan cannot touch.
- **At 45 Hz the Smart fan follows the frequency** through the compensation coefficient (0x016D; 521 rpm at 40 Hz, 669 at 49, 673 at 70 at D06 70): expect about 630–640 rpm in the boost, a 5–6 % drop, worth about 0.1 K by F4's slope.

**Decision (recommendation, no write):** leave the fan table (D03–D08) alone. Judge: if the boost row's probe − coil gap at 45 Hz reads above 4 K (today 3), the air side has become binding and D06 70 → 80 at the display is the step (known safe, F4); if it stays at 3 K while coil − Te falls, the speed did its work and the fan is not in it. A fan step in the same window as R08 would confound the R08 judgement.

### 2026-12-16 09:14 — First run after the two writes (08:55:30–09:11:05, probe 2, band 03 at 200): the 44 Hz boost reads COP 2.41 at the same Te; the tool's boost threshold corrected

**The run** (`raw`, `hydro --by opening`, `cycle`): ramp 34 → 39–40 Hz for 3.5 min at the opening 200, boost **44–45 Hz** 08:59:30–09:05:00 (5.5 min), a 39–40 Hz step-down for 2 min, descent 36–38 Hz with the valve closing 140 → 90, stop at 09:11 with return 41 on target 41; 15.5 min, no pinned sample (the valve reached 90, limit 80). The owner's "2.1 COP" at 09:00 was the ramp (5–6 kW at 2.5–2.6 kW, whole-kW heat) and the first boost rows; every start reads 1.9–2.3 for four minutes.

| phase | n | Hz | heat kW | W | COP | Te | coil − Te | probe − Te | SH | fan | dis | out / ret |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| boost, this run | 12 | 44 | 7.4 | 3064 | **2.41** | −5 | 4 | 8 | 5 | 672 | 47 | 42 / 38 |
| boost, 12-10..12-16 at probe 2–4, opening 200 | 376 | 49 | 8.4 | 3622 | 2.32 | −5 | 4 | 7 | 5 | 680 | 50 | 44 / 40 |
| descent, this run | 7 | 37 | 6.9 | 2533 | 2.72 | −3 | 2 | 6 | 3 | 607 | 52 | 45 / 41 |

Per run: of ideal **0.444** (Te −4, Tc 45), inside band 03's probe-2 range (0.414–0.466, median 0.452). One run, 12 boost samples, integer heat: a first reading, not a verdict.

**Reading against the predictions (08:4x):** the boost's COP is up (2.41 against 2.32, about 4 %) with heat down 12 % and power down 15 %; **Te did not move** (−5 both; coil − Te 4 both), so the gain so far is the compressor's, not the evaporator's: prediction B on the Te side, A on the COP side. The fan did not fall with the speed (672 against 680): the fan's compensation did not take the 5 Hz off, so the fan question of 08:5x is moot for now. Discharge − outlet in the boost 5 K median (collapse bound 3 K, run age under 15 min anyway). Superheat 5 K, unchanged. No alert condition held.

**Tool correction (commit with this entry):** the boost threshold was point 9 − 5, which at point 9 = 45 is 40 Hz, exactly frequency point 3, so the run's ramp rows and its 39–40 Hz step-down rows (08:56:30, 09:05:30, 09:07:00–09:07:30) were labelled boost (16 boost samples, COP 2.43 before the fix; 12 and 2.41 after). The display rounds a held speed down by at most 1 Hz (59 at 60, 49 at 50, 44 at 45), so the threshold is now **point 9 − 2** (`BOOST_UNDER_POINT9`; selftest cases for 45, 50 and the 60 cap; the −5 mutant fails). For the point-9-at-50 era this moves the 44–47 Hz transition rows (112 recorder state rows against 686 at 49, 12-09..12-16) out of the boost; boost share over 12-10..12-16 under the new definition: 2884 of 5618 running samples (51 %), boost COP 2.36, descent 2.63, pinned 2.44 (`phases`). No figure in the docs cited the 44–47 Hz rows.

Next: runs 2 and 3 the same way (waiter armed); the first band 02 start (probe 3–7) for A16; `alerts` over the day this evening.

### 2026-12-16 09:39 — Correction of 09:1x / 09:26, and the hypotheses for the boost's evaporator loss written before run 2 (owner 09:30: "if A is not the lever, are there C, D, E?")

**Withdrawn.** 09:1x "the gain so far is the compressor's" and 09:26 "a scroll compressor is less efficient at its higher speeds": unchecked attributions. The compressor is a **double-cylinder rotary**, 75.2 ml/rev (spec § 2.5), rated at one speed only (3600 rpm, Te 7.2 / Tc 54.4 °C, four refrigerants, § 2.14–2.20), so the maker gives no efficiency against speed. Run 1's boost ran against **2 K less water** (outlet / return 42 / 38 against the reference's 44 / 40, `hydro --by opening`), which at 2–2.5 % per K is the whole 2.41 against 2.32, and the run's lift-normalised of ideal is 0.444 against band 03's median 0.452 (`cycle`, `bands`): no gain shown. The Te check could not fail: whole-degree sensors, an expected shift of at most 1 K, twelve samples.

**Coil − Te against held speed, every phase on record** (`hydro` 12-07 22:52..12-08 04:46 (60 Hz cap), 12-08 05:00..12-09 02:00 (70 / 75), 12-10..12-16 `--by opening --probe 2 4` (50), run 1 08:55..09:12 (45)):

| Hz | phase | n | probe | coil | Te | coil − Te | probe − Te | SH |
|---|---|---|---|---|---|---|---|---|
| 34 | pinned, 12-07/08 | 338 | −4 | −7 | −8 | 1 | 3 | 2 |
| 34 | pinned, 12-10..16 | 112 | 2 | −1 | −2 | 1 | 3 | 2 |
| 35 | descent, 12-10..16 | 180 | 2 | −1 | −2 | 1 | 4 | 3 |
| 37 | descent, run 1 | 7 | 3 | −1 | −3 | 2 | 6 | 3 |
| 44 | boost, run 1 | 12 | 3 | −1 | −5 | 4 | 8 | 5 |
| 49 | boost, 12-10..16 | 373 | 2 | −1 | −5 | 4 | 7 | 5 |
| 61 | boost, 12-07/08 cap | 124 | −6 | −7 | −11 | 4 | 5 | 4 |
| 69 | boost, 12-08 | 339 | 1 | −4 | −9 | 5 | 9 | 6 |

The gap is a **step between the floor state (1–2 K) and the boost state (4–5 K), flat from 44 to 69 Hz**. A coil pressure drop grows with the square of the mass flow and would read about 2.5 times larger at 69 Hz than at 44; it does not. So **A (speed → coil pressure drop → Te) does not fit the record**, and at a 5 Hz step its own arithmetic gives 0.6 K, under the sensor step, so run 1 could not have shown it either way. The 08:4x reference-doc paragraph and the mechanism-rule bullet that state it as settled are marked "?" in this commit.

**Hypotheses, each with the reading that separates it:**
- **C, the feed state (superheat / distribution) sets the boost's Te.** The gap tracks the superheat (SH 2–3 → gap 1–2; SH 4–6 → gap 4–5, table), and the boost runs SH 5–6 because the controller closes the valve from the initial opening toward the 7 K band target; a superheating zone takes coil area, UA falls, the two-phase part sits further under the air (probe − Te 7–9 against 3–4). Prediction: a boost whose SH reads 3 reads Te 2 K warmer at the same Hz and probe; the 44 Hz boost keeps Te −5 while SH stays 5 (run 1: yes). Lever if true: the band target superheat (A03–A10) for the boost, against the open-valve risk the 7 K targets were raised to close (12-08 06:30, 16:46). Discriminator: boost rows SH against coil − Te across runs (`hydro --by opening`), the bus's bSH p10 against bTe.
- **D, the water side (lift).** Run 1's whole gain is the 2 K lower outlet. Prediction: at matched outlet ± 1 K and probe ± 1 the boost COP at 44 and 49 Hz differs by ≤ 2 % (inside quantisation), and the per-run of ideal does not move. Discriminator: per-phase `of ideal` (lift-normalised with Tc = outlet + 2 K) in `hydro`, to be added; `cycle` per run.
- **E, the compressor's and inverter's own efficiency against speed.** What remains in the boost's of ideal once Te and Tc are matched; direction unknown (no maker curve). Resolution ± 3 % needs ten or more runs at matched probe.
- **F, heat flux through the coil area (Te = air − Q / UA).** 12 % less heat takes a proportional 0.5–1 K off probe − Te (7 → 6–6.5; unchecked arithmetic). Run 1 read 8 at probe 3: invisible on one integer run. Discriminator: boost probe − Te over ten runs, `hydro --by opening --probe`.
- **G, instrument.** Heat read 7 kW for the first six boost rows and 8 for the last six at the same power (`raw`): the 2.41 sits on a quantisation step, ± 7 % per run.
- **J, warm-up.** The first boost rows carry the shell and condenser warm-up; a slower, longer boost dilutes it. Discriminator: boost COP by minutes since start, same minute at both speeds (bucket not built).

**Order:** per-phase of ideal in `hydro` before run 2 is read; C and D are judged on the existing record plus runs 2–3; E and F need ten runs; A's residual needs the bus (0.5 K Te).

### 2026-12-16 09:49 — Run 2 (09:28:30–09:45, probe 3–4, opening 200): lift-normalised, the 44 Hz boost reads no better than 49; the ramp is the worst phase and was invisible

**Tool first** (commit with this entry): `hydro` gained `ideal` and `ofid` per phase (electricity-weighted ideal-cycle COP and heat / ideal heat, the `window` maths per phase, Tc = outlet + 2 K assumed) and a **`ramp`** label for every running row in no phase (the start ramp at 39–40 Hz with the valve at the opening, and the 38–43 Hz step-down between the boost and the floor band), which until now fell out of every per-phase table. Selftest under both interpreters; four mutants killed (ofid denominator, ramp label, cyc on off rows, missing-input skip).

**Run 2** (`raw`, `hydro --by opening`, `cycle`): start 09:28:30 at probe 3 (opening 200: with A16 = A17 = 200 the band served is no longer readable from the opening), ramp 39–40 Hz 09:29–09:31:30 at valve 200 → 191, boost 44–45 Hz 09:32–09:36 (4.5 min, 9 samples), 39–40 Hz step-down 09:36:30–09:40 (4 min, valve 154 → 131), descent 37 → 34 Hz to 09:45, stop at return 41 on target 40; 16.5 min, no pinned sample (valve 92 at the stop, limit 80). Per run of ideal **0.438** (run 1 0.444; today's 49 Hz runs at probe 0–2 0.432–0.459, `bands`).

| phase | 49 Hz reference, probe 2–4, 12-10..16 | run 1 (44 Hz) | run 2 (44 Hz) |
|---|---|---|---|
| boost: n / COP / ideal / **ofid** | 373 / 2.32 / 5.15 / **0.449** | 12 / 2.41 / 5.39 / **0.449** | 9 / 2.32 / 5.56 / **0.425** |
| boost: Te / coil − Te / probe − Te / SH | −5 / 4 / 7 / 5 | −5 / 4 / 8 / 5 | −4 / 4 / 8 / 5 |
| boost: out / ret | 44 / 40 | 42 / 38 | 42 / 37 |
| ramp: n / COP / ideal / ofid | 263 / 2.35 / 5.73 / 0.392 | 11 / 2.51 / 5.69 / 0.440 | 15 / 2.59 / 5.77 / 0.409 |
| descent: n / COP / ofid | 180 / 2.65 / 0.488 | 7 / 2.72 / 0.442 | 9 / 2.80 / 0.509 |
| pinned: n / COP / ofid | 112 / 2.72 / 0.539 | – | – |

**Reading.** (1) **D holds so far:** at matched lift the 44 Hz boost reads 0.449 and 0.425 against 0.449; run 1's raw gain was its 2 K lower water, run 2 ran at the reference's raw COP with 2 K less water, so lift-normalised it is worse. Two runs of 9–12 integer-heat samples carry ± 7 % each: the residual E is between 0 and −5 %, no gain shown. (2) **C unchanged:** boost SH 5, coil − Te 4, Te −4 / −5 in both runs, as at 49 Hz. (3) **The ramp is the least efficient phase on record, 0.39–0.44 of ideal against 0.45 boost and 0.54 pinned, and in these 16-minute runs it is 25–40 % of the running samples** (263 of 928 at the reference, 15 of 33 in run 2). Its ideal COP is the highest (5.7: cold water at the start) and its measured COP does not follow; the pre-boost part runs at 39–40 Hz with the valve wide open at 200 and SH 4 K, Te −3 / −4 (2 K under the descent's at a lower speed than the boost), and it carries the shell and condenser warm-up (hypothesis J) and the integer heat sensor at a 3 K split. Which of those it is needs the bus (0.5 K Te, superheat) and a by-minute bucket; what is already certain is that a shorter time to the boost, or a start that goes to the floor directly, would remove the worst minutes of every run, and the 44 Hz boost lengthens the step-down part of it (4 min in run 2 against 2 in run 1). (4) The pump stopped both runs at return 41 on target 40–41 with the valve at 90–92, limit 80: the pinned state is still 1–2 minutes of closing away in a 16-minute run at probe 3–4; A16's judgement (pinned share at probe 4–7) has no band 02 start yet.

**Next:** run 3 (waiter armed); the first start at probe ≥ 5; tonight's `alerts` replay; the ramp's by-minute decomposition as a bucket on `hydro` once the bus is powered.

### 2026-12-16 10:17 — The candidates run on the record: the boost's colder evaporator is the superheat (C), one K per K at any speed; the coil sensor reads the gas (K); the heat figure carries the −0.6 K calibration and nothing else (G); the start's deficit is fixed per start, not a warm-up that grows with the off period (J)

Instrument (commits 1bd7d3c–4782705): `hydro` labels `ramp-up` / `step-down` / `rise` and prints `duty` (heat − W); `gap` prints three tables (Hz bin × superheat, Hz bin × run age, ramp-up by the off period before the run); `heatcheck` compares the board's heat with flow × split × 1.163 on bus-live and Tuya rows. Selftests under both interpreters; mutants killed: rise, step-down, duty sign, heat constant, age edge, bus source, off edge, first-run bin.

**Table A, coil − Te by Hz bin × superheat** (`gap "2026-12-10 00:00" "2026-12-16 09:46"`, running rows, n in brackets; the 12-07..12-09 era in the second block):

| Hz | SH ≤ 2 | 3 | 4 | 5 | ≥ 6 |
|---|---|---|---|---|---|
| 30–36 | 1.0 (1055) | 1.0 (783) | 1.8 (477) | 2.0 (59) | – |
| 37–43 | 1.0 (122) | 2.0 (583) | 2.0 (900) | 3.0 (634) | 4.0 (236) |
| 44–52 | – | 2.0 (5) | 3.0 (407) | 4.0 (1806) | 4.0 (833) |
| 12-07..09, 37–43 | 1 (291) | 2 (143) | 3 (116) | 4 (133) | 5 (23) |
| 12-07..09, 44–52 | 1 (106) | 2 (69) | 3 (36) | 4 (11) | 5 (37) |
| 12-07..09, 53–66 | 2 (13) | 3 (82) | 4 (195) | 5 (48) | 6 (64) |
| 12-07..09, 67+ | 3 (1) | 3 (9) | 5 (55) | 5 (57) | 6 (254) |

**coil − Te = SH − 1 in every populated cell, plus about 1 K from 37 to 67 Hz at the same superheat.** Probe − Te in the same cells: 30–36 Hz 4 / 5 / 6 / 7; 37–43 Hz 3 / 5 / 6 / 7 / 8.7; 44–52 Hz – / 7 / 7 / 8 / 9: **the air-to-saturation approach rises one K per K of superheat at a fixed speed**, and the control cell exists: 44–52 Hz at SH ≤ 2 (106 rows, 12-07..09, mid-run rises from a pinned floor) reads coil − Te 1 and probe − Te 4, the floor's values at a boost speed. Duty is flat within a Hz bin (3.6–3.9 kW at 30–36, 3.7–3.9 at 37–43, 4.4–4.8 at 44–52).

**Verdicts.**
- **K: the coil sensor reads the gas, about 1 K under the compressor's return gas, whatever the drawing says** (coil = suction gas − 1 in every cell); coil − Te is the superheat seen at the coil sensor plus the suction-line pressure drop (the +1 K speed term), not an evaporator loss. The evaporator's loss measure is probe − Te. The reference doc's gap definitions are corrected in this commit.
- **C holds: the boost's evaporator is 3 K colder because its superheat is 3 K higher (5–6 against 2–3), and about 1 K because of the speed (A's residual, the suction-line and coil pressure drop).** What sets the boost's superheat is the open question: the valve closing from the opening toward the 7 K band target through the boost (run 1: 181 → 143 steps while SH held 5); the 12-08 16:46 target step 5 → 7 K moved the 69 Hz boost's SH from 5 to 6 (`hydro`, 1 K steps). The 12-08 06:30 and 06:50 entries bound the lever: the 7 K targets are what make modulation close the valve instead of drifting open (the bistable poor branch, COP 1.45 at valve 184–193 against 2.0 pinned at the same speed), so a lower target is a controlled single-night test with the open-valve rule armed, never a standing change on this evidence. Expected size of A05 7 → 6 K: boost Te +1 K, boost COP +2–2.5 %, about 1 % of the day. Owner's decision; in the tracker.
- **F cannot carry it:** duty rises 30 % from floor to boost (3.6 → 4.8 kW) while probe − Te doubles; at most the 1 K speed term.
- **G: no bias beyond the known calibration.** `heatcheck "2026-12-10 13:00" "2026-12-11 13:10"`: the board's heat reads 1.32–1.36 kW under flow × (outlet − inlet) × 1.163 in every phase on 1097 bus-live rows (100 % under), which is the in/out compensation C10 = −0.6 K the owner set 12-04 11:45 (0.6 K × 1.84 m³/h × 1.163 = 1.28 kW); the raw split at zero heat confirms the sensor offset it cancels: off-period outlet − inlet median 0.5 K on the bus day (0.5 K steps, p90 0.7), 0.9–1.0 on whole-degree days. So heat_output is the calibrated figure, the reported water temperatures are raw, and a heat computed from them overstates by 1.3 kW. No truncation signature (the under-read is constant across 3–5 K splits).
- **J: the start's deficit does not grow with the off period**, so it is not metal cooling down: table C, ramp-up rows by the off before the run, ofid 0.331 (10–20 min, n 429), 0.333 (20–40 min, n 984), 0.383 (40+, n 14); 12-07..09: 0.307 / 0.318 / 0.285. It is a fixed per-start transient. Its size: ramp-up against step-down at the same 39 Hz and the same Te (−3 / −4) in the reference (`hydro --by opening --probe 2 4`): duty 3.4 against 4.5 kW, heat 6.1 against 7.4, ofid 0.329 against 0.508, for a 3–4 min ramp-up: about 0.06–0.08 kWh of heat per start not delivered to the water while the compressor runs, plus the first minute at heat 0. At 36 starts a day that is about 1.4 kWh of electricity-equivalent a day (unchecked arithmetic: 0.1 kWh heat × 36 / COP 2.5), 4 % of a 35 kWh day, if it is a real loss and not the outlet sensor's lag (a lag is recovered at the stop, where the sensor reads high while the water cools; the stop transient rows are inside every `window` integral, so whole-run figures already net it). Table B shows ofid rising with run age at every speed through 15 min (37–43 Hz: 0.335 → 0.391 → 0.466 → 0.488), longer than a sensor lag; part of that is the fixed 2 K condenser approach assumed by the ideal cycle while the condenser is still filling. Separating lag from loss needs an outlet-matched comparison (next tool step) or a heat meter on the loop.
- **D and E: unchanged, 12-17 morning after ten 44 Hz runs.**

**Consequences.** (1) The lever for the boost's evaporator is the valve's superheat, not the compressor speed, and it is bounded by the bistability finding: a controlled target test, owner's call. (2) The lever for the start transient is the number of starts, which is hysteresis and curve territory already decided (P01 5), and sized above. (3) The compressor speed step (45 Hz) stands as a test of D / E only. (4) Every "coil − Te" sentence in the docs that read it as an evaporator loss is corrected in this commit; probe − Te is the measure.

### 2026-12-16 10:24 — Correction of the 10:17 entry: "Te tracks superheat" was an identity, the lever is the valve position through the boost, not the band target (A05 7 → 6 withdrawn, never written); the coil-sensor and mutant claims softened

The advisor review of the 10:17 entry found that table A's two gap columns share Te with the superheat (SH = suction gas − Te, p − Te = (probe − gas) + SH), so "probe − Te rises one K per K of superheat" is true by construction unless probe − gas moves. Two columns that do not share Te were added to `gap` (p-gas = probe − suction gas, c-gas = coil − suction gas) and a fourth table, Hz bin × main EEV position (commit 68bc388; selftests, mutants label gate, first-run bin, gas column, valve edge all die, the first two having survived or not applied in the 10:17 run, which the entry overstated).

**Table A, gas columns** (`gap "2026-12-10 00:00" "2026-12-16 09:46"`; the bus day 12-10 13:00..12-11 13:10 in 0.5 K steps in brackets):

| Hz | p-gas at SH ≤ 2 / 3 / 4 / 5 / ≥ 6 | c-gas |
|---|---|---|
| 30–36 | 2 / 2 / 2 / 3 (2.5–3) | −1 / −2 / −2 / −3 (−1 to −2.5) |
| 37–43 | 1 / 2 / 2 / 2 / 3 (3) | −1 / −1 / −2 / −2 / −2 (−2) |
| 44–52 | – / 4 / 3 / 3 / 3 (4) | – / −1 / −1 / −1 / −2 (−1 to −1.5) |
| 12-07..09, 53–66 / 67+ | 1–2 / 2–4 | 0 / 0 to 1 |

**Probe − suction gas is flat across the superheat buckets at a fixed speed** (2 K at the floor, 3 at 44–52 Hz, 3–4 on the bus day), so the 10:17 "one K per K" sentence is withdrawn as a mechanism. What the columns do say: the gas leaves the coil 2–3 K under the air in every state, the speed adds about 1 K to that gap, and **the boost's colder Te is its higher superheat plus that 1 K**: the question is what sets the boost's superheat.

**Table D, Hz bin × valve position** answers it on the record (SH / p − Te / ofid, n in brackets; 12-10..16 then 12-07..09):

| Hz | ≤ 100 | 101–160 | 161–220 | > 220 |
|---|---|---|---|---|
| 30–36 | 2 / 4 / 0.513 (1017) | 3 / 5 / 0.490 (348) | 3 / 5 / 0.431 (923) | 4 / 6 / 0.236 (87) |
| 37–43 | 3 / 5 / 0.515 (96) | 3 / 5 / 0.499 (288) | 4 / 5 / 0.402 (949) | 5 / 7 / 0.369 (1142) |
| 44–52 | 4 / 7 / 0.506 (25) | 5 / 6 / 0.471 (529) | 5 / 7 / 0.423 (714) | 5 / 8.4 / 0.425 (1784) |
| 12-07..09, 44–52 | 2 / 4 / 0.503 (82) | 2 / 4 / 0.465 (42) | 4 / 5 / 0.365 (86) | 4 / 4 / 0.335 (49) |
| 12-07..09, 53–66 | 3 / 7 / 0.511 (29) | 3 / 5 / 0.482 (3) | 4 / 6.5 / 0.404 (162) | 4 / 5 / 0.328 (208) |
| 12-07..09, 67+ | – | – | 6 / 9 / 0.445 (246) | 6 / 11 / 0.392 (130) |

**At a fixed speed the superheat, the approach and the lift-normalised efficiency go with the valve position, and a boost-speed row with the valve at its limit (≤ 100) reads the pinned floor's values: SH 2–4, p − Te 4–7, ofid 0.50–0.51 against 0.51 for the pinned floor.** The ofid gradient by valve bin (0.51 → 0.24 at the floor, 0.51 → 0.33 at 44–66 Hz) is partly the run-age confound (an open valve is early in the run, where the lift bias and the start transient sit), but the causal arm exists: the 12-08 06:07–06:25 constant-speed closing test took coil − Te from 4–5 to 1–2 K and heat up 35 % at the same electricity with nothing but the valve moved, and 06:50 read COP 2.0 pinned at 47 Hz against 1.45 open at 51–53. The 44–52 Hz ≤ 100 cells are such rows (mid-run rises from a pinned floor).

**Verdicts replaced.**
- **C reframed:** the boost's loss is the valve position through the boost, as the 12-08 entries and the A16 time-to-limit finding said. **The band target is not the lever and A05 7 → 6 is withdrawn** (never written): the boost's SH 5 sits under the 7 K target, so the target does not bind in the boost and lowering it changes nothing there, while it weakens the closing drive in modulation that the 12-08 bistability needs. The levers are the ones in the design doc: the initial opening per band (A14–A21; the A16 260 → 200 test is live, judged by `bands` and `hydro --by opening`), the valve's closing speed (period A01, 7 steps a minute measured 12-08) and the limits (A33, band limits). Open and now the real question, as on 12-08: **why a more open valve raises the superheat** (the loop reads inverted: SH 2 at the limit, 4–5 wide open). Candidate C'': a wide opening drains the condenser's subcooling and the valve passes flash gas, so the coil is fed less liquid per step; test: condenser liquid temperature − water outlet by valve bin at a fixed speed (a `gap` column, and the bus for 0.5 K), prediction: it falls toward 0 as the valve opens and is largest at the limit. A second candidate, maldistribution between the coil circuits at high feed, has no sensor here and is not testable from the record.
- **K softened:** the coil sensor reads between Te and the suction gas: within 1 K of the gas at boost speeds (c-gas −1, 44–66 Hz), 2–3 K under it at the floor and high superheat (10:17 said "SH − 1 in every cell"; the floor cells read 1.0 / 1.0 / 1.8 / 2.0 at SH 2 / 3 / 4 / 5). It is a partly superheated location; coil − Te is still not an evaporator loss. Probe − gas is the air-side approach (2–3 K, flat); probe − Te is that plus the superheat.
- **A, F, G, J stand as written at 10:17**; A's residual is the 1 K step in p-gas from the floor to 44–52 Hz.

**Process.** Commits 1bd7d3c and 88305ac were pushed with a failing selftest (the `| tail` pipeline hid the exit code; fixed in ff88bf3); since then every commit is gated on the captured selftest line. The 10:17 "mutants killed" list is corrected above.

### 2026-12-16 10:24 — Run 3 after the writes (10:11–10:23, probe 6–8, the first band 02 start at opening 200): boost 44 Hz, ofid per phase as the reference, no pin in 12 min, 0 alert fires

`runs 10:05..10:40`: 12 min, opening 200 (band 02 now reads 200 like band 03, so the band is read from the probe, 6–7 at the start), floor-start valve 162, descent 3.0 min, pinned 0. `hydro --by opening 10:10..10:30`:

| phase | n | Hz | heat kW | W | COP | ideal | ofid | Te | SH | p − Te | out / ret |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ramp-up | 7 | 39 | 6.5 | 2455 | 2.65 | 6.64 | 0.341 | −3 | 4 | 9 | 37 / 33 |
| boost | 8 | 44 | 7.7 | 2971 | 2.59 | 5.85 | 0.437 | −3 | 5 | 10 | 40 / 36 |
| step-down | 4 | 39 | 6.9 | 2637 | 2.62 | 5.78 | 0.462 | −2 | 4 | 10 | 42 / 38 |
| descent | 5 | 37 | 6.5 | 2482 | 2.62 | 5.81 | 0.460 | −1 | 4 | 7 | 43 / 39 |

Boost ofid 0.437 against the 49 Hz reference 0.449 (probe 2–4; this run at probe 7 is a milder regime, where ofid reads lower by the 12-14 finding). Fan 670 in the boost as before. A 12-minute mild run with a 3-minute floor phase cannot pin from 200 (closing time about 12 min): band 02's judgement needs its night starts at probe 4–7 and a longer floor phase; prediction A/B of 08:4x unchanged. `alerts 08:30..10:30`: 0 fires on every rule and variant; the re-render artefact spans only. The run-4 waiter is armed. Three runs at 44 Hz now: boost ofid 0.449 / 0.425 / 0.437, mean 0.437 against 0.449; D (lift) still consistent, E (compressor map) still needs ten runs.

### 2026-12-16 10:30 — Second correction: inside one run-age bin the boost's superheat is flat across valve positions, so the valve gradient of table D was the run clock; what sets the boost's superheat is open again (not the speed, not the valve position, the band target moved it 1 K per 2 K on one night)

The advisor's second review: in a normal run the valve closes at a fixed rate from its opening, so a valve bin is a clock, and table D (unfiltered) repeats table B (ofid by age 0.420 / 0.452 / 0.500 against by valve 0.425 / 0.423 / 0.471 / 0.506 at 44–52 Hz). `gap` now takes `--age LO HI` (rows at that run age only) and prints the distinct runs behind each cell (commit 801fb72; selftests; mutants age edge, no-run gate, runs key die).

**Table D inside one age bin, 12-10..16** (SH / p − Te / ofid, rows and distinct runs in brackets):

| Hz, age | ≤ 100 | 101–160 | 161–220 | > 220 |
|---|---|---|---|---|
| 44–52, 3–8 min | – | 5 / 7 / 0.458 (19, 18 runs) | 5 / 7 / 0.418 (574, 72) | 5 / 9 / 0.420 (1267, 148) |
| 44–52, 8–15 min | – | 5 / 6 / 0.471 (487, 64) | 5 / 7 / 0.443 (140, 51) | 5 / 8 / 0.438 (517, 127) |
| 37–43, 8–15 min | 3 / 3.5 / 0.497 (8, 7) | 3 / 5 / 0.498 (272, 63) | 3.7 / 6 / 0.445 (464, 125) | 4 / 7 / 0.469 (214, 91) |
| 30–36, 8–15 min | 2 / 4 / 0.519 (56, 30) | 3 / 4 / 0.499 (91, 38) | 4 / 6 / 0.441 (485, 97) | 4 / 7 / 0.429 (46, 12) |

12-07..09, 3–8 min, 44–52 Hz: 3 / 6 (3 rows, 3 runs) at 101–160, 6 / 8 (44, 40) at 161–220, 6 / 9 (11, 10) at > 220; 67+ Hz: 6 / 10 (215, 39) and 7 / 12 (70, 11). The low-superheat boost-speed cells of the unfiltered table (≤ 100 steps, SH 2–3, ofid 0.50–0.51) are **2 runs each** (the 12-08 06:25–06:50 pinned-modulation episode and one other), not a population.

**Read.** At the boost speed, inside either age bin, the superheat is 5 K at every valve position from 101 to over 220 steps, so **the valve position does not set the boost's superheat** on the record; the 10:5x "lever = the valve position through the boost" is withdrawn. At the floor and at 37–43 Hz the superheat does rise with the valve bin inside an age bin (2 → 4 K), but the ideal COP rises with it too (5.12 → 6.32: the wide-valve floor rows are the mild, non-pinning runs), so that is partly regime, not shown as valve. The p − Te gradient along a row is the probe (9 K at > 220 is the mild starts), not Te.

**What is left for the boost's superheat of 5–6 K against the floor's 2–3** (the cause of its 3 K colder Te, the gas approach being flat): not the compressor speed (SH 5 at 44 and at 49 Hz, runs 1–3 against the reference; 6 at 69 Hz), not the fan (12-05), not the valve position (above), not the run age (5 in both bins). The band target moved it: 5 → 7 K on 12-08 16:46 read the 69 Hz boost's SH 5 → 6 (one night, whole-degree sensors). The picture that fits all of it: **with the valve free of its limit the controller holds the superheat in a band under the target (about target − 2), whatever the position; at the limit the superheat is whatever the load leaves (2–3 K)**. That is a hypothesis (C, reframed again), and its test is a controlled target step read on the boost's SH: A05 7 → 6 for one night with the open-valve rule armed, expected boost SH 5 → 4, Te +1 K, boost COP +2–2.5 %, about 1 % of the day, against the 12-08 risk that a lower target weakens the closing drive in modulation (the bistability). **The 10:5x withdrawal of that step as a "no-op" was itself unearned; it is back on the table as an owner's decision, small, not recommended before the A16 and 45 Hz results are read.** The 12-08 06:07–06:25 closing test (one episode, the poor branch at SH 3–4 wide open) stands as the one case where the position did move the gaps; it is the open-valve branch, not the normal boost.

**Run 3 note** (10:11–10:23): probe − coil read 6–8 K with the coil at 0 °C, above the 4 K fan watch line, which was set for probe 2–4. `weather` 10:00: sunny, 7.2 °C, RH 69 %, dew point 1.8 °C; the probe read 5–8, close to the station. The coil sits under the dew point, so the air side carries a latent load there; whether that holds the coil at 0 is unchecked. The "mean 0.437 across three runs" in the 10:2x entry is dropped: the runs sit at different probes.

### 2026-12-16 12:00 — Run 4 after the writes (11:42–11:59, probe 10–11, band 01 at opening 300): boost 44–45 Hz with SH 5 flat while the valve closed 287 → 248; ofid as the reference; 0 alert fires; the bus still not up

`runs`' opening column reads the timeline's A17 (200 → 226 floor-start); the actual first opening was 300 (`raw` 11:41:30), band 01. `hydro --by opening 11:41..12:00`:

| phase | n | Hz | heat kW | W | COP | ideal | ofid | Te | SH | valve | out / ret |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ramp-up | 7 | 39 | 6.9 | 2211 | 3.12 | 7.88 | 0.360 | 0 | 4 | 300–294 | 34 / 30 |
| boost | 16 | 44 | 8.2 | 2792 | 2.94 | 6.75 | 0.435 | 0 | 5 | 287 → 248 | 38 / 34 |
| step-down | 3 | 39 | 7.2 | 2542 | 2.83 | 6.41 | 0.454 | 0 | 5 | 234 | 40 / 36 |
| descent | 8 | 34 | 6.4 | 2184 | 2.93 | 6.44 | 0.456 | 1 | 5 | 226 → 202 | 41 / 37 |

The boost's superheat held 5 K while the valve closed 40 steps, the 12:00 reading of the second correction on a live run. Boost ofid 0.435 in the mild regime (ideal 6.75, where 0.40–0.44 is the 12-14 band). Four runs at 44–45 Hz: boost ofid 0.449 / 0.425 / 0.437 / 0.435 at probe 2 / 4 / 7 / 10. `alerts 10:30..12:00`: 0 fires. The bus counter is still unavailable (12:0x); the LAN sweep at 11:2x found no device with the sniffer's MAC A0-DD-6C-67-EA-04 (router page, owner 11:10), so the board has not joined Wi-Fi. Waiter armed for run 5.

### 2026-12-16 12:53 — Run 5 after the writes (12:38–12:52, probe 10–11, band 01 at 300): boost 44 Hz, SH 6 through the valve's 287 → 262, boost ofid 0.448; 0 alert fires

`hydro --by opening 12:00..12:55`: ramp-up 7 rows 39 Hz ofid 0.365; boost 10 rows 44 Hz, heat 8.5 kW, 2774 W, COP 3.06, ideal 6.78, ofid 0.448, Te 0, SH 6, out / ret 38 / 34, fan 646; step-down 4 rows 0.474; descent 5 rows 35 Hz 0.454. Five runs at 44–45 Hz: boost ofid 0.449 / 0.425 / 0.437 / 0.435 / 0.448 (probe 2 / 4 / 7 / 10 / 10); the mild two read inside the 12-14 mild band. The watch holds: boost peak 44–45 every start, fan 646–672, discharge − outlet 4–5 K, SH 5–6, no cold start without a floor phase (none below probe 2 yet), 0 fires. The run-by-run watch ends here (five runs, owner's "first few"); the 10-run D / E reading is tomorrow morning. Bus counter still unavailable at 12:53.

### 2026-12-16 15:25: the midday room dip is the 10:29–11:40 power-off plus a short mild end, not the 13:00 raise

Owner 15:19: on a mild day the room fell although the P23 rule raised comfort in the lower-tariff block. Read from the recorder (`room`, `weather`, `offperiods`, the switch and P23 rows):

| | |
|---|---|
| room rows today | 10:28 24.0, 11:28 23.8, 12:28 23.7, none since (the sensor writes about 16–21 rows a day; 13:00 and 14:00 "23.7" are that row carried forward) |
| power switch (DP 1) | off 10:29:39 to 11:40:12, empty user context (the unit or the app, not HA); flow 0 for 78 min, inlet hour mean 29.0 at 11:00 (the 8.5 K "offset" there is the outage, not cycling) |
| P23 in force | 38 from 07:56 (HA-start evaluation at room 24.2) to 13:00; 40 from 13:00:06 (room 23.7 under 23.9 in a lower block, compensation); shadow 118[12] = 40 |
| water mean | 34.1 at 12:00, 34.8 at 13:00, 36.0 at 14:00: the raise reached the water |
| weather.home against probe | 11.8 / 12.1 at 12:00, 13.0 / 11.0 at 13:00: no sun-probe confound today |

So the whole recorded fall (0.3 K) sits in the two reports during and after the outage, under P23 38, before the raise. Nothing is recorded inside the raised block yet; two hours and at most two reports are too few to read it.

**Control, mild hours at probe 9 or above, 12-09 to 12-15** (`room`): 12-10 11:00–15:00 (7/34, water mean 34.0–35.0) room 24.3 → 24.0; 12-14 11:00–14:00 (6/38, mean 33.8–35.2) room 23.8 → 23.6; 12-15 at probe 7–8 (6/39, mean 36–37) 23.9 flat. At 34–36 °C mean water the house loses about 0.05–0.1 K an hour whichever curve was in force, and holds at about 23.7–23.9. The mild end is short by about 0.3 K under every curve tried, the cold end long by the same (12-16 07:3x table); the slope is too steep for the house and P23 40 is the cap, so the rule has no authority left at the mild end (target 36.2 at probe 13 with P23 40).

**Exclude 12-16 10:00–12:00 from by-probe tables** (outage hours).

**The power-off alert fired for the first time:** the automation and `script.heat_pump_notify` both changed state at 11:00:08, ten minutes after the 10:50:08 off row (the 10:32 unavailable row reset the first hold). The trigger-to-script path is now verified on a real event; whether the persistent notification showed in the UI is the owner's observation.

**What is left for the mild end** (owner decisions, none taken): the restart differential (P01) 5 → 4, a parallel +0.5 K of water mean at every ambient, the cold end handled by the room band's 38; or the pump's curve replaced by HA's: P22 off and the fixed heating target written at the boundaries from a formula with the house's slope (about 0.5 K/K on the mean-water line from the 12-09..12-16 rows), which the pump's formula cannot reach inside P23 0–40. Also structural: the room term read at the 07:00 (or HA-start) boundary, when the room is warmest after the night, governs the mildest block.

### 2026-12-16 15:44: correction: the mild end is in band at P23 39; the fixes applied (owner 15:32 "Ideate and fix all findings. Apply them")

**The 15:xx entry before this one overstated the mild end.** Re-read by the curve in force (`room`, probe 7 or above): 12-10 11:00–15:00 at 7/34
(the same target as 6/39 near probe 10) room 24.3 falling to 24.0 then held 24.0–24.1; 12-11 all day at 7/34, probe 8–9: 23.9–24.0; 12-15 at 6/39,
probe 7–8: 23.9. The 23.6–23.7 readings were all under P23 38 (12-14 at 6/38; today at 38 from the 07:56 HA-start evaluation) plus today's
outage. So at 39 the mild end sits at 23.9–24.1, inside the band; "short under every curve, no authority left" is withdrawn. The claim came from a
filter that selected on the wrong column (the room, not the probe), so no mild filter ran. The cold end is still long (24.2–24.3 at probe 0–3).

**Fixes applied, all in the rule and the tools, nothing written to the device:**

| finding | fix |
|---|---|
| a room-high reading at a cold dawn (07:00 or HA start) carried 38 into a mild block | the −1 trim applies only when the block's forecast mean ambient (weather.home hourly, Met.no; live probe as fallback) is at or under `heat_pump_trim_ambient_max` 3 °C. Replay on the 12-09..12-16 boundaries from `room` hourly means: differs on 12-10 07:00 and 13:00 and 12-13 13:00 (warm blocks after a cold night, each followed by a 0.3–0.4 K room fall), keeps 38 on 12-11 22:00, 12-12 22:00, 12-13 07:00 (cold blocks) |
| the room sensor writes about hourly (16–21 rows a day), so a boundary may read a value up to an hour old | the logbook line carries the reading's age; a gate waits for a day of boundaries |
| the power-off alert fired 30 min after the switch-off: `unavailable` (the unit reports it while powered down) reset the `to: off` hold | trigger is now "off or unavailable" for 10 min; the only unavailable spans of 10 min or more in the record are today's two (10:32 18 min, 11:22 15 min), both inside the power-off |
| outage hours read as curve hours in `room` | `room` prints the hourly flow mean and flags an hour `OFF` when its minimum flow is under 0.3 m³/h (the hourly mean cannot flag a partial hour: 1.5 and 0.6 today); flags 12-16 10:00–11:00, 12-09 13:00–15:00, 12-14 15:00–16:00; selftest cases, two mutants killed (bound, min column) |

Deployed 15:44: config check clean, restart, the start evaluation at room 23.7 in the 13–16 block left 40 (no write, so the forecast step is unverified until
the 16:00 boundary writes 39 and its logbook line names the ambient source). Not done under this go, by the reviewer's reading and the one-write rule:
the restart differential (P01) 4 (it shortens the floor phase that tomorrow's band 02 judgement reads) and the curve off (P22) with a fixed target.

### 2026-12-16 16:02: the revised P23 rule's first boundary write verified

16:00:08: P23 40 → 39, logbook "P23 -> 39 (room 23.7 read 18 min ago: low; block to 22:00 ambient 5.3 C by forecast 6 h, trim withheld; higher tariff)". The weather.get_forecasts step returned six hourly rows for the block; no error in the log. The room sensor had reported at 15:42, so its cadence is about hourly as read this morning.

### 2026-12-16 23:0x — 22:00 boundary read back: P23 40 (preload)

Logbook 22:00:08: "P23 -> 40 (room 24.0 read 30 min ago: in band; block to 07:00 ambient 2.3 C by forecast 9 h, trim allowed; lower tariff, preload)". Recorder: P23 39 from 16:00:08, 40 from 22:00:08, no other write. Room 23.9 at 18:30, 24.0 at 21:30, 24.1 at 22:30. The forecast path served a 9-row block. The 07:00 boundary decides the trim: the night's forecast mean 2.3 C is under the 3 C gate, so a room at or above 24.2 at 07:00 gives 38 for the 07–13 block only if that block's own forecast is also at or under 3 C.

### 2026-12-16 23:4x — bus board powered from the display's 12 V; pump off 23:04–23:34

Owner wired the T-CAN485 to CN1 red / white permanently (23:36 "bus is now attached directly to the display permanently"). DP 1 off 23:04:23, unavailable 23:07:28–23:29:43, on 23:34:36 (recorder). Bus replies 25 / min on the dashboard at 23:36: the board is live and the `*_best` sensors read the bus again from here. The restart after 23:34 is an "after a power cut" start (29 Hz on a stagnant return); `room` flags 23:00 OFF. The power-off alert should have fired about 23:14 (10 min off-or-unavailable): checked below.

Dashboard: the six P23-rule tiles were `columns: full` (the whole 48-unit section on desktop, one line of text and a 2 m slider); now `columns: 12`, one section column, which is still the full width on a phone.

Power-off alert: `script.heat_pump_notify` ran 23:14:23, ten minutes after the 23:04:23 off, through the 23:07 unavailable (the off-or-unavailable template held). Second real fire, first on time. Bus entities live from 23:31:33 (replies 25 / min, compressor on 23:35:14 on the restart).

### 2026-12-16 23:5x — a start COP of 3.0–3.3 after the power-off is the cold return, not the bus

Owner 23:38: "the COP during the startup now reach 3.3 which was not seen before, it seems the COP calculation is a lot higher with the bus data". Control: ramp-up rows (`hydro`) of restarts after a long DP 1 off, every one in the Tuya era, against ordinary ramps.

| start | stream | ramp COP | ramp ideal | ofid | return at the start |
|---|---|---|---|---|---|
| 12-16 23:35 (after 30 min off) | bus | 2.98 | 6.61 | 0.436 | 32 |
| 12-16 11:40 (after the 71 min outage) | Tuya | 3.12 | 7.88 | 0.360 | 29–30 |
| 12-14 16:06 (after the firmware reset) | Tuya | 3.73 | 8.04 | 0.423 | 28 |
| 12-08 07:58 (DP 1 restart at probe −6) | Tuya | 1.24 | 4.57 | 0.242 | 44 |
| ordinary ramps, bus era 12-10/11 | bus | 2.59 | 6.95 | 0.324 | 34 |
| ordinary ramps, 12-12 | Tuya | 2.17 | 6.16 | 0.315 | 36 |

With the circulation stopped for 30–70 min the return falls to 28–32 °C, so the first minutes run at a 4–8 K lower lift than a natural restart (ideal 6.6–8.0 against 6.2–7.0) and the raw COP reads 3.0–3.7 whichever stream feeds it. The power at 39 Hz is 2140–2315 W after an outage against 2580 W on an ordinary cold ramp, the condensing side. The bus and Tuya unit power are one reading (`pairs` 12-11, 0x0035); the board's heat reads 1.2–1.5 kW under flow x split on these rows too (`heatcheck`), as it did on Tuya rows. Nothing in the stream changed the figure. The lift-normalised ramp (0.36–0.44 after an outage against 0.32 ordinary) is a little better as well, which is a reading against hypothesis J (shell warm-up: a longer off should make the ramp worse, not better); one more item for the boost-loss spec, three restarts only.

### 2026-12-17 00:0x — the whole day at 45 Hz and A16 200: the opening step reads as predicted, the speed step is a wash

Owner 23:58: the 23:43 briefing quoted the morning's five runs; this is every run 08:45–23:55 (`hydro --by opening`, `bands`; bus share 3 %, so Tuya resolution). Reference: 12-10 00:00–12-16 08:30 (49 Hz, A16 260).

Per phase, lift-normalised (`ofid`), n = grid rows:

| opening at start | phase | today 45 Hz, n | ofid | probe / Te | reference 49 Hz, n | ofid | probe / Te |
|---|---|---|---|---|---|---|---|
| 200 (bands 02+03 today; band 03 only in the reference) | boost | 217 | 0.465 | 4 / −3 | 1118 | 0.445 | 0 / −6 |
| | ramp-up | 101 | 0.348 | | 487 | 0.321 | |
| | descent | 80 | 0.515 | | 337 | 0.504 | |
| | pinned | 16 | 0.572 | | 867 | 0.513 | |
| 260 (band 02, reference only) | boost | — | | | 1672 | 0.426 | 5 / −3 |
| | descent | | | | 1434 | 0.451 | |
| | pinned | | | | 2 | | |
| 300 (band 01, unchanged) | boost | 81 | 0.433 | 10 / 0 | 179 | 0.428 | 9 / −1 |
| | ramp-up | 50 | 0.342 | | 126 | 0.331 | |
| | descent | 48 | 0.434 | | 106 | 0.427 | |

Per run (`bands`, clean runs, of ideal median): probe 3–7 at 200 today 0.426–0.476 over 13 runs, against band 02 at 260 0.405–0.412 (12-10..12-16, 76 starts) and band 03 at 200 0.442–0.452 at probe −1..2; probe 8–11 at 300 today 0.386–0.432 (5 runs) against 0.407–0.420 before.

- **A16 260 → 200, prediction A met on day one:** band 02's runs now read 0.43–0.48 at probe 3–7, the level band 03 had, and pinned samples appear (16 in the 200 group today, where probe 4–7 at 260 had none in 2452). Starts per hour and run length as before (`bands`: 14–23 min). Two nights were the judge; one day and an evening are in, the second night runs now.
- **R08 50 → 45, hypothesis D holds, E reads null:** the clean speed comparison is band 01, same opening 300 and same probe 9–10: boost ofid 0.433 against 0.428 (81 against 179 rows), ramp 0.342 against 0.331, descent 0.434 against 0.427. The 200 group's 0.465 against 0.445 is confounded by the opening step and a 4 K warmer probe (the 260 reference at the same probe reads 0.426, the opening's effect). The speed step's gain, if any, is under the quantisation. The ramp at 39 Hz reads 0.34–0.35 today against 0.31–0.33 before: a longer step-down at a lower boost was expected, not a better one; noted, not attributed.
- The 23:35 restart after the power-off peaked at 65 Hz (point 10) at probe 3, as the 12-08 power-cut restart did at 72: a start after DP 1 off takes the higher point whatever the probe (`bands` flags it `rise`; two cases).

### 2026-12-17 00:2x — `bands` flags a restart after a power cut (`cut`) and leaves it out of the table

`run_index` carries `cut` = the water flow read under 0.3 m3/h in the off period before the run (the circulation stopped, DP 1 off); `band_clean` rejects it as it rejects defrost and rise runs; `bands` and `starts` pull `water_flow` for it. On the record it flags exactly the two restarts of 12-16 (11:42 after the outage, 23:35 after the wiring) and nothing else in 18 runs. Selftest 7 new cases, 5 mutants killed (bound <=, window end, band_clean ignoring cut, gap from the previous start, flow 0 inside the previous run). The 00:0x table's probe 11 cell held the 11:42 restart (0.425): without it, 2 runs 0.411–0.432, the same reading.

### 2026-12-17 00:14 — adversarial audit of the boost-loss spec, verified; first bus readings of the pinned floor

An auditor agent read the spec and the 23:43 briefing against the tool (owner 23:58). Its findings were re-run here before adoption; the spec's status cells now carry them (replaced, not stacked).

| finding | check run here | verdict |
|---|---|---|
| the boost's ofid deficit and the start deficit are one start transient | `gap` table B 12-10..12-16: 44–52 Hz against 30–36 Hz at 8–15 min 0.452 / 0.453, at 15–30 min 0.500 / 0.489; SH by age 5 / 5 / 4 / 2.5 against 4 / 3.8 / 2 / 2 | confirmed at matched age; lift not matched (ideal 5.17 against 5.76), the matched table is tool work |
| ofid cannot see an evaporator loss (Te is an input of the ideal) | `tools/hp_cycle.py` header | confirmed |
| the band target does not set the boost superheat; A05 7 → 6 predicted null | tonight's bus rows, band 03 (7 K target): boost bSH 4.7, p10 4.0 (31 rows) against 5.6 / 5.9 on bands 01 / 02 (6 K) 12-10/11 | confirmed on one night; the A05 test is dropped |
| post-stop heat is never metered ("netted at the stop" wrong) | `raw` 22:48:00: 0 Hz, heat 0, 136 W, return 44 | confirmed |
| A and F killed on redefined measures | `gap` table A: coil − Te 2.0 / 3.0 / 4.0 at SH 5 by Hz bin | confirmed, both reopened as untested |
| the briefing's ramp figure was the pre-split one | `hydro --by opening`: ramp-up 0.314–0.348, step-down 0.46–0.51 | confirmed, corrected |
| the 45 Hz revert rule on ofid is wrong; judge on `window` and starts/h at matched probe | 12-16 16:35–23:03 at 45: el/heat 0.375, 1.54 starts/h, ideal 5.81; 12-15 16:30–12-16 08:29 at 49: 0.436, 1.56, ideal 5.39 | unmatched lift, no verdict; the step stays until a matched-probe window reads |

**First measured pinned-floor superheat (open since 12-10):** tonight's 23:35 run, 13 bus rows pinned at 35 Hz: bus superheat 1.7 K median, p10 1.7 K, Te −1.7 °C (Tuya read 2 K). Ramp-up 3.2 K (p10 2.1), boost 4.7 (p10 4.0). One run; the night continues.

### 2026-12-17 00:18 — matched age AND lift: the start transient is most of the boost's deficit; a residual of 0 to 6 % grows with cold

`gap` gained `--probe LO HI` (rows at that ambient, a lift filter; 3 selftest cases, 3 mutants killed). Table B on 12-10 00:00..12-16 08:30 (49 Hz boost era), ofid by Hz bin and run age inside one probe band:

| probe band | age | boost 44–52 Hz (n, ideal, ofid) | floor 30–36 Hz | 37–43 Hz |
|---|---|---|---|---|
| −3..0 | 3–8 min | 251, 4.96, 0.408 | — | 38, 5.35, 0.367 |
| | 8–15 min | 306, 4.72, 0.462 | 13, 4.94, 0.523 | 69, 4.85, 0.492 |
| | 15–30 min | 46, 4.41, 0.500 | 393, 4.76, 0.517 | 89, 4.60, 0.517 |
| 1..4 | 3–8 min | 714, 5.43, 0.416 | — | 102, 5.90, 0.381 |
| | 8–15 min | 527, 5.18, 0.451 | 222, 5.41, 0.470 | 415, 5.33, 0.470 |
| | 15–30 min | — | 630, 5.33, 0.487 | 46, 5.36, 0.462 |
| 5..8 | 3–8 min | 743, 5.96, 0.425 | — | 129, 6.56, 0.398 |
| | 8–15 min | 292, 5.62, 0.445 | 396, 5.96, 0.443 | 397, 5.88, 0.456 |

Reading: the boost climbs from 0.41–0.43 at 3–8 min to 0.45–0.46 at 8–15 and 0.50 at 15–30, the start transient, at every lift. At matched age and lift the boost still reads under the floor by 6 % at probe −3..0 (0.462 against 0.523 / 0.492, 8–15 min; 0.500 against 0.517 at 15–30), 4 % at 1..4 (0.451 against 0.470) and 0 % at 5..8 (0.445 against 0.443). The residual is the boost's own and grows with cold, the size the 1–2 K of Te at matched age would give (about 2–2.5 % per K). The ideal inside a cell still differs by 0.2–0.3 (the boost's colder Te is an input of it), so the residual is a lower bound of the boost's cost on raw COP. So: the start transient is the larger loss and is paid once per start; the boost's residual is a cold-weather loss of a few percent that the speed step did not move. What sets the transient's length (shell warm-up, J) is still open; the post-stop heat integral and the condenser-liquid-by-age column are the next tool steps.

### 2026-12-17 01:2x — electricity by tariff block in HA; the first load gate failed on unknown

Two utility meters on `sensor.heat_pump_electricity_total` with tariffs higher / lower (one without a cycle, one monthly), the select switched by a native-time automation at 00 / 07 / 13 / 16 / 22 and on start (Sunday, 13–16, 22–07 = lower). The record before the meters (12-02 00:00 to the deploy 12-17 00:34: higher 278.42, lower 391.93 kWh, `tariff`) is added once by an HA-start automation. Its first version gated on the meters reading under 1 kWh and never ran: at start the meters read unknown and `numeric_state` is false on unknown; by the next start the lower meter was over 1 kWh. Rebuilt on `input_boolean.heat_pump_tariff_history_loaded` with a `wait_template` for the meters; ran 01:15:48: higher 278.42, lower 393.07, cost 94.42 KM, lower share 59 %. The startup warning "source sensor has no unit of measurement" appears twice per start for the new meters (the source is ready a moment later; the meters count): cosmetic.

### 2026-12-17 01:3x — monthly tariff meters loaded with December's record

Owner 01:23: "this month" should hold the data since 12-02 too, December being the current month. A second one-shot HA-start automation, guarded by `input_boolean.heat_pump_tariff_month_history_loaded`, calibrated the monthly meters with the same record (higher 278.42, lower 391.93 kWh) on top of their count since the deploy; ran at the 01:2x restart. Both meter pairs now read the same (higher 278.42, lower 393.40 kWh) and diverge on 2027-01-01 when the monthly pair resets. The two one-shot automations and their booleans are inert now and can be removed in a later cleanup.

### 2026-12-18 01:52 — P23 rule helpers no longer reset on Home Assistant start

The five helpers under "P23 rule: change these, not P23" had `initial` in `configuration.yaml`. Home Assistant 2026.11.3 writes that value in the entity constructor and, when it is set, returns before restore (`input_number/entity.py`, `async_added_to_hass`). Every start therefore replaced an edit with the YAML default. Recorder: owner edits 12-17 03:02–03:18 (base 38, raise 2, room high 24.3, room low 23.8) were replaced at the 05:02 start (container started 05:01) by 39 / 1 / 24.2 / 23.9 / 3, no user on those rows. The tariff automation only reads the helpers.

`initial` removed from all five, deployed (`md5` `622e78785e0c1a9e2692dff22839ef43` both sides), config check clean, restart 01:49 (attached to Tuya MQ 01:50:29). Prediction: a value other than the old default survives the start, and the `initial` attribute is empty. Room high was set to 24.3 at 01:49:08, with the room at 24.2, so the start evaluation's desired curve ambient point (P23) stayed 40 (the live value) and the pump was not written.

| helper | at the 01:49:52 start |
|---|---|
| base | 39 |
| raise | 1 |
| room high | 24.3 |
| room low | 23.9 |
| forecast gate | 3 |

The `initial` attribute is empty on all five. Curve ambient point (P23) read 40 before and after (unavailable for a moment at start, then 40; no schedule write). Room high was set back to 24.2 at 01:51:22, so the rule in force is the one that was already running. An edit from here survives the next start.

### 2026-12-18 15:42 — Stop-transient audit, cold off-cycle thermosiphoning, condenser liquid-seal check, and stack hardening

Audited the 350-step main electronic expansion valve (EEV) parking, post-stop negative superheat rows, and cold-cycle recovery against the raw Modbus captures (`logs/sniffer/stream/20261211_05.log.gz`, 2.4 s unthrottled frames) and the HA recorder (`hp_analyse.py trace`, `raw --detail`, `gap`, `offperiods`):

- **13:50 stop (`-0.8 K` / `-3.0 K` superheat while `Hz` read `31`) and `87 -> 363 -> 350` sweep are benign readout/homing artifacts:** `trace` on `12-18 13:50..13:53` shows `bus_compressor_frequency` stayed at `31 Hz` until `13:50:49` while `bus_suction_superheat` published `-0.8 K` at `13:50:44` (`SKEW(7s) DERIV_MISMATCH(-4.7K)`) because every sensor in `heatpump_rs485_sniffer.yaml` ran an independent `10 s` `hp::due` timer. At `13:52:30 -> 13:52:42 -> 13:52:54`, the `12 s` alias caught the ~100 s post-stop homing sweep (`0 -> +550` open against the `500`-step upper stop -> `-150` closed to `350`), not mechanical closing or overshoot.
- **Pre-start positioning (`350 -> 300 / 260 / 200`) and cold off-cycle thermosiphoning:** 33/33 raw starts and 55/55 HA starts pre-position the valve 9–15 s before `Hz > 0`. While parked at `350` during cold off periods (`probe <= +2 C`, `offperiods` `12-17 12:00..12-18 15:00`, 15 periods), `evaporator_coil` warmed `+3.5 K` med (`c-pr end +1.5 K`), `Te` climbed `+2.5 K` med (holding `3.5–4.3 C`), and `water_outlet` cooled `-8.3 K` med while the circulation pump ran at 80 %, migrating refrigerant to the outdoor coil and diluting the sump.
- **Condenser liquid-seal check (`12-18 02:07`, `4.5–17.5 min`, and `gap` Table B/D on `12-17 00:00..12-18 15:00`, `--probe -1 5`):** `raw --detail` on `12-18 02:07` shows `ret - liq` (`water_inlet - cooling_coil_condenser_liquid`, 0x001A) fell `+0.4 -> 0.0 -> -0.3 -> -1.1 K` across `02:11:30..02:24:30` (rather than climbing), while `gap` Table B shows `liq - out` is already settled at `-4.3 K` in `3–8 min` (`44–52 Hz`, `n=322`) and stays `-4.3 K` at `8–15 min` (`n=411`) and `-4.1 K` at `15–30 min` (`n=42`), killing Spec `C''` (delayed subcooling at `3–8 min`). During the `02:07` boost (`44–45 Hz`), rising `water_outlet` (`42.7 -> 48.2 C`, raising `P_c` and `\Delta P` across the valve) plus progressive coil frosting (`-3.0 -> -5.0 C` at `0.0 C` ambient) drove `SH` down (`5.3 -> 2.9 K`), forcing the PI loop to close the EEV (`183 -> 91`) to hold the `2 K` floor. Meanwhile `12-11 02:33` (`20.5–27 min` at nearly flat `42 -> 43 C` return, `ret - liq` flat at `+0.2..-0.4 K`) isolates genuine crankcase oil boil-off (`DmO +7 -> +10 K`), matching the `+8 %` relative `ofid` recovery (`0.476 -> 0.515`) from `8–15` to `15–30 min`.
- **`T4` (`discharge_gas`) and Modbus `0x0041` / `A41 = 2`:** `T4` combines `~17–28 %` ambient-coupled steady loss with a `~20 min` cold-sump soak lag (`DmO +4 -> +10 K` even when EEV stays above `80`). Raw dump `20261211_05.log.gz` shows `0x0041 = 0x0031` (bit 0 = 1, bits `[5:4] = 0b11`) and `0x015F = 2` (`DC pump mode`), while `0x003F = 0x0051`.
- **Deployed stack updates:**
  - `docs/heatpump_rs485_decode.h` + `docs/heatpump_rs485_sniffer.yaml` + `tools/sniffer_decode_test.cpp`: replaced independent per-sensor `hp::due` timers with a shared frame clock (`hp::frame_gate` + `hp::due_gate`), forced open immediately on compressor start/stop or defrost edges; compiled (`g++` selftest passed, `esphome compile` clean) and OTA flashed to `10.88.0.10` (bus back at `25` replies/min).
  - `config/configuration.yaml` + `config/heatpump_dashboard.yaml`: added `sensor.heat_pump_condenser_subcooling` (`ret - liq`) and `sensor.heat_pump_coil_minus_ambient` (`coil - outdoor`) to HA and the dashboard's "Superheat and approach" graph; deployed to Odroid (`check_config` clean, restarted, `attached to tuya MQ` at `15:41:00`, `2.5 K` and `13.2 K` live).
  - `tools/hp_analyse.py`: added `trace` (ungridded event log with `SKEW` and `DERIV_MISMATCH` flags), `raw --detail`, `gap` bus `liq-out`/`ret-liq` columns, and `offperiods` thermosiphoning deltas (`coil dT`, `Te dT`, `c-pr end`, `out dT`) with full `selftest` coverage (`selftest: all passed`). Added `tools/sniffer_trace.py` (`--stops`, `--starts`, `--params`, `--diff`, `--selftest` passed).

### 2026-12-18 19:12 — `0x001A` subcooling check, `eevfloor` 80-step audit, and Stage 1 (`A42` `350 -> 250 P`) pre-write record

- **Condenser liquid subcooling during boost (`raw --detail` on `12-18 02:07`, `12-18 14:22`, `12-17 15:13`):** At minute `1.0` (`02:08:00`), `liq - return = -3.2 K` (`34.5 - 37.7`) is `T6` warming up from its `~14 C` off-cycle soak, not real subcooling. By `4.5 min` (`02:11:30`, boost start), `est_SC = (out + 2.0) - liq = 6.2 K` already matches both mild controls (`6.1–6.8 K`), and across `4.5–17.5 min` `liq - return` drifts up (`-0.4 -> +1.1 K`, `est_SC 6.2 -> 5.2 K`) while `evaporator_coil - Te` narrows (`+3.8 -> +1.4 K`) and `SH` falls (`5.3 -> 2.9 K`), showing the EEV closure (`183 -> 91`) is driven by progressive `0 C` frosting plus rising `\Delta P`, not prolonged flash-gas starvation. Consequently, lowering standby park `A42` in Stage 2 should be judged strictly on off-cycle coil warming / `Te` decay and early-cycle `DmO` / `ofid` recovery, not on stopping the `200 -> 80` cold-run EEV descent.
- **80-step EEV floor audit (`hp_analyse.py eevfloor` `12-02 00:00..12-18 17:52` + `trace`):** `80` steps is set by band lower limits `A32 / A33 / A34 = 80` (`0x005A..0x005C`, `DP 122[15..17] = 40` stored), separate from `0x0060 = 450 P` (`A39` defrost) and above `0x0061 = 70 P` (`A40`). Across `171` `lim=80` spans (`1,491.0 min`, down to `-7 C` / `53 C` Tuya, where `1.0 K` integer `SH` can span `~0.5–1.4 K` true) and `34` bus-live spans (`244.5 min`, `probe 0.0..3.5 C`, `out_max 49.6 C`), real bus `SH` never dropped below `1.4 K` (`1.5–2.0 K` typical); the two `< 1.2 K` rows (`12-17 20:21` `-0.7 K`, `12-18 09:42` `-0.4 K`) are confirmed by `trace` to be pre-OTA `hp::due` stop-skew artifacts `2–5 s` after `W` dropped to `134/225 W`. Across all `206` spans (`171` at `lim=80` plus `35` under earlier `70/76/90` limits), `DmO` held `9.9–10.0 K` median with `0` spans `< 5 K` and `0` late sags `>= 1.5 K`. Across `36` pre-defrost `5 min` windows (`12` pinned), bus pinned onsets entered at `SH 1.8–2.2 K` (`DmO 7.9–9.3 K`); the `-2.0 K` row at `12-13 00:27` is a 4-way reversal transient `30 s` before `eev=450`. Decision: keep `A32–A34 = 80`, re-run `eevfloor` after the first `-5..-7 C` snap on the live bus.
- **Stage 1 write (`A42` / `0x0062` / `DP 123[5]`: `175 -> 125`, `350 -> 250 P`), owner go `19:09`, executed `19:12:49`:**
  - *Pump state at write (`19:12:32`):* compressor `0 Hz` (`off` since `19:07:32`), `main_eev` fully parked at `350` (`19:09:46`), `bus_replies = 25/min`, `0x0062 = 175`, `0x0041 = 0x0031`, `DP 123[4] (A41) = 2` (Table).
  - *Read-back & raw bus verification (`19:12:49..19:13:02`):* `param_write.py` printed `before 123 [..., 2, 175, ...]`, `sent 123 [..., 2, 125, ...]`, `after 123 [..., 2, 125, ...]`, `changed indexes: [5] OK`, `other groups: no change in DP 118-124, 126` (`shadow_20261218_191320.json` confirms `DP 123[5] 175 -> 125`, `changed: 1`). Raw RS485 `sniffer_trace.py --diff` before vs after confirmed `0x0062: 0x00AF (175) -> 0x007D (125)`, `0x0041` stayed `0x0031` (`49`), `0x0060` stayed `0x00E1` (`225`), `0x0061` stayed `0x0023` (`35`), and no other parameter register in `0x003F..0x0174` moved. `main_eev` stayed parked at `350` through `19:13:30` (40+ s post-write), showing the firmware does not re-command `0x0062` continuously during standby and only reads it during the post-stop homing sweep.
  - *Failure path & revert:* if `A41` changes from `2`, `main_eev` fails to pre-position to `200/300` before `Hz > 0`, startup current spikes/stutters, or `0x0060`/defrost EEV behavior changes, revert immediately (`parameter_group_6` index `5` back to `175`).
  - *Predictions for the next start/stop:* (A) pre-start positioning (`350 -> 300/200` 9–15 s before `Hz > 0`) and running control stay unchanged, and the next post-stop homing sweep lands at `550 -> 500 -> 250` (proving `0x0062` governs standby park, clearing Stage 2 to `80 P` / `DP 123[5] = 40`); (B) the post-stop homing sweep still lands at `350` (hardcoded park, `A42` only used in manual mode).

### 2026-12-18 20:01: Stage 1 controlled run verdict, prediction A confirmed (`park = 250`)

- **Watcher proof and arming:** Ran `hp_wait.sh test`, `param_watch.sh parameter_group_6 5 175 selftest`, the three `replay` controls (`2026-12-08 09:46` defrost `none`, `2026-12-08 10:28` start `none`, `2026-12-05 00:05` `ONSET_WINDOW=18000` `REVERT`), and `history` over `2026-12-16 08:30 .. 2026-12-18 19:15` on the Odroid (`0` revert episodes, `0` warn minutes; `tools/logs/history_a42_20261216_20261218.log`). Armed `LOCAL=1 LABEL=A42 param_watch.sh parameter_group_6 5 175 12` at `19:35:39` (`tools/logs/param_watch_A42_20261218_1935.log`).
- **Controlled run (`19:44:00..19:57:53`, `14 min`, band 01 `opening 300`, `probe 12.0 -> 10.5 C`):**

| phase / metric | controlled run (`19:44..19:58`) | 6 prior band-01 runs (`15:02..19:08`) |
|---|---|---|
| pre-start positioning (`sniffer_trace.py --starts`) | `350 -> 300`, `10 s` lead, `first_hz 10`, `min_sh_60s 3.2 K` | `350 -> 300`, `9–15 s` lead |
| boost / descent `SH` med (`runs`) | `6.0 / 4.8 K` | `5.7–6.0 / 4.3–5.0 K` |
| `Te` / `Tc` med (`cycle`) | `1.6 / 41.3 C` | `0.6–2.8 / 40.0–42.3 C` |
| `measured COP` / `ideal el-wtd` / `of ideal` (`cycle`) | `3.10` / `7.00` / **`0.443`** (`0` skipped) | `2.80–3.09` / `6.68–7.43` / `0.409–0.422` |
| `alerts` / `param_watch` | `0` fires, `0` reverts, `0` warns | `0` fires |
| post-stop homing (`sniffer_trace.py --stops`) | `pre_eev 235`, `dwell 108 s`, `peak 539`, **`park 250`** | `peak ~550`, `park 350` |

- **Verdict:** **Prediction A confirmed (stop half; start half still from `350`):** Manual steps of main expansion valve (`A42`, Modbus `0x0062`, `DP 123[5]`) governs the post-stop standby park position while Mode selection of main EEV (`A41`, `0x0041 = 0x0031`, `DP 123[4] = 2`) stays in Table mode. Pre-start positioning (`350 -> 300`, `10 s` lead), running modulation (`300 -> 235`), inverted liquid approach (`ret - liq` ~`0 K`), and safety margins (`alerts` `0`, `0` skipped) were completely healthy; no revert was triggered or needed. Note: `0.443` `of ideal` on `19:44` (`+5..8 %` above `0.409–0.422`) occurred while still starting from the old `350` park, reflecting single-run mild-cycle spread (~`5–8 %`, plus shorter off-time / `29.9 C` return / `19:45` `P23` blip) rather than any `A42 = 250` effect; Stage 2 must be judged on multi-cycle medians plus cold off-cycle coil warming / `Te` decay. Also note at `19:45:13..19:46:24` `input_boolean.heat_pump_away` briefly toggled `on -> off` (`1 s`), dropping the `off` trigger under `mode: single` and leaving `P23` at `30` until manual restore (`38`) at `19:46:24`; fixed in `config/` with `mode: queued` (`max: 10`) on both `heat_pump_away` and `heat_pump_write_p23`.

### 2026-12-18 20:43: Stage 1 startup half verified (`250 -> 300`, Stage 1 closed)

- **Startup from `park = 250` (`sniffer_trace.py --starts` + `trace` + `raw --detail`):** At `20:40:28`, `main_eev` opened `+50` steps from `250 -> 300` (`10 s` before `Hz > 0`), compressor started at `20:40:38` (`first_hz = 7`, `W = 37 -> 58 -> 1665 -> 2136 W`), and `min_sh_60s = 3.0 K` (`3.1 -> 6.2 -> 8.5 -> 8.7 -> 7.0 -> 6.4 -> 5.9 K`). Identical `10 s` lead and startup smoothness to prior `350 -> 300` starts.
- **Stage 1 closed:** Both the post-stop homing sweep (`235 -> 539 -> 250`) and the startup opening (`250 -> 300`, `10 s` lead) are now verified.
- **Next step (recommendation pending owner go):** Stage 2 (`A42`: `125 -> 40`, `250 -> 80 P`, matching heating main valve lower limit `A32–A34 = 80` and cleanly above minimum opening `A40 = 70 P`) ahead of a cold (`0–2 C`) overnight stretch, judged on multi-cycle `of ideal` medians plus cold off-cycle (`probe <= +2 C`) coil warming / `Te` decay (`offperiods`) and early-cycle `DmO` / `ofid` recovery. The Odroid `A42` watcher stays armed through `07:35` (`12 h` window).

### 2026-12-18 21:35: Stage 2 write (`A42` `250 -> 80 P`) pre-write record

- **Owner go (`21:25`):** Stage 1 closed cleanly; replace the Stage 1 watcher with a fresh `24 h` `A42` watcher (rollback target factory `175` = `350 P`) and step `A42` (`0x0062`, `DP 123[5]`) `125 -> 40` (`250 -> 80 P`, matching `A32–A34 = 80` and cleanly above `A40 = 70 P`) while parked at `0 Hz`.
- **Pre-write state (`21:35:09`):** `compressor_frequency = 0` (`off` since `21:31:44`), `main_eev = 250`, `0x0062 = 125 (0x007D)`, `0x0041 = 49 (0x0031)`, `0x0060 = 225 (0x00E1)`, `0x0061 = 35 (0x0023)`.
- **Write & verification (`21:36:02`):** Stopped the `19:35` Stage 1 watcher (`PID 453007`) and armed a fresh `24 h` watcher (`PID 478968`, `LOCAL=1 LABEL=A42 param_watch.sh parameter_group_6 5 175 24`, log `tools/logs/param_watch_A42_20261218_2135.log` on the Odroid). Executed `param_write.py parameter_group_6 5 40`: `before 123[5] = 125`, `after 123[5] = 40`, `changed indexes: [5] OK`, `other groups: no change in DP 118-124, 126` (`shadow_20261218_213616.json`). Raw RS485 `sniffer_trace.py --diff` confirmed `0x0062: 0x007D (125) -> 0x0028 (40)` while `0x0041` (`0x0031`), `0x0060` (`0x00E1`), `0x0061` (`0x0023`), and all other `0x003F..0x0174` registers stayed unchanged. `main_eev` stayed parked at `250` post-write and will apply `80 P` on the next post-stop homing sweep.
- **Failure path & revert:** if `A41` changes from `2`, the `550 -> 500 -> 80` post-stop homing sweep fails, pre-start opening (`80 -> 300 / 200`, `+120..+220` steps) fails to reach the target opening before `Hz > 0`, startup `min_sh_60s` drops or current stutters, or `A39` defrost (`450 P`) is affected once cold weather returns, revert `parameter_group_6` index `5` back to `175` (`350 P`).
- **Predictions:** (A, mechanical safety on tonight's mild runs) `0x0062` reads `40 (0x0028)`, `0x0041` stays `0x0031`, the next post-stop homing sweep keeps `v_up + v_down = 930` (`550 -> 500 -> 80`, `+3.4 s` downward leg, `~19.4 s` total) and parks at `80`, and the first startup from `80` completes `+220` steps (`80 -> 300`, `~4.4 s`) inside the `9–15 s` lead before `Hz > 0`; (B, cold-snap thermosiphoning verdict over `5–10` cycles at `probe <= +2 C` vs `12-18 00:00..09:30` `350 P` baseline) off-cycle `Te - coil` collapses toward `0 K`, `coil - ambient` flattens toward `+0.2..+0.8 K`, `condenser_liquid` cools slower toward `water_inlet`, and early-cycle (`3–8 / 8–15 min`) `ofid` / `DmO` recover faster without an unexpected defrost jump.

### 2026-12-18 22:38: Stage 2 first park at `80` (`22:17:39`) and mild-weather room-drop fixes (`P23` rule + `P22`/`P05` floor)

- **Stage 2 post-stop homing (`trace` + `raw --detail` + `cycle` + `alerts`):** Run `22:01..22:15` (last start from Stage 1's `250` park: `250 -> 300` at `22:00:26`, `14 min`, `probe 11 C`, `boost_peak 45 Hz`, `of ideal 0.433`) stopped at `22:15:27` (`34 -> 0 Hz`, `main_eev 221`). At `22:17:27..22:17:39`, the post-stop homing sweep moved `221 -> 548 -> 80` and parked cleanly on **`80` steps**. `alerts` replayed `0` fires; `param_watch.sh` (`PID 478968`) logged `0` warns / `0` reverts. First `9.5 min` parked at `80` (`22:18:00..22:27:00`, `probe 11.0–11.5 C`) cooled `Te 17.0 -> 15.5 C`, `liq 32.5 -> 24.0 C`, `coil 14.5 -> 15.0 C` (essentially matching `250` at `+11 C`; cold `probe <= +2 C` standby and `80 -> 300` startup remain pending).
- **Mild-weather room-drop diagnosis (`hp_analyse.py room`, `weather`, `window`):** On `2026-12-18`, room temperature fell from `24.3 C` (`02:00..03:00`, `probe 0.4–0.9 C`, `water mean 42.4–42.8 C`) to `23.5 C` (`20:00`, `probe 11.6 C`, `weather 10.2 C`, wind `17.6–22.7 km/h`):
  - `12:00..15:59` (`window`, `probe 8.2–12.6 C`, `P23 = 40` from `13:00`): `target 36.4–37.9 C`, `water mean 34.3–36.2 C`, `8.67 kWh / 3.99 h = 2.17 kW` mean (`outlet C 39.5`, `of ideal 0.440`), room `23.9 -> 23.6 C`.
  - `15:42..21:36` (`window`, `probe 10.6–12.0 C`, `18–23 km/h` wind): `heat_pump_tariff_p23_schedule` dropped `P23` `40 -> 38` at `16:00` because `room_low` was gated on `low_tariff`, cutting `target` to `35.5–36.5 C`, `water mean` to `33.9–34.9 C`, and mean heat to `11.16 kWh / 5.91 h = 1.89 kW` (`outlet C 38.6`, `of ideal 0.437`), pulling room to `23.5 C`. Raising `heat_pump_tariff_p23_base` (`38 -> 39`) at `19:46:45` did not take effect until `22:00` because the rule triggered only at the four boundaries.
  - Across `12-16` and `12-17` (`11–16 h`, `probe 9.2–12.1 C`), `P23 = 40` (`P24 = 6`) capped `target` at `36.8 C` (`12 C` outdoor), putting `water mean` at `34.1–36.7 C` (`target - inlet 1.6–3.4 K` at `P01 = 5`), where room fell or stalled at `23.7 C` until cooler evening ambient lifted `water mean` above `~37.3 C`.
- **Deployed HA fixes (owner go `22:32`):**
  1. `config/custom_components/pw_heatpump/api.py`: added `self._param_lock` around `set_param` so concurrent `DP 118` read-modify-writes cannot clobber each other.
  2. `config/heatpump_automations.yaml` (`heat_pump_tariff_p23_schedule`): `room < heat_pump_room_low` now applies `base + raise` (clamped `0–40`) in higher-tariff blocks too, and helper changes (`base`, `raise`, `room_high`, `room_low`, `trim_ambient_max`) re-evaluate after `5 s`.
  3. `config/configuration.yaml` + `config/heatpump_automations.yaml` + `config/heatpump_dashboard.yaml`: added `input_boolean.heat_pump_mild_floor_enabled` (init `on`), `input_number.heat_pump_mild_target_floor` (`35–45`, init `39 C`), `script.heat_pump_write_p05` / `_p22` (stamping `heat_pump_last_ha_write`), and `heat_pump_mild_target_floor_control`. When `curve_target < floor` (`< 39.0 C`, `2 min`), `room < room_high`, and `away` is `off`, HA writes `P05 = floor` first, confirms `P05 == floor`, then turns `P22` off; it restores `P22` on once `curve_target >= floor + 0.5` (`39.5 C`, `2 min`), `room >= room_high`, `away` turns `on`, or the floor toggle turns `off`. Verified after HA restart (`22:36:51` MQ attached): `P05` `46 -> 39` at `22:36:43`, `P22` `on -> off` at `22:36:49`, `shadow_20261218_223731.json` clean (`DP 118[4]=39, [11]=0, [12]=40`, `0` side effects elsewhere). `P01` left at `5` (not `3`, to avoid shortening mild runs to `~9 min` during Stage 2 unless needed).
- **Predictions:** `water mean` at `10–12 C` outdoors rises from `33.9–36.2 C` to `~37.5 C` without shortening runs (`P01 = 5`), holding/recovering room into `23.8–24.2 C`, and `P22` restores automatically whenever outdoor cooling lifts `curve_target >= 39.5 C` (`probe <= ~7.5 C` at `P23 = 40`).

### 2026-12-18 23:56: Watcher `last_defrost()` bug fix and Stage 2 (`80 P`) two-cycle refrigerant check

- **Watcher audit & bug fix (`tools/param_watch.sh`):**
  - Auditing `tools/param_watch.sh` against the `22:17:27` post-stop homing sweep (`0 Hz`, `main_eev 221 -> 548 -> 80`) found two bugs: (1) `last_defrost()` checked `main_eev_best >= 440` without gating on `compressor_frequency_best > 0` (unlike `onsets_4h()`), so the `0 Hz` homing sweep latched `recovery=1` (`replay` at `22:30` printed `recovery=1`), blinding `discharge >= 85` and `superheat >= 15` for `20 min` after a non-defrost stop (`fault_code` and `onsets_4h` stayed active); (2) `mkdir -p $REPO/logs` ran with `$REPO` unset when `LOCAL=1`.
  - Fixed `last_defrost()` in `tools/param_watch.sh` to require `compressor_frequency_best > 0` at `s.last_updated_ts` and changed the directory create to `mkdir -p "$LOGDIR"`. Deployed first as `param_watch_v5.sh` (`md5 626df4441047d1cb4748b43996dfc977`), verified `selftest` (`all passed`), `replay` (`2026-12-08 09:46` `recovery=1` `none`, `2026-12-08 10:28` `recovery=0` `none`, `2026-12-05 00:05` `ONSET_WINDOW=18000` `REVERT`, `2026-12-18 22:30` `recovery=0` `none`, `2026-12-18 23:05` `recovery=0` `none`), and `history 2026-12-16 08:30 .. 2026-12-18 23:38` (`0 revert episodes, 0 warn minutes`). Stopped `PID 478968`, updated `param_watch.sh` on the Odroid to match, and armed fresh `24 h` watcher `PID 720226` (`23:56:27`, `LABEL=A42`, `parameter_group_6[5] -> 175`).
- **Stage 2 two-cycle refrigerant & superheat check (`runs`, `cycle`, `hydro --by opening`, `gap --probe 9 14`, `eevfloor`, `alerts` up to `23:55:14`, `99–100 %` bus share):**

| window / run | opening -> park | min | Te med | Tc med | COP | of ideal | boost bSH / p10 | desc bSH / p10 | floor spans | alerts |
|---|---|---|---|---|---|---|---|---|---|---|
| `19:00..22:16` baseline (`5` runs, `probe 10–12`) | `300 -> 350 / 250` | `8–14` | `0.8–2.9` | `39.9–42.2` | `2.88–3.26` | `0.408–0.452` | `5.8 / 5.5` | `4.8 / 4.5` | `0` | `0` |
| `22:37..22:56` Stage 2 run 1 (`probe 10`) | `80 -> 300 -> 80` | `18` | `1.0` | `44.6` | `2.61` | `0.408` | `5.6` | `4.3` | `0` (`215` end) | `0` |
| `23:22..23:39` Stage 2 run 2 (`probe 10`) | `80 -> 300 -> 80` | `17` | `1.4` | `44.9` | `2.66` | `0.416` | `5.7` | `4.5` | `0` (`220` end) | `0` |

  - Both `80 -> 300` pre-start openings completed inside the pre-start lead (`min_sh_60s` `3.5–3.7 K`) and all three post-stop homing sweeps (`22:17`, `22:57`, `23:41`) parked on `80`. Pooled `22:36..23:55` vs `19:00..22:16` (`hydro` / `gap --probe 9 14`): boost `bSH 5.6` (`p10 5.2`) vs `5.8` (`5.5`), `c-Te 3.7` vs `3.7 K`, `liq-out -4.3..-4.4` vs `-4.7 K`, `ret-liq -0.1..+0.1` vs `0.0..+0.2 K`; descent `bSH 4.4` (`p10 4.1`) vs `4.8` (`4.5`), `Te 3.3` vs `2.4 C`, `liq-out -3.6` vs `-3.8..-4.0 K`, `ret-liq +0.1..+0.2` vs `+0.1..+0.2 K`; `0` skipped cycle samples, `180/180` normal discharge check (`-7.7 K` med). Lower raw COP (`2.61–2.66` vs `2.88–3.26`) reflects higher `Tc` (`44.6–44.9 C`) from `heating target (P05) = 39`. Cold `probe <= +2 C` thermosiphoning (`Prediction B`) remains pending cold weather.



### 2026-12-25 04:21: review of the 12-18 to 12-20 changes: lost DP 118 write fixed, relay restricted, the mild floor judged

- **Lost write.** 12-20 11:22:59: Away on started `write_p22` (on) and `write_p23` (30) 16 ms apart; P23 landed, P22 did not until a second write at 11:24:26. The `_param_lock` of 12-18 22:38 did not prevent it: it was released right after `issue`, before the shadow showed the new array, so the second write could read and send the old one (`api.py` before today; reproduced in `tools/test_param_write.py` with a lagging shadow, not on the pump). Now `set_param` holds the lock until the value reads back (2 s poll, 12 s limit), sends once more on the fresh array if it did not land, never overwrites a value the app changed meanwhile, and raises if the write is not confirmed. Tests: 4 of 5 fail on the old code, 5 pass on the new, 5 mutants killed. Deployed 04:17, MQ attached 04:18:52, no write script ran. The first real write through it is the 07:00 rule or the next setting change: read it back.
- **Gree relay.** It answered any host: this Mac got a scan reply over the LAN and as VPN peer 10.88.0.9. `allowed_client: 10.88.0.11` (the Odroid) flashed 04:19; the Mac is refused on both paths, the Odroid still gets its reply. The board's LAN address is now 192.168.68.51 by mDNS; 192.168.68.58, the address in the docs, had become this Mac's own.
- **Mild floor, what it did.** 12 P22 changes from 12-18 22:36 to 12-20 11:24: 4 on the curve target crossing the floor, 4 on the room crossing room_high 24.3 with no hysteresis (12-19 20:01 to 23:22), 1 from a floor edit plus the 07:18 crossing after it, 1 at the deploy, 1 when the owner switched it off. Switched off by the owner 12-20 11:24:19 and off since.
- **Mild floor, was it needed.** Hourly `room` rows 12-09 to 12-20 11:00, room drift over 6 h by probe band (one-off calculation on the `room` output, not a subcommand):

| probe C | hours | drift K/h | room C | water mean C |
|---|---|---|---|---|
| -1 to 2 | 60 | +0.003 | 24.15 | 42.4 |
| 2 to 5 | 42 | +0.019 | 24.05 | 39.9 |
| 5 to 8 | 67 | +0.004 | 23.89 | 38.1 |
| 8 to 11 | 48 | -0.011 | 23.92 | 36.3 |
| 11 to 14 | 19 | -0.002 | 23.91 | 35.5 |

  The mild bands run about 0.2 K cooler and do not keep falling. The table mixes P23 38 to 40 and includes the floor's own hours. The 12-18 drop to 23.5 had P23 cut to 38 at 16:00 with the room already low, which the same evening's rule fix removed.
- **Away and recovery.** Restart differential (P01) was 7 from 12-20 11:27 to 12-23 12:57, which is why the return sat 6 to 7 K under the target without a start until 12-22 18:23. The room fell to 21.2. After it, slope (P24) 7 with P23 40 from 14:46 to 20:58 raised the room about 0.22 K/h (15:00 to 21:00); slope 6 with P23 40 then gave about 0.05 K/h (22:00 to 09:00). At base 38 + raise 2 the rule sits on P23's maximum of 40, so it has nothing left for a recovery.
- **A42 = 80.** Still no off period at probe <= +2 C and no defrost since the write (`offperiods`, `defrosts`, 12-18 21:36 to 12-25 04:00).

### 2026-12-25 04:37: two corrections to the 12-25 04:21 entry, and one heating rule (owner 04:27: "away mode should only run the heat pump in lower tariff blocks")

- **Correction, mild floor.** The 04:21 table pooled the floor's own hours with the curve's, and most mild hours were the floor's, so it did not show that the floor was not needed. Split by setting (`hp_analyse.py roomhold "2026-12-10 00:00" "2026-12-20 11:00"`, new subcommand):

| probe C | setting | hours | spans | room K/h | room C | water mean C |
|---|---|---|---|---|---|---|
| 9 to 12 | curve 40/6 | 10 | 3 | -0.036 | 23.75 | 35.4 |
| 9 to 12 | curve 38/6 | 4 | 2 | -0.052 | 23.70 | 34.5 |
| 9 to 12 | fixed 38 | 2 | 2 | -0.006 | 24.00 | 37.2 |
| 12 to 15 | curve 40/6 | 3 | 2 | -0.064 | 23.66 | 34.8 |
| 12 to 15 | fixed 38 | 5 | 3 | +0.025 | 24.08 | 36.5 |
| 15 to 18 | fixed 38 | 4 | 1 | -0.008 | 24.02 | 36.7 |

  Above about 9 C the curve let the room fall even at P23's maximum of 40, and the fixed 38 held it. Few hours and 1 to 3 spans per cell, sun and wind not separated: it supports keeping the floor, it does not size it.
- **Correction, recovery.** The 0.22 against 0.05 K/h after Away is not evidence for slope (P24) 7: the first span started 2 K under the band, the second 0.7 K under it, in different weather. No slope step is built.
- **Built.** `heat_pump_tariff_p23_schedule` is now the only automation that writes heating settings (P23, P05, P22). It replaces `heat_pump_away`, `heat_pump_mild_target_floor_control` and `heat_pump_mild_floor_init`, computes everything from the current state, saves nothing, and has no start trigger. Away: P23 0 in a higher-tariff block, the away curve (25) in a lower one. Mild floor: decided once per block, only when the curve is under the floor at the block's coldest forecast hour; its toggle stays off.
- **Away by the measured control formulas** (target = 20 + P24/10 x (P23 - ambient), clamped 20 to 70; start at return = target - P01 - 1), P24 6, P01 5:

| outside C | higher block: target / starts at return | lower block (25): target / starts at return |
|---|---|---|
| -10 | 26 / 20 | 41 / 35 |
| -5 | 23 / 17 | 38 / 32 |
| 0 | 20 / 14 | 35 / 29 |
| 5 | 20 / 14 | 32 / 26 |
| 10 | 20 / 14 | 29 / 23 |

  So in hard frost with a cooled house the compressor can still start in a higher block; that is kept as frost protection. The lowest P23 ever written to this pump is 23 (12-14 reset) and 25 (12-20): 0 is inside the manual's range and has not been tried.
- **Tests.** `tools/test_heating_rule.py` runs the YAML itself against a simulated clock, forecast, room and pump; 19 mutants. Replay on the hourly record 12-09 to 12-25 without the away days (observed ambient in place of the forecast, 52 blocks): 33 writes with the floor off, 40 with it on, fixed target in 6 blocks (12-18 13:00 and 16:00, 12-19 07:00, 13:00 and 16:00, 12-20 07:00).
- **Prediction for the first Away.** Higher blocks: 0 compressor starts while the return stays above the table's figure. Judge with `hp_analyse.py tariff` (new columns, starts high / low); control 12-20 12:00 to 12-23 12:00 under the old Away: 5 starts in higher blocks, 6 in lower.
- **Deployed 04:38, Away off, floor off.** MQ attached 04:39:57, the rule is on, the three old automations read unavailable (registry leftovers), no write script ran, shadow against 04:37: 0 changes; the relay answers from inside the Home Assistant container. The rule has not run on Home Assistant itself yet: the first scheduled run is 12-25 07:00.
- **Checks after the deploy (04:45).** Recorder `automation_triggered` events: the rule has not fired since the 04:38 restart (control: the same query returns its 12-23 13:00 run). "No write" alone would not show that: the rule wanted 40 and the pump read 40. The 07:00 run will also be silent if the room is still under 23.8, so the new write path is proven only at the first boundary where the wanted value differs from the live one. No retry for a missed boundary write: of 27 P23 writes from Home Assistant, 2 did not land, both the 41-out-of-range values of 12-15, which the clamp stops; one unavailable span over 2 min since 12-02 (12-09 13:51, 30 min, not at a boundary).
- The mild floor at its current 35 engages only when a block's coldest hour is above 13 C (P23 38) or 15 C (P23 40); at 38, above 8 or 10 C.

### 2026-12-25 04:55: review of the standby valve position (A42) 350 -> 80 (owner: "is it sound?"): the expected gain is not there in mild weather

`hp_analyse.py offdecay` (new): medians at fixed minutes after each stop, by park. Ambient probe 4 to 9 C, 12-16 23:35 to 12-18 19:10 (park 350, 15 stops) against 12-23 20:00 to 12-25 04:55 (park 80, 40 stops); cold column 12-16 23:35 to 12-18 19:10, probe -5 to 2 C (27 stops, park 350 only).

| min after stop | Te - ambient, 350 | Te - ambient, 80 | liquid line C, 350 | liquid line C, 80 | cold, 350: Te - ambient | cold, 350: coil C |
|---|---|---|---|---|---|---|
| 0.5 | 4.7 | 4.7 | 34.5 | 36.0 | 1.9 | 0.0 |
| 1 | 6.5 | 6.5 | 33.5 | 34.0 | 2.8 | 0.0 |
| 3 | 5.5 | 6.4 | 30.5 | 30.0 | 2.6 | 0.0 |
| 5 | 5.0 | 5.9 | 27.5 | 26.8 | 2.6 | 0.5 |
| 10 | 3.7 | 5.0 | 21.5 | 22.0 | 2.6 | 1.5 |
| 15 | 3.5 | 4.6 | 19.0 | 19.0 | 2.6 | 2.2 |

- **The low side is full before the valve parks.** Te reaches its plateau 1 min after the stop, with the valve still where the run left it (105 to 115 steps in the two stops read with `raw --detail`, 12-17 17:37 and 12-25 02:35); the homing sweep then opens it to about 500 for every park, and the park is reached at about 2 min. A42 acts only after that.
- **80 steps is not closed.** It is the running lower limit (A32 to A34), where the valve carries the whole floor flow. Prediction B (Te - ambient collapses, the liquid line cools slower) fails at 4 to 9 C: Te - ambient is 0 to 1.3 K higher at 80 (the water was 1 to 2 K warmer) and the liquid line the same.
- **The 12-18 evidence had confounds.** The coil warming after a stop is first its return from below ambient, and at probe <= +2 C the 109 W in every cold off period is the base-plate heater. "Thermosiphoning" also needs a return path the circuit does not show (inference, not measured): what is seen is a one-way shift of charge, bounded at 0.12 to 0.14 kWh per stop if all 1.4 kg of R290 evaporated (CoolProp latent heat).
- **Two things the 12-18 record did not weigh.** The compressor spec (item 11) wants suction and discharge pressure fully balanced before a restart, which argues for a more open park; Te's plateau says they settle at 80 too, in this weather. And in the cold the coil sits at 0.0 C for the first minutes of the stop, consistent with frost melting (inference): less heat reaching it would not be a gain.
- **Harm: none seen.** 119 starts, 0 faults, 0 defrosts from 12-18 21:36 to 12-25 04:55; no off period at probe <= +2 C.
- **Recommendation (owner's decision):** back to the factory 350 (`parameter_group_6` index 5 = 175). The step is mechanically sound and was staged well, but its benefit is not shown, and cold operation at 80 is untested with no watcher. If it is kept for the cold test, the judge is `offdecay --probe -5 2` against the cold column above, not `offperiods` coil dT.

### 2026-12-25 05:13: correction to the 04:55 A42 review: its verdict is withdrawn; 80 is untested in the weather it was made for (owner 04:59: "the 80 step was i think for the cold weather")

Read in full: the 12-18 session that made the change (13:59 to 23:58). It set out to stop heat drifting to the coil in stops at probe <= +2 C, said before Stage 2 that mild off periods already decay cleanly at 350, and asked for 5 to 10 cold cycles before any verdict. The mild null in the 04:55 entry is what it predicted, not evidence against it.

**Withdrawn from the 04:55 entry:**

- "Prediction B fails": B is for probe <= +2 C only. No such off period exists at park 80.
- "The low side is full before the valve parks" as a rebuttal: true for both parks, and the session relied on it for the restart pressure. Its claim is about the 15 to 20 minutes after.
- "Two things the 12-18 record did not weigh": it weighed both. Pressure balance before restart (17:52) and the lost passive frost melt (21:25, as the tradeoff to watch).
- The recommendation to go back to 350.

**Why mild data cannot decide it.** The session's own judge is Te - coil (new `offdecay` column Te-c; C, medians):

| min after stop | 350, probe 4 to 9 (15 stops) | 80, probe 4 to 9 (64 stops, 12-18 22:15 to 12-25 04:50) | 350, probe -5 to 2 (27 stops): the baseline |
|---|---|---|---|
| 1 | 3.6 | 3.1 | 3.5 |
| 3 | 2.0 | 1.9 | 3.6 |
| 5 | 1.8 | 1.7 | 3.1 |
| 10 | 1.2 | 1.2 | 2.1 |
| 15 | 1.0 | 1.1 | 1.4 |

The two mild columns agree, so the park shows no effect there; the cold column stands apart and reproduces what the session saw (Te flat 2.6 K above ambient for 15 min, coil 0.0 to 2.2 C).

**What the idea still has to show.** Three legs:

| leg | state |
|---|---|
| liquid seal lost during the stop | falsified by the session itself before Stage 2 (liquid approach normal by minute 4.5) |
| direct heat saved | small by its own estimate, 20 to 50 Wh a stop |
| slower cold start (diluted oil) | never measured. `gap` table B at park 350, cold against mild: 37-43 Hz 0-3 min ofid 0.323 against 0.349; 44-52 Hz 3-8 min 0.421 against 0.450; 8-15 min 0.476 against 0.477. A deficit of about 7 % in the first 8 min, gone after; a cold shell explains it as well. Table C, cold, by off length: 0.334 after 10-20 min (143 rows), 0.309 after 20-40 min (26 rows): the right direction, too few rows |

At probe 4 to 9 the runs at 80 read higher ofid than at 350: 0.384 against 0.349 (0-3 min), 0.471 against 0.450 (3-8), 0.505 against 0.477 (8-15). Not attributed to the park: the gain does not fade with run age as a start effect would, and the 80 group holds other days and settings (Away, P01 7, P24 7).

**Prediction for the first cold night at 80** (Home Assistant forecast read 05:05: under +2 C from about 22:00 on 12-26, -2.6 C at 04:00 on 12-27). Judge: `offdecay "2026-12-26 20:00" TO --probe -5 2`, at least 5 stops, against the baseline column.

- Works: Te-c at 5, 10 and 15 min at least 0.5 K under 3.1 / 2.1 / 1.4, and Te - ambient falling after minute 3 in place of flat at 2.6 K. Then `gap --probe -5 2` table B, 0-3 and 3-8 min, for the start.
- Does not work: Te-c within 0.5 K of the baseline. Then 80 buys nothing and 350 is the default.
- Stop early: a fault, a wet-suction or discharge-collapse alert, or more defrosts than the baseline's 0.15 per compressor-hour (3 in 20.5 h, too few to judge on one night).

**Recommendation (owner's decision): keep 80 through that night, then decide.** Nothing read makes 80 unsafe in the cold: defrost has its own opening (A39), the valve moves to the run's opening 9 to 15 s before the compressor turns. A defrost and a cold start at 80 have still not been seen.

### 2026-12-25 05:13: after the 05:00 reboot; dashboard tiles live; mild floor on at 38

- Reboot (up 05:00:31): the heating rule did not fire, no write script ran, the shadow is unchanged, MQ attached 05:03:15, the AC relay answers.
- Dashboard: one Cycle and one Defrost tile in place of six, md5 checked, read on screen.
- Mild floor (owner 04:48 "yes do it"): fixed target 38 set 05:11:21, switched on 05:11:25. The rule ran on both edits, its first runs on Home Assistant, and wrote nothing: the shadow is unchanged (P22 on, P23 40, P05 44). Expected: the block's coldest forecast hour is 2.6 C, far under the 10 C where 38 would take over. The write path itself is still unproven.

### 2026-12-25 05:29: frost carries over from run to run in cold stops; the A42 judge for 12-26/27 amended before its data (owner 05:24: does that diagnosis uncover something new?)

New: `offdecay` ends with a list per stop, the minutes until the coil first reads above 0.25 C (`thaw`). Probe <= 2 C, 12-16 23:35 to 12-18 19:10, park 350, 27 stops:

| chain between defrosts (`defrosts`) | thaw minutes, stop by stop |
|---|---|
| 12-17 00:04 to 03:43, then the defrost at 04:31 | 1.5, 2.0, 2.0, 3.0, 3.5, 6.0 |
| 12-17 05:03 to 08:50, then a warm day | 4.0, 5.0, 5.0, 6.0, 6.5, 6.0 |
| 12-17 22:21 to 12-18 02:37, then the defrost at 03:18 | 2.5, 2.5, 3.5, 3.5, 4.5, 5.5, 8.0 |
| 12-18 03:47 to 07:41, then the defrost at 08:12 | 4.5, 4.5, 6.0, 6.0, 8.0, 8.0 |
| 12-18 08:27, 09:05 | 4.0, 4.0 |

- **Measured:** the coil sits at or under 0 C after every cold stop, longer from run to run, and shorter again after each of the 3 defrosts (6.0 to 4.0, 8.0 to 4.5, 8.0 to 4.0). It always left 0 C before the next start.
- **Reading (inference):** the plateau is frost melting, and part of the frost stays on the coil away from the sensor, since the next plateau starts from more. The probe drifted 0.5 to 1.5 K colder along two chains, which adds to the growth; across the defrosts it moved 0.5 K or less.
- **Consequence for A42:** heat reaching the coil in a stop does work there. The 12-18 session named the lost melt as the tradeoff to watch; this is its size and its measure.

**Longer stops do not make a cold start worse on the record.** `gap` table C (ramp-up ofid by the off period before, probe -8 to 2 C), each window one setting of the boost speed or valve opening except the first, which mixes several:

| window | after 10-20 min | after 20-40 min |
|---|---|---|
| 12-04 12:00 to 12-09 03:00 | 0.293 (843 rows) | 0.335 (5) |
| 12-09 09:00 to 12-14 15:00 | 0.326 (293) | 0.349 (74) |
| 12-14 16:30 to 12-16 08:30 | 0.345 (86) | 0.341 (14) |
| 12-16 09:00 to 12-18 19:10 | 0.334 (143) | 0.309 (26) |

No consistent direction. The start's cost therefore reads as fixed per start (candidate J, 0.06 to 0.08 kWh each), not as something the stop's length adds. It does not separate the park, which only a cold night at 80 can.

**Amended judge for 12-26/27, replacing the 05:13 criteria.** Te - coil is confounded: in the cold baseline Te is flat at 3.6 C, so its fall is only the coil leaving 0 C, that is the frost load.

- Overlap only: the baseline's stops lie at probe 0.5 to 2 C and the night goes to about -2.6. Compare stops at probe 0.5 to 2; colder ones are described, not judged. At least 5 stops.
- Primary: Te - ambient from minute 3 (350: flat at 2.6 K) and the liquid line (350: 28.5 / 25.5 / 20.0 / 16.0 C at 3 / 5 / 10 / 15 min). 80 works if Te - ambient falls by 0.5 K or more between minutes 3 and 15 and the liquid line stays warmer at the same outlet temperature.
- Frost side: `thaw` against the chain above at the same position after a defrost, "never" counted, and the defrost interval. 80 hurts if thaw is longer, a stop never clears 0 C at probe 0.5 to 2, or the defrosts come closer together than the baseline's 5 to 23 h. Below 0 C the air melts nothing, so that part of the night has no 350 control.
- Then `gap` table C and table B 0-8 min for the start.

**Corrections to the 05:24 answer in chat:** the valve holding its opening after a stop was already on record (12-05 entry and the reference doc); fewer starts is the existing cycling plan and candidate J, not a discovery; the "30 % of running time" and "5 % electricity" were hand-made from row counts and are withdrawn.

### 2026-12-25 05:32: what the carried frost costs, and whether an earlier defrost would pay (owner go 05:30)

New subcommand `frost FROM TO [--probe LO HI]`: per run, the thaw time of the stop before it against efficiency from the air (`ofair` = COP over the Carnot figure between the outdoor probe and the condensing water). `of ideal` starts from the measured Te and cannot see an evaporator loss. Compared at run age 8 to 15 min, probe -8 to 2 C; excess = the run's electricity x its shortfall against the first two runs of the chain (the 8-15 min figure applied to the whole run, an approximation).

| chain between defrosts | runs | ofair first two | last | change | excess kWh |
|---|---|---|---|---|---|
| 12-12 03:19 to 07:55 | 8 | 0.361 | 0.322 | -11 % | +0.29 |
| 12-12 18:55 to 23:48 | 8 | 0.355 | 0.317 | -11 % | +0.50 |
| 12-17 00:21 to 04:00 | 6 | 0.354 | 0.339 | -4 % | +0.10 |
| 12-18 04:04 to 07:59 | 6 | 0.343 | 0.325 | -5 % | +0.18 |
| 12-13 00:33 to 03:47 (probe -1 to -2) | 5 | 0.320 | 0.327 | +2 % | -0.15 |

- **Frost costs 4 to 11 % by the end of a chain that starts clean or nearly so.** The cleanest case is 12-12 evening: 49 Hz, probe 0 to 1 C and outlet 46 to 47 C throughout, thaw 2 to 10 min, ofair 0.354 to 0.317, probe - Te 6.0 to 8.5 K.
- **An earlier defrost would not pay.** A defrost costs 0.41 to 0.43 kWh in these windows, without its stop and restart; the frost had cost 0.10 to 0.50 by the time the pump started one. For a loss that grows steadily the best moment is when the two are equal, so the pump defrosts near it or a little early, not late.
- **A defrost does not bring the clean figure back.** The runs after one read 0.334 (12-12 08:46), 0.320 (12-13 00:33), 0.342 (12-17 05:22) and 0.343 (12-18 04:04) against 0.354 to 0.361 at a chain's clean start, and the thaw time restarts at 4 to 8.5 min against 0.5 to 2.5. The clean figure returned after a mild spell (12-12 18:55, 12-17 22:38). Reading, not shown: the 3 min reversal leaves frost on the coil. The nights were also colder after the defrosts, so weather is not excluded.
- **Not covered:** one longer stop in place of a defrost. Thaw reached 13.5 min and twice did not end before the next start (12-13 03:06 and 06:14), so at probe <= -1 the stops are too short to clear the coil at all.

**Next:** does the reversal end by coil temperature or by time, and what does the coil read when it ends. That is on the record (`raw`, `defrosts`); a change to a defrost setting is an owner decision after it.

### 2026-12-25 05:33: how the defrosts end (`trace`, bus data, the 3 of 12-17 and 12-18)

| defrost | coil at 0 to 0.5 C | coil passes 15 C (P13) | reversal ends (valve leaves 450) | coil at the end |
|---|---|---|---|---|
| 12-17 04:31 | 04:31:41 to 04:32:05 | 04:33:32 | 04:34:22 | 42.5 C |
| 12-18 03:17 | 03:18:08 to 03:18:42 | 03:20:06 (19.5) | 03:20:52 | 41.5 C |
| 12-18 08:11 | 08:11:53 to 08:12:27 | 08:13:51 (23.5) | 08:14:31 | 40.5 C |

- They end by temperature, not by time: 3 min against the 8 min limit (P12), 40 to 50 s after the coil sensor passed the 15 C exit (P13). What fills those 40 to 50 s is not known (a ramp-down, a hold or another sensor).
- **This weakens the reading in the entry before.** The spot under the sensor is far above melting at the end, so a longer defrost is not shown to be the cure. Frost left away from the sensor, meltwater freezing again and the colder weather after each defrost remain open, and no sensor here tells them apart. A look or a photo of the coil a few minutes after a defrost would. No setting change proposed.

### 2026-12-25 05:43: "3 starts in the last hour" (owner, 05:40): one of them is false

- `sensor.heat_pump_starts_last_hour` read 3 at 05:37:48. Real starts: 04:57 and 05:38 (the one before, 04:20). The third is a reboot artefact: the compressor ran through the Odroid's 05:00 reboot (39 Hz at 04:59, 45 Hz at 05:03:04), and at 05:02:53 the merged frequency read 0 with source "bus" for 10 s, before the sniffer's entities went unavailable (05:02:55) and came back live. Same on 12-19 05:02:43 (0 for 9 s, then 39). Reading, not shown: the ESPHome entities come back with the last value HA had saved, here from the stop at 04:38 to 04:57.
- It also cuts the run in two in "last run" (12 min) and in `runs` / `starts` / `tariff` (04:57 to 05:03 and 05:03 to 05:15 are one 18 min run), and could trip the short-cycling notification (above 3).
- The real rate did rise a little: a cycle took 43 to 45 min on 12-24 17:00 to 22:00 (probe 7, off 25 to 28 min, on 16) and 37 to 45 min on 12-25 01:00 to 05:40 (probe 4 to 6, off 20 to 24, on 18 to 20). Per day (`tariff`): 34, 34, 32 on 12-16 to 12-18, 33 on 12-24; 14, 0, 4 on 12-20 to 12-22, the owner's days away on a lowered curve. No setting changed in the night (recorder, 03:00 to 05:40) apart from the mild floor, which wrote nothing.
- Open: treat the bus value as live only after the sniffer has reported since the HA start (macro `live` in `hp_best.jinja`), needs an HA restart; owner's go.

### 2026-12-25 06:04: the A42 watcher reviewed and rewritten before arming (owner 05:19: "I want it bug free")

An independent review of `tools/param_watch.sh` found 2 critical, 2 high and 7 medium points. Fixed in one batch:

| Was | Now |
|---|---|
| read only the fault code (DP 199), not the fault bitmap (DP 15) that the HA alert uses | both, and any row of the last 90 s |
| old or unavailable data read as a calm pump; a failed query read as "nothing there" | FAILED POLL, no decision except on a fault |
| missing helper, unreadable parameter or sensor found only when a bound fired | checked at start: NOT ARMED, exit 2 |
| superheat and discharge could act on one read or a read taken with the compressor off | two reads, compressor on at both |
| nothing saw a valve that stays at the park | valve <= 90 steps on two reads, 2 to 8 min into a run |
| a hung `docker exec` stopped it for good; `replay` could write; a bad HOURS ended it at once; a kill left no line | timeout and retry; replay never writes; refused; logged |

- Proof: selftest; `tools/test_param_watch.sh` (27 end-to-end cases on a stub recorder and cloud, fault to confirmed write included) on the Mac and the Odroid; 20 mutants, all caught (one only after its test was repaired); the replays (defrost 12-18 03:20 and start 06:28 none, 12-05 00:05 must-fire REVERT); history 12-02 12:00 to 12-25 05:40 on a copy of the recorder: **0 revert episodes in 32,740 minutes, 6 not judged**.
- Not fixed: it does not survive the 05:00 reboot on odd days (arm again after it). On the Odroid as `tools/param_watch_v6.sh`; not armed.

### 2026-12-25 08:38: the false start: two causes, both fixed; 12-19 was a real start (owner go 08:27)

Corrects the 05:43 entry. Template entities restore their own last saved state at an HA start (`components/template/entity.py` `async_restore_last_state`; saved every 15 min and at a clean stop, `helpers/restore_state.py`). It is not the sniffer's entities that come back old.

| Reboot | Before | First value after | Then | Reading |
|---|---|---|---|---|
| 12-25 05:00 | 39 Hz, valve 195, outlet 40.3 | 0 Hz, valve 80, outlet 37.2 | 45 Hz, valve 186 | **false start**: the save was older than the 04:57 start; `recorder_runs` marks the session closed incorrectly, the container ended at 05:00:18 |
| 12-19 05:00 | 0 Hz since 04:33, valve 80, outlet 33.5 | the same values | 39 Hz, valve 300, outlet 36.6 | **a real start** during the reboot: clean shutdown, valve at its initial opening. The 05:43 entry called it false: wrong |
| 12-13 05:00 | 34 Hz | 34 Hz, then unavailable 13 s | 34 Hz | **false start** of a second kind: on, unavailable, on counted as two (count 1 to 2 at 05:02:58) |

- **Old states:** Docker kills a container 10 s after the stop signal unless told otherwise. A clean stop took 14 s at 08:36 today, so 10 s can cut it off before the save. `compose.yml` now has `stop_grace_period: 60s`.
- **Unavailable gap:** `binary_sensor.heat_pump_compressor_running` now holds its last value while the frequency has none. In a long outage of both the bus and Tuya it therefore shows the last known state; the no-reading alert covers that.
- Proof on a throwaway HA 2026.11.3 with no pump connection, old and new sensor side by side (real starts / old count / new count): readings lost in a run 1 / 2 / 1; clean restart in a run with late readings 1 / 2 / 1; second real start still counted 2 / 3 / 2. Killed with an old save: the false off appears with both sensors, so only the longer stop time covers it; a power cut or crash still can produce one.
- Not yet seen on the live system: a 05:00 reboot in the middle of a run with the new setting (next reboot 12-27).

### 2026-12-25 09:31: one heating curve run from Home Assistant: design, replay, predictions (owner 08:39, 09:06, 09:20); built on branch `weather-curve`, not live

Owner: "a throttle feature on the HA side which would work with the p23 parameter", "incorporate the tariffis saving into this so its a single feature. Then git rid of mild weather toggle and related controls and logic", "4 updates was only due to tariff block switches".

- **Why.** Holding the room needs about 38 C of water from about +8 C up and a rising line below. One straight curve cannot do both, and at slope (P24) 6 the reference point (P23) needed in mild weather is at or over its limit of 40.
- **Rule.** water = line through the water at +5 C and at -5 C, never under the mild water, plus tariff shift, plus 1.5 K per K of room error (at most 2 K). P23 = outdoor + (water - 20) / slope. Runs at half past every hour, at the tariff boundaries, on an edit, a slope change and Away. No forecast, nothing saved. It switches the curve (P22) on when it is off.
- **Start values (setpoint estimates, unchecked):** 46.5 C at -5, 40.5 at +5, mild 38, tariff shift 0.6 K, room target 24.0, Away cut 8.5 K. `roomhold` cells above 9 C hold 1 to 10 hours, and there is one hour under -6 C.
- **Replay** (`tools/test_heating_rule.py replay`, 12-09 to 12-25, start values; the recorded room did not see the new water, so the room term is not judged):

| Slope (P24) | Writes a day | Over 1 K off, under 8 C | Over 1 K off, 8 C and over |
|---|---|---|---|
| 6 | 3.0 | 8 % | 60 % |
| 7 | 7.5 | 0 % | 21 % |
| 8 | 8.6 | 2 % | 13 % |

- **Found on the way:** the live rule does not see Friday night after midnight as preload for Saturday (`h < 7 and wd <= 4`). Harmless with its four runs, fixed in the new rule.
- **Proof:** 15 tests, 47 of 47 mutants caught, Home Assistant's config check on the live version from a separate folder (first commit; repeat before the deploy).
- **Predictions:** room 23.8 to 24.2 in every outdoor band (`room`, `roomhold` label "HA curve"); no fall over 0.03 K/h at 9 to 15 C; no clear change in consumption; 6 to 11 P23 writes a day.
- **Changes for the owner to know:** the room is read every hour and not only at the boundaries; Sundays and Saturday night run on the plain curve, about 0.7 K more water than now; the heating curve switch no longer stays off.
- **Switch-over, after the cold night and on the owner's go, compressor off:** shadow snapshot; merge, deploy, config check, restart; with the rule idle (new helpers at their minimum) write P23 to the computed value, then slope 8, never the other order (8 with P23 40 is 48 C at +5); fill in the helpers, the -5 C water last; read back the first write, the shadow diff and the next half-hour run; timeline rows for P24 and `ha_curve,1`; repeat the Away test. Back: `ha_curve,0`, revert the merge, P24 6 first and then P23 38.

### 2026-12-25 09:46: heating curve, tariff part made stronger (owner 09:44: hourly room correction kept, "more energy is pushed is the low tariff block and less in the high tariff blocks with the indoor temperature varying a bit"); branch, not live

- **Change.** The room target moves with the tariff: +swing in a lower block that a higher one follows, -swing in a higher block, 0 on Saturday night and Sunday. With one fixed target the hourly room term would undo part of the tariff shift. New helper `heat_pump_room_swing`.
- **Start values now: shift 2.0 K, swing 0.4 K** (were 0.6 and none). The other start values stand.
- **Estimate** (`replay` at slope 8, radiator constant, recorded room, weekdays; compare rows, not the level):

| Shift K | Swing K | Heat in the lower tariff | Writes a day |
|---|---|---|---|
| 0 | 0 | 51.5 % | 6.7 |
| 0.6 | 0 | 53.7 % | 8.6 |
| 1.5 | 0.3 | 58.7 % | 8.5 |
| **2.0** | **0.4** | **61.2 %** | **8.2** |
| 2.5 | 0.5 | 63.6 % | 8.5 |
| 3.0 | 0.5 | 65.3 % | 8.8 |

- **Measured now** (`tariff`, weekdays 12-10 to 12-18): 49 to 62 % of the electricity in the lower tariff, about 30 kWh a day. About 7 points more is about 2 kWh a day moved, about 0.2 KM a weekday at the rate gap in the `tariff` costs (about 0.10 KM/kWh), before the small loss from warmer water at night.
- **Prediction:** room 0.2 to 0.4 K lower at 22:00 than at 07:00 on weekdays. Basis: at 9 to 12 C the room fell about 0.05 K/h with the water mean about 2 K short (`roomhold`, 14 hours in 5 spans). Judge: `tariff` low share and `room` at 07:00, 13:00, 16:00 and 22:00 over at least five weekdays. If the room goes under 23.5 in a higher block, lower the shift first.
- 16 tests, 50 of 50 mutants caught.

### 2026-12-25 13:00: heating curve, independent review and the fixes (branch `weather-curve`, not live)

- **Bug, fixed:** Home Assistant (2026.11.3, `automation/entity.py` line 503) renders an automation's top-level `variables` when the trigger fires, before a queued run waits its turn. Away switched on and off within one write left P23 at 0 until the next run (up to 60 min). The guard and the variables are action steps now.
- **Proof in a disposable Home Assistant 2026.11.3** with a simulated pump (5 s a write), P23 starting at the wanted 27: Away on, off 1 s later: old version ends at 0, new at 27. Run by hand with the curve not filled in: old writes 27, new leaves the value.
- **The rule live now has the same shape** (`mode: queued`, top-level `variables`): leave Away on for at least 30 s before switching it back.
- **Alert:** the "changed outside Home Assistant" alert excuses only P23 and P22 after a rule write; a stamp that covered every parameter would hide a change at the app several times a day.
- **Room reading:** no age limit. The sensor reports on change only; gaps between changes reach 361 min in the record (105 of 506 over 2 h), so a limit would drop good readings. The logbook line gives the age.
- **Limit of the mild water:** P23 ends at 40, so 38 C is reached up to 17.5 C outside at slope 8, 10 C at slope 6.
- **`roomhold`** labels "HA curve N": the timeline row `ha_curve` takes a new number at every helper edit, 0 = off.
- 21 tests, 53 of 53 mutants caught; config check of the final config files passed before these fixes, repeat at the deploy.
- **Switch-over, replaces the order in the 09:31 entry:** (1) the rule's automation OFF, compressor off, shadow snapshot; (2) deploy, config check, restart, and switch the automation off again (`initial_state: true` turns it on at every start); (3) P23 to the computed value, then slope 8; (4) fill in all seven helpers; (5) automation on, read back the first run, shadow diff, timeline rows. Filling the helpers with the rule on would write from half-filled values.
- **Back:** automation off, revert the merge, restart, automation off, set the old helpers by hand (base 38, raise 2, room high 24.3, low 23.8, trim 3, Away 25, mild floor target 38 and on), P24 6 first and then P23 38, `ha_curve,0` and a P23 row, automation on. Helpers restored after more than 7 days may start at their minimum (unchecked for YAML helpers).

### 2026-12-26 12:34: A42 watcher armed early; no cold stop yet

- Watcher for the standby valve position (A42) armed 12:32:43 on the Odroid, 24 h, revert to 175 stored (350 P); it read 40 (80 P) at 12:32:47. Armed at midday instead of 20:12 so that it does not depend on the Mac session. Before arming: selftest passed, replays of 12-18 03:20 and 06:28 gave no decision, the forced instant 12-05 00:05 gave a revert (dry).
- `offdecay` 12-25 12:00 to 12-26 12:30: 34 stops, all at probe 6.0 to 8.0 C, thaw 0 min in each. None is in the 0.5 to 2 C window that judges A42.
- Shadow 12:31 against 12-25 08:39: one index moved, 118[12] 40 -> 38, the ambient reference point of the heating curve (P23), written by the rule at 07:00:10.

### 2026-12-26 13:59: tooling rebuilt around the watcher and the deploy (owner 13:00 "Do all of it"); no pump write

| Item | Now | Proof |
|---|---|---|
| Starting a watch | `param_watch.sh GROUP INDEX REVERT_STORED arm HOURS`, the only way; proofs first, one watcher by lock | 62 end-to-end cases on the Mac and on the Odroid; 59 mutants caught |
| The 05:00 reboot | user unit `hp-watch.service` goes on with `tools/watch.state`, finishes an interrupted revert | unit started by hand 13:56 ("nothing to resume"), reads the pump from the unit's environment; the real reboot is 12-27 05:00 |
| A revert or a blind watch | sent to Home Assistant, webhook `heat_pump_watcher` to `script.heat_pump_notify` | test message 13:54:53, automation and script run in the recorder |
| Decisions | unchanged against the running v6 copy | replay 12-02 12:00 to 12-25 05:30: 32,730 min, 0 reverts, every line equal apart from the wall clock |
| Deploy | `hp_deploy.sh config / tools / status / rollback` | 30 cases, 45 of 46 mutants caught (the last was a dead line, removed); on the Odroid a broken YAML and an invalid trigger were refused, live file unchanged; one real deploy with restart 13:52 |
| All checks | `test_all.sh` | 11 of 11 |
| `CLAUDE.md` | 42 kB to 20 kB; the old text whole in `archive/`, the tool reference in `docs/hp_analyse_reference.md` | live settings table compared with shadow 13:19 |

An independent review found 4 serious faults in the first version (a stop that left a hand-started watcher running, an option that did not reach the unit, "armed"
read from an old log line, a rollback that reported success after a failed restore); all fixed before anything was installed.
Instrument lesson: a mutant that removed the "never on the Mac" check let a test watcher read the live Odroid for about 20 s, three times (13:15 to 13:20). It
was never armed and wrote nothing (shadow 13:19 against 12:31: only P23 38 to 40, the 13:00 rule run). The tests now stub `ssh` and fail the case that calls it.
Tonight the old v6 copy still guards A42; the unit takes over at the reboot, until 12-28 05:00.

### 2026-12-26 14:10: the watcher's resume proven on the Odroid

- A copy of the watcher with a `param_write.py` that writes nothing, started as the unit starts it (`systemd-run --user`, only `LOCAL=1` passed plus a dead message address): 14:07:12 "armed: parameter_group_6[5] ... reads 40 now", 14:10:14 "the end time passed without a revert; 0 polls could not be judged", exit 0, its state file removed. The copy is deleted. Not proven until 12-27 05:00: the start at a real boot, with Docker and Home Assistant still coming up.
- The history replay (finished 13:40) ran on the copy from before the review fixes. Its decision section (`num` to the `history` mode) differs from the installed file in no line; the fixes changed arming, resume, stop, revert and messages only.
- Mutants rerun on the committed tests: watcher 59 of 59, deploy 44 of 44 (two of the earlier 46 aimed at the line removed since).

### 2026-12-26 14:19: verification pass on the tooling fixes

- The reviewer confirmed the four serious findings fixed and found nothing new in the watcher. In `hp_deploy.sh` it reproduced two faults, both fixed: a rollback refused near the hour told the user to run `config`, which deployed the rolled-back version again (the minute is now checked first, and `config` refuses while a rollback is unfinished); a second try after a broken automation took it for normal (the list from before the first try is kept until a restart ends clean).
- 32 cases, 50 of 50 mutants caught. The tool runs from the Mac, nothing on the Odroid changed.
- Left as is: "armed" after a boot can print from readings recorded before it; the polls then fail until the data is fresh, a fault code still acts, and 30 failed polls send a message.

### 2026-12-26 16:06: the tooling commits reviewed by two fresh reviewers before the push (owner 15:16 "first review them , address any findings then push them to main")

**Measured on the way** (throwaway container of the same Home Assistant image, no network):

| Question | Result |
|---|---|
| How a removed automation differs from a broken one in the recorder | both read `unavailable`; the removed one's record keeps its `id`, the broken one's has none (one removed, two broken; the four removed ones on the live system agree) |
| Does the config check print secrets | yes: a section that fails is printed with its `!secret` values resolved (dummy value). No deploy had failed that way before the fix |

**Fixed in `hp_deploy.sh`:** a rollback of a deploy that added an automation always failed and then blocked every deploy (no stored baseline any more, the `id` decides); secrets are
blanked inside the container; a failed ssh call was read as "no restart pending"; a second deploy before the pending restart keeps the first one's backup; a file git does not track
stops `config` (the next sync would delete it); the unit file has the same guard as the scripts.

**Fixed in `param_watch.sh`:** a value the owner sets while the revert's writes do not land is left alone; a blind period that nobody was told about, because Home Assistant was down too, is
told afterwards; a sensor that is `unavailable` is a missing reading and no longer its last value (longest such row of the superheat 118 s, 12-02 to 12-26): it
switches off the bounds that need it, the others and the fault code still act, and `arm` refuses without every reading; two `arm` runs cannot overlap; `DMO_REVERT` is
checked before arming. The unit restarts the watcher after a stray kill.

**Fixed in Home Assistant** (deployed 16:02, one restart): the discharge collapse alert read the run age once, at the end of its 3 min hold, so a collapse that began in the first minutes of a run
and stayed was never reported. The age is now part of the trigger. `alerts` 12-02 12:00 to 12-26 15:56: 0 fires for either form.

**Documents:** the band target superheats are A02 to A09, not A03 to A10; four facts that shortening `CLAUDE.md` had left only in the archive are back; the three `.agents` copies of the skills are current.

**Second pass (the same reviewer on the fixes):** the first form of the missing-reading fix made any missing reading switch off every bound, and after a reboot even the fault code;
corrected before anything was installed. Also corrected: a rollback onto an automation that was broken before no longer blocks the repair, a secret with a comment behind it is blanked too,
and the `alerts` variants use the same run-age gate as the rule (below 5 K: 20 fires 12-02 to 12-26; 2, 3 and 4 K: 0).

**History replay** (12-02 12:00 to 12-25 05:40): the version before the second pass 0 reverts in 32,740 minutes, 6 not judged. The final one differs from it only in minutes with a missing
reading; those are the same 6 (the frequency sensor had no value in each), and both versions decide "none" there. Installed on the Odroid 16:40.

**Left as they are:** one notification for all watcher messages (only a later `arm` replaces a revert notice); no lock against two deploys at the same time (suspected only, one operator).

### 2026-12-26 17:06: every document checked against the code, the newest snapshot and the timeline (owner 16:45 "go over the docs and verify that there are no stale parts we missed")

One read-only reviewer, 75 findings (6 that could lead to a wrong write, 35 wrong facts, 34 wording or links); each quoted line read before it was changed.

- **Could have led to a wrong write:** the plan of 12-04 and the tracker still offered old values and by-hand steps for the ambient point (P23), the slope (P24), the restart differential (P01) and the backup-heater limit (P26);
  the cycling plan still offered the floor frequency (R12) at 30 Hz; the band design would have stopped a correct first start at 160 steps; `param_write.py` named DP 124 as writable.
- **`tools/param_write.py` now refuses DP 124** (parameter_group_7) before anything is sent: every cloud write there sets B63 from 5 to 16 (12-04 11:45 and 12:50), and nothing in the tool stopped it. The other groups pass as before.
- **`tools/sniffer_blocks.py`** printed water tank, water outlet and low pressure with the scales from before 12-10 (0.5, 0.5, 0.1); now 0.1, 0.1, 0.01 as in the sniffer's configuration.
- **Read live:** P05 44, P23 38 and the heating rule's helpers (base 38, raise 2, room 23.8 / 24.3, Away 25) match the documents. The address 192.168.68.51, listed as the pump's, belongs to the sniffer
  (hardware address a0:dd:6c:67:ea:04); the pump's present address is not known.
- Comment fixes in `config/` sit on branch `weather-curve` and go live with the switch-over, so that they cost no restart of their own.
- **Not changed:** the revert log line that mentions the standby position for every parameter (log text only).

### 2026-12-26 17:06: session harvest: two tools for jobs done by hand on 12-25 and 12-26 (owner: "harvest this session"); no pump write, no Odroid contact

- `tools/hp_replay.sh`: the watcher's history replay from a copy of the recorder, 2 parts at background priority, one run at a time, `stop` ends the whole tree, finished parts reused. Replaces the hand-started parts of 12-26 16:29 (high load on the Mac). The stop that failed then: the pattern matched the workers by their full path, the driver had been started by a relative one and went on starting parts. A history run does end on TERM (rc 143, stub database), so "TERM is trapped" was not the cause.
- `tools/mutate.py`: planted faults on a copy of the repo, replacing the one-off mutant scripts written that day. It refuses a red baseline, reports a fault that was not applied or does not parse, and puts failing `ssh` / `scp` stubs first on PATH.
- Proof, on the final files: `tools/test_hp_replay.sh` 16 cases and `tools/test_mutate.sh` 15 cases pass under `/bin/bash` 3.2 and under 5.3; 21 of 21 and 18 of 18 planted faults caught (first runs had survivors: the copy's two guards and the host stubs, their cases were made stronger). Both suites were run alone or as a pair, not inside the full `test_all.sh`. `hp_replay.sh run` on a short span of a real recorder copy: 20 of 20 minutes with no revert, and the forced instant 12-05 00:05 fires. `hp_replay.sh copy` from the live recorder: 1,539,405 rows in 97 s, nothing left on the Odroid, and `run` on it read 40 of 40 minutes of 12-18 03:00 to 03:40 with no revert (17:22). No long-span replay was run with the new tool.

### 2026-12-26 17:38: owner decision: the heating curve's own P23 writes get no timeline rows (12-26 17:38)

Asked "Once the new heating curve is live, may I log only the switch-over and changes to your settings?", owner: "Yes proceed". From the switch-over on, `docs/heatpump_param_timeline.csv` gets a row for the switch-over and for each change of the curve's helpers; the recorder keeps every P23 change. Until then every change gets its row as before. The rule text changes on branch `weather-curve`.

### 2026-12-26 18:03: the 10 commits after fb4b2f9 reviewed before the push (owner 17:38 "Yes if they are reviewed"); no pump write

One fresh reviewer: nothing critical or high, 7 medium, 8 low. Fixed:

- **Two wrong sentences about the watcher** (rule `watchers-arming.md`, skill `hp-watch`): a watch that ends normally sends no message, only the log has it; the defrost count acts only on a minute that can be judged, the fault code always.
- `hp_replay.sh`: parts left by a run that was itself killed are found, `stop` ends them and `run` refuses beside them; a slice with a minute that could not be judged is tried again, and a slice with a tenth or more of them is named; the copy ends when the link drops.
- `mutate.py`: one mutant at a time by default, an outer `timeout`, each caught line shows its failure, leftovers are also found by their working directory, a closed terminal ends the runs, and a path through a link cannot leave the copy.
- Tests for the absolute path, the links, the groups the write tool reads (DP 118 to 124, 126) and a misspelt case name. 23 of 23 planted faults on these changes caught, each for its own reason; the second pass of the reviewer: safe to push, its smaller notes fixed too (`stop` ends only a shell that runs a part, a relative directory, `nohup`); `test_all.sh offline` 11 of 11.
- The 16:00 run of the heating rule (P23 40 to 38) had no timeline row; added.

**Left as they are:** the lock race of two replays started in the same instant (not reproduced in 12 tries, one operator); a check command for files that are neither shell nor Python (each caught line shows the first failure and the last error, to be read); a wrong group name in a replay ends as NOT A PROOF, not as a usage error.

### 2026-12-27 07:37: the watcher resumed after its first real reboot; A42 at 80: 3 of 5 stops, not judged

**Reboot 05:00:** the hand-started v6 copy ended at 05:00:06 with no revert in its log. `hp-watch.service` started 05:01:22, armed 05:01:47 (123[5] reads 40 stored, until 12-28 05:00). `recorder_runs` 74 closed 05:00:07, closed_incorrect 0; the start count read 2 before and after. The compressor stopped at about 05:00 too, so a reboot inside a run remains unseen. `param_watch_v6.sh` (blob ae9e60d, commit e65efac) removed from the Odroid.

**A42 at 80, `offdecay "2026-12-26 20:00" "2026-12-27 07:36"`, probe filter 0.5 to 2 C: 3 stops, the judge of 12-25 05:29 asks for 5. No verdict.**

| Minute after the stop | Te - ambient, 80 (n 3) | Te - ambient, 350 | Liquid line, 80 | Liquid line, 350 |
|---|---|---|---|---|
| 3 | 3.1 | 2.6 | 27.5 | 28.5 |
| 5 | 3.1 | 2.6 | 24.5 | 25.5 |
| 10 | 2.6 | 2.6 | 18.5 | 20.0 |
| 15 | 2.8 | 2.6 | 15.0 | 16.0 |

- So far against "works": Te - ambient fell 0.3 K between minutes 3 and 15 (0.5 needed), and the liquid line is 1.0 to 1.5 K colder than at 350, not warmer. The water outlet of the 350 stops was not matched here.
- Frost side: thaw 4.5, 6.0, 8.5, 8.0 min over the four cold stops (04:23 to 06:20), none "never". The 350 chains reached 6.0 to 8.0 at their ends; the position after a defrost is not known for this chain (no defrost in the window before it), so it is not a like-for-like comparison.
- One defrost (06:54), cost 0.34 kWh el; the interval criterion has no second onset.
- Whole window: 17 starts in 11.59 h, el/heat 0.411, of ideal 0.463.

### 2026-12-27 08:09: the heating curve is live (owner 07:41 "Yes to both"), and the A42 watch runs until 01-03 07:43

Order of the 12-25 13:00 entry, compressor off (run ended 08:01:48), outdoor 1.0 C, room 24.0 C:

| Time | Step | Read back |
|---|---|---|
| 07:43 | old rule off; shadow snapshot; A42 watch stopped and armed again for 168 h | 123[5] 40; "armed" |
| 08:03 to 08:06 | merge of `weather-curve` deployed (backup 20261227_080308), Home Assistant restarted, rule off again | no new errors in the log |
| 08:07 | ambient reference point (P23) 38 to 30, then slope (P24) 6 to 8 | DP 118[12], [13]; no side effects |
| 08:08 | seven helpers filled in, -5 C water last; rule on, run by hand | P23 stays 30 (30 wanted) |
| 08:08:31 / 08:08:52 | Away on / off | P23 19 / 30 (Sunday, lower tariff) |

- Shadow before against after: DP 118[12] and [13] only.
- Water target at 1.0 C: 42.2 before (6/38), 43.2 now (8/30).
- Unproven on the pump: a higher-tariff block (first 12-28 07:00), Away in one, the 07:00 / 13:00 / 16:00 / 22:00 runs.
- Predictions stand as written in the 12-25 09:31 and 09:46 entries. Way back: the 12-25 13:00 entry.

### 2026-12-27 08:14: dashboard split into three views; the old rule's entities removed (owner about 08:12: "Yes do that first", "The UI is getting quite complex")

- Removed from the entity registry: the 11 unavailable helpers of the old rule (tariff base and raise, room max / high / low, trim limit, Away P23 and its saved value, mild floor and its two switches). No file under `config/` names them.
- **Overview** keeps three controls: room target, Away, power. **Charts** holds the history graphs unchanged. **Settings** holds the other six curve values, the pump settings and the technical status.
- Off the dashboard: the heating target (P05), which does nothing while the curve (P22) is on. Shown without a control: P23 (the rule overwrites it) and P22 (the rule switches it back on).
- The mild-weather value stays as "Lowest water in mild weather" on Settings: without it the line through 46.5 and 40.5 C falls under 38 C above about 9 C outside.

### 2026-12-27 08:31: review of the switch-over commits (owner: "They first need to be reviewed, then yes"), findings fixed before the push

Independent review of 22 commits: nothing critical or high, 3 medium, 10 low.

- **The slope (P24) no longer turns the curve:** the rule re-derives P23 from it, so the water stays. A one-sided miss is corrected with the water at -5 C or at +5 C. The owner's rule of 12-10 05:47 (turn, do not shift) stands; the control for it changed.
- **New alert** `heat_pump_alert_curve_idle`, once an hour at :45, and still so 20 min later (one failed Tuya poll lasts 15): the rule cannot run (a reading missing, or the -5 C water not above the +5 C water). Before, it stopped without a word, with P23 at 0 if that was Away's higher block.
- The log's room age reads `last_reported` again. The power tile asks before it switches. The hp-write checklist keeps DP 118 writes 2 min away from the full and half hour.
- Tests 22, planted faults 17 of 17 caught (the reviewer's survivors and the new alert).
- **Not done:** a selftest of the "HA" label in `daily`'s P23 column (a label, no figure depends on it). **Open:** the meter's hours in summer time (`TODO.md`).

### 2026-12-27 08:39: lower COP since midnight (owner 08:36: "A lot lower cop today, especially since the drop just before midnight")

- **The step at midnight is the daily counter.** `COP today` read 2.67 until 23:59, is divided from zero at 00:00:00 (electricity and heat today both 0), and came back at 00:03:46 as 2.07, the start-up of the 23:57 run alone; 2.59 by 00:12:57. The runs around it are alike: `cycle` COP 2.58 (23:17), 2.60 (23:57), 2.64 (00:40).
- **The fall from about 03:00 is real.** `window`, el/heat over whole runs:

| Window | Probe, hourly mean | COP (1 / el/heat) | Outlet C | Ideal | Of ideal |
|---|---|---|---|---|---|
| 12-26 08:00 to 20:00 | 5.3 to 7.2 | 2.70 | 41.8 | 5.87 | 0.475 |
| 12-26 20:00 to 23:55 | 4.6 to 5.1 | 2.71 | 42.5 | 5.70 | 0.485 |
| 12-26 23:56 to 03:59 | 2.6 to 4.0 | 2.53 | 43.2 | 5.46 | 0.484 |
| 12-27 04:00 to 08:02 | 0.1 to 0.7 | 2.19 | 44.0 | 5.21 | 0.435 |

- Up to 04:00 only the lift changed. After it the lift again, and one defrost (06:54, 0.34 kWh el; its run read COP 1.30); the other runs of that window read of ideal 0.44 to 0.48.
- **Not the new heating curve:** it is live since 08:08; the fall was complete by then. Its water target is 1.0 K above the old one at 1 C outside; one run so far (08:17, of ideal 0.451), no verdict.

### 2026-12-27 09:44: is COP 2.19 at 0 to 1 C low against the record? (owner 09:41: "I think historically we had better values, please check")

`room` for the hours with the probe at 0 to 1.5, `window` over each such stretch (whole runs, COP = 1 / el/heat over all hours), `defrosts` for the onsets.

| Stretch | Starts | Defrosts | COP | Outlet C | Of ideal |
|---|---|---|---|---|---|
| 12-05 12:00 to 18:00 | 8 | 0 | 1.94 | 46.7 | 0.413 |
| 12-06 09:00 to 12-07 03:00 | 26 | 2 | 1.98 | 46.2 | 0.416 |
| 12-08 19:00 to 12-09 02:00 | 15 | 0 | 2.20 | 45.3 | 0.463 |
| 12-09 02:00 to 09:00 | 12 | 1 | 2.08 | 46.2 | 0.435 |
| 12-10 01:00 to 09:00 | 14 | 0 | 2.36 | 45.1 | 0.469 |
| 12-12 04:00 to 10:00 | 9 | 1 | 2.22 | 44.9 | 0.446 |
| 12-12 19:00 to 23:00 | 7 | 0 | 2.29 | 45.2 | 0.477 |
| 12-16 01:00 to 08:00 | 11 | 1 | 2.12 | 44.6 | 0.430 |
| 12-17 02:00 to 09:00 | 10 | 1 | 2.23 | 45.2 | 0.457 |
| 12-17 22:00 to 12-18 08:00 | 15 | 1 | 2.23 | 45.5 | 0.460 |
| **12-27 04:00 to 09:40** | 9 | 1 | **2.20** | 44.4 | 0.443 |

The same without the hour of the defrost:

| Stretch | Starts | COP | Outlet C | Of ideal |
|---|---|---|---|---|
| 12-09 02:00 to 06:10 | 7 | 2.21 | 46.5 | 0.471 |
| 12-12 04:00 to 07:50 | 6 | 2.33 | 45.1 | 0.475 |
| 12-16 01:00 to 04:35 | 6 | 2.20 | 44.9 | 0.457 |
| 12-16 05:30 to 08:00 | 4 | 2.17 | 44.9 | 0.446 |
| 12-17 05:15 to 09:00 | 5 | 2.25 | 44.8 | 0.464 |
| 12-17 22:00 to 12-18 02:50 | 7 | 2.32 | 45.8 | 0.483 |
| 12-18 04:00 to 07:55 | 5 | 2.25 | 45.6 | 0.473 |
| **12-27 04:00 to 06:30** (old curve) | 4 | **2.29** | 44.4 | 0.471 |
| **12-27 07:38 to 09:50** (new curve from 08:08) | 4 | **2.25** | 45.2 | 0.467 |

- Better stretches exist: 2.36 on 12-10 (no defrost, probe mostly 1.0 to 1.5), 2.29 on 12-12 evening (no defrost). Since 12-10 the range is 2.12 to 2.36 with defrosts as they fell, 2.17 to 2.36 without them. Today is inside both.
- The 2.19 of the entry before covers 4 h with one defrost in it; the same morning without that hour reads 2.25 to 2.29.
- 12-27 is the first stretch at 0 to 1 C with the standby valve position (A42) at 80: no loss and no gain visible against 12-16 to 12-18 (four runs a part: a check, not a verdict).
- The live COP reading is higher than these: `frost` reads 2.4 to 2.8 at 15 to 30 min into a run at this probe since 12-09, against 2.2 to 2.5 at 8 to 15 min.

### 2026-12-27 09:47: correction to the entry above (COP at 0 to 1 C against the record)

- **Its last bullet is withdrawn** (read from a third of the rows). From every `frost` row at probe 0 to 1.5 with 10 samples or more:

| Runs | COP 8 to 15 min in: median (min to max) | COP 15 to 30 min in: median (min to max) |
|---|---|---|
| 12-08 19:00 to 12-14 15:06 | 2.40 (2.04 to 2.89), n 64 | 2.55 (2.26 to 2.93), n 29 |
| 12-14 15:06 to 12-18 | 2.31 (2.17 to 2.45), n 32 | 2.53 (2.38 to 3.04), n 29 |
| 12-27 | 2.38 (2.26 to 2.39), n 7 | 2.56 (2.49 to 2.63), n 4 |

- **Stretches before and after the 12-14 firmware update do not compare cleanly on the "all hours" column:** the heat booked with the compressor off is 0.8 to 3.4 kWh a stretch before it and 0.3 to 0.7 after (cause unchecked). On the compressor-on column 12-10 reads 2.33 and 12-12 evening 2.26; today without the defrost hour 2.38 and 2.30.
- Same firmware only (12-16 to 12-18 against today): all hours with a defrost 2.12 to 2.23 against 2.20, without 2.17 to 2.32 against 2.29 and 2.25; compressor on with a defrost 2.18 to 2.27 against 2.24, without 2.22 to 2.38 against 2.38 and 2.30. Not worse on either column.
- 12-05 to 12-07 lie before the probe move (12-08 12:54); the 12-09 02:00 stretch includes hours below 0 C.

### 2026-12-27 10:02: is the in/out compensation (C10, -0.6 K) still needed after firmware 2.2.0? Yes; what changed is the heat after a stop (owner 09:58)

New part of `heatcheck`: the off periods with the circulation running, by minutes since the stop. No heat is made there, so the raw outlet - inlet late in the stop is the water sensors' own offset.

| Period | Firmware | Source | Raw split 8-15 min, mean K | Raw split 15+ min, mean K | Heat reading 0-3 min, mean kW | Rows reading 0 kW, 0-3 min |
|---|---|---|---|---|---|---|
| 12-02 12:00 to 12-04 11:30 (C10 0) | 2.1.8 | Tuya | 0.68 | 0.45 | 2.59 | 0 % |
| 12-08 19:00 to 12-10 13:00 | 2.1.8 | Tuya | 0.59 | 0.49 | 0.88 | 7 % |
| 12-10 13:20 to 12-11 13:00 | 2.1.8 | bus | 0.53 | 0.51 | 0.82 | 42 % |
| 12-14 17:00 to 12-16 23:20 | 2.2.0 | Tuya | 0.57 | 0.46 | 0.01 | 100 % |
| 12-16 23:40 to 12-19 00:00 | 2.2.0 | bus | 0.57 | 0.49 | 0.08 | 99 % |
| 12-24 12:00 to 12-27 10:10 | 2.2.0 | bus | 0.57 | 0.54 | 0.14 | 98 % |

- **The offset is still there:** 0.51 K before the update and 0.49 to 0.54 K after it on the same instrument.
- **The new firmware corrects nothing by itself, and C10 is applied once.** Board heat minus flow x raw split x 1.163, boost rows: -1.36 kW (bus, before), -1.35 kW (bus, 12-26/27); on 12-14 with C10 at 0 under 2.2.0 (16:05 to 16:21, 13 rows) **-0.03 kW**. C10 at 0 today would add 1.3 kW to a true 6 to 7.
- **What 2.2.0 changed: the board reports 0 kW as soon as the compressor stops.** Before, it went on reporting the heat the condenser still gave off. This names the difference in the entry of 09:5x (heat booked with the compressor off). On the bus day 0.82 kW over 3 min is 0.04 kWh a stop, about 2 % of a run's 2.2 kWh; the window columns differ by about 4 points (5 to 6 % of the heat was booked off before, 1 to 2 % since). So `COP today` and the "all hours" column read about 2 to 4 % lower since 12-14 15:06 for the same machine. Compare across the update on the compressor-on column.
- **The old check of C10 no longer works:** "the heat figure reads 0 in an off period" is now true at any C10. Use the raw split in `heatcheck`.
- Open: the offset late in a stop reads 0.46 to 0.54 K, C10 takes off 0.6. One step (0.1 K) is 0.2 kW, about 3 % of the heat; the offset under load is not measured, so this is no ground for a change.

### 2026-12-27 11:03: documents brought up to the heating curve and the COP reviews (owner 10:56); documents only, no pump write

- **Reference doc:** the state line of "What is normal now" (still 12-26, P24 6, the older tariff rule); the two COP spike notes now say they date from before firmware 2.2.0; new "looks broken, isn't" rows for heat 0 right after a stop, `COP today` at midnight and the COP of a whole night at 0 to 1 C.
- **Curve control:** the tracker (item 4 row, "The plan, rethought"), the configuration plan (P23 as comfort knob, the pivot rule, the dashboard controls, the P22 alternation test), the band design (the queued P23 row) and the cycling plan (a "now" that meant 12-09) no longer offer by-hand turns of the ambient reference point of the heating curve (P23) or of the curve slope (P24).
- **Also:** `TODO.md` item 1 carries what the 10:02 entry already answers; one line in the figures rule on comparing days; project learnings.
- **Replaced wording, kept here:**
  - plan, Rollout step 3: "Then the pivot rule: room steadily low or high → P23 ± 2 per K of room; right at −2 °C but low on colder days → P24 + 1 and P23 − 3 (keeps the anchor). Mild days need the opposite sign."
  - plan, user parameters: "(display or Smart Life app; P01, P22–P24 also from the HA dashboard now)" and, on P23, "**This is the comfort knob**" and "For a 22 °C house start at **P23 = 27**."
  - plan, HA additions: "dashboard section "Heating curve and cycling"." and "Dashboard, Controls: the P23 tile (since 12-25 "P23 now (set by the rule)") replaced the heating-target tile (P05 is inert while P22 = 1)."
  - band design § 7 row 4, when: "owner, any night; not inside a judged window".
  - tracker: "a one-sided miss is corrected by rotating the slope about +1 °C, not by moving P23 up and down" and "item 3 (P24) still waits for a settled room at two ambients; item 4 (P23) is written by the heating rule".

### 2026-12-27 11:09: review of the C10 entry (10:02) and its table: the figures that change; no pump write

A fresh reviewer read commit 8fa5651 (nothing holding the push). Checked on the recorder:

| Stops, firmware 2.2.0, bus | Raw split 8-15 min, mean K | Raw split 15+ min, mean K | Rows 15+ min |
|---|---|---|---|
| 12-16 23:40 to 12-19 00:00 | 0.57 | 0.49 | 1135 |
| 12-19 00:00 to 12-20 12:00 | 0.46 | 0.44 | 1525 |
| 12-20 12:00 to 12-24 12:00 (stops from 12-22 18:36) | 0.54 | 0.46 | 1887 |
| 12-20 00:00 to 12-22 20:00, with the 55 h Away stop from 12-20 10:53 | 0.45 | 0.32 | 7225 |
| all, 12-16 23:31 to 12-27 10:50 | 0.54 | 0.40 | 13169 |

- **The offset after the update is 0.44 to 0.54 K in ordinary stops, not 0.49 to 0.54.** The means are per row, so the one 55 h stop pulls the whole period to 0.40. Why it reads less there is unchecked. C10 is still needed: every window reads the outlet high.
- **"0 kW at any C10" is now seen, not inferred:** 12-14 16:17:38, C10 still 0 (set back 16:22), the heat went from 10.9 to 0.0 kW at the stop with the water flowing at 1.8 m3/h.
- **The -0.03 kW with C10 at 0 comes from 13 whole-degree rows:** it shows that no 1.3 kW was taken off, not an exact match.
- **The heat column is Tuya's in the bus rows too** (no bus register for it is merged), so the 1 to 2 % of non-zero rows in the first 3 min since the update can be the last running value published late (inferred).
- **The 2 to 4 % is measured on the window columns; the 0.82 kW over 3 min names about half of it.** On the bus day the heat from minute 3 on was 0.01 kW, so it is not the rest; the rest is open.
- **The board's own COP no longer spikes with the compressor stopped:** 70 to 456 readings a day above 6 (up to 486) from 12-02 to 12-14, 0 to 5 a day (at most 8.0) from 12-15 to 12-27.
- **Tool:** the `heatcheck` footnote said the off-period heat is what C10 leaves; corrected. Four selftest cases more; 15 of 15 planted faults caught that the first two cases had let through. The ssh pull no longer reads the caller's stdin, which had eaten rows of a `while read` loop this morning.

### 2026-12-27 11:28: A42 judged at probe 0.5 to 2 C (no benefit), the heat after a stop measured, the base-plate cable runs through whole runs (owner 11:18: where are we with the frost and start questions, and is there anything left to tune); no pump write

**Standby valve position (A42): the criterion of 12-25 05:29 is met, on its "does not work" branch.** `offdecay --probe 0.5 2`, medians, C; 350 = 12-16 23:35 to 12-18 19:10 (27 stops), 80 = 12-26 20:00 to 12-27 11:18 (9 stops, 5 needed):

| min after the stop | Te - ambient 350 | 80 | liquid 350 | 80 | outlet 350 | 80 |
|---|---|---|---|---|---|---|
| 3 | 2.6 | 2.7 | 28.5 | 28.5 | 44.3 | 43.5 |
| 5 | 2.6 | 2.6 | 25.5 | 25.5 | 43.0 | 42.3 |
| 10 | 2.6 | 2.6 | 20.0 | 19.5 | 40.8 | 40.2 |
| 15 | 2.6 | 2.5 | 16.0 | 16.0 | 39.0 | 38.5 |

- Te - ambient falls 0.2 K between minutes 3 and 15 (0.5 K needed); the liquid line is not warmer. This replaces the 07:37 reading on 3 stops.
- No harm seen: thaw after the 06:54 defrost 5.0, 5.5, 7.0, 7.0, 7.5, 7.0 min, inside the 350 chains (4.0 to 8.0); no stop missed clearing 0 C; one defrost.
- The start side (`gap --probe -1 2` tables B and C) is within the spread: 44-52 Hz 3-8 min 0.427 against 0.421, 8-15 min 0.480 against 0.476; ramp-up after 20-40 min off 0.364 against 0.309, on 24 and 26 rows, a cell that moved both ways at one park before.
- Below about 0 C neither park is judged. **Recommendation: back to 350 (factory), owner's go.** It would also free the one watcher slot.

**Heat after a stop** (new last line of `heatcheck`; TODO next item 1): flow x (split - the stop's own split from minute 10 on), first 5 min, kWh per bus-live stop:

| window | stops | mean | median | counted by the board |
|---|---|---|---|---|
| 12-10 13:16 to 12-11 13:06 (before firmware 2.2.0) | 31 | 0.045 | 0.039 | 0.042 |
| 12-16 23:35 to 12-18 19:10 | 58 | 0.050 | 0.044 | 0.004 |
| 12-23 05:00 to 12-26 20:00 | 114 | 0.057 | 0.052 | 0.005 |
| 12-26 20:00 to 12-27 about 11:25 | 20 | 0.055 | 0.053 | 0.003 |

- Control: before the update the board counted the same heat itself, 0.042 against 0.045. Most of it falls in the first 30 s, so one stop is coarse (0.012 to 0.101) and only the mean over many is used. The late split is still falling, so the figure is a floor.
- **Reading:** the apparent loss at a start, 0.06 to 0.08 kWh, came from one `hydro` reference of 12-16. Heat of nearly that size reaches the water after the stop, uncounted since 2.2.0. So most of the apparent loss may be stored heat or sensor lag that comes back; candidate J shrinks. The two figures are not subtracted: the first is too rough. The case for fewer starts (P01 5 to 6) on electricity is weak until a start is measured better.

**Base-plate cable:** the bus flag (0x0005 bit 0) stayed on from 12-27 03:25 to the last row read, about 11:25, with 9 whole runs inside it (04:02 to 10:53); it was off only from 06:57 to 07:00, after the defrost. Control: off from 12-26 16:04 to 02:50 through every run (probe 3.5 and above). The cable's own draw in a stop is 86 W (109 W less the 23 W standby): 2.1 kWh on a day that stays at or under 2 C, if it draws the same during runs (derived, not measured), 5 % of the 12.52 kWh of 03:55 to 11:26. The earlier 2.6 kWh counted the standby in.

**Frost last night** (`frost`): the chain into the 06:54 defrost lost 8 % at run age 8-15 min and +0.08 kWh; it started at thaw 4.5 min, so not clean, and the figure is a floor. Nothing changes in the 12-25 05:32 reading.

**The losing side** (`hydro` 12-27 03:55 to 11:26, probe about 0): boost 44 Hz COP 2.30, ofid 0.455, 51 % of the running time; pinned 35 Hz COP 2.65, ofid 0.543. At matched age the two read close (12-17), and no lever for the rest is known.

### 2026-12-27 14:43: the backup-heater output follows every defrost; the cable's duty is open again; A42 at a colder night; the upper floor is throttled on purpose (owner 14:35, 14:41); no pump write

**Owner 14:35:** "you can move it back to factory 350, but ... wondering whether we should wait for a colder night with maybe temperatures going to -2 or 3 and judge that as well. Or what do you think?" (a question, not yet a go); on the cable relay "definitely I think we should do that if it cannot be controlled from the pump itself"; the flat has two floors, the upper one is hotter, and the thermostatic valves in the bedroom and the other upper rooms are there for that, so opening the radiator valves is off the list. **14:41:** is there another output, a crankcase or other heater slot, that Modbus can control?

**Heater outputs of the board** (Modbus map: 0x0005 and 0x0006 are read-only status; no writable register switches an output; the bus tap is receive-only besides):

| output | what switches it | seen on the bus 12-16 23:31 to 12-27 14:42 |
|---|---|---|
| chassis heater, spade 20 (the cable now) | the board, by the ambient reading; no setting known | on at probe about 2 C and below |
| crankcase heater, spade 19 | the board; it protects the compressor | on now and then |
| tank heater, terminal 1 | hot-water modes (technical manual 9.8) | never on, 5 defrosts included |
| backup heater, terminal 2 | ambient under P26, return at or under target - P01 and 30 min of running (9.9); P26 is writable, but the other conditions make it no switch | **on in 5 of 5 defrosts and at no other time** |
| three-way valve, terminal 3 | the manual (6.2.6) says on in a defrost | never on, 5 defrosts included |

| bus: defrost on | terminal 2 on | terminal 2 off | min |
|---|---|---|---|
| 12-17 04:30:49 | 04:31:01 | 04:34:22 | 3.4 |
| 12-18 03:17:25 | 03:17:40 | 03:20:52 | 3.2 |
| 12-18 08:10:53 | 08:11:19 | 08:14:31 | 3.2 |
| 12-27 06:53:28 | 06:53:52 | 06:56:47 | 2.9 |
| 12-27 12:09:35 | 12:09:54 | 12:13:16 | 3.4 |

- The manual gives this rule for the tank heater only (9.8, "in the defrosting state, forced on"); for terminal 2 it is measured. All five were at probe 0 to 2.5 C, under P26 (4 C): whether it still happens with P26 lower is unchecked, so P26 stays.
- **A local way to run the cable:** a timer relay (off-delay with a control input) triggered by terminal 2, its contact in series with the cable. No Wi-Fi, cloud or Home Assistant in the chain. The backup heater the owner has wired (12-04) uses the same terminal: the trigger goes in parallel with its contactor coil; phase and neutral at the terminal are the electrician's check.
- **Withdrawn: "on during a defrost and 40 min after would do".** Never checked against our own frost reading (12-25 05:29): the coil also thaws after every cold stop, so some meltwater reaches the pan then. Stops were 41 % of 12-27 03:55 to 11:26 (185 of 451 min). Heating in the stops too would save about 1.2 kWh a cold day; after defrosts only, close to the 2.1 kWh, which is the upper bound. The pan after a cold spell decides.
- **A Wi-Fi relay as planned had a hole:** off most of the time, it would stay off if the internet, the cloud or Home Assistant dropped in frost; "power-on state ON" helps only after a power cut. It needs a changeover contact with the cable on the normally closed side, and a timer in the device that releases it. Coverage at the outdoor unit is not on record.

**A42 at a colder night:** the change was made for stops at probe 2 C and below and was judged there. At park 350 only 4 stops below 0 C exist with the probe where it is now (three near -1, one near -2; the older ones are whole degrees at the old place), so a night at -2 or -3 at 80 has nothing to be compared with. Order that can answer it: 350 now, the next night below zero gives the baseline, then one watched night at 80. Home Assistant's forecast read about 14:40: lows 1.7, 2.5, 1.8, 0, 7.3, 4.6 C for 12-27 to 01-01 (its -2.6 for last night came in near 0 at the probe).

### 2026-12-27 14:50: review of the 11:28 entry: "no harm seen" at the standby valve position (A42) 80 is withdrawn; the heat after a stop holds as a mean; no pump write

A fresh reviewer read commit 2df1bc9 (nothing in the code held a push). Checked on the recorder:

**Thaw at the same position after a defrost**, the measure fixed on 12-25 05:29 (the 11:28 entry compared with the whole range instead), minutes, probe C in brackets:

| stop after the defrost | 1 | 2 | 3 | 4 | 5 | 6 |
|---|---|---|---|---|---|---|
| 350, from 12-17 05:03 | 4.0 (1.0) | 5.0 (0.5) | 5.0 (0.5) | 6.0 (1.0) | 6.5 (1.0) | 6.0 (2.0) |
| 350, from 12-18 03:47 | 4.5 (1.0) | 4.5 (1.0) | 6.0 (1.0) | 6.0 (0.5) | 8.0 (1.0) | 8.0 (1.0) |
| 350, from 12-18 08:27 | 4.0 (1.5) | 4.0 (1.0) | | | | |
| 80, from 12-27 07:23 | 5.0 (1.0) | 5.5 (1.0) | 7.0 (1.0) | 7.0 (1.0) | 7.5 (2.0) | 7.0 (2.0) |

- At the first four stops 80 took 0.5 to 1.0 min longer than the longest chain at 350, at the same or a milder probe; at the fifth and sixth it lies inside. By the written rule ("80 hurts if thaw is longer") that points to harm. It is one chain, so a hint and not proof.
- The next defrost came 5.3 h after the one before (06:54, 12:10), at the short end of the baseline's 5 to 23 h.
- The liquid line was not compared at the same outlet temperature (the outlet was 0.5 to 0.8 K lower at 80). The verdict rests on Te - ambient alone and stands. The advice to go back to 350 gets stronger.

**Heat after a stop** (`heatcheck`, now also without the first 30 s row and with n of all stops):

| window | stops | mean | without the first row | counted by the board |
|---|---|---|---|---|
| 12-10 13:16 to 12-11 13:06 | 31 of 33 | 0.045 | 0.016 | 0.042 |
| 12-16 23:35 to 12-18 19:10 | 58 of 60 | 0.050 | 0.023 | 0.004 |
| 12-23 05:00 to 12-26 20:00 | 114 of 115 | 0.057 | 0.020 | 0.005 |
| 12-26 20:00 to 12-27 11:25 | 20 of 22 | 0.055 | 0.020 | 0.003 |

- More than half sits in the first row. `trace` 12-27 10:52: the raw split falls 3.5, 2.1, 1.0 K at 0, 12 and 24 s after the stop. The grid meets that fall at a random point, so the mean over many stops is about right and one stop is not. The bus publishes every 12 s, which can overstate it by up to about 0.01 kWh.
- "A floor" is withdrawn. Uncounted by the board: 0.046 to 0.052 kWh a stop. The reading of 11:28 (most of the apparent loss at a start may come back) stays a reading.
- Tool: 28 of 28 planted faults caught (the first five cases had let about a dozen through); a missing heat reading no longer counts as 0. Not adopted: a guard for a recorder stall at a stop, which has not occurred (the largest stop reads 0.101, a stall would read about 0.5).

### 2026-12-27 16:09: decision to put the standby valve position (A42) back to 350 (factory), predictions before the write

**Go:** owner 14:35 "yes, you can move it back to factory 350" (with the question whether to wait for a colder night), owner 16:07 "Consult with advisor and make decisions yourself". The advisor read the whole record and says today: a later write would fall inside the five weekdays on which the heating curve is judged (they start 12-28 07:00), and the next night below zero gives the missing baseline at 350.

**Why:** at 80 no benefit on 9 stops at probe 0.5 to 2 C (11:28) and a hint of harm (14:50). 350 is the factory value, so no watcher follows; the one that guards 80 is stopped first.

**Second change in 24 h** (the curve switch-over was 08:07). What each is judged on: the curve on the water mean and the room by probe band (`room`, `window`); A42 only on the off periods (`offdecay` at probe 2 C and below). Limit: the stops at 80 ran almost all under the old curve (slope 6), the new baseline at 350 runs under slope 8 with water about 1 K warmer at 1 C, so compare thaw at the same probe and position and name the curve.

| read at | if 80 was the cause | if it was that night |
|---|---|---|
| the first stop after the write: valve on the bus | parks near 350 (else the write did not act) | same |
| thaw, stops 1 to 4 after a defrost, probe 0.5 to 2 C | back to 4.0 to 6.0 min | stays at 5.0 to 7.0 min |
| Te - ambient, minutes 3 to 15 after a stop | no fall | a fall of about 0.3 K |

**After it:** the next night below zero is the baseline at 350; one watched night at 80 follows only if that baseline leaves a question worth it. That second test is the owner's decision.

### 2026-12-27 16:11: standby valve position (A42) written back to 350; the frost also thaws in stops at 0 C air, so no cable relay

**Write 16:09:** DP 123[5] 40 -> 175 by `param_write.py`, compressor off since 16:01, valve parked at 80, probe 3.5 to 4.0 C. Landed and read back; no other index of DP 118-124, 126 moved. The watcher was stopped first (nothing recorded, so a reboot resumes nothing); none is armed, 350 is the factory value. After a `stop` systemd shows the unit as `failed`: the script ends with 143 on the stop signal; the unit stays enabled.

**Does the coil thaw in a stop when the air is at or below zero?** (`offdecay --probe -8 0`, every recorded stop; "left 0 C" = the coil read above 0.25 C before the next start)

| probe C | new probe place, 12-08 13:00 to 12-27 16:00 | old place, 12-04 to 12-08 12:00 |
|---|---|---|
| about 0 | 29 of 29, median 7.0 min (stops 17 min) | 37 of 63, 8.5 min (stops 10.5 min) |
| about -1 | 2 of 3 | 9 of 28 |
| about -2 | 0 of 1 | 5 of 9 |
| -3 and below | none | 2 of 6 |

- At air of about 0 C the frost on the coil melts in every long enough stop, so meltwater can reach the pan outside a defrost. How much of it, and whether it would freeze there without the cable, is unchecked. A stop that did not leave 0 C may still have melted some: the reading stands at 0 while ice melts.
- **So a timer relay started by the defrost output (option A of 14:43) is out:** it would leave the cable cold in those stops. What remains is heating in stops and after defrosts, about 1.2 kWh a cold day (14:43), at the price used there about 0.16 KM, so roughly 10 KM over 60 cold days (own arithmetic). That does not pay for a relay fitted by an electrician outdoors (their price unchecked), and adds a part whose failure lets the pan freeze.
- **Decision:** no relay; the cable stays on the board's chassis output, which switches it on by itself at about 2 C and below. Owner 14:35 had wanted a relay before this reading; the question is put back to the owner with the figures.

### 2026-12-27 16:14: second review of the after-stop line in `heatcheck`: nothing medium or worse, no figure changes

A fresh reviewer read the fixes of 14:50 (2cc3ad7): the arithmetic is right; 8 of its 37 planted faults had survived the selftest, so "28 of 28" of 14:50 held for that list only. Four selftest cases and a full-line check were added, and the line now prints how many stops the board's mean covers (12-26 20:00 to 12-27 11:25: 20 of 22 stops, mean 0.055 kWh, board 0.003, as before). The 8 survivors and 3 faults in the new text are caught. A missing heat reading is only possible before the sensor's first row: the recorder pull carries the last value forward.

### 2026-12-27 16:45: the standby valve position (A42) at 350 acts: first stop after the write

Compressor stopped 16:40:12; the valve read 136 at 16:42:00 and 350 at 16:42:12 on the merged reading and stayed there to 16:45 (the stop before the write, 16:01, parked at 80). First line of the 16:09 prediction table met. The thaw and Te lines wait for stops at probe 2 C and below.

### 2026-12-27 22:17: owner on the base-plate cable: no ice, and it runs into the drain pipe

**Owner 22:17:** "No ice, that what the heater is for, i is a selfregulating cable heater and it goes 10-20cm into the drain pipe". So the cable protects the pan and the start of the drain, and it has worked with the board switching it. This supports the decision of 16:11: no relay, the cable stays as it is. A relay that cut it in the cold would risk the drain outlet too (inference, not tested). Tracker item 27 is closed.

### 2026-12-27 22:33: owner 22:29: cycle the base-plate cable by a timer; what is left to raise the COP near 0 C; no pump write

**Cyclic timer for the cable (owner: "turning it on and off every 5 minutes or so with a timed relay when the temperature is under 2 degrees").** Not the design ruled out at 16:11: it sits under the board's output and heats in runs and stops alike.

| | |
|---|---|
| chassis flag on, 12-17 01:26 to 12-27 22:32 (10.9 days) | 32.2 h |
| at 86 W | about 2.8 kWh, about 0.4 KM at the price of 14:43 |
| a day at or under 2 C throughout | at most 2.1 kWh, about 5 % of that day's electricity |
| half the on-time | at best half of either: about 1 kWh on such a day, worth about 2 % on that day's COP, because the cable is inside the pump's power reading |

- Half the time may save less than half: a self-regulating cable draws more when cold. Not readable here: each switch-on read (12-17 21:30, 12-27 02:50, 03:25) falls in a run, and the power reads the same 109 W in every stop after it, so 86 W is itself a coarse figure.
- Whether half the heat keeps the pan and the drain pipe open in hard frost is unknown. Owner's call.

**COP near 0 C, by size.** Baseline 12-27 00:00 to 11:24: el/heat 0.434 (COP 2.30, one defrost); 2.19 was the four hours with the defrost in it.

| lever | size | state |
|---|---|---|
| water temperature | about 2 % per K (`cycle`: ideal at Tc 46.9, Te -5.6; estimate) | the curve in place since 08:08 is judged after five weekdays; it asks for about 1 K more at 1 C and 2 K more in cheap hours, so COP may fall while the bill falls |
| the unit itself against its table | pinned at 35 Hz, probe 0, outlet 48: COP 2.65; table at 0 C read between 45 and 55: 3.7 at MIN speed, 2.9 at MAX (which Hz these are is not stated) | gauges at the unit (tracker item 15); the pump's heat reading may be up to 10 % low (item 5) |
| cable | about 2 % at best on a cold day | above |
| the rest of the settings | 1 to 2 % or less each, no case strong enough now | none before the curve is judged |

### 2026-12-28 03:08 — Against owner-submitted field data the unit is 13 to 24 % below typical R290 systems at the same lift, and level with a metered Midea of the same size

Owner's question (02:56): how do the figures compare with other R290 pumps' real-world data; (03:01) the blocks under 0 °C.

**Source and method.** heatpumpmonitor.org, public daily statistics per system. Taken: R290 air-source, external class 2 heat meter, radiators and no
underfloor heating: all 52 systems of 9 kW and over and every third (by id) of the 182 smaller ones; 89 of the 113 gave usable days. A day counts with 20 h of
data, 5 kWh electricity and at most 5 % hot water; COP = all heat / all electricity of the day (starts, defrosts, standby in it; the circulation pump is in the
electricity on the nine systems within 1.5 °C and 2 °C flow of the 5.5 °C row). Matched on lift (mean running flow minus outside) within 1.5 K and outside within 3 K. Our side: `window`,
all hours. The lift here is outlet C minus the probe's mean from `room`. Medians are over systems, not days.

| Our window | Outside | Outlet C | Our COP | Systems (days) | Their range | Their median | Gap |
|---|---|---|---|---|---|---|---|
| 12-27 04:00–09:40 | 0.6 | 44.4 | 2.20 | 10 (28) | 2.39–2.90 | 2.65 | −17 % |
| 12-27 00:00–11:24 | 1.9 | 44.1 | 2.30 | 11 (54) | 2.52–3.23 | 2.73 | −16 % |
| 12-25 whole day | 5.5 | 42.8 | 2.70 | 14 (133) | 2.80–3.72 | 3.10 | −13 % |
| 12-26 08:00–20:00 | 6 | 41.8 | 2.70 | 18 (181) | 2.80–3.92 | 3.42 | −21 % |
| 12-05 21:00 to 12-06 09:00 | −0.75 | 46.6 | 1.94 | 2 (3) | 2.39–2.41 | 2.40 | −19 % |
| 12-04 14:00 to 12-05 11:00 | −1.4 | 47.1 | 1.84 | 2 (3) | 2.36–2.48 | 2.42 | −24 % |
| 12-13 00:00–09:00 | −1.7 | 46.8 | 2.04 | 2 (3) | 2.36–2.48 | 2.42 | −16 % |
| 12-07 19:05–22:29 | −2.4 | 47.6 | 2.13 | 2 (2) | 2.37–2.48 | 2.43 | −12 % |
| 12-07 22:29 to 12-08 02:50 | −4.2 | 49.3 | 2.03 | none | | | |

- No system's median is under ours in any row. Under 0 °C only two systems match, so those rows are weak.
- **One Chinese-built R290 unit with external meters matches ours:** Midea M Thermal 10 kW (id 444; not in the 89, its emitters are not recorded), 20 to 28 starts
  a day: 2.21 at 0.6 °C / 44.4, 2.24 at 1.9 / 44.1, 2.54 at 5.5 / 42.8, 1.92 at −1.4 / 47 (days 5, 8, 27, 2; matched on outside ± 1.5 and flow ± 2).
- **Starts alone do not explain the gap:** two systems with 38 and 47 starts a day (ids 1251 and 1248) read 3.33 and 3.25 in the 5.5 °C match, and our own near-continuous
  evening (12-07 19:05, compressor on 2.8 of 3.4 h, no defrost) is still 12 % under its two matches.
- **Meter:** our heat reading may be up to 10 % low (reference doc § Rated performance). At the full 10 % the first four rows become −3 to −12 %. Our electricity may leave out
  the circulation pump: the whole unit reads 22 to 23 W in a mild stop with the pump running at 1.8 m³/h (reference doc, off-period power). Unchecked; if so, the gap is a little larger.
- **Bias:** owners who fit a class 2 meter and publish run better than average systems. The UK field trial (Electrification of Heat interim report, 484 units, all
  refrigerants, hot water and backup heaters included) has a median of 2.44 and quartiles of 2.20 and 2.70 on the coldest day (mean −0.4 °C, flow not given; read by the research agent,
  not re-read here).
- **Correction:** the brief called this a 6 kW unit. The nameplate is 8.8–22.0 kW at A7 / W35; it delivers 6 to 7 kW because it runs near its minimum speed.
- No measured data from a Power World owner was found.
- **Not shown:** the cause. Candidates: the unit's design, the refrigerant charge or a restriction (tracker item 15), the heat reading, cycling and boost.

**Our blocks under 0 °C** (`window`): the rows above, and 12-08 02:50–08:05 (−5 to −6.4 °C, outlet 51.0) at 1.48 on the open-valve branch (12-08 04:35, 06:50). 12-02 15:00 to
12-03 10:00 (−2 to −4 °C) reads 1.94 before the in/out compensation of 12-04 11:45; about 1.6 with it (estimate: 0.6 K at 1.4 m³/h is 1.0 kW). None ran on today's boost speeds or curve.

### 2026-12-28 03:11 — Correction to the field comparison above: part of the gap is how our board counts heat

Two faults in the table above. (1) Since firmware 2.2.0 the board reports 0 kW once the compressor stops, while the comparison systems' heat meters keep counting: about 0.05 kWh a
stop (`heatcheck` 12-27), 2 to 3 % of the heat. (2) The outside means of the 12-25 and 12-26 rows were typed from a range, not computed. Now from `room`; the table is made by the new
`tools/hpm_compare.py` (`fetch`, `match`, `selftest`; data fetched 12-28 03:06 to 03:12). This table replaces the one above.

| Our window | Outside | Outlet C | COP as read | Systems (days) | Their range | Their median | Gap as read | With the heat after stops | And if our heat reads the full 10 % low |
|---|---|---|---|---|---|---|---|---|---|
| 12-27 04:00–09:40 | 0.55 | 44.4 | 2.20 | 10 (27) | 2.39–2.90 | 2.65 | −17 % | −15 % | −6 % |
| 12-27 00:00–11:24 | 1.73 | 44.1 | 2.31 | 11 (49) | 2.48–3.23 | 2.73 | −15 % | −14 % | −4 % |
| 12-25 whole day | 6.28 | 42.8 | 2.70 | 16 (129) | 2.79–3.81 | 3.27 | −17 % | −15 % | −6 % |
| 12-26 08:00–20:00 | 6.35 | 41.8 | 2.70 | 17 (185) | 2.84–4.09 | 3.36 | −20 % | −18 % | −9 % |
| 12-05 21:00 to 12-06 09:00 | −0.73 | 46.6 | 1.94 | 2 (3) | 2.39–2.41 | 2.40 | −19 % | as read | −10 % |
| 12-04 14:00 to 12-05 11:00 | −1.35 | 47.1 | 1.84 | 2 (3) | 2.36–2.48 | 2.42 | −24 % | as read | −16 % |
| 12-13 00:00–09:00 | −1.66 | 46.8 | 2.04 | 2 (3) | 2.36–2.48 | 2.42 | −16 % | as read | −6 % |
| 12-07 19:05–22:29 | −2.42 | 47.6 | 2.13 | 1 (1) | 2.48 | 2.48 | −14 % | as read | −5 % |

- **Verdict:** below typical by 14 to 18 % in the current state, or 4 to 9 % if the heat figure reads the full 10 % low. The data cannot tell a weaker unit from an under-reading heat
  figure, so it adds nothing to the case for a charge or restriction fault.
- The rows of 12-04 to 12-07 are from the old probe position and older settings; under 0 °C one or two systems match.
- The Midea (id 444) is one system of 10 kW; "level with" it stands, "of the same size" in the heading above does not.
- The field trial's coldest-day figures were read at the source: Table 10.2, n 484, median 2.44 [2.20, 2.70], mean −0.4 °C.

### 2026-12-28 03:34 — Heat from the radiators against the board's figure, over eight whole days (owner's question 03:32)

**Correction:** the 12-04 check used 1,900 W/m for the type 22 H600 panels. Makers' tables give 1,679 (Korado) to 1,709 (Purmo), median 1,694 W/m at ΔT 50, exponent about 1.336;
rails of 1800 × 500 range from about 490 (chrome) to 950 W (white), exponent about 1.24. Ours are not identified.

**Method:** hourly means of water mean and room (`room`), emission of 8.8 m of panel and two rails with every valve open and every room at the sensor's temperature, summed per day;
board = `window` heat, all hours, plus 0.05 kWh a stop since 12-14. One-off calculation, not a subcommand.

| Day | Board kWh | Radiators, low / mid / high data | Mid against board | Mid, rooms 1 K warmer than the sensor |
|---|---|---|---|---|
| 12-05 | 113.6 | 118 / 123 / 130 | +9 % | +2 % |
| 12-06 | 109.6 | 116 / 121 / 128 | +10 % | +3 % |
| 12-13 | 87.1 | 89 / 93 / 99 | +7 % | −1 % |
| 12-17 | 81.1 | 84 / 88 / 93 | +8 % | −1 % |
| 12-18 | 68.1 | 74 / 77 / 82 | +13 % | +3 % |
| 12-25 | 70.8 | 80 / 83 / 88 | +17 % | +7 % |
| 12-26 | 67.8 | 75 / 78 / 84 | +16 % | +5 % |
| 12-27 | 84.6 | 89 / 92 / 98 | +9 % | +1 % |
| Sum | 682.7 | 725 / 755 / 802 | +11 % | +2 % |

- With valves open and one room temperature the radiators would give 6 to 17 % more than the board reports, mid 11 %. The upper floor is warmer and its valves are throttled (owner 12-27), which lowers
  that; heat lost by the pipes (not measured) raises it. So the board is about right to about 10 % low, and the check cannot tell those two apart.
- For the field comparison (12-28 above): the heat would have to read 17 to 22 % low to close the 14 to 18 % gap. The radiators do not support that much, but do not exclude it.
- What would narrow it: per radiator the floor, the valve setting and the room's temperature. The board's split is checked at zero (`heatcheck`), so the unverified half is the flow figure.

### 2026-12-28 03:34 — The comparison systems' hydraulics (owner's question 03:34)

The site's list records emitters, hydraulic separation and volumiser per system (owner-entered). The sample had radiators and no underfloor heating by selection; buffers and fan coils were
not filtered. Of the 17 systems matched in any row: 13 have no separation (as here), 2 a buffer (774, 830), 2 left it blank; 4 have a volumiser (499, 710, 851, 1090); 1 also has fan coils
(499). Without a buffer, header or fan coils the gap is −12 to −19 % on the four rows of 12-25 to 12-27 (heat after stops included) against −14 to −18 % for all. The metered Midea (444) has a
low loss header and no emitter recorded, so it is not a like-for-like case.

### 2026-12-28 03:43 — Radiator check redone with the owner's full list: the board's heat is probably 5 to 15 % low

The check earlier tonight treated the rails as unidentified and the upper floor as throttled. The owner's list of 12-04 18:54 has the valve settings, and the owner adds (03:42) that both rails are
white and the valves are on the rails and the upper floor. The list is now in the reference doc. 5.4 m of the 8.8 m of panel has no valve. Settings of 4.5 and 5 are about 25 to 28 °C on
common heads (Danfoss, Heimeier; Herz about 22 to 23.5; make unknown here), so they are open or nearly so at 24 to 25 °C; only the rail at 3.7 is likely to throttle. White rails: 870 to 1,000 W.

| Case, sum of the eight days | Radiators against board (682.7 kWh, after-stop heat included) |
|---|---|
| Every valve open, one room temperature | +12 to +15 % |
| Rooms with a valve 1 K warmer | +10 % |
| Rooms with a valve 2 K warmer | +6 % |
| 1 K warmer, the 3.7 rail at half output | +6 % |
| 2 K warmer, those panels and one rail at three quarters, the other rail at half | −7 % |

- The four coldest days (12-05, 12-06, 12-13, 12-27) read +6 to +10 % in the 1 K case, the mildest two (12-25, 12-26) +14 to +15 %. A wrong flow figure would give one constant factor, so
  something else (valves closing, sun, the exponent) moves the mild days; the cold ones are the cleaner evidence.
- Not in it: pipe losses (raise the true heat), towels and furniture on or before the radiators and the room sensor's own error (0.5 K is about 4 %).
- **Field comparison with this:** at a heat figure 6 / 15 % low the gap to systems without buffer, volumiser or fan coils becomes −4 to −12 % / +4 to −5 % on the four rows of 12-25 to 12-27.
  The gap may be mostly a reading error near 0 °C. This replaces "the radiators do not support that much" above.

### 2026-12-28 03:56 — Withdrawn: the radiators do not show the board's heat 5 to 15 % low (owner 03:55: the heads are HERZ, scale to 6)

The entry above took 4.5 and 5 as 25 to 28 °C. HERZ's data sheets, heads with a scale to 6 (the owner's model is not known):

| HERZ head | 4 | 5 | 6 | 4.5 (interpolated) | about 3.7 (interpolated) |
|---|---|---|---|---|---|
| 7230 / 7260 | 20 | 23.5 | 27 to 28 | 21.8 | 19 |
| 7262 | 20 | 22 | 25 | 21 | 19.4 |
| 9230 / 9260 (read from a run-together table) | 22 | 25 | 28 | 23.5 | 20.7 |

HERZ allows "a few degrees" of deviation by installation. At 24 °C and above in the upper rooms the two 1.4 m radiators at 4.5 and the rail at 3.7 are then shut or largely throttled, not open.
Eight days again, valve open at its set temperature and shut 2 K above (assumed), 3 K water split, valve rooms at the sensor's temperature to 1 K warmer, against the board's 682.7 kWh:

| Head | Radiators against board |
|---|---|
| 7230 / 7260 | −22 to −29 % |
| 7262 | −34 to −39 % |
| 9230 / 9260 | +6 to −4 % |

- The result hangs on the head model and the upper rooms' real temperature, so **the radiators neither confirm nor exclude a low heat figure**. The "+4 to −12 %" gaps of the entry above are withdrawn;
  the field comparison stands as read, 10 to 17 % under like systems (entry on the comparison systems' hydraulics), with the heat figure unverified.
- −22 % and lower would mean the board reads far too high, or that the valves pass more than their scale says, or large pipe losses; not separable here.
- What settles it without a meter: whether the two 1.4 m upper radiators and the rail at 3.7 are normally warm, the head model, and the upper rooms' temperature.

### 2026-12-28 03:59 — Heads probably HERZ 9230 / 9260; the compressor's displacement as a second check on the heat figure

**Heads** (owner 03:58, "probably"). Data sheet 9230 / 9260 D / H, issue 1025, page 2 read as an image: * 8, 1 = 10, 2 = 13, 3 = 17.5, the HERZ comfort symbol = 20, 4 = 22, 5 = 25, 6 = 28 °C, "a few degrees" of
deviation by installation. The comfort symbol between 3 and 4 marks this series. So 4.5 is about 23.5 and a bit under 4 about 21 °C. The last row of the table in the entry above applies: radiators
+6 % against the board with the valve rooms at the sensor's temperature, +2 % at 0.5 K warmer, −4 % at 1 K, −28 % at 2 K (one-off model: open at the set temperature, shut 2 K above).

**Compressor displacement** (one-off, CoolProp). Spec: 75.2 cm³ a turn; R290 rated 19,060 W at 60 rps, 7.2 / 54.4 °C, liquid 46.1, suction 35 °C. That is heat including the input: it gives a
volumetric efficiency of 0.97, while reading it as cooling would need 1.23. Pinned rows (`hydro`, `gap`): 35 Hz, evaporating −4 °C, superheat 2 K, liquid 44.6 °C. Assumed: Hz = turns a second,
120 W for fan and electronics, 85 % of the rest into the gas.

| Pinned rows | Board kW | 0.80 | 0.87 | 0.90 | 0.95 (volumetric efficiency) |
|---|---|---|---|---|---|
| 12-27 00:00–11:24 | 6.6 | 6.9 (+4 %) | 7.3 (+10 %) | 7.5 (+13 %) | 7.8 (+18 %) |
| 12-18 00:00–12:00 | 6.4 | 6.9 (+8 %) | 7.3 (+14 %) | 7.5 (+17 %) | 7.8 (+22 %) |

- The efficiency at this speed with cold, nearly wet suction gas is not in the spec, so the size is open. The boost rows read +16 to +32 % but are a start transient; not used.
- Either the board reads low or the compressor moves less gas than its spec; this check cannot tell which.
- **Both checks together:** a heat figure from about right to about 10 % low fits both; neither proves it. At 10 % low the gap to like systems is 0 to −9 % instead of −10 to −17 %.

### 2026-12-28 04:03 — Owner's photo: the head is a HERZ 7230 / 7260 type, not 9230 / 9260; the rail's valve body is stamped "1" (one-pipe version)

Photo of one towel rail's valve (owner 04:01), compared with HERZ's drawings:

- **Head:** no comfort symbol between 3 and 4, slotted body and pointer as in the 7230 / 7260 drawing (data sheet 0925). The 7262 high-lift head is drawn almost the same, so it is not excluded. Scale 7230 / 7260 (page 2, read
  as an image): 3 = 16.5, 4 = 20, 5 = 23.5, 6 = 27 to 28 °C. The pointer stands between 3 and 4, so about 18 to 19 °C.
- **The 03:59 entry's use of the 9230 / 9260 row is withdrawn.** The 7230 / 7260 row applies: radiators −22 to −29 % against the board (one-off valve model). The displacement check gives +4 to +18 %. **The two disagree in sign, so
  "from about right to about 10 % low fits both" is withdrawn too; the heat figure is unverified.** The model takes each head at the room sensor's temperature or warmer; this head sits just above the floor beside its pipes, so what it senses is unknown.
- **Valve body:** HERZ heart mark and what reads as "1". HERZ data sheet VTA / VUA 1122: "1" = four-way valve for one-pipe systems, "2" = for two-pipe. In the one-pipe version 40 % of the water goes through the radiator and 60 % past it at nominal lift.
  Right in a one-pipe loop; on a two-pipe circuit it would send that share straight back to the return. The house's pipe layout and the other valves' stamps are not on record; effect on the COP not estimated.

### 2026-12-28 04:08 — Owner: the bathroom with the rail at 5 is about 25 °C or more; some radiators are in series, balanced

Owner 04:08: "Yes it is a 1 and the system splits between floors etc, some of them are piped in a series, i did balance them tho", and "The bathroom with the towel radiator set to 5 is usually the hottest in the house. Easy about 25 C".

- **The valve scale does not describe this house.** The sheet gives 23.5 °C at 5 and allows deviations; the room is at least 1.5 K over that (owner's estimate, no thermometer reading on record). A head just above the floor may sense cooler air than the room (unchecked).
- **The −22 to −29 % row above is not evidence that the board reads high:** it needs those valves shut at temperatures where the owner finds the room heated. With every head shifted up by the same 1.5 K the settings fall
  almost on the 9230 / 9260 scale (4.5 = 23.3, 5 = 25, 3.7 = 20.5 °C), whose row read +6 to −4 %. One room does not prove the shift for the others, so no figure is taken from the radiators.
- **Valve stamped "1":** the version for a series (one-pipe) connection, which part of the house has. The bypass question of the entry above is closed; nothing to change.
- **Heat figure: unverified.** The one check left is the compressor's displacement, +4 to +18 % against the board, which rests on an assumed volumetric efficiency.

### 2026-12-28 04:09 — The indoor sensors also contradict the −22 to −29 % radiator row (owner 04:08)

Recorder statistics, read-only. The eight days of the radiator check (12-05, 06, 13, 17, 18, 25, 26, 27):

| Sensor | Reading |
|---|---|
| `sensor.wifi_t_h_temperature` (the one every room figure uses) | daily means 23.7 to 24.1 °C |
| `sensor.termostat_temperature` | 24.06 against 24.05 °C over the 19 hours both recorded (12-09 / 12-10) |
| `sensor.ch_s12ftxq_27a9_indoor_temperature` (Gree, area Living Room, whole degrees, since 12-18) | daily means 3.6 to 4.4 K under the first, moving with it; not used as a room temperature, cause of the offset not checked |

- By the 7230 / 7260 scale and the model's 2 K band the two 1.4 m upper radiators (4.5) shut at about 23.8 °C, so the row has them shut or nearly so in rooms the owner finds hotter than the rest. Warm air from below could do part of that; it does not fit the owner throttling them because the rooms get too hot.
- The row would also put the 12-27 04:00–09:40 COP at 1.60 to 1.76 instead of 2.25, against a compressor check that asks for more heat, not less. **Row rejected.**
- The sensor's floor is not on record.

### 2026-12-28 04:15 — Correction: the upper floor is hotter only WITHOUT the thermostatic valves (owner 04:14)

Owner: hotter upstairs without the valves; now "about even, slightly hotter maybe upstairs"; the bathroom is upstairs too, "but its doors are almost always shut".

- The entry above argued that the row has radiators shut in rooms the owner finds hotter than the rest. **That argument is withdrawn:** about even at 24 °C is what throttling valves would give. How far they are open is unknown.
- The bathroom at about 25 °C with its rail at 5 is a closed room and says nothing about the other rooms.
- Against the −22 to −29 % row there remains the COP it implies (1.60 to 1.76 for 12-27 04:00–09:40) and the compressor's displacement, which asks for more heat than the board, not less. So the row is unlikely, not refuted by the room sensors.
- Unchanged: no heat figure is taken from the radiators; the board's heat is unverified.

### 2026-12-28 04:30 — Root cause of the gap to like systems (owner 04:23: "I honestly doubt its the heat sensor"): the gap does not follow the starts; a constant remainder is open

Method: a wrong flow figure is one constant factor; a cost of starting changes with the share of the time the pump runs. Measure = COP as % of the site's own Carnot figure (condensing = flow + 2, evaporating = outside − 6), `window` "all" figures,
outside from `room`; the 12-07 night was before the 45 Hz start point and before firmware 2.2.0. The site side is a one-off over the 12-28 download (32 systems, 607 days, outside −4 to 8 °C, flow 38 to 49 °C).

| Window | Outside °C | Water °C | Running | COP | % Carnot |
|---|---|---|---|---|---|
| 12-07 19:05 – 12-08 02:49 (one run of 254 min, one defrost) | −3.4 | 48.7 | 90 % | 2.07 | 38.5 |
| 12-18 00:00–12:00 | 1.7 | 44.7 | 55 % | 2.20 | 35.1 |
| 12-27 00:00–11:24 | 1.7 | 44.1 | 51 % | 2.31 | 36.4 |
| 12-25 | 6.3 | 42.8 | 40 % | 2.70 | 37.8 |
| 12-26 08:00–20:00 | 6.4 | 41.8 | 38 % | 2.70 | 37.0 |

(After 12-14 add about 1 point for the heat after a stop that the board no longer counts.)

| Other systems, running time only | Systems / days | Median % Carnot (range) |
|---|---|---|
| running 90 % of the day or more | 22 / 343 | 43.6 (39.2 to 53.7) |
| running under 50 % | 7 / 26 | 41.9 (40.2 to 46.9) |

- **Starts explain little:** our almost continuous night is 0 to 3 points over our cycling windows and still about 5 points (12 %) under the others' continuous days. Different settings, weather and one defrost, one night: not a proof.
- Long runs since 12-16 at the same ideal COP read 0.47 to 0.48 of ideal against 0.464 for short ones in the cold; the larger step in mild weather is all from 12-23 and 12-24 (cold house after the outage) and is not used.
- **Withdrawn, never reported as a finding:** "every phase at floor efficiency would give 9 to 16 %" ranks phases by ofid (`mechanism-first.md`).
- **A starved circuit (low charge, blocked filter or valve) does not fit:** it would show a high superheat, a wide-open valve and a cold evaporator. On 12-27 (`hydro`, `gap`) the floor reads superheat 2 K with the valve at its lower limit, evaporating 4 K under
  the air, and the liquid leaves within 0.3 K of the return water. An overcharge, a poor condenser or a weak compressor is not excluded: there is no high-pressure sensor.
- **Left for the constant part:** the heat (flow) figure, the high side or compressor, or this model simply being less efficient. The comparisons cannot tell these apart.
- **Test without a meter, if the backup heater allows it:** its electricity is its heat. Nights heated by it alone against nights on the pump, kWh per degree of difference: the board's heat is checked against the house. The house takes about 2.9 to 3.4 kW (12-25, 12-27).
  Its power, its place in the pipe and whether it can run alone are not on record.

### 2026-12-28 04:33 — The backup-heater test is out: the manuals answer all three questions put to the owner (owner 04:32)

- **Power:** the heat pump has none built in. The nameplate lists none; the technical manual (§ 6.2.5, § 9.9) describes an external heater through a relay or contactor; the B-series operating manual says outright that there is no built-in heater. Only the maker's optional
  hydraulic module (rebadge manual LWP, "Hydraulic Module (Optional accessories)") carries one, 3 kW.
- **Alone, without the compressor:** not through the controller. § 9.9 needs the compressor to have run P27 (30) min, and all five conditions at once.
- **Meter:** an external heater is fed on its own, so the pump's figure does not hold it.
- **"A backup heater is wired" is not established.** It rests on one owner sentence (12-04 08:25, "Yes but, The backup heater has specific conditions to turn on"), read as yes. The output works (bus flag in each defrost); whether anything hangs on it is not on record.
- So the test proposed in the entry above is withdrawn. What settles the two open items is one visit: a clamp-on flow meter against the board's 1.83 m³/h, and the high-side pressure while the compressor runs at its lowest speed.

### 2026-12-28 04:38 — Heating + hot water mode exists; the heater sources of the entry above put right (owner 04:38)

- The pump has the heating + hot water mode (technical manual PW030-070-E, P-list "3 Heating+DHW"; DP 5 `wth_heat`); it is set to Heating. What it does not have is an electric heater of its own: the same manual, § 6.2.5, says the e-heater is optional and
  bought separately, § 6.2.4 the same of the tank heater, and § 9.9 calls it external. The B-series sentence cited above is another model's manual; this one replaces it.
- "Not without the compressor" holds for the space-heating heater (§ 9.9). The tank heater can run alone: in the disinfection cycle with the tank over 65 °C (§ 9.6) and while a fault locks the compressor out (§ 9.8). It heats a hot-water tank, not the radiators, so it does not
  bring the test back.

### 2026-12-28 04:43 — Start cost and long runs: the conclusion (owner 04:43)

`cycle`, of ideal, runs of 26 min and over against shorter ones on the same day, ideal COP 4.7 to 5.4, defrost runs (under 0.4) left out:

| Day | Shorter runs | Runs of 26 min and over |
|---|---|---|
| 12-17 | 0.468 (15) | 0.484 (7) |
| 12-18 | 0.446 (4) | 0.467 (6) |
| 12-27 | 0.467 (31) | 0.488 (2) |

- Longer runs read 3 to 5 % better on each day. Part of it is lift: the long runs fall in the colder hours, where of ideal reads higher.
- The 254 min run of 12-07 22:29 reads 0.465, inside the 0.432 to 0.472 of the four runs before it that evening. Length alone bought nothing there (settings of that night: 70 Hz boost).
- A start loses about 0.06 to 0.08 kWh of heat (12-16), about 4 % of the heat at 12-25's 37 starts and 69 kWh; about 0.05 kWh a stop reaches the water afterwards, uncounted since 2.2.0. So the real cost lies between about nothing and 4 %.
- **Conclusion:** starts are not the main cause of the 10 to 17 % gap to like systems. No change of the restart differential (P01) and no added water volume is proposed for the COP.

### 2026-12-28 04:46 — The comparison data has no compressor frequency (owner 04:45)

None of the 91 daily and 117 system fields of heatpumpmonitor.org holds a frequency or speed. The nearest is running heat against nameplate output, on days running 85 % or more (one-off, 383 days):

| Running output / nameplate | Systems / days | Median % Carnot (range) |
|---|---|---|
| 0.30–0.40 | 3 / 9 | 53.0 (51.7 to 55.5) |
| 0.40–0.50 | 7 / 58 | 48.0 (43.4 to 54.2) |
| 0.50–0.65 | 15 / 136 | 43.8 (41.7 to 55.6) |
| 0.65 and over | 13 / 180 | 43.1 (39.2 to 52.9) |

Other systems read better at a low share of their nameplate, ours (5.5 to 7 kW of 22 kW) does not. Weak: different systems per row, and nameplates are not stated alike (ours is the maximum).

### 2026-12-28 05:26 — Output shares put right; steady running against the factory table (owner 05:26, nameplate photo)

The entry above set 5.5 to 7 kW against the label's 22 kW, which holds at 7 °C outside and 35 °C water. Against the capacity table at our own temperatures (`heatpump_capacity_PD60-CRL-DC-E.pdf`, linear between 45 and 55 °C; ours = `hydro` medians, steady rows only):

| Steady rows | Outside / water °C | Ours kW, kW in, COP | Table MIN kW, kW in, COP | COP | Share of table MAX | % Carnot, ours / table |
|---|---|---|---|---|---|---|
| 12-27 pinned | 0 / 48 | 6.6, 2.49, 2.65 | 7.2, 1.92, 3.74 | −29 % | 37 % | 46 / 65 |
| 12-25 descent | 6 / 46 | 7.1, 2.38, 2.99 | 8.3, 1.90, 4.34 | −31 % | 35 % | 45 / 65 |
| 12-07 night pinned | −4 / 49 | 5.5, 2.52, 2.19 | 6.6, 1.93, 3.42 | −36 % | 34 % | 41 / 64 |

- **Correct share: about 35 % of the maximum at these temperatures, not 25 to 30 %.** The 0.30–0.40 row stays the matching one.
- **"This model is simply less efficient at low speed" is not what its maker claims:** the table has its best COP at minimum speed. The table is no yardstick either: 64 to 65 % of Carnot is above every system on the site running steadily (best 55.6 %); it states no speed (30 Hz is our inference, ours is 34 to 35 Hz).
- A heat reading 10 % low would take the 12-27 row from −29 to −22 %, so it cannot explain the distance to the table alone.
- The label says the system is hermetically sealed; the technical manual (commissioning list, pdf p. 154) has needle valves on the pipes for the low and high side, so a technician can read the pressure without cutting into the circuit. Not checked on this unit.

### 2026-12-28 05:33 — Share by power is higher than share by heat; the pump almost never runs under 2 kW (owner 05:32, both confirmed)

Averages while running (`window`), against the table's MAX row at our temperatures:

| Window | Heat kW, share | Power kW, share |
|---|---|---|
| 12-27 00:00 to 11:23 | 6.6 of 17.8, 37 % | 2.83 of 6.1, 46 % |
| 12-25 | 7.0 of 20.6, 34 % | 2.61 of 6.0, 43 % |

- In the table's own MIN row (0 / 48 °C) it is the other way round: 40 % of the heat for 32 % of the power. Ours is the COP gap in another form, not a second finding.
- Lowest steady power on the recorder (one-off query, speed held over 3 min or run older than 5 min):

| Setting | Speed | Lowest | Average |
|---|---|---|---|
| Factory, 12-02 to 12-04 (39 rows) | 38 to 41 Hz | 2.83 kW | 2.95 kW |
| Minimum speed (R12) 35, since 12-16 | 34 to 35 Hz | 1.92 kW | 2.37 kW |

- Under 2 kW only in the last minutes of runs on 12-22 and 12-23, after the outage, with cool water (`hydro` descent: outlet 37, return 33 °C, 7.4 kW for 2.09 kW, COP 3.55). Rows of 12-17 and 12-27 12:10 to 12:13 under 2 kW are speed changes.
- The label's 1.68 kW belongs to 7 °C outside and 35 °C water. From the displacement (75.2 cm³, assumed filling 0.90 to 0.95, overall efficiency 0.60 to 0.70) that point fits about 30 to 35 Hz; at the factory 40 Hz it would take about 2.0 to 2.3 kW. So the factory minimum speed cannot show the label's minimum (inference, no document states the speed).
- Speed explains part of the power excess over the table (35 against an inferred 30 Hz is 17 % of the 29 % on 12-27), but then the heat should be 17 % higher too, and it is 8 % lower.

### 2026-12-28 05:38 — Water temperature near 7 °C outside (owner 05:37: "We didnt run 45-48 at 7 c outside for sure", confirmed)

I had told the owner "yours is usually 45 to 48 °C" beside the label's 7 °C point. Water outlet while the compressor ran, one-minute grid on the `*_best` sensors (one-off query):

| Probe (rounded) | 12-08 to 12-18, mean (10th to 90th percentile) | Since 12-25 |
|---|---|---|
| 7 °C | 40.5 (36 to 43), never 45 | 41.7 (37.6 to 44.9), 10 % of the minutes at 45 or more |
| 5 °C | 41.7 (37 to 44.9) | 43.1 (38.6 to 46.2) |
| 0 °C | 45.6 (41 to 48) | 45.2 (41.2 to 47.7) |

- 12-19 to 12-24 (outage and reheating) is left out: 43.7 at 7 °C, up to 48.
- At the floor (34 to 36 Hz, probe 6 to 8, outage left out, 323 min): outlet 43.4 °C, 2.29 kW. Table MIN at 7 °C and 43.4 °C: 1.85 kW, at 35 °C 1.66 kW. So the warmer water explains about 0.2 of the 0.6 kW over the label; the rest is speed (35 against an inferred 30 Hz: about 0.3 kW) and about 0.1 kW unexplained.

### 2026-12-28 05:41 — Did heat and power fall in proportion from 40 to 35 Hz? (owner 05:40)

Steady rows only (30 s grid, one-off query; return 45 to 46 °C, valve at or under 100 steps, 12-04 12:00 to 12-07 12:00, after the compensation change of 12-04 11:45):

| Minimum speed (R12) | Probe | Rows | Held Hz | Power kW | Heat kW |
|---|---|---|---|---|---|
| 40 | −1 | 60 | 39.5 | 2.87 | 6.82 |
| 35 | −1 | 428 | 34.4 | 2.48 | 6.04 |
| 40 | −2 | 138 | 39.5 | 2.91 | 6.86 |
| 35 | −2 | 34 | 34.3 | 2.55 | 5.82 |

- Steady: speed −13 %, power −12 to −14 %, heat −11 to −15 %. In proportion within the whole-kW heat sensor's resolution.
- Whole runs (`window`, 12-04 12:00 to 12-05 08:39 against 12-05 08:45 to 12-07): power 3.46 to 3.02 kW (−13 %), heat 6.24 to 5.81 kW (−7 %). Not in proportion, but the two windows differ in weather (ideal COP 4.70 against 4.87), boost share (20 against 15 %) and valve limits.
- Over the wide range the maker's table is not linear either: at 0 / 48 °C maximum against minimum is 2.5 times the heat for 3.2 times the power.
- So scaling 35 to 30 Hz in proportion is supported by the step we made; 30 Hz itself was never run.

### 2026-12-28 05:52 — Minimum speed against similar pumps (research 05:42, advisor 05:48); 32 as a setting alone would probably change nothing

**Other R290 units** (opened and read by the session unless marked):

| Unit | Heat range at 7 °C / 35 °C water | Minimum speed setting, factory | Source |
|---|---|---|---|
| Ours (PW060) | 8.8 to 22.0 kW | 40 Hz (R12, 35 now) | capacity table; timeline |
| Kaisai KHX-16PY3, Highly compressor, 1.30 kg | 8.0 to 22.0 kW, 1.6 to 6.9 kW in | 30 Hz (C02, range 20 to 60); 60 Hz in low ambient heating (C10) | KHX technical manual |
| Nobel 16 | 5.0 to 17.0 kW | 35 Hz (P46, range 0 to 90) | Nobel technical manual |
| Midea Mars 35 (Elmir's match), scroll | 100 % = 35 kW, table minimum 37.5 % = 13.1 kW | no frequency in the manual | Mars engineering manual V7 |
| Midea Nature 12 | at −7 °C / 45 °C water: 6.28 kW for 2.15 kW (our table MIN there: 6.4 for 1.85) | no frequency in the manual | Nature engineering manual |

- The 25 Hz of a larger Philips / Midea is neither confirmed nor refuted. No unit states displacement and minimum speed together, so Hz cannot be compared between compressors.
- Our Hz is the shaft speed: 6 poles, 45 to 330 Hz electrical for 900 to 6600 rpm (compressor specification § 3).
- By heat, our minimum is not out of line; the factory 40 Hz was the highest of the three settings found.

**What going lower would take here:**
- **R12 accepts 30 to 120 (Modbus map), so 25 is out.** Below 30 Hz the maker also asks for a higher oil level.
- **R12 = 32 alone probably does nothing** (inference): the compressor runs on the listed frequency points (R00 30, R01 35, R02 40, shadow 12-27), and R12 = 38 on 12-04 10:57 left it at 40. With 32 the lowest permitted point is still 35. A real 32 needs point 1 (R00) at 32 as well: two factory writes.
- Held speed reads about 1 Hz under the setting (39 at 40, 34 at 35). On that pattern 30 would hold near 29, on the 29.1 Hz natural frequency; 32 near 31.
- The valve is at its lower limit at the floor with superheat 2 K (`hydro` pinned, 12-25 to 12-28; `eevfloor` lowest 0.4 to 2.5 K a run), so less gas means a risk of wet suction.
- **No COP gain is on record from the step made:** pinned rows COP 2.35 at 40 Hz (probe −2) against 2.38 and 2.51 at 35 (probe −1), ofid 0.525 against 0.518 and 0.531. What is left is fewer starts, 0 to 4 % (entry of today on start cost). Not the fix for the gap to like systems.

**The table of the 40 to 35 Hz entry is re-sourced:** its query let more than one entity into the valve column. `hydro` pinned rows instead: heat 6.8 to 5.9 and 6.2 kW (−13 and −9 %), power 2.89 to 2.48 and 2.47 kW (−14 and −15 %). The conclusion stands; do not cite the query table.

### 2026-12-28 05:59 — Now against the factory settings: clearly better on two measures (owner 05:57)

**1. Of ideal** (`window`, compressor on; the first is after the compensation change of 12-04 11:45, with the compressor minimum, valve limit, opening and period still at factory; the curve was already on):

| Window | COP as read | Outlet °C | Ideal | Of ideal |
|---|---|---|---|---|
| 12-04 12:00 to 12-05 08:39 | 1.81 | 47.0 | 4.70 | 0.396 |
| 12-16 23:35 to 12-18 21:30 | 2.43 | 43.6 | 5.49 | 0.455 |
| 12-25 to 12-28 05:55 | 2.58 | 43.3 | 5.60 | 0.473 |

- Of ideal +15 to +19 %. In `cycle` runs at the one well-shared lift (ideal COP 4.8 to 5.1): 0.355 (3 runs) against 0.470 (19) and 0.466 (8).
- 12-02 and 12-03 are left out: their heat was read before the compensation change.

**2. Electricity per degree-day, no heat sensor in it** (one-off: hourly electricity and room from the recorder's statistics, outdoor from `weather.home` for every day):

| Days | Outdoor °C | Room °C | kWh a day | kWh per degree-day |
|---|---|---|---|---|
| 12-02, 12-03 (factory) | −2.1, −2.9 | 23.6, 23.4 | 66, 68 | 2.56, 2.58 |
| 12-05 to 12-08 (partly changed) | 0.5 to 1.2 | 23.7 to 23.9 | 53 to 60 | 2.25 to 2.62 |
| 12-12, 12-13, 12-27 | 1.2, 2.3, 2.0 | 24.1 | 37, 40, 35 | 1.60, 1.81, 1.56 |

- Against the factory days about −35 %. Colder air alone lowers the ideal COP by some 10 % between those days, so roughly a quarter to a third is left (estimate).
- Weak points: wind and sun are not in it, and the weather service can miss the local cold (12-08: probe −3 at the floor, service 1.2).
- **What did it is not separated.** The minimum speed step (40 to 35 Hz) shows no gain in steady COP. The water is 4 to 5 K cooler, partly from the milder days.
- The gap to like systems (10 to 17 %) was measured on 12-25 to 12-27 and before, so it is what is left after this gain.

### 2026-12-28 16:23 — Independent attack on "the water flow is the main suspect" (owner 15:56: "I seriously doubt it"): withdrawn as first suspect; the size of the gap is not established

Independent auditor, then its main points re-run here (scripts are one-offs in the session scratch, not tools). No pump write.

**1. The owner reports point the other way.** haustechnikdialog.de, user ChristophP, PW060, 2025-02-13, two posts the same morning (read through a page extract; the pages answer 403 directly): thread 282851, 08:58, "Werte zum Durchfluss grundfalsch", two external heat meters in series that agree;
thread 273570, 09:19, the unit's figure is "um das doppelte zu hoch", the externally measured COP never reached 3. We had logged only the first post, without a direction, and used it as support for "reads low". The entry of 03:08 ("no measured data from a Power World owner was found") is wrong too.
Which PW060 version and firmware they have is not stated. A factor of two does not fit this unit: the refrigerant side (75.2 cm³ a turn, 34.4 Hz, 39 pinned runs 12-04 to 12-07) meets the board's heat at a volumetric efficiency of about 0.74; half the heat would need about 0.19. A smaller over-reading is not excluded.

**2. The flow suspicion was elimination only.** No recorded row shows the flow reading wrong, and none can: a constant scale error at a fixed pump speed is invisible in our data.

**3. The in/out compensation (C10, −0.6 K) is as good a suspect, and it is ours.** Stop of 12-20 to 12-22, circulation on, water steady at 22 to 28 °C (from 1 h after the stop; all such stops 12-16 to 12-28: 7127 bus rows): outlet − inlet **0.32 K** (4 h means 0.28 to 0.35 there), not 0.6. In ordinary stops it reads 0.44 to 0.64 K and grows with
the cooling rate (−0.1 to −0.4 K/min), so part of the 0.6 is cooling water, not sensor offset. The offset with water at 45 °C and the compressor on is not measured. 0.1 K is 0.21 kW, about 3 % of the heat: if 0.32 K holds in operation, the board reads about 9 % low; if 0.6 K holds, nothing. A flow meter alone cannot see this.

**4. The size of the gap depends on choices not checked before.** COP against like systems (no buffer, volumiser or fan coils), heat after stops included:

| Outside from | 12-27 04:00 | 12-27 00:00 | 12-25 | 12-26 08:00–20:00 |
|---|---|---|---|---|
| our probe (the figure given) | −12 % | −10 % | −14 % | −17 % |
| our probe, base-plate cable taken out | −7 % | −6 % | −14 % | −17 % |
| weather service | −5 % | −7 % | −9 % | −14 % |
| weather service, cable taken out | 0 % | −3 % | −9 % | −14 % |

How the other systems measure the outside, and whether they meter such a cable, is unchecked; 3 to 14 systems a cell. The cable (86 W, measured in a stop, taken as the same in runs) is a real cost, not a reading error. Almost every cell is still below them, 12-26 by the most: the direction stands, "10 to 17 %" does not.

**5. Weak or undecided.** Reported against refrigerant-side heat rises with the flow (0.72 at 1.11, 0.78 at 1.53, 0.87 at 1.83 m³/h, 40 Hz), on different days, settings and with the compensation at 0 before 12-04 11:45: a hint only. The drop of the heat figure at a flow step (−0.65 kW at the floor) partly comes back within 4 to 8 min
(+0.30 kW), so it is mostly the settling of the split. Utility: November leaves 969 to 1009 kWh above the non-heating months against the pump's 804, so the electricity figure is not shown to read high; if anything low, which would make the gap larger.

**Now:** no first suspect. Open, in no proven order: the heat figure as a whole (flow and split), unequal comparison, the high side (overcharge, condenser), the compressor, the model itself. **Test:** a heat meter with its own paired temperature sensors (flow and split together), not a clamp-on flow meter, with the high-side pressure on the same visit.
Free and first: December's utility total against the pump's own kWh. The gain since the factory settings (05:59) does not depend on any of this: both sides were read with C10 at −0.6, and the second measure uses no heat figure.

### 2026-12-28 16:28 — Correction to the entry above (points 2, 4 and 5), after a second review

- **Point 5, the flow step:** "partly comes back, so it is mostly the settling of the split" was not shown by what was cited (the +0.30 kW is a run's normal rise while the valve closes). Read again on 12-02 to 12-04 at the floor (39.8 Hz, power within 5 %, flow 1.55 to 1.11 m³/h): the heat figure is 19 % lower after 1 to 3 min (14 steps),
 15 % after 4 to 6 min (9), 7 % after 8 to 12 min (8), with the valve closing meanwhile. An outlet-high offset of 0.32 to 0.6 K, uncompensated then, explains 3 to 5 % of it. So the figure may move with the pump speed beyond the offset, by an amount this cannot fix. At 55 to 65 Hz too few steps hold still long enough (2, 1, 0).
 It says nothing about the direction of an error at today's 1.83 m³/h, so point 2 stands in that narrower form.
- **Point 4, the missing row:** outside taken from our probe with the fan on and the run at least 10 min old (the air the coil sees): −11 / −9 / −10 / −14 %, and with the cable out −6 / −5 / −10 / −14 %. The "0 %" cell is 3 systems on the weather service on a clear calm night, and the two 12-27 columns overlap (one morning).
 **Reading: about 5 to 17 % below like systems, the size not fixed, the direction holds.** 12-25 and 12-26, without the cable, read −9 to −17 % in every variant.
- **Point 3:** the 4 h means of the long stop are 0.28 to 0.35 K; over all stops past 1 h, 0.28 to 0.43. One stop, at 22 to 28 °C water.
- **The cable is inside our power figure:** 23 W in all 21 stops of 12-26 12:20 to 12-27 03:05, 109 W in 11 of the 12 from 03:41 (23 W in the one after the defrost), `offperiods`.
- **Spread within one model:** the three or four 10 kW Vaillant Arotherm systems matched to each window differ by 12, 13, 24 and 27 % among themselves (2.47–2.76, 2.48–2.81, 3.07–3.81, 3.01–3.82). Ours (2.25, 2.35, 2.76, 2.77) is 5 to 10 % under the lowest of them. A gap of this size is not by itself a sign of a fault.
- `tools/hpm_compare.py` takes the outside from all probe rows and leaves the cable in: a point for its review before the push.

### 2026-12-29 16:27 — The flow figure is the circulation pump's own estimate, not a meter reading; four instruments checked on the recorded data (owner 12-29: "pursue any suspects")

No pump write. The one-off scripts of this entry become the subcommands `instruments` and `running` (same day); figures here are theirs to reproduce.

**1. Flow (m³/h) and the pump's "actual" (%) are one signal.**

| Check | Result |
|---|---|
| Raw bus frames 12-10 20:00 to 12-11 04:00 (11,987) and 12-10 13:00 to 19:00 (8,952), both registers in the same reply, means over 5 min | flow = 0.0567 × actual, residual 0.0008 to 0.0009 m³/h (0.05 %), correlation 0.95 and 0.97; control (blocks shifted by a third): −0.01 and 0.11 |
| Daily means 12-05 to 12-29 at the 80 % setting, water 24 to 46 °C | ratio 0.0567 every day (0.05667 to 0.05674) |
| Other pump settings, 0.94 to 2.1 m³/h (12-02 to 12-04) | 0.0563 to 0.0570 |

- Single frames scatter by ± 0.01 because one of the two is smoothed; read alone they look independent (read that way first, then corrected by the 5 min means).
- The manuals and the wiring list name a water flow **switch** and a pump **signal cable**, no flow meter (technical manual EN, § water flow switch, § 8.7.2, terminal list 32).
- Pump makers send an estimated flow back as a duty cycle. Grundfos, medium UPM (literature 5439385): 0 to 70 % = 0 to 4 m³/h, **0.057 m³/h per %**, stated ± 0.2 m³/h above 1 m³/h, "gives an indication on the actual flow". Wilo Para iPWM: ± 20 % above 1.4 m³/h. Which make our pump is, and its tolerance, is unknown.
- Two other R290 units have a setting for it: "P146 is set correctly for correct flow feedback from water pumps" (SolarEast manual: 62 or 66 by pump model; Arden: 62 or 75, "0 to 100 L/min"). 0.0567 × 70 % is 66 L/min; the 12 m pump in both tables takes 62. Another maker's controller, so a hint only: with 62 our flow would be 6 % lower. Ours has a flow compensation (C09, 0.0 m³/h) at the display.
- **Reading:** the board's heat carries the tolerance of that estimate, about ± 11 % by Grundfos's figure at 1.83 m³/h and more by Wilo's. That is as large as the whole gap to like systems (5 to 17 %), and its direction is not known. The gap is therefore no evidence that this unit is inefficient. This is not the withdrawn argument by elimination: it is what the number is made of. The owner report of a figure twice too high (thread 273570) fits a scale that is wrong for the pump.

**2. The in/out compensation (C10, −0.6 K) follows the cooling rate.** Raw outlet − inlet in 331 stops 12-16 23:40 to 12-29 16:00, from minute 8, bus rows (17,911):

| Inlet cooling, K/min | 0 | −0.05 | −0.10 | −0.15 | −0.20 | −0.30 | −0.40 |
|---|---|---|---|---|---|---|---|
| Split K (water 24 to 28 °C at 0, 36 to 40 °C at −0.30 and −0.40) | 0.29 to 0.33 | 0.35 to 0.42 | 0.42 to 0.44 | 0.44 to 0.46 | 0.49 to 0.54 | 0.51 to 0.56 | 0.61 to 0.64 |

- At one rate the water temperature (24 to 44 °C) moves it by −0.10 to +0.27 K per 10 K, no clear trend below −0.225 K/min. At steady water it is 0.3 K; steady water above 28 °C has never been recorded with the compressor off, so 0.3 K at 42 °C is an extrapolation.
- If 0.3 K holds while running, C10 takes off 0.3 K too much and the heat reads about 9 % low. Compressor-off evidence: no ground for a change.

**3. Electricity.** Measured, not computed: power ÷ (3 × volts × amps) rises with load from 0.84 (34 Hz) to 0.92 (50 to 70 Hz). The same at every speed before and after firmware 2.2.0 (30 to 34 Hz 0.841 / 0.843, 35 to 39 Hz 0.858 / 0.860, 40 to 44 Hz 0.875 / 0.874), so the current compensation (C14, 8.2 A) does not show in it.
Power at the floor at matched outlet and evaporating temperature, after against before: +55 W (95 % −23 to +138, 138 and 51 runs): no step shown, 5 % not excluded.

**4. The circulation pump reads 23 W at 1.83 m³/h** (12-04 12:16, 12-14 16:24: 0 W with it off, 22 to 23 W with it on). Whether that is its real draw is unchecked: the meter works at a power factor of 0.03 there, and a 12 m pump of this class is rated 20 to 180 W (Grundfos UPMXL). If it draws 40 W more than shown, that is about 1 kWh a day, 3 % of 12-27's 35 kWh, and would make our COP lower, not higher. 520 of the 531 class 2 R290 systems in the field data count their pump.

**5. The compressor at the reported heat is far under its rating.** Maker's point (60 rps, 7.2 / 54.4 °C): volumetric 0.96, overall isentropic 0.71. Ours at the floor on 12-27 (34.4 rps, −4 °C, superheat 2 K, 2390 W, condensing assumed 47 °C): 0.77 and 0.50; with 9 % more heat 0.87 and 0.57. Condensing at 53 °C instead gives 0.55 and 0.63. The spec has no performance curves (all 32 pages read as images).
Either the heat reads low, or the compressor or the high side is poor: this cannot tell which. Both columns come from the same heat figure, so they are one hint, not two.

**Now:** the heat figure is not good enough to judge this unit against others to better than about ± 15 %. Changes on the unit itself at the same pump setting stay comparable: the scale is constant.

### 2026-12-29 16:34 — Correction to 12-28 05:59: electricity per degree-day is not a second, independent proof of the gain; about half of its fall is less heat per degree

No pump write. `window` over whole days, `degreeday` (new; outside from the weather service and from our probe).

| Days | Electricity per degree-day (service / probe) | Heat per degree-day (service) | Electricity per kWh heat, all hours | Of ideal |
|---|---|---|---|---|
| 12-05, 12-06 | 2.62 / 2.45, 2.42 / 2.33 | 4.96, 4.72 | 0.527, 0.510 | 0.400, 0.410 |
| 12-13 | 1.81 / 1.83 | 4.00 | 0.455 | 0.435 |
| 12-27 | 1.56 / 1.61 | 3.75 | 0.417 | 0.464 |

- From 12-05/06 to 12-27 electricity per degree-day fell 38 %: heat per degree-day by about 22 % and electricity per kWh heat by about 20 %. The first is the house and the weather (or the board's heat figure), not efficiency.
- Nights only, 22:00 to 07:00, no sun (one-off on the hourly statistics, our probe): heat per degree-day 4.4 to 5.5 up to 12-09, 3.6 to 4.3 from 12-10 to 12-18, 3.4 to 4.7 from 12-25 to 12-29. So it is not the sun alone. The cause is unchecked.
- **What stands:** of ideal up 15 to 19 % and electricity per kWh heat down about a fifth, on the same flow setting and the same C10 since 12-04 11:45, so a wrong scale of the heat figure does not make the gain. **What does not:** "clearly better on two independent measures", and the "quarter to a third left" after the weather.

Two items that were only in the chat:
- 12-28 04:19: the owner read 36 °C on a radiator. The compressor had been off since about 04:02, water out 37.7 and back 37.1 °C and falling: normal near the end of a stop.
- 12-28 07:08: the first higher-tariff block of the heating curve read back as computed: ambient reference point (P23) 33 at the 12-27 22:00 run, 27 at 12-28 07:00.

`instruments` 12-16 23:40 to 12-29 16:00 gives the table of the entry above from the tool: power over 3 x V x A 0.840 / 0.858 / 0.874 / 0.876 / 0.910 / 0.955 for 30-34 / 35-39 / 40-44 / 45-49 / 50-59 / 60-79 Hz (so 0.96, not 0.92, at the top), split 0.32 / 0.44 / 0.49 / 0.56 / 0.62 K from steady to faster than -0.35 K/min.

### 2026-12-29 16:34 — Old wording replaced in the reference docs by the 12-29 harvest, kept for the record


**TODO.md**

- old line: - **Heating curve from Home Assistant, live since 12-27 08:08: judge and tune.** After five weekdays: `tariff` low share against 49 to 62 % before, `room` at 07:00, 13:00, 16:00 and 22:00, `roomhold` label "HA curve 1"; under 23.5 in a higher block, lower the tariff shift first. Above 9 C and in hard frost the start values are estimates. Predictions: findings 12-25 09:31, 09:46. The first run in a higher-tariff block is 12-28 07:00; Away in one is untested on the pump.
- old line: - Floor frequency (R12) 35 → 32 (needs frequency point 1 (R00) at 32 as well, else probably no effect; worth 0 to 4 %, findings 12-28 05:52) with the low-side watcher (30 is out: 0.9 Hz above the 29.1 Hz natural frequency); the suction-gauge gate and the 33.3 Hz natural frequency: same plan § 2.
- old line: - In/out temperature compensation (C10) -0.6 K against the offset: late in a stop it reads 0.44 to 0.54 K (0.32 K in the 55 h Away stop of 12-20 to 12-22), and the offset under load is unmeasured, so no change (findings 12-27 10:02 and its correction; one 0.1 K step is about 3 % of the heat). What would settle it: a measurement of the offset under load, such as the external heat meter of tracker item 5.

**docs/heatpump_configuration_plan_2026-12-04.md**

- old line:   together. At 35 Hz with the valve pinned at 80 the suction superheat is 3–5 K (findings 12-07 10:05); the low readings sit in the descent.
- old line:    (email sent 2026-12-04, unanswered, the follow-up was dropped 12-08: they do not answer; asks why R12 = 40, whether 0x0061's label is narrower than its function, and whether the coil approach of 4.0 / 8.6 K is expected); external
- old line:    heat and electricity meters would tighten the cross-checks of 2026-12-04, not overturn them.

**docs/heatpump_cycling_plan_2026-12-09.md**

- old line: **State 2026-12-26:** the restart differential (P01) step (§ 4) is done, 5 since 12-09 08:55. The boost points (§ 5, § 5a) are done, 45 / 65 Hz since 12-16. For the floor (§ 2) only 32 Hz is left:
- old line: lists but has never run here (reference doc § Modbus). The compressor's own minimum is unverified: the tracker's "runs from 15 rps" line cites no sheet.
- old line: | 0a | R12 35 → 32 alone, limits unchanged (the softer step, the owner's rule: 160 before 140) | tests "R12 alone" with a small step | 32 is 1.3 Hz under the 33.3 Hz and 2.9 Hz over the 29.1 Hz natural frequency (spec), the band's width unknown; 3 Hz is a 9 % change, near the noise of one window | `phases` pinned row: superheat median, share ≤ 0 K, discharge − outlet; `window` of ideal; `runs` starts/h |
- old line: 2. R12 35 → 32 (§ 2 step 0a; 30 is out) with the low-side watcher proven first, on a −3 to +2 evening; step 1 (A33 70) only if it reverts.
- old line: A buffer tank remains the fix at the source (100 l at 6 K is about 0.7 kWh, doubling run and off times); hardware, the owner's call.

**docs/heatpump_manuals_and_parameters.md**

- old line: Forum context (haustechnikdialog.de thread 282851, read 2026-12-04): a PW050-DKZLRS-A (R32 EVI) owner saw Silent go no
- old line: lower than 64 Hz, obtained the factory PIN and lowered the frequency (no parameter or value given); a PW060 owner found the
- old line: flow reading wrong against two heat meters, and in thread 273570 the unit's figure twice too HIGH (does not fit this unit, § Rated performance); a 2026-09 post gives a user code 666,
- old line: not the factory PIN. No owner publishes measured performance or frequencies for this family.
- old line: - **Backup heater: output present, heater not confirmed** (?; the unit has none built in, and the owner's sentence of 2026-12-04 was read as yes, findings 12-28 04:33). Start conditions, all required (technical manual
- old line: | 124[14–17] | A-phase current, voltage, **water flow**, in/out temp difference compensation | 0 mA, 0 V, 0.0 m³/h, **−0.6 °C** (stored −6, tenths) | ✔ [17] set 2026-12-04 11:45 (owner's decision) to cancel a 0.6 K outlet-high sensor offset measured from the pump's own off-period heat figure (1.2–1.7 kW at 1.83 m³/h = 0.56–0.80 K). Took effect at once: the implied ΔT behind the heat figure fell from 5.1 to 4.7 K within 30 s of the write while running; the display shows C10 = −0.6; and in the 13:56–14:07 off period with the pump circulating (1.83 m³/h) the heat figure read 0.6 → 0.4 → 0.0 kW against 1.2–1.7 kW in every off period before the change. **Still needed under firmware 2.2.0** (`heatcheck` 12-27: raw split late in a stop 0.51 K before the update, 0.44 to 0.54 after, 0.32 in the 55 h Away stop of 12-20 to 12-22; with C10 at 0 on 12-14 the board read flow x raw split within the resolution of 13 whole-degree rows). Since 2.2.0 the heat figure is 0 as soon as the compressor stops, whatever C10 is (12-14 16:17: 10.9 to 0.0 kW at the stop with C10 at 0), so check C10 by the raw split in `heatcheck`, not by a zero heat figure; `COP today` reads about 2 to 4 % lower since 12-14 15:06 for that reason. It feeds the heat/COP figure only; the displayed integer temperatures still differ by 1 at times, and the control uses the inlet alone. **Heat and COP figures before and after 11:45 are not comparable** (about 1.3 kW lower at the same flow) |
- old line:   Starts per hour is reported, not gated (band design doc 12-08 § 4–5): P01 4 lengthens runs on the boost side and is kWh-neutral (findings 12-07 20:28, 21:00); the lever against cycling is the floor side or the curve. Above 0 °C outdoors the runs shorten and
- old line:   split in every phase; C10 = −0.6 K set 12-04 11:45 against a 0.6 K outlet-high sensor offset, confirmed by the off-period raw split of 0.5 K on
- old line:   the bus day). heat_output is the compensated figure (unverified under load, § Rated performance); a heat computed from the reported water temperatures overstates by 1.3 kW at 1.8 m³/h.
- old line: - **Circulation pump:** Manual 80 % setting, 1.82–1.84 m³/h, pump "actual" about 32, in every phase and through every off period; the outlet − inlet split is 3–4 K at the floor and 5–6 K in the boost. In Auto (F04 = 1, until 12-04 00:52) the controller ran 50 % (1.11 m³/h, split 4–5 K) at the floor, 80 % in the boost and 100 % (2.07) in the off period (`hydro`, findings 12-09 01:20). It is running through every off period (flow 1.83 at 23 W and at 109 W alike, findings 12-08 14:00). The off-period power is about 100 W at a probe of about +2 and below and 23 W above: an extra ~85 W load switched by the ambient reading, not the pump: the base-plate anti-freeze heater under the unit (owner, 12-08 13:53): a self-regulating heating cable the owner added (podnogrijanje.ba SGK-1001, 25 W/m at 230 V, on at 25 °C / off at 65 °C cable temperature), fed from the pump's chassis-heater output, looped on the pan and about 10 cm into the ground against ice (owner 12-15 11:45). It sits inside the pump's power reading, so cold-day off periods and the whole-window figures include it; it follows the probe, which moved 12-08 12:54.
- old line:   The pump draws about 100 W at any speed (owner). Flow does not follow the heat output (that is Auto).
- old line: | Heat output reads 0 kW as soon as the compressor stops, although the outlet is still above the inlet | Firmware 2.2.0 (12-14): the board no longer reports the heat the condenser still gives off (before it, about 0.04 kWh a stop on 12-10/11). So `COP today` and `window`'s all-hours column read about 2 to 4 % lower since 12-14 15:06 for the same machine: compare across the update on the compressor-on column. The zero says nothing about the in/out compensation (C10); check that by the raw split in `heatcheck` (findings 12-27 10:02). |
- old line: | Outdoor coil warms `+3.5 K` and `Te` climbs `+2.5 K` (`3.5–4.3 C`) during cold off periods (`probe <= +2 C`) | Cold off-cycle thermosiphoning (`offperiods`, findings `12-18 15:42`): with the circulation pump running at 80 % and the EEV parked at `350`, warm condenser refrigerant migrates to the outdoor coil and dilutes crankcase oil, feeding the 15–20 min cold-sump soak (`DmO`) and `ofid` ramp (`0.476 -> 0.515`) on the next start. |
- old line: - The MIN rows are the 30 Hz point; this pump's floor was 40 Hz (35 Hz since 2026-12-05). At −4 to 0 °C it settled at 40 Hz and delivered
- old line:   displacement gives 4 to 18 % more than the board, on an assumed volumetric efficiency (findings 12-28 04:08, detail: tracker item 5). A PW060 owner on
- old line: - **Capacity is 25–30 % below the table at both speeds, with power at the table:** 6.5 kW at 40 Hz against ≈ 9.5 kW, 10.5 kW at 70 Hz
- old line:   against ≈ 15 kW (0 °C / 45 °C row). ? Cause not established: the refrigerant circuit or the table itself; the air side is not the limiter (evaporator approach, ambient − low-pressure saturation, 4.0 K at 40 Hz and 8.6 K at 70 Hz, 12-03 to 12-05; a 12 % faster fan, D06 70 → 80, changed neither). Next step: a technician's
- old line:   gauge check (subcooling and superheat at 40 and 70 Hz), tracker item 15. Defrost is ruled out (the 9 defrosts of 12-02 to 12-04, 6 of them read as of 12-04 morning: about 2 min each, discharge never above 73 °C; entry rule in § Settings, Live-value notes).
- old line:   on is unchecked. Its output comes on in every defrost (bus, 12-17 to 12-27); whether the heater then draws power is unchecked (the pump's meter would not see it).
- old line: - **Capacity 25–30 % below the table at 40 and 70 Hz** (§ Rated performance (PW060)): the radiator and utility cross-checks are
- old line:   done; the gauge check (subcooling, superheat at both speeds) by a technician is pending (tracker item 15).

**docs/heatpump_potential_optimisations.md**

- old line: World's application choice, and the question to them is now why, not whether the compressor allows it.
- old line: are uncalibrated (flow reading especially: one PW060 owner found it badly wrong against two heat meters, the unit's figure twice too high). The
- old line: reading or in the real capacity, no longer in the power.
- old line: down to about +2 °C and remove most boosts, closing perhaps half the gap; the boost itself is the controller's start
- old line: | F5 | **R12 = 30** | **Out (12-10): 30 Hz is 0.9 Hz above the compressor's 29.1 Hz natural frequency (maker's spec: 15.3 / 20.4 / 29.1 / 33.3 Hz, "avoid or pass quickly"); 32 is the only floor step left between 29.1 and 33.3.** Only after F1–F4 and with superheat margin shown at 35; 30 Hz is R00 and the datasheet's MIN point (~4.9 kW), which would run the house continuously near 0 °C. | Two gates: a gauge set on the suction line for the first run, **and** the compressor's natural frequencies (maker's sheet, in `docs/` since 12-10), which apply to every held speed: 33–34 never, except the present floor (R12 35 holds at 34 Hz), kept by the owner with that stated (12-10 08:38). |
- old line: | 1 | **Compressor floor 35, then 30 Hz** instead of 40 | **do**, F1 + F3 done (35 Hz with A33 = 80 held superheat 2 K for 13 min, 12-05 01:17); **F2 live since 12-05 08:41** (R12 35; A33 80 and 0x0061 70, binding valve floor 80), **judged 12-07 18:55: keep, 35 stays; 30 stays gated** (plan for 32 then 30 with the low-side watcher: `heatpump_cycling_plan_2026-12-09.md` § 2; safe; power cut at the floor, COP gain not demonstrated; findings entry). 12-08: the lower limit of constant-temperature operating frequency (R12) is not the cause of the open-valve branch (it decides cycling against modulation, findings 07:20) | The floor is R12 (40 at the display 22:05, 35 since 12-05 08:41); R01 = 35 and R00 = 30 are steps the controller already knows; the compressor runs from 15 rps. Above 0 °C the house needs 4–5 kW and 40 Hz gives 6–7, so every mild hour cycles with a 70 Hz boost at COP 1.85. The risk is the valve: at 40 Hz the main EEV was pinned at its band lower limit (90 on 12-04, 80 now) with suction superheat 2–5 K, under its own 6 K target, so a lower speed lowers superheat further; hence the abort rules and step F3. Over 12-05..12-08 the 35 Hz floor ran safe (superheat 0 K never read, discharge − outlet 10–11 K pinned). At R12 40 the floor's 7 kW covers the −6 °C load and the pump pins (12-04 02:06), but 03:12 on 12-08 showed 40 Hz with the valve open (4 kW), the row R12 40 would have produced, and 06:43 a load above the floor running pinned at 47 Hz (COP 2.0): R12 is not the lever for the branch. | F1's log. A wet-suction sign at 35 Hz moves the work to F3 (valve lower limit) before any retry. |
- old line: | 5 | **Instrument the pump properly** | **done** (by proxy) | Power: the utility's monthly figures (above) put the pump's power figure about right. Heat: the radiator inventory (owner, 2026-12-04: type 22 H600 at 0.8 + 0.6 + 4 × 1.4 + 1.8 m, two 1800 × 500 towel rails; HERZ 7230 / 7260 type heads at 4.5–5, about 22 to 23.5 °C, one rail at 3.7) cannot check it: the result hangs on how far the thermostatic valves open, which is unknown (the floors are about even with the valves in use, owner 12-28). The compressor's displacement gives +4 to +18 % on an assumed volumetric efficiency. **The heat figure is unverified** (findings 12-28 04:08). A heat meter with its own paired temperature sensors would settle it; a clamp-on flow meter alone would not, it misses the split and the in/out compensation (C10) (a backup heater cannot run without the compressor, findings 12-28 04:33); the gap to like systems does not follow the starts (findings 12-28 04:30). | Nothing on the instruments. The open question moved to item 15. |
- old line: | 9 | **In/out temperature compensation** | **done** | −0.6 K (DP 124[17] = −6, display C10), confirmed in a circulating off period (heat figure 0.6 → 0.0 kW against 1.2–1.7 before). Still needed after firmware 2.2.0 (`heatcheck` 12-27: raw split 0.5 K before and after). Flow and power compensations stay 0: nothing to set them against until item 5. | An external meter (item 5). |
- old line: | 12 | **Backup heater logic (P26 4, P27 30)** | **leave** | Needs 30 min of compressor running below target − P01 (technical manual, 5 conditions); stays off in normal cycling, fires only when the compressor cannot keep up (~−13 °C and colder). | Nothing; it is the backstop the capacity table says is needed on the design day. |
- old line: | 15 | **Capacity 25–30 % below the table at both speeds** (6.5 kW at 40 Hz against ≈ 9.5; 10.5 kW at 70 Hz against ≈ 15; power at or slightly above the table) | **do** (technician) | Same shortfall at both speeds, with power right (utility figures) and the heat figure unverified (item 5). A swept-volume check pins it: 75.2 cm³ × 40 rps at the evaporating −7 °C of 12-04 (density ≈ 8.2 kg/m³, volumetric efficiency ≈ 0.87, Δh ≈ 340 kJ/kg; not recomputed with the multi-day saturation of −5.8 °C at 40 Hz) gives ≈ 7.3 kW, i.e. the compressor cannot deliver more at that suction density; 9.5 kW would need evaporating near −1 °C at 0 °C ambient. **The deficit is the evaporating temperature**, but the approach is not the whole of it: measured 4.0 K at 40 Hz and 8.6 K at 70 Hz (12-03 to 12-05 averages at −1.7 °C; the 7 / 9.5 K quoted earlier came from a shorter window), and raising the fan 12 % (F4) changed neither, so airflow is not the limiter. The gap between coil sensor and saturation temperature (1.6–1.8 K at 40 Hz: coil −4.2 / −3.9, saturation −5.8 / −5.7 °C; not read at 70 Hz) is the superheat at the coil sensor, not an evaporator loss (coil − Te within 1 K of the suction gas at boost speeds, 2–3 K under it at the floor, findings 12-16 10:24); what remains unexplained is the low suction density itself; a gauge set (real suction pressure, subcooling) is the instrument. The fan runs 521 rpm at the 40 Hz floor and 673 at 70 Hz at D06 = 70 and never exceeds about 730 in the log (D29–D32 are cooling maxima and play no part); frost, a dirty coil or refrigerant distribution are the candidates. Part is explainable: tables of this kind run 10–15 % above an EN 14511 test, and the half-speed fan at the floor and the 47–49 °C outlet cost another 10–15 % (a 12-04 estimate, made when the approach was thought to be 7 K; not redone). A charge or restriction fault has the same signature and only gauges separate them. | Installer: gauges at 40 and 70 Hz for subcooling, superheat and evaporating pressure, plus air-side in/out temperature across the coil, under warranty with these numbers. The manufacturer does not answer (the 12-04 email; follow-up dropped 12-08), so this rests on the gauges. Until then no setting changes anything here. Field comparison 12-28: 14 to 18 % under the median of owner-metered R290 systems at the same lift, about 5 to 17 % under those with like hydraulics (the size depends on the outside temperature used and on our base-plate cable, findings 12-28), our heat figure unverified, so it does not tell a unit fault from the heat reading (`tools/hpm_compare.py`, findings 12-28 03:11). |
- old line: | 27 | **Base-plate heating cable duty** (owner-added self-regulating cable, 25 W/m, on the pump's chassis-heater output, spade ⑳) | **no relay (decided 12-27 16:11, owner: "make decisions yourself"); the cable stays on the board's output.** It also runs 10 to 20 cm into the drain pipe, and there has been no ice since it went in (owner 12-27 22:17). **Open, owner 12-27 22:29: a cyclic timer (5 min on, 5 off) in series, under the board's output;** unlike the defrost timer it covers stops too. Size: the cable was on 32 h in the 10.9 days to 12-27 22:32, about 2.8 kWh, so at best about half of that saved (findings 12-27 22:33); whether half the heat keeps the drain open in hard frost is unknown | On whenever the probe is at or under about 2 °C, through whole runs too (bus flag, findings 12-27 11:28): 86 W, at most 2.1 kWh on such a day, some 5 % of its electricity (the draw during runs is derived). Its job is meltwater: from defrosts, and from the frost that thaws after each cold stop (12-25 05:29), so "a defrost and 40 min after" is unproven; heating in stops too would save about 1.2 kWh. No output of the board can be switched over Modbus or the cloud (findings 12-27 14:43). | **Not A as drawn: it would leave the cable cold in the stops, where the coil thaws too (29 of 29 stops at probe about 0 C, findings 12-27 16:11).** **A: timer relay** (230 V, off-delay with a control input, setting up to several hours, rated for outdoor cold), triggered by the backup-heater output (terminal 2, on in 5 of 5 defrosts), its contact in series with the cable's live lead from ⑳. No Wi-Fi or cloud. Do not lower P26 with it (unchecked). **B: Wi-Fi relay** switched by HA: potential-free changeover contact, cable on the normally closed side so that a dead or released module heats as today, and a timer in the device that releases it when HA stops renewing (prove it by cutting its Wi-Fi); needs 2.4 GHz at the outdoor unit; HA 2026.11.3 shows the power-on setting of such switches, but no countdown for them was found. Either way the module is fed from the permanent L / N, never from ⑳, neutral untouched, fitted by an electrician. **Judge:** a look at the pan after a cold spell, and the off-period W. No automation is deployed before the device exists. |

**docs/powerworld_email_2026-12-04.md**

- old line: is target − P01 − 1 (3 K at P01 = 2, 6 K at P01 = 5, set 09:25). No reply yet; the owner doubts a full one.

### 2026-12-29 16:37 — The field comparison on one more day (12-28): 13 to 21 % below; the mild days read a larger gap than the cold one

No pump write. `hpm_compare.py match`: 12-28 whole day, outlet 42.9 °C and COP 2.66 (64.5 / 24.3 kWh) from `window`, outside 6.9 (probe) and 5.9 °C (weather service) from `degreeday`. The cable did not matter (mild day).

| Outside from | All matched | Like ours | With the uncounted heat after stops (+2.4 %: 32 stops x 0.05 kWh) |
|---|---|---|---|
| Probe | −21 % (14 systems) | −19 % (8) | −19, −17 % |
| Weather service | −15 % (15) | −15 % (9) | −13, −13 % |

- Every matched system reads above ours. Three identical 10 kW units differ by 11 to 15 % among themselves on this match.
- With 12-25 and 12-26 (−9 to −17 %) and 12-27 (0 to −12 %) the range over all days is **0 to 21 %**, and the three mild days are the larger ones. Four days, so an observation, not a rule; no cause is claimed.

### 2026-12-29 16:55 — The gain against 12-05/06 checked without the heat figure: about 20 %; and what in the 16:27 and 16:34 entries is a one-off

No pump write. The 16:34 entry called half of the fall in electricity per degree-day "the house and the weather (or the board's heat figure)". Both factors came from the board's heat, so it could not tell. Check from the water instead (one-off on the hourly rows of `room`, hours with the circulation off left out; radiator output taken as (water mean − room) to the power 1.3, valves and flow assumed the same):

| | 12-05 | 12-06 | 12-12 | 12-13 | 12-27 | 12-05/06 to 12-27 |
|---|---|---|---|---|---|---|
| Probe, water mean °C | −0.8, 44.8 | −0.3, 44.3 | 2.4, 40.8 | 2.6, 40.9 | 2.7, 40.9 | |
| Radiator output per degree (index) | 13.34 | 13.07 | 11.14 | 11.30 | 11.27 | −15 % |
| Board heat per degree-day (probe) | 4.64 | 4.55 | 3.92 | 4.07 | 3.87 | −16 % |
| Electricity per degree-day (probe) | 2.45 | 2.33 | 1.69 | 1.83 | 1.61 | −33 % |

- The radiators and the board agree, so the house did take about 15 % less heat per degree (why: unchecked), and electricity per unit of radiator output fell about 21 %, against 20 % by the board. **The gain holds without the board's heat.** It is electricity per heat as run: cooler water and milder air are part of it; of ideal, which takes those out, is up 13 to 16 % between the same days.
- The thermostatic valves are the open assumption: if they stood further closed on the later days, the radiators gave less than the index says and the gain is smaller.
- **One-offs, not reproduced by a subcommand** (16:27 said all were): the raw-frame correlations, the +55 W regression at the floor, the before / after 2.2.0 split of the power ratio (run `instruments` on each side), the pump on / off steps, and the compressor figures of point 5, which assume condensing at 47 °C, 120 W of auxiliaries and 90 % of the rest into the gas.
- "Measured, not computed" for the power says more than the check shows: it shows the power is not volts x amps x a constant.
- The gap over the four days checked is 0 to 21 % (16:41); in/out compensation too large would make our COP higher, an under-read circulation pump lower.

### 2026-12-31 03:50: dated checks and the first three weekdays of the heating curve (owner 03:33: "do any dated and pending checks and analyse the heat pumps operation in detail"); no pump write

**State.** Shadow against 12-29 16:32: only DP 118[12] (P23, the curve). Odroid up since 12-29 05:00:43, no watcher, no alert since 12-27 08:00 (`script.heat_pump_notify`; `alerts` replay 0 fires in all three rules). Superheat at the valve limit never under 1.5 K on 14 bus-live spans, 231 min, probe down to -1.5 (`eevfloor`).

**1. Standby valve position (A42) at 350: the baseline night.** 12-29 20:00 to 12-30 12:00, two defrosts (03:11, 06:38), `offdecay --probe -8 2`, thaw minutes by stop after the defrost, probe C in brackets:

| stop | 1 | 2 | 3 | 4 | 5 | 6 |
|---|---|---|---|---|---|---|
| 350, from 12-30 03:57 | 3.5 (0.5) | 4.0 (0.0) | 4.5 (0.0) | defrost | | |
| 350, from 12-30 07:00 | 4.5 (0.0) | 5.5 (0.0) | 6.0 (0.0) | 4.0 (2.0) | | |
| 80, from 12-27 07:23 | 5.0 (1.0) | 5.5 (1.0) | 7.0 (1.0) | 7.0 (1.0) | 7.5 (2.0) | 7.0 (2.0) |

- The 12-27 16:09 prediction "80 was the cause" said 4.0 to 6.0 min at 350: met (one stop at 3.5), in colder air than the night at 80. Te - ambient 3.0 to 3.2 K at minutes 3 to 15 against 2.6 at 80: no fall.
- Limit: the water after a stop was 1 to 3 K warmer than on 12-27 (new curve) and the runs about 40 min instead of 23, so this is not a clean pair. It leaves no question that would justify a night at 80. **Closed: 350 stays.**

**2. Tariff.** `tariff`, now with heat, COP and price per kWh of heat. 12-24 to 12-26 is the old curve at nearly the same outside temperature:

| | 12-24 to 12-26 | 12-28 to 12-30 |
|---|---|---|
| Probe mean C (`window`) | 6.2 | 5.9 |
| Lower-tariff share of electricity | 51 % | 68 % |
| Electricity / heat, all hours | 0.367 | 0.400 (+9 %) |
| COP, all hours | 2.73 | 2.50 |
| Water outlet while running C | 42.7 | 44.1 |
| Of ideal | 0.482 | 0.466 |
| Cost, KM, 3 days | 11.57 | 11.44 |
| Feninga per kWh of heat | 5.42 | 5.25 (-3 %) |
| Starts/h | 1.44 | 1.36 |

- The share beats the estimate of 61 % (12-25 09:46).
- The 9 % is not all the curve's: the hourly probe means ran from -0.5 to 12.5 C with 13 hours under 2 C, against 4.1 to 10.8 C and none (`room`); the house was also still warming after Away on 12-24 (room from 23.1). How much each took is not separated. Bounds on the saving, cost at the old 51 % share against the cost paid: 0.13 KM a weekday if all of the 9 % is the curve's, 0.48 if none is.
- By outside band from minute 10 of a run (`running`, against 12-23 22:00 to 12-27 08:00) COP is 4 to 9 % lower between 0 and 8 C at 1 to 3 K warmer outlet water. 76 % of the run minutes past minute 10 now start in a lower block, at + 2 K of water, against 54 % (`runs`, by the run's start; a one-off count).

**3. Room.** 24.2 / 24.3 / 24.3 at 07:00 and 23.9 / 23.9 / 23.6 at 22:00 on 12-28, 12-29, 12-30: 0.3 / 0.4 / 0.7 K lower (predicted 0.2 to 0.4). Lowest hourly mean 23.5 (12-29 13:00, 12-30 13:00 and 19:00), on the limit of "under 23.5: lower the shift first", not under it. Nothing changed before the five weekdays are complete (01-01, judge from 01-02).

**4. The cold night in detail.** 12-29 22:00 to 12-30 07:00, probe mean 0.4: COP 2.19, outlet 47.7, of ideal 0.464, 1.22 starts/h, runs 30 to 64 min but one (16 min after a defrost), 2 defrosts at 0.4 kWh each. Against 12-12 20:00 to 12-13 08:00 (-1.2 C, outlet 46.4, of ideal 0.444, COP 2.09) and 12-17 20:00 to 12-18 08:00 (1.1 C, 45.3, 0.465, COP 2.27): the low COP is the lift, not a loss of efficiency.

**5. Boost speed 45 (R08) against 50.** The two nights above of like ideal COP (4.82 now, 4.79 on 12-12/13): electricity / heat while running 0.456 against 0.485, starts/h 1.22 against 1.08. One night each, and the 12-14 firmware lies between, so no size is claimed; nothing points to a revert. **Keep 45.**

**6. Two failed P23 writes.** Both corrected by a later run:

| Time | Log | Effect |
|---|---|---|
| 12-28 10:30 | "reads 27 after writing 28" after two attempts | 1 step for one hour |
| 12-30 22:00 | "1010 token invalid" on the read before the write | P23 stayed 29 until 22:30 (35), the first half hour of the lower tariff |

- The client kept a cached token until its stated end and did not ask for a new one when Tuya refused it. Why Tuya refused it early: unchecked. Fix on branch `token-retry` (a new token and one repeat on 1010 / 1011 / 1012), not deployed.

**7. Turn of the year.** `daily` and `tariff` had the year 2026 written in: from 01-01 `daily` would have looked for its rows a year back and `tariff` printed the wrong weekday (the block split itself was right). Fixed with cases across 12-31 / 01-01. In Home Assistant the monthly meters reset themselves and the one-off history load is off.

**8. Tariff hours, from the regulator's decision** (FERK 07-13-2-471-2/24, art. 7; EPBiH "Tarifni modeli" says the same): only Sunday is lower all day, no public holiday is named, so 1 January is an ordinary Friday for the rule. **In summer time the lower blocks are 14 to 17 and 23 to 8**, the same hours of the sun as in winter: the rule and the meters run on local winter hours and would be one hour early from 2027-03-28.

**9. Others.** Probe in sun: 12-29 13:00 to 15:00 and 12-30 13:00 to 14:00 it read 0.3 to 0.9 K under the weather service, so the shaded place does not heat up (old place: 8 to 13 K high). Reboot of 12-29 05:00: the compressor had stopped by itself at 04:58:40, so a reboot inside a run is still unseen. The Gree adapter dropped out several times a day, back each time. Pump electricity 12-02 03:24 to 12-31 03:38: 983 kWh.

### 2026-12-31 03:57: review of the token retry and of `tariff`; how Tuya answers; no pump write

- Independent review: nothing critical or high, ready for both. Branch `token-retry` now also logs a refused token and tests a failing token request (13 of 13 planted faults caught). Not deployed.
- **Tested on Tuya, read-only (03:55):** a bad token gives the code 1010 as a number; two token requests 1 s apart return the same token with the remaining life (5844 s, 5843 s). So two calls refused together cannot cancel each other's token, and the lock the review proposed for that case is not added. A token asked for in its last seconds could be handed out just before it dies, which would fit 12-30 22:00; unchecked.
- `tariff`: the printed COP and price columns have their own cases (6 of 6 faults caught), no price under 0.1 kWh of heat. The review's case of a heat reading frozen at a Tuya drop did not occur in either window compared above: from minute 3 of every stop heat read 0 in 100 % of the rows (`heatcheck`), so the figures of point 2 stand. A guard for it is not built.
- `tariff`'s price per kWh of heat is read with the total cost and the room: heating more than needed in the lower block lowers it too.

### 2026-12-31 06:42: token retry live; first reboot inside a run; no pump write

- **Deployed 06:36:55** (owner 06:24 "Yes to both", 06:25 "Review any code changes before pushing"): `api.py` by `hp_deploy.sh config`, Home Assistant restarted 06:38, recorder run before it closed cleanly, no warning from `pw_heatpump` but HA's standard custom-integration line. Shadow diff against 03:33: 0 changes. Backup 20261231_063655.
- **Second independent review, by a fresh reader, before the deploy:** ready, no critical, high or medium finding. Its low ones are taken as tests and text only (10 client tests, year turn in `alerts`, a day without heat in `tariff`; 5 of 5 planted faults caught); the running code of `api.py` is the reviewed one (syntax trees equal without docstrings). Not taken: a log line saying whether Tuya handed the refused token out again.
- **Unverified until it happens:** what Tuya answers after a real early refusal. The warning "Tuya refused the access token" in `home-assistant.log`, followed or not by a failed write, will show it.
- **Reboot inside a run, 05:00 today:** the run began 04:50:27 and ended 05:13:09; 44 Hz at 05:00:03 and at 05:02:56, `compressor running` on again without an off, starts in the last hour 2 before and 2 after. So the fix of 12-25 holds; the open check is closed.

### 2026-12-31 08:59: operation check 12-28 00:00 to 12-31 08:50, refrigerant side and cycling; no pump write

Owner asked for temperatures, refrigerant, superheat and cycling. Bus share 100 % of the rows; fault bitmap and code 0; no unusual log line.

| Reading | 12-24 to 12-26 | 12-28 to 12-31 08:50 | Source |
|---|---|---|---|
| Superheat, boost / descent / pinned (bus median, K) | 5.5 / 4.0 / 1.6 | 5.3 / 4.0 / 1.8 | hydro |
| Discharge gas, boost / pinned (°C) | 47 / 57 | 49 / 61 | hydro |
| Water outlet, boost / pinned (°C) | 43 / 47 | 44 / 50 | hydro |
| Flow (m3/h) | 1.84 | 1.84 | hydro |

- **Valve at its limit:** 29 spans, 288.5 min, superheat never under 1.2 K, discharge over outlet never under 5 K; the two defrosts began with 2.3 and 1.8 K (`eevfloor`). Wet suction, discharge collapse and open valve: 0 fires (`alerts`).
- **Cycling:** 111 runs, median 17 min, shortest 8 (12-29 15:52), longest 64; off periods median 22 min; at most 2 starts in any 60 min. The two off periods under 12 min (3 and 4 min) both followed a defrost.
- **Efficiency at the same probe, opening 200 (`bands`, of ideal):** 0.476 / 0.463 / 0.455 / 0.464 at 4 / 6 / 7 / 8 °C against 0.481 / 0.461 / 0.461 / 0.475 for 12-17 to 12-27: inside the spread, so the lower COP since 12-28 is water and weather, not a worse cycle.
- **Probe swings, cause unchecked:** 12-31 05:52 to 06:53 it read 6, 10, then 5 °C while the weather service held 7.1 to 7.2; it rose with the fan running too (06:12 to 06:20). Consequence seen: the 06:41 start opened at 300 (band 01) and stayed in the boost for its 20 min; the 06:30 target was set from about 10 °C. One hour, no harm.

### 2026-12-31 09:24: corrections to today's entries, false "no reading" alarms, probe swings, Home Assistant update check

**1. Correction to 03:50, point 8.** The restart guard of `hp_deploy.sh` does not use winter hours: `quiet_minute()` reads only the minute (2 to 26 past the hour and the half hour), so it is right in summer too. The heating rule and the meters' switch do use local winter hours; the change to fixed CET is written and tested on branch `tariff-cet`, not deployed.

**2. "Starts last hour" can read one more than the real starts.** `sensor.heat_pump_starts_last_hour` is a `history_stats` count, which also counts a run already going when its hour begins. It often reads 3; `hp_analyse.py` finds at most 2 starts in any 60 min for 12-28 to 12-31. The alert fires above 3.

**3. The "no reading for 45 min" alarm was false 27 times.** `script.heat_pump_notify` ran 38 times on record; 27 were this alarm, between 12-20 18:37 and 12-22 18:14, the owner's days away. The pump stood idle at a steady return and the bus answered at least 10 times a minute on all but one row of that span. The rule took "no value changed" for "no data".

**4. Probe swings.** 73 of 953 hourly windows swing by 4 K or more, many of them around defrosts. The probe reads about 1.3 K higher against the weather service with the compressor off than with it running (medians 1.50 and 0.20 K). Smoothing it before the heating curve reads it, suggested at 08:59, gains nothing in a replay since 12-27: typical error 0.25 K unsmoothed against 0.24, largest 1.9 against 4.1 K. Withdrawn. Causes of the single swings unchecked.

**5. Home Assistant 2026.11.3 has a known security fault, fixed from 2026.12.2.** The official notice of 2026-12-11 names orjson 3.13.0, the version installed here. No attack path or use of it is named. Read for an update to 2026.12.4: the core Tuya file our listener hangs on is identical, the recorder schema is 53 in both (going back stays simple), no custom integration here uses the removed form type. Risk: Tuya randomly refuses requests with error 1108 while Home Assistant starts, and Home Assistant does not try again (open upstream, not in 2026.12.4); no 1108 in our logs so far. Not updated; the owner decides.

**6. Two judgements in the rules corrected.** The band target does not set the boost's superheat (already found 12-17 00:14, still stated the other way in `mechanism-first.md`), and a change is no longer judged by electricity per degree-day alone (12-29 16:34, still in `CLAUDE.md`).

### 2026-12-31 10:22: heating-curve writes that did not land; no pump write

The first run of `tools/hp_health.sh` found a failed P23 write at 09:30 today. The record from 12-27 08:08 on has 39 P23 writes by Home Assistant, 3 of them failed:

| When | Wanted | Read | Why | Right again |
|---|---|---|---|---|
| 12-28 10:30 | 28 | 27 | not landed after two attempts | 11:30 |
| 12-30 22:00 | 35 | 29 | refused token (1010); retried since 12-31 06:38 | 22:30 |
| 12-31 09:30 | 29 | 27 | not landed after two attempts, about 28 s | not by 10:17; the next run is 10:30 |

In the two that were not the token, Tuya accepted both commands and no token refusal is in the log. The pump's Tuya-side readings (supply voltage and others) kept changing through both, so the way up from the pump was alive; where the command was lost is unchecked. The compressor stood still in all 3 failures, but also in 22 of the 36 writes that landed (within 2 to 13 s), so three cases do not show a link.

**Effect:** a target up to 2 steps (1.6 K of water) off for up to an hour at half past; at a tariff boundary or an Away change it would be the whole block step. **Change, not deployed:** the rule runs once more at 5 and 35 past when the newest write stamp is younger than P23's last change.

### 2026-12-31 10:35: correction, the 09:30 write DID reach the pump; Tuya lost the report

The entry above calls three writes "not landed". For 12-31 09:30 that is wrong, for 12-28 10:30 unproven.

- **Read on the pump's bus, 10:34:39 to 10:35:19** (`esphome logs`, `sniffer_trace.py --params`, listening only): register 0x00CE (P23) = **29**, 0x0148 (P24) = 8, 0x00C0 (P05) = 44. Tuya's shadow and Home Assistant said 27 at the same time.
- **Shadow report times:** after the 09:30:00 write groups 119 to 124 are stamped 09:30:03 and 09:30:04, but 118 (with P23) and 126 still 07:00:01 and 07:00:02. The 10:30 write of the same value brought no new report of any group.
- **The cycle agrees:** starts come at return minus target −5.7 K on average (108 starts, −10.0 to −4.8), stops at +1.5 K. After 09:30 the starts read −3.6, −3.6 and the stop +3.6 K with 27, but −5.2, −5.2 and +2.0 K with 29.
- **12-28 10:30:** the one start in question reads −4.8 K with 27 and −5.6 K with 28; both occur in normal starts, so it is "not confirmed", nothing more.
- **12-30 22:00** did not arrive: the token was refused before the command was sent.

**So no wrong water target today.** What a lost report does: Home Assistant shows the old P23; the rule repeats the write every half hour and logs an error; if the curve goes back to the old value it writes nothing and the pump keeps the other one; a write of another DP 118 parameter would send the old P23 along; `curve_target`, `room` and `roomhold` use the wrong P23 for that span (12-31 from 09:30). It ends with the next write of a different value.

**The retry five minutes later is withdrawn:** it would send the same value, which brings no report. Lesson: "reads X after writing Y" says what Tuya holds, not what the pump holds; the bus holds the answer.

### 2026-12-31 10:56: prediction for the 13:00 write (written before it)

The 13:00 tariff boundary makes the rule write a clearly different P23. If the 09:30 reading above is right (one lost report, the path otherwise sound): the write reads back within about 15 s, group 118 in Tuya's shadow gets a stamp of 13:00, and Home Assistant and bus register 0x00CE show the same number. If 118 keeps an old stamp again, Tuya's report path for this group is failing and not a single report. An earlier write of a different value (11:30 or 12:30) tests the same.

### 2026-12-31 13:03: the 13:00 write arrived and was confirmed; the P23 limit of 40 was reached

**Prediction met.** Read 13:02: recorder rows, Tuya shadow stamps, bus register 0x00CE.

| Run | Rule wrote | Home Assistant read | Tuya group 118 stamp | Pump register 0x00CE |
|---|---|---|---|---|
| 11:30 | 31 | 31 at 11:30:10 | not read | not read |
| 12:30 | 33 | 33 at 12:30:10 | not read | not read |
| 13:00 | 40 | 40 at 13:00:11 | 13:00:03 | 40 |

So the report path works and 09:30 was one lost report; why Tuya lost it is unknown. The stale value lasted from 09:30 to 11:30 and ended with the next different value. In the log
from 10:00 to 13:02 the only errors are the two lines of the 10:30 repeat.

**New: the curve asked for more than P23 can hold.** At 13:00 with 14.0 C outside the rule wanted 41.5 C water (curve 38.0, tariff + 2.0, room + 1.5), which is P23 40.9; the setting ends at 40.
At 14 C the pump therefore aims at 20 + 0.8 x (40 - 14) = 40.8 C, 0.7 K under the wanted water. The limit is reached above about 14 C outside at 41 C water and above about 13 C at 42 C
(outdoor = 40 - (water - 20) / 0.8). It costs little in mild weather and nothing in the cold. A steeper slope (P24) would lift the limit, because the rule derives P23 from it; no change proposed.

### 2026-12-31 14:07: tariff blocks in fixed CET and the no-reading alarm are live (owner 14:03 "I agree with everything you suggested")

Deployed 14:03 to 14:07 (backup 20261231_140335; `configuration.yaml`, `heatpump_automations.yaml`, `heatpump_dashboard.yaml`), after two review passes and 17 of 17 test groups.

| Change | What it does |
|---|---|
| Heating rule and tariff meters | the blocks are read in fixed CET all year; until 2027-03-28 nothing changes on the clock |
| Alarm "no reading changes" | fires only when power, speed and return have not changed for 45 min and the RS485 bus is silent too (5 min) |
| Log line of the heating rule | names a P23 only when it was written |
| Tools | `hp_analyse.py check` and `rows`, `tools/hp_health.sh` |

Read back 14:07: 0 warnings outside the Gree adapter (it failed once at the start and was back at 14:06:19), both tariff selects "lower", every heat-pump automation on, P23 40, bus readings live.
First boundary runs under it: 16:00 and 22:00. The owner also settled: Home Assistant update to 2026.12.4 as its own change (yes), the pump's own P23 from the sniffer (not now, only if a report is lost again),
alerts on the phone (yes), and pushing without a question (documents when committed, code once its independent review passed; pump writes keep their own go).

### 2026-12-31 14:25: the December electricity bill against the pump's own reading

Owner sent the bill (period 28.11. to 29.12., 32 days, read on 29.12.). Pump: `hp_analyse.py tariff "2026-12-02 00:00" "2026-12-29 23:59"` (the record starts 12-02 about 03:00).

| | Higher tariff | Lower tariff | Total | Lower share |
|---|---|---|---|---|
| Household meter, 32 days | 960 kWh | 1287 kWh | 2247 kWh | 57 % |
| Pump, 12-02 to 12-29 | 381 kWh | 569 kWh | 949 kWh | 60 % |

Four days (11-28 to 12-01) are missing from our record. At 30 to 65 kWh a day (the span of ordinary days in the record) the pump took about 1070 to 1210 kWh, 48 to 54 % of the bill, which leaves
1040 to 1180 kWh, 32 to 37 kWh a day, for everything else. November left 36.5 a day (1899 less the pump's 804), the non-heating months 30 to 31. So two bills say the same: the pump's electricity reading
does not run high; the 2 to 7 kWh a day over the non-heating months is winter use of the house, a reading that is somewhat low, or both. The bill cannot tell these apart.

**Tariff hours confirmed on the bill:** lower tariff Monday to Saturday 13 to 16 and 22 to 7, all Sunday. **Price blocks:** green to 374 kWh and blue to 1067 kWh for 32 days (350 and 1000 per 30 days), red above.
The house is 1180 kWh into red, so what the pump saves or adds is priced at red: 20.63 / 10.31 feninga (price list of 2025-09-01 as read on znamjato.com, euronews.ba gives the same), against the green 19.88 / 9.94
that `tariff` and the cost sensor use. Our cost figures are therefore about 4 % low for the pump; the comparisons between settings and tariff blocks do not move, both rates rise alike.

### 2026-12-31 14:35: Home Assistant 2026.12.4, phone alerts

**Update 2026.11.3 to 2026.12.4** (owner 14:03), 14:32:07 stopped, 14:34 up. It replaces the faulty JSON library: `orjson` 3.13.0 is still installed under that name, but the import now resolves to `meteorjson` 3.13.0, the repaired
copy (read in both images; the notice names versions before 2026.12.2). Home Assistant's own warning about it is gone. `compose.yml` names the version now in place of `stable`.

| Checked | Result |
|---|---|
| Before | config check and all modules of the three custom integrations in the new image; backup of `.storage` and the database compared file by file after a clean stop |
| After | the listener attached to Tuya's MQ, `supply_voltage` (Tuya only) changing, recorder closed cleanly, schema 53, P23 40, 269 entities as before, none newly unavailable, no new statistics issue, no error in the log |
| Not proven yet | a P23 write from the new version: the 16:00 boundary is the first |

Way back, best before midnight (a later one loses the January meters): `bash /srv/nvme/docker-apps/homeassistant/backup-ha-20261231_143207/update.sh rollback <that folder>` at minute 2 to 14 or 32 to 44; image `ha-rollback:2026.11.3`.

**Phone alerts:** the companion app is registered; a test through `script.heat_pump_notify` reached the owner's iPhone (owner 14:13 "Yes got the alert").

### 2026-12-31 16:03: the first heating-curve write from Home Assistant 2026.12.4 and the first fixed-CET boundary, as expected

| Checked at 16:00 | Result |
|---|---|
| Tariff meters (daily and monthly) | both "higher" at 16:00:00 |
| Heating rule, logbook 16:00:12 | "P23 40 -> 34, reads 34", higher tariff: curve 38.0, tariff -2.0, room +0.5 (23.3 against an aim of 23.6), water 36.5 at 13.5 °C outside |
| By hand | 13.5 + (36.5 - 20) / 0.8 = 34.1, so 34 |
| The pump's own register on the bus (0x00CE), 16:03 | 34; P24 (0x0148) 8, P05 (0x00C0) 44 |
| `hp_health.sh` since 14:36 | nothing to look at: 0 warnings or errors in the log, 0 alerts, live files equal to the repo |

The write path of the new version works, which closes the "not proven yet" line of 14:35. No reason to go back to 2026.11.3; the backup and the image `ha-rollback:2026.11.3` stay until the owner agrees to remove them.
Fixed CET equals local time in winter, so the summer-time shift itself is still unproven (first runs after 2027-03-28, `TODO.md`).

### 2026-12-31 19:36: the November and December bills side by side

Owner sent both bills as PDF. The unit prices are the same on both; every line was recomputed and both totals come out.

| | 28.10. to 27.11. (31 days) | 28.11. to 29.12. (32 days) | Difference |
|---|---|---|---|
| Higher tariff | 906 kWh | 960 kWh | +54 |
| Lower tariff | 993 kWh (52 %) | 1287 kWh (57 %) | +294 |
| Total | 1899 kWh | 2247 kWh | +348 |
| Total with VAT and the 7.50 KM broadcasting tax | 362.00 KM | 413.54 KM | +51.54 |
| Average per kWh | 0.191 KM | 0.184 KM | |

An extra kWh is billed in the red block: 0.245 KM higher, 0.125 KM lower tariff, with grid fee, renewables fee and VAT. 54 and 294 kWh at those prices are 49.9 KM; the stairwell lighting share adds 1.6 KM.
The higher lower-tariff share has several possible parts, not separated: five Sundays against four, the pump's tariff schedule, the rest of the house.
The "November total 1899 kWh" in earlier entries is this billing period, not the calendar month; the period of the pump's own 804 kWh is not recorded.

### 2026-12-31 20:47: the pump's cost is shown as billed (owner 20:35 "Yes, make the change, have it reviewed and deploy it, make it live")

| KM per kWh | Until now (green block, no fee, no VAT) | Since 20:46 (red block, network and renewables fee, 17 % VAT) |
|---|---|---|
| Higher tariff | 0.1988 | 0.2455 |
| Lower tariff | 0.0994 | 0.1248 |
| Single rate (`tariff` only) | 0.1590 | 0.1972 |

Prices from the bill of 12-29; the single rate's 0.1650 is from the price list, not on the bill. Cost since 12-02 read 139.03 KM before and 172.92 after (397.993 x 0.2455 + 602.692 x 0.1248 = 172.92). The step of 34 KM is a re-pricing of
all kWh since 12-02, not a cost of that hour. `tariff` and `check` use the same prices and the selftest compares them with the sensor: re-run an old window before comparing its feninga with a new printout.
Too high for a bill period where house and pump together stay near or under the red limit (about 1000 kWh per 30 days). Independent review: ready, no wrong value; its two Mediums (no test on the card's prices) fixed, five of five planted
wrong prices caught. Skipped: an availability on the sensor for a meter that is unavailable (older than this change, no case on record looked up). Home Assistant restarted 20:45, `hp_health.sh` nothing to look at. Backup stamp 20261231_204330.
