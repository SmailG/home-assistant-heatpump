// Parameter catalogue for the heat-pump comparison card.
// Groups mirror the dashboard sections below the chart.

export const GROUPS = [
  { name: 'Performance', series: [
    ['sensor.heat_pump_cop', 'COP'],
    ['sensor.heat_pump_heat_output', 'Heat output'],
    ['sensor.heat_pump_electrical_power_best', 'Power in'],
  ] },
  { name: 'Temperatures', series: [
    ['sensor.heat_pump_water_outlet_best', 'Flow'],
    ['sensor.heat_pump_water_inlet_best', 'Return'],
    ['number.heat_pump_heating_target', 'Heating target'],
    ['sensor.heat_pump_ambient_best', 'Outdoor'],
    ['sensor.wifi_t_h_temperature', 'Indoor'],
    ['sensor.wifi_t_h_humidity', 'Indoor humidity'],
    ['sensor.heat_pump_water_tank_best', 'Water tank'],
  ] },
  { name: 'Refrigerant', series: [
    ['sensor.heat_pump_discharge_gas_best', 'Discharge'],
    ['sensor.heat_pump_cooling_coil_condenser_liquid_best', 'Condenser liquid'],
    ['sensor.heat_pump_suction_gas_best', 'Suction'],
    ['sensor.heat_pump_evaporator_coil_best', 'Evaporator coil'],
    ['sensor.heat_pump_low_pressure_saturation_best', 'LP saturation'],
    ['sensor.heat_pump_low_pressure_best', 'Low pressure'],
    ['sensor.heat_pump_suction_superheat_best', 'Suction superheat'],
    ['sensor.heat_pump_evaporator_approach', 'Evap. approach'],
    ['sensor.heat_pump_discharge_minus_outlet', 'Discharge − flow'],
  ] },
  { name: 'Compressor', series: [
    ['binary_sensor.heat_pump_compressor_running', 'Running'],
    ['binary_sensor.heat_pump_defrosting', 'Defrosting'],
    ['sensor.heat_pump_compressor_frequency_best', 'Frequency'],
    ['sensor.heat_pump_compressor_current_best', 'Current'],
    ['sensor.heat_pump_heatsink', 'Heatsink'],
    ['sensor.heat_pump_dc_bus_best', 'DC bus'],
    ['sensor.heat_pump_supply_voltage', 'Supply voltage'],
  ] },
  { name: 'Water circuit & fan', series: [
    ['sensor.heat_pump_water_flow_best', 'Water flow'],
    ['sensor.heat_pump_pump_actual_best', 'Pump actual'],
    ['sensor.heat_pump_pump_target', 'Pump target'],
    ['sensor.heat_pump_main_eev_best', 'Main EEV'],
    ['sensor.heat_pump_aux_eev_best', 'Aux EEV'],
    ['sensor.heat_pump_fan_1_best', 'Fan 1'],
    ['sensor.heat_pump_fan_2', 'Fan 2'],
  ] },
];

export const DEFAULT_ON = [
  'sensor.heat_pump_water_outlet_best',
  'sensor.heat_pump_water_inlet_best',
  'sensor.heat_pump_ambient_best',
  'sensor.heat_pump_compressor_frequency_best',
  'sensor.heat_pump_electrical_power_best',
];

// ms; `stats` ranges read 5-minute recorder statistics instead of raw history.
const HOUR_MS = 3600 * 1000;
export const RANGES = [
  { key: '1h', ms: HOUR_MS, stats: false },
  { key: '6h', ms: 6 * HOUR_MS, stats: false },
  { key: '24h', ms: 24 * HOUR_MS, stats: false },
  { key: '48h', ms: 48 * HOUR_MS, stats: false },
  { key: '7d', ms: 168 * HOUR_MS, stats: true },
];

// Validated 8-hue categorical palette (dataviz reference instance), light / dark steps.
const PALETTE_LIGHT = ['#257de0', '#f47230', '#00b894', '#f2a600', '#ee7fac', '#008a17', '#6a4ce2', '#ec4647'];
const PALETTE_DARK = ['#338ced', '#e76624', '#00a888', '#d28e05', '#e24d8b', '#0aac23', '#9887ef', '#eb6263'];
// Secondary encoding so entities sharing a hue stay distinguishable.
const DASHES = [[], [8, 4], [2, 3], [10, 3, 2, 3]];

// Entities added after the first release take the next colour slots, so existing lines keep their colours.
const ADDED_LATER = ['number.heat_pump_heating_target', 'binary_sensor.heat_pump_defrosting'];

// Fixed y-range for series whose spikes would flatten everything else; values outside are cut off.
// Must cover every series sharing the unit (COP is the only unitless one).
const FIXED_RANGE = { 'sensor.heat_pump_cop': [1, 4] };

// Fixed per entity (colour follows the entity, never the visible order).
const FLAT = GROUPS.flatMap((g) => g.series.map(([id, name]) => ({ id, name, group: g.name })));
const COLOR_ORDER = [...FLAT.filter((s) => !ADDED_LATER.includes(s.id)).map((s) => s.id), ...ADDED_LATER];
export const SERIES = FLAT.map((s) => {
  const i = COLOR_ORDER.indexOf(s.id);
  return { ...s, slot: i % 8, dash: DASHES[Math.floor(i / 8) % DASHES.length], range: FIXED_RANGE[s.id] };
});

export function colorFor(series, isDark) {
  return (isDark ? PALETTE_DARK : PALETTE_LIGHT)[series.slot];
}
