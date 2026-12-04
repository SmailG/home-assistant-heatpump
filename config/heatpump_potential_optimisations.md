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
constant" (40 Hz) is not what holds the floor (item 1). **No document of this pump states a permitted compressor range**,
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
refrigerant side does not show a sick machine: evaporating 6–8 K below ambient (lab units about 5), condensing
about 2 K above the outlet, suction superheat 2–5 K. Those explain 10–15 % against the rating, not the 25–30 % found (item 15).

Independent cross-checks (2026-12-04): utility monthly figures put the power figure about right; the radiator
inventory puts the delivered heat at 7.0–7.5 kW against 6.3–6.8 reported (item 5). The shortfall is real, item 15.

To match the datasheet at 0 or −5 °C the unit would need: the compressor at the table's MIN speed rather than
40 Hz; outlet held at 45 rather than the 47–49 reached at the end of a run; evaporating within about 5 K of
ambient (clean coil, fan above the 510 rpm it runs at the floor); rated water flow 3.78 m³/h; steady state with
no start transient and no valve transient. None of that is in the user menu.

## Can the datasheet efficiency be reached at a 40 Hz floor?

Steady state: nearly. A healthy unit held at 40 Hz in this installation should come within 12–15 % of the MIN row
(a little less if MIN is 30 Hz, since COP falls slightly with speed) (condensing 2–3 K higher because the outlet climbs to 47–49 °C by the end of a run;
evaporator approach 7 K against a lab coil's 5): COP about 3.3 at 0 °C, 3.1 at −5. The pump's own figures give 2.3
in the last ten minutes of a run. The reported input at 40 Hz (2.9 kW) fits MIN = 30 Hz scaled up, and does not fit
MIN = 40 Hz (1.87 kW rated). The owner's utility figures settle it (2026-12-04): November 2026 total 1899 kWh, the
pump's own meter 804 kWh, non-heating months with the car 890–930 kWh, so heating took about 1000 kWh of the
total; the pump's power figure is about right, if anything low, and cannot be 55 % high. **The table's MIN column is
the 30 Hz point.** At 40 Hz it implies about 9.5 kW heat at 0 °C against 6.3–6.8 reported: the gap is in the flow
reading or in the real capacity, no longer in the power.

Season average: no, by the controller's design, whatever the settings. (1) Above about −2 °C the house load (4–5 kW)
is below the floor's output (6–7 kW), so the pump cycles. (2) Every cycle starts with a 70 Hz boost to the target,
COP about 1.85, about 20 of a 65-minute run, regardless of load. (3) The 35-minute valve-closing phase runs at
about 85 % of the final efficiency. Weighted by minutes the cycle COP is about 0.85 × steady state: about 2.8 at
0 °C on a perfect machine, 2.6–2.7 with standby and defrost. A 30 Hz floor (about 4.5 kW) would run continuously
down to about +2 °C and remove most boosts, closing perhaps half the gap; the boost itself is the controller's start
logic and not ours to change.

## The list

| # | Item | Verdict | Evidence and reasoning | What would change it |
|---|---|---|---|---|
| 1 | **Compressor floor 30–35 Hz** instead of 40 (factory) | **wait** | Above 0 °C the house needs 4–5 kW and the floor gives 6, so the pump cycles; a lower floor cuts starts and raises COP in the weather that holds most of the season's hours. Not safe blind: at 40 Hz the main valve sits at its lower limit (90) and suction superheat is 2–5 K, touching 0; a lower speed without a valve change pushes toward wet suction, the failure that destroys a scroll quietly. The floor is most likely R12 "Lower limit of constant-temperature operating" (DP 120[2], display group R, = 40): the 10:57 test wrote 38, not a step of the 5 Hz table, so it could not move the compressor off 40 and proves nothing (reference doc § Modbus protocol). Group D is the fan group; D21 is withdrawn. The compressor itself runs from 900 rpm (15 rps); 30 Hz = 1800 rpm is well inside its range, so the limit is in Power World's application (oil return, the valve's lower limit, noise, or the superheat control at low mass flow). | Power World's answer (question 1 and the one follow-up, email file § Follow-up), or the Highly model number from the compressor label and its datasheet envelope. A valid owner-run test exists: R12 = 35 **on the display**, with the unit settled at 40 Hz, for 10–15 min, HA watched; revert to 40 if suction superheat reads ≤ 1 K for 3 min, discharge − outlet falls under 4 K, the main valve sits at its lower limit with superheat falling, or any fault; otherwise revert anyway and judge from the log. 35 before 30; 30 only after Power World or a gauge set on the suction line. The valve's lower limit for the band (90 steps) is the coupled risk. |
| 2 | **Main valve re-opening after the boost** (factory: band 03 initial opening 250, adjustment period A01 30 s) | **wait** | After the drop from 70 to 40 Hz the valve re-opens to ~236 and takes 35 min to close to 90. In that phase, at constant 2.9 kW input, reported heat rises 4.8 → 6.8 kW and discharge gas 51 → 60 °C: the compressor pumps a flooded evaporator until the valve is down. About 0.5 kWh heat per cycle, ~8 % of the run. A lower re-opening point or a shorter period brings the efficient phase forward. | Power World's answer to question 2. Not to try blind: a faster valve at 30 s hunts, and superheat at the floor is already near zero. |
| 3 | **Curve slope P24** | **wait** | Fitted so that −2 °C is unchanged (anchor 45.8 at −2.3); its test is the first mild day. Radiator law wants 38 at +5, the line gives 40: likely 1 step too steep on the mild side, costing ~2 K of water there. | First day at +3 to +8 °C: room drifts up → P24 7 and P23 +3 (keeps the anchor); drifts down → the opposite. Alternate P22 on/off on mild days to measure the saving itself. |
| 4 | **Comfort P23** | **wait** | Room 23.5–23.6 all day at the curve; the noon dip was the unit off for the factory menu. One step = ~0.5 K room. | 24 h at P01 = 3 (from 2026-12-04 13:10). Off target tomorrow afternoon → one step. |
| 5 | **Instrument the pump properly** | **done** (by proxy) | Power: the utility's monthly figures (above) put the pump's power figure about right. Heat: the radiator inventory (owner, 2026-12-04: type 22 H600 at 0.8 + 0.6 + 4 × 1.4 + 1.8 m, two 1800 × 500 towel rails; heads at 4.5–5 open in a 23.5 °C room, one rail at 3.7) emits 6.8 kW at the logged 48 / 45 / 23.5 °C (1,900 W/m and 950 W per rail at ΔT 50, exponent 1.3, factor 0.364 at ΔT 23); with pipe losses the house receives 7.0–7.5 kW against 6.3–6.8 reported. **The flow reading is at most 10 % low; the pump's COP figures are close to real.** An external heat meter would tighten this, not overturn it. | Nothing on the instruments. The open question moved to item 15. |
| 6 | **Fan speed** (factory tables D29–D32 80/70/60/50 by ambient band) | **wait** (tied to item 15) | Fan averages 530 rpm at 40 Hz and tops at 730 rpm in the whole log; the evaporator approach of 7–9.5 K points at airflow as the first suspect for the capacity shortfall (item 15). The protocol names the knobs: heating fan speeds 1–6 (0x0085–0x008A, 0–100 %, breakpoints D11–D16), and a fan-speed-to-compressor-frequency coefficient (0x016D) with its lower limit (0x016E), which is why the fan follows the compressor down. More fan raises evaporating temperature and capacity at the cost of fan power and noise; display-only. | Power World's answer on the fan tables, or a technician's air-side measurement. |
| 7 | **Pump speed F06** | **done** | Manual 80 % (10 % steps; 75 ran as 70), ~100 W at any speed, expected spread 2.9 K at the floor and ~4.7 K in the boost (scaled from the 75 % measurements, not yet measured at 80 %), inside the manual's 4–7 K for the boost. Auto ran 95–100 % in off periods and 40–50 % settled, worse on both counts. | Boost spread above 7 K on a cold day → 90 %. |
| 8 | **Restart band P01** | **done** | 3 since 13:10: restart at target − 4 (rule target − P01 − 1), off ~10 min, confirmed 13:56–14:07. | Room swing complaints → 2; too many starts → 4. |
| 9 | **In/out temperature compensation** | **done** | −0.6 K (DP 124[17] = −6, display C10), confirmed in a circulating off period (heat figure 0.6 → 0.0 kW against 1.2–1.7 before). Flow and power compensations stay 0: nothing to set them against until item 5. | An external meter (item 5). |
| 10 | **Defrost settings** | **leave** | 6 defrosts in 3 days, ~2 min each, discharge never above 73 °C, heating resumes normally. | A defrost longer than 5 min or discharge toward 95 °C in the log. |
| 11 | **Silent mode** | **leave** | Same noise as Smart (owner), lower boost (60 Hz) with no efficiency gain. Cloud schedule for it is off. | Nothing. |
| 12 | **Backup heater logic (P26 0, P27 30)** | **leave** | Needs 30 min of compressor running below target − P01 (technical manual, 5 conditions); stays off in normal cycling, fires only when the compressor cannot keep up (~−13 °C and colder). | Nothing; it is the backstop the capacity table says is needed on the design day. |
| 13 | **Design-day capacity** (−15 °C marginal even in Power mode) | **leave** (not a setting) | Capacity table 11.8 kW max at −15/45; house 0.214 kW/K × 38 K ≈ 8 kW plus the radiators' 51 °C need. Radiator area or envelope, not parameters. | Owner's decision on radiators or insulation. |
| 14 | **B63 (assistant valve closing difference)** | **done**, closed | Was 5; every cloud write to DP 124 sets it to 16; restored on the display. No public default exists; the assistant valve has not opened in heating since logging began. | Nothing. Never write factory groups from outside. |
| 15 | **Capacity 25–30 % below the table at both speeds** (6.5 kW at 40 Hz against ≈ 9.5; 10.5 kW at 70 Hz against ≈ 15; power at or slightly above the table) | **do** (technician) | Same shortfall at both speeds, with power right (utility figures) and heat nearly right (radiators). A swept-volume check pins it: 75.2 cm³ × 40 rps at the measured evaporating −7 °C (density ≈ 8.2 kg/m³, volumetric efficiency ≈ 0.87, Δh ≈ 340 kJ/kg) gives ≈ 7.3 kW, i.e. the compressor cannot deliver more at that suction density; 9.5 kW would need evaporating near −1 °C at 0 °C ambient. **The deficit is the evaporating temperature**: approach 7 K at 40 Hz and 9.5 K at 70 Hz, which is an evaporator UA of about 1 kW/K at both speeds, roughly half what a coil rated for 22 kW should give (estimate, assuming a design approach of 8–10 K at full load). Fan averages 530 rpm at the floor and never exceeds 730 in the log (fan tables D29–D32 = 80/70/60/50 by ambient band are the suspect, with frost, a dirty coil or refrigerant distribution the alternatives). Part is explainable: tables of this kind run 10–15 % above an EN 14511 test, and the 7 K evaporator approach, half-speed fan at the floor and 47–49 °C outlet cost another 10–15 %. A charge or restriction fault has the same signature and only gauges separate them. | Installer or Power World service: gauges at 40 and 70 Hz for subcooling, superheat and evaporating pressure, plus air-side in/out temperature across the coil, under warranty with these numbers. Ask Power World what fan speed the tables command at 0 °C and whether the coil approach of 7–9.5 K is expected. One follow-up to Power World covering this and the floor (drafted in the email file, § Follow-up; not yet sent). Until then no setting changes anything here. |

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

1. Which parameter sets the 40 Hz heating floor, and is 30 or 35 Hz permitted (item 1).
2. Outdoor bands of the valve tables, and whether 250 / 90 are right for band 03 (item 2).
3. Separate heating maxima per mode (minor).
4. Flow figure measured or calculated; power coefficient 75 (item 5).

If no answer comes: items 1 and 2 stay as they are; the dealer or installer is the next address; the Highly model
number from the compressor label gives item 1 an independent source.
