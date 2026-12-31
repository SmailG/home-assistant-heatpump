# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

Home Assistant for a **Power World PW060-DKZLRS-E** R290 air-to-water heat pump (nameplate factory code
PD60-CRL-DC-E), heating radiators with no buffer tank, read and controlled through the Tuya cloud. Everything that runs lives on the **Odroid**,
not in this folder:

- Host: `ssh odroid`, HA install `/srv/nvme/docker-apps/homeassistant/` (`compose.yml`, `config/`).
- UI: `http://10.121.16.152:8123` (dashboard `/heat-pump/0`), over ZeroTier.
- This repo (private, `SmailG/home-assistant-heatpump`) tracks a copy of that install: `compose.yml` and
  `config/` minus secrets, runtime state (`.storage/`, database, logs), stock blueprints and the third-party
  `xtend_tuya` (v4.5.4, github.com/azerty9971/xtend_tuya). `config/` paths are the same in the repo and on the Odroid. **`docs/` holds
  every document (reference doc, findings log, plans, design docs, tracker, timeline, manuals, photos) and lives only in the repo**, since
  2026-12-09 (owner); the Odroid's config directory carries no documents. `TODO.md` at the root lists the open items with links.
- **The Odroid is what runs; the repo follows it.** Start with `tools/sync_from_odroid.sh` (pulls the live files,
  excluding secrets at the source) and commit whatever it shows. Edit in the repo, push the file to the Odroid,
  verify there, then commit. `private/` (git-ignored, Mac only) holds the Tuya diagnostics exports, which
  contain the pump's local key. Never copy `secrets.yaml` or `.storage/` into the repo: `.gitignore` alone does not
  stop rsync, which is why the script carries its own exclude list.

## Start here

