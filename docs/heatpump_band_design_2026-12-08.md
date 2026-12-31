# Heat pump band redesign — draft 2026-12-08 07:20, revised 08:15 after the adversarial review (owner's decision pending on every parameter step; the § 5 step 0 baseline was run 07:57–08:05 through DP 1)

> A working design, partly carried out: § 4 and § 7 carry each row's status. Still open: the first band 04 start at A18 160, band 03 (A17) after it, P14 7 (`TODO.md`). The reasons under § 4 "Not changed" predate the boost points 45 / 65 (12-16) and the hourly heating curve (12-27).

Owner's request (12-08 07:08): understand the open-valve regime of the night of 12-07/08, redesign the configuration safely, band by band,
without waiting for Power World. The owner's premise "the 35 Hz floor caused it" is examined in § The floor premise. Figures: `tools/hp_analyse.py starts` (band map) and `boost` (boost samples by valve bucket and minutes since the last defrost onset),
both added 12-08 07:30 and run over 12-02 00:00 .. 12-08 07:00; the first draft's one-off tables were replaced by their output at 07:40
(the same figures to the sample). The Odroid was unreachable 07:22–07:28 (ZeroTier up on the Mac, host down); no data lost. Evidence marks as in
the reference doc: ✔ confirmed, ≈ by matching, ? guess.

## 1. What the records show

**Band map (first valve opening of each run against the probe at the start).**

| probe at start | first opening | band | evidence |
|---|---|---|---|
| −4 … +2 | A17's value in every era (250, 220, 200) | **03** ✔ | 160 starts 12-02 .. 12-07; 250 / 220 are unique to A17 |
| −5 (12-08 02:49) | 200 | **04** ≈ by the superheat test | A06 (121[9]) closed the valve, A05 (121[8]) did nothing (the valve was already flat at 316 before the A05 write, so that was no response either way); 200 is also A17's value, so the opening index is unconfirmed until the A18 write shows at a start (§ 7 item 1) |
| +5, +8 (12-07 10:25, 11:59); +8 to +11 (12-10) | 300 | **01** ✔ (12-10: 300 at probe 8–11, 260 at 7) | bands 01 and 02 were both 300 until A16 → 260 at 12-07 12:18; the 12-10 starts settle it: probe 8–11 at 300 = band 01 (findings 12-10 18:59) |
| +7 (12-10 11:03) | 260 | **02** ✔ | first opening 260, A16's value (findings 12-10 18:59) |
| below −7, or +3 … +4 | — | 05–07 never observed | |

The band 03 / 04 boundary lies between −4 and −5 (probe at start). The warm boundary of band 03 is at least +2. At its old position (until 12-08 12:54) the sun-heated probe
(8–13 K high with the fan off) picked the warm bands on sunny days, so the band map above is by the probe's reading, not the air's (the shaded position reads right in sun, findings 12-31 03:50).

**Boost efficiency depends on the valve position, not the band** (compressor ≥ 64 Hz, valve < 440, 30-s samples since 12-02).

`hp_analyse.py boost "2026-12-04 12:00" "2026-12-08 07:00"` (after the compensation change of 12-04 11:45, so the heat figures are comparable),
split by minutes since the last defrost onset so the warm coil after a defrost is controlled for:

| valve during the boost | 0–10 min after a defrost onset: n, COP, heat | 10–60 min: n, COP | no defrost within 60 min: n, COP | superheat med / max | discharge med / max |
|---|---|---|---|---|---|
| ≤ 100 (at or near the limit) | 92, **2.42**, 12.2 kW | 3, 2.08 | — (none on record) | 4 K / 13 K | 63 °C / 72 °C |
| 101–160 | 27, **2.31**, 11.7 kW | 1, 2.13 | — | 4 / 5 | 56 / 61 |
| 161–220 | 25, 2.08, 10.9 kW | 54, 1.96 | 198, 1.86 | 6 / 9 | 53 / 59 |
| > 220 (band opening 250, drift-open) | 45, 1.94, 10.2 kW | 123, 1.76 | 679, 1.73 | 6 / 9 | 53 / 57 |

