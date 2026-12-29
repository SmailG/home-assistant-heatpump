# Cycling plan, 2026-12-09 (draft 00:40)

**State 2026-12-29:** the restart differential (P01) step (§ 4) is done, 5 since 12-09 08:55. The boost points (§ 5, § 5a) are done, 45 / 65 Hz since 12-16. For the floor (§ 2) only 32 Hz is left, and it probably needs frequency point 1 (R00) at 32 too:
**30 Hz is out**, 0.9 Hz above the compressor's 29.1 Hz natural frequency. The pause (§ 3) is not built. Since 12-28 neither is proposed: starts are not the main cause of the gap to like systems, no change of the restart differential (P01) or added water volume is proposed for the COP (findings 12-28 04:43), and the recommendation is to stay at 35 Hz (findings 12-28 05:52).

Owner's asks (12-09 00:01 to 00:22): "we should really do something about this cycling"; a pause driven by what the house takes rather than
a thermostat; the floor frequency (R12) 35 → 30 Hz defined now with what could be moved against wet suction; a ceiling frequency that follows
the house or an ambient curve. Every write here is the owner's decision; one write a night; the protocol is `.claude/skills/hp-write`.

## 1. The numbers both levers are sized on

Whole windows (`hp_analyse.py window`, `.venv`), demand = kWh heat / hours; floor output = the pinned-phase heat median (`phases`, `runs`).

| outdoor (probe) | demand kW | floor output at 35 Hz | duty | starts/h | source |
|---|---|---|---|---|---|
| +1 (12-08 17:08–22:50, target 42) | 4.0 | 6.4–6.7 | 53 % | 2.1 | findings 12-08 23:30 |
| −1.5 (12-07 16:10–20:47, target 44) | 5.1 | 5.9–6.4 | 78 % | 1.5 | same |
| −5 (12-08 00:04–08:03, target 47–48; not start-aligned, spans the cap and superheat tests) | 6.1 | on-hours mean 6.3 (open-valve branch about 4) | 98 % | 0.25 | window 12-09 00:30 |

