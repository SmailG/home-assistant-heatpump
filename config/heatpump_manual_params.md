# Power World R290 Monoblock, display (wire controller) manual, pages 41-57, English transcription

> **Superseded for defaults and ranges.** This is a faithful transcription of the German manual, but the
> pump runs the English technical manual's values (live settings match it, 2026-12-03). Differences: P03 28-70 and
> P05 15-70 (not 28-60 / 15-50), P07 93, P08 1, P09 70 Hz, P12 8 min, P13 15, P17 0 (off), P21 65 (40-65), P23 23,
> P24 6, F02 0, F03 15, F08 60, plus F05, S1, S2 and status values 24-32 that this manual lacks.
> Current reference: heatpump_manuals_and_parameters.md.

Source: German manual, PDF pages 41-57 (printed page numbers = PDF page, "Seite N"). Codes and numbers are exact; German text translated.

## 1. Section 11.4.6 "Query of operating parameters" (page 47 intro, table on page 48)

Access: main screen > SETTING > UNIT STATUS > choose unit (SLAVE DEVICE SELECT, 1#..8# Unit) > parameter query. Holding a unit number in the unit-select screen opens "Defrost manual?" (No/Yes) = forced defrost of that unit (page 47).

Table "List of operating parameters" (page 48), columns Code / Description / Remark. The codes are two-digit numbers "01".."23". The table has NO unit column; units are only given in the Remark column where shown. 23 entries:

| Code | Description (translated) | Remark / range as printed |
|---|---|---|
| 01 | Water inlet temp. | -30~99 degC |
| 02 | Water outlet temp. | -30~99 degC |
| 03 | Ambient temp. | -30~99 degC |
| 04 | Discharge (exhaust gas) temp. | 0~125 degC |
| 05 | Return gas (suction) temp. | -30~99 degC |
| 06 | Evaporator coil temp. | -30~99 degC |
| 07 | Economizer inlet temp. | -30~99 degC |
| 08 | Economizer outlet temp. | -30~99 degC |
| 09 | Temp. of the cooling register ("Kuehlregister"; probably the cooling/heat-sink coil, unclear) | -30~99 degC |
| 10 | Water tank temp. | -30~99 degC |
| 11 | Opening of the main expansion valve | (none) |
| 12 | Opening of the auxiliary expansion valve | (none) |
| 13 | Current of the compressor ("Stromstaerke des Verdichters") - the scan clips the bottom of this row, text legible but cut | (none) |
| 14 | Temperature of the heat sink ("Kuehlkoerper") | (none) |
| 15 | DC link (intermediate circuit) voltage value | (none) |
| 16 | Current frequency of the compressor | (none) |
| 17 | Low-pressure gauge value (R290) | "Real-time data (Bar)" |
| 18 | High-pressure gauge value (R290) | "Real-time data (Balken = bar)" |
| 19 | Wind speed (fan speed) of DC fan 1 | (none) |
| 20 | Wind speed (fan speed) of DC fan 2 | (none) |
| 21 | Low-pressure conversion temp. (saturation temp. from LP) | (none) |
| 22 | High-pressure conversion temp. (saturation temp. from HP) | (none) |
| 23 | DC pump speed ("DC-Pumpendrehzahl") | (none) |

Count: 23 operating parameters. Note: no units are printed for 11-16, 19-23.

## 2. Section 11.5 User parameters (pages 49-51)

Access: SETTING > USER PARAMETERS. Columns: Code, Definition, Settable range, Default. Menu on page 49 shows tiles: Unit Status, Fault Query, Wi-Fi Configure, User Parameters, Factory Parameters, Run the curve, System Parameters, Language.

### Page 49

| Code | Definition | Range | Default |
|---|---|---|---|
| P01 | Temperature difference between return water and cooling target temp. (restart/hysteresis differential) | 2~18 degC | 2 degC |
| P02 | Temperature difference between return water and hot-water target temp. | 2~18 degC | 5 degC |
| P03 | Hot water setting temp. | 28~60 degC | 50 degC |
| P04 | Cooling target temp. | 7~30 degC | 12 degC |
| P05 | Heating target temp. | 15~50 degC | 35 degC |
| P06 | Set temp. "exhaust gas too high" protection (TP4) | 50~125 degC | 120 degC |
| P07 | Set temp. "exhaust gas too high" recovery (tp0) | 50~125 degC | 95 degC |
| P08 | Water temperature offset (compensation) | -5~15 degC | "(Water inlet/outlet and water tank)" printed in the default column, no numeric default |

### Page 50

| Code | Definition | Range | Default |
|---|---|---|---|
| P09 | Defrost frequency ("Abtauhaeufigkeit") | 30-120 Hz | 60 Hz |
| P10 | Duration of defrosting | 20 MIN~90 MIN | 45 MIN |
| P11 | Defrost entry temperature | -15 degC ~ -1 degC | -3 degC |
| P12 | Defrost duration | 5 MIN~20 MIN | 10 MIN |
| P13 | Defrost exit temp. | 1~40 degC | 20 degC |
| P14 | Difference between defrost ambient and evaporator temp. 1 | 0~15 degC | 5 degC |
| P15 | Difference between defrost ambient and evaporator temp. 2 | 0~15 degC | 5 degC |
| P16 | Ambient temp. for defrosting | 0~20 degC | 17 degC |
| P17 | High-temperature disinfection cycle, days | 0~30 days; disinfection function is not run if set to 0 | 7 |
| P18 | Start time of high-temperature disinfection | 0~23:00 | 23 |
| P19 | Duration of disinfection at high temperature | 0~90 min | 30 |
| P20 | Set temperature of high-temperature disinfection | 0~90 degC | 70 degC |
| P21 | Set temp. of the heat pump for high-temperature disinfection | 40~60 degC | 53 degC |
| NA | Celsius/Fahrenheit switch | 0 Celsius / 1 Fahrenheit | 0 |
| P22 | Automatic setting of heating target temp. possible | 0~1 (0 = not activated, 1 = activated) (applies only to heating mode) | 0 |
| P23 | Compensation temperature point heating (ambient temp.) | 0-40 | 20 |
| P24 | Target-temperature compensation coefficient | 1~30 (1 corresponds to the actual value 0.1) | 1 |
| P25 | Operating mode: compressor frequency after constant temperature | 0 = frequency reduction after constant temperature / 1 = no frequency reduction after constant temperature | 0 |
| P26 | Pipeline electric heater, release ambient temp. | -20~20 degC | 0 |
| P27 | Water tank electric heater entry time | 0-60 min | 30 |

### Page 51 (codes F01-F08, P28, P29; page 51 table starts directly with F01, no header row)

| Code | Definition | Range / values | Default |
|---|---|---|---|
| F01 | Function of the heat pump | 1 Heating only; 2 Heating+Cooling; 3 Heating+DHW; 4 Heating+Cooling+Water heating | 4 |
| F02 | Status of the circulation pump after reaching the target temperature | 0 Intermittent; 1 Continuous operation; 2 Stop at constant temp. | 1 |
| F03 | On-off cycle of the circulation pump after reaching the target temperature | 1~120 min | 30 (AUS30min EIN3min = OFF 30 min, ON 3 min) |
| F04 | Mode of the DC circulation pump | 0 No start; 1 Automatic; 2 Manual | 1 |
| F06 | Manual speed of the DC water pump | 10~100% | 50 |
| F08 | Minimum speed of the DC circulation pump | 10~100% | 40 |
| P28 | On-line units | 1~8 | 1 |
| P29 | Address of the controller | 1~255 | 1 |

Count: P01-P29 as printed: P01-P27 (27) plus P28, P29 = 29 P codes, plus NA, plus 6 F codes (F01, F02, F03, F04, F06, F08).

### 11.6 Restoring factory settings (pages 51-52)
In the Factory Parameters screen (groups A B C D F R; R00..R07 visible) the top right button "Factory data reset" opens "Factory data reset?" No/Yes. Yes restores factory defaults. The manual advises (page 43) against changing factory parameters.

## 3. 11.4.2 / 11.4.3 Setpoints and operating modes (pages 43-45)

- 11.4.1 (p.43): hold ON/OFF on main screen for 1 s, "Startup Confirmation" popup; mode symbol is shown in start status, not in off status.
- 11.4.2 (p.44) Target water temperature: in single mode (cooling only, heating only, hot water only) use +/- on the main screen. In dual mode (Heating+DHW, Cooling+DHW) the left +/- sets the heating/cooling temp, the right +/- sets the hot-water temp. Main screen shows left = inlet (water inlet/flow temp.), right = water tank temp. ("WT"). Example shown: 60 degC / 26 degC setpoints. Settable ranges come from P03 (hot water 28~60), P04 (cooling 7~30), P05 (heating 15~50) - 11.4.2 itself gives no numeric ranges.
- 11.4.3 (p.44): hold MODE for 1 s. MODE SETTING screen:
  - Run mode: Cooling, Heating, DHW, Heating+DHW, Cooling+DHW (page 41: in the combined modes hot water has priority).
  - Fre. mode (frequency mode): Smart (intelligent), Silent, Power.
  - Vacation mode: Vacation.
  - (p.45) In normal mode the heat pump has the states Smart, Powerful and Silent to choose from. Vacation mode: when active, the heat pump runs only in heating mode with a target temperature for the vacation (no number given).
  - There is no separate "auto" mode and no separately named "eco" mode; Smart mode is shown as the intelligent mode icon, Silent as a loudspeaker-crossed icon, Power as a spiral icon (p.41).
- Display symbols (p.41-42): heating, hot water, cooling, heating+hot water, cooling+hot water, Smart mode, Power mode, Silent mode, vacation mode, compressor running, water pump running, fan motor running, electric heating running, defrost, frost protection.
- 11.4.4 Clock (p.45): set date/time/weekday. 11.4.5 Timer (p.45-46): weekday selection; up to 4 timer pairs mentioned in text, the screen shows Time 1, Time 2, Time 3 (each with on/off times, mode icon and a temp. e.g. 45 degC); timer is invalid if on time = off time. SILENT TIME (p.46): second screen "Timing Silent" with Time 1 and Time 2; the unit runs in silent mode during the scheduled period.

## 4. 11.7-11.10 (pages 52-54), brief

- 11.7 High-temperature anti-sepsis (disinfection), when DHW function is selected: cycle once every 7 days (P17). On entry the tank electric heater is forced on. If tank temp. > 65 degC (maximum settable temp.), compressor does not start, only the electric heater; if tank temp. <= 60 degC both compressor and heater run. Ends when tank temp. >= 70 degC (P20) and the protection temp. has been held 30 minutes (P19). If 70 degC is not reached one hour after entering, the program is force-ended.
- 11.8 Automatic target temperature adjustment ("under-heating mode", heating curve): the heating target temp. follows ambient temp. when P22 = 1. Formula (as printed): Pset = 20 + (P24/10) * (P23 - current ambient temperature). The chart (p.53) plots target temp. (y, 0-70) against ambient temp. (x, 20 down to -20) for P24 = 0.1, 0.25, 0.5, 0.75, 1, 1.25, 1.5 (curves capped near 57.5-60). With P24 = 1 the actual value is 0.1. Target range of the automatic adjustment is 20-60 degC.
- 11.9 Electric auxiliary heater for water tank (p.53). Start (all must hold): DHW mode; compressor has run for P27 (30) min; DHW demand and tank temp. <= 55 degC; pump running. Stop (any one): heat pump in cooling mode / hot-water-mode [as printed]; no hot-water demand or constant-temp control; tank temp. sensor fault alarm. Forced on during defrost / forced defrost / secondary frost protection. At high-pressure fault / low-pressure fault / discharge temp. sensor fault / excessive discharge protection stop, and if the compressor is blocked and cannot start, the electric heater starts after 5 minutes instead of the compressor.
- 11.10 Electric auxiliary heater for space heating (p.54). Activation: heating mode; ambient temp. < P26 (0 degC) or ambient sensor fault; there is a heating demand and water inlet temp. <= heating target temp. (P05) minus restart differential (P01); water pump in working state; [the English technical manual PW030-070-E adds a 5th condition: the compressor has run for P27 (30) min, checked 2026-12-04]. Switch-off (any one): cooling or hot-water operation; no heating demand or constant-temp control; water inlet temp. sensor failure or alarm; ambient temp. > 0 degC (P26) + 1; water flow fault; circulation pump off.

## 5. 12.1 Controller fault codes (pages 55-57)

Faults and their definition are stored in the FAULT column of SETTING (Fault Query shows "most recent error codes"); example screen "ACTIVE ALARMS: 11:40 Er03 Water flow failure".

Main table (29 codes):

| Code | Meaning |
|---|---|
| Er 03 | Water flow failure |
| Er 04 | Antifreeze in winter ("Frostschutzmittel im Winter", antifreeze protection) |
| Er 05 | High-pressure fault |
| Er 06 | Low-pressure fault |
| Er 09 | Communication fault |
| Er 10 | Communication fault of the frequency conversion (inverter) module (alarm when communication between outdoor board and drive board is interrupted) |
| Er 12 | Excessive discharge temperature protection |
| Er 14 | Water tank temperature sensor defective |
| Er 15 | Fault, water inlet temperature sensor |
| Er 16 | Fault, evaporator coil temperature sensor |
| Er 18 | Discharge temperature fault |
| Er 20 | Abnormal protection of the frequency conversion module (details below) |
| Er 21 | Ambient temperature sensor fault |
| Er 23 | Undercooling protection for water temperature at cooling outlet |
| Er 26 | Heat sink temperature fault |
| Er 27 | Fault, water outlet temperature sensor |
| Er 29 | Fault, return gas temperature sensor |
| Er 32 | Heating: water outlet temperature too high protection |
| Er 33 | Coil temperature too high |
| Er 34 | Temperature of the frequency conversion module too high |
| Er 42 | Cooling register temperature sensor defective |
| Er 62 | Economizer inlet temperature fault |
| Er 63 | Economizer outlet temperature failure |
| Er 64 | DC fan 1 fault |
| Er 66 | DC fan 2 malfunction |
| Er 67 | Low-pressure switch failure |
| Er 68 | High-pressure switch failure |
| Er 69 | Low-pressure protection (too low pressure) |
| Er 70 | High-pressure protection (too high pressure) |

(Er 18..Er 70 are on page 56; Er 03..Er 16 on page 55.)

Er 20 detail (pages 56-57): detailed code shown below Er 20, text says "1 to 348" (probably a misprint for 384; the table's highest is 384). Codes 1~128 are the first class, shown with priority; 257~384 are the second class, shown only when faults 1~128 do not appear. If two or more faults occur at once in the same class, the sum is shown (e.g. 16 and 32 together show 48).

Er 20 detailed list (page 57), 16 codes: code, name, description, suggested solution

| Code | Name | Description | Suggested solution |
|---|---|---|---|
| 1 | IPM overcurrent | Problem with the IPM module | Replace inverter module |
| 2 | Compressor synchronous abnormal | Compressor failure | Replace compressor |
| 4 | reserved | -- | -- |
| 8 | Compressor output phase missing | Compressor wiring interrupted or poor contact | Check compressor input circuit |
| 16 | DC bus undervoltage | Input voltage too low, PFC module failure | Check input voltage, replace module |
| 32 | DC bus overvoltage | Input voltage too high, PFC module failure | Replace inverter module |
| 64 | Heat sink overtemperature | Failure of main unit fan motor, blocked air duct | Check fan motor, air duct |
| 128 | Heat sink temperature fault | Short circuit or interruption in the heat sink sensor | Replace inverter module |
| 257 | Communication fault | Inverter module receives no command from the main controller | Check communication wiring between main controller and inverter module |
| 258 | AC input phase missing | Input phase missing (three-phase module is effective) | Inspect input circuit |
| 260 | AC input overcurrent | Input phase asymmetric (three-phase module is effective) | Check three-phase input voltage |
| 264 | AC input undervoltage | Input undervoltage | Check input voltage |
| 272 | Compressor high-pressure fault | High-pressure compressor failure (reserved) | -- |
| 288 | IPM overtemperature | Failure of main unit fan motor, air duct blocked | Check fan motor and air duct |
| 320 | Compressor peak current too high | Compressor mains current too high, driver program does not match the compressor | Replace inverter module |
| 384 | PFC module overtemperature | PFC module temperature too high | -- |

Note: the row texts for 260 and 258 in the scan appear as printed (260 name "AC-Eingang Ueberstrom" = AC input overcurrent, with description "Eingangsphase unsymmetrisch (Dreiphasenmodul ist wirksam)" = input phase unbalanced), so name and description disagree in the source; kept as printed.

## 6. EUV / SG / Smart Grid / target frequency / pump speed / Wi-Fi app

- EUV, SG Ready, Smart Grid: not mentioned anywhere on pages 41-57.
- "Zielfrequenz"/target frequency: not mentioned as such. Related: operating parameter 16 "current frequency of the compressor"; P09 "Abtauhaeufigkeit" 30-120 Hz default 60 Hz; P25 "compressor frequency after constant temperature" (0 = reduce frequency, 1 = no reduction); "Fre. mode" (Smart / Silent / Power) in MODE SETTING.
- Pump speed: operating parameter 23 "DC pump speed"; F04 DC pump mode (0 none / 1 auto / 2 manual); F06 manual DC pump speed 10~100% default 50; F08 minimum DC pump speed 10~100% default 40; F02/F03 circulation pump behaviour after reaching target.
- Wi-Fi: Wi-Fi symbol in the status bar, a "Wi-Fi Configure" tile (p.43, p.49: "Wifi-Einstellung" / "Wi-Fi setting"; SETTING also covers "Wifi connection" p.42). No Tuya or any app name or app description appears on these pages.
- Fan speed: parameters 19, 20 ("wind speed" of DC fan 1/2); faults Er 64, Er 66.
- Other page 43: tile "Run the curve" = check operating curves of water inlet and outlet and operating power curves; "System Parameters" = version info of the system board and remote operating program.

Illegible: none; row 13 of the operating-parameter table (p.48) is clipped at the bottom in the scan, the text was still readable.
