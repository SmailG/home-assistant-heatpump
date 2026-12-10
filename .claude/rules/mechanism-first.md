# Name the mechanism before moving a setting

Owner rule (2026-12-09 02:06), after a week of valve and frequency steps taken against the machine's own physics (findings 12-09 02:20).
Applies to every session: a setting is proposed in chat, so this rule has no `paths`.

- **Before any parameter step, write which side of the cycle loses and by how much**, from the per-phase table (`hp_analyse.py hydro`: Te, coil,
  coil − Te, superheat, discharge, outlet, return, fan, flow, by boost / descent / pinned / off). A proposal that names only a symptom (cycling,
  a long boost, a long descent) is not ready.
- **A phase is judged by its efficiency, never by its length.** The boost is a quarter of the heat at P01 4; a longer boost at the floor's
  efficiency costs nothing. "Shorten it" is only right once "make it efficient" has been tried and measured.
- **The judge of a boost-side change is lift-normalised** (`cycle` per run, `boost` pairs at the same probe ± 1 K and return ± 2 K, boost COP
  against pinned COP in the same window), never raw COP across different nights.
- **One lever per side.** Evaporator feed: initial opening (A14–A21), band target superheat (A03–A10), valve period (A01). Air side: the fan
  table (D03–D08). Compressor speed: R08 / R09 for the boost, R12 for the floor. Condenser: the pump (≤ 1 %). A change on one side is read on
  that side's temperatures first (Te and coil − Te for the valve; fan rpm and Te for the fan; Hz and discharge for the compressor).
- **A mode write is not a frequency write.** Silent lowered the fan with the speed (594 against 718 rpm at the same Hz). Compare settings only
  when every other side is held (`hydro` shows whether it was).
- **The floor's lower limit sets the pinned superheat; the boost's evaporator temperature is set by the heat flux, not by the valve.** Raising
  the band target adds no floor margin (findings 12-08 16:50); the initial opening (188 to 290 held) and the fan (D06 70 → 80) do not move the
  boost's Te (findings 12-09 02:45, reference doc § Display factory menu, fan paragraph). The boost's lever is the compressor speed (R08 / R09).
- **A reference must itself be efficient.** The 70 / 75 Hz boost is inefficient by construction at every setting including factory; compare a
  boost change against the floor's lift-normalised efficiency at the same probe, not against another 70 Hz boost.

What triggered this: `docs/heatpump_findings_2026-12-04_cycling.md` entries 2026-12-09 02:10 (the boost's evaporator loss), 02:20 (the steps
taken without naming it) and 02:45 (the valve is not the lever; the 70 Hz boost is no reference).
