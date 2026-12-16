# Open items

One line per open item with where it is tracked; the detail, verdicts and evidence stay there. Replace a line when its state changes; remove it when closed.

## Pending owner decisions (device changes)

- **C14 C-phase current compensation 8.2 A since the 2.2.0 update** (C13 0.3 A; both 0.0 before): unknown effect on this single-phase unit; watch `hydro` machine current and W at 49 Hz, then decide whether to put 0.0 back at the display: reference doc § Open; findings 12-14 16:23.

- **Curve judge** (findings 12-10 04:52, 05:48; restarted on 6 / 39, findings 12-14 15:04, 16:35): a one-sided miss is corrected by rotating the slope about +1 °C, not by moving P23 up and down (owner 12-10 05:47). P01 5: `window` 1.44 starts/h on day one at probe 2–9 (predicted < 1.5), the matched-probe pair still to come.
- Restart differential (P01): 5 since 12-09 08:55 (owner); judge starts/h and run length at matched probe against the P01 4 runs: `docs/heatpump_cycling_plan_2026-12-09.md` § 4.
- Floor frequency (R12) 35 → 32 with the low-side watcher (30 is out: 0.9 Hz above the 29.1 Hz natural frequency); the suction-gauge gate and the 33.3 Hz natural frequency: same plan § 2.
- Smart boost points R08 / R09 50 / 65 live since 12-09 04:4x (55 / 70 from 03:33, 60 / 65 from 02:22; every run at probe +1 on prediction A, findings 03:10, 04:05, 04:30): judge the 50 Hz boosts over the 12-09 daytime by `window` kWh at matched probe; the first cold start at 65 by pinned minutes and the open-valve notification; next candidate point 9 → 45 / 40 (the boost as a floor run, findings 04:1x reasoning in chat, plan § 5a) (`hydro` boost Te against pinned, `runs` descent reaches the floor, boost superheat, starts/h), then 55 / 70 if it reads well: plan § 5a; the initial opening and target (A17, A05) become the next levers if the boost's superheat falls (findings 02:25). Revised 12-09 07:05: at 50 Hz the boost COP sits within 4–7 % of pinned, so this step is now worth about 1 % of run electricity (findings 07:05).
- Demand-gated, room-bounded pause (built on the Odroid, replayable) once the room-hour count justifies it: same plan § 3.
- **Boost evaporator loss and start inefficiency: candidates under test** (`docs/heatpump_boost_loss_hypotheses_2026-12-16.md`): decided 10:24 (correcting 10:17): the boost's colder Te is its superheat plus 1 K of speed, and the superheat goes with the valve position at a fixed speed (`gap` table D): lever = the valve's position through the boost (the A16 test is live), not the band target (A05 step withdrawn); K: coil sensor reads 1–3 K under the gas; G: heat figure calibrated, no bias; F out; J fixed per start (loss or sensor lag open); C'' (flash gas from lost subcooling) proposed, test = condenser liquid − outlet by valve bin; D, E after 10 runs at 44 Hz (12-17 morning).
- **Frequency point 9 (R08) 45 since 12-16 08:45**: watch boost Te / c-Te / fan / discharge − outlet (`hydro --by opening --probe -1 2`), run length and starts/h (`runs`, `window`), `alerts` for the open-valve and collapse margins, a cold start with no floor phase; predictions A / B in findings 12-16 08:45.
- **Band 02 initial opening (A16) 200 since 12-16 08:40** (watcher A16 24 h on the Odroid): prediction A = pinned samples appear at probe 4–7 and of ideal 0.44–0.46, B = no pinned samples and 0.40–0.42; judge by `bands` and `hydro --by opening --probe 4 7` over two nights: findings 12-16 08:13 and the entry after it, tracker item 2.
- Band 04: forced DP 1 off / on at probe ≤ −5 for the first start at 160; `DMO_REVERT=1`; A06 6 K later; band 03 A17 → 160 after a start at 160: `docs/heatpump_band_design_2026-12-08.md` § 7.
- Defrost difference P14 7 after two nights; A01 20 s and the opening steps on alternating nights (A01 30 s showed no effect either way, findings 12-10 16:44, 17:06): `docs/heatpump_potential_optimisations.md` items 16, F6.

