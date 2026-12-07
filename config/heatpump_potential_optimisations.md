# Potential optimisations: verdicts and what would change them

A tracker, not a log: each item stays here until it is done or ruled out, and its verdict is rewritten when the
evidence changes. The settings that run today and why are in `heatpump_configuration_plan_2026-12-04.md`; the
measurements behind each verdict are in `heatpump_findings_2026-12-04_cycling.md` (entries named by time).
Judge every change by the dashboard's kWh per degree-day and the indoor sensor, never by the pump's own COP.

Verdict words: **do** (worth doing, how is stated) · **wait** (worth doing, blocked on a named input) ·
**leave** (not worth doing or unsafe without the manufacturer) · **done**.

## Where the datasheet figures come from

Two documents, both for this exact model, carry the same table:

- `heatpump_capacity_PD60-CRL-DC-E.pdf`: the factory capacity table for the nameplate code PD60-CRL-DC-E, 2 pages:
  heating capacity, input power and COP at MAX and MIN compressor speed, outlet 35–75 °C, −25 to 21 °C ambient, with
  the two curves on page 2.
- `heatpump_manual_EN_operating_PW-E_2023.pdf` § 9, p. 49–50, table "PW060-DKZLRS-E/S For heating": the same table
  (compared by extracted text 2026-12-04: every capacity, input power and COP figure equal, the −12 and 12 °C columns included).

