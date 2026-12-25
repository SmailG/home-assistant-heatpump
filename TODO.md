# Open items

One line per open item with where it is tracked; the detail, verdicts and evidence stay there. Replace a line when its state changes; remove it when closed.

## Next items, 2026-12-17 (owner 00:30: "the next items to follow up on with the reasoning behind each")

In order. Items 1 to 3 are tool work on data already on disk; nothing here is a write to the pump.

1. **Post-stop heat integral on bus rows** (`hp_analyse.py`, new subcommand). Why: the audit (findings 12-17 00:1x) showed the board's heat reads 0 from the first row after a stop while the water is still 1–2 K split, so any heat a lagging outlet sensor pushes past the stop is never metered. If the 5 min after each stop carry about 0.06–0.08 kWh at flow × (outlet − inlet − off baseline) × 1.163, the start deficit is a metering lag, not a loss, and candidate J (shell warm-up) loses its size. If they carry nothing, J stands. Bus rows only (0.1 K water temperatures, from 12-16 23:31). Spec J, test (2).
2. ~~**Condenser liquid − outlet by run-age bin**~~ — **Done & settled (12-18 15:42):** `gap` `liq-out`/`ret-liq` columns and `raw --detail` show `liq - out = -4.3 K` already at `3–8 min` (`n=322`) and `ret - liq` falling `+0.4 -> -1.1 K` across `12-18 02:07` boost, killing Spec `C''`.
3. **Probe − suction gas at a fixed 39 Hz, ramp-up against step-down** (`gap --age` on the two 39 Hz phases). Why: A (pressure drop with mass flow) and F (heat flux) were killed on measures K redefined, so both are untested; at equal speed they differ only in duty (3.1–3.6 against 4.2–4.7 kW), F predicts a larger air-side gap in the step-down, A predicts none. Spec A / F.
4. **The 45 Hz step's judge: `window` el/heat and starts per hour at matched probe** (probe ≤ 3 and ≥ 8 only, band 02 carries A16), 45 against 49. Why: lift-normalised it is a wash on the band 01 control (findings 12-17 00:0x), but a slower boost works through lower lift and longer runs, which the lift-normalised figure removes by construction; the 12-16 evening read el/heat 0.375 at ideal 5.81 against 0.436 at 5.39, unmatched. Decide revert or keep on that table, never on ofid.
5. **The lever the audit points at: fewer, longer runs.** Why: at matched age and lift the boost and the floor read the same by 15–30 min; the loss is paid once per start (about 0.06–0.08 kWh of heat if J holds, item 1 decides). Candidates, in the order of the cycling plan: the restart differential (P01) 5 → 6 (one write, judged by starts/h and `window` at matched probe; the room swing is 0.1 K per cycle today), then the curve level, then the floor. Not before items 1 and 4.
6. **Band 01 initial opening (A14) 300 → 260** after band 02's second night confirms A16 200 (findings 12-17 00:0x, `bands`). Why: band 01 (probe 8–11) sits on the same 0.40–0.42 plateau band 02 had at 260, from the same mechanism (the valve's closing time from 300 exceeds the floor phase); it is 8 % of starts in mild daytime, so the softer step first and only on band 02's evidence.
7. **Pinned-floor superheat over a cold night on the bus** (`hydro` pinned bSH, bSHp10). Why: the first reading is 1.7 K median on 13 rows (12-17 00:1x); the wet-suction alert's 1 K bound and the floor-limit (A33 80) decision both rest on where the floor really sits.
8. **Base-plate cable relay** (tracker item 27, owner's call; hardware). Why: 108 W whenever the probe is at or under 2 °C, about 2.6 kWh a cold day; its job is defrost water, so on during a defrost and 40 min after it would do.

## Pending owner decisions (device changes)

- **Away heats only in the lower tariff (12-25): the first Away is the judge.** `hp_analyse.py tariff` starts high = 0 while the return stays above 14 C (0 C outside and above); read back the first P23 = 0 write, never tried on this pump. Findings 12-25.
- **Mild floor: on or off?** One decision per block since 12-25, toggle off, target 35. Evidence for about 38 above 9 C outside: `roomhold`, findings 12-25. Owner's switch on the dashboard.
- **Standby valve position (A42) 80: first defrost and first off period at probe <= +2 C, unguarded** (no watcher). When either has happened: `hp_analyse.py defrosts`, `alerts` and `offperiods` from "2026-12-18 21:36", against the 27 cold off periods 12-16 23:35 to 12-18 19:05.

- **C14 C-phase current compensation 8.2 A since the 2.2.0 update** (C13 0.3 A; both 0.0 before): unknown effect on this single-phase unit; watch `hydro` machine current and W at 49 Hz, then decide whether to put 0.0 back at the display: reference doc § Open; findings 12-14 16:23.

- **Curve judge** (findings 12-10 04:52, 05:48; restarted on 6 / 39, findings 12-14 15:04, 16:35): a one-sided miss is corrected by rotating the slope about +1 °C, not by moving P23 up and down (owner 12-10 05:47). P01 5: `window` 1.44 starts/h on day one at probe 2–9 (predicted < 1.5), the matched-probe pair still to come.
- Restart differential (P01): 5 since 12-09 08:55 (owner); judge starts/h and run length at matched probe against the P01 4 runs: `docs/heatpump_cycling_plan_2026-12-09.md` § 4.
- Floor frequency (R12) 35 → 32 with the low-side watcher (30 is out: 0.9 Hz above the 29.1 Hz natural frequency); the suction-gauge gate and the 33.3 Hz natural frequency: same plan § 2.
- Smart boost points R08 / R09 45 / 65 live since 12-16 08:45 (50 / 65 from 12-09 04:4x, 55 / 70 from 03:33, 60 / 65 from 02:22): the judge of the 45 step is the next-but-one item and the boost-loss item below; plan § 5a.
- Demand-gated, room-bounded pause (built on the Odroid, replayable) once the room-hour count justifies it: same plan § 3.
- **Boost loss and start inefficiency, spec `docs/heatpump_boost_loss_hypotheses_2026-12-16.md`:** audited 12-17 00:1x. The two observations read as one start transient (matched-age ofid equal); the A05 7 → 6 test is dropped (band target does not set the boost superheat, bus rows); A and F reopened as untested; J (warm-up) leads. Queued tool work: `gap` table B with a lift filter, a post-stop heat integral on bus rows, condenser liquid − outlet by run age. The 45 Hz step is judged on `window` el/heat and starts/h at matched probe (findings 12-17 00:1x).
- **Frequency point 9 (R08) 45 since 12-16 08:45** (the whole day reads a wash on the band 01 control, findings 12-17 00:0x): watch boost Te / c-Te / fan / discharge − outlet (`hydro --by opening --probe -1 2`), run length and starts/h (`runs`, `window`), `alerts` for the open-valve and collapse margins, a cold start with no floor phase; predictions A / B in findings 12-16 08:45.
- **Band 02 initial opening (A16) 200 since 12-16 08:40** (watcher A16 24 h on the Odroid): prediction A = pinned samples appear at probe 4–7 and of ideal 0.44–0.46, B = no pinned samples and 0.40–0.42; day one reads A met (band 02 runs 0.43–0.48 of ideal at probe 3–7, 16 pinned samples in the 200 group), the second night is the rest of the judge by `bands` and `hydro --by opening --probe 4 7`: findings 12-16 08:13, 12-17 00:0x, tracker item 2. The watcher runs on the Odroid until 12-17 09:27.
- Band 04: forced DP 1 off / on at probe ≤ −5 for the first start at 160; `DMO_REVERT=1`; A06 6 K later; band 03 A17 → 160 after a start at 160: `docs/heatpump_band_design_2026-12-08.md` § 7.
- Defrost difference P14 7 after two nights; A01 20 s and the opening steps on alternating nights (A01 30 s showed no effect either way, findings 12-10 16:44, 17:06): `docs/heatpump_potential_optimisations.md` items 16, F6.

- **P23 by tariff block, forecast-gated room trim, at the four boundaries, live since 12-16 (revised 15:4x)** (38 / 39 / 40; the −1 trim only for a block whose forecast mean ambient ≤ 3 °C; forecast step verified at the 16:00 write on 12-16 (6 forecast hours, 5.3 °C) and the 22:00:08 write (P23 40, preload, 9 forecast hours, 2.3 °C); judge over three nights by `room` binned by probe, OFF hours left out, against the 12-09..12-15 rows by the P23 in force; tracker item 26)
- **Base-plate heating cable** (owner-added, 108 W at probe ≤ 2 °C in off periods): read the bus flag during runs on a cold night (0x0005 bit 0, read-only: the cable cannot be switched from the cloud or the bus), then a Tuya Wi-Fi relay in series with its live lead from spade ⑳, power-on state ON, with a post-defrost duty: item 27.
- **Install the Home Assistant companion app** so `notify.notify` exists: until then the new alerts (DP 1 off, external parameter change, stale data) reach only the persistent-notification pane.

## Judgements waiting for data

- Mild-regime efficiency difference 12-12/13 against 12-09 to 12-11 (about 4 % of ideal, cause unknown, the board excluded): a dry mild day with the RS485 board live (since 12-16 23:31), then `cycle` at matched ideal COP against the 12-10/11 bus hours; `docs/heatpump_potential_optimisations.md` item 25.
- Curve P24 6 with P23 by the rule (6 / 39 from 12-14 16:01 to 12-16 07:56; 6 / 38 from 12-13 20:53 ran the first night in the unpredicted 1–6 °C band and the room fell 24.1 → 23.8): three-night judgement restarts on 6 / 39, hourly `room` binned by probe with the 1–6 °C band included, against the 7 / 34 control rows (12-10 20:00 – 12-11 03:00 held 24.0–24.1 at probe 4.6–6.1; 12-11 17:00 – 12-12 00:00 rose 24.1 → 24.3 at 3.2–5.4); `docs/heatpump_potential_optimisations.md` items 3, 4 (findings 12-14 15:04, 16:35).
- Floor superheat by the bus: `hydro "2026-12-10 18:00" "2026-12-11 07:00"` with pinned nbus ≥ 30 and pinned bus superheat p10 ≥ 1.0 K (written before the data, findings 12-10 16:44); under 0.5 K the lever is A33 80; with nbus < 30 the question stays open. The notifications read the merged `*_best` stream since 12-11 01:30 (`alerts` replay 12-10 13:30 – 12-11 01:25: 0 fires).
- Bus flags on a cold night: the chassis (base-plate) heater flag against the off-period draw (108 W at probe 1 against 23 W at probe 11), and the backup heater flag (0x0005 bit 5) at ambient under P26 4 °C (reference doc § Modbus protocol, output flags; tracker item 23).
- Band 03 / 04 target superheats 7 K (12-08 16:46): the first cold night with long floor runs, `phases`; findings 12-08 16:50 predictions A / B.
- Band 04 initial opening (A18) 160: the first start at probe ≤ −5, `starts`, paired `boost`; the watcher must be re-armed before it (the 12-09 17:28 run was armed for 24 h, so it ended 12-10 17:28 at the latest).
- The ambient probe's new position: the first sunny off period (tracker item 17).

## Repo and tooling

- Sniffer: the unidentified bus registers 0x0036 / 0x0037 against heat output and COP over a longer capture, (the board has run from the display's 12 V since 12-16 23:31; tracker item 23).
- Old-position probe lines still to update after the move: tracker 127/147, plan 97/242, band design 20, reference 386/706, skills hp-report, hp-watch (handoff 12-08).
- Post-defrost starts read the probe warm (defrost heat on the intake side) and may pick a wider band (06:29: +2 → band 02, opening 260, of ideal 0.407). Count the band and the run figure at the next five post-defrost starts before judging (findings 12-09 07:05).
- Historical `window` / `cycle` figures that contain a defrost were inflated by about 1 kWh heat per defrost until 12-09 07:40 (heat sensor unsigned; all-time el/heat 0.495 → 0.512). Re-derive before reusing any of them: the 12-07 night comparisons, the spread figure 0.47–0.51, the daily table in the tracker (findings 12-09 07:40).
- Defrost exit temperature (P13, 15 °C, DP 119[6]): the coil overshot to 39 °C at the 06:22 defrost; about 0.3 of the 0.91 kWh extracted came after the crossing. Candidate factory step after more defrosts are read with the armed detector (findings 12-09 07:40).

## Elmir's Vivax (Midea Mars), separate unit

- Elmir reads the pump over Modbus through an EBYTE Wi-Fi gateway into HA on his PC, which records nothing while the PC sleeps; move it to the Odroid. Owner asks Elmir on 12-17 for the gateway model, IP, mode and his `modbus:` block; Elmir puts the gateway in STA mode on his main Wi-Fi with a static IP, Modbus TCP on 502, 9600 8N1. Open owner decision: separate HA container on the Odroid (recommended) or the existing HA: `docs/vivax_mars_elmir_integration.md` § 4.
