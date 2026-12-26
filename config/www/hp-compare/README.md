# hp-compare: the "Compare parameters" chart on the Heat pump dashboard

Custom Lovelace card `custom:hp-compare-card`, a full-width section in
`heatpump_dashboard.yaml`. Loaded as a module resource in `configuration.yaml` (`lovelace: resources`).

## Files

| File | Holds |
|---|---|
| `hp-compare-card.js` | The card: controls, data loading, uPlot options, axes, sync |
| `hp-compare-series.js` | Parameter catalogue (groups, names), default selection, time ranges, colours, fixed axis ranges |
| `hp-compare-data.js` | Recorder queries (history; 5-minute statistics for 7d), time alignment, normalisation |
| `hp-compare-picker.js` | Category dropdowns with checkboxes, and the legend above the chart |
| `hp-compare-tooltip.js` | Hover tooltip |
| `hp-compare-sync.js` | Saves selection, range and scale per HA user on the server; other open browsers follow |
| `hp-compare-styles.js` | CSS |
| `uplot.esm.js`, `uplot.min.css` | uPlot 1.6.32, vendored |

## Behaviour

- **Ranges**: 1h, 6h, 24h, 48h use raw history; 7d uses 5-minute statistics for sensors (setpoints and on/off
  states still use history). Auto-refresh every 2 min, paused while zoomed.
- **Real units**: one y-axis per unit, alternating left and right (owner's choice over stacked panels).
- **Normalized**: each line scaled to 0–100 % of its own range in the window; tooltip shows real values.
- **Fixed axis ranges** (`FIXED_RANGE` in `hp-compare-series.js`): COP is fixed to 1–4, because its spikes
  (up to ~67, while the compressor is stopped and only standby power is drawn) flattened the line. Values
  outside are cut off at the plot edge. In Normalized, COP is clamped to 1–4 before
  scaling. Tooltip and legend show the real value. A fixed range applies to the whole unit axis, so it must
  suit every parameter with that unit (COP is the only unitless one).
- **Colours** follow the parameter, not its position. Parameters added later go to the end of the colour
  order (`ADDED_LATER`), so existing lines keep their colours.
- **State**: `frontend/set_user_data` key `hp-compare-card.v1`; localStorage is only a first-paint cache.

## Changing it

`/local` files are cached by browsers for 31 days. Every module imports the others with the card's own
`?v=` query, so after any edit bump the one number in `configuration.yaml`
(`/local/hp-compare/hp-compare-card.js?v=N`) and deploy with `bash tools/hp_deploy.sh config`,
which restarts Home Assistant for that file. The number in `configuration.yaml` is the current version.
