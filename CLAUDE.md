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
| Judge whether a reading is normal now (cycle pattern, pump flow, "looks broken, isn't"); see what is open | same doc, § What is normal now and § Open |
| Decode the raw Tuya data points (DP 101 / 140, thing model, what is writable) | `docs/heatpump_dp_map.md` |
| The board's Modbus RTU register map (names every factory parameter with its display code; the local-bus option) | `docs/heatpump_modbus_protocol_CC1010B_v1.0.pdf` and the reference doc § Modbus protocol |
| Tuya device identity, local mode, cloud project, host and network setup, the Mac rollback copy | `docs/heatpump_tuya_device_and_hosting.md` |
| Change the "Compare parameters" chart card | `config/www/hp-compare/README.md` |
| How the pump cycles and modulates (48 h analysis, settings test, what to try) | `docs/heatpump_findings_2026-12-04_cycling.md` |
| The settings to run, the rollout state (steps 1–5 done 2026-12-04; later state in § Current state and the findings log) and the metric that judges each change | `docs/heatpump_configuration_plan_2026-12-04.md` |
| The per-band redesign (band map, boost COP by valve position, the per-band table, the one-write-a-night sequence; draft, owner's decision pending) | `docs/heatpump_band_design_2026-12-08.md` |
| The cycling plan (demand against floor output; R12 35 → 32 → 30 with the low-side watcher and what can be moved against wet suction; the demand-gated pause; P01 5; a Silent ceiling by automation; plan only) | `docs/heatpump_cycling_plan_2026-12-09.md` |
| Why the boost's evaporator runs 4 K colder and the start is the least efficient phase: candidates A–K, each with prediction, test, kill criterion and status (spec 12-16; the tests run one by one on the record and the bus) | `docs/heatpump_boost_loss_hypotheses_2026-12-16.md` |
| What could still be optimised, with a verdict per item and what would change it; where the datasheet figures come from; the capacity shortfall against the table (item 15) | `docs/heatpump_potential_optimisations.md` (tracker) |
| What was asked of the manufacturer (four questions, sent 2026-12-04; unanswered; the drafted follow-up was dropped 12-08: they do not answer) | `docs/powerworld_email_2026-12-04.md` |
| Write one user parameter (DP 118) from outside HA, with read-back | `tools/param_write.py` (command under § Commands) |
| Watch a factory write and revert it on bounds (selftest, replay, history over the recorded span, Odroid-local mode) | `tools/param_watch.sh` (`a18_watch.sh` is its band 04 wrapper); checklist `.claude/skills/hp-watch/SKILL.md` |
| Wait for a run end, a start, a threshold or a fault in the recorder (proven on recorded instants) | `tools/hp_wait.sh` (`test` first) |
| Before reporting a figure, a cause or a judgement; before any write to the pump | `.claude/skills/hp-report/SKILL.md`, `.claude/skills/hp-write/SKILL.md` |
| The rules (what never to do, checklists), all loaded every session | `.claude/rules/`: `pump-writes.md`, `figures-and-reports.md`, `mechanism-first.md` (name the losing side of the cycle with `hydro` before any step; a phase is judged by efficiency, not length), `watchers-arming.md`, `tuya-network-secrets.md`, `docs.md`, `odroid-sync-deploy.md`, `watchers.md` (editing a watcher script); the checklists `.claude/skills/hp-write`, `hp-report`, `hp-watch` |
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
3. **Controls (write).** `select.py` writes DP 2 (frequency mode) and DP 5 (work mode) directly. `number.py` sets
   P01, P03–P05, P23 and P24, and `switch.py` P22, by rewriting **DP 118** (`parameter_group_1`, indexes 0, 2–4, 11–13):
   read the array, change one index, send the whole array, as the Smart Life app does. The pump ignores writes to
   DP 110–112 although the cloud reports success. `control.py` re-reads the shadow 6 s after every write.
4. **Derived values.** `configuration.yaml` adds template sensors (superheat, approach, condenser subcooling `ret - liq`, coil minus ambient, compressor running (holds its last value while the frequency has none, 12-25), defrosting (valve ≥ 440 with the compressor on), heat output signed (negative while defrosting; the source of the heat integral since 12-09), current cycle / off period minutes and last cycle (from the trigger-based, restart-surviving `compressor state since`), trigger-based last defrost, COP today,
   the curve's computed target, indoor − outdoor), Riemann integrals of power, signed heat and degree-hours, daily utility
   meters, electricity per degree-day and history_stats. Twenty-one `*_best` sensors (one stream per reading, owner 12-11; macros `custom_templates/hp_best.jinja`, attribute `source`) take the RS485 sniffer's value while its bus is live (≥ 10 replies a minute) and the Tuya value otherwise; `hp_analyse.py pairs` decides which pairs carry the same reading (column `same`: near-row median within one Tuya step) (not merged: heatsink against bus 0x002D, a different reading). Their history before the bus is the Tuya history merged in (`tools/ha_merge_best_history.sql`). Every consumer reads them: dashboard, notifications, derived templates and `hp_analyse.py`; their raw Tuya and bus entities still exist and feed them live but are excluded from the recorder since 12-11 08:29 (tracker item 24; `pairs` and `raw_<name>` have no raw data after it). `heatpump_automations.yaml` (included as `automation heatpump:`)
   holds the fault/short-cycling notification, the outdoor-temperature mode switch (Power below −9 °C), the open-valve / wet-suction / discharge-collapse rules, and since 12-15 the alerts (DP 1 off or unavailable 10 min; fired 12-16 11:00:08 (30 min late, before the fix: a `to: off` hold resets on the unavailable span) and 23:14:23 (on time, after it), the trigger-to-script path verified twice, a parameter change with no HA write stamped, no reading changed for 45 min) and the heating curve (P23 from weather, tariff, room and Away; § Current state; writes through `script.heat_pump_write_p23` and `_p22_on`). Every alert goes through `script.heat_pump_notify` (persistent + `notify.notify`; no companion app is registered yet, so only the persistent half reaches anyone). Electricity by EPBiH tariff block since 12-17 00:34: utility meters `heat_pump_electricity_by_tariff` (no reset, loaded with the record from 12-02 by a one-shot HA-start automation guarded by `input_boolean.heat_pump_tariff_history_loaded`) and `_month` (the monthly pair loaded with December's record the same way, its own boolean, 12-17 01:2x), their `select` switched by the native-time automation "Heat pump: EPBiH tariff block"; cost and lower-share template sensors; dashboard heading "Tariff". The startup warning "Source sensor sensor.heat_pump_electricity_total has no unit of measurement" (twice per start, since the tariff meters) is cosmetic: the meters count. Degree-days: `sensor.heat_pump_electricity_per_degree_day_weather` (against `weather.home`) judges a change since 12-15; the probe-based twin is the series since 12-04.
5. **Dashboard.** `heatpump_dashboard.yaml` (YAML-mode Lovelace) plus the custom card `www/hp-compare/` (uPlot,
   per-user state via `frontend/set_user_data`), loaded as a resource in `configuration.yaml`; bus-first tiles and the backup, base-plate and crankcase heater tiles since 12-10.

`custom_components/xtend_tuya` is installed with a config entry, but its OpenAPI login fails (code 1106) and
nothing here needs it.

## Commands

```bash
# Bring the repo up to date with the Odroid (always first)
tools/sync_from_odroid.sh
# Before any analysis or write: the owner also changes settings at the app or the display. Read the live shadow (all groups) and diff it by
# index against § Current state (`bash tools/shadow_snapshot.sh` does it against the last snapshot); a changed index with no timeline row gets one ("owner at the app or display") after asking. The recorder shows
# such a change on number.heat_pump_* with no HA user context (context_user_id_bin empty) at the next shadow poll.
ssh odroid 'docker exec -i homeassistant python3 - parameter_group_1 parameter_group_2 parameter_group_3 parameter_group_4 parameter_group_5 parameter_group_6 parameter_group_7 parameter_group_8' < tools/shadow_read.py
# The pump's power switch (DP 1) in HA is `switch.stan_katanga_hvac_switch` (core tuya; the dashboard's "Heat pump" tile). A toggle at the app or the
# device shows in the recorder with an empty context_user_id_bin; the pw_heatpump integration exposes no DP 1 entity (tools/power_write.py writes it).
# A findings entry is stamped from `date +%H:%M` at the moment of writing (the Mac and the Odroid clocks agree to seconds, checked 12-09 17:22).
# `config/heatpump_automations.yaml` and `config/heatpump_dashboard.yaml` are HA files, not documents: never glob `config/heatpump_*`;
# documents are selected by extension (the sync script's exclude list is the pattern).

# Deploy one edited or new file (rules: .claude/rules/odroid-sync-deploy.md)
scp config/<file> odroid:/srv/nvme/docker-apps/homeassistant/config/<file>
# Dashboard YAML: parse before deploying (`docker exec -i homeassistant python3 -c "import yaml,sys; yaml.safe_load(sys.stdin)" < config/heatpump_dashboard.yaml`);
# a heading with a colon is quoted; a tile is one section column wide with `grid_options: {columns: 12}` (`full` spans the whole section on desktop). No restart needed.

# Validate configuration (no errors printed after "Testing configuration" = valid)
ssh odroid 'docker exec homeassistant python -m homeassistant --script check_config -c /config'

# Apply a change to Python, configuration.yaml or heatpump_automations.yaml (no API token path for automation.reload here); the restart writes a fresh
# home-assistant.log whose first "attached to tuya MQ" line proves it, about 60 s after `docker ps` shows the container up
ssh odroid 'docker restart homeassistant'
ssh odroid 'tail -50 /srv/nvme/docker-apps/homeassistant/config/home-assistant.log'
# A changed compose.yml needs `docker compose up -d --no-deps --pull never homeassistant` instead (keeps the image); keep `stop_grace_period: 60s`: a stop takes about 14 s and Docker's default 10 s loses the saved states (12-25).
# expect "attached to tuya MQ" with today's timestamp, about 20–60 s after start. The previous run's log is .log.1.

# Read the pump's parameter groups (DP 118–124, 126), read-only; credentials stay in the container
ssh odroid 'docker exec -i homeassistant python3 - [parameter_group_N ...]' < tools/shadow_read.py

# Every operating figure (runs, phases, defrosts, daily) comes from this tool; FROM/TO in CET. Run selftest first.
python3 -I tools/hp_analyse.py selftest && python3 -I tools/hp_analyse.py runs "2026-12-07 12:00" "2026-12-07 18:00"
# Gate a commit on the captured result: `r=$(python3 -I tools/hp_analyse.py selftest 2>&1 | tail -1); echo "$r"` and commit only on its PASS line; a pipeline's exit code is tail's, not the tool's (two commits went out on a failing selftest, 12-16).
# FROM/TO are "YYYY-MM-DD HH:MM" or "...:SS" (the header's `last data` stamp, the recorder's newest row, pastes as TO). The grid ends one step after
# that row ("# grid ends at" line) and `alerts` at the row itself, so no subcommand forward-fills past the data (until 12-10 a 16 min run read
# 29 min); a run reaching that end still carries `+` and is not final, and at the live edge a recorder stall reads like a steady state.
# Timeline rows may use the code or the role: A01 = period, R12 = floor, A33 = limit, A17 = opening, 0x0061 = global_min (`timeline_key`); A16 has no alias (rows exist as both A16 and opening_b02).
# Notification rules: a gate that must hold while the signature holds goes INSIDE the template trigger, never as a `conditions:` entry. A `for:` template
# trigger fires once, at the end of the first hold, and does not re-arm while the template stays true, so an outside condition evaluated false there
# silences the whole span (open-valve rule, 12-09 17:24). Replay the rule with `alerts` before and after.
# One-shot HA automations (a calibrate, a one-time load): gate on an input_boolean, never on numeric_state at HA start (false while the sensor reads
# unknown, 12-17 00:34), and `wait_template` on has_value() before acting; utility_meter.calibrate sets the absolute value (base + current count).
# `alerts` replays wet suction, discharge collapse and the open-valve rule (compound predicate, run-age gate) with HA `for:` semantics.
# Merged readings (MERGED) are read from their *_best twin; raw_<name> reads the Tuya entity; every header prints the window's bus share.
# `pairs FROM TO` = each Tuya sensor against its bus twin on the grid, 10-min means and near rows; verdict `same` (near-row median within one Tuya step): run it before merging a new pair.
# subcommands (flags go AFTER "FROM" "TO": phases FROM TO --by day): runs | pairs | phases [--by day|period] | defrosts | daily | window | raw [--detail] | trace | eevfloor | starts | boost | rises | cycle | offperiods | offdecay | frost | room | weather | aux | alerts | hydro [--by day] | tariff | live-controls; --cache reuses a pull
# A boost is compressor >= 60 Hz while frequency point 9 (R08) is 70 (the timeline decides); under a cap it is point 9 - 2 (59 reads under a 60 Hz cap, 44 under 45; until 12-16 09:1x it was point 9 - 5, which read the 39-40 Hz ramp rows as boost at point 9 = 45), `boost` samples at point 9 - 2.
# `hydro FROM TO` = medians per phase (boost / ramp / descent / pinned / off; ramp = running rows in no phase: the start ramp and the 38-43 Hz step-down after the boost, since 12-16 09:5x) of Hz, heat, W, `ideal` and `ofid` (electricity-weighted ideal-cycle COP and heat / ideal heat per phase, .venv; the lift-normalised phase efficiency: judge a speed or valve step on it, never on the phase's raw COP), compressor and machine current, DC bus V, COP, flow, pump, split, fan, probe, coil, Te, coil − Te, probe − Te, SH, discharge,
#   outlet, return, plus RS485 bus superheat median / p10 and Te (from 12-10 13:16; 0.5 K suction-gas steps); grouped by floor / limit / opening / valve period / pump, so a period or setting change splits itself.
# heat_output is negated on defrost samples (the sensor is unsigned; the loop loses that heat): `window` and `cycle` count a defrost as negative heat since 12-09 07:40.
# `alerts FROM TO` replays the HA notification rules (wet suction, discharge collapse and threshold variants) on the raw recorder rows with HA `for:` semantics: fires per rule and day.
# `selftest` = predicate controls on synthetic data; `live-controls` = known real cases on the recorder (12-07 15:33 counts as a defrost, 17:35 does not).
# `bands FROM TO` = per run: probe at the start, opening 60 s in (the band served), boost peak, minutes, Te, Tc, of ideal (.venv), flags defrost / rise; then the probe x opening table of the clean runs: a step
#   between openings at the same probe is the band, a step within one opening is the lift trend (band 02 at 260 reads 10 % under band 03 at 200, findings 12-16 08:13). `hydro --by opening [--probe LO HI]` = the per-phase
#   medians grouped by the opening the run started at, runs filtered by start probe: names the losing phase (band 02's runs never pin, findings 12-16).
# `starts FROM TO` = every run start with the probe and the opening 60 s after it (which band served it), also return - curve target at the start
#   and the boost peak (first 30 min); `boost FROM TO` = boost COP by valve bucket and minutes since the last defrost onset.
# `defrosts FROM TO` = every onset with the reversal span, kWh el, kWh heat taken (signed) and cost (el + heat x defrost-free el/heat), footer: share of the window's el.
# `rises FROM TO` lists every mid-run rise ≥ 55 Hz with what followed (defrost / stop / continues) and classes every defrost by what preceded it.
# `window FROM TO` (FROM/TO at run starts) = kWh electricity per kWh heat over whole runs, boost and off periods included, plus `ideal` (electricity-weighted
#   ideal-cycle COP) and `of ideal` (heat / the heat the running electricity would buy in the ideal R290 cycle; condensing assumed at water outlet + 2 K).
#   `outlet C` = electricity-weighted mean water outlet while running, the water the compressor condensed against: compare settings on it, never on the curve target.
#   Both columns read "needs .venv" under plain python3.
# One-time setup for CoolProp (R290 properties): uv venv .venv && uv pip install -p .venv -r tools/requirements.txt   (uv: ~/.local/bin/uv; .venv is git-ignored)
.venv/bin/python -I tools/hp_analyse.py selftest   # the cycle cases run only here; under python3 they are reported SKIPPED, under .venv a skip is a failure
.venv/bin/python -I tools/hp_analyse.py cycle "2026-12-08 00:00" "2026-12-08 14:00"   # per run: Te, assumed Tc, ideal COP, measured COP, of ideal, skipped; + sensor checks
# `offperiods FROM TO` = every off period between runs (probe, W, share of samples >= 60 W = base-plate heater, water flow, plus thermosiphoning deltas: coil dT, Te dT, c-pr end, out dT) and a summary by probe bucket;
# `trace FROM TO` = ungridded recorder state-change log of Hz, EEV, SH, Tgas, Te, probe, coil, outlet with `SKEW(Xs)` and `DERIV_MISMATCH` flags; `raw --detail` adds out / Te / Tgas / liq / dis / ret-liq (0.1 K on bus-live rows); `eevfloor FROM TO` = every `main_eev <= 82` span (min SH, SH/DmO start->end trends, coldest probe, max outlet) and final 5 min before each defrost onset;
# `frost FROM TO [--probe LO HI]` = per run: thaw time of the stop before it against `ofair` (COP over the air-to-water Carnot figure: sees an evaporator loss, `of ideal` cannot), then per chain between defrosts the efficiency lost and the excess kWh against a defrost's cost (12-25);
# `offdecay FROM TO [--probe LO HI]` = Te, coil, Te - coil, liquid line at fixed minutes after each stop, by the valve's standby park (the judge of A42, at probe <= +2 C only: mild stops read the same at 350 and 80; ends with `thaw` per stop = minutes until the coil leaves 0 C, the frost carry-over measure: grows run by run, resets at a defrost; `offperiods` coil dT is confounded by the coil's return to ambient and the base-plate heater, 12-25);
# `roomhold FROM TO` = room drift K/h by probe band and heating setting (curve P23/P24 or fixed P05): never pool settings when judging a curve or the floor (12-25);
# `room FROM TO` = hourly room / probe / curve target / water inlet / water outlet / flow, target-inlet (the cycling offset, 2-3 K at P01 5) and the water mean (what the radiators run at) from the statistics table; a row ends `OFF` when the hour's minimum flow is under 0.3 m3/h (circulation stopped, DP 1 off): leave it out of a by-probe table (12-16); `aux FROM TO` = non-zero aux_eev rows split by compressor on / off.
# `gap FROM TO` = the evaporator gaps by state: table A Hz bin x superheat (coil - Te, probe - Te, duty; the control cell is the floor's superheat at a boost speed), table B Hz bin x run age (ofid, the start transient, plus bus-live `liq-out` and `ret-liq` subcooling), table C ramp-up rows by the off period before the run, table D Hz bin x main EEV position (SH, p-Te, ofid, bus-live `liq-out`/`ret-liq`, and distinct runs by valve bin; `--age LO HI` restricts every table to rows at that run age, because a valve bin is a clock in a normal run: inside one age bin the boost's SH is flat across valve positions, 12-16; `--probe LO HI` restricts them to one ambient band, a lift filter: table B then compares boost against floor at matched age and lift, 12-17), plus p-gas / c-gas (probe and coil against the suction gas, the columns that do not share Te with the superheat); `heatcheck FROM TO` = the board's heat against flow x raw split x 1.163 per phase, bus-live and Tuya rows apart (reads 1.3 kW under: the C10 -0.6 K calibration, not a bias).
# `tariff FROM TO` = the pump's kWh per calendar day in the higher and lower EPBiH block (and compressor starts per block since 12-25; two-tariff meter, owner 12-15; lower 13-16, 22-07 Mon-Sat, all Sunday; winter clock only) and its cost at both rates.
# `weather FROM TO` = hourly `weather.home` conditions as recorded (temperature, RH, dew point, wind, modal condition); the weather side of an efficiency comparison (12-14 00:05 and its corrections: humidity did not separate from the day; of ideal is not flat against lift, compare like regimes).

# RS485 sniffer (receive-only; never add a modbus master or uart.write): build and flash over OTA from docs/ (build dir docs/.esphome, git-ignored)
cd docs && esphome upload heatpump_rs485_sniffer.yaml --device hp-rs485-sniffer.local   # Mac on the home LAN; HA reaches it at 10.88.0.10 over COMEX WireGuard
# Full-rate capture of every frame (USB console, hourly files in logs/sniffer/stream/, git-ignored): caffeinate -i -s python -I tools/sniffer_capture.py /dev/cu.usbserial-…
# Register scan over captures: python3 -I tools/sniffer_scan.py <map.txt from pdftotext of the Modbus PDF> OUT.tsv LOG...; raw stop/start/param trace: python3 -I tools/sniffer_trace.py --stops|--starts|--params|--diff|--selftest LOG...; decoder replay test: tools/sniffer_decode_test.cpp

# Switch the frequency mode (DP 2) with read-back and whole-set diff: smart | mute | strong
ssh odroid 'docker exec -i homeassistant python3 - mute' < tools/mode_write.py
# Power switch (DP 1) with read-back and whole-set diff: on | off (used for controlled baseline starts)
ssh odroid 'docker exec -i homeassistant python3 - off' < tools/power_write.py
# DP 1 off also stops the circulation pump (flow and pump "actual" 0, power 0 W): read the restart as "after a power cut".
# A start after DP 1 off also boosts at frequency point 10 (65 Hz) whatever the probe (12-08, 12-16) and reads COP 3.0–3.7 for its first minutes on
# a 28–32 °C return: `bands` / `starts` flag it `cut` (flow < 0.3 m³/h in the preceding off period) and leave it out of every by-probe table.

# Write ONE parameter value with read-back and a whole-set diff (prints before / sent / after, which index moved,
# and "other groups: no change" or SIDE EFFECTS). Rules before any write: .claude/rules/pump-writes.md
# After a write made at the app or the display, the whole-set diff is mechanical: snapshot every group to logs/shadow/ and diff against the previous one.
# ALSO after any MCU / display firmware update: the 2.2.0 update (12-14 15:06) reset every group to the manual's defaults and switched DP 1 off.
# The last snapshot before the update is the restore list; replay it as one param_write.py call per changed index (owner go first; DP 124 never by cloud),
# then DP 1 on: the pattern and its log are logs/restore_mcu220_20261214.log.
bash tools/shadow_snapshot.sh            # (selftest: bash tools/shadow_snapshot.sh selftest); run it at session start and after every owner write
ssh odroid 'docker exec -i homeassistant python3 - parameter_group_1 <index> <value>' < tools/param_write.py
# parameter_group_N is DP 117+N (group_1 = 118 user parameters … group_7 = 124; group_8 = 126): A01 = parameter_group_4 index 4, R08 / R09 = parameter_group_2 18 / 19

# Staged watcher for a parameter test (generic: GROUP INDEX REVERT_STORED HOURS; a18_watch.sh = parameter_group_5 1 with LABEL=A18), on the Odroid.
# Rules and the checklist: .claude/rules/watchers-arming.md, /hp-watch.
ssh odroid 'cd /srv/nvme/docker-apps/homeassistant/tools && LOCAL=1 bash param_watch.sh parameter_group_5 1 100 selftest && (LOCAL=1 LABEL=A18 nohup bash param_watch.sh parameter_group_5 1 100 24 >/dev/null 2>&1 &)'
# Wait for one recorder event (run-end | run-start | defrost (valve >= 440 with the compressor on; a shutdown stroke does not count) | ge SENSOR V | le SENSOR V | fault | data-after "YYYY-MM-DD HH:MM", the recorder has reached that instant; wait on it, never on row counts), transition-based, read-only; `test` proves it on recorded instants:
bash tools/hp_wait.sh test && SINCE="$(date +'%Y-%m-%d %H:%M')" TIMEOUT_MIN=240 bash tools/hp_wait.sh run-end

# tools/f2_trial.sh, f2_hold.sh, f3_valve_floor_test.sh, f6_a01_test.sh, r12_floor_test.sh: past staged watchers; their logs are in logs/
```

- **History and statistics** are read from the recorder over ssh, read-only (`sqlite3 "file:<path>/home-assistant_v2.db?mode=ro"`), which is
  what `tools/hp_analyse.py` does. The recorder starts 2026-12-02 and keeps 60 days. The room is `sensor.wifi_t_h_temperature`, which
  only `hp_analyse.py room` reads: hourly means from the recorder's `statistics` table.
- `weather.home` in the recorder holds current conditions only (no forecast attributes): "will tonight reach −5" is judged from the probe trend and the owner.
- There is no linter and no repo-wide test suite; the tools carry their own checks (`hp_analyse.py selftest`, `param_watch.sh … selftest` and `tools/test_param_watch.sh` (end to end), `hp_wait.sh test`, `shadow_snapshot.sh selftest`, `tools/sniffer_decode_test.cpp`, `python3 -I tools/test_param_write.py` for the DP 118 write path, `tools/test_heating_rule.py` for the heating rule). A Home Assistant change is verified on the live system: config check, restart, log, then the entity state or a shadow read.

## Current state, 2026-12-25 05:13

One line per topic, replaced as it changes; measurements and history are in the findings log by timestamp, the plan and the tracker.

- **Firmware: MCU 2.2.0 since 12-14 about 15:06 (owner-run update from 2.1.8). It reset every parameter, user and factory groups, to the manual's defaults and switched the pump off (DP 1 off 15:06:23).** Restored by `param_write.py` 12-14 16:01:33–16:05:49 from the 14:58 shadow snapshot (owner go 15:57 "Restore all"; 22 writes, each read back, no side effect; shadow 16:06 differs from 14:58 only at P23 39, 124[17] 0, 126[0–1]; DP 1 on 16:06; findings 12-14 16:01), with P23 39 folded in (the 15:15 decision). C10 (124[17]) −0.6 K again at the display 16:22 (owner), so heat and COP are comparable from then on, not 15:06–16:22. DP 126 [0], [1] = C13 / C14 B- and C-phase current compensation 0.3 / 8.2 A (mA in the cloud), both written by the update (0 before); effect unknown, watched by `hydro` Im / W. The reset confirmed three positions: 119[0] = pump mode (F04), 118[17] = function (F01), 118[15] = P26. **After any firmware update: `bash tools/shadow_snapshot.sh` first.**

- **Live table:** R12 35 Hz (DP 120[2]; 40 factory), frequency points 30 … 85 in 5 Hz steps (DP 119[10]–120[1]; **points 9 / 10 at 45 / 65 since 12-16 08:45** (owner go 08:42, written in an off period; the second write of the day after A16 200 at 08:39, the owner widened the one-write rule; A16 is judged on the floor phase, R08 on the boost, `hydro --by opening` phase rows; the boost threshold in the tool is point 9 − 2 (43 Hz at 45); the speed step reads a wash on band 01, the clean control (opening 300, probe 9–10, unchanged): boost ofid 0.433 at 44 Hz against 0.428 at 49 (81 against 179 rows), hypothesis D holds, E null within the quantisation, the ten-run reading on 12-17 morning is the formality (findings 12-17 00:0x); predictions, impacts and the watch list in findings 12-16 08:45: boost Te, c-Te, fan rpm, discharge − outlet, run length, starts/h, `alerts`, a cold start with no floor phase; 50 / 65 from 12-09 04:4x, owner go 04:23; 55 / 70 from 03:33, one run; 60 / 65 from 02:22, two runs; all on prediction A at probe +1; 70 / 75 before), the boost's speed setting, plan § 5a, judged by `window` kWh integration at matched probe, `hydro` boost Te and pinned minutes; point 10 at 65 serves starts at or below about −3 and relies on the 7 K band targets to close the valve in modulation (12-08 06:30),
  A33 80 (band 03 lower limit, 122[16]), bands 02 / 04 limits 80 (122[15], [17]), minimum opening 0x0061 70 (123[3], labelled hot-water, floors
  heating too), **A42 80 P (`123[5] = 40`, `0x0062 = 0x0028` since 12-18 21:36:02, Stage 2; `A41` / `123[4] = 2`, `0x0041 = 0x0031`; Stage 1 at 250 P 19:12–21:36 closed on homing `235 -> 539 -> 250` and startup `250 -> 300` `10 s` lead; 3 parks at `80` and 2 full runs from `80 -> 300` verified healthy through `23:55`, `0` alerts, `0` floor spans; `24 h` `A42` watcher replaced at `23:56` with fixed `param_watch.sh` `PID 720226` reverting to factory `175`; made for stops at `probe <= +2 C`, none seen at 80 yet, first cold night forecast 12-26/27, judge in findings 12-25 05:29; no defrost at 80 yet; `eevfloor` 171 `lim=80` spans + 35 earlier-floor spans = 206 total, 0 `DmO < 5 K`, real bus `SH` min 1.4 K)**, A01 25 s (121[4]; 30 factory; 30 again 12-10 06:13–07:18 as the dry-tail test, reverted on owner go 07:18; the "3 % lower" verdict was withdrawn 12-10 16:44: the later 25 s runs read the same once they shortened, so the A01 effect is not shown, findings 12-10 07:17, 16:44), heating opening ladder 350, 300, **200**, 200, 160, 190, 120, 100 (121[17]–122[4]; **A16 260 → 200 at 12-16 08:40, owner go 08:36**, band 02 = probe 3–7, its runs never pinned at 260, day one read prediction A met: band 02 runs 0.43–0.48 of ideal at probe 3–7 and 16 pinned samples in the 200 group, the second night is the rest of the judge (`bands`, `hydro --by opening --probe 4 7`; findings 12-16 08:40, 12-17 00:0x); A18 140 → 160 at 12-08 17:31, owner go 17:30, never started at 140), band target superheat
  7, 6, 6, 7, 7, 4, 4, 4 K (121[5–12]; A05 / A06 5 / 4 → 7 K standing since 12-08 16:46, owner go 16:44, judged by `phases --by period`), D06 70, in/out compensation −0.6 K, **P22 on since 12-20 11:24, P05 44 (owner, 12-23 17:05; inactive while P22 is on)**, P26 4 (bus 0x00CF), **P24 6 (7 on 12-23 14:46–20:58), P23 written by the rule below (40 since 12-23 13:00)**; the 6 / 39 pair ran 12-14 16:01 to 12-16 07:56 (P23 38 → 39 on owner go 15:15 after the first night on 6/38: probe 3.5–5.8, room 24.1 → 23.8 falling where 7/34 held 24.0–24.3 at the same probe; the curves cross at +10 °C, so the 1–6 °C band gets 0.4–0.9 K less water, a band the 20:53 prediction skipped; 6/39 crosses 7/34 at +4, findings 12-14 15:04; 6/38 from 12-13 20:53 / 20:54, owner go 20:49: the room rose from 24.01 at probe > 6 to 24.37 at ≤ −1 with 7 / 34, a cold-side miss corrected by the slope, findings 12-13 20:53; P23 34 from 12-10 about 05:30, 35 from 12-09 02:33; P24 7 from the 12-08 23:42 curve step, owner go 23:41, for a room of 23.8–24.0; P23 had read 29 since 16:29, set by the owner at the app or display (confirmed 12-09 00:01)), P01 5 (owner at the app 12-09 08:55 on my recommendation; 4 from 03:29 to 08:55, 3 from about 02:50 for faster analysis cycles; judged by starts/h and run length at matched probe: day one `window` 08:50–12:59 1.44 starts/h at probe 2–9, prediction met on the window figure, matched-probe pair not yet on record, findings 17:30), P14 6, circulation pump Manual 80 %
  (1.82 m³/h), mode Smart. The ambient probe sits on the shaded intake side since 12-08 12:54; the owner reseated it about 18:25 (handling rows 18:21 to 18:35, probe 1 → 14 → 1 °C with the compressor off, findings 18:42; drop probe-binned figures in that span).
- **One heating curve in HA** (`heat_pump_tariff_p23_schedule`, the only automation that writes P23 and P22; live since SWITCH_OVER_STAMP): water target = the line through `input_number.heat_pump_water_at_minus_5` (46.5) and `_at_plus_5` (40.5), never under `heat_pump_water_mild` (38); + / - `heat_pump_tariff_shift` (2.0 K) in a lower block that a higher one follows / in a higher block; + 1.5 K per K the room is under its target, at most 2 K either way, the target `heat_pump_room_target` (24.0) itself moving + / - `heat_pump_room_swing` (0.4 K) with the tariff. P23 = outdoor + (water - 20) / (P24 / 10), P24 8. Runs at half past every hour (leaves a P23 within 0.9 steps), at 07:00 / 13:00 / 16:00 / 22:00, 5 s after a helper or P24 change and on Away; no HA-start trigger; switches the curve (P22) on when it is off. Idle until the water at -5 is above the water at +5. P23 has no timeline rows while `ha_curve` is not 0 (read it from the recorder; every helper edit gets a new `ha_curve` number and a row). Start values, replay and predictions: findings 12-25 09:31 and 09:46. After an edit: `uv run --with jinja2 --with pyyaml python tools/test_heating_rule.py`; `replay OUTDOOR ROOM [SLOPE SHIFT SWING]` runs it over recorder rows.
- **Watcher:** none running (checked 12-25 04:00). The last one, A42 (`param_watch.sh parameter_group_6 5 175`, LABEL=A42, revert to factory 350 P = 175 stored), was armed on the Odroid 12-18 23:56:27 for 24 h but its log stops at 12-19 04:33:59: the Odroid reboots at 05:00 on odd days (root cron) and a watcher does not survive it. No revert up to there; 123[5] still reads 40 (80 P) on 12-25. A16 ended the same way (armed 12-16 09:26:52, log stops 12-17 04:38:16, no revert). A18 ran its full 24 h (12-09 17:28 to 12-10 17:28, 0 reverts). Logs: `tools/logs/param_watch_*.log` on the Odroid.
- **Notification rules (HA automations):** the open-valve signature (`heat_pump_open_valve_modulation`), a running superheat below 1 K for 2 min (`heat_pump_wet_suction`) and a discharge − outlet
  below 3 K for 3 min in a run ≥ 15 min old (`heat_pump_discharge_collapse`); both replayed 12-02..12-08 with 0 fires (`alerts`, findings 12-08 16:58). The open-valve rule is 38–68 Hz, valve > 120, superheat ≥ 4 K and run age ≥ 15 min (inside the template, so the hold starts once the run is old enough) for 15 min, since 12-09 17:27 (every boost sits in the band since points 50 / 65; `alerts` replays it: fires only on the 12-08 branch, findings 12-09 17:22 and 17:30).
- **Bus (RS485 sniffer, 12-10):** **powered permanently from the display's 12 V (CN1 red / white) since 12-16 23:31 (owner 23:36); replies 25 / min, every `*_best` reading is the bus value again from 23:31** (the pump was off 23:04:23 to 23:34:36 for the wiring, its restart an "after a power cut" start; findings 12-16 23:4x); from 12-11 13:06 to that instant every merged reading came from Tuya (findings 12-13 20:53). Receive-only tap on CN1 yellow / blue (the display's spare terminals carry nothing), reached over COMEX WireGuard (peer 10.88.0.10; the Odroid routes only that /32). Since 12-18 03:40 the same board relays Gree/EWPE UDP 7000 by adapter MAC (`docs/components/gree_relay/`), since 12-25 for the Odroid (10.88.0.11) only; since 12-18 15:3x (`hp::frame_gate` + `hp::due_gate`) fast (10 s) and slow (30 s) bus sensors publish synchronously on one frame clock and flush immediately on compressor/defrost transitions (`findings 12-18 15:42`); the Tuya path stays the fallback. The bus gives finer steps of the same sensors, not a more accurate one. Open: the floor superheat by bus (prediction for the night 12-10/11, findings 12-10 16:44), the chassis and backup heater flags on a cold night and the unidentified registers 0x0036 / 0x0037 (0x0032 is the machine current, 0x002D is not the heatsink); reference doc § Modbus protocol, tracker items 22, 23.
- **Bands:** first opening 300 = band 01 (probe 8–11), 200 = band 02 (probe 3–7) and band 03 (probe ≤ 3) since A16 260 → 200 at 12-16 08:40. Day one at 200 met prediction A (band 02 runs 0.43–0.48 of ideal at probe 3–7, 16 pinned samples); the second night is the rest of the judge (findings 12-16 08:13, 08:33, 12-17 00:0x). Band 01's low figure at 300 is not attributed to the valve (findings 12-16 08:33, 12-10 18:59).
- **Boost-loss spec after the 12-17 00:1x audit:** the two observations read as one start transient (`gap` table B at matched age), the A05 7 → 6 test is dropped (the band target does not set the boost superheat: band 03 at 7 K reads 4.7 K on the bus against 5.6–5.9 for the 6 K bands), A and F are reopened as untested, J (warm-up) is the leading candidate, and the 45 Hz step is judged on `window` el/heat and starts/h at matched probe, not reverted on ofid. First bus pinned-floor superheat: 1.7 K median (13 rows, 23:35 run). Three tool steps queued in the spec under J and C''.
- **Away (owner "away mode should only run the heat pump in lower tariff blocks"):** `input_boolean.heat_pump_away`. Higher-tariff block: P23 0 (target 20 °C at 0 °C outside and above; the compressor starts only if the return falls to target − P01 − 1; the circulation pump runs on). Lower-tariff block: the curve lowered by `input_number.heat_pump_away_cut` (8.5 K), no tariff or room term. Off: the normal value at once, nothing saved. The restart differential (P01) is not part of it.
- **Gree indoors (12-18 04:07):** hass-gree `gree_custom` 5.0.12 on the Odroid, local only, host `10.88.0.10`. `climate.ch_s12ftxq_27a9` is the adapter `502cc69f27a9` (off, target 25 °C, room sensor 20 °C). The bind asks for outdoor temperature, humidity, compressor frequency and temperature, both coil temperatures and cumulative energy; this adapter answers none of them, so those entities do not exist. `502cc69f267d` is not on the LAN yet. `restore_states` is off.
- **Pending owner decisions** (design `docs/heatpump_band_design_2026-12-08.md` § 7, tracker `docs/heatpump_potential_optimisations.md`):
  a forced DP 1 off / on at probe ≤ −5 for the first band 04 start at 160; whether `DMO_REVERT=1`; band 04 target superheat (A06) 6 K as a later
  single-night step if the defrost rate or the descent figures ask for it; band 03 A17 → 160 after a start at 160;
  P14 7 after two nights; A01 20 s and the opening steps on alternating nights; the curve P24 6 with P23 by the rule (6 / 39 from 12-14 16:01 to 12-16 07:56; target = 20 + P24/10 × (P23 − ambient), so P23 alone is a parallel shift of 0.6 K per step at P24 6) is judged by hourly `room` binned by probe over three nights, OFF hours left out and the P23 in force named per row, the 1–6 °C band included, against the 7/34 control rows (findings 12-14 15:04, 16:35); owner 12-10 05:47: a miss on one side only is corrected by the slope, rotated about +1 °C (P24 8 / P23 30 steeper, P24 6 / P23 39–40 flatter), not by moving P23 up and down; findings 12-10 05:55; the cycling plan `docs/heatpump_cycling_plan_2026-12-09.md` § 6 order (P01 5 first, then R12 32 / 30 with
  the gauge and resonance gates the owner would have to drop, Silent above −2 by automation, the pause after its room count).

How the pump behaves (the two valve states, the poor branch, run logic, the "looks broken, isn't" table):
`docs/heatpump_manuals_and_parameters.md` § What is normal now. What never to do and the checklists: `.claude/rules/`.