Read within one column (the first 10 minutes after a defrost onset, the same coil state), the COP rises step by step as the valve closes:
1.94 → 2.08 → 2.31 → 2.42. The defrost state itself is worth 0.21 (1.94 against 1.73 at > 220; the 07:20 draft's 0.05 pooled data across the
compensation change and understated it, reviewer finding 4). So the valve position, not the warm coil,
carries the difference (the coil sensor reads colder pinned, −7 against −4, the wet-coil reading noted at 05:45). **What is not on record:**
a pinned boost at a cold start; every ≤ 160 boost sample follows a defrost. Pinned high-speed rows without one: the hourly floor rises
(60 Hz, valve 80, 23:40 and 00:40: 9–10 kW at 4.5 kW, COP 2.0–2.2) and a load-driven rise at 07:52–07:54 (59 Hz, valve 80, coil −10, return
47–48: 9 kW at 4.5 kW, **COP 1.95–2.03**), against the open-valve modulation of the same run (51–65 Hz, COP 1.3–1.45: +40 %) and the capped
boost at valve 188 (02:57, 60–65 Hz, COP 1.67: +20 %). The post-defrost 2.42 therefore carries some warm-coil and low-return credit; a
pinned cold-start boost at return 43–45 is expected near 2.1–2.2. Range for the boost gain: 15–30 %; night 2 measures it. The controlled test of 05:59 at a constant 56 Hz
(+35 % heat at constant power as the valve closed 251 → 176) is the same fact at matched frequency. One sample at 13 K superheat is the
high mark; discharge never passed 74 °C in 127 pinned boost samples (the controller opens the main valve at 90 °C, 123[1]; trip 120, P06).

**Closing time after the drop** (from the first sample under 45 Hz to the valve at ≤ 85, runs that reached it; a one-off aggregation over
`raw`, not yet a subcommand):

| initial opening | runs | reached the limit before the stop | median closing time |
|---|---|---|---|
| 250 | 128 | 49 | 20 min (12-02 .. 12-06; the binding floor was higher then, so the count is low) |
| 220 | 19 | 13 | 15 min |
| 200 | 16 | 11 | 12 min (11.5 min at best) |

About 7–10 steps a minute (a 35-step jump at the drop, then about 7 a minute: 164 → 80 in 12 min on 12-07 22:39). A run whose drop is shorter
than this time meets the next demand rise with the valve open. **That alone does not enter the poor branch** (correction 08:50 from the
baseline start, § 5 step 0): on 12-08 08:18–08:43 the drop lasted 4 min, the demand rose at valve 150 to 50 Hz and held eight minutes, and
the valve went on closing to 80 because superheat stayed 2–3 K under the 4 K target (COP 1.75 rising to 2.0). In the capped run (03:09–05:58)
superheat sat at the 4–5 K target when the demand rose and the valve drifted open. The branch is decided by the superheat loop at the demand
rise; superheat at or above the band target there is the candidate condition, two cases, unverified beyond them. The only entry on record is
the capped boost, now reverted.

**The P14 defrost condition in pinned boosts** (reviewer finding 1, reproduced 08:08 from the same `raw` dump). P14 starts a defrost when probe −
coil reaches 5 K and P10 (45 min) has elapsed; 20 of 22 onsets on 12-03..07 sat exactly at 5 K. A pinned coil reads 2–3 K colder, so in
boost samples at probe above −4 (band 03 nights) the condition was true in **75 %** of the ≤ 100 samples (n = 102), 43 % at 101–160, 19 % at
161–220, 10 % at > 220; at probe ≤ −4 in none (n = 196). None of those pinned boosts defrosted only because every one sat inside the P10
lockout of the defrost it followed; a cold start has usually left that lockout. **Consequence:** at band 03 temperatures a near-limit
opening makes most boosts defrost-eligible, about one defrost per P10 interval, each costing 10 K of return and a recovery boost. Band 04
goes first; band 03 waits for P14 5 → 6 / 7 (DP 119[7], tracker item 16), and every night is judged with `hp_analyse.py defrosts`.

## 2. The floor premise

R12 35 did not put the valve in the open branch, and R12 40 would not have closed it:

- 12-08 03:12–03:14, demand at 40 Hz with the valve at 181–186: 4 kW. That is the row R12 40 would have produced.
- 12-08 06:43–06:45, demand at 47 Hz with the valve at 80: 7 kW at 3.49 kW, COP 2.0. A load above the floor's output ran efficiently.
- 12-04 (R12 40): the floor's 7 kW covered the −2 °C load pinned; the pump cycled.

