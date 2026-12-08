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
| The settings to run, the rollout state (steps 1–5 done 2026-12-04; later state in § Current state and the findings log) and the metric that judges each change | `config/heatpump_configuration_plan_2026-12-04.md` |
| The per-band redesign (band map, boost COP by valve position, the per-band table, the one-write-a-night sequence; draft, owner's decision pending) | `config/heatpump_band_design_2026-12-08.md` |
| What could still be optimised, with a verdict per item and what would change it; where the datasheet figures come from; the capacity shortfall against the table (item 15) | `config/heatpump_potential_optimisations.md` (tracker) |
| What was asked of the manufacturer (four questions, sent 2026-12-04; one consolidated follow-up on the capacity shortfall and the floor, drafted, not sent) | `config/powerworld_email_2026-12-04.md` |
| Write one user parameter (DP 118) from outside HA, with read-back | `tools/param_write.py` (command under § Commands) |
| Watch a factory write and revert it on bounds (selftest, replay, history over the recorded span, Odroid-local mode) | `tools/param_watch.sh` (`a18_watch.sh` is its band 04 wrapper); checklist `.claude/skills/hp-watch/SKILL.md` |
| Wait for a run end, a start, a threshold or a fault in the recorder (proven on recorded instants) | `tools/hp_wait.sh` (`test` first) |
| Before reporting a figure, a cause or a judgement; before any write to the pump | `.claude/skills/hp-report/SKILL.md`, `.claude/skills/hp-write/SKILL.md` |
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
# subcommands: runs | phases [--by day] | defrosts | daily | window | raw | starts | boost | live-controls; --cache reuses a pull
# `starts FROM TO` = every run start with the probe and the opening 60 s after it (which band served it); `boost FROM TO` = boost COP by valve
# bucket and minutes since the last defrost onset (the figure that compares openings; pair boosts at the same probe ± 1 K and return ± 2 K).
# `window FROM TO` (FROM/TO at run starts) = kWh electricity per kWh heat over whole runs, boost and off periods included: the figure that
# compares two settings (findings 12-07 19:45). Phase medians cannot, because the phases' shares differ by setting.

# Switch the frequency mode (DP 2) with read-back and whole-set diff: smart | mute | strong
ssh odroid 'docker exec -i homeassistant python3 - mute' < tools/mode_write.py
# Power switch (DP 1) with read-back and whole-set diff: on | off (used for controlled baseline starts)
ssh odroid 'docker exec -i homeassistant python3 - off' < tools/power_write.py
# DP 1 off also stops the circulation pump (0 W instead of the off period's ~100 W): the return sensor reads a stagnant pipe and the restart
# begins at 29 Hz. Read such a start as "after a power cut", not as a natural restart.

# Staged watcher for a parameter test (generic: GROUP INDEX REVERT_STORED HOURS; a18_watch.sh = parameter_group_5 1 with LABEL=A18): run it ON THE
# ODROID, never on the Mac (the ZeroTier link dropped three times on 12-08 while the Odroid ran on; the Mac sleeps). Copy param_watch.sh (and the
# wrapper) with param_write.py and shadow_read.py to /srv/nvme/docker-apps/homeassistant/tools/ (not synced), then:
ssh odroid 'cd /srv/nvme/docker-apps/homeassistant/tools && LOCAL=1 bash param_watch.sh parameter_group_5 1 100 selftest && (LOCAL=1 LABEL=A18 nohup bash param_watch.sh parameter_group_5 1 100 24 >/dev/null 2>&1 &)'
# Logs in tools/logs/ there. macOS has no setsid: detach with `( nohup cmd >/dev/null 2>&1 & )`. Before arming (checklist: /hp-watch): `selftest`,
# `AT="<CET>" DRY=1 … replay` at a recorded defrost, a recorded start and the forced must-fire instant, and `FROM= TO= … history` over the whole
# recorded span on the Odroid with 0 revert episodes (the 12-08 margin bound and the unfiltered onsets bound both failed that and had fired falsely).
# A Monitor expires after 30 min and cannot write, so it never guards a write. Never overwrite a running watcher's file on the Odroid.
# Wait for one recorder event (run-end | run-start | ge SENSOR V | le SENSOR V | fault), transition-based, read-only; `test` proves it on recorded instants:
bash tools/hp_wait.sh test && SINCE="$(date +'%Y-%m-%d %H:%M')" TIMEOUT_MIN=240 bash tools/hp_wait.sh run-end

# tools/f2_trial.sh, f2_hold.sh, f3_valve_floor_test.sh, f6_a01_test.sh, r12_floor_test.sh: past staged watchers; their logs are in logs/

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
- **Current state, 2026-12-08 11:45** (one line per topic, replaced as it changes; measurements and history: the findings log by timestamp, plan, tracker).
  - **Live table:** R12 35 Hz (DP 120[2]; 40 factory), frequency points 30 … 85 in 5 Hz steps (DP 119[10]–120[1]; points 9 / 10 back at 70 / 75 since 12-08 04:46),
    A33 80 (band 03 lower limit, 122[16]), bands 02 / 04 limits 80 (122[15], [17]), minimum opening 0x0061 70 (123[3], labelled hot-water, floors heating too), A01 25 s (121[4]),
    heating opening ladder 350, 300, 260, 200, **140**, 190, 120, 100 (121[17]–122[4]; A17 band 03 = 200, A18 band 04 = 140 since 11:10), band target superheat 7, 6, 6, 5, 4, 4, 4, 4 K (121[5–12]; band 04 = [9] ✔),
    D06 70, in/out compensation −0.6 K, **P23 28 (since 12-08 08:48)**, P01 3, mode Smart. **A18 band 04 opening 140 since 12-08 11:10 (122[1] stored 70; writes 09:26 and 09:50 were undone by watcher false reverts at 09:47 (defrost) and 10:29 (start ramp); no start at 140 yet)**, **P14 6 K since 12-08 09:54 (119[7])**, watched by
    `tools/param_watch.sh` v4 (via `a18_watch.sh`) running ON THE ODROID since 11:45 (`LOCAL=1`, `/srv/nvme/docker-apps/homeassistant/tools/`, log `tools/logs/param_watch_A18_20261208_1145.log` there; reverts to 200 on fault, discharge ≥ 85, superheat ≥ 15 twice, 3 onsets in 4 h at probe ≤ 0; the discharge − outlet margin only logs a WARN), the one watcher on the device. HA automation `heat_pump_open_valve_modulation` notifies on the poor-branch signature.
  - **The valve has two stable states under modulation, and they decide the COP** (findings 12-08 04:35–06:50). The main valve runs in "table and adjust" mode to the band's target
    superheat. Pinned at its 80 limit with superheat 1–3 K, under the target, the pump runs at COP 2.0–2.5: the limit overrides the loop. With the valve open while the compressor
    modulates, the loop holds the target (4–5 K) and drifts open, heat per Hz falls about 30 % (COP 1.2–1.5) and nothing closes it but a sustained low-frequency phase or a higher target.
    Test 12-08 05:59: band 04 target 4 → 7 K closed the valve 316 → 80 in 25 min; while the compressor held 56–57 Hz (06:07–06:18, valve 251 → 176) the heat rose 5.5 → 7.4 kW at constant power, superheat flat;
    from 06:18 the demand fell on its own (57 → 43 Hz, the output now exceeding the load); target restored at 80, the valve stayed pinned through the next demand rise (47 Hz, COP 2.0). **The branch is decided at the demand rise by the superheat loop, not by the valve's position alone** (baseline
    12-08 08:04–08:43: an uncapped band 04 start at opening 200 after a power cycle met the demand rise at valve 150 and 50 Hz, superheat stayed 2–3 K under the 4 K target, and
    the valve went on closing to 80 in 25 min, COP 1.75 → 2.0; in the capped run 05:00–05:58 superheat sat at the 4–5 K target and the valve drifted open). Two cases; the
    superheat-at-target condition is the candidate, unverified beyond them.
  - **What enters the poor branch:** the only entry on record is the capped boost (frequency points 60 / 65, 12-08 02:50: no overshoot, a 3-min drop, superheat at the target
    when the demand rose), and the cap is reverted. "A demand rise that finds the valve open" is NOT sufficient: the 08:04 baseline start at 200 met one and still pinned (above).
    So the 30–60 % avoided loss has no instance at an uncapped start at 200, and the opening steps are a boost-efficiency test, not poor-branch prevention. A load above the
    floor's output only decides that the pump modulates instead of cycling; pinned, that ran at COP 2.0 (06:43). R12 35 is not the cause (design doc § 2). The floor-to-60 Hz rise after 57–60 min at the floor is a timed routine (12-04 precedent), not a fault.
  - **Whole-window figure** (`hp_analyse.py window`, kWh electricity per kWh heat): 0.46–0.51 at every pinned setting tried, none separable on single windows (findings 12-07 20:10);
    0.75 in the open branch (12-08 02:50–05:58). Judge a setting by alternating nights, never one window; the probe was moved to the shaded intake side at 12-08 12:54 (owner): judge sunny days only once its new position is characterised (findings 12-08 13:00).
  - **Pending, owner's decisions:** the per-band redesign (`heatpump_band_design_2026-12-08.md`, reviewed 08:05: band 04 opening 200 → 140 → 100 first, then P14 5 → 6 / 7, then band 03; a pinned boost at probe above −4 meets the P14 defrost rule in 75 % of samples, so band 03 waits for P14; boosts at the limit COP 2.4 against 1.9 at the band opening in the same defrost state; R12 35 is not the cause and stays; a standing 6–7 K target superheat is the reviewer's alternative), P23 28 written 08:48 (held fixed through the series; the 08:49 stop was the write's own step, the floor then held the return at the target, so natural stops at −5 are not shown), A18 140 since 11:10 (item 1 running; two false watcher reverts undid the 09:26 and 09:50 writes; the first start at probe ≤ −5 must read 140, and a forced off / on is the sure way to get one: owner's decision), P14 6 written 09:54 (judged by `defrosts` over two nights; 7 after that), then band 03 (A17 → 140) once item 1 has a start at 140, the Power World follow-up (add: an open valve starves the coil; capacity shortfall, tracker item 15), A01 20 s and the opening steps (alternating nights only).
  - **Standing notes:** the recorder stores a state row only on change (a watcher waiting for two equal rows never fires); a staged watcher reverts the last change first, excludes the
    20 min after a defrost on EVERY bound except the fault code (a defrost reads superheat 23–36 K, margin 2 K, valve 450–550 also at 0 Hz: the 12-08 09:47 false revert),
    gates on the compressor running, logs a failed poll instead of deciding on empty values, one watcher at a time on the device; an HA template trigger's `for:` resets on
    any momentary false, so replay a notification rule on the raw state rows, not the 30 s grid; "Host is down" for 10.121.16.152 from the Mac has been the ZeroTier link
    every time (the Odroid's uptime unbroken, the recorder complete): wait, restart nothing; a band's opening acts only at a start in that band, and the probe at the start
    instant decides the band (−5 or colder = 04), so testing a cold band's opening needs a stop at that probe reading, which a forced DP 1 off / on is the sure way to get; before arming a watcher, replay every bound over the whole recorded history and count its fire episodes (the 12-08 margin bound gave 121 fire episodes over 107 starts, nearly every start ramp, and fired on normal band 02 descents; two chosen instants had missed that; `a18_watch.sh history` is the command), and a bound that fires on normal operation in that replay is demoted or dropped, never kept with a wider window; watcher and test logs live in `logs/`; the ambient probe is sun-heated when the fan is off (8–13 K high) and drives band
    choice, curve target and the P14 rule; defrosts are the P14 threshold rule (probe − coil 5 K), not frost; never attribute a change to the weather without the per-day table;
    a valve's lower limit is the strictest of several floors and a register's label is not its function.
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

In messages to the owner, name a parameter by its full name with the code in brackets ("the ambient reference point of the heating curve
(P23)"), never by the code alone; timeline rows and tables may carry the code (owner, 12-07 and 12-08 10:05).

`heatpump_manuals_and_parameters.md` is a reference document: it states what is true now. A correction replaces
the wrong text and is not stacked under it. Mark each claim's evidence: ✔ confirmed (a change test or the app
label), ≈ by matching defaults, ? guess. Open items needing someone at the pump go in its `## Open` section.
Screenshots and photos sit next to it in `config/` (`heatpump_nameplate_*.jpg` and the `.heic` original, `heatpump_factory_params_app_*.png`).
