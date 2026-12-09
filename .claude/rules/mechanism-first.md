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
- **The floor's lower limit sets the pinned superheat; the band target sets the boost's.** Raising the target does not add a floor margin
  (findings 12-08 16:50); lowering it opens the boost's valve.

What triggered this: `docs/heatpump_findings_2026-12-04_cycling.md` entries 2026-12-09 02:10 (the boost's evaporator loss) and 02:20 (the
steps taken against it).
