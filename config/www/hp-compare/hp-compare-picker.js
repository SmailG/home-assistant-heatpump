// Markup for the category dropdowns (checkbox lists) and the legend above the chart.
const V = new URL(import.meta.url).search; // same ?v= as the card, so both share one module instance
const { GROUPS, SERIES, colorFor } = await import(`./hp-compare-series.js${V}`);

export function swatch(color, dash, width = 18) {
  return `<svg width="${width}" height="6" aria-hidden="true"><line x1="0" y1="3" x2="${width}" y2="3" stroke="${color}"
    stroke-width="2.5" stroke-dasharray="${dash.join(' ')}"/></svg>`;
}

const CHEVRON = '<svg class="chev" width="10" height="6" viewBox="0 0 10 6" aria-hidden="true"><path d="M1 1l4 4 4-4" fill="none" stroke="currentColor" stroke-width="1.5"/></svg>';

// One <details> dropdown per category; `openGroup` keeps a menu open across re-renders.
export function pickerHtml({ avail, sel, dark, openGroup, unitOf }) {
  return GROUPS.map((g) => {
    const items = SERIES.filter((s) => s.group === g.name && avail.has(s.id));
    if (!items.length) return '';
    const on = items.filter((s) => sel.has(s.id)).length;
    const options = items.map((s) => `<label class="opt"><input type="checkbox" data-id="${s.id}" ${sel.has(s.id) ? 'checked' : ''}>
      ${swatch(colorFor(s, dark), s.dash)}<span>${s.name}</span><span class="unit">${unitOf(s.id)}</span></label>`).join('');
    return `<details class="dd" data-group="${g.name}" ${openGroup === g.name ? 'open' : ''}>
      <summary>${g.name}<span class="cnt${on ? ' on' : ''}">${on}/${items.length}</span>${CHEVRON}</summary>
      <div class="menu"><div class="mhead"><span>${g.name}</span>
        <button class="lnk" data-act="group-on" data-id="${g.name}">All</button>
        <button class="lnk" data-act="group-off" data-id="${g.name}">None</button></div>${options}</div></details>`;
  }).join('');
}

// Visible series only; clicking an entry hides it.
export function legendHtml(vis, dark) {
  return vis.map((s) => `<button class="leg" data-act="toggle" data-id="${s.id}" title="Hide ${s.name}">
    ${swatch(colorFor(s, dark), s.dash)}<span>${s.name}</span><span class="val" data-val="${s.id}"></span><span class="x">×</span></button>`).join('');
}