What R12 decides is whether the pump cycles (floor output above the load) or modulates (below). Which branch the modulation runs in is
decided by where the valve is when the demand rises, and that is set by the initial opening and the length of the drop. R12 40 shortens
the branch only by forcing a stop. **R12 35 stays** (findings 12-07 18:55: safe, no shown gain either way; 12-08: not the cause).

## 3. Design principle

Start every run with the valve where the efficient state is, instead of 120–170 steps above it with 12–20 minutes of closing to do.
The factory already does this in its two coldest bands (openings 120 and 100). It moves the boost from COP 1.7–1.9 toward 2.1–2.4 (§ 1) and
removes the descent phase (COP 2.0–2.1 for 12 minutes a run). Expected size: **an everyday gain of 2–5 %** of a day's electricity (boost COP
+15–30 % at 20 % of a run's heat, plus the descent phase). **Correction 08:50:** the draft also claimed an avoided loss of 30–60 % on nights the
poor branch would appear (0.75 against 0.46 kWh electricity per kWh heat on 12-08, 10–15 kWh a night), on the premise that a demand rise
meeting an open valve enters it. The baseline start (§ 5 step 0, § 1) refuted that premise: an uncapped start at 200 met the rise open and
pinned anyway. The avoided loss has no instance at an uncapped start, so it is **not** a benefit of the opening steps; the only entry on record
is the capped boost, reverted. What the steps are: a boost-efficiency change, judged per paired boost. The notification (§ 7 item 6) stays as
the detector for an entry we cannot yet predict. **Predicted side effect:** without the descent, band 03 runs shorten by about the 12 minutes it took, so starts/h rise (250 → 220 → 200
already moved 1.47 → 1.67/h at 23–36 min runs; expect about 1.9–2.1/h at 20–24 min). The whole-window figure did not move with those
steps because the boost's share rose while its COP did not; this time the boost's COP is what changes. The judgement is therefore split:
one night settles safety, alternating nights (three at each value) settle efficiency with `window`, and starts/h is reported, not gated.

## 4. Per-band table (current → proposed)

