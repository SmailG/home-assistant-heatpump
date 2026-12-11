# Power World PW060 (Tuya devId bf5cdb699289878caesovl) raw DPs
Both are base64 strings of big-endian int32 arrays, pushed every ~2 s.
## DP101 (index: field)
0 water inlet C | 1 water outlet C | 2 ambient C | 3 discharge C | 4 suction C | 5 evap coil C
6 "cooling coil" C | 7 tank C | 8 main EEV steps | 9 aux EEV steps | 10 compressor A | 11 heatsink C
12 DC bus V | 13 compressor Hz | 14 fan1 rpm | 15 fan2 rpm | 16 LP bar | 17 LP sat C | 18,19 unused
## DP140
0 heat output x0.1 kW | 1 flow x0.01 m3/h | 2 machine current x0.1 A per phase | 3 voltage V (phase-N) | 4 power W | 5 COP x0.1
6 pump target % | 7 pump actual x0.1 % | 8 EUV | 9 SG | 10 unknown (7) | 11-16 Y M D h m s

## Tuya thing model (OpenAPI, read 2026-12-02)
Writable: 1 switch, 2 mode (smart/strong/mute = Smart/Power/Silent), 5 work_mode (heat/wth/wth_heat/cool/wth_cool),
6 temp_unit_convert, 110/111/112 hot_water_set/heating_setting/cooling_setting, 118-124+126 parameter_group_1..8 (raw),
125 reset (factory defaults - never expose), 130 hdef forced defrost (value 1-8, meaning unverified).
Read-only: 15 fault (bitmap), 101 status group, 180 products_id, 199 custom_fault_bit. 140 is rw. No DP 102 on this pump.
- Setpoints: the pump IGNORES writes to 110/111/112 (cloud says success, value unchanged). It applies them via
  DP 118 parameter_group_1: [0] P01, [1] P02, [2] P03 hot water, [3] P04 cooling, [4] P05 heating (the Smart Life app
  writes DP 118 too). Write = read DP 118, change one index, send the whole array.
- DP 2 mode writes apply directly (tested mute->smart->mute). DP 5 work_mode writes untested.
- DP 140 arrives with 20 values; [17]-[19] seen 0.
- Bus twins (reference doc § Modbus protocol): DP 140[2] machine current = bus register 0x0032 (12-11, `hp_analyse.py pairs`); DP 101[16] low pressure is whole bar, floored (bus 0x002B is ×0.01 bar g); DP 101[11] heatsink is not bus 0x002D.
- DP 140[0..7] = status values 25-32 of the English technical manual (p. 80); [2] = current of the whole machine:
  power = 2.8 x ([2]/10) x V while running (three-phase, PF ~0.93). Details: heatpump_manuals_and_parameters.md
- Manuals, settings, Tuya positions of P-parameters: heatpump_manuals_and_parameters.md
- Manual (German, PW040-070): heatpump_manual_R290_DE.pdf; transcribed params/fault codes: heatpump_manual_params.md