| To … | Read |
|---|---|
| Know the pump: manuals, settings with live values and Tuya positions, factory parameters, faults | `docs/heatpump_manuals_and_parameters.md` (the reference doc; has its own routing table) |
| Pick a subcommand of the analysis tool, or read its columns | `docs/hp_analyse_reference.md` |
| Judge whether a reading is normal now (cycle pattern, pump flow, "looks broken, isn't"); see what is open | `docs/heatpump_manuals_and_parameters.md` § What is normal now and § Open |
| Decode the raw Tuya data points (DP 101 / 140, thing model, what is writable) | `docs/heatpump_dp_map.md` |
| The board's Modbus RTU register map (names every factory parameter with its display code; the local-bus option) | `docs/heatpump_modbus_protocol_CC1010B_v1.0.pdf` and the reference doc § Modbus protocol |
| Tuya device identity, local mode, cloud project, host and network setup, the Mac rollback copy | `docs/heatpump_tuya_device_and_hosting.md` |
| Change the "Compare parameters" chart card | `config/www/hp-compare/README.md` |
| How the pump cycles and modulates (48 h analysis, settings test, what to try) | `docs/heatpump_findings_2026-12-04_cycling.md` |
| Why the settings of 2026-12-04 were chosen, and the metric that judges each change (not the values to write: § Current state) | `docs/heatpump_configuration_plan_2026-12-04.md` |
| The per-band redesign (band map, boost COP by valve position, the per-band table, the one-write-a-night sequence; draft, owner's decision pending) | `docs/heatpump_band_design_2026-12-08.md` |
| The cycling plan (demand against floor output; R12 35 → 32 probably needs R00 too and is not proposed since 12-28, 30 is out; the demand-gated pause; done: P01 5 and the boost points) | `docs/heatpump_cycling_plan_2026-12-09.md` |
| Why the boost's evaporator runs 4 K colder and the start is the least efficient phase: candidates A–K, each with prediction, test, kill criterion and status (spec 12-16; the tests run one by one on the record and the bus) | `docs/heatpump_boost_loss_hypotheses_2026-12-16.md` |
| What could still be optimised, with a verdict per item and what would change it; where the datasheet figures come from; the capacity shortfall against the table (item 15) | `docs/heatpump_potential_optimisations.md` (tracker) |
| What was asked of the manufacturer (four questions, sent 2026-12-04; unanswered; the drafted follow-up was dropped 12-08: they do not answer) | `docs/powerworld_email_2026-12-04.md` |
| Write one user parameter (DP 118) from outside HA, with read-back | `tools/param_write.py` (command under § Commands) |
| Watch a factory write and revert it on bounds, across reboots | `tools/param_watch.sh` (`arm`, `status`, `stop`; proofs: selftest, replay, history); checklist `.claude/skills/hp-watch/SKILL.md` |
| Wait for a run end, a start, a threshold or a fault in the recorder (proven on recorded instants) | `tools/hp_wait.sh` (`test` first) |
| Before reporting a figure, a cause or a judgement; before any write to the pump | `.claude/skills/hp-report/SKILL.md`, `.claude/skills/hp-write/SKILL.md` |
| The rules (what never to do, checklists), all loaded every session | `.claude/rules/`: `pump-writes.md`, `figures-and-reports.md`, `mechanism-first.md` (name the losing side of the cycle with `hydro` before any step; a phase is judged by efficiency, not length), `watchers-arming.md`, `tuya-network-secrets.md`, `docs.md`, `odroid-sync-deploy.md`, `watchers.md` (editing a watcher script); the checklists `.claude/skills/hp-write`, `hp-report`, `hp-watch` |
| Deploy to the Odroid, roll back, see what differs | `tools/hp_deploy.sh` |
| Run every check of the tools | `tools/test_all.sh` |
| See how a setting came to its value, and older state | `docs/heatpump_param_timeline.csv`, the findings log, and `archive/CLAUDE_2026-12-26_1359.md` (this file before it was shortened) |
| See the parameter values as first read | `docs/heatpump_params_snapshot_2026-12-03.json` |
| The compressor's own limits (natural frequencies 15.3 / 20.4 / 29.1 / 33.3 Hz, discharge superheat ≥ 10 K, ≤ 6 starts/h, 900–6600 rpm) | `docs/heatpump_compressor_WHP32900VSKTQ9JK_spec_20221028.pdf`; summary in the reference doc's compressor entry |
| The RS485 sniffer (receive-only ESPHome tap on CN1) and the bus data: what is built, the `*_best` sensors, the registers: reference doc § Modbus protocol; its bring-up log, "State now" on top, recovery (safe mode = OTA 3232 open, API 6053 closed), `tools/sniffer_scan.py` | `docs/heatpump_rs485_sniffer_handoff_2026-12-09.md` |
| **Elmir's Vivax HPM-120CH350AEMA (a Midea Mars MHC-V35WD2RN7): which HA integration, the Modbus port, the network probe from the Odroid. A separate unit: nothing here touches the Power World pump** | `docs/vivax_mars_elmir_integration.md` |

`docs/heatpump_manual_params.md` is the older German-manual transcription, superseded (banner at its top).

`AGENTS.md` mirrors this file: after editing CLAUDE.md regenerate it with `sed -e 's/^# CLAUDE.md/# AGENTS.md/' -e 's/to Claude Code (claude.ai\/code)/to Codex (claude.ai\/code)/' CLAUDE.md > AGENTS.md`.

## Architecture

Data path, `config/custom_components/pw_heatpump/`:

1. **Live readings (push).** The core HA `tuya` integration keeps an MQ connection to Tuya. `__init__.py` attaches
   a listener to that MQ every 30 s (it is recreated on token refresh), keeps every DP in `hass.data["pw_heatpump"]["raw"]`,
   and decodes DPs ≥ 100 that are base64 big-endian int32 arrays into `dp<N>` lists. `sensor.py` maps
   (DP, index, scale) to entities. Logging never depends on the OpenAPI credentials.
2. **Settings (poll).** With `access_id`/`access_secret` (from `secrets.yaml`), `api.py` (a minimal Tuya OpenAPI client,
   simple mode) reads the device shadow every 15 min, which fills DPs the MQ only pushes on change.
   A token Tuya refuses before its stated end is replaced and the call repeated once, with a warning in the log (since 12-31 06:38; no real refusal seen yet).
3. **Controls (write).** `select.py` writes DP 2 (frequency mode) and DP 5 (work mode) directly. `number.py` sets
   P01, P03–P05, P23 and P24, and `switch.py` P22, by rewriting **DP 118** (`parameter_group_1`, indexes 0, 2–4, 11–13):
   read the array, change one index, send the whole array, as the Smart Life app does. The pump ignores writes to
   DP 110–112 although the cloud reports success. `control.py` re-reads the shadow 6 s after every write.
4. **Derived values.** `configuration.yaml` adds template sensors (superheat, approach, subcooling, defrosting, signed heat output, cycle and off-period
   minutes, COP today, the curve's target), Riemann integrals, daily utility meters, degree-days and history_stats. `compressor running` holds its last
   value while the frequency has none. Twenty-one `*_best` sensors (macros `custom_templates/hp_best.jinja`, attribute `source`) take the RS485 sniffer's
   value while its bus is live (≥ 10 replies a minute) and the Tuya value otherwise; every consumer reads them, and their raw entities are excluded from
   the recorder since 12-11 08:29. Two readings are merged only when `hp_analyse.py pairs` says `same`.
   `heatpump_automations.yaml` (included as `automation heatpump:`) holds the alerts (fault, short cycling, DP 1 off, a parameter changed outside HA, no
   reading for 45 min while the RS485 bus is silent too, the heating curve unable to run, wet suction, discharge collapse, open valve, the parameter watcher's messages by webhook), the outdoor-temperature mode switch
   (Power below −9 °C), the heating curve (P23 from weather, tariff, room and Away) and the EPBiH tariff meters. Every alert goes through `script.heat_pump_notify` (persistent + `notify.notify`, which
   reaches the owner's iPhone through the companion app since 12-31, confirmed by the owner). The startup warning "Source sensor sensor.heat_pump_electricity_total has
   no unit of measurement" is cosmetic. A change is judged with `hp_analyse.py window` / `cycle` at matched probe; `sensor.heat_pump_electricity_per_degree_day_weather` also moves with the heat the house takes per degree (12-29).
5. **Dashboard.** `heatpump_dashboard.yaml` (YAML-mode Lovelace; views Overview, Charts, Settings: a new control goes to Settings unless it is changed day to day) plus the custom card `www/hp-compare/` (uPlot, per-user state via
   `frontend/set_user_data`), loaded as a resource in `configuration.yaml`.

`custom_components/xtend_tuya` is installed with a config entry, but its OpenAPI login fails (code 1106) and
nothing here needs it.

## Commands

```bash
# Bring the repo up to date with the Odroid (always first)
tools/sync_from_odroid.sh
# Then the settings: the owner also changes them at the app or the display. Reads every group and diffs it against the last snapshot; a changed index
# with no timeline row gets one ("owner at the app or display") after asking, except P23 (DP 118[12]), which the heating curve moves. Run it at session start, after every owner write and after ANY firmware update.
bash tools/shadow_snapshot.sh

# Every check of the tools, side by side (`offline` leaves out the two that need the Odroid). Run it before a deploy and before a commit of tools/.
bash tools/test_all.sh

# Deploy (rules: .claude/rules/odroid-sync-deploy.md). `config` = no live change lost, HA's config check in a throwaway container, backup, copy, read-back,
# restart when needed, log and automations read; `tools` = the watcher's files and its unit. It refuses a restart near the hour and half past (the rules run then).
bash tools/hp_deploy.sh status
bash tools/hp_deploy.sh config            # or: config config/<file> ...
bash tools/hp_deploy.sh tools
bash tools/hp_deploy.sh rollback <STAMP>
ssh odroid 'tail -50 /srv/nvme/docker-apps/homeassistant/config/home-assistant.log'   # the previous run's log is .log.1
# After a restart, reboot, deploy or scheduled run (read-only): host, recorder, log, heating rule, alerts, watcher, disk, config. Exit 0 fine, 1 look at it, 2 could not read
bash tools/hp_health.sh            # or: bash tools/hp_health.sh "2026-12-31 05:05"
# A changed compose.yml: copy it to the Odroid by hand (hp_deploy leaves it out, and a sync before that overwrites the edit), then `docker compose up -d --no-deps --pull never homeassistant` instead; the image is a fixed version (2026.12.4 since 12-31), so an update is an edit of that line after a pull, a config check in the new image and a proven backup (findings 12-31); keep `stop_grace_period: 60s`: a stop
# takes about 14 s and Docker's default 10 s loses the saved states (12-25).

# Every operating figure comes from this tool; FROM/TO in CET ("YYYY-MM-DD HH:MM"), flags AFTER them. What each subcommand prints: docs/hp_analyse_reference.md
.venv/bin/python -I tools/hp_analyse.py selftest      # under plain python3 the CoolProp cases are SKIPPED. Setup: uv venv .venv && uv pip install -p .venv -r tools/requirements.txt
.venv/bin/python -I tools/hp_analyse.py runs "2026-12-07 12:00" "2026-12-07 18:00"
# Is the pump running well, against a reference period; and any entity's recorder rows (never query the recorder by hand)
.venv/bin/python -I tools/hp_analyse.py check "2026-12-28 00:00" "2026-12-31 08:50" "2026-12-24 00:00" "2026-12-27 00:00"
.venv/bin/python -I tools/hp_analyse.py rows "number.heat_pump_curve_ambient_point_p23,input_number.heat_pump_%" "2026-12-30 00:00" "2026-12-31 00:00"   # --last = newest only
# runs | pairs | phases | defrosts | daily | window | raw [--detail] | trace | eevfloor | starts | boost | bands | rises | cycle | offperiods | offdecay | frost | room | roomhold
#   | weather | tariff | aux | alerts | hydro | gap | heatcheck | instruments | running | degreeday | live-controls; --cache reuses a finished pull (~/.cache/hp_analyse)
python3 -I tools/hpm_compare.py match <dir> <FLOW> probe=<O>,service=<O> <COP>   # our COP among owner-submitted R290 systems, every variant in one table (`fetch <dir>` first)
# Gate a commit on the captured result, never on a pipeline's exit code: `r=$(... selftest 2>&1 | tail -1); echo "$r"`.

# Writes to the pump: /hp-write first, each one the owner's go. All print the read-back and the whole-set diff.
ssh odroid 'docker exec -i homeassistant python3 - parameter_group_1 <index> <value>' < tools/param_write.py
ssh odroid 'docker exec -i homeassistant python3 - mute' < tools/mode_write.py      # DP 2: smart | mute | strong
ssh odroid 'docker exec -i homeassistant python3 - off' < tools/power_write.py      # DP 1: on | off; off also stops the circulation pump, and the next start boosts at point 10
ssh odroid 'docker exec -i homeassistant python3 - [parameter_group_N ...]' < tools/shadow_read.py   # read-only
# parameter_group_N is DP 117+N up to N = 7 (group_1 = 118 user parameters … group_7 = 124; group_8 = 126): A01 = parameter_group_4 index 4, R08 / R09 = parameter_group_2 18 / 19
# After a firmware update the last snapshot before it is the restore list (one param_write.py call per changed index, DP 124 at the display, then DP 1 on;
# pattern: logs/restore_mcu220_20261214.log). DP 1 in HA: switch.stan_katanga_hvac_switch; a toggle at the app or the unit has an empty context_user_id_bin in the recorder.

# Watcher for a parameter test, on the Odroid (/hp-watch): GROUP INDEX REVERT_STORED arm HOURS. It proves itself, starts one systemd user unit and resumes after a reboot.
ssh odroid 'cd /srv/nvme/docker-apps/homeassistant/tools && LOCAL=1 LABEL=A42 bash param_watch.sh parameter_group_6 5 175 arm 24'
ssh odroid 'cd /srv/nvme/docker-apps/homeassistant/tools && LOCAL=1 bash param_watch.sh status'      # or stop
# A watcher's history over the whole record, on the Mac from a copy, 2 parts at background priority (never hand-started parts: 12-26 load); `hp_replay.sh stop` ends it
bash tools/hp_replay.sh copy <scratch>/rec.db && bash tools/hp_replay.sh run <scratch>/rec.db "<FROM>" "<TO>" parameter_group_6 5 175
# Planted faults: a one-off list (never committed), each on a copy of the repo; usage in the script
python3 -I tools/mutate.py <scratch>/mutants.json -- bash tools/test_param_watch.sh
# Wait for one recorder event: run-end | run-start | defrost | ge SENSOR V | le SENSOR V | fault | data-after "YYYY-MM-DD HH:MM"
bash tools/hp_wait.sh test && SINCE="$(date +'%Y-%m-%d %H:%M')" TIMEOUT_MIN=240 bash tools/hp_wait.sh run-end

# RS485 sniffer (receive-only; never add a modbus master or uart.write): build and flash over OTA from docs/; capture: the hand-off doc; tools/sniffer_scan.py and sniffer_trace.py: their docstrings
cd docs && esphome upload heatpump_rs485_sniffer.yaml --device hp-rs485-sniffer.local   # Mac on the home LAN; HA reaches it at 10.88.0.10 over COMEX WireGuard
```

- **HA rules of thumb:** a gate that must hold while a signature holds goes INSIDE the template trigger, never in `conditions:` (a `for:` trigger fires once and
  does not re-arm); a value an action needs is read in an action step, not in top-level `variables` (those are rendered at the trigger, before a queued
  run waits); a one-shot automation is gated on an input_boolean, never on numeric_state at HA start. Replay an alert with `hp_analyse.py alerts`.
- `config/heatpump_automations.yaml` and `config/heatpump_dashboard.yaml` are HA files, not documents: never glob `config/heatpump_*`.
- Parse the dashboard before deploying it (HA's config check does not read it):
  `ssh odroid 'docker exec -i homeassistant python3 -c "import yaml,sys; yaml.safe_load(sys.stdin)"' < config/heatpump_dashboard.yaml`. A heading with a colon is quoted; a tile is one section column wide with `grid_options: {columns: 12}`.
- A findings entry is stamped from `date +%H:%M` at the moment of writing.
- **History and statistics** are read from the recorder over ssh, read-only (`sqlite3 "file:<path>/home-assistant_v2.db?mode=ro"`), which is
  what `tools/hp_analyse.py` does. The recorder starts 2026-12-02 and keeps 60 days. The room is `sensor.wifi_t_h_temperature`, which
  only `hp_analyse.py room` reads: hourly means from the recorder's `statistics` table.
- `weather.home` in the recorder holds current conditions only (no forecast attributes): "will tonight reach −5" is judged from the probe trend and the owner.
- A Home Assistant change is verified on the live system: `hp_deploy.sh`, then the entity state or a shadow read.

## Current state, 2026-12-31 09:15

One line per topic, replaced as it changes. Dates, owner quotes and how each value came about: the findings log by timestamp, `docs/heatpump_param_timeline.csv`
and `archive/CLAUDE_2026-12-26_1359.md` § Current state.

- **Firmware:** MCU 2.2.0 since 12-14 15:06. The update reset every parameter to the manual's defaults; all were restored the same day (heat and COP of 12-14 15:06 to 16:22 are
  not comparable: C10 read 0). Since it the board reports 0 kW as soon as the compressor stops, so `COP today` and `window`'s all-hours column read about 2 to 4 % lower: compare across 12-14 on the compressor-on column. DP 126 [0], [1]
  (C13 / C14 current compensation 0.3 / 8.2 A) are the update's own, no effect seen (findings 12-29 16:27).
- **Live settings:**

| Setting | Value | Position |
|---|---|---|
| Minimum speed (R12) | 35 Hz (factory 40), holds at 34 | DP 120[2] |
| Boost speeds, frequency points 9 / 10 (R08 / R09) | 45 / 65 Hz since 12-16 08:45; point 10 serves starts at about −3 °C and below and relies on the 7 K band targets to close the valve (12-08) | DP 119[18], [19] |
| Valve lower limits, bands 02 / 03 (A33) / 04; overall minimum (0x0061) | 80 / 80 / 80; 70 steps | 122[15–17]; 123[3] |
| Standby valve position (A42) | 350 steps (stored 175, factory) since 12-27 16:09; 80 from 12-18 21:36, made for stops at ≤ +2 °C, showed no benefit and slower frost clearing; the baseline night at 350 settled it (findings 12-27 14:50, 12-31) | 123[5] |
| Valve period (A01) | 25 s (factory 30), effect not shown | 121[4] |
| Initial openings, heating ladder (A14–A21) | 350, 300, **200**, 200, 160, 190, 120, 100 (A16 260 → 200 on 12-16; A18 160 never started at) | 121[17]–122[4] |
| Band target superheats (A02–A09) | 7, 6, 6, 7, 7, 4, 4, 4 K | 121[5–12] |
| Fan (D06), in/out compensation (C10) | 70, −0.6 K | written at the display only; C10 reads at DP 124[17] |
| Heating curve | P22 on, slope P24 8, P23 by the curve below; fixed target P05 44, inactive while P22 is on | DP 118 |
| Restart differential (P01) | 5 K | DP 118[0] |
| Ambient − coil difference to defrost (P14) | 6 K | DP 119[7] |
| Backup heater allowed below (P26) | 4 °C | DP 118[15] |
| Circulation pump, mode | Manual 80 % (1.82 m³/h), Smart | |

- **Heat, flow, COP:** the flow is the circulation pump's own estimate (findings 12-29 16:27), so the board's heat and COP are good for comparing this unit with itself, not better than about ± 15 % against others. Against like R290 systems it reads about 5 to 20 % below, no fault shown; against the factory settings of ideal is up 15 to 19 %. Reference doc § Rated performance.
- **Probe:** on the shaded intake side since 12-08 12:54, reads right in sun (12-31); it swung 6, 10, 5 °C on 12-31 05:52 to 06:53 with the weather service steady, cause unchecked (findings 12-31 08:59); leave out probe-binned figures 12-08 18:21 to 18:35.
- **One heating curve in HA** (`heat_pump_tariff_p23_schedule`, the only automation that writes P23 and P22; live since 12-27 08:08): water target = the line through `input_number.heat_pump_water_at_minus_5` (46.5) and `_at_plus_5` (40.5), never under `heat_pump_water_mild` (38); + / - `heat_pump_tariff_shift` (2.0 K) in a lower block that a higher one follows / in a higher block; + 1.5 K per K the room is under its target, at most 2 K either way, the target `heat_pump_room_target` (24.0) itself moving + / - `heat_pump_room_swing` (0.4 K) with the tariff. P23 = outdoor + (water - 20) / (P24 / 10), P24 8. Runs at half past every hour (leaves a P23 within 0.9 steps), at 07:00 / 13:00 / 16:00 / 22:00 CET, 5 s after a helper or P24 change and on Away; no HA-start trigger; switches the curve (P22) on when it is off. Idle until the water at -5 is above the water at +5. First three weekdays: 68 % of the electricity in the lower tariff (51 % before), judged in full from 01-02 (findings 12-31). **The tariff blocks, in the rule and in the meters, are fixed CET all year: 13 to 16 and 22 to 7 in winter, 14 to 17 and 23 to 8 on the clock in summer time, all Sunday, no public holidays.** P23 has no timeline rows while `ha_curve` is not 0 (read it from the recorder; every helper edit gets a new `ha_curve` number and a row). Start values, replay and predictions: findings 12-25 09:31 and 09:46. After an edit: `uv run --with jinja2 --with pyyaml python tools/test_heating_rule.py`; `replay OUTDOOR ROOM [SLOPE SHIFT SWING]` runs it over recorder rows.
- **Away (owner "away mode should only run the heat pump in lower tariff blocks"):** `input_boolean.heat_pump_away`. Higher-tariff block: P23 0 (target 20 °C at 0 °C outside and above; the compressor starts only if the return falls to target − P01 − 1; the circulation pump runs on). Lower-tariff block: the curve lowered by `input_number.heat_pump_away_cut` (8.5 K), no tariff or room term. Off: the normal value at once, nothing saved. The restart differential (P01) is not part of it.
- **Watcher:** none runs since 12-27 16:09 (A42 is back at factory); the unit `hp-watch.service` stays enabled for the next `arm`. After a `stop`, `status` prints `unit: failed`: that is the
  ended script's exit code 143, not a fault. It resumed by itself after its first reboot (12-27 05:00).
- **Alerts:** wet suction (superheat < 1 K for 2 min), discharge collapse (discharge − outlet < 3 K for 3 min, run ≥ 15 min), open valve (38–68 Hz, valve > 120,
  superheat ≥ 4 K, run ≥ 15 min, for 15 min).
- **Bus:** the RS485 sniffer is powered from the display's 12 V since 12-16 23:31, about 25 replies a minute; bus-live figures 12-10 13:16 to 12-11 13:06 and from
  12-16 23:31, Tuya between. The same board relays the Gree adapter (UDP 7000) for the Odroid. Open: registers 0x0036 / 0x0037 (tracker
  item 23). The backup-heater output comes on in every defrost and only then; the chassis flag (the owner's base-plate cable) stays on through runs in the cold.
- **Bands:** first opening 300 = band 01 (probe 8–11), 200 = band 02 (3–7) and band 03 (−4 to +2), 160 = band 04 (≤ −5, never started at). A16 at 200 met its prediction on day one and
  kept the level since (findings 12-17 00:0x, 12-31 08:59).
- **Boost-loss spec:** warm-up (J) is weaker since 12-27 (about 0.05 kWh a stop comes back to the water after it, uncounted by the board); A and F are untested; the 45 Hz step is kept (findings 12-31).
- **Frost** carries over from run to run in the cold and resets at a defrost; an earlier defrost would not pay (findings 12-25 05:29, 05:32).
- **Gree indoors:** `climate.ch_s12ftxq_27a9` through hass-gree 5.0.12 at `10.88.0.10`, local only; the adapter answers no outdoor, humidity, compressor, coil or energy query, so
  those entities do not exist; `502cc69f267d` is not on the LAN yet.
- **Pending owner decisions:** `TODO.md` (band 04 forced start, `DMO_REVERT=1`, A06, A17, P14, A01, R12), conditions in `docs/heatpump_band_design_2026-12-08.md` § 7; a curve miss on one side only is
  corrected by the water at -5 or +5 °C (above about 9 °C outside by the curve's lowest water), not by the whole curve (owner 12-10 05:47); P24 no longer turns the curve, the rule re-derives P23 from it.

How the pump behaves (the two valve states, the poor branch, run logic, the "looks broken, isn't" table):
`docs/heatpump_manuals_and_parameters.md` § What is normal now. What never to do and the checklists: `.claude/rules/`.
