// Shadow-DOM styles for <hp-compare-card>; colours come from the HA theme variables.

export function cardStyles(chartHeight) {
  return `
:host { display:block; }
ha-card { padding:12px 16px 16px; }
.bar { display:flex; flex-wrap:wrap; gap:8px; align-items:center; margin-bottom:10px; }
.bar .title { font-size:16px; font-weight:500; margin-right:auto; color:var(--primary-text-color); }
.seg { display:inline-flex; border:1px solid var(--divider-color); border-radius:8px; overflow:hidden; }
.seg button, .btn { background:none; border:0; padding:5px 10px; font:inherit; font-size:13px;
  color:var(--primary-text-color); cursor:pointer; }
.seg button + button { border-left:1px solid var(--divider-color); }
.seg button[aria-pressed="true"] { background:var(--primary-color); color:var(--text-primary-color, #fff); }
.btn { border:1px solid var(--divider-color); border-radius:8px; }
.pickers { display:flex; flex-wrap:wrap; gap:8px; margin-bottom:10px; }
.dd { position:relative; }
.dd summary { list-style:none; display:inline-flex; align-items:center; gap:6px; padding:5px 10px; font-size:13px;
  border:1px solid var(--divider-color); border-radius:8px; cursor:pointer; user-select:none; color:var(--primary-text-color); }
.dd summary::-webkit-details-marker { display:none; }
.dd[open] summary { border-color:var(--primary-color); }
.cnt { font-size:11px; padding:1px 6px; border-radius:10px; color:var(--secondary-text-color);
  background:var(--secondary-background-color, rgba(127,127,127,.15)); }
.cnt.on { background:var(--primary-color); color:var(--text-primary-color, #fff); }
.chev { color:var(--secondary-text-color); transition:transform .15s; }
.dd[open] .chev { transform:rotate(180deg); }
.menu { position:absolute; top:calc(100% + 4px); left:0; z-index:10; min-width:240px; max-height:360px; overflow:auto;
  padding:6px; border-radius:10px; background:var(--card-background-color, #1c1c1c); border:1px solid var(--divider-color);
  box-shadow:0 8px 24px rgba(0,0,0,.35); }
.menu.flip { left:auto; right:0; }
.mhead { display:flex; align-items:center; gap:10px; padding:2px 6px 6px; margin-bottom:4px; font-size:12px;
  color:var(--secondary-text-color); border-bottom:1px solid var(--divider-color); }
.mhead span { margin-right:auto; font-weight:600; text-transform:uppercase; letter-spacing:.04em; }
.lnk { background:none; border:0; padding:2px; font:inherit; font-size:12px; color:var(--primary-color); cursor:pointer; }
.opt { display:flex; align-items:center; gap:8px; padding:6px; border-radius:6px; font-size:13px; cursor:pointer;
  color:var(--primary-text-color); }
.opt:hover { background:var(--secondary-background-color, rgba(127,127,127,.12)); }
.opt input { margin:0; width:16px; height:16px; accent-color:var(--primary-color); }
.opt .unit { margin-left:auto; padding-left:12px; font-size:12px; color:var(--secondary-text-color); }
.legend { display:flex; flex-wrap:wrap; gap:2px 12px; margin:6px 0 2px; min-height:24px; }
.leg { display:inline-flex; align-items:center; gap:6px; padding:2px 6px; border:0; border-radius:6px; background:none;
  font:inherit; font-size:12px; color:var(--primary-text-color); cursor:pointer; }
.leg:hover { background:var(--secondary-background-color, rgba(127,127,127,.12)); }
.leg .val { color:var(--secondary-text-color); font-variant-numeric:tabular-nums; }
.leg .x { color:var(--secondary-text-color); visibility:hidden; }
.leg:hover .x { visibility:visible; }
.meta { display:flex; justify-content:space-between; font-size:12px; color:var(--secondary-text-color); min-height:16px; }
.chart { width:100%; min-height:${chartHeight}px; position:relative; }
.tip { position:absolute; left:0; top:0; z-index:5; pointer-events:none; padding:8px 10px; border-radius:8px;
  background:var(--card-background-color, #1c1c1c); border:1px solid var(--divider-color);
  box-shadow:0 4px 12px rgba(0,0,0,.25); font-size:12px; color:var(--primary-text-color); white-space:nowrap; }
.tip .tt { color:var(--secondary-text-color); margin-bottom:4px; }
.tip.two .rows { display:grid; grid-template-columns:auto auto; column-gap:16px; }
.tip .tr { display:flex; align-items:center; gap:6px; line-height:18px; }
.tip .tv { margin-left:auto; padding-left:12px; font-variant-numeric:tabular-nums; font-weight:500; }
.msg { position:absolute; inset:0; display:flex; align-items:center; justify-content:center; color:var(--secondary-text-color); }
`;
}
