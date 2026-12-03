// <hp-compare-card>: one full-width chart, category dropdowns to pick parameters, legend above the chart.
// /local is served with a 31-day cache, so every module inherits this file's ?v= (bump it in configuration.yaml).
const V = new URL(import.meta.url).search;
const [{ default: uPlot }, { DEFAULT_ON, RANGES, SERIES, colorFor }, { fetchRange, align, normalize },
  { StateSync, readCached }, { tooltipPlugin }, { cardStyles }, { pickerHtml, legendHtml }] = await Promise.all([
  import(`./uplot.esm.js${V}`), import(`./hp-compare-series.js${V}`), import(`./hp-compare-data.js${V}`),
  import(`./hp-compare-sync.js${V}`), import(`./hp-compare-tooltip.js${V}`), import(`./hp-compare-styles.js${V}`),
  import(`./hp-compare-picker.js${V}`)]);

const REFRESH_MS = 2 * 60 * 1000;
const CHART_HEIGHT = 400;
const NARROW_PX = 640; // below this the chart draws at most MAX_AXES_NARROW unit axes
const MAX_AXES_NARROW = 2;
const BY_ID = Object.fromEntries(SERIES.map((s) => [s.id, s]));

class HpCompareCard extends HTMLElement {
  setConfig(config) {
    this._config = config;
    this._sync = this._sync || new StateSync((state) => this._onRemote(state));
    this._apply(readCached() || {});
  }

  _apply(saved) {
    this._sel = new Set(saved.sel || DEFAULT_ON);
    this._range = RANGES.find((r) => r.key === saved.range) || RANGES[1];
    this._scale = saved.scale || 'real';
  }

  _state() { return { sel: [...this._sel], range: this._range.key, scale: this._scale }; }

  // Another browser changed the selection: adopt it and redraw (refetch if the range moved).
  _onRemote(state) {
    if (JSON.stringify(state) === JSON.stringify(this._state())) return;
    const rangeChanged = state.range !== this._range.key;
    this._apply(state);
    if (!this.shadowRoot) return;
    this._renderControls();
    rangeChanged ? this._load() : this._draw();
  }

  set hass(hass) {
    const first = !this._hass;
    this._hass = hass;
    if (first) { this._buildShell(); this._load(); this._sync.start(hass, () => this._state()); }
  }

  getCardSize() { return 10; }
  getGridOptions() { return { columns: 'full', min_columns: 6 }; }

  connectedCallback() {
    this._timer = setInterval(() => { if (!this._zoomed()) this._load(); }, REFRESH_MS);
    // Any click that is not inside a category dropdown closes the open one (chart and legend included).
    this._outside = (e) => { if (!e.composedPath().some((n) => n.matches?.('details.dd'))) this._closeMenus(); };
    document.addEventListener('click', this._outside);
    if (this._chart && !this._ro) this._observe();
    if (this._hass) this._sync.start(this._hass, () => this._state());
  }

  disconnectedCallback() {
    clearInterval(this._timer);
    document.removeEventListener('click', this._outside);
    this._ro?.disconnect();
    this._ro = null;
    this._sync.stop();
  }

  _save() {
    this._sync.save(this._state());
  }

  _buildShell() {
    const root = this.attachShadow({ mode: 'open' });
    root.innerHTML = `<link rel="stylesheet" href="/local/hp-compare/uplot.min.css${V}"><style>${cardStyles(CHART_HEIGHT)}</style>
      <ha-card><div class="bar"><div class="title">${this._config.title || 'Compare parameters'}</div>
      <div class="seg" data-role="range"></div><div class="seg" data-role="scale"></div>
      <button class="btn" data-act="all">All</button><button class="btn" data-act="none">None</button>
      <button class="btn" data-act="reset">Reset</button></div>
      <div class="pickers"></div><div class="meta"><span class="hint"></span><span class="time"></span></div>
      <div class="legend"></div><div class="chart"><div class="msg">Loading…</div></div></ha-card>`;
    this._chart = root.querySelector('.chart');
    root.addEventListener('click', (e) => this._onClick(e));
    root.addEventListener('change', (e) => this._onCheck(e));
    root.addEventListener('toggle', (e) => this._onMenuToggle(e), true);
    root.addEventListener('keydown', (e) => { if (e.key === 'Escape') this._closeMenus(); });
    this._observe();
    this._renderControls();
  }

  _observe() {
    this._ro = new ResizeObserver(() => {
      if (!this._plot) return;
      if (this._isNarrow() !== this._drawnNarrow) { this._draw(); return; }
      this._plot.setSize({ width: this._chart.clientWidth, height: CHART_HEIGHT });
    });
    this._ro.observe(this._chart);
  }

