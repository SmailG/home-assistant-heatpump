# Name the mechanism before moving a setting

Owner rule (2026-12-09 02:06), after a week of valve and frequency steps taken against the machine's own physics (findings 12-09 02:20).
Applies to every session: a setting is proposed in chat, so this rule has no `paths`.

- **Before any parameter step, write which side of the cycle loses and by how much**, from the per-phase table (`hp_analyse.py hydro`: Te, coil,
  coil − Te, superheat, discharge, outlet, return, fan, flow, by boost / descent / pinned / off). A proposal that names only a symptom (cycling,
  a long boost, a long descent) is not ready.
- **A phase is judged by its efficiency, never by its length**, and a setting is judged on the same phase's lift-normalised efficiency (`hydro` ofid) across settings, because the phases run against different water. Across phases ofid is biased (a fixed 2 K condenser approach, heat stored in the shell early in a run), so a phase ranking by ofid is a hypothesis until those are measured (12-16). The boost is a quarter of the heat at P01 4; a longer boost at the floor's
  efficiency costs nothing. "Shorten it" is only right once "make it efficient" has been tried and measured.
- **The judge of a boost-side change is lift-normalised** (`cycle` per run, `boost` pairs at the same probe ± 1 K and return ± 2 K, boost COP
  against pinned COP in the same window), never raw COP across different nights. Exception: a boost-speed step works through lower lift, which that figure removes; judge it on `window` el/heat and starts/h at matched probe.
- **One lever per side.** Evaporator feed: initial opening (A14–A21), band target superheat (A02–A09), valve period (A01). Air side: the fan
  table (D03–D08). Compressor speed: R08 / R09 for the boost, R12 for the floor. Condenser: the pump (≤ 1 %). A change on one side is read on
  that side's temperatures first (Te and coil − Te for the valve; fan rpm and Te for the fan; Hz and discharge for the compressor).
- **A mode write is not a frequency write.** Silent lowered the fan with the speed (594 against 718 rpm at the same Hz). Compare settings only
  when every other side is held (`hydro` shows whether it was).
- **The floor's lower limit sets the pinned superheat; the boost's evaporator temperature is set by the heat flux, not by the valve.** Raising
  the band target adds no floor margin (findings 12-08 16:50); the initial opening (188 to 290 held) and the fan (D06 70 → 80) do not move the
  boost's Te (findings 12-09 02:45, reference doc § Display factory menu, fan paragraph). The boost's speed setting is frequency points 9 / 10 (R08 / R09); the boost's Te is lower by its superheat (the gas leaves the coil 2–3 K under the air in every state, `gap` p-gas, 12-16) plus about 1 K from the speed, and what sets the boost's superheat (5–6 K against the floor's 2–3) is open: inside one run-age bin it is flat across valve positions (`gap --age`, 12-16), the speed and the fan do not move it, nor does the band target (4.7 K at a 7 K target against 5.6 to 5.9 at 6 K on bus rows, findings 12-17 00:14); most of it is the start transient (12-17 00:18); a lower band target is a controlled single-night test with the open-valve rule armed, never a standing change, and "speed" in a boost sentence always means the compressor's frequency point, never the fan or the circulation pump (reference doc § What is normal now, 12-16).
- **The curve target is a setpoint; the house answers to the water mean and the compressor to the outlet.** The pump controls on the return
  between target − P01 − 1 and target + 2, so the hourly inlet mean sits 2–3 K under the curve (`room` column target-inlet) and the radiators
  run at (inlet + outlet) / 2 (`room` water mean); the COP follows the outlet the kWh were spent against (`window` outlet C). A hysteresis
  (P01) change moves the target relative to that mean, not the mean the house needs, so a lower target bought with a narrower band is the
  same water renamed, plus more starts; a flow change moves the split (4 K at 1.83 m³/h and 6.3 kW; 3.5 K at the circuit's 2.07 maximum),
  worth about half a percent of COP. Only a room term, the radiator side or the room setpoint change the slope (findings 12-16 07:3x).
- **An initial opening's lever is the time to the valve limit, not the boost's evaporator temperature.** A run whose floor phase is shorter than the
  valve's closing time from its opening never reaches the pinned state and spends the floor as an open-valve descent (band 02 at 260: 0 pinned
  samples at probe 4–7, 2 in 351 at probe 2–4, against 38 % pinned for band 03 at 200 at the same probe; findings 12-16). Judge an opening step by
  `hydro --by opening` pinned share and `bands` of ideal at matched probe.
- **A reference must itself be efficient.** The 70 / 75 Hz boost is inefficient by construction at every setting including factory; compare a
  boost change against the floor's lift-normalised efficiency at the same probe, not against another 70 Hz boost.
- **When two settings changed on one day, each is judged on the group the other did not touch** (12-16: band 01 as the speed step's control).

What triggered this: `docs/heatpump_findings_2026-12-04_cycling.md` entries 2026-12-09 02:10 (the boost's evaporator loss), 02:20 (the steps
taken without naming it) and 02:45 (the valve is not the lever; the 70 Hz boost is no reference).
