# Email to Power World technical support, drafted 2026-12-04

Sent by the owner 2026-12-04. The text below is the email text as sent. Two figures in it were already out of date or
loose: the pump setting (75 %, about 1.5 m³/h) was 80 % (1.82 m³/h) from 10:29 that day, and "restarts 3–4 K below target"
is target − P01 − 1 (3 K at P01 = 2, 6 K at P01 = 5, set 09:25). Unanswered; the drafted follow-up was dropped on 12-08 (owner: they do not answer), so nothing below is waiting on them. Question 4's flow half was answered from the record on 12-29: the figure is the circulation pump's own estimate (reference doc § Flow, power and heat readings).

To: technical@powerworld-e.com
Subject: PW060-DKZLRS-E (R290, 3-phase, board CC1010B): questions on the 40 Hz heating floor and the EEV limits

Attachments: heatpump_nameplate_2026-12-03.jpg; factory-parameter screenshots _2, _3, _8, _9, _10;
heatpump_findings_2026-12-04_cycling.md; heatpump_configuration_plan_2026-12-04.md.

---

Dear Power World technical team,

I own a PW060-DKZLRS-E (nameplate code PD60-CRL-DC-E, three-phase, R290, main board CC1010B; nameplate photo
attached). It heats a radiator system with no buffer tank in Bosnia and Herzegovina, in heating-only mode,
with the circulation pump in manual mode at 75 % (about 1.5 m³/h). I log every data point the unit reports
through the Tuya cloud at one-minute resolution and have analysed about three days of operation, so I can
describe its behaviour precisely. The two analysis documents are attached.

What I see in heating mode at −4 to 0 °C outdoor, heating target 45 °C (return water):

- Every run starts with a boost at 70 Hz until the return reaches the target, then the compressor drops to
  40 Hz and stays there; it never goes lower. It stops at target + 2 K and restarts 3–4 K below target.
- At 40 Hz the unit delivers about 6 kW, which is more than the house needs above about 0 °C outdoor, so in
  mild weather it cycles roughly twice an hour with runs of 10–25 minutes.
- At 40 Hz the main expansion valve closes slowly to 90 steps (displayed value) and stays there, while the
  unit's own sensors show a suction superheat of 1–3 K and a discharge temperature only about 6 K above the
  condensing temperature (discharge gas 57 °C, water outlet 49 °C). I have therefore not changed any factory
  parameter myself.

My questions:

1. The factory list shows "Frequency 1" = 30 Hz as the lowest step, but "Frequency low limit in constant" is
   40 Hz, and 40 Hz is the lowest frequency I ever see in heating. Is this parameter what sets the heating
   floor? For this compressor, is 30 or 35 Hz permitted in constant-temperature heating at −5 to +10 °C
   outdoor, and what else has to change with it (valve limits, oil return)?
2. "Heating main valve initial opening 00–07" (350, 300, 300, 250, 200, 190, 120, 100) and "Heating main valve
   automatic adjustment lower limit 00–07" (100, 100, 90, 90, 90, 80, 60, 60): which outdoor-temperature range
   does each band 00–07 cover? At about −2 °C the unit appears to use band 03 (initial 250, lower limit 90).
   Given the superheat readings above at 40 Hz, are 250 and 90 the intended values for that band?
3. Can the heating maximum frequency be set separately for Smart mode (currently 70 Hz) and Power mode
   (+15 Hz), or only through "Powerful heating frequency add"?
4. Is the water-flow figure the unit reports (status screen, about 1.5 m³/h at pump 75 %) a measured value or a
   calculated one? What does "Power linear compensation coefficient" = 75 scale, and is the reported heat
   output / COP calibrated for this model?

If you prefer, I can send the one-minute logs for any period as CSV.

Thank you for your help.

Kind regards,

---

## Follow-up (one message, drafted 2026-12-04 19:30, revised 2026-12-05 with the 35 Hz running state, the approach figures and the 0x0061 finding, and 2026-12-08 with the open-valve starvation; dropped 12-08, never sent)

Subject: Re: PW060-DKZLRS-E (R290, 3-phase, board CC1010B): capacity against the PD60-CRL-DC-E table, and the heating minimum frequency

Attachments: none needed.

Dear Power World technical team,

A follow-up to my message of 2026-12-04, with measurements that make the first question more specific and add one.

**Capacity against your table.** At −0.5 °C outdoor and 45–49 °C outlet, the unit delivers 6.3–6.8 kW at 40 Hz for
2.9 kW input, and 10–11 kW at 70 Hz for 5.2–5.5 kW input. Your PD60-CRL-DC-E table (MIN 7.4 kW / 1.87 kW at 0 °C and
45 °C; MAX 18.3 kW / 5.92 kW) implies about 9.5 kW at 40 Hz and 15 kW at 70 Hz for roughly the input I measure.
Three independent checks agree with the unit's figures: the utility meter (the unit's own 804 kWh in November
against a heating share of about 1,000 kWh in the household total), the radiator inventory (18.6 kW rated at
ΔT 50, emitting 6.8 kW at the logged 48 / 45 / 23.5 °C), and the unit's own flow and temperature readings. Is a
25–30 % capacity shortfall at rated input within your tolerance for this model, or does it indicate a charge or
circuit fault that should be checked under warranty (subcooling and superheat with gauges)?