| band | opening (DP) | probe at start | share of starts | opening now → step 1 → step 2 | target superheat | lower limit | status |
|---|---|---|---|---|---|---|---|
| 00 | A14 121[17] | warmest, unseen | 0 | 350, keep | 7 (A02) | 100 | unobserved: no change until seen |
| 01 | A15 121[18] | +8 … +11 (17 starts 12-10..12-16) | few | 300, keep (per-run of ideal 0.407–0.420 before 12-16 and 0.386–0.432 over 5 runs on 12-16, like band 02's at 260; the same closing-time case; band 02's later runs at 200 kept the level, findings 12-31 08:59) | 6 (A03) | 100 | observed |
| 02 | A16 121[19] | +3 … +7 (76 starts 12-10..12-16) | about a third in mild weeks | **200 since 12-16 08:40** (owner go 08:36; at 260 the runs never pinned and read of ideal 0.405–0.412 against band 03's 0.442–0.452; findings 12-16 08:13, 08:40) | 6 (A04) | 80 | observed; day one read prediction A met (band 02 runs 0.43–0.48 of ideal at probe 3–7, 16 pinned samples in the 200 group, findings 12-17 00:0x); no separate second-night verdict is on record, `bands` reads 0.455 to 0.476 at probe 4 to 8 for 12-28 to 12-31 (findings 12-31 08:59) |
| **03** | **A17 122[0]** | −4 … +2 | ~95 % | **200 → 160 → 140 → 100** | 7 (A05) since 12-08 16:46 (§ 7 item 8) | 80 (A33) | observed; most of the season's hours |
| **04** | **A18 122[1]** | ≤ −5 | 1 | **200 → 160 → 140 → 100** (owner 12-08 17:30: safety first, 160 before 140) | 7 (A06) since 12-08 16:46 (§ 7 item 8); 6 K a later single-night step if the defrost rate or the descent figures ask for it (owner's decision pending) | 80 | observed; the cold nights where the load exceeds the floor |
| 05 | A19 122[2] | unseen (below −7) | 0 | 190 → mirror band 04 once proven, before a colder spell | 4 (A07) | 80 | unobserved; the HA automation selects Powerful below −9 °C |
| 06 | A20 122[3] | unseen | 0 | 120, keep | 4 | 60 | factory already near the limit |
| 07 | A21 122[4] | unseen | 0 | 100, keep | 4 | 60 | factory already near the limit |

Stored values are half the displayed steps (160 → 80, 140 → 70, 100 → 50). Step 1 (160) is the upper edge of the 101–160 bucket and 140 lies inside it (COP 2.30, superheat ≤ 5,
discharge ≤ 61 °C, 28 samples; findings 12-08 17:31 reads 160 as the lower edge of the 161–220 bucket, COP 1.87–2.08, n 335: the edge convention is unchecked); the last step (100) lies inside the ≤ 100 bucket (127 samples, all post-defrost: a cold coil at a cold start is the
untested case, which is why the softer step goes first, owner 12-08 17:30).

**Not changed, and why** (each a mechanism that would need a failure it alone stops):
- **A01 25 s:** the closing speed matters only for a valve that has distance to close; at 100–140 it has 20–60 steps.
- **Lower limits 80:** the binding floor is the efficient state; nothing below 80 was ever read (0x0061 = 70 floors every band anyway).
- **Band target superheats (changed 12-08 16:46, § 7 item 8):** pinned, the loop already asks to close (superheat 1–3 K under every target). A higher target closes an open
  valve in modulation (7 K: 316 → 80 in 25 min, 12-08 05:59). It stays the **recovery lever** in this plan. The reviewer's alternative (finding
  5): a standing 6–7 K in bands 03 / 04 acts on what sustains the poor branch (the 4–5 K target drifts the valve open), where the opening
  step acts only on its entry; it is untested as a standing setting and shares the colder coil of § 1, so the same P14 check applies. Live as
  § 7 item 8 since 12-08 16:46 (7 K in both bands, owner go 16:44).
- **Frequency points 70 / 75:** the 60 Hz cap was how the poor branch was entered (a boost that cannot overshoot gives no drop); a lower
  maximum does not cut the boost's cost (Silent cycle 12-07 21:20, capped run 12-08 02:50).
- **R12 35:** § 2.
- **P23:** the owner's comfort decision (29 → 28 planned); kept out of the judged windows except as the baseline start below.

## 5. Sequence (one write a night, whole-set diff, timeline row, one watcher)

0. **Baseline: done 07:57–08:05 (owner's go), through the power switch DP 1 (`tools/power_write.py`, read-back and whole-set diff, no side
   effect).** It is a power cycle, not a natural stop (reviewer finding 3, confirmed in `raw 07:56..08:12`): power read 0 W instead of the
   normal off period's about 100 W, so the circulation pump stopped too; the return sensor then read a stagnant pipe (48 → 44 in 5 min against
   about 0.6 K/min with flow) and jumped back to 47 when flow resumed, so the start came 1 K shallower and 7 min after the stop; the compressor
   began at 29 Hz, a slow start no natural restart showed. Question it answers: does the valve reach 80 before the demand rises, or does the
   open branch appear at an uncapped start? Recovery if it does: A06 4 → 7 K until the valve is at 80, then restore (25 min, proven). Result
   in the findings log. P23 29 → 28 would not have produced a stop (0.8 K against a stop rule at target + 1…2 with the floor under the load).
1. **Night 2: band 04 only** (probe ≤ −5 at 22:00; if the night is milder, nothing is written): A18 → 160 (owner 12-08 17:30, safety first; 140 the night after a proven 160). Expected state first: the first
   opening must read 160 (`starts`); if it reads 200 the index is wrong, stop, attribute nothing. Safety on the first three boosts and the
   first hour: discharge ≤ 85 °C, superheat under 15 K, fault 0, defrosts per compressor-hour not above 0.33 (discharge − outlet is logged, not a bound: § 5 note)
   (`defrosts`; the P14 rule reads probe − coil and a tighter valve pulls the coil colder); valve ≤ 85 before the demand rises. Efficiency
   per boost, not per window: `window` cannot show 2–5 % in three nights (five same-setting windows: SD 0.015 on 0.49, so about 17 nights per
   arm for 3 %); pair each cold-start boost at the new opening (160, later 140) with open cold-start boosts at the same probe ± 1 K and return ± 2 K on the alternate
   night (`boost`), keep `window` as the net figure that includes the defrost cost, hold P23 fixed through the whole series; starts/h reported.
