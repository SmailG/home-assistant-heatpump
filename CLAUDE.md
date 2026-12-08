# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

Home Assistant for a **Power World PW060-DKZLRS-E** R290 air-to-water heat pump (nameplate factory code
PD60-CRL-DC-E), heating radiators with no buffer tank, read and controlled through the Tuya cloud. Everything that runs lives on the **Odroid**,
not in this folder:

- Host: `ssh odroid`, HA install `/srv/nvme/docker-apps/homeassistant/` (`compose.yml`, `config/`).
- UI: `http://10.121.16.152:8123` (dashboard `/heat-pump/0`), over ZeroTier only.
- This repo (private, `SmailG/home-assistant-heatpump`) tracks a copy of that install: `compose.yml` and
  `config/` minus secrets, runtime state (`.storage/`, database, logs), stock blueprints and the third-party
  `xtend_tuya` (v4.5.4, github.com/azerty9971/xtend_tuya). Paths below are the same in the repo and on the Odroid.
- **The Odroid is what runs; the repo follows it.** Start with `tools/sync_from_odroid.sh` (pulls the live files,
  excluding secrets at the source) and commit whatever it shows. Edit in the repo, push the file to the Odroid,
  verify there, then commit. `private/` (git-ignored, Mac only) holds the Tuya diagnostics exports, which
  contain the pump's local key. Never copy `secrets.yaml` or `.storage/` into the repo: `.gitignore` alone does not
  stop rsync, which is why the script carries its own exclude list.

## Start here