The pump cycles when the demand is under the floor output: from about −3 °C upward at 35 Hz. The band is fixed (restart at return = target − 4
with P01 3, stop at target + 2: 6 K of return); with radiators and no buffer the band fills in about 15 min at +1 and empties in 13. The curve
does not touch this (a lower target lowers the radiators' output as much as the demand). What cycling costs at +1: the boost carries 21 % of
the heat at COP 2.1 against 2.5–2.6 at the floor, an estimate of about 4 % of the electricity (`boost%` is the boost share of compressor-on samples), plus 31 starts a day (12-08).

## 2. Floor frequency (R12) 35 → 32 Hz: the change (written for 30, which is out since 12-10)

**Correction 12-28 (findings 05:52): R12 = 32 alone probably changes nothing (≈).** The compressor runs on the frequency points R00 to R11 (30, 35, 40 …), and R12 = 38 left it at 40 on 12-04. A real 32 needs frequency point 1 (R00, DP 119[10]) at 32 too, so step 0a is two factory writes. Expected gain: fewer starts only, 0 to 4 %.

**What it is.** R12, the lower limit of constant-temperature operating frequency, DP 120[2] (`parameter_group_3` index 2), 35 since 12-05 08:41
(40 factory). Range 30–120 Hz, 1 Hz steps (Modbus 0x012B). 30 Hz is also frequency point 1 (R00, DP 119[10]), a step the controller already
lists but has never run here (reference doc § Modbus). The compressor's own range is 900 to 6600 rpm (15 to 110 rps) by the maker's specification.
The only floor step on record (40 → 35, 12-05) went together with the band lower limit 90 → 80, so "R12 alone" is itself untested.

**Expected effect** (heat scaled with frequency at fixed lift, an assumption; the datasheet MIN column reads about 4.9 kW at 30 Hz, tracker F5):
floor output 5.5–5.7 kW. Continuous running from about −3 °C down instead of −5; at +1 the surplus falls from 2.4 to 1.5 kW, runs about 60 %
longer (16 → about 25 min), starts/h about 2.1 → 1.4. It slows cycling everywhere and removes it in a 2 K band of outdoor temperature. The 35 Hz
judgement found no demonstrated COP gain (findings 12-07 18:55); none is predicted here either, `of ideal` says what happened.

**The failure path: wet suction at the limit.** At the floor the main valve sits pinned at the band's lower limit (A33 80, DP 122[16]; the global
minimum 0x0061 70, DP 123[3]) with suction superheat median 2 K and 24–35 % of pinned samples at ≤ 1 K (findings 12-08 16:50 table, 23:30).
At 30 Hz the compressor moves about 14 % less refrigerant; at the same opening the evaporator gets the same liquid, so the superheat falls, and the
controller cannot close further. The instrument: an integer suction temperature minus an integer saturation temperature, so a read 1 K is compatible
with 0 K real and it cannot show a margin (findings 12-08 16:50); ≤ 1 K is normal at 35 Hz (pinned phases at 100 % ≤ 1 K on 12-07, `runs`), while
≤ 0 K while running has read 0 % in every `phases` row and the wet-suction rule replayed 0 fires since 12-02. Signatures to bound on: running superheat
≤ 0 K sustained, discharge − outlet under 3 K in a run ≥ 15 min old (10 K normal pinned), a low-pressure fault. The tracker (F5) gates 30 Hz on a
suction gauge for the first run and on the compressor's resonance point, **33.3 Hz per the maker's specification (owner 12-09 00:50 said 33.5; the spec, in `docs/` since 12-10, lists 15.3 / 20.4 / 29.1 / 33.3 Hz, "avoid or pass quickly"; so R12 30 sits 0.9 Hz above the 29.1 Hz one and is out on the same rule)**: the floor must not sit on it, so 33 and 34 are out, and 32 is 1.5 Hz under it with the band's width unknown. The gauge gate
stays the owner's decision to drop (without it the recorder's integer superheat is the only instrument).

**What can be moved against it, in order, each its own night:**

