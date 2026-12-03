// Hover tooltip for the comparison chart, as a uPlot plugin.
// `describe(idx)` returns { time, rows: [{ name, value, color, dash }] } for a data index.

const OFFSET = 14; // px between cursor and tooltip
const TWO_COLUMNS_FROM = 12; // rows

function swatch(color, dash) {
  return `<svg width="16" height="6" aria-hidden="true"><line x1="0" y1="3" x2="16" y2="3" stroke="${color}"
    stroke-width="2.5" stroke-dasharray="${dash}"/></svg>`;
}

function place(tip, u) {
  const { left, top } = u.cursor;
  const w = tip.offsetWidth;
  const h = tip.offsetHeight;
  const W = u.over.clientWidth;
  const H = u.over.clientHeight;
  const x = left + OFFSET + w > W ? Math.max(0, left - OFFSET - w) : left + OFFSET;
  const y = Math.max(0, Math.min(top + OFFSET, H - h));
  tip.style.transform = `translate(${x}px, ${y}px)`;
}

export function tooltipPlugin(describe) {
  let tip;
  return {
    hooks: {
      init: (u) => {
        tip = document.createElement('div');
        tip.className = 'tip';
        tip.hidden = true;
        u.over.appendChild(tip);
        u.over.addEventListener('mouseleave', () => { tip.hidden = true; });
      },
      setCursor: (u) => {
        const { idx, left } = u.cursor;
        if (idx == null || left == null || left < 0) { tip.hidden = true; return; }
        const { time, rows } = describe(idx);
        tip.classList.toggle('two', rows.length >= TWO_COLUMNS_FROM);
        tip.innerHTML = `<div class="tt">${time}</div><div class="rows">${rows.map((r) =>
          `<div class="tr">${swatch(r.color, r.dash)}<span class="tn">${r.name}</span><span class="tv">${r.value}</span></div>`,
        ).join('')}</div>`;
        tip.hidden = false;
        place(tip, u);
      },
    },
  };
}