Neither document, nor the technical manual (`heatpump_manual_EN_technical_PW030-070-E.pdf`), names the compressor
model or says what frequency MAX and MIN are. "Highly" as the compressor maker comes from the boxed paper manual and
Power World's catalogs (reference doc § The unit), with no model number and no speed range. The 30 and 85 Hz in
the factory list ("Frequency 1–12" = 30 … 85) are the controller's speed table; the factory "Frequency low limit in
constant" is display R12 (40 Hz factory value, 35 Hz since 2026-12-05 08:41), the lower limit after the target is reached, i.e. the floor (item 1; the 10:57 "38 Hz" test was
invalid, 38 not being a step of the table R00–R11). **No document of this pump states a permitted compressor range**,
so a 30–70 Hz claim has no source, and "MIN = 30 Hz" is an inference (≈, below: the reported input at 40 Hz and the
utility's monthly figures), not a stated figure. The compressor label (owner, 2026-12-04) reads **Highly WHP32900VSKTQ9JK**: twin-rotary, 75.2 cm³/rev, R290, running range
900–6600 rpm (15–110 rps) per the maker's sheet (search extract; the distributor copy is offline). The controller's Hz is
rps (reference doc § The unit), so the floor is 2400 rpm against a compressor minimum of 900: the 40 Hz floor is Power
World's application choice, and the question to them is now why, not whether the compressor allows it.

## Measured against the datasheet (run 12:56–13:56, 2026-12-04, −0.5 to −1 °C, outlet 45–49 °C)

| | Heat out | Power in | COP |
|---|---|---|---|
| Datasheet 0 °C, outlet 45, MIN speed | 7.4 kW | 1.87 kW | 3.93 |
| Datasheet 0 °C, outlet 45, MAX speed | 18.3 kW | 5.92 kW | 3.09 |
| Measured floor, 40 Hz | 4.8 → 6.8 kW | 2.9 kW | 1.5 → 2.3 |
| Measured boost, 70 Hz | 9.7–10.9 kW | 5.2–5.5 kW | 1.85 |

The reported input scales with the datasheet (MIN 1.87 kW scaled to 40 Hz plus pump and fans ≈ 2.7 kW against 2.9
reported). The reported heat is 25–30 % below what the datasheet implies at those speeds (6.5 kW against ≈ 9.5 at 40 Hz, 10.5 against ≈ 15 at 70 Hz). Both pump figures
are uncalibrated (flow reading especially: one PW060 owner found it badly wrong against two heat meters). The
refrigerant side does not show a sick machine: evaporating 4.0 K below ambient at 40 Hz and 8.6 K at 70 Hz (HA sensor, 12-03 to 12-05 averages; the 6–8 K of the first look came from a shorter window; lab units about 5), condensing
about 2 K above the outlet, suction superheat 2–5 K. Those explain 10–15 % against the rating, not the 25–30 % found (item 15).

Independent cross-checks (2026-12-04): utility monthly figures put the power figure about right; the radiator
inventory puts the delivered heat at 7.0–7.5 kW against 6.3–6.8 reported (item 5). The shortfall is real, item 15.

To match the datasheet at 0 or −5 °C the unit would need: the compressor at the table's MIN speed rather than
40 Hz; outlet held at 45 rather than the 47–49 reached at the end of a run; evaporating within about 5 K of
ambient (met at the floor: 4.0 K, and a 12 % faster fan changed nothing, item 6); rated water flow 3.78 m³/h; steady state with
no start transient and no valve transient. None of that is in the user menu.

## Can the datasheet efficiency be reached at a 40 Hz floor?

Steady state: nearly. A healthy unit held at 40 Hz in this installation should come within 12–15 % of the MIN row
(a little less if MIN is 30 Hz, since COP falls slightly with speed) (condensing 2–3 K higher because the outlet climbs to 47–49 °C by the end of a run;
evaporator approach about 4 K at the 40 Hz floor and 8.6 K in the 70 Hz boost (HA sensor = ambient − low-pressure saturation, 12-03 to 12-05 averages; the 7 K quoted earlier came from a shorter window at 0 °C, where the approach reads 5.7): COP about 3.3 at 0 °C, 3.1 at −5. The pump's own figures give 2.3
in the last ten minutes of a run. The reported input at 40 Hz (2.9 kW) fits MIN = 30 Hz scaled up, and does not fit
MIN = 40 Hz (1.87 kW rated). The owner's utility figures settle it (2026-12-04): November 2026 total 1899 kWh, the
pump's own meter 804 kWh, non-heating months with the car 890–930 kWh, so heating took about 1000 kWh of the
total; the pump's power figure is about right, if anything low, and cannot be 55 % high. **The table's MIN column is
the 30 Hz point.** At 40 Hz it implies about 9.5 kW heat at 0 °C against 6.3–6.8 reported: the gap is in the flow
reading or in the real capacity, no longer in the power.

Season average: no, by the controller's design, whatever the settings. (1) Above about −2 °C the house load (4–5 kW)
is below the floor's output (6–7 kW), so the pump cycles. (2) Every cycle starts with a 70 Hz boost to the target,
reported COP 1.75 for 7.2 min on average (79 cycles, 12-02 to 12-05; the floor phase of 29.9 min at 2.00), costing about 0.07 kWh per cycle, 2–3 % of the day, and not removable (item 2). (3) The valve-closing phase of about 35 min, as long as the run itself at 35 Hz (the valve reaches its limit 1–7 min before the stop), runs at
about 85 % of the final efficiency. Weighted by minutes the cycle COP is about 0.85 × steady state: about 2.8 at
0 °C on a perfect machine, 2.6–2.7 with standby and defrost (the 12-04 estimate, made with a boost COP of 1.85 and about 20 of a 65-minute run; not recomputed with the figures above). Measured at the 35 Hz floor on 12-05 at about −1 °C: 5.7–6.3 kW for 2.46–2.55 kW (pump's own figures), runs of 36–69 min, off periods of 10–11 min. A 30 Hz floor (about 4.5 kW) would run continuously
down to about +2 °C and remove most boosts, closing perhaps half the gap; the boost itself is the controller's start
logic and not ours to change.

## What the display photos of 2026-12-04 changed (22:15)

With all six display groups photographed (A, B, C, D, F, R; three R pages holding R17–R24 missing) and the CC1010B
Modbus protocol naming every code, three things are settled that the plan had treated as open:

1. **The floor is R12** (40 Hz factory value, 35 Hz since 12-05 08:41; "Lower limit of constant-temperature operating", register 0x012B, the app's
   "Frequency low limit in constant"). R00–R11 are the 5 Hz steps 30 … 85; R01 = 35 and R00 = 30 are valid steps.
   Nothing in the controller holds a 35 Hz value, so "35 Hz is the factory baseline" (a second agent's claim) is false
   for this unit. The compressor's own range is 15–110 rps, so a lower R12 is a configuration choice, not a hardware limit.
2. **The cloud copy of the factory list (DP 119–124) is the controller's.** Every value the display showed in groups A, B,
   D, F and R that has an app counterpart equals the app's / shadow's value (scripted diff 22:20: R 24 of 24 overlapping
   entries counting R16, B 14 of 14, D 2 of 2 that overlap, A openings and limits all; the one open point is A05/A06, where
   the photo reads 6, 6, 5 against the cloud's 6, 5, 4 for three neighbours, a photo-read ambiguity not yet re-read). B63's cloud
   value of 5 was right too, until the cloud write changed it. Most of group D and all of F have no app counterpart. The exception is DP 126, all zeros in the cloud against the
   display's pressure limits C03–C06, so that one group is not what the app shows. Consequences: the 12-03 snapshot is a
   valid baseline of the controller; everything derived from the app list this morning (valve tables, superheat targets,
   speed steps, Silent/Powerful limits) stands; the doubt cast on the cloud copy by the B63 episode is withdrawn.
3. **The fan tables are mostly known.** D03–D08 = 35, 55, 65, 70, 78, 85 (≈ heating fan speeds 1–6 by elimination; the
   protocol's speed registers 0x0085–0x008A carry no D-code) against the breakpoints D11–D16 = 18, 10, 4, −5, −15, −25 °C,
   which the protocol calls evaporator-coil temperatures (not ambient); D29–D32 = cooling maxima; D21–D28 = hot-water fan
   speeds and breakpoints (unused here); D09/D10 = Silent maxima. Which entry drives the fan at −2 °C is inferred, not
   read: the 729 rpm maximum equals entry 4 (70) × 10 and the fan rose when D06 was raised (22:36); the coil at settled 40 Hz
   (−4.2 °C at ambient −1.7, 12-03 to 12-04) lies between the breakpoints 4 and −5, the band of entry 4, which fits; selection or
   interpolation logic unknown. D06 was raised to 80 for step F4 and is back at 70 (owner, 12-05). The
   fan-to-compressor-frequency coefficient (0x016D) takes the fan further down at 40 Hz (measured ~530 against ~700 at 70 Hz).

Still unidentified: what sets the Smart-mode heating maximum of 70 Hz (R13 = 80 is the constant-temperature upper
limit, R30 = 60 the Silent maximum; candidates are the unlabeled D34 = 60 / D35 = 70 or the un-photographed R17–R24).

## The plan, rethought

The user-menu work is finished (items 3, 4, 7, 8, 9). What is left is factory work, all of it done at the unit's
display or, for the DP 119–123 indexes, by an owner-requested cloud write with the whole-set diff (the fan table D03–D08 is in no Tuya array, so it is display-only), one change per step, each judged by the log before the next.

**State and order (2026-12-05 15:42):** F4 (12-04 22:36) and F1 (22:45) done; F3 done (12-05 00:59); F4 judged 12-05 08:10 (no effect) and D06 back at 70; **F2 live since 08:41** (R12 35); F3b done in two parts (A33 70 at 11:49, the global minimum opening 0x0061 70 at 15:03). **Next: F6 (A01 30 → 25 s, approved, written in the off period about 16:40 on 12-05; 20 s only after a clean day at 25), and the F2 judgement on 12-07 evening (kWh per degree-day, starts per day, room, superheat), which now covers F6 too.** Live factory values: R12 35, A33 70, 0x0061 70, D06 70, in/out compensation −0.6. Each step is a cloud write with the whole-set diff and the first cycle watched; from the D06 revert on, the 35 Hz days run at the same fan setting (70) as the 40 Hz baseline days (the revert's clock time is the owner's, not in the findings log).

| Step | Change | Why this order | Abort / revert rule |
|---|---|---|---|
| F1 **done 22:45–22:54** (findings entry 22:45; result: 35 Hz runs, valve at 90 within 3 min, 5-min median superheat 3 → 1 K in 8 min, reverted by rule; → F3 is next) | **R12 40 → 35**, 10–15 min while settled at 40 Hz, then back to 40 the same visit. The display's factory menu works with the unit running (the compressor ran at 40–70 Hz through both of today's display sessions, 12:56–13:01 and 22:00–22:11), unlike the app's. **Never touch "data reset" on the R pages.** | Cheapest, reversible, settles whether the controller lets the compressor run a step lower and what superheat does. Output falls to ~5.7 kW: still above the house's 4–5 kW, so cycling continues but shorter boosts; the gain is in fewer starts, not in COP per se. | Baseline at settled 40 Hz (12-03/04, 1241 samples): suction superheat median 2 K, ≤ 1 K in 19 % of samples with streaks up to 10 min, ≤ 0 in 3.5 %; discharge − outlet mean 7.8 K. So the rule is relative: revert if the 5-min median superheat falls to 0 or below, or drops ≥ 1.5 K against the 10 min before the write, or discharge − outlet's 5-min mean falls under 4 K, or any fault code (these four plus "compressor stopped" are what `tools/r12_floor_test.sh` implements; "valve at its lower limit with superheat falling" is read from the log by a person, not by the script). HA watched live. The sensors read whole degrees and are uncalibrated, so these rules catch a trend, not a safe-side number: the first test is 10 min, not longer, and a fall is read as the valve's lower limit (F3) being the real fix, not as a reason to retry 35 as it is. |
| F2 **running since 12-05 08:41** (R12 35 + A33 80 written, diffs clean; `tools/f2_hold.sh` watched with abort rules; A33 went to 70 at 11:49 and 0x0061 to 70 at 15:03, see F3b; judge 12-07 evening) | If F1 held superheat ≥ 2 K: **leave R12 = 35** for 2–3 days; kWh per degree-day, starts per day, room temperature and the superheat median at the floor decide | A real-weather comparison against settled 40 Hz operation (12-04: 1.06 starts per hour at −1.5 °C). 12-04's kWh per degree-day (4.38) is invalid (degree-hour counter started 09:30); 12-05 is the first valid day (2.64 at 08:07) and is part 40 Hz, part 35 Hz. | Same abort rules, applied to the log each morning; back to 40 on the first wet-suction sign. |
| F3 **done 2026-12-05 00:59–01:37** (findings entry; A33 90 → 80 by cloud write to DP 122[16], diff clean; then R12 = 35 for 13 min: valve went to 80 and pinned there, superheat held at 2 K, no abort; ended by the cycle's own stop; both restored, final shadow identical). Band 03 was the active band on 12-04 (valve pinned at 90 under A33 = 90 while A35 and 0x0061 were already 80); the pin at 80 here did not separate A33 from the other floors (14:20 entry). | Superheat was the limiter at 35 Hz (F1): the coupled knob is the valve's **lower limit for the active band** (A30–A37 = 100, 100, 90, 90, 90, 80, 60, 60). A33 90 → 80 was the right knob at that moment, because it was the binding floor. The valve pinned at 80: answered by F3b. | Lowering the band's lower limit by 10 steps lets the valve close further at low speed; the sign that the valve is pinned is superheat under its own target (A02–A09 target 6 K for the mid bands, measured 2–5 K). | Only one band, only one step of 10, only with F1's abort rules; Power World's answer on the band semantics first if it comes. |
| F4 **done 22:36, judged 12-05 08:10: no effect; D06 back at 70 (owner, 12-05)** (D06 70 → 80 at the display; fan at 40 Hz 521 → 585 rpm and at 70 Hz 673 → 731; evaporator approach at 40 Hz 4.01 → 4.17 K (n 894 / 333, ambient −1.7 / −1.6), at 70 Hz 8.64 → 8.38 K; heat and power unchanged within noise; starts 1.06 → 1.08 per hour. The approach does not respond to the fan at either speed, so airflow is not what sets it. After the revert the fan reads about 500 rpm at the 35 Hz floor, an HA reading of 12-05 afternoon, not in the findings log.) | **Fan at the floor** (display only: the heating fan table D03–D08 is in none of the Tuya arrays DP 118–126, searched 22:35): raise the table entry in use, **D06 70 → 80** for the −5 to 4 °C band | Meant to raise evaporating temperature and capacity in the conditions that show the shortfall, and the superheat margin at low speed. It did not: the baseline approach was 4.0 K, not the 7 K the step was designed against. | Judged after 9.5 h at matched ambient against the multi-day baseline (approach 4.01 K, fan 521 rpm): keep if the approach falls ≥ 1 K; it did not (4.17 K), so reverted. |
| F5 | **R12 = 30** | Only after F1–F4 and with superheat margin shown at 35; 30 Hz is R00 and the datasheet's MIN point (~4.9 kW), which would run the house continuously near 0 °C. | Two gates: a gauge set on the suction line for the first run, or Power World's explicit yes; **and** the compressor's resonance band checked in Highly's sheet (a second agent quoted "33.3 Hz" for it, unverified; 30 Hz would sit below it, 35 above). |
| F3b **done 12-05 in two parts**: (1) 11:49 A33 80 → 70 (DP 122[16] 40 → 35); the valve did not go below 80, and the 14:20 entry showed a second floor at 80 held it; (2) 15:03 the global minimum opening 0x0061 (DP 123[3] 40 → 35, displayed 80 → 70), the binding floor: the valve reached 70 at 15:42 and sat there 7 min until the stop. Superheat 1 then 2 K, discharge − outlet 10–11 K, heat 5.9–6.3 kW, power 2.46–2.48 kW, all as at 80; no fault; both writes diff-clean. | **A33 80 → 70** (DP 122[16] 40 → 35), after one day of F2 | Trigger: the valve sits pinned at 80 with the 5-min superheat median ≤ 2 K for most of the settled phases at 35 Hz (band 03's target is 5–6 K, 121[8], so the PID wants to close further; at 40 Hz on the 90 limit it was pinned too). Direction is the safe one: a tighter valve raises superheat and discharge a little and lowers evaporating pressure a little. Abort: superheat median ≥ 8 K (over-closing), discharge − outlet > 20 K, or any fault; one step of ten, never below 60 (A36/A37's value). | One cycle watched with the whole-set diff, then a day. |
| F6 | Item 2 (valve re-opening after the boost: initial openings A14–A21, period A01) | **A01 = 25 s, live since 18:55** (first set 16:40; reverted 18:23 by a watcher rule firing on a post-defrost recovery, re-applied with the owner's go, findings 18:23 and 18:55) (DP 121[4], diff clean; first DP 121 write). **First descent measured 17:03–17:22: 6.9 steps/min against 5.8 at 30 s, ratio 1.19 for a period ratio of 1.20** (findings 17:25); still 3 steps per action, linear, no reversal, superheat 2 K. 20 s (the register's minimum, about 8.6 steps/min) only after a clean day at 25 and a run where the valve regulates off its limit, so hunting can be seen. 12-06: at 35 Hz / 76 the valve reaches its limit in only 3 % of floor samples and runs end at 90–134 steps with superheat 1–2 K, so the descent (or the initial opening A17 = 250) is now the lever for superheat, not the limit (findings 12-06 20:45). **12-06 21:40: A17 250 → 220 written (owner's go), judged by end-of-run superheat and the heat right after the drop (findings 21:40).** **Result night 12-07: heat right after the drop +23 % (4.67 → 5.76 kW), end-of-run superheat unchanged (56 → 60 % <= 1 K), starts/h 1.08 → 1.42 with P23 29 in play, floor COP 2.24 both; kept. Corrected 12-07 10:05: pinned at 80 the superheat is 3–5 K; the low readings sit in the 12–15 min descent, which is most of a 25-min run. A17 200 written 12-07 12:00; first clean run 14:50: floor start 160, limit in 11.5 min, pinned superheat 6 K, 6.4 kW (findings 12-07 15:40); then A01 20 s if the descent still dominates. Band 02 opening 300 → 260 written 12-07 12:18 (first run at the floor: valve 266, heat 4.4 kW, SH 2–3 K); ambient probe sun error found the same day, probe to be moved; band 04 (200) to go one step lower once band 03 holds 200 (findings 12-07 12:00).** Judged further by run length and starts per hour in the F2 window; abort rules in the findings 16:20 entry. Also 16:42: bands 02 and 04 lower limits 90 → 80 (122[15], 122[17]) so a band change at 35 Hz does not pin the valve at 90. | Approved ahead of the 12-07 F2 judgement (owner, 12-05); F6 shortens the valve's descent inside the F2 window, so the F2 judgement of 12-07 covers both changes (inference, not measured). Power World's answer to question 2 if it comes. |

## What a valve or frequency test identifies (2026-12-05)

- **A valve's lower limit is the strictest of several floors, and a test identifies only the binding one.** The floors known: the per-band limit (A30–A37; band 03 = A33 = DP 122[16]) and the global minimum opening 0x0061 (DP 123[3]; the protocol calls it "Minimum opening of main expansion valve in hot water mode", 25~75 × 2 steps). A35 = 80 (band 05) passed unbound: the valve went through 80 to 70 with A35 unchanged. Lowering A33 90 → 80 worked only because A35 and 0x0061 were already 80; lowering A33 80 → 70 changed nothing (the valve sat at exactly 80) until 0x0061 was lowered too (✔ change test, 15:42). So: lower one floor at a time and read the valve's resting value after each; a valve that stops at the old value is held by another floor. A register's label is not its function: 0x0061's label names hot-water mode and it floors the heating valve.
- **R12 is a clamp on a demanded speed, not a set point** (≈, one clean observation plus the night tests). At 08:41 with R12 = 35 the compressor still sat at 38–39 Hz for 17 min (return 44, target 44.8, valve closing 221 → 122) and dropped to 35 Hz only at 08:58; in the night tests, with the valve already at 97–109, it dropped within 3 min. The demand after a boost is high and falls as the run goes on; the 40 Hz clamp hid that. The "two-state" description (boost, then the floor) of 12-05 08:20 was an artefact of the clamp. Read the floor from the log, not from the register.

**A second agent's advice, re-graded on this evidence** (first rejected at 21:45 on the strength of the invalid 38 Hz test):
a minimum-frequency parameter does sit in the factory menu (R12; it called it "P46"), 35 Hz is a step this firmware runs
(R01), and the CC1010B is the standard board: valid in substance. "35 Hz is the factory default" is false for this unit
(R12 = 40, no 35 anywhere). Its "oil-return routine (50 Hz for 3 min every 4 h)" is in no document here, but the log holds
something like it: on 12-03, during continuous running, the compressor rose from ~42 to 50–51 Hz for 2–5 min at 09:14,
10:06, 11:00 and 12:02, hourly, and once on 12-04 at 13:30; unexplained, possibly a firmware oil-return or a defrost
pre-check (unchecked). Its "33.3 Hz resonance" is unverified and is a gate on F5 only. Its P01, pump and mode advice
described settings already made.

Not changed by any of this: items 10–13 stay "leave"; item 15's technician check stays "do" (the display cannot
measure subcooling, and the fan trial showed airflow is not the limiter); the Modbus path stays the next project.

## The list

| # | Item | Verdict | Evidence and reasoning | What would change it |
|---|---|---|---|---|
| 1 | **Compressor floor 35, then 30 Hz** instead of 40 | **do**, F1 + F3 done (35 Hz with A33 = 80 held superheat 2 K for 13 min, 12-05 01:17); **F2 live since 12-05 08:41** (R12 35, valve floors now 70), judged 12-07 evening | The floor is R12 (40 at the display 22:05, 35 since 12-05 08:41); R01 = 35 and R00 = 30 are steps the controller already knows; the compressor runs from 15 rps. Above 0 °C the house needs 4–5 kW and 40 Hz gives 6–7, so every mild hour cycles with a 70 Hz boost at COP 1.85. The risk is the valve: at 40 Hz the main EEV was pinned at its band lower limit (90 on 12-04, 70 now) with suction superheat 2–5 K, under its own 6 K target, so a lower speed lowers superheat further; hence the abort rules and step F3. | F1's log. A wet-suction sign at 35 Hz moves the work to F3 (valve lower limit) before any retry. |
| 2 | **Main valve re-opening after the boost** (A14–A21 initial openings by band, A01 period 30 s) | **do** (step F6: A01 30 → 25 s, approved 12-05) | After the drop from 70 to 40 Hz the valve re-opens to ~236 and takes 35 min to close to 90; in that phase, at constant 2.9 kW input, reported heat rises 4.8 → 6.8 kW. About 0.5 kWh heat per cycle, ~8 % of the run. The parameters are now named and on the display, but the band each entry covers is not known. | Power World's answer to question 2, or a change-and-watch on the one band in use once F1–F4 are done. Checked 12-05 08:20 (79 cycles): a lower boost maximum (Silent 60 Hz) lengthens the boost 7.2 → 10.6 min and lowers its reported COP 1.75 → 1.66, and the boost's initial opening A17 = 250 is where the valve sits in every Smart boost, so neither the boost maximum nor A17 is a lever; the boost costs ~2–3 % of the day's electricity and cannot be removed. The lever is the post-boost closing speed (A01), step F6. At the 35 Hz floor on 12-05 the valve reached its limit only 1–7 min before the stop, so the descent is as long as the run. |
| 3 | **Curve slope P24** | **wait** | Fitted so that −2 °C is unchanged (anchor 45.8 at −2.3); its test is the first mild day. Radiator law wants 38 at +5, the line gives 40: likely 1 step too steep on the mild side, costing ~2 K of water there. | First day at +3 to +8 °C: room drifts up → P24 7 and P23 +3 (keeps the anchor); drifts down → the opposite. Alternate P22 on/off on mild days to measure the saving itself. |
| 4 | **Comfort P23** | **wait** | Room 23.5–23.6 all day at the curve; the noon dip was the unit off for the factory menu. One step = ~0.5 K room. | 24 h at P01 = 3 (from 2026-12-04 13:10). Off target tomorrow afternoon → one step. |
| 5 | **Instrument the pump properly** | **done** (by proxy) | Power: the utility's monthly figures (above) put the pump's power figure about right. Heat: the radiator inventory (owner, 2026-12-04: type 22 H600 at 0.8 + 0.6 + 4 × 1.4 + 1.8 m, two 1800 × 500 towel rails; heads at 4.5–5 open in a 23.5 °C room, one rail at 3.7) emits 6.8 kW at the logged 48 / 45 / 23.5 °C (1,900 W/m and 950 W per rail at ΔT 50, exponent 1.3, factor 0.364 at ΔT 23); with pipe losses the house receives 7.0–7.5 kW against 6.3–6.8 reported. **The flow reading is at most 10 % low; the pump's COP figures are close to real.** An external heat meter would tighten this, not overturn it. | Nothing on the instruments. The open question moved to item 15. |
| 6 | **Fan speed at the floor** (D03–D08 heating fan speeds by breakpoints D11–D16; coefficient 0x016D ties fan to compressor frequency) | **done 12-04/05: no effect; D06 back at 70 (owner, 12-05)** | D06 70 → 80 for 9.5 h overnight (settled 40 Hz samples n 894 at D06 70, n 333 at 80): fan +12 % (521 → 585 rpm), approach unchanged at both speeds (4.0 → 4.2 K at 40 Hz, 8.6 → 8.4 K at 70 Hz), heat and power unchanged within noise. | Nothing further on the fan: the approach does not respond to it at either speed, so airflow is not what sets it (item 15). |
| 7 | **Pump speed F06** | **done** | Manual 80 % (10 % steps; 75 ran as 70), ~100 W at any speed, expected spread 2.9 K at the floor and ~4.7 K in the boost (scaled from the 75 % measurements, not yet measured at 80 %), inside the manual's 4–7 K for the boost. Auto ran 95–100 % in off periods and 40–50 % settled, worse on both counts. | Boost spread above 7 K on a cold day → 90 %. |
| 8 | **Restart band P01** | **done** | 3 since 13:10: restart at target − 4 (rule target − P01 − 1), off ~10 min, confirmed 13:56–14:07. | Room swing complaints → 2; too many starts → 4. |
| 9 | **In/out temperature compensation** | **done** | −0.6 K (DP 124[17] = −6, display C10), confirmed in a circulating off period (heat figure 0.6 → 0.0 kW against 1.2–1.7 before). Flow and power compensations stay 0: nothing to set them against until item 5. | An external meter (item 5). |
| 10 | **Defrost settings** | **leave** | 6 defrosts in 3 days, ~2 min each, discharge never above 73 °C, heating resumes normally. | A defrost longer than 5 min or discharge toward 95 °C in the log. |
| 11 | **Silent mode** | **leave** | Same noise as Smart (owner), lower boost (60 Hz) with no efficiency gain. Cloud schedule for it is off. | Nothing. |
| 12 | **Backup heater logic (P26 0, P27 30)** | **leave** | Needs 30 min of compressor running below target − P01 (technical manual, 5 conditions); stays off in normal cycling, fires only when the compressor cannot keep up (~−13 °C and colder). | Nothing; it is the backstop the capacity table says is needed on the design day. |
| 13 | **Design-day capacity** (−15 °C marginal even in Power mode) | **leave** (not a setting) | Capacity table 11.8 kW max at −15/45; house 0.214 kW/K × 38 K ≈ 8 kW plus the radiators' 51 °C need. Radiator area or envelope, not parameters. | Owner's decision on radiators or insulation. |
| 14 | **B63 (assistant valve closing difference)** | **done**, closed | Was 5 (cloud copy correct, confirmed by the display's reaction to the owner's write); every cloud write to DP 124 sets it to 16; restored on the display. The assistant valve has not opened in heating since logging began. | Nothing. Every cloud write to DP 124 corrupts [1]. Other factory groups only as an owner-requested test on a DP 119–123 index with the whole-set diff (from 12-04 22:35 to 12-05 15:03: DP 120[2] × 7, DP 122[16] × 4, DP 123[3] × 1, all diff-clean). |
| 15 | **Capacity 25–30 % below the table at both speeds** (6.5 kW at 40 Hz against ≈ 9.5; 10.5 kW at 70 Hz against ≈ 15; power at or slightly above the table) | **do** (technician) | Same shortfall at both speeds, with power right (utility figures) and heat nearly right (radiators). A swept-volume check pins it: 75.2 cm³ × 40 rps at the evaporating −7 °C of 12-04 (density ≈ 8.2 kg/m³, volumetric efficiency ≈ 0.87, Δh ≈ 340 kJ/kg; not recomputed with the multi-day saturation of −5.8 °C at 40 Hz) gives ≈ 7.3 kW, i.e. the compressor cannot deliver more at that suction density; 9.5 kW would need evaporating near −1 °C at 0 °C ambient. **The deficit is the evaporating temperature**, but the approach is not the whole of it: measured 4.0 K at 40 Hz and 8.6 K at 70 Hz (12-03 to 12-05 averages at −1.7 °C; the 7 / 9.5 K quoted earlier came from a shorter window), and raising the fan 12 % (F4) changed neither, so airflow is not the limiter. What remains unexplained is the gap between coil sensor and saturation temperature (1.6–1.8 K at 40 Hz: coil −4.2 / −3.9, saturation −5.8 / −5.7 °C; not read at 70 Hz) and the low suction density itself; a gauge set (real suction pressure, subcooling) is the instrument. The fan runs 521 rpm at the 40 Hz floor and 673 at 70 Hz at D06 = 70 and never exceeds about 730 in the log (D29–D32 are cooling maxima and play no part); frost, a dirty coil or refrigerant distribution are the candidates. Part is explainable: tables of this kind run 10–15 % above an EN 14511 test, and the half-speed fan at the floor and the 47–49 °C outlet cost another 10–15 % (a 12-04 estimate, made when the approach was thought to be 7 K; not redone). A charge or restriction fault has the same signature and only gauges separate them. | Installer or Power World service: gauges at 40 and 70 Hz for subcooling, superheat and evaporating pressure, plus air-side in/out temperature across the coil, under warranty with these numbers. Ask Power World what fan speed the tables command at 0 °C and whether a coil approach of 4.0 K at 40 Hz and 8.6 K at 70 Hz is expected. One follow-up to Power World covering this and the floor (drafted in the email file, § Follow-up; not yet sent). Until then no setting changes anything here. |

## Where 70 steps sits against general practice (research 2026-12-05 15:10)

No public source states an industry minimum for a heating main EEV; what exists are vendor defaults. Carel's E3V/E4V valves use the
same 480 regulating / 500 closing step convention as this controller, and Carel's EVD driver defaults to a minimum of 50 steps
(10 %) and a maximum of 480 (Carel EVD panel kit sheet and E3V/E4V guide, read as search excerpts). A Chinese heat-pump controller
of unknown make lists "EEV minimum open step" with defaults of 85–90 of 480 (18 %), the same neighbourhood as this unit's former 80
(akkudoktor.net parameter PDF, excerpt only). Sanhua's DPF datasheet quotes a 500-step stroke and a "32 ± 20" figure that is
probably the start-of-flow step (unconfirmed). Copeland rates its R290 variable-speed scrolls for low-superheat operation of ≤ 5 K.
So 70 of 480 (15 %) sits between Carel's 50 and the Chinese boards' 85–90, inside this unit's own factory lower limits of 60–100 across the eight bands (A30–A37 = 100, 100, 90, 90, 90, 80, 60, 60). At this unit, 70 held for 7 min (12-05 15:42–15:49) with superheat 1–2 K and no fault. What a floor protects against (over-closing into hunting, starving at low load, oil return) is general
EEV practice and inferred, not cited for R290. The only exact answer is the valve's flow-versus-step curve for its actual model,
which would need the valve's label (inside the unit). Confidence: medium-low; most sources read as excerpts.

## A local Modbus path (new, 2026-12-04 22:00)

The CC1010B protocol document (reference doc § Modbus protocol) and a working Domoticz plugin show the board speaks
Modbus RTU on CN485 (9600 8N1). An RS485-to-LAN adapter (the plugin used a Sollae CSE-H25; an Elfin EW11 is the common
cheap one) would give every live value at one-second resolution with no Tuya cloud, token or quota in the path, and
single-register writes without the DP 124 array side effect. **Verdict: do, as the next project**, read-only first
(compressor frequency, target frequency, EEV steps, fan rpm, pressures, power, flow, COP); writes only to user
parameters, and factory registers only for a deliberately chosen test, each write rewriting the EEPROM per the
document. Open questions before building: whether the Tuya module shares the same bus (a second master on one RS485
bus is not allowed), and the DIP-switch address.

## Questions with the manufacturer (sent 2026-12-04, `powerworld_email_2026-12-04.md`; one consolidated follow-up on the capacity shortfall and the floor's parameter is drafted in its § Follow-up, not yet sent)

1. Why R12 = 40 Hz for this compressor, and is 35 or 30 acceptable in their application (item 1; the parameter itself is identified; the unit has run at 35 Hz with both valve floors at 70 since 12-05, on the owner's decision). In the drafted follow-up: whether the label of 0x0061 ("hot water mode") is narrower than its function, since it floors the heating valve.
2. Outdoor bands of the valve tables, and whether 250 / 90 are right for band 03 (item 2).
3. Separate heating maxima per mode (minor).
4. Flow figure measured or calculated; power coefficient 75 (item 5).

If no answer comes: steps F1–F5 above proceed on the log's evidence with the abort rules; item 2 (F6, A01 30 → 25 s) is approved and goes ahead on 12-05, ahead of
the 12-07 judgement of F2; the compressor's own range (15–110 rps) is the independent source that a lower R12 is not a hardware
question.

| 16 | P14 ambient − coil difference 5 → 6 or 7 K | wait: after the probe move | 18/25 onsets at the threshold, no frost signature (findings 12-07 17:00) | approach drift after the change |