- **P23 by tariff block and room band at the four boundaries, live since 12-16** (38 / 39 / 40; first write read back 12-16 07:56, an HA-start evaluation; the start trigger is a fifth point in effect, owner to decide): judge after a week by `tariff`, `room`, `window` of ideal; the Smart Grid blocked state on the SG / EVU terminals stays the long-term pause lever (pump-while-blocked unchecked): `docs/heatpump_potential_optimisations.md` item 26.
- **Base-plate heating cable** (owner-added, 108 W at probe ≤ 2 °C in off periods): read the bus flag during runs on a cold night, then a relay with a post-defrost duty: item 27.
- **Install the Home Assistant companion app** so `notify.notify` exists: until then the new alerts (DP 1 off, external parameter change, stale data) reach only the persistent-notification pane.

## Judgements waiting for data

- Mild-regime efficiency difference 12-12/13 against 12-09 to 12-11 (about 4 % of ideal, cause unknown, the board excluded): the RS485 board powered on a dry mild day, then `cycle` at matched ideal COP against the 12-10/11 bus hours; `docs/heatpump_potential_optimisations.md` item 25.
- Curve P24 6 / P23 39 (since 12-14 16:01; 6 / 38 from 12-13 20:53 ran the first night in the unpredicted 1–6 °C band and the room fell 24.1 → 23.8): three-night judgement restarts on 6 / 39, hourly `room` binned by probe with the 1–6 °C band included, against the 7 / 34 control rows (12-10 20:00 – 12-11 03:00 held 24.0–24.1 at probe 4.6–6.1; 12-11 17:00 – 12-12 00:00 rose 24.1 → 24.3 at 3.2–5.4); `docs/heatpump_potential_optimisations.md` items 3, 4 (findings 12-14 15:04, 16:35).
- Floor superheat by the bus: `hydro "2026-12-10 18:00" "2026-12-11 07:00"` with pinned nbus ≥ 30 and pinned bus superheat p10 ≥ 1.0 K (written before the data, findings 12-10 16:44); under 0.5 K the lever is A33 80; with nbus < 30 the question stays open. The notifications read the merged `*_best` stream since 12-11 01:30 (`alerts` replay 12-10 13:30 – 12-11 01:25: 0 fires).
- Bus flags on a cold night: the chassis (base-plate) heater flag against the off-period draw (108 W at probe 1 against 23 W at probe 11), and the backup heater flag (0x0005 bit 5) at ambient under P26 4 °C (reference doc § Modbus protocol, output flags; tracker item 23).
- Band 03 / 04 target superheats 7 K (12-08 16:46): the first cold night with long floor runs, `phases`; findings 12-08 16:50 predictions A / B.
- Band 04 initial opening (A18) 160: the first start at probe ≤ −5, `starts`, paired `boost`; the watcher must be re-armed before it (the 12-09 17:28 run was armed for 24 h, so it ended 12-10 17:28 at the latest).
- The ambient probe's new position: the first sunny off period (tracker item 17).

## Repo and tooling

- Sniffer: the unidentified bus registers 0x0036 / 0x0037 against heat output and COP over a longer capture, and a supply for unattended use (the board was on the Mac's USB with the Mac's capture through 14:05; tracker item 23).
- Old-position probe lines still to update after the move: tracker 127/147, plan 97/242, band design 20, reference 386/706, skills hp-report, hp-watch (handoff 12-08).
- Post-defrost starts read the probe warm (defrost heat on the intake side) and may pick a wider band (06:29: +2 → band 02, opening 260, of ideal 0.407). Count the band and the run figure at the next five post-defrost starts before judging (findings 12-09 07:05).
- Historical `window` / `cycle` figures that contain a defrost were inflated by about 1 kWh heat per defrost until 12-09 07:40 (heat sensor unsigned; all-time el/heat 0.495 → 0.512). Re-derive before reusing any of them: the 12-07 night comparisons, the spread figure 0.47–0.51, the daily table in the tracker (findings 12-09 07:40).
- Defrost exit temperature (P13, 15 °C, DP 119[6]): the coil overshot to 39 °C at the 06:22 defrost; about 0.3 of the 0.91 kWh extracted came after the crossing. Candidate factory step after more defrosts are read with the armed detector (findings 12-09 07:40).
