// Fetching and aligning recorder data for the heat-pump comparison card.

const STAT_PERIOD = '5minute';

function toMs(t) {
  if (typeof t === 'number') return t < 1e12 ? t * 1000 : t;
  return Date.parse(t);
}

function toNum(state) {
  if (state === 'on') return 1;
  if (state === 'off') return 0;
  const v = parseFloat(state);
  return Number.isFinite(v) ? v : null;
}

async function fetchHistory(hass, ids, startMs, endMs) {
  const res = await hass.callWS({
    type: 'history/history_during_period',
    start_time: new Date(startMs).toISOString(),
    end_time: new Date(endMs).toISOString(),
    entity_ids: ids,
    minimal_response: true,
    no_attributes: true,
    significant_changes_only: false,
  });
  const out = {};
  for (const id of ids) {
    out[id] = (res[id] || []).map((p) => [toMs(p.lu ?? p.last_updated ?? p.lc), toNum(p.s ?? p.state)]);
  }
  return out;
}

async function fetchStats(hass, ids, startMs, endMs) {
  const res = await hass.callWS({
    type: 'recorder/statistics_during_period',
    start_time: new Date(startMs).toISOString(),
    end_time: new Date(endMs).toISOString(),
    statistic_ids: ids,
    period: STAT_PERIOD,
    types: ['mean'],
  });
  const out = {};
  for (const id of ids) {
    out[id] = (res[id] || []).map((p) => [toMs(p.start), p.mean ?? null]);
  }
  return out;
}

// Returns { [entity_id]: [[ms, value|null], ...] } sorted by time.
export async function fetchRange(hass, ids, range, nowMs) {
  const startMs = nowMs - range.ms;
  if (!range.stats) return fetchHistory(hass, ids, startMs, nowMs);
  // Only sensors have long-term statistics; binary sensors and number entities (setpoints)
  // change rarely, so their raw history is read instead.
  const historyOnly = ids.filter((id) => !id.startsWith('sensor.'));
  const numeric = ids.filter((id) => id.startsWith('sensor.'));
  const [stats, hist] = await Promise.all([
    numeric.length ? fetchStats(hass, numeric, startMs, nowMs) : {},
    historyOnly.length ? fetchHistory(hass, historyOnly, startMs, nowMs) : {},
  ]);
  return { ...stats, ...hist };
}

// Merge per-entity point lists onto one shared time axis, carrying each value
// forward (sensors only record changes). Ends at `nowMs` with the last value.
export function align(points, ids, nowMs) {
  const ts = new Set([nowMs]);
  for (const id of ids) for (const [t] of points[id] || []) ts.add(t);
  const x = [...ts].filter(Number.isFinite).sort((a, b) => a - b);
  const columns = ids.map((id) => {
    const src = points[id] || [];
    const col = new Array(x.length);
    let j = 0;
    let last = null;
    for (let i = 0; i < x.length; i++) {
      while (j < src.length && src[j][0] <= x[i]) last = src[j++][1];
      col[i] = last;
    }
    return col;
  });
  return { x: x.map((t) => t / 1000), columns };
}

// Scale a column to 0–100 % of its own min–max within the window.
export function normalize(col) {
  let min = Infinity;
  let max = -Infinity;
  for (const v of col) {
    if (v == null) continue;
    if (v < min) min = v;
    if (v > max) max = v;
  }
  if (!Number.isFinite(min)) return col;
  const span = max - min;
  const MID = 50; // a flat series sits mid-chart instead of on the floor
  return col.map((v) => (v == null ? null : span ? ((v - min) / span) * 100 : MID));
}