  _onClick(e) {
    const el = e.target.closest('[data-act]');
    if (!el) return;
    const { act, id } = el.dataset;
    if (act === 'toggle') this._sel.has(id) ? this._sel.delete(id) : this._sel.add(id);
    if (act === 'group-on' || act === 'group-off') this._setGroup(id, act === 'group-on');
    if (act === 'all') this._available().forEach((s) => this._sel.add(s.id));
    if (act === 'none') this._sel.clear();
    if (act === 'reset') this._sel = new Set(DEFAULT_ON);
    if (act === 'scale') this._scale = id;
    if (act === 'range') this._range = RANGES.find((r) => r.key === id);
    this._save();
    this._renderControls();
    if (act === 'range') { this._load(); return; }
    this._draw();
  }

  _onCheck(e) {
    const { id } = e.target.dataset;
    if (!id) return;
    e.target.checked ? this._sel.add(id) : this._sel.delete(id);
    this._save();
    this._renderControls();
    this._draw();
  }

  _setGroup(name, on) {
    this._available().filter((s) => s.group === name).forEach((s) => (on ? this._sel.add(s.id) : this._sel.delete(s.id)));
  }

  // One menu open at a time; a menu that would overflow the card opens leftwards.
  _onMenuToggle(e) {
    const d = e.target;
    if (!d.matches?.('details.dd')) return;
    if (!d.open) { if (this._openGroup === d.dataset.group) this._openGroup = null; return; }
    this._openGroup = d.dataset.group;
    this.shadowRoot.querySelectorAll('details.dd[open]').forEach((o) => { if (o !== d) o.open = false; });
    const menu = d.querySelector('.menu');
    menu.classList.remove('flip');
    if (menu.getBoundingClientRect().right > this.shadowRoot.querySelector('ha-card').getBoundingClientRect().right) menu.classList.add('flip');
  }

  _closeMenus() {
    this._openGroup = null;
    this.shadowRoot?.querySelectorAll('details.dd[open]').forEach((o) => { o.open = false; });
  }

  _available() { return SERIES.filter((s) => this._hass.states[s.id]); }

  _unit(id) {
    if (id.startsWith('binary_sensor.')) return 'on/off';
    return this._hass.states[id]?.attributes.unit_of_measurement || '';
  }

  _renderControls() {
    const sr = this.shadowRoot;
    sr.querySelector('[data-role="range"]').innerHTML = RANGES.map((r) =>
      `<button data-act="range" data-id="${r.key}" aria-pressed="${r === this._range}">${r.key}</button>`).join('');
    sr.querySelector('[data-role="scale"]').innerHTML = [['real', 'Real units'], ['norm', 'Normalized']].map(([k, l]) =>
      `<button data-act="scale" data-id="${k}" aria-pressed="${this._scale === k}">${l}</button>`).join('');
    const dark = !!this._hass.themes?.darkMode;
    const avail = new Set(this._available().map((s) => s.id));
    sr.querySelector('.pickers').innerHTML = pickerHtml({
      avail, sel: this._sel, dark, openGroup: this._openGroup, unitOf: (id) => this._unit(id),
    });
    sr.querySelector('.legend').innerHTML = legendHtml(this._available().filter((s) => this._sel.has(s.id)), dark);
  }

  async _load() {
    const ids = this._available().map((s) => s.id);
    try {
      this._now = Date.now();
      this._points = await fetchRange(this._hass, ids, this._range, this._now);
      this._draw();
    } catch (err) {
      this._message(`Could not load history: ${err.message || err.code || err}`);
    }
  }

  _message(text) {
    this._plot?.destroy();
    this._plot = null;
    this._chart.innerHTML = `<div class="msg">${text}</div>`;
  }

  _zoomed() {
    const u = this._plot;
    return !!u && u.data[0].length > 1 && (u.scales.x.min > u.data[0][0] + 1 || u.scales.x.max < u.data[0].at(-1) - 1);
  }

  _draw() {
    if (!this._points) return;
    const vis = this._available().filter((s) => this._sel.has(s.id));
    if (!vis.length) { this._message('No parameters selected — pick some above.'); this._setHint(''); return; }
    const ids = vis.map((s) => s.id);
    const units = ids.map((id) => this._unit(id));
    const unitCount = new Set(units).size;
    const norm = this._scale === 'norm';
    const { x, columns } = align(this._points, ids, this._now);
    this._view = { vis, units, x, columns };
    const tail = 'Hover for values, drag to zoom, double-click to reset.';
    this._setHint(norm
      ? `Each line is scaled 0–100 % of its own range in this window; values shown are real. ${tail}`
      : unitCount > 1
        ? `${unitCount} units, each on its own axis${this._isNarrow() && unitCount > MAX_AXES_NARROW ? ` (${MAX_AXES_NARROW} drawn on narrow screens)` : ' (alternating left/right)'}. Line crossings mean nothing across units. ${tail}`
        : `All in ${units[0] || 'the same unit'}. ${tail}`);
    this._plot?.destroy();
    this._chart.innerHTML = '';
    this._drawnNarrow = this._isNarrow();
    // Normalized: clamp a fixed-range series first, so a spike does not squash the rest of its line.
    const clamp = (col, r) => (r ? col.map((v) => (v == null ? v : Math.min(Math.max(v, r[0]), r[1]))) : col);
    const shown = norm ? columns.map((c, k) => normalize(clamp(c, vis[k].range))) : columns;
    this._plot = new uPlot(this._opts(vis, units, norm), [x, ...shown], this._chart);
    this._showValues(null);
  }

