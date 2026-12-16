# Why the boost's evaporator runs 4 K colder, and why the first minutes of a run are the least efficient: candidates, tests, status

Spec written 2026-12-16 before the tests ran (owner 09:59: "document and spec out each candidate and run them one by one until you
find the real causes"). Each candidate has its mechanism, a prediction with a size from its own arithmetic, the instrument and its step,
the test as a command, the result that kills it, and a status line that is replaced as the tests run. Measurements and dated detail are
in `docs/heatpump_findings_2026-12-04_cycling.md` (12-16 09:4x onward). Nothing here is a pump write; a candidate that needs one ends
in a proposal to the owner with its judge named.

## The two observations

| | floor (34–37 Hz, pinned / descent) | boost (44–69 Hz) | source |
|---|---|---|---|
| probe − Te (air to saturation) | 3–4 K | 7–9 K | `hydro`, findings 12-16 09:4x table |
| coil − Te | 1–2 K | 4–5 K, flat from 44 to 69 Hz | same |
| suction superheat | 2–3 K | 4–6 K | same |
| of ideal, same window | 0.49–0.54 | 0.45 (49 Hz), 0.45 / 0.43 (44 Hz, runs 1–2) | `hydro` ofid, findings 09:5x |

And the start: the 39–40 Hz rows before the first boost (valve at the opening) read 0.39–0.44 of ideal, 25–40 % of a 16-minute run.

Instrument steps: Tuya temperatures whole degrees, heat whole kW (± 7 % per boost of 10 samples, ± 17 % at a 3 K water split), bus
(when powered) 0.5 K superheat and 0.1 K Te. A prediction smaller than the step is untestable on that instrument.

## Candidates for the boost's colder evaporator

| id | candidate and mechanism | prediction, with its size | test (command, window, control) | killed by | status |
|---|---|---|---|---|---|
| A | Refrigerant pressure drop in the coil and suction line grows with the square of the mass flow the compressor pulls, so saturation falls under the coil. | coil − Te at 69 Hz = 2.5 × that at 44 Hz (ṁ² with ṁ ∝ Hz at equal suction density; across nights ṁ ∝ Hz × ρ_suction, R290 vapour 7.2 kg/m³ at −11 °C against 8.9 at −5, so the 61 Hz cold-night row counts as about 49 and the 69 Hz row as about 60: predicted ratio still 1.9, and K per bar is larger at the lower pressure); at a 5 Hz step from 49: 0.6 K, under the 1 K step. | `hydro` boost rows across held speeds 44 / 49 / 61 / 69 (12-16 run 1, 12-10..16, 12-07/08 cap, 12-08). Control: floor rows read 1–2 K. | a flat gap across speeds. | **Killed as the main term (09:4x); residual measured 10:24: probe − suction gas 2 K at the floor, 3 K at 44–52 Hz (`gap` table A p-gas), about 1 K from the speed.** |
| C | Feed state: the controller closes the valve toward the 7 K band target during the boost; a longer superheating zone takes coil area, UA falls, the two-phase part sits further under the air. coil − Te then reads the superheat at the coil sensor, not a pressure drop. | At a fixed Hz bin the gap rises with SH, about SH − 1 K; at a fixed SH it is flat across Hz. Band target 5 → 7 K (12-08 16:46, same 69 Hz) raises boost SH by about 1–2 K. On the bus, within a boost, bTe rises as bSH falls. | `gap` table A (Hz bin × SH: n, coil − Te, probe − Te, duty) over 12-10..12-16 and 12-07..12-09; `hydro` 12-08 05:00–16:46 against 16:46–12-09 02:00 boost rows; bus: `hydro` bSH / bTe per phase on bus-live rows. Control: pinned cells (SH 2) read 1 K. | a gap that varies by ≥ 2 K with Hz at fixed SH, or no SH dependence at fixed Hz. | **Open, reframed twice (10:30).** The boost's colder Te is its superheat 5–6 K against the floor's 2–3 (gas approach flat, `gap` p-gas). What sets that superheat: not the speed (5 at 44 and 49 Hz), not the fan, not the run age, **not the valve position** (`gap --age 3 8` / `--age 8 15`: SH 5 at every bin 101–> 220 at 44–52 Hz; the unfiltered gradient was the run clock), the band target moved it 1 K for a 2 K step on 12-08. Working hypothesis: a free valve holds SH about 2 K under the target; at the limit SH is what the load leaves. Test: A05 7 → 6 one night, open-valve rule armed, read boost SH / Te / ofid at matched probe; owner's decision, small (about 1 % of the day), after the A16 and 45 Hz results. |
| F | Heat flux: Te = air − duty / UA with UA fixed; the boost pulls more heat through the same coil. | probe − Te in proportion to duty (heat − electricity): duty +12–17 % boost over floor gives 3.5 → 4 K, not 7–9. | `hydro` `duty` column per phase (to add) over 12-10..16; `gap` table A duty per cell. | probe − Te doubling while duty rises under 20 %. | **Cannot carry it (10:17):** duty 3.6 → 4.8 kW floor to boost (+30 %) while probe − Te doubles; at most the 1 K speed term. |
| K | Where the coil sensor sits decides what coil − Te is. The manual's system diagram (p. 83, read 12-16 10:1x) draws TE on the line from the main expansion valve into the coil's lower header, the refrigerant inlet in heating, with TP (the low-pressure saturation) at the compressor: then coil − Te is the saturation drop from the coil inlet to the suction, a pressure drop, and K as first written (a sensor at the coil exit reading superheated gas) is contradicted by the drawing. A schematic is not a photo: the `gap` table decides. | If TE is at the inlet, the gap organises by Hz (and suction density), not by SH; if at the exit, coil − Te ≈ SH − 1 in every cell. | `gap` table A (Hz bin × SH); a photo of the sensor on the coil header at the unit (owner, open item). | the opposite organisation. | **Decided by the data (10:24, softened from 10:17): the coil sensor reads between Te and the suction gas, within 1 K of the gas at boost speeds (c-gas −1 at 44–66 Hz) and 2–3 K under it at the floor; coil − Te is the superheat at the sensor, not an evaporator loss. Air-side approach = probe − suction gas (2–3 K, flat); the drawing's inlet placement is schematic.** |

## Candidates for the boost's COP against speed (the 45 Hz step)

| id | candidate | prediction | test | killed by | status |
|---|---|---|---|---|---|
| D | Lift: a 44 Hz boost heats slower and runs against colder water, so its raw COP reads higher at the same machine efficiency. | boost ofid (lift-normalised) equal at 44 and 49 Hz at matched probe; raw COP higher by 2–2.5 % per K of lower outlet. | `hydro --by opening --probe LO HI` boost rows, 44 Hz runs against the 49 Hz reference, same phase only. | ofid differing by more than the quantisation (± 7 % per run; ± 3 % over 10 runs). | **Consistent so far (runs 1–2): 0.449 / 0.425 against 0.449.** Needs 10 runs: 12-17 morning, `hydro "2026-12-16 08:45" "<then>" --by opening --probe 2 4`. |
| E | The rotary compressor's and inverter's own efficiency against speed (no maker curve: the spec rates one speed, 3600 rpm). | the residual in boost ofid at matched Te and outlet after D; sign unknown. | the same table, 10 runs; the compressor electrical columns (Ic, Im, Vdc) per phase as a side read. | \|Δ ofid\| < 3 % over 10 runs each. | **Open until 12-17 morning.** |
| G | Quantisation and bias of the heat reading (whole kW, from integer water temperatures). | ± 7 % per boost; a systematic bias if the board truncates the water split: heat low by 0.5 K / split, 17 % at 3 K, 12 % at 4 K, 10 % at 5 K. | `heatcheck FROM TO` (to add): on bus-live rows (12-10 13:16–12-11 08:29, 0.5 K water temperatures) the median of heat_output − flow × (out − in) × 1.163 per phase and the sign split; control: Tuya-integer rows scatter both ways. | median under 0.3 kW and a 40–60 % sign split: no bias. | **Closed (10:17): no bias beyond the known calibration.** `heatcheck` on 1097 bus-live rows: the board reads 1.32–1.36 kW under flow × raw split × 1.163 in every phase, which is C10 = −0.6 K (set 12-04 11:45 against a measured 0.6 K outlet-high offset; off-period raw split 0.5 K on the bus day). heat_output is the calibrated figure; no truncation signature. |

## Candidates for the start's low efficiency (the 39–40 Hz ramp-up)

| id | candidate | prediction | test | killed by | status |
|---|---|---|---|---|---|
| J | Warm-up: the compressor shell, oil and condenser metal take a fixed energy each start that the water meter never sees; a slow ramp spreads it over more minutes. | ramp-up ofid < step-down ofid at the same 37–43 Hz bin; ofid by run age rises in the first 3–8 min at fixed Hz; the deficit is larger after a long cold off period. | `gap` table B (Hz bin × run age: n, ofid, coil − Te, probe − Te); `hydro` ramp-up against step-down; later: ramp-up ofid against the preceding off minutes. | ramp-up equal to step-down at the same Hz, or no age trend. | **Reframed (10:17): the deficit is fixed per start, not a warm-up that grows with the off period** (table C: ofid 0.331 / 0.333 / 0.383 for 10–20 / 20–40 / 40+ min off). Size about 0.06–0.08 kWh heat per start (ramp-up duty 3.4 against step-down 4.5 kW at the same Hz and Te); whether it is a loss or the outlet sensor's lag needs an outlet-matched age comparison (next tool step). ofid rises with run age through 15 min at every speed (table B), part of it the fixed condenser-approach assumption. |
| C' | The wide-open valve at the start (opening 200–300, SH 4) feeds liquid toward the suction line; Te sits low for the speed. | ramp-up Te lower than step-down Te at the same Hz by ≥ 1 K; ramp-up ofid differs by opening (300 / 260 / 200 starts) at the same minute. | `hydro --by opening` ramp-up rows (Te, SH) by opening; `gap` table B. | ramp-up Te equal to step-down Te; no opening dependence. | **Open.** |
| C'' | Flash gas at the valve: a wide opening drains the condenser's subcooling, the EEV passes two-phase refrigerant and the coil gets less liquid per step, so the superheat rises as the valve opens (the inverted loop of 12-08 06:30). | At a fixed Hz, condenser liquid temperature − water outlet falls toward 0 as the valve bin opens and is largest at the limit; the bus (0.5 K) shows it first. | A `gap` column (condenser liquid − water outlet by Hz × valve bin), then the bus. | Flat across valve bins at a fixed Hz: not the mechanism; then maldistribution between coil circuits is the remaining candidate and has no sensor here. | **Proposed 10:5x; not the boost's mechanism (10:30):** inside one age bin the boost's SH does not vary with the valve position, so flash gas by opening predicts nothing there. Keeps a test only for the open-valve branch (12-08 06:07–06:25). |
| G' | Heat at a 3 K split with integer temperatures: ± 17 % per row, and any truncation bias is largest here. | ramp-up heat reads low against flow × bus ΔT by more than other phases. | `heatcheck` ramp-up cell. | no phase difference in the heat check. | **Closed with G (10:17):** the ramp-up cell reads the same 1.36 kW under as every phase; no extra bias at the small split. |
| H | Fixed parasitics (fan, pump, electronics) are a larger share of a 2.6 kW ramp than of a 3.6 kW boost. | about 2.5 % of ofid between ramp and boost at 150–250 W parasitic; cannot carry 0.39 against 0.45. | off-period W with the pump running (`offperiods`), fan power from rpm (unknown). | — | **Minor by arithmetic; not tested further.** |

A bias common to every cross-phase ofid: the ideal cycle assumes a fixed 2 K condenser approach, while the real approach grows with
duty, so the boost's ofid is understated against the floor's by about 2–3 % (unchecked). Comparisons across settings on the same phase
do not carry it.

## Order

1. Instrument: split `ramp` into `ramp-up` / `step-down` / `rise`, add `duty`; `gap` with tables A and B; `heatcheck`. Selftest, mutants.
2. Run on the record: K and C (table A, the 12-08 split), F (duty), J and C' (table B, ramp-up against step-down), G (heatcheck).
3. The bus (owner connecting it 12-16 10:0x): `pairs` first and the bus share, then A's residual, C's bSH against bTe, the ramp-up's Te.
4. D and E on 12-17 morning after 10 runs at 44 Hz.
5. Whatever survives becomes a proposal to the owner with its judge, in the tracker.
