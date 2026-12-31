# Power World PW060 heat pump: manuals, settings and reference values

What this file is: the one place that says which manual holds what, what the controller settings
are, where each one sits in the pump's Tuya data, and what "normal" looks like. Everything
below names its source. Live values are in § Settings; the values as first read (2026-12-03) are in
`heatpump_params_snapshot_2026-12-03.json`.

## Start here

| I want to… | Go to |
|---|---|
| Know which document to trust | § Sources |
| Get into the factory menu | § Access codes, § Factory parameters |
| See a setting's range, default and live value | § Settings |
| Check whether a reading is normal on this pump now | § What is normal now (then § Normal operating values, the manual's) |
| Know what is still open | § Open |
| Know what COP and output to expect | § Rated performance (PW060) |
| See what could still be optimised and why each item waits | `heatpump_potential_optimisations.md` |
| Look up a fault | § Faults (texts in `config/custom_components/pw_heatpump/faults.py`) |
| Wire Smart Grid / a room thermostat | § Wiring facts |
| Decode the Tuya data points | `heatpump_dp_map.md` (live readings), § Where settings sit in Tuya (settings) |
| Read the pump over its own RS485 bus (sniffer, bus registers, `*_best` sensors) | § Modbus protocol (CC1010B), what is built; bring-up log `heatpump_rs485_sniffer_handoff_2026-12-09.md` |

## Sources

All files are in `docs/` unless a path says otherwise.

| File | What it is | Trust |
|---|---|---|
| `heatpump_manual_EN_technical_PW030-070-E.pdf` | Power World **Technical Manual** v1.4 (2024-08-20), PW030–PW070 DKZLRS-E and -E/S, 162 p. (ManualsLib print). Settings with explanations (appendix A), commissioning checklist (B), normal operating values (C), sensor resistance tables (D), full troubleshooting. | **Primary.** Its defaults match the live pump (see § Settings). |
| `heatpump_manual_EN_operating_PW-E_2023.pdf` | Power World installation and operating manual, PW030–PW070 DKZLRS-E/S, 77 p. (PDF dated 2023-08-08). | Holds the **rated performance tables** (§ Rated performance); the factory capacity PDF below carries the same table. Its settings defaults are the older set, as in the German manual. Smart Grid table agrees with the technical manual. |
| `heatpump_manual_R290_DE.pdf` | German Power World manual, 64 p. English transcription of pp. 41–57: `heatpump_manual_params.md`. | Its defaults are an older firmware's set (the 2023 English operating manual has the same); the live pump has the technical manual's. Use the technical manual's values. |
| `heatpump_manual_EN_rebadge_LWP.pdf` | "LWP Monobloc R290 DC Inverter" manual: another brand selling the same controller (same menus, same P01–P05 table, same factory-reset screen). | Only source for the **access codes** and for the P30–P36, S3–S4, H01–H21 and R41 settings. Its defaults are the other brand's. |
| `heatpump_manual_EN_operating_B-series.pdf` | Power World Operating Instructions, PW030-DKZLRS-**B** (another series). | See § B-series manual. |
| `heatpump_capacity_PD60-CRL-DC-E.pdf` | Factory capacity table for the nameplate model, 2 p.: heating capacity, **input power** and COP at max and min compressor speed, outlet 35–75 °C, −25 to 21 °C outside. | Identical to the 2023 operating manual's PW060 table, § 9 (every capacity, input power and COP figure, the −12 and 12 °C columns included; compared 2026-12-04). Neither names the compressor model or says what frequency MAX and MIN are. |
| `heatpump_modbus_protocol_CC1010B_v1.0.pdf` (+ `.txt` extract) | Power World "PW58329 CC1010B MODBUS Communication Protocol V1.0, R290", 26 p.: RS485 RTU register map of this board. | **Names every factory parameter with its display code** (A, B, D, R groups), so it is the key between the display photos, the app list and the Tuya arrays. See § Modbus protocol. |
| `heatpump_manual_EN_operating_R290_2023-06.pdf` | Power World R290 full-inverter operating manual, PW030–PW060 DKZLRS(-E), 53 p. (PDF dated 2023-06-14). Includes the app's energy-consumption-curve and power-statistics screens. | An earlier edition of the operating manual; prefer the technical manual. |
| `heatpump_manual_EN_operating_R32_B-series_upgraded-controller.pdf` | Power World R32 EVI operating manual, PW030–PW100 DKZLRS-B, 59 p. | Same text as the B-series manual above (a different print); another series. |
| `heatpump_manual_DE_technical_2023.pdf` | German "Technisches Handbuch" R290, PW030–PW060 DKZLRS-E, 57 p. (e-powerworld.de, 2023-10). | Older edition of the German manual; not used for any value here. |

## The unit

Model family PW030–PW070 DKZLRS. This unit is a **PW060-DKZLRS-E, three-phase 380 V**. Its nameplate
(photo 2026-12-03) carries the factory model code **PD60-CRL-DC-E**, not the Power World name; every rated
figure on it matches the manuals' PW060-DKZLRS-E:

| Nameplate line | Value | Manuals (PW060-DKZLRS-E) |
|---|---|---|
| Power supply | 380 V / 3 Ph / 50–60 Hz | three-phase |
| Heating, A7 / water 30→35 °C | 8.8–22.0 kW, input 1.68–5.77 kW | 8.8–22.0 kW, COP 3.81–5.24 (= these ratios) |
| Heating, A7 / water 15→55 °C | 7.8–17.6 kW, input 1.67–5.01 kW | not in the manuals (water heated from 15 °C, so not comparable with the 55 °C rows of § Rated performance) |
| Cooling, A35 / water 12→7 °C | 6.2–15.3 kW, input 1.99–5.60 kW | |
| Current | 2.99–10.3 A | max. 14.3 A (manual's maximum, not the rated range) |
| Refrigerant | **R290, 1400 g** (GWP 3, 4.2 kg CO2e) | § 3.2 says 1.4 kg; the § 8.6 charging table's 1.3 kg is wrong for this unit |
| Max operating pressure | 3.2 MPa | |
| Protection | class I, IPX4; ≤ 53 dB(A); DN25; 170 kg | 170 kg |

**Radiators** (owner, 2026-12-04 18:54 and 2026-12-28 03:42; all panels type 22, 600 mm high; pipes white plastic, through the floor):

| Radiator | Thermostatic valve (HERZ 7230 / 7260 type by the owner's photo of one, 12-28 04:01: 3 = 16.5, 4 = 20, 5 = 23.5, 6 = 27 to 28 °C by the sheet; the upper bathroom at 5, door almost always shut, is about 25 °C, owner 04:08) |
|---|---|
| 0.8 m, 1.8 m, 2 × 1.4 m (5.4 m) | none |
| 0.6 m, upper floor | set to 5 |
| 2 × 1.4 m, upper floor | set to 4.5 |
| 2 white bathroom towel rails, 1800 × 500 | one at 5, one at about 3.7; the photographed one has a HERZ four-way valve stamped "1", the one-pipe version |

Piping (owner, 2026-12-28): the circuit splits between the floors, some radiators are in series, and the owner balanced them. Without the thermostatic valves the upper floor is hotter; with them the floors are about even, the upper one perhaps slightly warmer. Those valves are in the bedroom and the other upper rooms for that reason, so opening them is not a way to run cooler water (owner, 12-27 14:35).

**Installation** (owner, 2026-12-04): the heat pump feeds **radiators**, with **no buffer tank**. The water
volume the pump works against is only the radiator circuit's own, so there is little stored heat between
starts; radiators also need higher flow temperatures than underfloor heating. **Electricity: a two-tariff EPBiH household meter** (owner, 2026-12-15; lower tariff 13–16 and 22–07 Monday to Saturday, all Sunday, winter clock; about half the higher rate); the EV charges after midnight on weekdays, in the lower block. `hp_analyse.py tariff` splits the pump's electricity by block.

**Firmware** (Machine Information screen on the LCD, photo 2026-12-08): main board (CC1010B controller) **V 2.2.0 since 2026-12-14 about 15:06** (owner-run MCU update from 2.1.8; it reset every parameter to the manual's defaults, user and factory groups alike, and left the pump off (DP 1): findings 12-14 16:01; restored from the last shadow snapshot the same hour; **after any firmware update: `bash tools/shadow_snapshot.sh` and diff before anything else**), V 2.1.8 before, wired controller (LCD) **V 1.2**. ✔ display. Neither is the Wi-Fi module's firmware (the display talks to the main board, not the module), so this screen does not give the module chip or its Tuya SDK version. The Tuya Wi-Fi module is **inside the wired controller** (confirmed by RSSI 2026-12-09: -63 dBm, both mesh nodes in the apartment), not a dongle in the outdoor unit; the board reaches the display over the RS485 controller cable (12 V + A/B), so the Modbus bus is reachable at the display indoors. The wired controller is **PWS8410 / PW-H01057L** (built 2024-01-16); its own PCB is marked **CC1247 / C20231117** with a ~100-pin QFP MCU, distinct from the outdoor **CC1010B** main board. Photos `heatpump_display_*_2026-12-09.jpg`.

Photo: `heatpump_nameplate_2026-12-03.jpg`. The serial label above it is partly hidden (visible: `…AS00602401230258`, `CP-R…0600069-02`).

**Where the PD60 code comes from** (web search, 2026-12-03):
- The paper manual in the pump's original box is the **PW060-DKZLRS-E** one (owner, 2026-12-03), so the unit
  was sold as a Power World PW060; the plate's PD60 code is the factory's.
- **PD60-CRL-DC-E is Poolworld's name for the same unit.** Poolworld (poolworldheatpump.com, Power World's
  sister brand) sells the "R290 Eco Heat Series" as PD30/40/50-CRL-DC-E/S, PD50-CRL-DC-E and PD60-CRL-DC-E,
  with figures identical to PW030–PW060 (product page `heating-cooling-dhw-heat-pump/r290-heat-pump/r290-monoblock-heat-pumps.html`;
  catalog PDF dated 2022-12-05). Only the weight differs there (165 kg vs 170 kg on this plate).
- Maker: Power World Machinery Equipment Co., Ltd., factory in Liaobu, Dongguan, China. Global after-sales:
  `technical@powerworld-e.com` (catalog 2025-01-13).
- Compressor: **Highly WHP32900VSKTQ9JK** (owner read the label 2026-12-04): TE-series twin-rotary DC inverter, 75.2 cm³/rev,
  R290, rated about 18–19 kW heating at 3600 rpm; the maker's sheet gives a running range of **900–6600 rpm (15–110 rps)**
  (✔ the maker's specification, below; first read from a search extract of the distributor copy on alfaco.cz, offline since;
  resellers bjxydkj.com and hewainternational.com confirm model, displacement and R290; the latter lists it in the ALPS
  EXCLUSIVE AE-18203/22003-MO-V2). The controller's Hz is rps: 75.2 cm³ × 40 rps at the measured −7 °C evaporating gives
  about 7.3 kW, which is what the unit delivers (§ Rated performance). So 40 Hz = 2400 rpm, and the factory 40 Hz heating floor (R12; 35 Hz since 2026-12-05) is
  Power World's application limit, not the compressor's. None of the pump's documents names the model or a frequency range.
  ≈ qishanr.com blog "Dissecting the Robust Heart of R290 Heat Pumps" (read 2026-12-10, a distributor article, no datasheet figures): WHP
  series, Highly's heat-pump-dedicated line; this model a main one for 15 kW-class R290 monoblocks; heating down to −25 °C ambient; water
  to 70 °C (78 °C short peak); oil passages optimised for oil return at low speed and high water temperature; the controller must provide
  discharge-temperature, high / low pressure and oil-return protection. It gives **no** minimum suction or discharge superheat, speed range
  or resonance figure.
  ✔ **Maker's specification** `heatpump_compressor_WHP32900VSKTQ9JK_spec_20221028.pdf` (Highly, 30 p., owner 2026-12-10): R290 column rated 19.06 kW
  heating, 4.26 kW input, COP 4.47 at 3600 rpm, evaporating 7.2 / condensing 54.4 °C; oil HAF68D1U 2000 ml; running range 900–6600 rpm;
  **natural frequencies 15.3 / 20.4 / 29.1 / 33.3 Hz, "try to avoid or pass quickly"** (the owner's "33.5 Hz"); steady state: case bottom
  below 99 °C and at least 6 K above condensing, **discharge superheat 10 K or more** (reached within 15 min of a start or a defrost); no liquid
  return in any condition, superheated gas in normal running (no numeric minimum suction superheat); suction 0.139–0.95 MPa abs for R290;
  discharge pressure at most 3.13 MPa abs at 2000–5400 rpm (1.71 at 900, 2.34 at 6600); pressure ratio 1.5–8 below 2000 rpm, 2.0–8 above;
  discharge pipe below 110 °C (below 100 °C at 900–1800 rpm, measured 300 mm from the shell, soldered and foam-covered thermocouple);
  at most 6 starts an hour, at least 3 min running and 3 min stopped; speed change at most 133 rpm/s; oil temperature superheat 6 K or more.
- BOM code: the Cleanlife Plus manual (below) lists PW060-DKZLRS-E(ODU) as `CP-RW0600058`; this unit's label
  reads `CP-R…0600069-02`, the same numbering, so presumably another PW060 build (inferred).
- Controller: a Power World catalog file is titled "R290 简版（智科电控）", i.e. "R290, Chico electronic control"
  (nordices.com, 2024-05-21). Chico = Guangdong Chico Future Technology (智科, brand Elechico, Foshan), a heat-pump
  controller maker whose boards are named CC… (CC902, CCHW004); this unit's main board is CC1010B. So the controller
  is most likely Chico's (inferred from the naming, not confirmed).
- No manual or page found under the PD60 code itself.

Live data agrees with three-phase: the DC bus reads 506–553 V (rectified three-phase; a 230 V unit sits
near 400 V), and electrical power = 2.8 × machine current (DP 140[2] ÷ 10) × phase voltage while running,
i.e. 3 × V × I × power factor 0.93.

Other PW060-DKZLRS-E data (technical manual § 3.2): max. input 7.6 kW, max. current 14.3 A, cable 4 mm²,
max. pump head 12 m.
Main board CC1010B.

## Access codes

**Factory parameters password on this unit: 4180** (confirmed by the owner at the display, 2026-12-04).
The Power World manuals say only "enter the password"; 4180 comes from the rebadged LWP manual (§ 3.8, p. 43–45),
which lists it for the unit address (R41) only. On this unit it opens the factory parameters.

Codes that do **not** work here: 666 (the LWP manual's factory code), 1234 (Cleanlife Plus split-system manual,
§ 4.3), 0814 (Power World / Michl pool heat pump manuals), 22, 88, 99 (other R290 manuals).

Before changing anything there:
- The factory page also has the **Factory data reset** button, which resets *every* setting, not one.
- Note the old value first. The full pre-change state is in `heatpump_params_snapshot_2026-12-03.json`.
- Change one value at a time and read it back (as with P18), so its Tuya position can be confirmed.

Forum context (haustechnikdialog.de, read 2026-12-04 and 12-28; the pages answer 403 to a direct fetch): in thread 282851 a PW050-DKZLRS-A (R32 EVI) owner saw Silent go no
lower than 64 Hz, obtained the factory PIN and lowered the frequency (no parameter or value given), and a 2026-09 post gives a user code 666,
not the factory PIN. A PW060 owner (user ChristophP, 2025-02-13, read through a page extract) found the flow reading wrong against two external heat meters in series
that agree (thread 282851, 08:58) and, in thread 273570 (09:19), the unit's figure twice too HIGH, the externally measured COP never reaching 3; which PW060 version
and firmware is not stated, and a factor of two does not fit this unit (§ Rated performance). No owner publishes frequencies for this family.

## Settings

"EN" = technical manual appendix A (p. 139–143) and § 9.5.8 (p. 84–87). "DE" = German manual.
"Live" = value read from the pump on 2026-12-03 unless noted, with its Tuya position (§ Where settings sit in Tuya).

**Nothing in the Smart Life cloud writes to the pump any more.** Until 2026-12-04 the owner's cloud automations
wrote the heating target (P05, one automation per outdoor step) and the Silent/Smart mode (a schedule in the
app's Comfort Space routines); the owner switched all of them off (targets 09:44, schedule 09:58). They never
touched P01 or P22–P24. The heating target the pump follows is the curve's (P22 = 1 since 2026-12-04 09:25),
and P05 is inert. A change of target or mode with **no HA context** in the logbook therefore means a cloud
write that should no longer happen (except the P05 changes of 12-04 17:09 and 12-05 07:30, 45 → 48 → 51, which the display explains, findings 12-07 17:10, and 45 → 46 at 12-10 10:17, an owner mistouch at the display (timeline); the cloud-schedule check passed, same entry): look in the app's Automation list and Comfort Space routines. What the
automations did, and the plan that replaced them: `heatpump_findings_2026-12-04_cycling.md`,
`heatpump_configuration_plan_2026-12-04.md`.

| Code | Setting | Range (EN) | Default EN | Default DE | Live | Tuya position |
|---|---|---|---|---|---|---|
| P01 | Restart differential, heating/cooling (return water vs target). Measured 2026-12-04 (P05 fixed, then the curve): the compressor restarts at **return = target − P01 − 1** (42 at target 45 with P01 = 2; 40 at target 44.0 with P01 = 3; 38 at target 44–44.8 with P01 = 5) and stops at target + 2 in every case; "target − 4 at P01 = 5" (12-03) came from the pump's Auto period and is wrong | 2–18 °C | 2 | 2 | **5 (owner, since 2026-12-09 08:55; 4 from 00:56; 3 from 12-04 13:07; 7 during Away 12-20 to 12-23)** | 118[0] ✔ (HA: `number.heat_pump_restart_differential_p01`) |
| P02 | Restart differential, hot water | 2–18 °C | 5 | 5 | 5 | 118[1] ✔ |
| P03 | Hot water target | 28–70 °C (DE: 28–60) | 50 | 50 | 50 | 118[2] ✔ |
| P04 | Cooling target | 7–30 °C | 12 | 12 | 12 | 118[3] ✔ |
| P05 | Heating target | 15–70 °C (DE: 15–50) | 35 | 35 | **44** since 2026-12-23 17:05 (owner; 35 to 41 by the mild floor and the owner 12-18 to 12-23; 46 before: 45 → 46 at 12-10 10:17:15, an owner mistouch at the display while connecting the sniffer's A/B wires, timeline row; 45 was set at the display 12-07 17:50 after the display's arrow keys most likely stepped it 45 → 48 at 12-04 17:09 and 48 → 51 at 12-05 07:30, no HA writer, unverified; inert while P22 = 1) | 118[4] ✔ |
| P06 | Discharge-gas protection, trip | 50–125 °C | 120 | 120 | ? | not found |
| P07 | Discharge-gas protection, recover | 50–125 °C | 93 | 95 | 93 | 120[6] ✔ (app: "Exhaust temperature setting TP0") |
| P08 | Water temperature compensation (factory-set, do not change). The manual calls it a water sensor offset "(inlet/outlet and tank)"; **which sensors it touches is unconfirmed**. Outlet − inlet in long off periods is mostly 0 (36 h: 111 samples 0, 50 samples 1, 8 samples 2; 1 K only in the first minutes after a stop), with the factory "in/out temp difference compensation" (DP 124[17]) at 0.0 when those counts were taken; it is −0.6 since 2026-12-04 11:45 (§ Factory parameters) | −5–15 °C | 1 | — | 1? | 118[5]? |
| P09 | Compressor frequency during defrost | 30–120 Hz | 70 | 60 | 70 | 119[2] ✔ |
| P10 | Interval between defrosts | 20–90 min | 45 | 45 | 45 | 119[3] ✔ |
| P11 | Defrost starts when coil below | −15 to −1 °C | −3 | −3 | −3 | 119[4] ✔ |
| P12 | Defrost duration | 5–20 min | 8 | 10 | 8 | 119[5] ✔ |
| P13 | Defrost ends when coil reaches | 1–40 °C | 15 | 20 | 15 | 119[6] ✔ |
| P14 | Ambient − coil difference to defrost (−7 to 17 °C ambient); the entry rule is in Live-value notes | 0–15 °C | 5 | 5 | **6 since 2026-12-08 09:54** (owner; write read back, no other group moved; the pinned control run of 12-08 defrosted at 09:45 the moment P10 expired, probe − coil 5 K; 7 only after two nights' `defrosts` per compressor hour, tracker item 16) | 119[7] ✔ |
| P15 | Same, below −7 °C ambient | 0–15 °C | 5 | 5 | 5 | 119[8] ✔ |
| P16 | Upper ambient limit for P14 | 0–20 °C | 17 | 17 | 17 | 119[9] ✔ |
| P17 | Disinfection every N days (0 = off) | 0–30 d | 0 | 7 | **0 (off)** | 118[6] ✔ |
| P18 | Disinfection start hour | 0–23 | 23 | 23 | 23 | 118[7] ✔ |
| P19 | Disinfection hold time | 0–90 min | 30 | 30 | 30 | 118[8] ✔ |
| P20 | Disinfection tank temperature | 0–90 °C | 70 | 70 | 70 | 118[9] ✔ |
| P21 | Heat pump's own target during disinfection | 40–65 °C | 65 | 53 | 65 | 118[10] ✔ |
| — | °C/°F | 0/1 | 0 | 0 | ? | |
| P22 | Heating curve (weather compensation) on: target = 20 + P24/10 × (P23 − ambient), clamped 20–70. Takes effect at once and does not rewrite P05 (test 2026-12-04: compressor stopped within a minute of P22 = 1 with the return 2 K below P05; DP 118[4] unchanged) | 0/1 | 0 | 0 | **1 (on; first 2026-12-04 09:25, without a break since 12-20 11:24)** | 118[11] ✔ (HA: `switch.heat_pump_heating_curve_p22`) |
| P23 | Heating curve: ambient reference point | 0–40 | 23 | 20 | **written by the HA heating curve, hourly, since 2026-12-27 08:08** (30 at 1 °C outside; by the older tariff rule 12-16 to 12-27, 38 to 40; 0 in Away's higher-tariff blocks: `CLAUDE.md` § Current state; 39 from 2026-12-14 16:01, owner go 15:15, written in the restore after the 2.2.0 reset, which had put 23; 38 from 12-13 20:54 with P24 6, owner go 20:49, the curves 7/34 and 6/38 crossing at +10 °C so the 1–6 °C band lost 0.4–0.9 K and the room fell 24.1 → 23.8 on the first night, findings 12-14 15:04; 34 from 12-10 about 05:30 (owner); 35 since 2026-12-09 02:33 (owner at the app, 34 at 01:59, "the temperature started falling"; 33 from 2026-12-08 23:42, owner go, with P24 7: pivot at +1 °C; 29 from about 16:29 that day, set by the owner at the app or display (confirmed 12-09 00:01); 28 from 08:48, 29 from 12-06 15:46, 30 from 12-04 09:10; the write stopped the compressor 27 s later: the curve target fell under a return that stood at target + 2) | 118[12] ✔ (change test 2026-12-04; HA: `number.heat_pump_curve_ambient_point_p23`) |
| P24 | Heating curve slope (×0.1) | 1–30 | 6 | 1 | **8 since 2026-12-27 08:07** (owner go 07:41; 6 from 2026-12-14 16:01, 7 on 12-23 14:46 to 20:58, owner; 7 from 2026-12-08 23:42, owner go, with P23 33, 35 since 12-09 about 02:30 by the owner; 8 from 12-04 09:10, 6 in the 12-03 snapshot) | 118[13] ✔ (HA: `number.heat_pump_curve_slope_p24`) |
| P25 | Frequency after reaching target (app: "Frequency operating mode after constant temperature"): 0 = reduce frequency and keep running, 1 = no reduction, run at the target frequency until the water reaches target, then stop (technical manual p. 141) | 0/1 | 0 | 0 | 0 ("Decreased frequency", app screenshot `heatpump_app_P25_frequency_after_constant_temp.jpg`) | 118[14] ✔ |
| P26 | Space-heating backup heater allowed below ambient (manual § 11.10: see Live-value notes) | −20–20 °C | 0 | 0 | **4 °C** ✔ (bus 0x00CF = 4, 2026-12-10; the owner reads 4 in the app; 0 from the 2.2.0 reset 12-14 15:06 until the restore) | 118[15] ✔ (the 12-14 firmware reset moved it 4 → 0, P26's default; F01 cannot read 0) |
| P27 | Compressor run time before an electric heater may start: the tank heater (§ 11.9) and, per the technical manual's § on the space-heating heater (condition 5, PW030-070-E technical manual p. 54 region; the operating manuals omit it), the space-heating heater too | 0–60 min | 30 | 30 | ? | |
| F01 | Function: 1 heat, 2 heat+cool, 3 heat+DHW, 4 all | 1–4 | 4 | 4 | **1 heat** ✔ (4 from the 2.2.0 reset 12-14 15:06 until the restore) | 118[17] ✔ (the 12-14 firmware reset moved it 1 → 4, F01's default) |
| F02 | Pump at target: 0 intermittent, 1 always, 2 stop | 0–2 | 0 | 1 | ? | |
| F03 | Intermittent pump: off N min, on 3 min | 1–120 min | 15 | 30 | ? | |
| F04 | DC pump: 0 off, 1 auto, 2 manual | 0–2 | 1 | 1 | 2 manual (owner, 2026-12-04 00:52; 1 from the 2.2.0 reset 12-14 15:06 until the restore) | 119[0] ✔ (the 12-14 firmware reset moved it 2 → 1, F04's default) |
| F05 | Pump adjustment cycle | 10–120 s | 60 | — | ? | |
| F06 | Pump manual speed (F04 = 2) | 10–100 % | 50 | 50 | 80 % → 1.82 m³/h (since 2026-12-04 10:29; 75 % gave 1.53), held through the off periods. **The controller applies it in 10 % steps** (factory "DC circulation pump adjustment step" = 10, DP 121[2]): a setting of 75 ran the pump at target 70 | 119[1] ✔ |
| F08 | Pump minimum speed (F04 = 1) | 10–100 % | 60 | 40 | ? | |
| P28 | Units in cascade | 1–8 | 1 | 1 | ? | |
| P29 | Cascade address | 1–255 | 1 | 1 | ? | |
| S1 | Smart Grid on | No/Yes | No | — | ? | |
| S2 | Max. heating/cooling run time in SG "blocked" state | 0–600 min | 180 | — | ? | |

Only in the rebadged manual (another brand's defaults; may not exist on this firmware):
P30 electric heater role (0 off, 1 backup, 2 tank booster, 3 both), P31 control on inlet (0) or outlet (1)
water, P32 full-power differential (10), P33/P34 cascade load/unload differentials (1/1), P35 cascade cycle
(60), P36 heating-curve upper limit (20–80, 70), F04 option 3 (pump holds a set flow), S3 3-way valve in
antifreeze, S4 compressor restart time in dual mode, H01–H14 auxiliary/hybrid heat source and tariffs,
H15–H21 compressor crankcase preheating, R41 unit address. That manual also reverses P25 (its 0 = no
modulation) and uses S2 for a DHW raise in SG mode (0–30 °C): where it disagrees with the technical manual,
the technical manual wins. What else it adds: § Rebadged (LWP) manual.

Live-value notes:
- **P05 = 44** (since 12-23 17:05) differs from the default (the cloud automations wrote 43–47; the display's arrow keys most likely moved it to 48 and 51, the owner set 45 at the display 12-07 17:50, findings 12-07 17:10, 18:00; a mistouch at the display made it 46 on 12-10 10:17, no effect while P22 = 1). It was the dashboard's heating target until P22
  went on; the target the pump now follows is `sensor.heat_pump_curve_target`. P01 = 5 since 12-09 08:55 (4 from 12-09 00:56, 3 from 2026-12-04
  13:10; the first read was 5).
- **Disinfection is off** (P17 = 0) and **the heating curve is on** (P22 = 1): the pump heats to the curve's
  target (`sensor.heat_pump_curve_target`), clamped 20–70 °C. Comfort knobs: the heating curve's values on the
  dashboard (room target on Overview, the rest on Settings), never P23 itself (the curve overwrites it). One P23 step is 0.8 K of water at P24 8. The curve's saving is measured by
  alternating P22 on and off on mild days (plan § Rollout 6), with the heating curve automation switched off for that time: it turns P22 back on within the hour, and a restart (05:00 on odd days) turns the automation back on.
- **At its old position the ambient probe was sun-heated when the fan was off** (findings 12-07 12:20; moved to the shaded intake side 12-08 12:54, owner; the new position reads right in sun, findings 12-31): after a sunny off period it reads 8–13 K high
  (11–16 C at 11:40–11:58 against 3 C; with the fan on from 11:59 it fell 8, 7, 6, 5, 4, 3 C by 12:05, the real air temperature). The controller
  takes the heating band (valve opening table), the curve target and the P14 defrost rule from this probe: at 11:59 it chose band 02
  on a reading of about 8 C in air band 03 served the day before, and the curve target read 37.6 at the start and 40.8 at 12:05, so the
  return had fallen to 32 C before the restart. Independent of any setting. The owner moved the probe to the shaded wall (intake) side, clear of the coil, drip and fan outlet,
  at 12-08 12:54 and reseated it about 18:25 (owner statement 18:26; values while it settles are handling, unchecked; tracker item 17). Read band, curve target and defrost counts on a sunny day with this in mind.
- **Defrost entry** (findings 12-07 17:00, recomputed 18:20; 12-08 08:15, 09:50): user parameters P10 interval 45 min, P11 enter temperature −3 C,
  P14 ambient − coil difference (ambient −7..17 C; 5 K until 12-08 09:54, 6 K since). Of the 22 defrost onsets 12-03 06:00 to 12-07 18:05
  (compressor-on definition, 82.2 compressor hours, 0.27 per hour) 20 had probe − coil exactly 5 at the minimum of the 8 min before (the other two:
  7 with the sun on the probe, 4 on integer rounding): a defrost starts the moment the difference reaches P14 once P10 has elapsed, a threshold rule
  and not a measured frost load. Frost is not visible: over 45 long defrost-free runs the evaporator approach drifts +0.5 K median from minute 8 to the
  end, unrelated to the hours since the last defrost. Rate per compressor hour 12-03..06: 0.14, 0.21, 0.33, 0.22; 12-07 0.48 to 18:05 (humidity does
  not explain it: 12-07 was the driest day). The boost pulls the coil to −3..−4 within 7 min of a start, so a sun-warmed probe (old position) at +2..+4 reaches the 5 K
  difference at minute 7. A pinned coil (valve at its limit) meets the rule too: probe − coil ≥ 5 K in 75 % of ≤ 100-step boost samples at probe above
  −4 (n 102), 43 % at 101–160, 19 % at 161–220, 10 % at > 220, 0 % at probe ≤ −4 (n 196); the pinned control run of 12-08 (start 08:59) defrosted at
  09:45:36, 46.5 min after its start, with probe −4 and coil −9. Whether P10 counts clock or compressor time is unchecked.
- **Curve level against slope:** since 12-27 08:08 both are set by the hourly heating curve's two water points (at −5 °C and +5 °C outside); P24 is 8 and the rule derives P23 from it, so neither is turned by hand
  for comfort. The judgements made before it (fixed P23 and P24): findings 12-07 23:05 and 23:20, 12-08 23:50 and 23:55, 12-09 03:45, 12-13 20:53, 12-14 15:04.
- **Controller rule** (measured 2026-12-04; the run logic is in § What is normal now): the stop at return = target + 2, the boost → floor switch
  (return = target) and the 39–40 Hz start-up step have no parameter: not in the app's factory list, the display groups A–F/R, or the CC1010B register
  map (checked 2026-12-07 20:20, findings). The restart differential (P01) moves only the restart point (return = target − P01 − 1, measured at P01 = 2, 3 and 5). The only knob
  on the transition is the frequency operating mode after constant temperature (P25; 0 = reduce frequency and keep running, live). The stop side moves only with the target (curve). The Smart-mode maximum
  frequency has no parameter either (§ Open).
- **Backup heater: output present, heater not confirmed** (?; the unit has none built in: the nameplate lists none, and the technical manual makes the space-heating e-heater (§ 6.2.5) and the tank heater (§ 6.2.4) optional, bought separately, § 9.9 calling it external; only the maker's optional hydraulic module carries one, 3 kW (rebadged manual); the owner's sentence of 2026-12-04 was read as yes; findings 12-28 04:33, 04:38). The tank heater can run without the compressor (disinfection with the tank over 65 °C, § 9.6; a fault that locks the compressor out, § 9.8), the space-heating heater cannot. Start conditions, all required (technical manual
  `heatpump_manual_EN_technical_PW030-070-E.pdf`, "Auxiliary electric heater for space heating", enable
  conditions 1–5): heating mode; ambient < P26 (**4 °C** live, bus 0x00CF) or ambient sensor fault; heating demand and **return ≤
  target (P05) − P01**; pump running; **and the compressor has run for P27 (30) min**. Stops at ambient >
  P26 + 1, no demand or constant-temperature control, or a flow or sensor fault. The operating manuals print
  conditions 1–4 only; condition 5 is what keeps it off in normal cycling: the return is below target − P01 only
  in the last 2 min of an off period and the first minutes of a run, never after 30 min of running unless the
  compressor cannot lift it. So it fires in the undersized case (about −13 °C and colder), as intended. ? Whether "target" is
  P05 or the curve target with P22 on is unchecked. ? Whether it ever drew power is unknown: Tuya carries no heater status bit (`heatpump_dp_map.md`), and the pump's meter would not see an
  externally fed heater. The RS485 bus does: register 0x0005 bit 5 ("electric heating of heating/cooling"), in Home Assistant as "Bus heating
  electric heater" since 2026-12-10 14:31: since 12-16 it came on only during the five defrosts, about 3 min each (§ Wiring facts), never by the conditions above.
- Home Assistant's target controls allow P03 and P05 up to 70 °C (technical manual ranges).

## Where settings sit in Tuya

DP 118–124 (`parameter_group_1..7`) each hold 20 signed 32-bit values. Marks in the table above:

- ✔ **confirmed**: DP 118[0–4] are P01–P05 (writes change the pump's setpoints). DP 118[6–14] are P17–P25:
  changing P18 in the Smart Life app from 23 to 22 changed DP 118[7] from 23 to 22 and nothing else in DP 118/119
  (2026-12-03; set back to 23 and re-read), which pins the run of 9 values that already matched the manual's defaults in order.
- ✔ **confirmed by label**: DP 119[2] to DP 122[9] follow the order of the Smart Life app's **Factory Parameters**
  list one for one (§ Factory parameters below), with every value equal. P09–P16 are DP 119[2–9].
- ? **guess**: a single matching number.
- ✔ **DP 119[1] is the circulation pump speed setting** (owner, 2026-12-04), in %, applied in 10 % steps (a setting of 75 ran as target 70). 80 since 2026-12-04 10:29 (flow 1.82 m³/h,
  pump "actual" 32); 75 before that (target 70, flow 1.53, "actual" 27, running and off periods alike, 02:44
  onward). In Manual the pump holds the speed. In Auto the controller drove the pump itself: target 40–50 % while settled
  (1.1 m³/h) and 95–100 % in every off period (2.07 m³/h, the circuit's maximum). The pump "actual" reading
  (DP 140[7]) is on another scale than the target: 20 at target 40, 36.5 at target 80 and above.
  HA records the setting as `sensor.heat_pump_circulation_pump_speed_setting` (from the 15-min shadow poll).
- **Writable from HA** (`number.py`, `switch.py`, by read-modify-write of DP 118): indexes 0 (P01), 2–4 (P03–P05),
  11 (P22), 12 (P23), 13 (P24). Other DP 118 indexes, and DP 119–123 as a test the owner asked for: `tools/param_write.py`, one value with read-back. Never DP 124 (sets B63 to 16) or 125.
- Still unidentified: DP 118[5], [16], [18–19]; DP 120[5] (0) and DP 124[12–13] (0, 180), which the
  app list does not show.

To confirm a position: change one harmless setting on the display, re-read the shadow, see which index
moved, then set it back. The defrost and other engineering settings are in the Smart Life app under
Factory Parameters (password 4180).

## Factory parameters

The Smart Life app shows them under **Factory Parameters** after password **4180** (screenshots 2026-12-04,
`heatpump_factory_params_app_2026-12-04_1..16.png`). The list runs in Tuya order; values as now set, changes dated in the rows.

| Tuya | App name | Value | Meaning |
|---|---|---|---|
| 119[2] | Defrosting frequency | 70 Hz | P09 |
| 119[3] | Defrosting period | 45 min | P10 |
| 119[4] | Defrosting enter temperature | −3 °C | P11 |
| 119[5] | Defrosting time | 8 min | P12 |
| 119[6] | Defrost exit temperature | 15 °C | P13 |
| 119[7], [8] | Defrosting ambient − coil difference 1, 2 | **6** (since 2026-12-08 09:54), 5 °C | P14, P15 |
| 119[9] | Ambient temperature for defrosting | 17 °C | P16 |
| 119[10] – 120[1] | Frequency 1 … 12 | 30, 35 … 85 Hz (5 Hz steps) | the compressor's speed steps. **Points 9 / 10 (R08 / R09) = 45 / 65 since 12-16 08:45** (owner go 08:42; findings 12-16 08:45). Before: points 9 / 10 (R08 / R09, 119[18] / [19]) are **50 / 65 since 2026-12-09 04:4x** (55 / 70 from 03:33, 60 / 65 from 02:22, each read as predicted at probe +1; 70 / 75 before; the boost's evaporator approach is set by the heat flux, so the speed is the boost's lever, findings 12-09 02:45): ✔ the Smart boost follows them (written 60 / 65 on 12-07 22:52, the 12-08 02:50 boost then ran 60–65 Hz; back at 70 / 75 since 12-08 04:46). The boost takes point 9 usually and point 10 in a minority of boosts; what picks point 10 is unidentified; 80 / 85 never appeared in Smart. The table need not be monotonic: point 9 at 55 under point 8 at 65 was honoured (12-09 03:45, 54 Hz boost) |
| 120[2], [3] | Frequency low / up limit in constant | **35** / 80 Hz ([2] = 35 since 2026-12-05 08:41; 40 factory) | ✔ [2] = display R12 "Lower limit of constant-temperature operating" (§ Modbus protocol; read 40 on the display 22:05), the heating floor: with R12 = 35 the compressor ran 34–35 Hz (tests 12-04 22:45 and 12-05 01:17, live since 08:41). The 2026-12-04 10:57 test (38 for 5 min while settled at 40 Hz, no change) was no negative: 38 is not a 5 Hz step. ≈ R12 is a clamp on a demanded speed, not a set point: after a boost the compressor sat at 38–39 Hz for 17 min before dropping to 35 (12-05 08:41–08:58). Written 7 times from the cloud with the whole-set diff (12-04 22:35 to 12-05 08:41), no side effect |
| 120[4] | Hot water frequency compensation | −5 Hz | |
| 120[6] | Exhaust temperature setting TP0 | 93 °C | discharge-gas limit (P07) |
| 120[7–14] | "Frequency setting lower limit 01–04", listed twice | 125 Hz each | the label says lower limit, but 125 Hz is above every step: presumably upper limits per band (meaning unchecked) |
| 120[15], [16] | Powerful heating frequency add; Silent heating maximum frequency | +15 Hz; 60 Hz | |
| 120[17], [18] | Powerful cooling frequency add; Silent cooling maximum frequency | +10 Hz; 60 Hz | |
| 120[19] | DC circulation pump adjustment cycle | 60 s | |
| 121[0], [1], [2] | DC circulation pump maximum / minimum speed / adjustment step | 100 / 50 / 10 % | |
| 121[3] | Inlet & outlet temp. difference of DC circulation pump | 5 °C | the pump's flow target (see below) |
| 121[4] | Action period of main expansion valve | **25 s** (30 factory; 25 since 2026-12-05 18:55; 30 tested 2026-12-10 06:13–07:18 and reverted: the two 30 s runs (of ideal 0.428, 0.429) sit at the bottom of the 25 s runs at the same probe (0.422–0.453); the effect is not shown either way, findings 12-10 07:17 corrected at 16:44) ✔ | A01; protocol 0x0047, 20–90 s. At 25 s the valve closes about 6.3–7.2 steps/min against 4.8–5.5 at 30 s over the first 10 min at the floor, ratio about 1.3 (like for like); the first descent alone read 6.9 against 5.8, ratio 1.19, with unlike start points (findings 12-05 17:25) |
| 121[5–12] | Main EEV heating target superheat 1–8 | 7, 6, 6, 7, 7, 4, 4, 4 °C (factory 7, 6, 6, 5, 4, 4, 4, 4; A05 / A06 at 7 K standing since 12-08 16:46, owner go) | ✔ [9] (A06) is band 04's: raised 4 → 7 K on 12-08 05:59 it reversed the valve within 25 s and closed it 316 → 80 in 25 min; restored to 4 at 06:25. [8] (A05, band 03) 5 → 7 at 05:54 gave no valve response in 5 min (band 03 not active, or the target latched at the start), restored 05:59: ≈ by order |
| 121[13–16] | Main EEV cooling target superheat 1–4 | 5, 4, 4, 4 °C | |
| 121[17] – 122[4] | Heating main valve initial opening 00–07 (live) | **350, 300, 200, 200, 160, 190, 120, 100** (A16 260 → 200 at 12-16 08:40) | **Tuya stores half** (175 … 50). Factory 350, 300, 300, 250, 200, 190, 120, 100: band 03 (A17, 122[0]) 250 → 220 on 12-06 21:40 and → 200 on 12-07 12:00; band 02 (A16, 121[19]) 300 → 260 on 12-07 12:18 (owner's go each, whole-set diff clean). Band 04 (A18, 122[1], stored 80) is 160 since 12-08 17:31 (owner go 17:30, the softer step first); 140 was written at 09:26, 09:50 and 11:10, the first two undone by watcher false reverts (09:47, 10:29), and no start at 140 ever ran. No start at 160 has happened yet, so the index's function is ≈ (200 is also A17's value) until the first start at probe ≤ −5 opens at 160. The band is picked from the ambient probe at the start (see its note in Live-value notes): of the 165 starts 12-02..12-08 07:20, probe −4 … +2 chose band 03 (160 starts), −5 band 04 (by the A06 test; first natural band 04 start 12-08 08:59, opening 200); 300 was the opening of bands 01 and 02 until 12-07 12:18, and a start at probe 3 on 12-08 10:26 opened at 260 (≈ band 02); bands 05–07 never observed |
| 122[5–8] | Cooling main valve initial opening 00–03 | 450, 350, 300, 300 | Tuya stores half |
| 122[9–12] | Hot water main valve initial opening 00–03 | 350, 300, 200, 150 | Tuya stores half |
| 122[13] – 123[0] | Heating main valve automatic adjustment lower limit 00–07 (live) | 100, 100, **80, 80, 80**, 80, 60, 60 | Tuya stores half. ✔ Bands 02, 03, 04 = A32, A33, A34 = 122[15], [16], [17] = 80 (factory 90, 90, 90): 122[15] and [17] since 12-05 16:42; 122[16] 80 since 12-06 23:12 (12-05: 70 from 11:49 to 18:23, 80 from 18:55, 76 from 19:12; the 70 gave the hottest defrost recovery). The other bands are as first read. Whole-set diff clean. The valve's actual floor is the strictest of the band limit and 123[3] (next rows): 80 now |
| 123[1] | Exhaust temperature regulated by main expansion valve | 90 °C | |
| 123[2], [3] | Main EEV opening for defrosting; **minimum opening of the main EEV (labelled "in hot water mode", but it floors the heating valve too, ✔ 2026-12-05 15:42: valve went 80 → 70 only after this was lowered)** | 450; **70 since 2026-12-05 15:03** (was 80) | Tuya stores half. 1 write, whole-set diff clean. Lowering one floor shows an effect only if it was the binding one (tracker § What a valve or frequency test identifies) |
| 123[4], [5] | Mode selection of main EEV; manual steps (A41; A42 standby park) | Table (2); **350 (factory)** since 2026-12-27 16:09 (80 from 12-18 21:36, 250 19:12–21:36 that day) | steps stored half (`123[5]`: `175 -> 125` Stage 1, `125 -> 40` Stage 2; bus `0x0062 = 40 (0x0028)`, `0x0041 = 0x0031`). ✔ Stage 1 closed (`235 -> 539 -> 250`, startup `250 -> 300`); Stage 2 (`80 P`): parks on 80 and `80 -> 300` starts seen (findings 12-18 23:56); at probe 0.5 to 2 C 80 gave no benefit and a slightly longer thaw after a stop (one chain, a hint; findings 12-27 11:28, 14:50); mild weather reads the same at both (12-25 05:13). The night of 12-29 to 12-30 at 350 (probe 0) thawed in 3.5 to 6.0 min against 5.0 to 7.5 at 80 on 12-27; below 0 C the two are not compared, no night at 80 is planned, **350 stays** (findings 12-31 03:50) |
| 123[6], [7] | Main EEV superheat ratio / differential coefficient | 5, 1 | |
| 123[8], [9] | Mode selection of assistant EEV; manual steps | Auto (0); 350 | steps stored half |
| 123[10] | Ambient temperature of starting assistant solenoid valve | 23 °C | |
| 123[11–14] | Assistant EEV exhaust ratio / differential, superheat ratio / differential coefficients | 6, 1, 6, 1 | |
| 123[15], [16], [17] | Assistant EEV regulation period; target exhaust temp; exhaust temp of closing | 20; 95 °C; 60 °C | |
| 123[18], [19] | Assistant EEV opening during cooling; delay of opening | 150 (stored 75); 10 s | |
| 124[0], [1], [2] | Cooling assistant circuit opening; exhaust gas difference of closing; assistant EEV control mode | Disable (1); **5 °C**; enthalpy superheat (0) | ✔ [1] = display B63. **Every cloud write to DP 124 sets [1] = 16**, whatever array is sent (first seen with the 11:45 write for [17], reproduced 12:50), and 5 cannot be written back from the API or the app: only the unit's display sets it. 5 is the real value (the display's own writes reach the cloud within a minute), so the 16 is a side effect, not a stale cloud copy. A shadow read at 12:58 shows 5, so it was set back on the display (the display itself was not re-read). Never write DP 124, or any factory group DP 119–126, from outside (`.claude/rules/pump-writes.md`) |
| 124[3], [4] | Max fan speed under silent mode, heating/DHW; cooling | 60, 60 | |
| 124[5–11] | Target overheat correction value 1–7 (display B77–B83; "overheat" = superheat) | −5, 5, 10, 15, 20, 30, 30 °C | ≈ assistant valve's (group B, after its control mode B76); the register map gives the name and range (−30 … 30) only, not what selects 1–7. Inert while the assistant valve stays shut (never open with the compressor on, findings 12-08 14:20); not the main valve's, which holds its band target 4–5 K |
| 124[12], [13] | not in the app list | 0, 180 | unidentified |
| 124[14–17] | A-phase current, voltage, **water flow**, in/out temp difference compensation | 0 mA, 0 V, 0.0 m³/h, **−0.6 °C** (stored −6, tenths) | ✔ [17] set 2026-12-04 11:45 (owner's decision) to cancel a 0.6 K outlet-high sensor offset measured from the pump's own off-period heat figure (1.2–1.7 kW at 1.83 m³/h = 0.56–0.80 K). Took effect at once: the implied ΔT behind the heat figure fell from 5.1 to 4.7 K within 30 s of the write while running; the display shows C10 = −0.6; and in the 13:56–14:07 off period with the pump circulating (1.83 m³/h) the heat figure read 0.6 → 0.4 → 0.0 kW against 1.2–1.7 kW in every off period before the change. **Still needed under firmware 2.2.0** (`heatcheck` 12-27: raw split late in a stop 0.51 K before the update, 0.44 to 0.54 after, 0.32 in the 55 h Away stop of 12-20 to 12-22; **the offset with the compressor on is unmeasured, and 0.1 K is 0.21 kW, about 3 % of the heat**, findings 12-28 16:23; with C10 at 0 on 12-14 the board read flow x raw split within the resolution of 13 whole-degree rows). Since 2.2.0 the heat figure is 0 as soon as the compressor stops, whatever C10 is (12-14 16:17: 10.9 to 0.0 kW at the stop with C10 at 0), so check C10 by the raw split in `heatcheck`, not by a zero heat figure; `COP today` reads about 2 to 4 % lower since 12-14 15:06 for that reason. It feeds the heat/COP figure only; the displayed integer temperatures still differ by 1 at times, and the control uses the inlet alone. **Heat and COP figures before and after 11:45 are not comparable** (about 1.3 kW lower at the same flow) |
| 124[18] | With expansion board or not | 1 | (Er73 = expansion board comms) |
| 124[19] | **Power linear compensation coefficient** | 75 | feeds the pump's own power figure; meaning of 75 unchecked |
| 126[0–17] | **[0] = C13 B-phase current compensation, [1] = C14 C-phase current compensation, in mA ✔ (display 0.3 A / 8.2 A = cloud 300 / 8200, 12-14 after the 2.2.0 update; both 0 before)**, power comp., EEV initial opening hold time, max HW tank temp, compressor preheating (Disable), preheating power-down time, preheating times 1–5, low-pressure protection / recover, pressure switch (Invalid), DC fan 1/2 selection, DC pump type | 0 except [0] 300 and [1] 8200 since 12-14 | DP 125 is not a parameter group |

The list ends with a **Reset** button: do not press it (presumably the factory data reset, which restores every setting).

What this settles:
- **Compressor frequency.** The speed steps run 30–85 Hz; silent mode caps heating at 60 Hz; "powerful" adds
  15 Hz. The pump held 40–70 Hz in heating until 2026-12-05 08:41 and holds the floor at 35 since (R12 = 35), with the boost at 45 / 65 Hz since 12-16 08:45 (R08 / R09); 30 Hz (R00) is not used. The highest step the pump may reach is set here,
  not in the manuals.
- **Water flow is regulated in Auto, set in Manual; neither is faulty.** In Auto (F04 = 1) the circulation pump
  adjusts its speed (50–100 %, 10 % steps every 60 s) to hold the inlet/outlet difference at **5 °C**. Flow
  then follows heat output: 5.9 kW ÷ (1.163 × 5 K) ≈ 1.0 m³/h, matching the measured 1.11 m³/h. The rated
  3.78 m³/h is the same 5 K at the full 22 kW (22.0 ÷ (1.163 × 5) = 3.78). Low flow at part load is by design.
  This pump runs in Manual at 80 % since 2026-12-04 10:29 (§ F06), where the speed does not follow the output.
- **The floor and the valve floors were lowered on the owner's decision, with no answer from Power World**
  (R12 35, A33 80, bands 02/04 80, 0x0061 70; binding floor 80). Why the caution: at the 40 Hz floor and the 90-step limit (12-04 03:00–07:00) the pump's own
  sensors read suction superheat 2.6 K mean (0 at times) and discharge gas 57 °C against water outlet 48.7 °C (discharge
  superheat about 6 K), close to wet suction; the sensors read whole degrees and are uncalibrated, so abort rules are relative
  (tracker F1). At 35 Hz with the valve pinned at 80 suction superheat median is 1–2 K (never 0) and discharge − outlet 10–11 K, no fault (findings 12-07 18:00, 18:20; the 3–5 and 3.5–6 K read earlier were wrong).

## What is normal now

State of this unit as of 2026-12-31 (P22 = 1, P23 written hourly by the HA heating curve since 12-27 08:08, P24 = 8 (since 12-27 08:07), P01 = 5 (owner, 12-09 08:55), P14 = 6, circulation pump Manual 80 %; R12 = 35 Hz (factory 40),
frequency points 9 / 10 = 45 / 65 (since 12-16 08:45; 50 / 65 from 12-09 04:4x; 55 / 70 from 03:33; 60 / 65 from 02:22; 70 / 75 before), A33 = 80, bands 02/04 limits 80, 0x0061 = 70 (binding valve floor 80), standby position A42 = 350 (factory, since 12-27 16:09; 80 from 12-18 21:36), A01 = 25 s, A17 = 200, A18 = 160 (since 12-08 17:31; 140 was written and never started at; no band 04 start at 160 yet), A05 / A06 = 7 K (since 12-08 16:46), band 02 opening (A16) 200 (since 12-16 08:40; 260 before), D06 = 70, in/out compensation −0.6 K; the fan at the 35 Hz floor reads about 500 rpm, an HA reading of 12-05; run figures below are from 12-07 at
about −0.5 to 0 C unless dated 12-08 (night 2: findings 07:50; afternoon: 15:40, 16:35); model and measurements:
`heatpump_configuration_plan_2026-12-04.md`; live set: `CLAUDE.md` § Current state; open items: `TODO.md` and `heatpump_potential_optimisations.md`).

- **Cycle:** restart at return = curve target − 6 (P01 = 5 since 12-09 08:55, 4 from 12-09 00:56, 3 before: target − P01 − 1; measured at P01 = 2, 3 and 5:
  13:56 stop at 46 with target 44.8, 14:07 restart at 40 with target 44.0, off 10.5 min); boost at frequency point 9 (70 Hz until 12-09 02:22, then 60, 55, 50 and 45; point 10 in a minority of boosts; 60 in Silent)
  for 7.2 min on average (Smart boosts, 79 cycles 12-02 to 12-05) until the return reaches the target (so the restart differential P01 sets how much of a run's heat the boost delivers: the thermal mass 570 kJ/K × 4 K at a 5 kW surplus gives the 7 min; findings 12-07 19:45); then the floor (35 Hz now; the compressor may sit at 38–40 Hz for a while first, R12 being a clamp); stop at return = target + 2.
  At P01 = 5, 12-28 00:00 to 12-31 08:50: 111 runs, median 17 min (8 to 64), off periods median 22 min, at most 2 starts in any 60 min; the two off periods under
  12 min followed a defrost (findings 12-31 08:59). The compressor's own limit is 6 starts an hour.
  Starts per hour is reported, not gated (band design doc 12-08 § 4–5): P01 4 lengthens runs on the boost side and is kWh-neutral (findings 12-07 20:28, 21:00); the lever against cycling is the floor side or the curve. A start costs somewhere between about nothing and 4 % of the heat at 37 starts a day (findings 12-28 04:43). Above 0 °C outdoors the runs shorten and
  starts rise (model: 1.7 per hour at +2 °C, 2.2 at +10 °C); the manual's limit is 4 per hour, and the
  notification automation fires above 3.
- **The boost's evaporator runs 3–4 K colder than the floor's: its superheat is 3 K higher (5–6 against 2–3 K), plus about 1 K of gas approach from
  the speed; what sets the boost's superheat is open** (findings 12-16 10:30, `gap` tables A and D over 12-07..12-16; spec
  `docs/heatpump_boost_loss_hypotheses_2026-12-16.md`). The suction gas leaves the coil 2–3 K under the air in every state (probe − suction gas 2 K at
  the floor, 3 K at 44–52 Hz, flat across the superheat), so Te = air − (2 to 3) − SH. Inside one run-age bin the boost's superheat is 5 K at every
  valve position from 101 to over 220 steps (`gap --age`), so neither the valve position nor the run age sets it; a valve bin is a clock in a normal
  run, and the valve gradient of the unfiltered table is that clock. The fan does not move it (D06 70 → 80, 12-05), the initial opening held at
  188–290 did not (12-09), the boost speed 50 → 45 Hz did not (runs 1–3, 12-16); the band target does not set it either (boost SH 4.7 K at a 7 K target
  against 5.6 to 5.9 at 6 K on bus rows, findings 12-17 00:14). It falls with run age at every speed, so most of the boost's extra is the start transient; at matched age and lift
  the boost's of ideal is 0 to 6 % under the floor's, more in the cold (findings 12-17 00:18). The 12-08 06:07–06:25 constant-speed closing test (coil − Te 4–5 → 1–2 K, heat +35 %) is the open-valve branch, one
  episode, not the normal boost. "Speed" in a boost sentence means the compressor's frequency point 9 (R08), never the fan or the pump.
- **The coil sensor (TE) reads between Te and the suction gas: within 1 K of the gas at boost speeds, 2–3 K under it at the floor** (`gap` c-gas,
  12-07..12-16; findings 12-16 10:24), whatever the wire controller's system diagram draws. So **coil − Te is not an evaporator loss**: it is the superheat
  at that sensor. The air-side approach is probe − suction gas (2–3 K, flat); probe − Te is that plus the superheat.
- **The board's heat figure is flow × (outlet − inlet − 0.6 K) × 1.163** (`heatcheck` on 1097 bus-live rows, 12-10/11: 1.32–1.36 kW under the raw
  split in every phase; C10 = −0.6 K set 12-04 11:45 against a 0.6 K outlet-high sensor offset). The stop readings do not fix it: 0.5 K on
  the bus day, 0.44 to 0.64 K in ordinary stops (growing with the cooling rate), 0.32 K in the one long steady stop (12-20 to 12-22, water 22 to 28 °C; 4 h means
  0.28 to 0.35; over all stops past 1 h, 0.28 to 0.43; findings 12-28 16:23, 16:28). If 0.32 K holds with the compressor on, the board reads about 9 % low;
  if 0.6 K holds, nothing. heat_output is the compensated figure (unverified under load, § Rated performance); a heat computed from the reported water temperatures overstates by 1.3 kW at 1.8 m³/h.
- **Runs at a mild probe (3–11 °C) did not pin at the 260 opening** (findings 12-09 17:22, 12-10 18:59, 12-16 08:33). Since A16 260 → 200 at 12-16 08:40 pinned samples appear (16 in the 200 group on day one, findings 12-17 00:0x) and band 02 reached the level band 03 had (findings 12-17 00:0x); at opening 200 `bands` reads 0.455 to 0.476 of ideal at probe 4 to 8 (12-28 to 12-31, findings 12-31 08:59). As read before that write (12-09 to 12-16): the start lands in band 01 (opening 300, probe 8–11) or
  band 02 (260 until 12-16 08:40, 200 since; probe 3–7; 76 starts at 260 12-10..12-16, `bands`), the boost (50 Hz point until 12-16 08:45, 45 since) lifts the return in 5–8 min, and the loop warms faster than the valve closes (5 steps a minute
  at A01 25 s), so the run ended in the descent at target + 2 with the valve still at 130–258 after 10–24 min, one start an hour. Lift-normalised efficiency
  there is lower than at night: of ideal 0.401–0.420 over 8 runs at probe 7–11 (12-10 12:12–17:41, Te 0, Tc 40–43, COP 2.59–2.81) against 0.443–0.453 at probe 2 at night
  (Te −3, Tc 48, COP 2.35–2.39, pinned 3–4.5 min). Band 02's 0.405–0.412 at 260 was the valve's closing time (findings 12-16 08:33); the mild-regime level at band 01 (300) is not attributed to the valve; the candidates (compressor efficiency and fixed loads at a small pressure ratio,
  no floor phase, the start ramp's share of 10–18 min runs, the probe reading high in daylight) are unchecked. Normal, not the open-valve branch (the valve is closing every row). Of ideal is therefore not flat against lift: 0.40–0.44 in the mild regime (ideal COP ≥ 5.8), 0.43–0.47 in the cold one (4.8–5.4), over 12-09 to 12-13 (`cycle`, findings 12-14 00:05); compare like regimes (bin the `cycle` rows by ideal COP), a whole-day figure mixes them. Within the mild regime the 12-12 and 12-13 daytime runs read about 4 % under 12-09 to 12-11 (0.395–0.406 against 0.40–0.44) with the same settings, the base-plate heater off, humidity not separable from the day and the Tuya columns at their resolution limit; unexplained, waits for the bus on a dry mild day (findings 12-14 00:05 to 00:27, tracker item 25).
- **Run phases at 35 Hz with the 200 opening** (findings 12-07 15:40, 16:35; measured with the 70 Hz boost): after the boost (4–5 min at ≥ 50 Hz, about 9.6 kW for 5.25 kW,
  COP 1.83, superheat 6 K; findings 10:05) the valve starts the floor at 148–160 and reaches the 80 limit in 9–11.5 min (18 min at the 250
  opening, 13.5 at 220); in the pinned phase superheat median is 1–2 K (never 0) and heat 6.3–6.4 kW. The descent carries the lower
  heat (5.8–5.9 kW) and reads superheat median 3 K (findings 12-07 18:00, 18:20). A short off period after a defrost
  gives a run with no boost: the compressor sits at 35 Hz with the valve still at 200 and superheat 2.5–4 K, with up to 50 % of
  samples at or below 1 K; no setting changes that.
- **Run logic** (measured 12-04; 12-07 19:45, 20:20; 12-08 05:20): ✔ every start opens with a 39–40 Hz step of 2.5–3.5 min (no parameter), then ramps to
  the boost, frequency point 9 usually and point 10 in a minority (70 / 75 until 12-09; 45 / 65 since 12-16 08:45, state line above), until the return
  reaches the target. Measured 12-09 at probe +1 (findings 04:05): the boost's saturation temperature rises about 1 K per 5 Hz of speed (−9 at 69, −8 at 59,
  −7 at 54 Hz) with the Smart fan held at about 690 rpm by the cap; boost COP 2.1 to 2.2 at every speed within the integer heat sensor's ± 5 %, the boost 4 to 5 min
  for the 4 K lift at P01 3; the descent reached the floor in 2 min each time. Then the demand drops to the
  floor clamp (R12, the lower limit of constant-temperature operating frequency), the valve closes to the band's lower limit (80), and the compressor stops at target + 2 (no parameter; it read +1 on the integer
  sensors at 12-07 22:19 and 12-08 02:43). Restart at return = target − P01 − 1. ✔ When the load exceeds the floor's output (probe −5…−6, target
  47–48, first seen 12-08 03:12, never before) the compressor does not drop to the floor and stop: in constant-temperature mode (frequency operating mode after constant temperature, P25 = 0) it modulates
  between the floor and the boost and holds the return at the target. ≈ The demand is proportional to the error (a return 1 K under the target gave
  57–67 Hz; 70–75 Hz appear only at a cold start with a 4 K error; read in one regime). The floor limit (R12) decides cycling against modulation, not the valve branch. ≈ The ambient probe at the start instant picks the band (observed: −5 or colder band 04, −4 … +2 band 03; opening row in § Settings), and a band's opening acts only at a start in that band.
- **Two valve states under modulation** (findings 12-08 04:35–08:50; ✔ the states and the closing test, ? the cause): the main valve runs in table
  mode and moves every main valve action period (A01, 25 s) on (superheat − the band's target superheat), bounded below by the band's limit (80). *Pinned:* valve at the
  limit, superheat 1–3 K under the target, the loop asking to close and the limit holding it; COP 2.0–2.5 (47 Hz: 7 kW at 3.49 kW, COP 2.0 at 06:43–06:50;
  59 Hz: 9 kW at 4.47–4.63 kW, COP 1.95–2.03 at 07:52; 36 Hz: 6 kW at 2.76 kW, COP 2.2 at 08:45). *Open:* valve 180–300, superheat 3–5 K at the target,
  COP 1.2–1.5 at 51–67 Hz, discharge − outlet 4–6 K, coil sensor 3–5 K above the saturation temperature. The superheat loop is flat in this regime: opening
  177 → 316 over two hours did not lower superheat and closing 316 → 80 did not raise it, so the loop never closes the valve; only a sustained low-frequency
  phase (about 7 steps a minute, 200 → 80 in 12–18 min after a drop) or a higher target superheat does. ✔ Test 12-08 05:59 (band 04 target 4 → 7 K): valve
  316 → 80 in 25 min (limit at 06:24:44); at a constant 56–57 Hz and 4.55–4.59 kW (06:07–06:18) the valve going 251 → 176 raised the heat 5.5 → 7.4 kW,
  and by 06:25 (valve 80, 43 Hz) discharge − outlet had risen 5 → 11 K. The branch is decided at the demand rise by the
  superheat loop, not by the valve's position alone (≈, two cases): the capped run entered the open branch with superheat at the target (4–5 K) when the demand
  rose; the 12-08 08:04 baseline start met a demand rise with the valve at about 150 and superheat 2–3 K under the 4 K target, and the valve went on
  closing to 80 (pinned 36 Hz, COP 2.2, 08:45). The only entry on record is the boost capped at 60 / 65 Hz on 12-07; that cap was reverted, the band targets have been 7 K since 12-08 16:46, and the points today are 45 / 65 Hz. The HA automation
  `heat_pump_open_valve_modulation` (38–68 Hz, valve > 120, superheat ≥ 4 K, run at least 15 min old, for 15 min) notifies on the open branch. `heat_pump_wet_suction` (running superheat below 1 K for 2 min) and `heat_pump_discharge_collapse` (discharge − outlet below 3 K for 3 min in a run at least 15 min old)
  notify on a lost margin; replayed 12-02..12-08 with 0 fires (`alerts`, findings 12-08 16:58, 17:08), fire path exercised in the HA tools 17:12; the `for:` hold itself is proven only by the replay,
  and a `for:` resets on an HA restart, so these are notifications, not a safety backstop. Why an open valve starves the coil is
  unexplained (tracker item 15).
- **Hourly rise at the floor** (≈ a timed routine; the label is a hypothesis): after about 57–60 min of continuous running at ≤ 40 Hz the compressor rises to
  59–60 Hz for about 2.5 min and drops back (recorder: islands of 57–60 min at ≤ 40 Hz on 12-04 01:12–02:10 before any write, 12-07 22:39–23:39 and 23:42–00:39 each ended in one; no island under
  50 min had one). It pulls the coil about 2 K colder and can trip the defrost rule on the ambient − coil difference (P14) (it did on 12-04 02:13). Oil return is the
  usual reason on inverter compressors; no manual or register names it. Not the same as a load-driven ramp (return under target) or the post-defrost boost.
- **Whole-window figure** (✔ `hp_analyse.py window`, kWh electricity per kWh heat over whole runs, all hours; findings 12-31 03:50): 0.37 on 12-24 to 12-26 (probe mean 6.2) and 0.40 on 12-28 to 12-30 (5.9, with the
  heating curve and colder hours in it); 0.43 on 12-27 00:00–11:24 at probe mean 1.7 with one defrost (findings 12-27 22:33, 12-28 04:30). 0.75 was the open valve branch (12-08 02:50–05:58). The 0.47–0.51 read on 12-07
  predates the signed defrost heat (findings 12-09 07:40): re-derive it before comparing. A setting is judged by alternating nights, never one window.
- **Power switch off (DP 1)** ✔ stops the circulation pump too (12-08 07:58:14: flow 0.0, pump "actual" 0.0, power 0 W; flow back at 08:04:44; findings 12-08 14:00). The
  return sensor then reads a stagnant pipe (48 → 44 in 5 min, back to 47 when flow resumed) and the compressor restarts at 29 Hz for 4 min, then 49 Hz
  (12-08 07:57–08:10). Read such a start as "after a power cut", not as a natural restart. DP 5 is `work_mode` and has no off.
- **Circulation pump:** Manual 80 % setting, 1.82–1.84 m³/h, pump "actual" about 32, in every phase and through every off period; the outlet − inlet split is 3–4 K at the floor and 5–6 K in the boost. In Auto (F04 = 1, until 12-04 00:52) the controller ran 50 % (1.11 m³/h, split 4–5 K) at the floor, 80 % in the boost and 100 % (2.07) in the off period (`hydro`, findings 12-09 01:20). It is running through every off period (flow 1.83 at 23 W and at 109 W alike, findings 12-08 14:00). The off-period power is about 100 W at a probe of about +2 and below and 23 W above: an extra ~85 W load switched by the ambient reading, not the pump: the base-plate anti-freeze heater under the unit (owner, 12-08 13:53): a self-regulating heating cable the owner added (podnogrijanje.ba SGK-1001, 25 W/m at 230 V, on at 25 °C / off at 65 °C cable temperature), fed from the pump's chassis-heater output, looped on the pan and about 10 cm into the ground against ice (owner 12-15 11:45); it goes 10 to 20 cm into the drain pipe (owner 12-27 22:17). Whether the two describe the same length of cable is not on record. It sits inside the pump's power reading, so cold-day off periods and the whole-window figures include it; it follows the probe, which moved 12-08 12:54.
  The pump draws about 100 W at any speed (owner; ? the whole unit reads 22 to 23 W in a mild stop with it running and 0 W with it off, so the meter sees it but may read it low, § Flow, power and heat readings). Flow does not follow the heat output (that is Auto).
- **Outlet − inlet:** 0–1 K while the compressor is off; 3–4 K at the floor and 5–6 K in the boost at this flow (`hydro`, findings 12-09 01:20).
- **Frequency at the floor:** the reading alternates 34 and 35 Hz at R12 = 35 (39 and 40 at R12 = 40). Readings of 10–30 Hz appear only in a start ramp.
- **Mode:** Smart; the HA automation moves it to Power after 30 min below −9 °C and back to Smart above −6 °C
  (an HA-context change, normal). Capacity (pump's uncalibrated figures, measured with the 70 / 75 Hz boost before 12-09, not
  re-measured at 45 / 65): Smart covers to about −11 °C, Power to about −13 °C, Silent runs out at about −7 °C.

**Water against the target.** The pump cycles on the return between target − P01 − 1 and target + 2, so the hourly inlet mean sits 2–3 K under
the curve target at every ambient (`room` target-inlet: 1.9–2.9 K on 12-16 00:00–06:00 at P01 5), the radiators run at the water mean (inlet +
outlet) / 2, about 1.5 K under the target at a 4 K split, and the compressor condenses against the outlet (`window` outlet C: 43.7 °C
electricity-weighted on the night 12-15/16 at a target of 41.6–43.4). The house fixes the water mean it needs at a given outdoor temperature;
the target, the hysteresis and the flow only decide where the return and the outlet sit around it (`.claude/rules/mechanism-first.md`).

**Water outlet while the compressor runs, by probe** (`running` prints it now; this table: one-off query on the `*_best` sensors, findings 12-28 05:38; 12-19 to 12-24 left out as outage and reheating;
those days read 43.7 °C at probe 7, up to 48). Water of 45 to 48 °C belongs to about 0 °C outside, not to 7.

| Probe (rounded) | 12-08 to 12-18, mean (10th to 90th percentile) | 12-25 to 12-28 |
|---|---|---|
| 7 °C | 40.5 (36 to 43), never 45 | 41.7 (37.6 to 44.9), 10 % of the minutes at 45 or more |
| 5 °C | 41.7 (37 to 44.9) | 43.1 (38.6 to 46.2) |
| 0 °C | 45.6 (41 to 48) | 45.2 (41.2 to 47.7) |

Under the heating curve of 12-27 the water is warmer in the lower tariff: outlet while running 44.1 °C at probe mean 5.9 on 12-28 to 12-30 against 42.7 at 6.2 on 12-24 to 12-26 (`window`, findings 12-31 03:50).

**Power while running** (steady = speed held over 3 min or run older than 5 min; one-off query, findings 12-28 05:33):

| Setting | Speed | Lowest steady | Average |
|---|---|---|---|
| Factory, 12-02 to 12-04 (39 rows) | 38 to 41 Hz | 2.83 kW | 2.95 kW |
| Minimum speed (R12) 35, since 12-16 | 34 to 35 Hz | 1.92 kW | 2.37 kW |

Under 2 kW it reads at speed changes and in the last minutes of runs with cool water (12-22, 12-23; `hydro` descent: outlet 37, return 33 °C, 7.4 kW for 2.09 kW,
COP 3.55). The label's 1.68 kW belongs to 7 °C outside and 35 °C water; at the floor at probe 6 to 8 (34 to 36 Hz, outage left out, 323 min) the pump takes 2.29 kW
with 43.4 °C water: of the 0.6 kW over the label about 0.2 is the warmer water, about 0.3 the speed (35 against an inferred 30 Hz) and about 0.1 unexplained
(findings 12-28 05:38).

| Looks broken, isn't | Why |
|---|---|
| COP shows 20–67 for minutes (seen before the 2.2.0 update of 12-14) | The compressor is stopped and the board still reported heat from the flow/return difference, over standby power. Since 2.2.0 it reports 0 kW once the compressor stops and the spikes are gone (0 to 5 readings a day above 6, at most 8.0, 12-15 to 12-27). Ignore COP at 0 Hz (the dashboard chart pins its COP axis to 1–4 for this reason). |
| Heat output reads 0 kW as soon as the compressor stops, although the outlet is still above the inlet | Firmware 2.2.0 (12-14): the board no longer reports the heat the condenser still gives off (before it, about 0.04 kWh a stop on 12-10/11; since it, 0.046 to 0.052 kWh a stop reaches the water uncounted, `heatcheck`, findings 12-27 14:50). So `COP today` and `window`'s all-hours column read about 2 to 4 % lower since 12-14 15:06 for the same machine: compare across the update on the compressor-on column. The zero says nothing about the in/out compensation (C10); check that by the raw split in `heatcheck` (findings 12-27 10:02). |
| `COP today` steps at midnight (12-26/27: 2.67 until 23:59, blank from 00:00, 2.07 at 00:03:46, 2.59 by 00:12:57) | The daily electricity and heat counters restart at 00:00; the sensor is blank up to 0.2 kWh of electricity, and its first value covers only the start-up of one run. Compare days with `window` over the same clock hours at matched probe, never across the reset (findings 12-27 08:39). |
| A whole night at a probe of 0 to 1 °C reads a COP near 2.2 | Normal on firmware 2.2.0: `window`'s all-hours column over the stretches of 12-16 to 12-18 and 12-27 reads 2.12 to 2.23 with a defrost in them and 2.17 to 2.32 without (12-29 22:00 to 12-30 07:00 at probe 0.4, under the heating curve: 2.19 at outlet 47.7, findings 12-31 03:50); inside a run, 15 to 30 min in, the `frost` medians are 2.53 (12-14 15:06 to 12-18) and 2.56 (12-27) (findings 12-27 09:44, 09:47). |
| Compressor stops while the return is above the target | It stops at target + 2 (the integer sensors read +1 at 12-07 22:19 and 12-08 02:43). |
| P05 (44) differs from `sensor.heat_pump_curve_target` | P05 is inert while P22 = 1; the curve sensor is the target the pump follows. |
| Pump "actual" speed (32) is far below the setting (80) | Another scale (§ Where settings sit in Tuya); the setting is applied in 10 % steps. |
| Outlet 1 K above inlet for a few minutes after a stop | Settles to 0 within minutes (P08 = 1 is unexplained, § Open). |
| Heat output reads +12 to +25 kW during a defrost while the return falls 46 → 35 | The pump's heat sensor is unsigned (|outlet − inlet| × flow): during a defrost the outlet sits 10 K under the inlet (recorder 12-09 06:22) and the loop LOSES that heat. `hp_analyse.py` negates it on defrost rows since 12-09 07:40; HA's heat integral and COP today use a signed sensor and count it negative too; the live "Heat output" tile stays unsigned. |
| Heat output about 4.8 kW right after the drop to 40 Hz, rising to 6.8 kW at constant input | The main valve re-opens to the band's initial opening at the start of a run (band 03: 200 now, 250 on 12-04; 450 only after a defrost) and closes towards its lower limit (80 now, 90 on 12-04): at 40 Hz and 250 it took about 35 min, heat 4.8 → 6.8 kW at a constant 2.9 kW input, discharge gas 51 → 60 °C, about 0.5 kWh per cycle (about 8 %); at 35 Hz and 200 it takes 9–11.5 min (heat 5.8–5.9 → 6.3–6.4 kW). Live values: A17 200, A01 25 s (`heatpump_potential_optimisations.md` item 2, step F6). |
| Compressor stays at 38–40 Hz for minutes after a boost although R12 is 35 | R12 is a clamp on a demanded speed (≈): the demand falls as the run goes on (12-05 08:41–08:58: 17 min at 38–39 Hz, then 35). |
| A run of 9–11 min that ends right after the boost, with no floor phase (12-07 11:20, 17:22) | The stop rule fired: the return reached target + 2 while the compressor was still coming down from 70 Hz. After a short off period (8 min, return 45 → 40) the boost's 5–6 kW surplus lifts the return the 4 K to the target in about 9 min, and the ramp-down's heat (8 kW at 59 Hz, valve still 160–180) carries it the last kelvin or two. Whether it stops there or goes on to a floor phase can hang on 1 K of curve target: the 17:22 run ran at a target of 43 (probe 0 °C) and stopped at return 45; the 17:40 run at a target of 44 (probe −1 °C) touched 45, fell back to 44 and ran 34 min to a stop at 46. Not a fault; such a run is all boost, COP about 1.9 (findings 12-07 19:55, `raw` 17:10–18:16). |
| Valve sits at exactly its limit (80) for minutes before the stop | Normal: at 35 Hz with the 200 opening the limit is reached 9–11.5 min after the first floor sample, in the runs long enough to get there (22–34 min); superheat pinned there reads 1–2 K (median, never 0). |
| EEV sweeps `87 -> 363 -> 350` (~100 s after stop) and pre-positions before compressor Hz rises | Normal homing and pre-start sequence (`sniffer_trace.py` on 2.4 s Modbus frames): after a stop, the controller drives `0 -> +550` open against the 500-step mechanical upper stop to zero-reset the stepper, then steps `-150` back to the `350` standby park (10 s sampling aliases `+550 -> 500 -> 350` into `363 -> 350`). Before a start, 33/33 raw runs step `350 -> 300/260/200` 9–15 s before `Hz > 0`. |
| Outdoor coil warms `+3.5 K` and `Te` climbs `+2.5 K` (`3.5–4.3 C`) during cold off periods (`probe <= +2 C`), the coil sitting at 0 °C for some minutes, longer from run to run | The coil coming back from below the air temperature, frost melting on it (inference; the time until it leaves 0 °C grows run by run and resets at a defrost, `offdecay`) and, at these temperatures, the base-plate heater under the unit. A one-way shift of refrigerant to the coil is possible; thermosiphoning needs a return path the circuit does not show, and oil dilution from it is not measured (findings 12-18 15:42, 12-25 04:55, 05:29). A park at 80 instead of 350 read the same Te − ambient at probe 0.5 to 2 C (findings 12-27 11:28; the liquid line was not compared at the same outlet temperature, 14:50). |
| Defrost about 7 min into a run, several times in an afternoon | The P14 rule: the boost pulls the coil to −3..−4 C and a sun-warmed probe (old position, until 12-08 12:54) at +2..+4 C makes probe − coil 5 K (Live-value notes, Defrost entry). Count per compressor hour before calling it frost. |
| Ambient reads 11–16 C in sun with the compressor off, band 02 chosen at start, curve target high then falling (old probe position, until 12-08 12:54) | The probe was sun-heated when the fan was off (Live-value notes). The reading fell to the real value within about 6 min of the fan starting. The shaded position since 12-08 12:54 reads right in sun (findings 12-31). |
| Discharge − outlet reads 0–4 K for the first minutes of every start | Normal: the discharge gas is cold after a stop (12-08: the 10:26 start read 4, 4, 5, 5 K at 10:28–10:34; the 10:49 start 2, 4, 5). A replay over 12-04 11:03 to 12-08 10:58 (107 starts) found 121 two-read episodes under 5 K with no start window and 9 after a 20-min start window: 7 are the open-valve run of 12-08 04:49–05:56, 2 normal band 02 descents at 35 Hz (12-07 10:52, 12:20; valve 200–260, 3–4 K for 10 min). A margin that stays under 5 K is the signature of the open side; it rises as the valve closes (boost median 16 K at the limit, 10 at 101–160, 6–7 at 161–220, 5 above 220; findings 12-08 11:10). |
| Compressor rises from the floor to 59–60 Hz for about 2.5 min after about an hour at the floor | The hourly rise, a timed routine (Run logic above): not a fault, not a boost; it can pull the coil colder and trip a defrost on the ambient − coil rule (P14). |
| Suction superheat reads −1 to −3 K for 1–2 min right after a stop | Normal at every stop since 12-02 (13–23 a day, factory values included): at 0 Hz with the valve still at its running opening, positive again within 2 min; the two whole-degree readings behind the template cross at the stop. Never read below 1 K with the compressor on except one defrost-start row (12-05 18:15; the 303 sub-second recorder rows below 1 K while running are the template re-rendering between its two inputs' updates, `alerts`); the automation `heat_pump_wet_suction` notifies if it is (findings 12-08 16:58). The bus superheat shows the same: all 40 negative rows since 12-10 12:00 lie within 90 s after a stop (suction pressure rises toward equalisation and its saturation passes the lagging suction-gas temperature; `alerts` 0 fires; findings 12-11 00:09). |
| Superheat 23–36 K, discharge − outlet 2 K and the valve at 450–550 for a few minutes | A defrost (reverse cycle; 12-08 09:45: valve 450, superheat 23–36 K, margin 2 K, then a recovery boost at 69 Hz). The superheat is a template of two sensors in two transients: at the reversal the suction gas sensor reads the plate exchanger's warm refrigerant (27 °C) while the pressure transducer still reads the old low side (−6 °C), and the mirror image when the valve goes back (12-16 04:52:52, 35 K; every onset since 12-09 peaks 29–34 K; discharge 40–53 °C throughout). Never read it while the valve is ≥ 440. A 450–550 at 0 Hz right after a stop is the shutdown stroke, not a defrost (a defrost needs the compressor on). Any bound that watches the pump excludes the 20 min after a defrost onset. |
| Compressor holds 44–68 Hz for an hour or more with the return at the target, no stop | Constant-temperature modulation when the load exceeds the 35 Hz floor's output (probe −5…−6, target 47–48). Healthy with the valve pinned at 80 (COP about 2.0); with the valve open at 180–300 it is the poor branch, COP 1.2–1.5 (Two valve states above). |
| Compressor stops seconds after the target is lowered (a write of the ambient reference point of the heating curve, P23, or a curve step) | The stop rule is return = target + 2: a write that lowered the curve target 48 → 46 under a return of 48 stopped the pump 27 s later (12-08 08:49). |
| Compressor idle 3 min after a stop | The manual's restart delay. |
| A radiator surface reads about 36 °C | ≈ Normal near the end of an off period: on 12-28 04:19 (probe 5.5, target 42) the compressor had been off since about 04:02, water out 37.7 and back 37.1 °C and falling, restart due near a return of 36 (target − P01 − 1). Advice, not measured: worth a look if a radiator stays that low after the pump has run 15 min or more (on an upper radiator that can be its valve). Findings 12-29 16:34. |
| The ambient probe reads 2–5 K above the radar, `weather.home` and Smart Life in the evening and falls back overnight | ≈ The site (what is left once the display work and the CN1 tap were ruled out; the wall or unit mass giving back the day's heat is unchecked): the offset (12-09 16:00–22:00 hourly offset 1.4–3.2 K, peak at 18:00, with nothing connected to the bus; 12-10 about 5 K at 20:45, 0–2 K by 23:40). It is not the display work (the display is indoors, the probe at the outdoor unit) and not the CN1 tap (it faded with the tap still on). Probe-binned figures in the evening carry it: the curve target reads low and the start opens a wider band (band 02, 254–260) until the probe falls below about 6 (findings 12-10 19:41, 21:00, 23:43, 23:57). |
| Current cycle, off period and last cycle minutes right after a Home Assistant restart | They count from the trigger-based, restored `sensor.heat_pump_compressor_state_since` (attribute `for_state`; last cycle keeps the run start in its attribute `started`), so a restart mid-run does not reset them (shown by a restart at 00:30:41 on 12-11, findings 12-11 00:31). `binary_sensor.heat_pump_compressor_running` holds its last value while `sensor.heat_pump_compressor_frequency_best` has none (since 12-25), so a restart no longer reads as a stop. The old `last_changed` basis re-stamps to the start-up instant on every restart. |
| Off-period power about 100 W at a probe of about +2 and below, 23 W above (`offperiods` 12-09 to 12-14: 108 W and 100 % of samples ≥ 60 W at probe ≤ +2 over 68 periods, 22–23 W and 5 % above over 96) | The base-plate (drain pan) anti-freeze heater, which also runs 10 to 20 cm into the drain pipe, no ice since it was fitted (both owner, 12-27 22:17) (what it is: owner, 12-08 13:53: a self-regulating cable the owner added, 25 W/m, on the chassis-heater output, findings 12-15 11:53; tracker item 27; in the cold it stays on through runs too, off only for some minutes after a defrost, findings 12-27 11:28), not the circulation pump, which runs through every off period (flow 1.83 at both readings, findings 12-08 14:00). |
| 12-10 13:16 to 12-11 13:06 (the RS485 board attached) reads 7–10 % higher COP than the days around it, boost and descent alike | The lift, not the board: the curve target fell to 36–40 at the warmer probe (water outlet 42–43 against 45–47) and the air was warmer; 12-11 afternoon with the board unplugged reads the same as 12-10 afternoon with it on at the same ideal COP (`window` of ideal 0.437 against 0.439, boost 2.47 at Te −3 / −4 and outlet 42 in both). The probe read 2–3 K above `weather.home` on those days, so "similar probe" was not similar air. No run pinned with the board on, so "floor" there is the 35 Hz descent (findings 12-14 00:05). |
| `sensor.heat_pump_aux_eev` (assistant EEV) is 0 while the compressor runs, defrosts included | Normal: it reads 0 through the defrosts of 12-02 to 12-04 (9; read on the first 6 as of 12-04 morning). Its only non-zero readings are one sample (13–549 steps) 2–3 min after a stop, a shutdown stroke. |

**Looks harmless, is not:** a target or mode change in the history with **no HA context**. It means a cloud
write that should no longer happen (§ Settings).

## Normal operating values

Technical manual appendix C (p. 146–147), "for reference only": varies between units and with frost.

**Heating**, by ambient band and outlet water temperature:

| Ambient | Outlet water | Discharge gas | Return (suction) gas | Evaporator coil | Pressure (MPa) |
|---|---|---|---|---|---|
| 10–20 °C | 35 °C | 40–70 | 2–16 | 0–14 | 1.0–1.7 |
| 10–20 °C | 45 °C | 50–80 | 3–17 | 1–15 | 1.3–2.0 |
| 20–30 °C | 35 °C | 40–70 | 12–26 | 10–24 | 1.0–1.7 |
| 20–30 °C | 45 °C | 50–80 | 13–27 | 11–25 | 1.3–2.0 |

The discharge range is outlet water + 5 to +35 °C at every outlet temperature from 25 to 60 °C. The
manual gives no band below 10 °C ambient. Full table, including cooling: appendix C.

Other "normal" values:
- **Flow minus return 4–7 °C** in heating once running 5 min (§ 7.2, p. 61; troubleshooting p. 105).
  Larger means too little water flow.
- After a stop, **the compressor waits 3 min** before restarting (§ 7.2). This is normal, not a fault.
- **At most 4 on/off switchings per hour** (§ 8, p. 62).
- **Er 04 (antifreeze)** clears by itself; it is protection, not a fault.
- **Er 33** always comes with Er 32; Er 32 is shown first.

**Compressor frequency.** No manual or capacity table states the compressor's minimum or maximum, or says what frequency the table's MAX and MIN columns are (checked: text of all five manuals, and every
image-only page by eye: drawings, wiring, parts lists, performance curves, screenshots; no document states a 30–70 Hz range). The only figure
is P09, the defrost frequency, settable 30–120 Hz. In heating this pump holds **35 to 45 Hz, 65 in the coldest starts**, since 12-16 08:45 (35–70 Hz from 12-05 08:41, 40–70 before): the floor is R12 (35 now, 40 factory; the reading sits 1 below the step,
34–35 and 39–40), the top is frequency point 9 or 10 (R08 / R09), 60 Hz in Silent.
Readings of 10–30 Hz occur only during a start ramp. Detail and cycle pattern:
`heatpump_findings_2026-12-04_cycling.md`.

## Rated performance (PW060)

Source: `heatpump_manual_EN_operating_PW-E_2023.pdf` § 9, p. 49–50 (table "PW060-DKZLRS-E/S For heating"); the same table, also with
input power (e.g. 0 °C / 45 °C: MIN 1.87 kW, MAX 5.92 kW), is `heatpump_capacity_PD60-CRL-DC-E.pdf`.
Heating capacity (kW) and COP by outdoor temperature and flow (outlet) temperature, at the compressor's
maximum and minimum speed. Rating point (§ 8): 7 °C outside, 30/35 °C water: 8.8–22.0 kW, COP 3.81–5.24.
No document gives the speeds in Hz. ≈ **The MIN column is the 30 Hz point, not 40** (matching the reported input
and the utility's monthly figures; tracker § Can the datasheet efficiency be reached at a 40 Hz floor?).

| Outside °C | −25 | −20 | −15 | −10 | −7 | −5 | 0 | 2 | 5 | 7 | 10 | 15 | 21 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 35 °C max: kW | 8.2 | 10.3 | 12.3 | 14.5 | 15.8 | 16.7 | 18.9 | 19.6 | 21.0 | 22.0 | 22.8 | 23.5 | 24.2 |
| 35 °C max: COP | 1.69 | 2.09 | 2.44 | 2.83 | 3.07 | 3.23 | 3.62 | 3.74 | 4.00 | 4.16 | 4.29 | 4.63 | 5.02 |
| 35 °C min: kW | 4.1 | 4.8 | 5.4 | 6.2 | 6.7 | 6.9 | 7.6 | 7.9 | 8.4 | 8.8 | 9.1 | 9.4 | 9.7 |
| 35 °C min: COP | 2.69 | 3.08 | 3.45 | 3.83 | 4.11 | 4.26 | 4.65 | 4.79 | 5.11 | 5.30 | 5.46 | 5.90 | 6.40 |
| 45 °C max: kW | 7.8 | 10.0 | 11.8 | 14.0 | 15.3 | 16.1 | 18.3 | 18.9 | 20.3 | 21.2 | 22.0 | 22.7 | 23.3 |
| 45 °C max: COP | 1.42 | 1.78 | 2.08 | 2.41 | 2.62 | 2.75 | 3.09 | 3.19 | 3.41 | 3.55 | 3.66 | 3.95 | 4.29 |
| 45 °C min: kW | 4.0 | 4.6 | 5.3 | 5.9 | 6.4 | 6.7 | 7.4 | 7.6 | 8.2 | 8.5 | 8.8 | 9.1 | 9.3 |
| 45 °C min: COP | 2.28 | 2.61 | 2.92 | 3.24 | 3.48 | 3.60 | 3.93 | 4.06 | 4.33 | 4.49 | 4.62 | 4.99 | 5.42 |
| 55 °C max: kW | 7.3 | 9.1 | 10.8 | 12.8 | 13.9 | 14.7 | 16.7 | 17.2 | 18.5 | 19.4 | 20.1 | 20.7 | 21.3 |
| 55 °C max: COP | 1.20 | 1.48 | 1.73 | 2.01 | 2.18 | 2.29 | 2.57 | 2.65 | 2.84 | 2.95 | 3.04 | 3.28 | 3.56 |
| 55 °C min: kW | 3.6 | 4.2 | 4.8 | 5.4 | 5.9 | 6.1 | 6.7 | 6.9 | 7.4 | 7.7 | 8.0 | 8.3 | 8.5 |
| 55 °C min: COP | 1.90 | 2.17 | 2.43 | 2.69 | 2.89 | 3.00 | 3.27 | 3.37 | 3.60 | 3.73 | 3.85 | 4.15 | 4.51 |

The manual also has rows for 60, 65, 70 and 75 °C flow (the higher ones start only from −20, −15 and −7 °C
outside) and the columns −12 and 12 °C left out here.

How to read it against the dashboard:
- These are steady-state ratings with the compressor running, at the rated water flow (3.78 m³/h, § 8).
- ≈ The MIN rows are taken as the 30 Hz point (inferred; no document states a speed); this pump's floor was 40 Hz (35 Hz since 2026-12-05). At −4 to 0 °C it settled at 40 Hz and delivered
  4.8–6.8 kW (rising as the expansion valve closes), against about 9.5 kW the table implies at 40 Hz (§ below); at 35 Hz it delivers 5.7–6.3 kW for 2.46–2.55 kW.
- The dashboard's COP spikes (up to ~67) occurred with the compressor **stopped**: before the 2.2.0
  update (12-14) the pump still reported heat output from the water's flow/return difference, divided by
  ~117 W standby power; since then it reports 0 kW once the compressor stops. Ignore COP while the
  compressor frequency is 0.

**Measured against the table** (cross-checked 2026-12-04 without an external meter; the in/out compensation of 11:45 lowers the heat
figure by about 1.3 kW at the same flow, so figures before and after it are not comparable):
- **Power about right** (≈). The utility's monthly figures (November total 1899 kWh, the pump's own meter 804 kWh, non-heating
  months 890–930 kWh) leave about 1000 kWh for heating; the pump's power figure cannot be 55 % high.
- **Heat unverified** (?). Its flow is the circulation pump's own estimate (§ Flow, power and heat readings below). The radiators cannot check it (how far the upper floor's valves open is unknown); the compressor's
  displacement gives 4 to 18 % more than the board, on an assumed volumetric efficiency (findings 12-28 04:08, detail: tracker item 5); over 39 pinned runs 12-04 to 12-07 (34.4 Hz) it meets the board's heat at an efficiency of about 0.74 (findings 12-28 16:23). A PW060 owner on
  haustechnikdialog.de (thread 282851, 2025-02-13) reports the flow reading badly wrong against two external heat meters, and the same user in thread 273570 the unit's figure
  twice too high, COP never reaching 3; a factor of two does not fit this unit's refrigerant side. The in/out compensation (C10, −0.6 K) is as open as the flow: the split is
  0.32 K in a long steady stop, unmeasured with the compressor on, and 0.1 K is about 3 % of the heat (findings 12-28, the entry on the owner's doubt about the flow).
- **Capacity read 25–30 % below the table at 40 and 70 Hz (12-03 to 12-05), with power at the table:** 6.5 kW at 40 Hz against ≈ 9.5 kW, 10.5 kW at 70 Hz
  against ≈ 15 kW (0 °C / 45 °C row). ? Cause not established: the heat figure, the high side (overcharge, condenser), the compressor, the model or the table itself; a starved circuit (low charge, blocked filter or valve) does not fit the floor's readings (superheat 2 K with the valve at its lower limit, findings 12-28 04:30); the air side is not the limiter (evaporator approach, ambient − low-pressure saturation, 4.0 K at 40 Hz and 8.6 K at 70 Hz, 12-03 to 12-05; a 12 % faster fan, D06 70 → 80, changed neither). If a firm answer is wanted: a technician's gauge check (subcooling
  and superheat at the floor and boost speeds, the high-side pressure) with a heat meter that has its own paired temperature sensors on the same visit (findings 12-28 16:23), tracker item 15. Defrost is ruled out (the 9 defrosts of 12-02 to 12-04, 6 of them read as of 12-04 morning: about 2 min each, discharge never above 73 °C; entry rule in § Settings, Live-value notes).
  The factory calibration offsets (water flow, in/out difference, phase currents, voltage, power) are all 0 except the in/out difference,
  −0.6 K since 2026-12-04 11:45, and the B- and C-phase current compensations, 0.3 and 8.2 A since the 2.2.0 update (12-14); the power coefficient is 75.
- That flow is normal for this output: the circulation pump holds a 5 K difference in Auto (§ Factory parameters), so the rated
  3.78 m³/h applies only at 22 kW.
- The technical manual's sizing example quotes 13.7 kW at −15 °C / 35 °C for the PW060. This table says
  12.3 kW. The two disagree; the table is the more detailed source.

**Steady running against the table at our temperatures**

`hydro` medians, steady rows only; table read linearly between 45 and 55 °C (findings 12-28 05:26).

| Steady rows | Outside / water °C | Ours kW, kW in, COP | Table MIN kW, kW in, COP | COP | Share of table MAX | % Carnot, ours / table |
|---|---|---|---|---|---|---|
| 12-27 pinned | 0 / 48 | 6.6, 2.49, 2.65 | 7.2, 1.92, 3.74 | −29 % | 37 % | 46 / 65 |
| 12-25 descent | 6 / 46 | 7.1, 2.38, 2.99 | 8.3, 1.90, 4.34 | −31 % | 35 % | 45 / 65 |
| 12-07 night pinned | −4 / 49 | 5.5, 2.52, 2.19 | 6.6, 1.93, 3.42 | −36 % | 34 % | 41 / 64 |

The table puts its best COP at minimum speed. It is no yardstick: 64 to 65 % of Carnot is above every system on heatpumpmonitor.org running steadily (best 55.6 %).

| Averages while running (`window`; findings 12-28 05:33) | Heat kW, share of table MAX | Power kW, share of table MAX |
|---|---|---|
| 12-27 00:00 to 11:23 | 6.6 of 17.8, 37 % | 2.83 of 6.1, 46 % |
| 12-25 | 7.0 of 20.6, 34 % | 2.61 of 6.0, 43 % |
| Table MIN row, 0 / 48 °C | 40 % | 32 % |

**Against other R290 systems**

heatpumpmonitor.org, systems with external class 2 heat meters, radiators and no underfloor heating, matched on lift and outside temperature
(`tools/hpm_compare.py`; findings 12-28 03:08, 03:11, 16:23, 16:28). "Like systems" also have no buffer, volumiser or fan coils.
**Reading: about 5 to 20 % below like systems (12-28 alone: 13 to 19 %, findings 12-29), larger on the mild days than on the cold one; the size is not fixed, the direction holds.** Over the four days and every variant of outside temperature, cable and matching it is 0 to 21 % (findings 12-29 16:37, 16:55). Against all matched systems (probe as outside, cable in) 14 to 18 % (findings 03:11).

COP against like systems, heat after stops included:

| Outside taken from | 12-27 04:00 | 12-27 00:00 | 12-25 | 12-26 08:00–20:00 |
|---|---|---|---|---|
| our probe | −12 % | −10 % | −14 % | −17 % |
| our probe, base-plate cable taken out | −7 % | −6 % | −14 % | −17 % |
| our probe, fan on and run at least 10 min old | −11 % | −9 % | −10 % | −14 % |
| the same, cable taken out | −6 % | −5 % | −10 % | −14 % |
| weather service | −5 % | −7 % | −9 % | −14 % |
| weather service, cable taken out | 0 % | −3 % | −9 % | −14 % |

- 3 to 14 systems a cell; the "0 %" cell is 3 systems on a clear calm night, and the two 12-27 columns overlap (one morning). How the other systems measure the
  outside, and whether they meter such a cable, is unchecked. 12-25 and 12-26, without the cable, read −9 to −17 % in every variant.
- **Spread within one model:** the three or four 10 kW Vaillant Arotherm systems matched to each window differ by 12, 13, 24 and 27 % among themselves (2.47–2.76,
  2.48–2.81, 3.07–3.81, 3.01–3.82). Ours (2.25, 2.35, 2.76, 2.77) is 5 to 10 % under the lowest of them, so a gap of this size is not by itself a sign of a fault.
- One 10 kW Midea M Thermal with external meters (id 444) reads level with ours (matched with the outside means of the first, uncorrected table, findings 03:08);
  it has a low loss header and no emitter recorded, so it is not like for like.
- A UK field trial (484 units, all refrigerants) reads a median of 2.44 [2.20, 2.70] on the coldest day, mean −0.4 °C (findings 03:11).
- The data holds no compressor frequency (findings 04:46).
- **What the gap says about this unit: nothing firm.** Our flow is the circulation pump's own estimate, and pump makers state about ± 10 to 20 % for such a figure,
  as large as the gap itself (§ Flow, power and heat readings). Also open, in no proven order: unequal comparison, the high side (overcharge, condenser), the
  compressor, the model itself (findings 12-28 16:23, 12-29 16:27). Starts are not the main cause (findings 12-28 04:43).

**Flow, power and heat readings: what each is made of** (`instruments`, findings 12-29 16:27)

| Reading | What it is | How good |
|---|---|---|
| Water flow (0x0030) | ✔ 0.0567 × the pump's "actual" signal (0x002A), to 0.05 % over 5 min means at the 80 % setting, 0.0563 to 0.0570 from 0.94 to 2.1 m³/h; no flow meter in the manuals or the wiring list, only a flow switch | the pump's estimate: Grundfos states ± 0.2 m³/h above 1 m³/h, Wilo ± 20 %; our pump's make and tolerance ?; direction of the error ? |
| Electric power (0x0035) | ≈ not volts × amps × a constant: the ratio rises with load, 0.84 at 34 Hz to 0.96 above 60 Hz, unchanged by firmware 2.2.0 | the utility's monthly figures put it about right |
| Outlet − inlet | two sensors, minus the in/out compensation (C10) of 0.6 K | compressor off the raw split is 0.32 K at steady water and rises with the cooling rate to 0.62 K; with it on ? |
| Heat | flow × (outlet − inlet − 0.6) × 1.163 | good for comparing this unit with itself at one pump setting; against other systems not better than about ± 15 % |
| Circulation pump's draw | 22 to 23 W for the whole unit with the compressor off (0 W with the pump off) | the meter works at a power factor of 0.03 there; if the pump draws 40 W more than shown, about 1 kWh a day is missing and our COP would be lower |

- Two other makers' R290 units have a setting that must match the pump for the flow to read right (P146, 62 or 66 or 75 by pump model). Ours shows only a flow
  compensation (C09, 0.0 m³/h). The power linear compensation coefficient (C08, 75) is not known to be the same thing.
- ? One-off, on assumed condensing at 47 °C and 120 W of auxiliaries: the compressor at the board's heat (12-27) reads 0.77 volumetric and 0.50 isentropic against 0.96 and
  0.71 at the maker's rating point; with 9 % more heat 0.87 and 0.57, at 53 °C condensing 0.55 and 0.63. Either the heat reads low or the compressor or high side is poor; it cannot tell which.

**Against the factory settings**

(findings 12-28 05:59). Of ideal is from `window`, compressor on. The first window is after the in/out compensation (C10) change of 12-04 11:45, with the minimum speed,
valve limit, opening and period still at factory and the curve already on.

| Window | COP as read | Outlet °C | Ideal | Of ideal |
|---|---|---|---|---|
| 12-04 12:00 to 12-05 08:39 | 1.81 | 47.0 | 4.70 | 0.396 |
| 12-16 23:35 to 12-18 21:30 | 2.43 | 43.6 | 5.49 | 0.455 |
| 12-25 to 12-28 05:55 | 2.58 | 43.3 | 5.60 | 0.473 |

Electricity per degree-day (`degreeday`; outside from `weather.home`):

| Days | Outdoor °C | Room °C | kWh a day | kWh per degree-day |
|---|---|---|---|---|
| 12-02, 12-03 (factory) | −2.1, −2.9 | 23.6, 23.4 | 66, 68 | 2.56, 2.58 |
| 12-05 to 12-08 (partly changed) | 0.5 to 1.2 | 23.7 to 23.9 | 53 to 60 | 2.25 to 2.62 |
| 12-12, 12-13, 12-27 | 1.2, 2.3, 2.0 | 24.1 | 37, 40, 35 | 1.60, 1.81, 1.56 |

Of ideal is up 15 to 19 % and electricity per kWh heat down about a fifth, on the same flow setting and in/out compensation (C10), so a wrong scale of the heat
figure does not make the gain. Electricity per degree-day alone is **not** a second proof:
from 12-05/06 to 12-27 it fell 33 to 38 % (our probe / weather service), but the house also took about 15 % less heat per degree (radiators by water and room
temperature, and the board, agree; why is unchecked). What is left, about 20 % less electricity per unit of radiator output, uses no heat figure and matches the
board's own 20 %; it assumes the thermostatic valves stood the same (findings 12-29 16:55).

## Sensors

Technical manual § 6.2.12 (p. 53); resistance tables appendix D (p. 148).

| Sensor | Measures | Where | Type |
|---|---|---|---|
| T1 | Evaporator ("heating") coil | Evaporator pipe | 5 kΩ |
| T2 | Water tank | Shipped loose, 10 m cable, fitted in the tank | 5 kΩ |
| T3 | Water inlet (return) | Inlet pipe | 5 kΩ |
| T4 | Discharge gas | Compressor outlet | **50 kΩ**; ≈ reads 10–20 K below a real discharge (at or under the isentropic temperature, findings 12-08 14:45), with `~17–28 %` ambient-coupled steady loss plus a `~20 min` cold-sump soak lag (`12-18 15:42`) |
| T5 | Return (suction) gas | Compressor inlet | 5 kΩ |
| T6 | "Cooling coil" = condenser pipe | Condenser pipe | 5 kΩ |
| T7 | Ambient | Side of the fin coil | 5 kΩ |
| T8 | Water outlet (flow) | Outlet pipe | 5 kΩ |

Low pressure (DP 101[16]) is gauge bar in whole bars; DP 101[17] is its R290 saturation temperature (integer °C), the evaporating temperature (✔ against CoolProp, findings 12-08 14:45). No high-pressure reading exists.

Resistance at 25 °C: 5 kΩ types read 5.000 kΩ, 50 kΩ types 50 kΩ. A 5 kΩ type reads 14.23 kΩ at 0 °C
and 2.03 kΩ at 50 °C (appendix D).

## Wiring facts

Technical manual § 6.2 (p. 44–53).

- **Wired controller (display) link**: RS485 Modbus RTU, 9600 8N1, over the **captive grey controller cable** (12 V + the A/B pair); the display is the Modbus master, the CC1010B board is the slave (protocol doc). The display also hosts the Tuya Wi-Fi module (see § The unit), so the board→cloud path is board → RS485/Modbus → display → Wi-Fi. The display also carries two spare, currently **unused** screw terminals **labelled A / B** (orange push-in: one on the back PCB, one on the bottom edge) and an **SD-card slot** on the bottom edge (photos `heatpump_display_*_2026-12-09.jpg`). ✔ The spare A/B terminals carry nothing (no edge in 10 min, 2026-12-10). The live bus is on the display's CN1 (red 12 V, white GND, yellow and blue A/B), where a receive-only tap decodes the display's polls: three blocks every 2.4 s, 0x0000 × 63, 0x003F × 310, 0x7FF0 × 10 (sniffer handoff § 2026-12-10 11:42, 12:10).

- **Smart Grid** (S1 = Yes; terminals SG, EVU, GND on the main board; module bought locally):

  | SG | EVU | State | What the pump does |
  |---|---|---|---|
  | on | on | Boost (cheap or PV power) | DHW first, tank target 70 °C; tank heater on below 69 °C |
  | off | on | Free power (PV) | DHW first; tank heater on below P03 − P02, off at P03 + 2 |
  | on | off | Normal | Normal |
  | off | off | Blocked (peak) | No DHW, no tank heater, no disinfection; heating/cooling stops after S2 minutes |

  EVU must stay unconnected unless a tank electric heater is installed.
- **Room thermostat**: linkage terminals 5–6 are bridged at the factory (unit always enabled). A thermostat
  contact goes there instead.
- **The chassis heater cannot be switched from outside the board** (checked 12-16 08:45): the Tuya DP map carries no heater DP (grep of `docs/heatpump_dp_map.md`), the Modbus map's 0x0005 bit 0 "Chassis electric heating" is a read-only output flag and no RW register sets the heater or its threshold (the RW list: mode, valve openings, overheat coefficients, the electric heating delay 0x0158 of the backup heater). A relay or timer in series with the cable is the only switch (decided 12-27: no relay; a cyclic timer is the owner's open question, tracker item 27). The other heater outputs are no way round it: all are read-only on the bus, the crankcase output (⑲) belongs to the compressor, and terminal 2 follows its own logic (next line).
- ✔ **The backup-heater output (terminal 2) switches on in every defrost**, 12 to 26 s after it starts and until it ends, about 3 min: 5 of 5 defrosts 12-17 to 12-27 and at no other time (bus 0x0005 bit 5, findings 2026-12-27 14:43; all at ambient under P26 4 °C; with a lower P26 unchecked). The tank heater and three-way valve flags stayed off in all five, although the manual (§ 6.2.6) has the valve on in a defrost.
- **Chassis (base-plate) heater output**: main-board spade terminal ⑳ (technical manual § 10.3.2, p. 100–101: the relay-output row on the board's right edge, ⑭ circulating pump … ⑲ crankcase heater, ⑳ chassis heater, ㉑–㉖ reserved; N from the common output ㉟ or the user block's 4). It is not on the user terminal block 1–6 (1 = tank heater L, 2 = pipe-line (backup) heater L, 3 = three-way valve L, 4 = N, 5–6 linkage switch). The owner's heating cable (item 27) is fed from it; a relay to switch the cable from Home Assistant goes in series with the live lead between ⑳ and the cable, never on terminal 2, which follows the backup-heater logic (P26 / P27) and every defrost; terminal 2 can serve as the trigger of a timer relay.
- **Cascade**: up to 8 units, addressed with main-board DIP switches SW1-2/3/4.
- **Supply**: ±10 % of rated voltage. For three-phase, each phase to neutral should be within ±7 %
  (troubleshooting p. 104). Wrong phase order gives **Er 01**: swap any two phases with the power off.
- **Antifreeze**: the pump's own frost protection needs power. With a DHW tank only propylene glycol is
  allowed (30 % freezes at −13 °C). Never automotive glycol, never galvanised pipe (§ 4.10, p. 28–29).
- Before the heating season, power the unit for at least 12 h (crankcase heating; § 8, p. 62).

## Operating parameters (status screen) and Tuya DP 140

Technical manual § 9.5.6 (p. 80) lists 32 status values; the German manual stops at 23 and numbers them
differently. Values 25–32 appear in the same order in Tuya DP 140 positions 0–7:

| Status no. | Value | DP 140 |
|---|---|---|
| 15 / 16 | Compressor target / actual frequency | — (DP 101[13] is a frequency) |
| 21 / 22 | EVU / SG signal | [8] / [9] |
| 24 | DC bus voltage | DP 101[12] |
| 25 | Heating (cooling) capacity | [0] ×0.1 kW |
| 26 | Water flow | [1] ×0.01 m³/h |
| 27 | **Current of the whole machine** | **[2] ×0.1 A per phase**: confirmed by the power check in § The unit. HA: `sensor.heat_pump_machine_current` |
| 28 | Voltage | [3] V (phase to neutral) |
| 29 | Power | [4] W |
| 30 | COP | [5] ×0.1 |
| 31 / 32 | Pump target / actual speed | [6] % / [7] ×0.1 % |

Forced defrost: on the unit-status screen, hold the unit number about 8 s (technical manual p. 77).

## Faults

`config/custom_components/pw_heatpump/faults.py` holds the texts the dashboard shows, from the technical manual.
The pump's fault bitmap (DP 15) has bits for Er03, Er73, Er05 … Er70 and Er01 (order in `faults.py`).
Codes beyond the German manual:

| Code | Meaning | Source |
|---|---|---|
| **Er 01** | Wrong phase order on the 400 V supply. Swap two phases with the power off. Cannot occur on 230 V units. In the fault bitmap. (The LWP manual calls it "power supply phase loss"; the technical manual lists phase loss as Er 20-258.) | p. 96, 104 |
| Er 35 | Compressor over-current. Check supply voltage; compare the controller's compressor current with a clamp-meter reading. | p. 122 |
| Er 46 | DC fan motor failure. Check phase order, then the capacitor. | p. 123 |
| Er 72 | Fan drive board communication error | LWP p. 56 only |
| **Er 73** | Expansion board communication error. In the fault bitmap. | LWP p. 56 only |
| Er 74 / Er 75 | Refrigerant (leak) sensor failure / refrigerant leak protection (at 15 % LFL: compressor and heaters off, fan at lowest speed). Only on units with a leak sensor. | LWP p. 2, 56 only |

Troubleshooting, condensed (technical manual § 10.3, p. 96–129):

| Code | First checks |
|---|---|
| Er 03 water flow | Valves open; bleed air; clean filter; inlet/outlet pipes not swapped; flow − return 4–7 °C. An extra pump goes on the unit's *inlet*. |
| Er 05 / Er 70 high pressure | Too little water flow, scaled plate exchanger, dirty fins, fan stopped, overcharge, inlet sensor fallen off. |
| Er 06 / Er 69 low pressure | Dirty or iced evaporator fins, refrigerant leak, too little flow, very cold return water. |
| Er 09 communication | Controller cable. The main board feeds the controller 12 V DC: present → replace the controller, absent → main board. |
| Er 10 | Cable between main board and inverter board. |
| Er 12 discharge too hot | Refrigerant leak or blockage; T4 sensor (50 kΩ at 25 °C). |
| Er 14–29, 42, 62, 63 sensor faults | Plug, cable, then resistance against appendix D. |
| Er 23 / Er 32 / Er 33 outlet too cold/hot | Low flow or pump not running; air; outlet sensor. |
| Er 26 / Er 34 inverter hot | Fan stopped, blocked heat sink or air path. |
| Er 64 / Er 66 fan | Fan plug, then the fan. |
| Er 20 sub-codes | Table § 10.3.4 (p. 124–128): IPM, bus voltage, phase loss, current transformer, etc. |

Symptom table without a code (heat pump does not run, low heating capacity, compressor noisy, no heating
while compressor runs): technical manual § 10.3.5, p. 128–129.

## B-series manual

`heatpump_manual_EN_operating_B-series.pdf` is for the PW030–PW100-DKZLRS-**B**, an **R32** series
(PW060-B: R32 2.7 kg, −30–43 °C). Same controller family: same menus, codes, Er list, Smart Grid logic and
heating-curve formula. Different products, though, and its values differ: P03 28–55, P05 15–55, P21
default 55, F02 default 2, F03 default 30, extra P30/P31, no Er 62–70. **Do not use its values for this pump.**
Its disinfection text contradicts itself between p. 34 and p. 52. No password in it.

## Rebadged (LWP) manual

`heatpump_manual_EN_rebadge_LWP.pdf`. Same controller (its LWP 72/88/96 match PW055/060/070 in current and
capacity). Useful beyond the access codes and the parameter list above:

- **Compressor preheating** (H15 = 1, § 4.7, p. 52–53). After more than H16 hours (default 4) without
  power, the compressor stays locked and its icon flashes while the crankcase warms:
  above 10 °C ambient 30 min (H17), 10 to 0 °C 90 min (H18), 0 to −10 °C 120 min (H19), −10 to −20 °C 180 min
  (H20), below −20 °C 240 min (H21). Holding the controller key for 8 s skips it. A pump that does not start
  after a power cut may simply be preheating. That this firmware has the H parameters is not confirmed.
- **Status values 33–39** (p. 39): 33 emergency switch, 34 linkage switch (terminals 5–6), 35 water flow switch,
  36 low-pressure switch, 37 high-pressure switch, 38/39 heat pump and gas running costs.
- **Cascade** (p. 23): unit 1 is master and does heating and DHW (the 3-way valve is on its circuit); units 2–8 heat only.
- **Auxiliary heat source logic** (H01–H14, p. 49–51): rules for an external boiler, by fixed price,
  peak/valley tariff or ambient temperature. Only relevant if one is wired; its text and table number the
  modes differently.
- **R290 safety** (p. 2, 5): microbubble air vent on the outlet; after a leak, ventilate, and pressure-test 24 h
  after repair.

Where it contradicts the technical manual, the technical manual applies:
- **Smart Grid**: the LWP table gives the SG/EVU signals the opposite meaning (EVU on = blocked).
  Wire to the technical manual's table above.
- P25 reversed, P26 default −15, F04 default 3 ("control water flow"), F06 100 %, F08 70 %, S2 a DHW raise,
  control address R41 1–128 (technical manual: P29 1–255).

## Display factory menu (groups A–D; photos `heatpump_display_factory_[A-D]*_2026-12-04.jpg`)

The unit's own display has a Factory parameters menu with groups A, B, C, D, F, R; it reads the controller
directly, so it is the authority when the cloud copy is in doubt. All six groups photographed 2026-12-04 (R17–R24 and F01–F03 pages missing); **every photographed value that has an app counterpart equals the app's / shadow's DP 119–124 copy** (scripted diff 2026-12-04 22:20; one photo-read ambiguity at A05/A06), so the cloud copy of the factory list is the controller's, DP 126 excepted (§ Open). The display's factory menu works with the unit running; its "data reset" button is never touched. The display shows values only, no names; alignment with the app list is by value sequence. Group A on 2026-12-04:

| Display | Value | App entry (by sequence) |
|---|---|---|
| A01 | 30 s (live 25 s since 12-05 16:40; live again from 18:55) | EEV adjustment period (? no app match checked) |
| A02–A09 | 7, 6, 6, 6, 5, 4, 4, 4 | ≈ heating target superheat 1–8 (app: 7, 6, 6, 5, 4, 4, 4, 4; A04/A05 differ by one position, photo read) |
| A10–A13 | 5, 4, 4, 4 | ✔ cooling target superheat 1–4 |
| A14–A21 | 350, 300, 300, 250, 200, 190, 120, 100 P | ✔ heating main valve initial opening 00–07 (full steps, as the app) |
| A22–A25 | 450, 350, 300, 300 P | ✔ cooling initial opening 00–03 |
| A26–A29 | 350, 300, 200, 150 P | ✔ hot-water initial opening 00–03 |
| A30–A37 | 100, 100, 90, 90, 90, 80, 60, 60 P | ✔ heating valve lower limit 00–07 |
| A38 | 90 °C | ? (app shows no 90 °C entry nearby; not the 95 °C assistant target) |
| A39–A48 | 450 P, 80 P, 2, 350 P, 5, 1, 1, 1, 1, 5 | ? sequence does not follow the app list; A43 = 5 and A48 = 5 are unlabeled |

The table is the first read. Live changes (§ Factory parameters has the app positions): A01 25 s, A05 / A06 7 K, A16 200, A17 200, A18 160, A32–A34 80 (all three bands), A42 350 (factory, since 12-27 16:09; 80 from 12-18 21:36), 0x0061 70.

Group B (photos `heatpump_display_factory_B*_2026-12-04.jpg`) is the assistant-valve block, DP 123[8] onward in the
app's order (B01 mode 0, B02 350 P manual steps, B03 23 °C solenoid ambient, B04–B07 6/1/6/1 coefficients, B08 20 s period), then: B09 95 °C (target exhaust), B10 60 °C (closing exhaust), B20 150 P (opening in cooling), B61 10 s (opening
delay), B62 1 (cooling assistant circuit, Disable), **B63 5 °C (exhaust gas temperature difference of closing, DP 124[1])**,
B76 0 (control mode, enthalpy superheat), B77–B83 −5, 5, 10, 15, 20, 30, 30 (target overheat corrections 1–7).
B63 is the one group value a cloud write moves: any write to DP 124 sets it to 16 and only the display sets it back to 5
(§ Factory parameters, row 124[0], [1], [2]). Unidentified in group B: B11–B19 (−2, 4, 3, 9, 12, 18, 24, 12 °C, 100 P),
B21–B44 (valve steps 200/160/100/30/0/150 P), B45–B60 (60/70 °C), B64–B75 (30 °C ×12); none is in the app list.

Group C (photos `heatpump_display_factory_C*_2026-12-04.jpg`) is the calibration and protection block: C01 1, C02 1,
C03 42.0 bar, C04 36.0 bar, C05 0.3 bar, C06 1.5 bar (pressure protection limits, DP 126), C07 1, **C08 75 (power linear
compensation coefficient, 124[19])**, C09 0.0 m³/h (flow compensation, 124[16]), **C10 −0.6 °C (in/out temperature
difference compensation, 124[17]: the value written from HA at 11:45 is in the controller)**, C11 0 V, C12–C14
0.0 A (A/B/C-phase current compensation; C13 0.3 A and C14 8.2 A since the 2.2.0 update, photos `heatpump_display_factory_C*_2026-12-14.jpg`), C15 0 W (power compensation).

Group D (photos `heatpump_display_factory_D*_2026-12-04.jpg`) is the **fan** group: D01, D02 = 1 (? the protocol's D01/D02 are "air temperature for AC fan speed switching, −10–50 °C", 0x00C5/0x00C6, which
does not fit a unitless 1; unresolved); **D03–D08 = 35, 55, 65, 70, 78, 85 ≈ heating fan speeds 1–6** (by elimination: the
protocol's speed registers 0x0085–0x008A "0–100, n×10" carry no D-code, and these six are the only speed-like values in the
group; D06 was raised to 80 at the display on 2026-12-04 22:36 for step F4 and the fan rose within two
minutes, which ties D06 to the running fan; judged 12-05 08:10 as no effect on the approach, and set back to 70 by the owner on 12-05) against the **breakpoints D11–D16 = 18, 10,
4, −5, −15, −25 °C, which the protocol says are evaporator-coil temperatures, not ambient** (0x009F–0x00A4 "heating fan
speed 1–6 corresponds to evaporator coil temperature"); how the controller picks or interpolates between entries is not
known (the coil at settled 40 Hz read −4.2 °C at ambient −1.7, 12-03 to 12-04, between the breakpoints 4 and −5, which fits the observed 729 rpm
maximum and the response to D06 pointing at entry 4); D09, D10 = 60 ✔
Silent maxima heating / cooling (124[3], [4]); D17, D18 = 20, 20 (the protocol's breakpoints 7 and 8, 0x00A5/0x00A6, odd values);
D19 30 s fan regulation cycle; D20 10 rpm per cycle; D21–D24 = 40, 60, 75, 85 and D25–D28 = 18, 5, −10, −20 °C hot-water
fan speeds 1–4 and breakpoints (used only with a DHW tank. The tank probe T2 read 20.8–22.6 °C on 12-10 13:00–14:56, about 11 K above the
ambient probe and following it (r 0.75), never a heated tank's temperature: consistent with the loose probe lying inside the unit's casing, location unchecked); D29–D32 = 80, 70, 60, 50 cooling maxima; D33 = 85, D34 = 60, D35 = 70
unnamed in the protocol (the guess that D34/D35 are the Silent / Smart heating maxima is withdrawn: group D is fan only, findings 12-07 22:55). **Nothing in group D is a
compressor frequency.** The protocol's D11–D18 (0x009F–0x00A6) are the breakpoints, in °C, and match the display's
numbering; no shift. The fan also
follows the compressor frequency through "Fan speed frequency compensation coefficient" 0x016D and its lower limit 0x016E,
which is why it runs 521 rpm at 40 Hz and 673 at 70 Hz at D06 = 70 (12-03 22:30 to 12-04 22:30 averages, n 894; never above about 730). At D06 = 80 it read 585 rpm at 40 Hz and 731 at 70 Hz and the evaporator approach did not move: 4.01 → 4.17 K at 40 Hz, 8.64 → 8.38 K at 70 Hz (n 894 / 333, 12-05 08:10), so the fan is not what limits capacity. After the revert to 70 it reads about 500 rpm at the 35 Hz floor (HA, 12-05 afternoon).

## Modbus protocol (CC1010B)

`heatpump_modbus_protocol_CC1010B_v1.0.pdf`: RS485, Modbus RTU, 9600 bps 8N1, slave address 1–8 by DIP switch 2–4,
functions 03 / 06 / 10, access interval over 200 ms, writes only to unit #1 and **each write rewrites the EEPROM** (the
document warns against frequent writes). A Domoticz plugin (github.com/Mike19700/domoticz-PowerWorld-heat-pump) runs this
map on an R290 unit over an RS485-to-LAN adapter at terminal CN485 (black GND, blue A, yellow B), polling 0x0000–0x016E.
The map names every parameter with its display code, which settles the groups:

| Display code | Register | Meaning (protocol wording) |
|---|---|---|
| R00–R11 | 0x011F–0x012A | Compressor operating frequency 1–12, 30–120 Hz (the app's "Frequency 1–12", 119[10]–120[1]) |
| **R12** | 0x012B | **Lower limit of constant-temperature operating**, 30–120 Hz (the app's "Frequency low limit in constant", 120[2]; 40 factory, 35 since 2026-12-05) |
| R13 | 0x012C | Upper limit of constant-temperature operating (120[3], = 80) |
| R14 | 0x0159 | Hot water mode compensation frequency (120[4]) |
| R16–R20 | 0x00C7–0x00CB | Exhaust gas setting TP 0–4 |
| R21–R24, R25–R28 | 0x0115–0x011C | "FM point" lower / upper limit 01–04, 0–125 Hz (the app's "Frequency setting lower limit 01–04", twice, 120[7–14], all 125) |
| R29–R32 | 0x0149–0x014C | Powerful add / Silent maximum, heating and cooling (120[15–18]) |
| — | 0x011E | **Manual frequency 15–120 Hz**, enabled by "Manual frequency switch" (control sign bit 2): a service mode that pins the compressor at a chosen speed |
| — | 0x0167, 0x0168 | Frequency variation coefficient of main / assistant EEV |
| — | 0x015A | Heat pump model selection (loads the per-model tables) |
| A01–A13, A14–A37 | 0x0047, 0x00EC–0x00F7, 0x0048–0x005F | EEV period, target superheats, initial openings, lower limits (valve steps stored as n × 2) |
| (display code not read; app "Minimum opening of main expansion valve in hot water mode") | 0x0061 | **Minimum opening of main expansion valve in hot water mode**, 25~75 (n × 2) = DP 123[3]. ✔ The label is narrower than the function: it floors the heating valve too (12-05, §What this changes) |
| B03, B09, B10, B11–B18, B41–B44, B45–B60, B61, B63, B64–B75, B77–B83 | 0x00D1, 0x00D2, 0x00D3, 0x00F8–0x00FF, 0x0091–0x0094, 0x00A7–0x00B6, 0x011D, **0x0100**, 0x0101–0x010C, 0x00B7–0x00BD | the assistant-EEV group; B63 "exhaust gas hysteresis to close" is a single register here |
| D09, D10, D19–D32 | 0x014D, 0x014E, 0x0095–0x009E, 0x008D–0x0090 | fan group (above) |
| P01, P02, P03–P05, P08, P11, P13–P21, P23, P24, P26 | 0x00E7, 0x00E8, 0x00BE–0x00C0, 0x00E9, 0x00C1–0x00C3, 0x00EA, 0x00EB, 0x00CC–0x00CF, 0x0145–0x0148 | user parameters |
| live values | Read off the bus 2026-12-10 11:44 against the recorder at the same instant (compressor off; sniffer handoff 11:42): ✔ 0x000E inlet ×0.1 (323 = 32.3 °C), ✔ 0x0012 outlet **×0.1, not the protocol's ×0.5** (328 = 32.8), ✔ 0x000F tank ×0.1 (protocol ×0.5), ✔ 0x0011 ambient ×0.5, ✔ 0x0015 suction ×0.5, ✔ 0x0016 coil ×0.5, ✔ 0x001A internal coil ×0.5, ✔ 0x001B discharge ×1, ✔ 0x001C main EEV in displayed steps (350), ✔ 0x0021 DC bus V, ✔ 0x0028 low-pressure saturation ×0.1 °C (134 = 13.4), ✔ 0x002A pump speed ×0.1 % (323 = 32.3), ✔ 0x002B low pressure **×0.01 bar gauge, not ×0.1** (601 = 6.01 bar g = 13.5 °C R290 saturation by CoolProp, against 13.4), ✔ 0x0030 flow ×0.01 m³/h (182), ✔ 0x0035 unit W (22); with the compressor running (13:13 on the bus against the recorder at 13:14): ✔ 0x001E / 0x0024 Hz (actual 37, target 38; Tuya 38), ✔ 0x0023 current ×1 A (9, Tuya 9), ✔ 0x0026 fan 1 rpm (612, Tuya 613; 0x0027 unchecked); 0x002E compressor W raw 2125 has no Tuya equivalent (scale unchecked). Tuya's low pressure is whole bar, floored (3.94 → 3 at 13:13; median −0.56 bar against the bus over 1401 rows, `pairs`), so the two are one reading; the 11:44 pair "5 against 6.01" is not read as a disagreement (findings 12-11 01:20), though flooring 6.01 gives 6, so that single instant's cause is unchecked | |

What this changes:

- **R12 is the floor's parameter** ✔: 40 Hz on the display (12-04 22:05); R12 = 35 by cloud write took the compressor to 34–35 Hz (12-04 22:45, 12-05 01:17) and has been live since 12-05 08:41. The compressor runs on the 5 Hz steps of R00–R11 (30, 35, 40 …); the 10:57 test with 38 on 12-04 was no negative, since 38 is not a step and 40 stayed the lowest permitted one. ≈ R12 is a clamp on a demanded speed, not a set point: after a boost the compressor can sit above it for minutes (17 min at 38–39 Hz on 12-05 08:41–08:58) before it drops to the clamp.
- **0x0061's label is narrower than its function** ✔ (change test, 12-05 15:42): "Minimum opening of main expansion valve in hot water mode" (25~75, n × 2; DP 123[3]) floors the heating valve too. With A33 (band 03 lower limit) at 70 the valve stopped at exactly 80 until 0x0061 went 80 → 70, then reached 70. A label in this protocol is a hint to a function, and a function is confirmed by a change test; the valve's floor is the strictest of the band limit and this register.
- **Group D holds no compressor frequency**; D21 = 40 is hot-water fan speed 1 and is withdrawn as a candidate.
- **The local RS485 path is built (2026-12-10), receive-only; its log is `heatpump_rs485_sniffer_handoff_2026-12-09.md`.** A LilyGO T-CAN485 (ESPHome; `docs/heatpump_rs485_sniffer.yaml`
  with `docs/heatpump_rs485_decode.h`) taps the display-to-board bus on CN1's captive cable, yellow / blue wires, GND on the white one; the display's spare A/B screw terminals
  carry no traffic. The board's power is CN1 red (12 V) / white (GND), the display's 12 V, permanently since 12-16 23:31 (findings 12-16 23:4x). It only listens (no `modbus` component, no `uart.write`; a second master on the single-master bus would raise Er 09) and never writes to the pump. /RE high does not mute the receiver:
  on the MAX13487E it hands RO to the AutoDirection state machine, which keeps it on. It decodes the display's poll of block 0x0000 (63 registers, about every 2.4 s)
  into Home Assistant entities: fast readings share a synchronized `10 s` frame gate and slow readings (pump speed, powers, currents, fan, DC bus and unmapped registers) share a `30 s` gate (`hp::frame_gate` + `hp::due_gate` in `heatpump_rs485_decode.h`, deployed 12-18), both forced open immediately on compressor start/stop or defrost transitions so `Hz` and `SH` never skew across stops. The published registers change about 5,600 times an hour in all (pump speed 1,269, the noisiest), so the floor bounds the recorder rows; the recorder stores a row only on change.
  Raw captures also confirm `0x0041 = 0x0031` (bit 0 = 1, bits `[5:4] = 0b11`) against `0x003F = 0x0051` and `0x015F = 2` (`DC pump mode`, `A41 = 2`).
- **Reaching it:** over the COMEX WireGuard mesh (peer `hp-rs485-sniffer` 10.88.0.10; the Odroid is peer `odroid-comex` 10.88.0.11 with AllowedIPs 10.88.0.10/32 only, `tools/wg-comex-setup.sh`; rule
  `.claude/rules/tuya-network-secrets.md`). Twenty-one `sensor.heat_pump_<name>_best` template sensors (one stream per reading, owner 12-11; macros `config/custom_templates/hp_best.jinja`, attribute `source` = bus | tuya) take the bus value while the board
  reports ≥ 10 replies a minute (25 is normal) and the Tuya value otherwise: the Tuya path stays the fallback data stream (proven by a board reboot, 12-10 13:26, and by the flash's bus outage 12-11, when the outlet switched to Tuya in the same second). The bus gives finer steps, not a more accurate sensor: the same sensors, suction
  gas 0.5 K, saturation 0.1 K; temperatures in 0.1 K read about 0.5 K above Tuya, which truncates. **Merged** (`tools/hp_analyse.py pairs`, |median Tuya − bus| ≤ one Tuya step and p90 ≤ two, 1401 rows 12-10 13:30 to 12-11 01:15): superheat, low-pressure saturation, water outlet / inlet / tank, ambient, suction gas, evaporator coil, condenser liquid (the bus's internal coil), discharge, low pressure, main / aux EEV, compressor Hz, water flow, DC bus, compressor current and machine current; fan 1, pump speed and electrical power since 12-11 02:22 (by the `same` verdict of `pairs`: the median of near-row differences within one Tuya step; on a ramp the p90 of every comparison carries the change between the two sampling instants, findings 12-11 02:33). **Not merged:** heatsink against 0x002D (median +2 K in every comparison: different readings). The Tuya history from 12-02 is merged into the twins (`tools/ha_merge_best_history.sql`, HA stopped, idempotent), so a twin reads Tuya integers before 12-10 13:25 (the bus did not exist); a threshold share across that instant changes resolution, so read the header's bus share. Every consumer reads `_best` (dashboard, notifications, derived templates, `hp_analyse.py`; `raw_<name>` reads the Tuya entity). The raw Tuya and bus entities of the merged readings still exist and feed the twins live, but since 12-11 08:29 the recorder excludes them (tracker item 24; the watcher and waiter read the twins). The 12-09 crashes on the power bank are most likely the supply (unchecked against the power bank itself), not bus data.
- **Output flags** (handoff 14:20, 14:35; binary sensors in Home Assistant since 12-10 14:31): 0x0003 bit 7 defrosting; 0x0004 bit 0 compressor, bit 5 fan, bit 6 four-way valve; 0x0005 bit 0 chassis (base-plate) heater, bit 5 heating electric heater, bit 6 three-way valve, bit 7 an electric heater (tank, per the 14:35 entry's "heating and tank electric heaters"; unchecked which bit); 0x0006 bit 1 crankcase heater (bit 0, the water pump, never set although the pump ran). In the 12-10 mild window the chassis heater bit never set and the crankcase bit set in 4 off-period replies.
- **Registers outside the manufacturer's map** (`tools/sniffer_scan.py`, 383 registers seen, 31 unmapped; table `logs/sniffer/scan_20261210_1228-1405.tsv`, handoff 14:20): ✔ 0x0030 flow ×0.01 m³/h, ✔ 0x0031 supply voltage V,
  ✔ 0x0035 unit power W; ✔ 0x0032 machine current ×0.1 A (equals Tuya DP 140[2], `pairs` 12-11 01:20; tracks power r 0.98); 0x002D (34–37) is a temperature-like value that is not the Tuya heatsink (`pairs`: median 2 K apart): unknown; 0x0036 (tracks heat output at about half, 1.4 × unit power) and 0x0037 (follows COP ×10 roughly): unknown; block 0x7FF0 (10 registers, not in the map): unknown.
  Any write path keeps the EEPROM warning and the factory-group rule in mind.

## Open

- ? DP 126 reads zeros in the cloud (except [0] and [1], the current compensations) while the display's C03–C06 show 42 / 36 / 0.3 / 1.5 bar: the cloud copy of
  DP 126 is not the controller's (another reason the display is the authority).
- ≈ **C14 C-phase current compensation 8.2 A since the 2.2.0 update (C13 0.3 A; both 0.0 A on 12-04)**, DP 126[1] = 8200 (mA): no effect on the readings. Power over
  3 × volts × amps is the same at every speed before and after the update (findings 12-29 16:27).
- **Bands not yet seen:** the initial openings of bands 00 and 05–07 have never been observed, and band 04 has not started at its 160 opening. (The 35 Hz trial is judged and the floor stays,
  findings 12-07 18:55; band 02 at 200 reached the level band 03 had and kept it, findings 12-17 00:0x, 12-31 08:59.)
- **The per-band redesign** (`heatpump_band_design_2026-12-08.md` § 7, owner's decisions): the band 04 initial opening (A18) at 160 awaits its first start at
  probe ≤ −5 (a forced DP 1 off / on is the sure way and the owner's decision; the index's function is ≈ until a start reads 160); the ambient − coil difference to defrost (P14) at 6 K is judged by `defrosts` per compressor hour over two
  nights (7 after; no verdict on those two nights is on record); band 03 (A17 → 160 first) waits for it; the band target superheats (A05 / A06) stand at 7 K since 12-08 16:46 (tracker item 19) and A06 6 K is a later single-night step if the defrost rate or the descent figures ask for it; the curve is P24 8 with P23 written by the hourly heating curve since 12-27 08:08.
- **No parameter exists** for the Smart-mode maximum frequency (not in the protocol map, the app list or the display groups; group D is fan only, the
  D35 guess is withdrawn; the compressor runs on twelve frequency points R00–R11 and the Smart boost takes point 9 or 10), nor for the stop side of the
  band (target + 2) or the boost → floor switch (checked 12-07 20:20). R21–R28 "FM point
  lower / upper limit 01–04" (all 125 Hz) and A45–A48 (1, 1, 1, 5) are unidentified.
- **The hourly rise at the floor**: whether it is an oil-return routine is unconfirmed; no document names it (findings 12-08 04:50).
- **Why an open valve starves the coil** (capacity −30 % at the target superheat): charge, restriction or sensor placement; needs gauges at the
  unit (tracker item 15).
- ? **A real suction superheat margin** (owner 12-08 15:39, findings 12-08 16:50): the Tuya superheat is a template of two whole-degree inputs, so a displayed
  1 K is compatible with 0 K real. The bus carries the same sensors in finer steps (saturation 0x0028 at 0.1 K, suction 0x0015 at 0.5 K) and
  `hydro` prints it since 12-10 13:16 (boost 5.9 K, descent 4.3 K at probe 8–11, findings 12-10 16:44). The floor margin: never below 1.4 K on
  34 bus-live floor spans at probe 0 to 3.5 (12-18), never below 1.2 K on 29 spans, 288.5 min, 12-28 to 12-31 (findings 12-31 08:59). Left: the same read (`eevfloor`) after the first night at −5 °C or colder (tracker item 22).
- ? **What is the SD-card slot on the display for?** (owner photos 2026-12-09). Not documented in any manual here. These controllers commonly use
  an SD/TF slot for a firmware update or a parameter/data export, but that is unconfirmed for this unit — settle from the display's own menu or the
  technical manual's controller section.
- **The four questions sent to Power World on 2026-12-04** (`powerworld_email_2026-12-04.md`: why R12 = 40, which outdoor band each valve
  entry covers, a per-mode maximum, whether flow/COP are calibrated) are unanswered, and the drafted follow-up was dropped on 12-08 (owner:
  they do not answer). Each is settled from the recorder, a controlled test or the unit instead (tracker items 1, 2, 15).
- **Link drops to the Odroid** (findings 12-07 15:40, 16:35): the ZeroTier path dropped three times on 12-07 (13:45–14:40, 15:20–15:27, about 16:02–16:30); Home Assistant and the recorder ran throughout (no gap), the Odroid had been up since its 05:00 scheduled reboot. Cause unknown. Watchers run on the Odroid, so a drop does not blind one (`.claude/rules/watchers-arming.md`).
- **Backup heater** (§ Settings, Live-value notes): whether its "target" is P05 or the curve target with P22
  on is unchecked. Its output comes on in every defrost (bus, 12-17 to 12-27); whether a heater is fitted at all, and whether it then draws power, is unchecked (the pump's meter would not see it): terminal 2 at the unit, an installer's look, settles the first.
- **P08 = 1**: which sensors it offsets (inlet, outlet, tank).
- The unidentified Tuya positions (§ Where settings sit in Tuya).
- **The gap to the table and to like systems** (§ Rated performance (PW060)): the utility figures put the power figure about right; the radiators cannot check the heat
  figure (findings 12-28), whose flow is the circulation pump's own estimate (findings 12-29 16:27). A technician's gauge check and a heat meter with its own paired temperature sensors on one visit would separate the causes (tracker item 15).
- ? **The offset behind the in/out compensation (C10) with the compressor on** (§ What is normal now): same visit.
- ? **Whether this unit has the low- and high-side needle service valves** of the technical manual's commissioning list (pdf p. 154); the label says hermetically sealed.
- ? **The thermostatic head model:** 7230 / 7260 by the owner's photo of one; the 7262 is drawn almost the same and is not excluded (findings 12-28 04:03).
- Whether the curve saves electricity: kWh per degree-day with P22 alternating on/off on mild days, the heating curve automation off (plan § Rollout 6). The
  metric's first valid day is 2026-12-05. Read it with the heat per degree-day: that moves too, so the electricity figure alone is no proof (findings 12-29 16:34).
- **Comfort:** the curve is P24 8 with P23 written by the hourly heating curve since 12-27 08:08, room target 24.0 °C, moving ± 0.4 K with the tariff. Hourly `room`
  binned by probe, OFF hours left out and the P23 in force named per row, decides the next step; a miss on one side only is corrected by turning the curve with its two points, the water at -5 °C and at +5 °C (P24 no longer turns it since 12-27: the rule re-derives P23 from it; above about 9 °C outside the curve's lowest water decides)
  (owner 12-10 05:47, findings 12-10 05:48). First three weekdays, 12-28 to 12-30: room 24.2 to 24.3 at 07:00, 23.6 to 23.9 at 22:00, lowest hourly mean 23.5 (findings 12-31 03:50); the
  full judgement is from 01-02 (`TODO.md`).
- **Probe swing of 12-31** (05:52 to 06:53: 6, 10, then 5 °C while the weather service held 7.1 to 7.2; the 06:41 start opened at 300, band 01): cause unchecked (findings 12-31 08:59).