2. **Band 03 (A17 → 160, later 140) only after P14 5 → 6 / 7 is in place (§ 7 item 7) and band 04's result is read**, same judgement; before that, 75 % of
   its pinned boosts would be defrost-eligible (§ 1).
3. **Nights 4–5:** → 100 in a band whose 140 held with margin (discharge ≤ 75 °C in every boost).
4. **Band 05 stays at 190** until one band 05 start at 190 is on record: below −9 °C the HA automation selects Powerful (85 Hz boosts), outside
   every pinned sample (64–75 Hz).
5. **Revert rule:** any boost with discharge ≥ 85 °C, superheat ≥ 15 K on two consecutive reads, or a fault code, or three defrost onsets in 4 h: back
   to the previous value at once. *Discharge − outlet under 5 K is not a revert bound* (changed 12-08 11:10): a four-day replay showed it reads under
   5 K for 4–15 min after every compressor start and for 10 min in normal band 02 descents at 35 Hz, and a closing step raises the margin, so it is no
   failure path of this series; the watcher logs it (five consecutive reads, outside the 20 min after a start or a defrost) and the morning read judges it.
   Cloud writes to DP 122 (A17, 12-06 21:40 and 12-07 12:00) and DP 121 (A16, 12-07 12:18; A05 / A06, 12-08) showed no side effect; the
   whole-set diff still runs after every write.

**Watch (read-only, recorder):** valve ≥ 83 after the first boost, superheat ≤ 0 or discharge − outlet under 5 K (log), discharge ≥ 85 °C, a
defrost onset, fault ≠ 0. The poor-branch signature lives in the HA automation (§ 7 item 6), which is permanent; a watch is not. The recorder stores rows only on change; the watch compares the latest rows, never
waits for two equal ones.

## 6. Open

- Do the opening, target and limit tables share one band index? Tonight's test is consistent with it (band 04 opened at 200 and A06
  responded) but 200 is also A17's value, so it is not proof. A start in band 03 after the A17 change shows it: the opening changes, then
  A05 (not A06) should move the valve.
- The thresholds of bands 00 and 05–07 (300 = band 01 at probe 8–11 and 260 = band 02 at probe 3–7 are settled, `bands` 12-10..12-16).
- Why an open valve starves this coil at 55–70 Hz (capacity −30 % at target superheat): circuit (charge, restriction) or sensor placement;
  tracker item 15; a gauge check by an installer. The redesign works around it, it does not explain it.
- Band 04 has one start on record. Its values are proposed from band 03's data and tonight's test.

## 7. Planned configuration (draft 07:55, revised 08:15 after the review; item 5 done, the rest pending the owner)

Every value the plan touches, with the live value as read from the shadow at 06:25 (DP 121 / 122 / 119) and the parameter timeline.
Stored = Tuya array value (valve steps are stored at half the displayed value). "Owner" = the owner's go before each write.

