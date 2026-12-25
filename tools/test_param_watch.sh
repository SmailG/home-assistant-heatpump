#!/bin/bash
# End-to-end tests of param_watch.sh (LOCAL=1) against a stub recorder and a stub cloud: nothing here reaches the Odroid or the pump.
# Usage: bash tools/test_param_watch.sh [path to param_watch.sh]   exit 0 = all passed. Cases run side by side, about 10 s.
SRC=${1:-$(cd "$(dirname "$0")" && pwd)/param_watch.sh}
ROOT=$(mktemp -d "${TMPDIR:-/tmp}/param_watch_test.XXXXXX") || exit 1
AT="2026-12-20 03:00"
AT_S=$(date -j -f "%Y-%m-%d %H:%M:%S" "$AT:00" +%s 2>/dev/null || date -d "$AT" +%s)
G="parameter_group_6 5 175"

# new NAME: a directory with the script, stub helpers, a stub docker (value in $D/value, writes in $D/writes) and an empty recorder; sets D
new() {
  D=$ROOT/$1; mkdir -p "$D/bin"; cp "$SRC" "$D/param_watch.sh"; : >"$D/param_write.py"; : >"$D/shadow_read.py"; : >"$D/writes"; echo 40 >"$D/value"
  sed -i.bak "s#file:/srv/nvme[^?]*?mode=ro#file:$D/ha.db?mode=ro#" "$D/param_watch.sh"
  cat >"$D/bin/docker" <<'EOF'
#!/bin/bash
# docker exec -i homeassistant python3 - GROUP [INDEX VALUE]
D=$(cd "$(dirname "$0")/.." && pwd)
if [ $# -eq 8 ]; then
  echo "$6 $7 $8" >>"$D/writes"
  [ -e "$D/hang" ] && [ "$(wc -l <"$D/writes")" -eq 1 ] && exec sleep 60
  [ -e "$D/neverland" ] && { echo "NOT CONFIRMED: stub"; exit 0; }
  echo "$8" >"$D/value"; echo "changed indexes: [$7] OK"
else
  [ -e "$D/noread" ] || echo "123 $6 [1, 2, 3, 4, 2, $(cat "$D/value"), 9]"
fi
EOF
  chmod +x "$D/bin/docker"
  sqlite3 "$D/ha.db" "create table states_meta(metadata_id integer primary key, entity_id text); create table states(state text, last_updated_ts real, metadata_id int);"
}
# row SENSOR VALUE EPOCH
row() { sqlite3 "$D/ha.db" "insert into states_meta(entity_id) select 'sensor.heat_pump_$1' where not exists (select 1 from states_meta where entity_id='sensor.heat_pump_$1'); insert into states select '$2', $3, metadata_id from states_meta where entity_id='sensor.heat_pump_$1';"; }
# base EPOCH HZ EEV SH DIS PROBE: a full set of readings 5 min before EPOCH, running (or off) since 1 h before it, and a heartbeat at EPOCH
base() {
  row compressor_frequency_best 0 $(($1 - 7000)); row compressor_frequency_best "$2" $(($1 - 3600)); row main_eev_best "$3" $(($1 - 300)); row suction_superheat_best "$4" $(($1 - 300))
  row discharge_gas_best "$5" $(($1 - 300)); row discharge_minus_outlet 10 $(($1 - 300)); row ambient_best "$6" $(($1 - 20000)); row fault_bitmap 0 $(($1 - 9000)); row fault_code 0 $(($1 - 9000)); row other 1 "$1"
}
run() { (cd "$D" && PATH="$D/bin:$PATH" LOCAL=1 LABEL=T POLL_S=${POLL_S:-1} CMD_T=${CMD_T:-5} timeout -k 2 40 bash param_watch.sh "$@" >"$D/out" 2>&1; echo $? >"$D/rc"); }
replay() { AT=$AT run $G replay; }
log() { cat "$D"/logs/*.log 2>/dev/null; }
fail() { echo "$1" >>"$D/failed"; }
has() { grep -qF -- "$1" || fail "missing: $1"; }
hasnt() { grep -qF -- "$1" && fail "unexpected: $1"; }
writes() { [ "$(wc -l <"$D/writes" | tr -d ' ')" "$1" "$2" ] || fail "writes $(wc -l <"$D/writes") not $1 $2"; }
rc() { [ "$(cat "$D/rc")" = "$1" ] || fail "exit $(cat "$D/rc"), expected $1"; }

# ---- the live path
c_fault_to_revert() { local n; n=$(date +%s); base $n 0 80 8 40 1; row fault_bitmap 8 $n; run $G 1
  log | has "armed: parameter_group_6[5] reads 40 now"; log | has "REVERT T"; log | has "=175 (attempt 1)"; log | has "watcher done after revert"; writes -eq 1; rc 0
  [ "$(cat "$D/writes")" = "parameter_group_6 5 175" ] || fail "wrong write: $(cat "$D/writes")"; }
c_brief_fault() { local n; n=$(date +%s); base $n 0 80 8 40 1; row fault_code 7 $((n - 20)); row fault_code 0 $((n - 10)); run $G 1; log | has "fault 7"; writes -eq 1; }
c_healthy_then_killed() { local n p; n=$(date +%s); base $n 35 110 3 57 1; (cd "$D" && PATH="$D/bin:$PATH" LOCAL=1 LABEL=T POLL_S=3 exec bash param_watch.sh $G 1 >/dev/null 2>&1) & p=$!
  sleep 5; kill -TERM $p; wait $p; [ $? = 143 ] || fail "exit not 143"; log | has "alive: hz=35"; log | has "killed by a signal"; log | hasnt "FAILED POLL"; writes -eq 0; }
c_never_lands() { local n; n=$(date +%s); base $n 0 80 8 40 1; row fault_bitmap 8 $n; : >"$D/neverland"; POLL_S=0 run $G 1 & sleep 6; pkill -TERM -f "$D/bin/none" ; kill %1 2>/dev/null; wait
  log | has "NOT CONFIRMED: stub"; log | has "OWNER MUST SET T"; log | hasnt "watcher done"; writes -ge 5; }
c_hung_write() { local n; n=$(date +%s); base $n 0 80 8 40 1; row fault_bitmap 8 $n; : >"$D/hang"; CMD_T=1 run $G 1; writes -eq 2; log | has "watcher done after revert"; }
c_blind() { local n; n=$(date +%s); base $n 35 110 3 57 1; (POLL_S=1 run $G 1) & sleep 3; row compressor_frequency_best unavailable $(date +%s); sleep 3; row fault_bitmap 8 $(date +%s); wait
  log | has "FAILED POLL: compressor frequency is 'unavailable'"; log | has "REVERT T"; writes -eq 1; }
# ---- not armed
c_no_helper() { base "$(date +%s)" 0 80 8 40 1; rm "$D/param_write.py"; run $G 1; rc 2; log | has "NOT ARMED"; }
c_no_cloud() { base "$(date +%s)" 0 80 8 40 1; : >"$D/noread"; run $G 1; rc 2; log | has "cannot be read from the pump"; }
c_nothing_to_revert() { base "$(date +%s)" 0 80 8 40 1; echo 175 >"$D/value"; run $G 1; rc 2; log | has "already reads 175"; }
c_no_probe() { local n; n=$(date +%s); base $n 0 80 8 40 1; sqlite3 "$D/ha.db" "delete from states where metadata_id in (select metadata_id from states_meta where entity_id like '%ambient%')"; run $G 1; rc 2; log | has "NOT ARMED: a reading is missing"; }
c_no_log() { base "$(date +%s)" 0 80 8 40 1; : >"$D/logs"; run $G 1; rc 2; has "not writable" <"$D/out"; }
c_arguments() { local a; for a in "parameter_group_6 5 175 08" "parameter_group_6 5 175 0" "parameter_group_6 5 175 1.5" "parameter_group_6 5 175 histroy" "parameter_group_6 5 175" "parameter_group_7 5 175 1" "parameter_group_6 x 175 1"; do run $a; rc 2; done
  run parameter_group_6 "" 175 1; rc 2; [ ! -e "$D/logs" ] || fail "bad arguments got as far as the log"; }
# ---- decisions on recorded data (replay)
c_quiet() { base $AT_S 35 110 3 57 1; replay; has "decision: none" <"$D/out"; has "bad=no" <"$D/out"; }
c_replay_never_writes() { base $AT_S 35 110 3 57 1; row fault_code 7 $((AT_S - 600)); replay; has "REVERT T" <"$D/out"; has "dry run" <"$D/out"; writes -eq 0; }
c_silent_recorder() { base $((AT_S - 700)) 35 110 3 57 1; replay; has "recorder silent" <"$D/out"; has "decision: none" <"$D/out"; }
c_defrost_blind_window() { base $AT_S 40 80 30 57 1; row main_eev_best 450 $((AT_S - 280)); row main_eev_best 100 $((AT_S - 100)); replay; has "recovery=1" <"$D/out"; has "decision: none" <"$D/out"; }
c_defrost_window_ends() { base $AT_S 40 100 30 57 1; row main_eev_best 450 $((AT_S - 1201)); replay; has "recovery=0" <"$D/out"; has "superheat 30" <"$D/out"; }
c_homing_sweep_is_no_defrost() { base $AT_S 0 80 8 40 1; row main_eev_best 548 $((AT_S - 250)); row main_eev_best 80 $((AT_S - 230)); replay; has "recovery=0" <"$D/out"; has "onsets4h=0" <"$D/out"; }
c_start_edge() { base $AT_S 0 200 16 40 1; row compressor_frequency_best 29 $((AT_S - 30)); replay; has "sh=16.0/16.0" <"$D/out"; has "decision: none" <"$D/out"; }
c_two_reads() { base $AT_S 40 200 3 57 1; row suction_superheat_best 20 $((AT_S - 30)); replay; has "sh=3.0/20.0" <"$D/out"; has "decision: none" <"$D/out"; }
c_stuck_valve() { base $AT_S 0 80 9 40 1; row compressor_frequency_best 39 $((AT_S - 200)); replay; has "did not leave the park" <"$D/out"; }
c_valve_opened() { base $AT_S 0 200 9 40 1; row compressor_frequency_best 39 $((AT_S - 200)); replay; has "decision: none" <"$D/out"; }
onset() { row main_eev_best 450 $((AT_S - $1)); row main_eev_best 100 $((AT_S - $1 + 180)); }
c_three_defrosts() { base $AT_S 35 100 3 57 -1; row compressor_frequency_best 35 $((AT_S - 14000)); sqlite3 "$D/ha.db" "delete from states where state='0' and last_updated_ts=$((AT_S - 7000))"; onset 13000; onset 7000; onset 2000; replay; has "3 defrost onsets" <"$D/out"; }
c_three_mild_defrosts() { base $AT_S 35 100 3 57 3; row compressor_frequency_best 35 $((AT_S - 14000)); sqlite3 "$D/ha.db" "delete from states where state='0' and last_updated_ts=$((AT_S - 7000))"; onset 13000; onset 7000; onset 2000; replay; has "onsets4h=0" <"$D/out"; has "decision: none" <"$D/out"; }
# a query that fails (the defrost lookup, the only one with 21600 and 440) is a minute that cannot be judged, not "no defrost"
c_query_fails() { base $AT_S 40 450 30 57 1; printf '#!/bin/bash\ncase "$*" in *"max(s.last_updated_ts)"*) exit 5;; esac\nexec %s "$@"\n' "$(command -v sqlite3)" >"$D/bin/sqlite3"; chmod +x "$D/bin/sqlite3"; replay; has "bad=query failed" <"$D/out"; has "decision: none" <"$D/out"; }
c_history_counts() { base $AT_S 35 110 3 57 1; row fault_code 7 $((AT_S - 100)); FROM="2026-12-20 02:55" TO="$AT" run $G history; has "1 revert episodes" <"$D/out"; has "5 minutes read" <"$D/out"; writes -eq 0; }
c_history_of_nothing() { FROM="2026-12-20 02:55" TO="$AT" run $G history; rc 1; has "NOT A PROOF" <"$D/out"; FROM="2026-12-20 02:55" TO="" run $G history; rc 2; }

CASES=$(declare -F | awk '{print $3}' | grep '^c_')
for c in $CASES; do (new "$c"; $c) >/dev/null 2>&1 & done; wait
nf=0; n=0; for c in $CASES; do n=$((n + 1)); [ -e "$ROOT/$c/failed" ] && { nf=$((nf + 1)); echo "FAIL $c: $(tr '\n' ';' <"$ROOT/$c/failed")"; }; done
[ $nf = 0 ] && { echo "param_watch end to end: all $n passed"; rm -r "$ROOT"; exit 0; }
echo "param_watch end to end: $nf of $n FAILED, kept in $ROOT"; exit 1
