-- Copy each Tuya sensor's history from before its *_best twin existed into the twin: states, hourly statistics, 5-min statistics.
-- Run with Home Assistant STOPPED, after a backup of home-assistant_v2.db. Idempotent: a rerun adds nothing.
-- States: rows older than the twin's first row. Statistics: periods the twin does not have, ending before the twin's own first statistics
-- period (its first 5-min period for both tables), so a rerun after the states merge still fills statistics created later.
BEGIN;
CREATE TEMP TABLE names(t TEXT, b TEXT);
INSERT INTO names VALUES
 ('suction_superheat','suction_superheat_best'),('low_pressure_saturation','low_pressure_saturation_best'),
 ('water_outlet','water_outlet_best'),('water_inlet','water_inlet_best'),('ambient','ambient_best'),('water_tank','water_tank_best'),
 ('suction_gas','suction_gas_best'),('evaporator_coil','evaporator_coil_best'),
 ('cooling_coil_condenser_liquid','cooling_coil_condenser_liquid_best'),('discharge_gas','discharge_gas_best'),
 ('low_pressure','low_pressure_best'),('main_eev','main_eev_best'),('aux_eev','aux_eev_best'),
 ('compressor_frequency','compressor_frequency_best'),('water_flow','water_flow_best'),('dc_bus','dc_bus_best'),
 ('compressor_current','compressor_current_best'),('machine_current','machine_current_best'),
 ('fan_1','fan_1_best'),('pump_actual','pump_actual_best'),('electrical_power','electrical_power_best');
CREATE TEMP TABLE pairs AS
 SELECT tm.metadata_id AS t_meta, bm.metadata_id AS b_meta,
        (SELECT id FROM statistics_meta WHERE statistic_id='sensor.heat_pump_'||n.t) AS t_stat,
        (SELECT id FROM statistics_meta WHERE statistic_id='sensor.heat_pump_'||n.b) AS b_stat,
        (SELECT min(last_updated_ts) FROM states WHERE metadata_id=bm.metadata_id) AS b_first,
        (SELECT min(start_ts) FROM statistics_short_term WHERE metadata_id=(SELECT id FROM statistics_meta WHERE statistic_id='sensor.heat_pump_'||n.b)) AS b_stat_first
 FROM names n JOIN states_meta tm ON tm.entity_id='sensor.heat_pump_'||n.t JOIN states_meta bm ON bm.entity_id='sensor.heat_pump_'||n.b;
INSERT INTO states (state, last_changed_ts, last_reported_ts, last_updated_ts, old_state_id, attributes_id, origin_idx, metadata_id)
  SELECT s.state, s.last_changed_ts, s.last_reported_ts, s.last_updated_ts, NULL,
         (SELECT attributes_id FROM states WHERE metadata_id=p.b_meta ORDER BY last_updated_ts LIMIT 1), s.origin_idx, p.b_meta
  FROM states s JOIN pairs p ON s.metadata_id=p.t_meta WHERE s.last_updated_ts < p.b_first;
INSERT INTO statistics (created_ts, metadata_id, start_ts, mean, mean_weight, min, max, last_reset_ts, state, sum)
  SELECT x.created_ts, p.b_stat, x.start_ts, x.mean, x.mean_weight, x.min, x.max, x.last_reset_ts, x.state, x.sum
  FROM statistics x JOIN pairs p ON x.metadata_id=p.t_stat
  WHERE p.b_stat IS NOT NULL AND x.start_ts + 3600 <= coalesce(p.b_stat_first, 0)
    AND NOT EXISTS (SELECT 1 FROM statistics y WHERE y.metadata_id=p.b_stat AND y.start_ts=x.start_ts);
INSERT INTO statistics_short_term (created_ts, metadata_id, start_ts, mean, mean_weight, min, max, last_reset_ts, state, sum)
  SELECT x.created_ts, p.b_stat, x.start_ts, x.mean, x.mean_weight, x.min, x.max, x.last_reset_ts, x.state, x.sum
  FROM statistics_short_term x JOIN pairs p ON x.metadata_id=p.t_stat
  WHERE p.b_stat IS NOT NULL AND x.start_ts + 300 <= coalesce(p.b_stat_first, 0)
    AND NOT EXISTS (SELECT 1 FROM statistics_short_term y WHERE y.metadata_id=p.b_stat AND y.start_ts=x.start_ts);
SELECT 'pairs found', count(*), sum(b_stat IS NULL) FROM pairs;
COMMIT;
