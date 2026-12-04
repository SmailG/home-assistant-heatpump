# Email to Power World technical support, drafted 2026-12-04

Sent by the owner 2026-12-04. The text below is the email text as sent. Two figures in it were already out of date or
loose: the pump setting (75 %, about 1.5 m³/h) was 80 % (1.82 m³/h) from 10:29 that day, and "restarts 3–4 K below target"
is target − P01 − 1 (3 K at P01 = 2, 6 K at P01 = 5, set 09:25). No reply yet; the owner doubts a full one.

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

Follow-up (not needed for the question): B63 was 5, a cloud write changed it to 16, and it was restored to 5 on the display at 12:44. Every cloud write to DP 124 sets it to 16 (reproduced 12:50); the cloud read 5 again at 12:58.
Second follow-up, drafted and not yet sent: the display's factory group D (photos in the repo) shows D21–D24 = 40/60/75/85 against
ambient bands D25–D28 = 18/5/−10/−20 °C and D29–D32 = 80/70/60/50, D34 = 60, D35 = 70; which table sets the heating
minimum frequency, and is D21 the 40 Hz floor we observe?
Third follow-up, drafted 2026-12-04 19:00, not yet sent: at −0.5 °C outdoor and 45–49 °C outlet the unit delivers 6.3–6.8 kW
at 40 Hz for 2.9 kW input and 10–11 kW at 70 Hz for 5.2–5.5 kW, where your PD60-CRL-DC-E table implies about 9.5 and
15 kW at those speeds for about the same input. Three independent checks agree: the utility's monthly meter (the
unit's 804 kWh in November against a 1,000 kWh heating share of the household total), the radiator inventory
(18.6 kW rated at ΔT 50, emitting 6.8 kW at the logged 48/45/23.5 °C), and the unit's own figures. Is a 25–30 %
capacity shortfall at rated input within your tolerance, or does it indicate a charge or circuit fault to be
checked under warranty (subcooling / superheat with gauges)?