**The heating minimum frequency.** The compressor is a Highly WHP32900VSKTQ9JK (75.2 cm³, 900–6600 rpm per Highly's
sheet), so 40 Hz is 2400 rpm and the compressor itself allows far less. From your CC1010B Modbus protocol (PW58329, V1.0)
I take R12 "Lower limit of constant-temperature operating" (register 0x012B, 40 Hz on my unit) to be what holds the
compressor at 40 Hz after the target is reached, with R00–R11 as the 5 Hz steps. A short test confirmed it: with R12 at
35 for eight minutes the compressor ran at 35 Hz (input 2.54 kW instead of 2.87), the main valve went to its band lower
limit of 90 steps within about three minutes (2 min 47 s) and the suction superheat fell from 3 K to 1 K, so I set R12 back to 40 for that test.
Why is R12 set to 40 Hz for this compressor rather than 30 or 35? Since 2026-12-05 08:41 I run it at 35 Hz: with band 03's
lower limit lowered from 90 to 80 and then 70 steps the valve holds a suction superheat of 1–2 K at 35 Hz (discharge minus
outlet 10–11 K, no fault, runs of 36–69 min at about −1 °C outdoor on 12-05; 22–34 min on 12-07 with the 200 opening), and the unit delivers 5.7–6.3 kW for 2.46–2.55 kW input.
(As of 12-07: band 03's lower limit is back at 80 while 0x0061 stays at 70, so the valve's floor is 80; pinned at 80 the median superheat
is 1–2 K, findings 12-07 18:00.)
Is 35 Hz acceptable in your application at −5 to +10 °C outdoor, and which band of "heating main valve automatic adjustment
lower limit 00–07" applies at about −2 °C? One finding I would like confirmed: lowering band 03's limit to 70 did not let the
valve below 80; it stopped there until I also lowered register 0x0061, "Minimum opening of main expansion valve in hot water
mode" (25–75, display value 80 to 70), after which it reached 70. The unit heats only, so is that label narrower than the
function, i.e. is 0x0061 a global minimum that floors the heating valve too, and is there any other floor I should know of?
Related: at 40 Hz the evaporating temperature (low-pressure saturation) sits 4.0 K below ambient and 8.6 K at 70 Hz (averages
12-03 to 12-05 at about −1.7 °C), with the fan at about 520 / 670 rpm (heating fan speed 4 = 70); raising that entry to 80 for a
night (fan +12 %) changed neither figure (4.2 and 8.4 K), and I have set it back to 70. Is that coil approach expected, and what fan speed should the heating table give at 0 °C?

**An open valve starves the evaporator.** On 12-08 at about −6 °C outdoor the compressor ran between 47 and 67 Hz, holding the return water at the target, with
the main valve open at 250–316 steps and the suction superheat at 3–4 K, the controller's own target for that band. To make the controller close the valve I raised
that band's target superheat from 4 to 7 K, and over 25 min the valve went from 316 to its 80-step limit. During the part at a constant 56–57 Hz and 4.55–4.59 kW input
(valve 251 → 176 steps) the heat rose from 5.5 to 7.4 kW, about 35 % more for the same power, with the superheat unchanged at 3–4 K. At the limit (valve 80, 43 Hz
by then) the discharge minus water outlet temperature had risen from 5 to 11 K, and the coil sensor, 4–5 K above the low-pressure saturation temperature with the valve
open, read 1–2 K above it. So the superheat loop cannot find this point by itself: opening the valve from 177 to 316 over the previous two hours had not lowered the
superheat either. At 51–54 Hz the valve at its limit gave 8 kW for 3.7–4.2 kW, against 6 kW for 4.1 kW with the valve at 184–193. A valve at 280 of 480 steps that
cannot feed a compressor at 55 Hz fits an undercharged or restricted circuit, the same signature as the 25–30 % capacity shortfall above. Could you have the
subcooling and charge checked (gauges on the suction and liquid lines at about 55 Hz, with the valve open and at its limit)?

[Drafting note, delete before sending: tracker item 15; findings 12-08 05:45 and 06:30; the 35 % is the 06:07 to 06:17 rows, valve 251 → 176 at constant 56–57 Hz.]

One more on the heating cycle. I measure the compressor stopping at return water = target + 2 K and restarting at target − P01 − 1 K,
with the boost at 70 Hz lasting until the return reaches the target. I find no parameter for the + 2 K stop side in the factory list or the
protocol. Is it fixed in firmware, and is there any way to widen the stop side (so that more of each run happens at the constant-temperature
frequency rather than in the 70 Hz phase)? Also, what are R21–R28 "FM point lower/upper limit 01–04" (all 125 Hz on my unit)?

Thank you,