  _isNarrow() { return this._chart.clientWidth < NARROW_PX; }

  _setHint(text) { this.shadowRoot.querySelector('.hint').textContent = text; }

  _opts(vis, units, norm) {
    const cs = getComputedStyle(this);
    const text = cs.getPropertyValue('--secondary-text-color').trim() || '#888';
    const grid = cs.getPropertyValue('--divider-color').trim() || 'rgba(127,127,127,.2)';
    const dark = !!this._hass.themes?.darkMode;
    const stepped = uPlot.paths.stepped({ align: 1 });
    const axis = { stroke: text, grid: { stroke: grid, width: 1 }, ticks: { stroke: grid, width: 1 } };
    const { scales, axes, scaleOf } = norm ? this._normScales(axis) : this._unitScales(vis, units, axis);
    return {
      width: this._chart.clientWidth,
      height: CHART_HEIGHT,
      legend: { show: false },
      cursor: { drag: { x: true, y: false }, points: { size: 8 } },
      scales: { x: { time: true }, ...scales },
      series: [{}, ...vis.map((s, k) => ({
        label: s.name, stroke: colorFor(s, dark), width: 2, dash: s.dash, points: { show: false }, scale: scaleOf(k),
        paths: this._range.stats && s.id.startsWith('sensor.') ? undefined : stepped,
      }))],
      axes: [axis, ...axes],
      hooks: { setCursor: [(u) => this._showValues(u.cursor.idx)] },
      plugins: [tooltipPlugin((i) => this._describe(i))],
    };
  }

  _normScales(axis) {
    return {
      scales: { y: { range: [-2, 102] } },
      axes: [{ ...axis, scale: 'y', label: '% of range', size: 60, values: (u, t) => t.map((v) => `${v}%`) }],
      scaleOf: () => 'y',
    };
  }

  // One scale and one axis per unit; axes alternate left/right, only the first draws grid lines.
  _unitScales(vis, units, axis) {
    const order = [...new Set(units)];
    const narrow = this._isNarrow();
    const key = (unit) => `u${order.indexOf(unit)}`;
    const scales = {};
    const axes = order.map((unit, i) => {
      const binary = unit === 'on/off';
      const fixed = vis.find((s, k) => units[k] === unit && s.range)?.range;
      scales[key(unit)] = binary ? { range: [-0.1, 1.1] } : fixed ? { range: fixed } : { auto: true };
      const label = unit || vis.filter((s, k) => units[k] === unit).map((s) => s.name).join(', ');
      return {
        ...axis, scale: key(unit), label, side: i % 2 ? 1 : 3, size: narrow ? 44 : 52, labelSize: 18,
        show: !narrow || i < MAX_AXES_NARROW,
        grid: i ? { show: false } : axis.grid,
        values: binary ? (u, t) => t.map((v) => (v === 1 ? 'on' : v === 0 ? 'off' : '')) : undefined,
      };
    });
    return { scales, axes, scaleOf: (k) => key(units[k]) };
  }

  _showValues(idx) {
    const v = this._view;
    if (!v) return;
    const i = idx ?? v.x.length - 1;
    const sr = this.shadowRoot;
    v.vis.forEach((s, k) => {
      const el = sr.querySelector(`[data-val="${s.id}"]`);
      const val = v.columns[k][i];
      if (el) el.textContent = val == null ? '–' : this._fmt(val, v.units[k]);
    });
    sr.querySelector('.time').textContent = idx == null ? 'latest' : new Date(v.x[i] * 1000).toLocaleString();
  }

  _describe(i) {
    const v = this._view;
    const dark = !!this._hass.themes?.darkMode;
    return {
      time: new Date(v.x[i] * 1000).toLocaleString(),
      rows: v.vis.map((s, k) => ({
        name: s.name, color: colorFor(s, dark), dash: s.dash.join(' '),
        value: v.columns[k][i] == null ? '–' : this._fmt(v.columns[k][i], v.units[k]),
      })),
    };
  }

  _fmt(val, unit) {
    if (unit === 'on/off') return val ? 'on' : 'off';
    const digits = Math.abs(val) >= 100 ? 0 : Math.abs(val) >= 10 ? 1 : 2;
    return `${val.toFixed(digits)}${unit ? ` ${unit}` : ''}`;
  }
}

customElements.define('hp-compare-card', HpCompareCard);
window.customCards = window.customCards || [];
window.customCards.push({ type: 'hp-compare-card', name: 'Heat pump compare', description: 'Toggleable full-width comparison chart' });