| # | parameter | code, DP[index] | live (stored) | step 1 (stored) | step 2 (stored) | when | judged by |
|---|---|---|---|---|---|---|---|
| 1 | heating band 04 initial opening | A18, DP 122[1] | 200 (100) | **160 (80) since 12-08 17:31** (140 written 09:26, 09:50 and 11:10, undone twice by watcher false reverts 09:47 and 10:29, never started at; owner go 17:30 "safety is priority": 160 first), watcher v4 on the Odroid since 11:45 (`param_watch.sh`; onsets counted only at probe ≤ 0 °C after the history replay would have reverted twice on the sunny afternoon of 12-07; margin bound logs only, `DMO_REVERT=1` restores it as a revert) | 100 (50) | first; control = the natural band 04 start 08:59 at 200 (findings 09:30) | first opening reads 160 (`starts`), else stop; § 5 bounds on the first three boosts; valve ≤ 85 before the demand rises; paired `boost` COP; `defrosts`; `window`; starts/h reported |
| 2 | heating band 03 initial opening | A17, DP 122[0] | 200 (100) | 160 (80), then 140 (70) | 100 (50) | only after item 7 and item 1's result | same |
| 3 | heating band 05 initial opening | A19, DP 122[2] | 190 (95) | keep | — | not until one band 05 start at 190 is on record (Powerful mode below −9 puts boosts at 85 Hz) | — |
| 4 (**28 written 12-08 08:48**) | ambient reference point | P23, DP 118 (dashboard) | 29 | 28 | 27 if the room keeps rising after two nights | superseded 12-27: the hourly heating curve writes P23 | indoor temperature over two nights; kWh per degree-day |
| 5 | baseline start | power switch DP 1 (`tools/power_write.py`) | — | off 07:57, on 08:04 at return 44 | — | **done** (a power cycle, not a natural stop: § 5 step 0) | does the valve reach 80 before the demand rises (first uncapped band 04 start on record); findings log |
| 6 | poor-branch notification | HA automation (`heatpump_automations.yaml`) | none | **live 12-08 09:25**; today (`heat_pump_open_valve_modulation`): 38–68 Hz, valve > 120, superheat ≥ 4 K, run at least 15 min old, for 15 min | — | done | checked by hand when written; replayed since by `hp_analyse.py alerts` (fires 12-08 04:39 and 05:08, 0 on healthy runs 12-02 to 12-09) |
| 7 | ambient − coil difference to defrost | P14, DP 119[7] | 5 | **6 written 12-08 09:54** | 7 after two nights | before item 2 (was tracker item 16, queued behind the probe move; the review moves it ahead of band 03's step) | `defrosts` per compressor-hour over two nights against 0.14–0.33; coil at defrost onset |
| 8 | band target superheats, standing (reviewer's alternative, option) | A05 / A06, DP 121[8] / [9] | 5 / 4 | 6 / 6 or 7 / 7 | **live 12-08 16:46** (7 / 7, owner go 16:44); A06 6 K a later single-night step if the defrost rate or the descent figures ask for it (owner's decision pending) | owner's option instead of, or after, items 1–2 | acts on what sustains the branch; standing since 16:46, predictions in findings 16:50; same P14 check as item 7 |

**Unchanged, by decision (each with its failure path checked in § 4):** R12 35 (DP 120[2]); frequency points 30 … 85 in 5 Hz steps
(DP 119[10]–120[1], points 9 / 10 at 45 / 65 since 12-16 08:45; 70 / 75 when this table was written); A01 25 s (121[4]); band target superheats 7, 6, 6, 7, 7, 4, 4, 4 K (121[5–12]; A05 / A06 at 7 since 12-08 16:46); band lower
limits 100, 100, 80, 80, 80, 80, 60, 60 (122[13]–123[0]) and the minimum opening 0x0061 70 (123[3]); bands 00–01 and 06–07 initial openings
350, 300, 120, 100 (121[17–18], 122[3–4]; band 02 A16 260 → 200 at 12-16 08:40); P01 5 (since 12-09 08:55); P22 on; P25 0 (reduce frequency and keep running); mode Smart (DP 2); D06 70; in/out
compensation −0.6 K. Never: DP 124 by cloud, DP 125.

**Write procedure, each step:** timeline row first; `tools/param_write.py parameter_group_5 <index> <stored>` (DP 122 = parameter_group_5)
with read-back and whole-set diff; a watch armed before the first boost with the § 5 bounds; the revert (previous stored value) ready as
one command; one write per night, no other change on the device that night; findings entry with the first three boosts read with `raw`.

**Revert rules (§ 5):** discharge ≥ 85 °C, superheat ≥ 15 K on two consecutive reads, a fault code, three defrost onsets in 4 h (watcher), or defrosts
above 0.33 per compressor-hour over the night (`hp_analyse.py defrosts`): back to the previous value at once, then the whole-set diff. Discharge − outlet
under 5 K is logged only (§ 5 note).

**What ends the plan early:** three cold-start boosts at the new opening (160, later 140) reading no better than their paired open boosts at 200 (same probe ± 1 K, return
± 2 K, `boost`), or a defrost rate above 0.33 per compressor-hour: the post-defrost samples did not transfer to a cold coil, the opening
stays at 200, and item 8 is reconsidered.