| To … | Read |
|---|---|
| Know the pump: manuals, settings with live values and Tuya positions, factory parameters, faults | `config/heatpump_manuals_and_parameters.md` (the reference doc; has its own routing table) |
| Judge whether a reading is normal now (cycle pattern, pump flow, "looks broken, isn't"); see what is open | same doc, § What is normal now and § Open |
| Decode the raw Tuya data points (DP 101 / 140, thing model, what is writable) | `config/heatpump_dp_map.md` |
| The board's Modbus RTU register map (names every factory parameter with its display code; the local-bus option) | `config/heatpump_modbus_protocol_CC1010B_v1.0.pdf` and the reference doc § Modbus protocol |
| Tuya device identity, local mode, cloud project, host and network setup, the Mac rollback copy | `config/heatpump_tuya_device_and_hosting.md` |
| Change the "Compare parameters" chart card | `config/www/hp-compare/README.md` |
| How the pump cycles and modulates (48 h analysis, settings test, what to try) | `config/heatpump_findings_2026-12-04_cycling.md` |
| The settings to run, the rollout state (steps 1–5 done 2026-12-04; step 7 factory steps: F2 judged 12-07 18:55: safe, no shown whole-day gain, course change recommended, findings 18:55; still pending: step 6, judging from 12-05; step 2's schedule check at 15:45 / 18:40 / 00:00 passed, findings 12-07 17:10) and the metric that judges each change | `config/heatpump_configuration_plan_2026-12-04.md` |
| What could still be optimised, with a verdict per item and what would change it; where the datasheet figures come from; the capacity shortfall against the table (item 15) | `config/heatpump_potential_optimisations.md` (tracker) |
| What was asked of the manufacturer (four questions, sent 2026-12-04; one consolidated follow-up on the capacity shortfall and the floor, drafted, not sent) | `config/powerworld_email_2026-12-04.md` |
| Write one user parameter (DP 118) from outside HA, with read-back | `tools/param_write.py` (command under § Commands) |
| See the parameter values as first read | `config/heatpump_params_snapshot_2026-12-03.json` |

`config/heatpump_manual_params.md` is the older German-manual transcription, superseded (banner at its top).

## Architecture

Data path, `config/custom_components/pw_heatpump/`:

1. **Live readings (push).** The core HA `tuya` integration keeps an MQ connection to Tuya. `__init__.py` attaches
   a listener to that MQ every 30 s (it is recreated on token refresh), keeps every DP in `hass.data["pw_heatpump"]["raw"]`,
   and decodes DPs ≥ 100 that are base64 big-endian int32 arrays into `dp<N>` lists. `sensor.py` maps
   (DP, index, scale) to entities. Logging never depends on the OpenAPI credentials.
2. **Settings (poll).** With `access_id`/`access_secret` (from `secrets.yaml`), `api.py` (a minimal Tuya OpenAPI client,
   simple mode) reads the device shadow every 15 min, which fills DPs the MQ only pushes on change.
3. **Controls (write).** `select.py` writes DP 2 (frequency mode) and DP 5 (work mode) directly. `number.py` sets
   P01, P03–P05, P23 and P24, and `switch.py` P22, by rewriting **DP 118** (`parameter_group_1`, indexes 0, 2–4, 11–13):
   read the array, change one index, send the whole array, as the Smart Life app does. The pump ignores writes to
   DP 110–112 although the cloud reports success. `control.py` re-reads the shadow 6 s after every write.
4. **Derived values.** `configuration.yaml` adds template sensors (superheat, approach, compressor running, COP today,
   the curve's computed target, indoor − outdoor), Riemann integrals of power, heat and degree-hours, daily utility
   meters, electricity per degree-day and history_stats. `heatpump_automations.yaml` (included as `automation heatpump:`)
   holds the fault/short-cycling notification and the outdoor-temperature mode switch (Power below −9 °C).
5. **Dashboard.** `heatpump_dashboard.yaml` (YAML-mode Lovelace) plus the custom card `www/hp-compare/` (uPlot,
   per-user state via `frontend/set_user_data`), loaded as a resource in `configuration.yaml`.

`custom_components/xtend_tuya` is installed with a config entry, but its OpenAPI login fails (code 1106) and
nothing here needs it.

## Commands

```bash
# Bring the repo up to date with the Odroid (always first)
tools/sync_from_odroid.sh

# Deploy one edited or new file. Do it before the next sync: the sync mirrors config/ with --delete,
# so a new repo file not yet on the Odroid is removed.
scp config/<file> odroid:/srv/nvme/docker-apps/homeassistant/config/<file>

# Validate configuration (no errors printed after "Testing configuration" = valid)
ssh odroid 'docker exec homeassistant python -m homeassistant --script check_config -c /config'

# Apply a change to Python or configuration.yaml
ssh odroid 'docker restart homeassistant'
ssh odroid 'tail -50 /srv/nvme/docker-apps/homeassistant/config/home-assistant.log'
# expect "attached to tuya MQ" with today's timestamp, about 20–60 s after start. The previous run's log is .log.1.

# Read the pump's parameter groups (DP 118–124, 126), read-only; credentials stay in the container
ssh odroid 'docker exec -i homeassistant python3 - [parameter_group_N ...]' < tools/shadow_read.py

# Every operating figure (runs, phases, defrosts, daily) comes from this tool; FROM/TO in CET. Run selftest first.
python3 -I tools/hp_analyse.py selftest && python3 -I tools/hp_analyse.py runs "2026-12-07 12:00" "2026-12-07 18:00"
# subcommands: runs | phases [--by day] | defrosts | daily | window | raw | live-controls; --cache reuses a pull
# `window FROM TO` (FROM/TO at run starts) = kWh electricity per kWh heat over whole runs, boost and off periods included: the figure that
# compares two settings (findings 12-07 19:45). Phase medians cannot, because the phases' shares differ by setting.

# Write ONE parameter value with read-back and a whole-set diff (prints before / sent / after, which index moved,
# and "other groups: no change" or SIDE EFFECTS)
ssh odroid 'docker exec -i homeassistant python3 - parameter_group_1 <index> <value>' < tools/param_write.py
```

- **Card or dashboard edits need no restart.** For `www/hp-compare/*`, bump `?v=N` on the resource URL in
  `configuration.yaml` and call the `lovelace.reload_resources` service. `/local` is cached for 31 days, and every
  card module imports the others with that same `?v=`.
- **Rollback is git**: commit the synced state before editing. Older `.bak-YYYYMMDD` copies and
  `backup-pw_heatpump-20261203/` stay on the Odroid only (not synced).
- **History and statistics** are read from a browser tab on the HA UI through the frontend socket (`hass.callWS`:
  `history/history_during_period`, `recorder/statistics_during_period`). The recorder starts 2026-12-02 and keeps 60 days.
- There are no tests or linters. A change is verified on the live system: config check, restart, log, then the
  entity state or a shadow read.

## Rules that are easy to break

- **One HA instance only.** The Tuya session tokens are shared. The stopped Mac copy (`~/docker-apps/homeassistant`)
  is a rollback until about 2026-12-09 and must not start while the Odroid one runs.
- **Never touch reset.** Never expose or write DP 125 (`reset`, factory defaults). Never press "Reset" in the app's
  Factory Parameters, nor "Factory data reset" on the display.
- **Every write is followed by a whole-set diff** (owner rule, 2026-12-04 22:30). `tools/param_write.py` snapshots all
  parameter groups (DP 118–124, 126) before the write and again after it, and prints every index that moved outside the
  target as `SIDE EFFECTS`; a write made any other way (the display, the app) is followed by a full shadow read diffed
  against the last snapshot. A side effect is reported before anything else is written. Why: a cloud write to DP 124[17]
  silently set DP 124[1] (B63) from 5 to 16 on 2026-12-04 and was only noticed hours later.
- **Test a write by change, read back, restore.** A write of the same value cannot fail, so it proves nothing.
  Changing one setting and seeing which array index moves is also how Tuya positions get confirmed
  (P18 → DP 118[7] was confirmed this way). **Never write a factory group (DP 119–126) from outside, except a test the owner asked for on a DP 119–123 index, with the whole-set diff** (2026-12-04 22:35 to 12-07 12:18: DP 120[2], 121[4], 121[19], 122[0], 122[15–17], 123[3], each with the whole-set diff: no side effect; DP 124 writes always have one). Every cloud write to DP 124
  (2026-12-04 11:45 for [17], reproduced 12:50) sets [1] from 5 to 16 whatever the array carries, and neither the API nor
  the app can set it back; only the unit's display can (B63). Detail: findings file, entries of 12:15 and 13:00. `tools/param_write.py` stays for DP 118 (user
  parameters). A factory change otherwise goes through the display's Factory parameters menu, which works with the unit running (the
  app's needs it off); the fan table D03–D08 is display-only. Never touch its "data reset" button. Factory parameters take effect without a restart (DP 124[17], 2026-12-04).
- **Factory parameters** open with password **4180** (Smart Life app → Factory Parameters; the display's factory menu is
  password-protected too; the same code, confirmed at the display 2026-12-04).
  The app lists DP 119[2] through DP 126 in Tuya order. Valve openings (EEV steps) are stored at **half** the
  displayed value.
  **The app's / shadow's copy of DP 119–124 equals the controller** (every display value with an app counterpart matched,
  groups A, B, C, D, F, R, 2026-12-04; one photo-read ambiguity at A05/A06); only DP 126 reads zeros against the display's pressure limits. The live values are in the state bullet below.
- **Current state, 2026-12-07 22:45** (one line per topic, replaced as it changes; measurements and history: findings log, plan, tracker § The plan, rethought).
  - **Live set:** R12 35 Hz (DP 120[2], display R12; 40 factory; the 5 Hz steps are R00–R11 = 30 … 85), A33 80 (band 03 lower limit, DP 122[16]), bands 02/04 limits 80
    (122[15], 122[17]), global minimum opening 0x0061 70 (DP 123[3], labelled hot-water), A01 25 s (DP 121[4]), A17 200 (band 03 opening, DP 122[0]),
    band 02 opening 260 (121[19]), D06 70, in/out compensation −0.6 K, P23 29 (owner, 12-06), P01 3. Heating opening ladder 350, 300, 260, 200, 200, 190, 120, 100.
    Trial since 12-05 18:55 (owner's go). **No watcher runs since about 18:00 on 12-07** (the `tools/f2_trial.sh` job died with its session, log ends 17:54);
    the next write gets its own, one at a time. A33 70 gave the hottest defrost recovery, 76 no gain.
  - **A valve's lower limit is the strictest of several floors** (band limit, 0x0061): a test identifies only the binding one (80 now); a register's label is not its function.
  - **F2 judged 12-07 18:55** (findings 18:55, `hp_analyse.py`): **safe** (superheat ≤ 0 K never read in 2.3 days, pinned median 1–2 K, ≤ 1 K about half the time
    against 27 % at 40 Hz; discharge − outlet 10–11 K; no fault). **Pinned power −15…−17 % at −7…−13 % heat, COP 2.38–2.58 against 2.06 (12-03) to 2.35 (12-04) at 40 Hz,
    a day-to-day spread with no identified cause: no demonstrated COP gain**; descent COP 1.92–2.14 against 1.88; daily meter COP 2.02–2.13 against 2.03 / 1.95.
    kWh per degree-day 2.46 / 2.32 / 2.22 against 2.59 / 2.53 is **not judgeable** (one whole day, 2–4 K milder, P23 29, the probe denominator 4–6 % in the trial's favour).
    **Cycling rose:** after dark at P23 29, 1.47 starts/h and 29-min runs at opening 250, 1.67/h and 23–25 min at 220, against 1.00 and 50 min at 40 Hz on 12-04; R12 35 alone did not shorten the runs (12-05 at 250: median 45 min),
    the lower target (P23 29, mild days) and the opening steps 250 → 220 → 200 did, each cutting the descent and the run by about as much. Defrosts 0.23 per compressor-hour
    on 12-05/06 against 0.16 is three events; 12-07's 0.48 is the sunlit probe. The fallback stays R12 40.
  - **Whole-window figure (findings 12-07 20:10, `hp_analyse.py window`, checked against the day meters to 0.01 kWh):** kWh electricity per kWh heat, boost and off
    periods included, reads **0.47–0.51 at every setting tried** (40 Hz / 250: 0.484–0.510; 35 Hz / 250: 0.471–0.508 over five windows; 220: 0.467–0.491; 200: 0.468 on
    three runs). **No setting is separable from another on single windows**; a 2–3 % question needs alternating nights at the two values. The per-start cost is unmeasured.
  - **How the boost ends:** the boost runs until return = target (24 of 26 drops), so the **restart differential (P01) sets the boost's share of a run's heat**: P01 4 means
    about 15 % fewer starts with the extra kelvin heated at 70 Hz, a kWh-neutral trade; the boost is diluted by a smaller surplus at the floor, not by P01.
  - **Recommended course (owner's decision pending, findings 20:10):** no write tonight. Keep R12 35, A33 80, 0x0061 70, A01 25, A17 200 (after dark at 200: 32–36 min runs,
    1.4 starts/h, pinned superheat 1–2 K); the dark-hour check was run at 20:55 (findings 21:00): 4 runs of 32–51 min, 1.58 starts/h, superheat ≤ 0 K never, 0 defrosts, 0.459: no write. **A01 25 → 20 s is undecided**: settle it, if at
    all, by alternating nights (three at each value) judged with `window`; the same for the band 04 opening and a 60 Hz boost. **P01 3 → 4 only for fewer starts** (wear,
    defrost triggers), kWh effect unmeasured; P01 2 is about +0.5 % for 11 % more starts, P01 1 does not exist (findings 21:00); opening + A01 set the same descent length, 220 at 20 s is longer than 200 at 25 s; DP 118 write with the whole-set diff,
    judged by dark-hour starts/h and the room; the probe move before anything judged on a sunny day; band 02 at 260 observed at its first warm start; P14 5 → 6/7 (item 16)
    after the probe move; P23 29 unjudged (room 23.8 and rising on mild days).
  - **Silent cycle 21:20–22:19 judged (findings 22:45):** the 60 Hz boost ran at COP 1.76–1.82 against 1.97 at 70 Hz, the floor read 4–8 % worse at the
    same 35 Hz (fan rpm equal, cause unidentified), whole-window 0.49 against 0.454–0.461 for the Smart cycles tonight (0.494 on the short one), although
    the run was the evening's longest (59 min). One cycle; with 12-02/03 the second measurement against a lower boost maximum, none for it. Mode back to
    Smart 22:27 (`tools/mode_write.py`, DP 2 with read-back and whole-set diff). A fair test would be alternating Smart / Silent cycles from HA, owner's call.
  - **Second controlled cycle running (findings 22:55):** frequency points R08 / R09 (DP 119[18], [19]) written 70 → 60 and 75 → 65 at 22:52 by cloud with the
    whole-set diff (no side effect), to cap the Smart boost. **12-08 06:30 controlled test done (findings 05:55, 06:30):** band 04's target superheat (DP 121[9] ✔, A06) 4 → 7 K closed the valve 316 → 80 in 25 min while the compressor held 56 Hz; heat rose 5.5 → 7.4 kW at constant 4.56 kW (COP 1.2 → 1.6), superheat did not climb, the demand then fell by itself; target restored to 4 at 06:25 with the valve at 80. **Valve position, not speed, set tonight's efficiency; the superheat loop is flat in this regime and drifts open; the limit is what holds the efficient state.** Why an open valve starves the coil is unidentified (item 15, manufacturer). Frequency points 9 / 10 back at 70 / 75 since 04:46. **Bistability confirmed 06:50:** with the target back at 4 K the valve stayed at 80 through a demand rise to 47 Hz (7 kW at 3.49 kW, COP 2.0, against 6 kW at 4.1 kW open at 51–53 Hz); the branch is decided only by whether the valve is at the limit when the demand rises. Prevention candidates (owner's decision): higher cold-band target superheat (7 K closed the valve in 25 min), R12 40 on cold nights, lower curve. P23 28 on hold; the first cold night the load exceeded the 35 Hz floor (probe −6, target 48) is what exposed this; the hourly floor-to-60 Hz rise is a timed routine with a 12-04 precedent. The Smart boost is not fixed at 70: 74–75 Hz
    (point 10) appears in a minority of boosts on every day since 12-02; no 'Smart maximum' parameter exists, group D is fan only (D35 guess withdrawn).
  - **The recorder stores a state row only on change**: a watcher that waits for two equal consecutive values never fires (the 21:14 waiter, findings 22:45).
  - **The ambient probe is sun-heated when the fan is off** (8–13 K high) and drives band choice, curve target and the P14 defrost rule; the owner is moving it to the shaded intake side (findings 12-07 12:20).
  - **Defrosts are a threshold rule:** P10 45 min, P11 −3 C, P14 5 K probe − coil; 20 of 22 onsets (12-03..07) sit exactly at 5, no frost signature, humidity ruled out; 0.14–0.33
    per compressor-hour on 12-03..06, 0.48 on the warm 12-07 (findings 12-07 18:20). The sun left the probe about 13:00, not at sunset (17:25).
  - **Never attribute a change in pump behaviour to the weather without the per-day table** (probe, coil, Met.no `weather.home`): the 15:40 "weather" reading of the defrosts was wrong.
  - **A staged watcher reverts the last change first and excludes the 20 min after a defrost; one watcher at a time on the device** (two watchers each read the other's revert as a side effect, 12-05 18:23).
  - **Watcher and test logs live in `logs/`**: `config/*.log` is gitignored.
- **Figures come from `tools/hp_analyse.py` only** (owner, 2026-12-07 17:58, after several corrected numbers). Its docstring fixes the
  definitions (compressor-on sample, boost / descent / pinned against the timeline's floor and limit, defrost = compressor on + coil jump or
  valve ≥ 440, shutdown stroke excluded, 20 min post-defrost excluded, bad samples counted). Every parameter change, cloud or display, gets
  a row in `config/heatpump_param_timeline.csv` first. A surprising number is read with `raw` before it is reported. No ad-hoc analysis scripts.
- **Secrets.** `config/secrets.yaml` (mode 600) holds the Tuya project Access ID/Secret; the Mac copy is in
  Keychain service `tuya-openapi`. Never print them. `tools/shadow_read.py` loads them inside the container and
  prints only the arrays.
- **Tuya OpenAPI.**
  - Query parameters in the signed URL must be sorted by name, or Tuya answers `1004 sign invalid`.
  - The IoT Core extension expires **2027-06-02**; renew it or the controls stop (logging continues).
  - The free quota is about 80k calls per month; this setup uses about 3.7k (15-min shadow poll plus tokens),
    so keep polling slow.
- **Network.** Remote access is ZeroTier only (network `f40342c29e74f7ce`). Never route this setup through the
  COMEX WireGuard mesh or comex-central.
- **The pump's own heat, flow and COP figures have no external meter, but are cross-checked** (2026-12-04): power is about
  right against the utility's monthly figures, heat at most 10 % low against the radiator inventory, so its COP is close to real
  (`heatpump_potential_optimisations.md` item 5). Every compensation offset in the factory list
  is 0 except the in/out temperature difference, −0.6 K since 2026-12-04 11:45 (owner's decision; heat and COP figures
  before and after that moment are not comparable). One PW060 owner found the flow reading wrong against external heat meters: a
  single report, not reproduced here. Capacity is 25–30 % below the datasheet table (item 15); judge changes by kWh per degree-day.
- **COP spikes happen with the compressor stopped** (heat from the flow/return difference divided by standby
  power). The chart pins the COP axis to 1–4 for this reason.
- **Water flow follows the circulation-pump setting, not the load.** F04 = Manual, 80 % since 2026-12-04 10:29
  (1.82 m³/h); the controller applies the setting in 10 % steps (75 ran as 70). Only in Auto does the pump hold a
  5 K flow/return difference (low flow at part load).
- **Nothing in the Smart Life cloud writes to the pump any more.** The owner's cloud automations (heating target
  per outdoor step; Silent/Smart schedule among the app's Comfort Space routines) were switched off 2026-12-04
  (09:44, 09:58). A target or mode change with no HA context in the logbook now means one has come back, except the two P05 changes (45 → 48 at 12-04 17:09, 48 → 51 at 12-05 07:30): the display explains those (most likely its arrow keys, unverified), not a cloud writer (findings 12-07 17:10). The cloud-schedule check proves the writers are off: no Silent/Smart change at 15:45 / 18:40 / 00:00 after 12-03 06:15 (findings 12-07 17:10). With
  P22 on (since 09:25) the pump's target is the curve's (`sensor.heat_pump_curve_target`) and P05 (45 again since 12-07 17:50, owner at the display) is inert.
- **A backup heater is wired** (owner), and nothing here can see it: no status bit in the DP map, and the pump's
  meter does not see an externally fed heater. It needs 30 min (P27) of compressor running (technical manual), so it stays
  off in normal cycling. Its start condition and the open questions are in the reference
  doc § Settings, Live-value notes.

## Documentation conventions

`heatpump_manuals_and_parameters.md` is a reference document: it states what is true now. A correction replaces
the wrong text and is not stacked under it. Mark each claim's evidence: ✔ confirmed (a change test or the app
label), ≈ by matching defaults, ? guess. Open items needing someone at the pump go in its `## Open` section.
Screenshots and photos sit next to it in `config/` (`heatpump_nameplate_*.jpg` and the `.heic` original, `heatpump_factory_params_app_*.png`).
