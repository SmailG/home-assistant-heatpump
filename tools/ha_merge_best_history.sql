-- Copy each Tuya sensor's history from before its *_best twin existed into the twin (states, hourly and 5-min statistics).
BEGIN;
CREATE TEMP TABLE pairs(t_meta INT, b_meta INT, t_stat INT, b_stat INT);
INSERT INTO pairs VALUES (94,160,12,80),(79,161,34,81),(63,162,18,82),(62,163,17,83);
INSERT INTO states (state, last_changed_ts, last_reported_ts, last_updated_ts, old_state_id, attributes_id, origin_idx, metadata_id)
  SELECT s.state, s.last_changed_ts, s.last_reported_ts, s.last_updated_ts, NULL,
         (SELECT attributes_id FROM states WHERE metadata_id=p.b_meta ORDER BY last_updated_ts LIMIT 1), s.origin_idx, p.b_meta
  FROM states s JOIN pairs p ON s.metadata_id=p.t_meta
  WHERE s.last_updated_ts < (SELECT min(last_updated_ts) FROM states WHERE metadata_id=p.b_meta);
INSERT INTO statistics (created_ts, metadata_id, start_ts, mean, mean_weight, min, max, last_reset_ts, state, sum)
  SELECT x.created_ts, p.b_stat, x.start_ts, x.mean, x.mean_weight, x.min, x.max, x.last_reset_ts, x.state, x.sum
  FROM statistics x JOIN pairs p ON x.metadata_id=p.t_stat
  WHERE x.start_ts < (SELECT min(start_ts) FROM statistics WHERE metadata_id=p.b_stat);
INSERT INTO statistics_short_term (created_ts, metadata_id, start_ts, mean, mean_weight, min, max, last_reset_ts, state, sum)
  SELECT x.created_ts, p.b_stat, x.start_ts, x.mean, x.mean_weight, x.min, x.max, x.last_reset_ts, x.state, x.sum
  FROM statistics_short_term x JOIN pairs p ON x.metadata_id=p.t_stat
  WHERE x.start_ts < (SELECT min(start_ts) FROM statistics_short_term WHERE metadata_id=p.b_stat);
COMMIT;