| step | what | why it should help | what argues against it | how it is judged |
|---|---|---|---|---|
| 0a | R12 35 → 32 with frequency point 1 (R00) at 32 (probably needed, ≈), two factory writes, limits unchanged (the softer step, the owner's rule: 160 before 140) | tests the floor step with a small step | 32 is 1.3 Hz under the 33.3 Hz and 2.9 Hz over the 29.1 Hz natural frequency (spec), the band's width unknown; 3 Hz is a 9 % change, near the noise of one window | `phases` pinned row: superheat median, share ≤ 0 K, discharge − outlet; `window` of ideal; `runs` starts/h |
| 1 | band 03 lower limit A33 80 → 70 (DP 122[16], stored 40 → 35; 70 is the global minimum 0x0061, DP 123[3], stored 35, so lower needs it too) | lets the valve close 10 more steps when the controller asks | the one period with a lower limit (76, 12-05/06) read worse, 53 % of pinned samples ≤ 1 K against 12–33 % at 80 (findings 12-08 16:50 table); unexplained, 390 samples, at 35 Hz | the same pinned row at 30 Hz with 70 against 80 |
| 2 | fan speed at the floor (D06 70 → 80, display only, owner at the unit) | more air raises the evaporating temperature and the superheat at a given opening | effect size unmeasured here; fan power rises; D06 was reverted once (F4, no effect on COP) | pinned superheat and coil temperature by period |
| not a step | band target superheats (A05 / A06, 7 K) | — | they act only while the valve is off its limit; the pinned reading did not move with them (findings 12-08 16:50) | — |

**Bounds and the watcher.** `param_watch.sh` v4 reverts on the high side (superheat ≥ 15 K twice, discharge ≥ 85, fault, 3 onsets in 4 h). For
R12 30 the revert bounds are the low side, so `decide()` and `selftest()` get, together (`.claude/rules/watchers.md`): running superheat ≤ 0 K on
two consecutive minute reads (the HA wet-suction rule's form, 0 fires on the recorded history), outside the 20 min after a defrost onset and the
first 5 min of a run; discharge − outlet < 3 K for 3 min in a run ≥ 15 min old (the discharge-collapse rule's form, 0 fires; not the < 5 K streak
of `DMO_REVERT=1`, which has 2 false episodes in 4 days); the fault bound stays. Revert = `parameter_group_3 2 35`, read back, retried. Proof before arming: `selftest`, the dry replays, `history` over 12-02..12-09 at 35 Hz with 0
revert episodes (a bound that fires on recorded 35 Hz operation is demoted, never widened), and the forced must-fire instant. The HA notifications
(wet suction, discharge collapse) stay as the second instrument. One watcher on the device: the A18 watcher (ends 12-09 11:45) is not re-armed on
the same night as this test.

**When.** An off period on an evening with the probe between −3 and +2 (the cycling regime), the owner reachable for the first run, no night
forecast at or below −5 (band 04 at 160 is itself untested; two untested changes in one night cannot be told apart). Not before P01 (§ 4) is
decided, so each night carries one change. Undo: `parameter_group_3 2 35`.

**Predictions, to be copied into the findings entry before the write.** (Written for 30 Hz; rewrite them for 32 before a test.) A: the floor reads 29–30 Hz, pinned heat 5.3–5.7 kW at 1.9–2.1 kW,
pinned superheat ≤ 0 K share stays 0 %, discharge − outlet ≥ 8 K, runs at +1 about 25 min, starts/h about 1.4, `of ideal` not under the 35 Hz
nights (0.467–0.473). B: any running ≤ 0 K span of 2 min, or discharge − outlet under 3 K for 3 min in a run ≥ 15 min, or a fault: the watcher
reverts to 35 and step 1 follows on a later night. A pinned ≤ 1 K share above the 35 Hz band (24–100 % by run) is reported, not a bound. Either
way the 35 Hz figures stay the control.

## 3. Pause driven by what the house takes (owner's idea) against a thermostat pause

What a demand signal can and cannot do:

- **It gates.** Demand under the floor output means the pump is in surplus and a pause costs nothing in capacity. The signal exists: the rolling
  mean of `sensor.heat_pump_heat_output` over the last hour (HA `statistics` sensor, or the same query in a script on the recorder) against the
  floor output (6.4 kW at 35 Hz, 5.5 at 30). Duty (compressor-on share of the hour) × floor output is the same number with less noise.
- **It cannot end a pause.** With the pump off the heat output is 0 and the demand is unmeasurable; the house's state is the room. The room is
  the integral of the surplus: it is the house's own measurement of how much it takes. So the pause's end is a room bound, whatever starts it.
- **A pause while the room is under its target is "deliver less heat", not an optimisation.** On 12-08 the mild-day cycling ran with the room at
  23.4–23.8 °C, at or under the band (findings 23:50): the pump delivered the 4 kW the house needed the only way it can. A pause there cools
  the house. The pause pays only when the curve supplies a little more than the house needs and the room sits over its target; that is the
  textbook pairing (weather compensation plus room trim) and it wants the curve a step high on the mild side on purpose.

**Design (hybrid), if the owner wants it built:**

| part | rule |
|---|---|
| gate | rolling-hour demand ≤ 0.75 × floor output (≤ 4.8 kW at 35 Hz), probe ≥ −2 °C, and the pump in an off period (0 Hz) so no run is cut |
| start | room ≥ 24.0 °C (the owner's band, 12-08 23:33) |
| end | room ≤ 23.7 °C, or 120 min, or probe ≤ −3, or the room sensor unavailable, or a fault |
| action | power switch (DP 1) off / on by `tools/power_write.py` (the restart is the "after a power cut" start at 29 Hz on a stagnant return; DP 1 off stops the circulation pump too and the unit reads 0 W, findings 12-08 14:00). The 109 W off-period draw at probe ≤ +2 is the base-plate heater (`offperiods`); what an hour or two without it does to the compressor at a start is unknown and goes to the risk row |
| where | an Odroid-side script like `param_watch.sh` (replayable with `history` over 12-02..12-09: hours gated, pauses it would have made, starts saved), before an HA automation (DP 1 is `switch.stan_katanga_hvac_switch` in HA) |
| judged by | starts/day and kWh per degree-day on alternating days; room minutes under 23.7 |

**Replayed on the room table (12-09 00:50):** of 143 recorded hours since 12-03, 12 had room ≥ 24.0 at probe ≥ −2 (12-05 00–02 h at −1.7,
12-06 21–23 h at 0, 12-07 09–10 h and 17–20 h at +4 to −2), about 2 h a day, most of them at 78 % duty or more where a pause saves little. On the
mild hours of 12-08 the room read 23.3–23.8 and the gate is shut. With the curve of 12-09 a step higher on the mild side (P24 7 / P23 33) the count
should grow; re-run the count after two mild days before building. Saving where it fires: the 109 W off-period draw per paused hour, the boost
penalty on the cycles replaced (the 4 % estimate), starts.

## 4. The band: restart differential (P01) 3 → 5: done 12-09 08:55 (the owner wrote 4 at 12-09 00:56; 5 is the next step if 4 reads as predicted)

Measured 12-04 at −1 °C at the 40 Hz floor: runs 34–41 min, off 16–18 min, one start per 55 min (reference doc § What is normal now); about 30 % fewer starts for
two steps, kWh-neutral (the two extra kelvins are heated in the boost, findings 12-07 19:45, 21:00). A user parameter (`parameter_group_1 0 5`),
one off period, undo `0 3`. Comfort unchanged on radiators (the return dips 2 K lower before a restart). Recommended as the next single-night
write, before § 2, because it is reversible, measured, and carries no wet-suction path.

## 5. Ceiling frequency by the house or by an ambient curve (owner 00:22)

The ceiling is the Smart boost's frequency, points 9 / 10 (R08 / R09, DP 119[18] / [19], 70 / 75 Hz): point 9 serves starts at a probe above about
−3 °C, point 10 the colder starts and large deficits, and the mid-run rises take the same points (findings 12-08 14:10, 14:05). Silent mode is not
the same lever: at 60 Hz it also ran the fans at 594–604 rpm against 716–721 under the frequency-point cap at 62 Hz (`hydro`, findings 12-09 01:20),
so it changes the evaporator side too; it is not used as the ceiling's stand-in. What is on record, both single cycles in the cold regime, judged on COP:

| test | boost COP | whole-cycle kWh el / kWh heat | note | findings |
|---|---|---|---|---|
| Silent mode (60 Hz max), one cycle 12-07 21:20–22:19 at probe −3 | 1.76–1.82 against 1.97 in Smart | 0.481 against 0.454–0.463 | worse on both, one cycle | 12-07 22:45 |
| R08 / R09 60 / 65, one start 12-08 02:50 at probe −5 paired with 08:59 at 75 Hz | about 1.6 against 1.7 | — (the 0.701 window is the open-valve branch, 0.665 after the revert: not the cap's) | the capped boost took 20 min to the target instead of 10 | 12-08 13:20 |

Neither test was in the cycling regime (−3 to +2) nor judged by starts. What a lower ceiling can do there: the boost's surplus over the house is
smaller, so the 4 K lift to the target takes longer and the run is longer; it cannot change the band (6 K of return) or the floor's surplus, so the
starts fall only by the longer boost. The owner's shape (00:50): R08 70 → 55 for the mild starts, R09 75 → 70 for the cold ones, which spreads the
two points instead of capping both. Status then: untested in the regime that matters (the points were stepped down to 45 / 65 by 12-16); the test was a static write of R08 / R09 (DP 119, cloud, whole-set
diff; the 12-07 22:52 write showed no side effect) held over alternating evenings in the −3 to +2 regime, judged by starts/h, `boost` pairs at the
same probe ± 1 K and return ± 2 K, and `window`. A ceiling rewritten by demand several times a day is not planned until the static test reads a gain.

## 5a. The boost made efficient before it is made slower (revised 12-09 02:45; **60 / 65 written 02:22, owner go 02:17; 55 / 70 written 03:33, owner go 03:05 / 03:07**, findings 02:25, 03:10, 03:30)

The boost loses on the evaporator: Te about 10 K under the air against 4 K at the floor, at every initial opening on record (188, 251, 290 held)
and unchanged by the fan (D06 70 → 80, reference doc § Display factory menu, fan paragraph). The heat flux through a fixed evaporator sets it, so the only lever is the
compressor speed: the frequency points R08 / R09 (70 / 75 → 60 / 65 first, then 55 / 70 if the first reads well), the fan held by the cap at
about 700 rpm (Silent is not usable: it lowers the fan). The 70 / 75 Hz boost at any setting, factory included, is no reference; the judge is the
boost's lift-normalised efficiency against the floor's at the same probe (`cycle` per run, `boost` pairs, `hydro` boost Te against pinned Te),
and starts/h. A longer boost at the floor's efficiency costs nothing. No valve step is taken for the boost. The restart differential (P01) sets
how much heat the boost carries; it is the comfort and wear lever, kWh-neutral, and is not touched to shorten the boost.

## 5b. Circulation pump settings (owner 00:50: analyse in full)

What the controller has (reference doc § Factory parameters): F04 off / auto / manual, F06 manual speed (80 %), F08 auto minimum, 120[19] adjustment
cycle 60 s, 121[0–2] maximum / minimum / step 100 / 50 / 10 %, 121[3] the outlet − inlet target 5 K. What the recorder shows (`hydro`, findings
12-09 01:20): in Auto the pump ran 50 % at the floor (1.11 m³/h, split 4–5 K), 80 % in the boost, 100 % in the off period; in Manual 80 % it runs
1.82–1.84 m³/h throughout, split 3–4 K at the floor and 5–6 K in the boost. The stop and restart act on the return, so the condensing temperature
follows the split: Auto's 5 K target costs 1–1.5 K of lift at the floor against Manual 80 % (about 2–3 % of floor COP); Manual 100 % would take
another 0.6 K off (about 1.3 %) for about 10 W of pump power, net under 1 %. The pump's draw is under the 23 W off-period total above +2 °C, so
slowing it saves nothing measurable. **Verdict:** Manual 80 % is already the efficient setting; 100 % is a ≤ 1 % question for a later alternating
test; Auto with a 3 K target would only imitate Manual. No cycle-length effect is claimed either way (the Auto era is not comparable: different
floor, P01 and opening).

## 6. Order proposed

1. Done 12-09: P01 3 → 5 (§ 4), judged by starts/h at matched probe and `window`.
2. Not proposed since 12-28 (findings 05:52). R12 35 → 32 with R00 at 32 (§ 2 step 0a; 30 is out) with the low-side watcher proven first, on a −3 to +2 evening; step 1 (A33 70) only if it reverts.
   The tracker's gauge and resonance gates stand until the owner drops them.
3. Done, 45 / 65 since 12-16: the boost's speed, R08 / R09 70 / 75 → 60 / 65 (§ 5a), the fan held by the cap, alternating evenings, judged lift-normalised against the floor;
   then 55 / 70 if it reads well. No valve step for the boost.
4. The pause (§ 3) once the room count after the curve step says it would fire; built on the Odroid as a replayable script.
A buffer tank remains the fix for the cycling at the source (100 l at 6 K is about 0.7 kWh, doubling run and off times); hardware, the owner's call. It is not proposed for the COP (findings 12-28 04:43).
