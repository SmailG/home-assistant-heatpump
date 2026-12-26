#!/bin/bash
# End-to-end tests of param_watch.sh (LOCAL=1) against a stub recorder and a stub cloud: nothing here reaches the Odroid or the pump.
# Usage: bash tools/test_param_watch.sh [path to param_watch.sh]   exit 0 = all passed. Cases run side by side, JOBS=30 at a time, under a minute; ONLY="c_arm c_quiet" runs those.
SELF=$(cd "$(dirname "$0")" && pwd); SRC=${1:-$(cd "$(dirname "$0")" && pwd)/param_watch.sh}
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
  command -v flock >/dev/null || printf '#!/bin/bash\nexec python3 -I -c "import fcntl,sys\ntry: fcntl.flock(int(sys.argv[-1]), fcntl.LOCK_EX | fcntl.LOCK_NB)\nexcept OSError: sys.exit(1)" "$@"\n' >"$D/bin/flock"
  cat >"$D/bin/systemctl" <<'EOF'
#!/bin/bash
# systemctl --user is-enabled|is-active|restart|stop UNIT
D=$(cd "$(dirname "$0")/.." && pwd)
case "$2" in
  is-enabled) [ ! -e "$D/disabled" ];;
  is-active) echo active;;
  restart) [ -e "$D/nostart" ] && exit 1; [ -e "$D/blindunit" ] && : >"$D/noread"   # like systemd: nothing of the caller's environment
    env -i PATH="$PATH" HOME="$HOME" LOCAL=1 POLL_S=1 CMD_T=5 bash "$D/param_watch.sh" resume >"$D/unit.out" 2>&1 & echo $! >"$D/unit.pid";;
  stop) [ -e "$D/nostop" ] && exit 1; [ -e "$D/unit.pid" ] && { p=$(cat "$D/unit.pid"); kill -TERM "$p" 2>/dev/null; while kill -0 "$p" 2>/dev/null; do sleep 0.1; done; }; exit 0;;
esac
EOF
  printf '#!/bin/bash\nD=$(cd "$(dirname "$0")/.." && pwd)\n[ -e "$D/nohook" ] && { echo x >>"$D/hook_tries"; exit 22; }\necho "$*" >>"$D/told"\n[ -e "$D/noautomation" ] || sqlite3 -cmd ".timeout 8000" "$D/ha.db" "insert into states_meta(entity_id) select \x27automation.heat_pump_message_from_the_parameter_watcher\x27; insert into states select \x27on\x27, $(date +%%s), max(metadata_id) from states_meta"\n' >"$D/bin/curl"
  printf '#!/bin/bash\n[ -e "$(cd "$(dirname "$0")/.." && pwd)/nolinger" ] && echo Linger=no || echo Linger=yes\n' >"$D/bin/loginctl"
  # no test may reach the Odroid, whatever is broken in the script under test (12-26: a mutant without the LOCAL check ran 20 s against it)
  printf '#!/bin/bash\necho "ssh $*" >>"$(cd "$(dirname "$0")/.." && pwd)/ssh_called"; exit 255\n' >"$D/bin/ssh"
  : >"$D/told"; chmod +x "$D"/bin/*
  sqlite3 -cmd ".timeout 8000" "$D/ha.db" "create table states_meta(metadata_id integer primary key, entity_id text); create table states(state text, last_updated_ts real, metadata_id int);"
}
# row SENSOR VALUE EPOCH
row() { sqlite3 -cmd ".timeout 8000" "$D/ha.db" "insert into states_meta(entity_id) select 'sensor.heat_pump_$1' where not exists (select 1 from states_meta where entity_id='sensor.heat_pump_$1'); insert into states select '$2', $3, metadata_id from states_meta where entity_id='sensor.heat_pump_$1';"; }
# base EPOCH HZ EEV SH DIS PROBE: a full set of readings 5 min before EPOCH, running (or off) since 1 h before it, and a heartbeat at EPOCH
base() {
  row compressor_frequency_best 0 $(($1 - 7000)); row compressor_frequency_best "$2" $(($1 - 3600)); row main_eev_best "$3" $(($1 - 300)); row suction_superheat_best "$4" $(($1 - 300))
  row discharge_gas_best "$5" $(($1 - 300)); row discharge_minus_outlet 10 $(($1 - 300)); row ambient_best "$6" $(($1 - 20000)); row fault_bitmap 0 $(($1 - 9000)); row fault_code 0 $(($1 - 9000)); row other 1 "$1"
}
run() { (cd "$D" && PATH="$D/bin:$PATH" LOCAL=1 LABEL=T POLL_S=${POLL_S:-1} CMD_T=${CMD_T:-5} timeout -k 2 40 bash param_watch.sh "$@" >"$D/out" 2>&1; echo $? >"$D/rc"); }
replay() { AT=$AT run $G replay; }
log() { cat "$D"/logs/*.log 2>/dev/null; }
state() { echo "parameter_group_6 5 175 ${2:-40} $(( $(date +%s) + $1 )) ${3:-0} ${4:-0} T" >"$D/watch.state"; }  # state SECONDS_LEFT [ARMED] [PENDING] [DMO_REVERT]
resume() { (cd "$D" && PATH="$D/bin:$PATH" LOCAL=1 POLL_S=${POLL_S:-1} CMD_T=${CMD_T:-5} BLIND_N=${BLIND_N:-30} timeout -k 2 40 bash param_watch.sh resume >"$D/out" 2>&1; echo $? >"$D/rc"); }
watch() { state "${1:-3600}"; resume; }
bg() { (cd "$D" && PATH="$D/bin:$PATH" LOCAL=1 POLL_S=${POLL_S:-1} CMD_T=${CMD_T:-5} exec bash param_watch.sh resume >/dev/null 2>&1) & p=$!; }  # sets p, the watcher's own pid
gone() { [ ! -e "$D/watch.state" ] || fail "watch.state left behind: $(cat "$D/watch.state")"; }
kept() { [ -e "$D/watch.state" ] || fail "watch.state is gone"; }
told() { [ "$(grep -c "$1" "$D/told")" = "$2" ] || fail "told '$1' $(grep -c "$1" "$D/told") times, expected $2"; }
fail() { echo "$1" >>"$D/failed"; }
has() { grep -qF -- "$1" || fail "missing: $1"; }
hasnt() { grep -qF -- "$1" && fail "unexpected: $1"; }
writes() { [ "$(wc -l <"$D/writes" | tr -d ' ')" "$1" "$2" ] || fail "writes $(wc -l <"$D/writes") not $1 $2"; }
rc() { [ "$(cat "$D/rc")" = "$1" ] || fail "exit $(cat "$D/rc"), expected $1"; }

# ---- the live path
c_fault_to_revert() { local n; n=$(date +%s); base $n 0 80 8 40 1; row fault_bitmap 8 $n; watch
  log | has "armed: parameter_group_6[5] until="; log | has "REVERT T"; log | has "=175 (attempt 1)"; log | has "watcher done after revert"; writes -eq 1; rc 0; gone; told "T was put back" 1; told "fault 8" 1; told "^-fsS .*title=Heat pump watcher: T was put back .*message=Reason: fault 8" 1
  [ "$(cat "$D/writes")" = "parameter_group_6 5 175" ] || fail "wrong write: $(cat "$D/writes")"; }
c_brief_fault() { local n; n=$(date +%s); base $n 0 80 8 40 1; row fault_code 7 $((n - 20)); row fault_code 0 $((n - 10)); watch; log | has "fault 7"; writes -eq 1; }
c_healthy_then_killed() { base "$(date +%s)" 35 110 3 57 1; state 3600; POLL_S=3 bg; until_log "alive: "; kill -TERM $p; wait $p; [ $? = 143 ] || fail "exit not 143"
  log | has "alive: hz=35"; log | has "killed by a signal"; log | hasnt "FAILED POLL"; writes -eq 0; kept; told . 0; }
c_never_lands() { local n; n=$(date +%s); base $n 0 80 8 40 1; row fault_bitmap 8 $n; : >"$D/neverland"; state 3600; POLL_S=0 bg; until_told "could NOT be put back"; until_log "(attempt 8)"; kill -TERM $p; wait $p
  log | has "NOT CONFIRMED: stub"; log | has "OWNER MUST SET T"; log | hasnt "watcher done"; writes -ge 7; kept; grep -q " 1 0 T$" "$D/watch.state" || fail "the unfinished revert is not marked"; told "could NOT be put back" 1; }
c_never_lands_hook_late() { local n; n=$(date +%s); base $n 0 80 8 40 1; row fault_bitmap 8 $n; : >"$D/neverland"; : >"$D/nohook"; state 3600; POLL_S=0 bg; until_log "did not take"; rm "$D/nohook"; until_told "could NOT be put back"; until_log "(attempt 9)"; kill -TERM $p; wait $p; told "could NOT be put back" 1; }
c_hung_write() { local n; n=$(date +%s); base $n 0 80 8 40 1; row fault_bitmap 8 $n; : >"$D/hang"; CMD_T=1 watch; writes -eq 2; log | has "watcher done after revert"; }
c_killed_in_a_hung_write() { local n; n=$(date +%s); base $n 0 80 8 40 1; row fault_bitmap 8 $n; : >"$D/hang"; state 3600; CMD_T=20 bg; until_log "== REVERT"; sleep 2; writes -eq 1; kill -KILL $p; wait $p; resume; rc 0; writes -eq 2; gone; told "T was put back" 1; }
c_owner_changed_it_meanwhile() { local n; n=$(date +%s); base $n 35 110 3 57 1; state 3600; (resume) & until_log " armed: "; echo 125 >"$D/value"; row fault_bitmap 8 "$(date +%s)"; wait; writes -eq 0; gone; told "was changed" 1; }
c_unreadable_value_still_reverts() { local n; n=$(date +%s); base $n 35 110 3 57 1; state 3600; (resume) & until_log " armed: "; : >"$D/noread"; row fault_bitmap 8 "$(date +%s)"; sleep 5; rm "$D/noread"; wait; writes -ge 1; gone; told "T was put back" 1; }
c_owner_during_the_retries() { local n; n=$(date +%s); base $n 0 80 8 40 1; row fault_bitmap 8 $n; : >"$D/neverland"; state 3600; bg; until_log "(attempt 1)"; echo 100 >"$D/value"; until_told "was changed"; until_log "the watch is over"; kill -TERM $p 2>/dev/null; wait $p; [ "$(cat "$D/value")" = 100 ] || fail "the owner's value was overwritten"; gone; told "was changed.*It had tried" 1; }
c_already_at_the_revert_value() { base "$(date +%s)" 35 110 3 57 1; state 3600; (resume) & until_log " armed: "; echo 175 >"$D/value"; row fault_bitmap 8 "$(date +%s)"; wait; told "T was put back" 1; told "was changed" 0; gone; }
c_blind_with_nobody_told() { base "$(date +%s)" 35 110 3 57 1; state 3600; (BLIND_N=2 resume) & until_log " armed: "; : >"$D/nohook"; row compressor_frequency_best unavailable "$(date +%s)"; until_log "did not take"; row compressor_frequency_best 35 "$(date +%s)"; sleep 3; rm "$D/nohook"; until_told "not guarded for a while"; sleep 2; row fault_bitmap 8 "$(date +%s)"; wait; told "not guarded for a while" 1; told "readings are back" 0; }
# what is written in two places: the webhook and the automation's name here and in Home Assistant's file, and the unit's settings
c_contract() { local H; H=$(dirname "$SELF"); grep -q "webhook_id: $(sed -n 's#.*/api/webhook/\([a-z_]*\)}.*#\1#p' "$SRC")\$" "$H/config/heatpump_automations.yaml" || fail "the webhook id differs"
  [ "automation.$(sed -n '/^- id: heat_pump_watcher_message/,/alias:/s/.*alias: "\(.*\)"/\1/p' "$H/config/heatpump_automations.yaml" | tr 'A-Z' 'a-z' | sed 's/[^a-z0-9][^a-z0-9]*/_/g')" = "$(sed -n 's/^HOOK_AUTOMATION=\([a-z_.]*\);.*/\1/p' "$SRC")" ] || fail "the automation's name differs"
  has "Environment=LOCAL=1" <"$H/tools/hp-watch.service"; has "Restart=on-failure" <"$H/tools/hp-watch.service"; hasnt "SuccessExitStatus" <"$H/tools/hp-watch.service"; }
c_dmo_revert_is_kept() { local n; n=$(date +%s); base $n 35 110 3 57 1; row discharge_minus_outlet 3 $((n - 299)); state 3600 40 0 1; resume; writes -eq 1; log | has "DMO_REVERT=1"; told "T was put back" 1; }
c_dmo_only_logged() { local n; n=$(date +%s); base $n 35 110 3 57 1; row discharge_minus_outlet 3 $((n - 299)); watch 14; writes -eq 0; log | has "WARN discharge"; }
until_n() { local i; for i in $(seq 1 60); do [ "$(grep -c "$1" "$D/told")" -ge "$2" ] && return; sleep 0.3; done; fail "never told '$1' $2 times"; }
until_told() { local i; for i in $(seq 1 60); do grep -q "$1" "$D/told" && return; sleep 0.3; done; fail "never told '$1'"; }
until_log() { local i; for i in $(seq 1 60); do log | grep -qF -- "$1" && return; sleep 0.3; done; fail "never logged '$1'"; }
c_blind() { base "$(date +%s)" 35 110 3 57 1; state 3600; (BLIND_N=3 resume) & until_log " armed: "; row compressor_frequency_best unavailable "$(date +%s)"; until_told "is not guarded"; sleep 2; row compressor_frequency_best 35 "$(date +%s)"; until_told "guarded again"; sleep 1.1; row compressor_frequency_best unavailable "$(date +%s)"; until_n "is not guarded" 2; row compressor_frequency_best 35 "$(date +%s)"; until_n "guarded again" 2; sleep 2; row fault_bitmap 8 "$(date +%s)"; wait
  told "is not guarded" 2; told "guarded again" 2; log | has "FAILED POLL: compressor frequency is 'unavailable'"; writes -eq 1; }
c_blind_to_the_end() { base "$(date +%s)" 35 110 3 57 1; state 14; (BLIND_N=2 resume) & until_log " armed: "; row compressor_frequency_best unavailable "$(date +%s)"; wait; told "watch of T is over" 1; gone; log | hasnt " 0 polls could not"; }
c_blind_fault_still_acts() { base "$(date +%s)" 35 110 3 57 1; state 3600; (resume) & until_log " armed: "; row compressor_frequency_best unavailable "$(date +%s)"; sleep 2; row fault_bitmap 8 "$(date +%s)"; wait; writes -eq 1; }
c_hook_down() { local n; n=$(date +%s); base $n 0 80 8 40 1; row fault_bitmap 8 $n; : >"$D/nohook"; POLL_S=0 watch; rc 0; writes -eq 1; gone; [ "$(wc -l <"$D/hook_tries" | tr -d ' ')" = 15 ] || fail "$(wc -l <"$D/hook_tries") tries"; }
c_no_log() { local n; n=$(date +%s); base $n 0 80 8 40 1; row fault_bitmap 8 $n; : >"$D/logs"; watch; has "not writable" <"$D/out"; writes -eq 1; told "T was put back" 1; }
# ---- a restart (what the unit runs at boot)
c_resume_nothing() { resume; rc 0; has "nothing to resume" <"$D/out"; [ ! -e "$D/logs" ] || fail "a log for nothing"; }
c_resume_goes_on() { base "$(date +%s)" 35 110 3 57 1; watch 14; rc 0; log | has " reads 40 now"; log | has "passed without a revert; 0 polls"; writes -eq 0; gone; told . 0; }
c_resume_too_late() { base "$(date +%s)" 35 110 3 57 1; watch -5; rc 0; log | has "while it was not guarding"; log | hasnt " armed: "; gone; told "is over" 1; }
c_resume_finishes_revert() { state -5 40 1; resume; rc 0; writes -eq 1; log | has "REVERT T"; gone; told "T was put back" 1; }
c_resume_already_back() { echo 175 >"$D/value"; watch; rc 0; writes -eq 0; gone; told "back at its previous value" 1; }
c_resume_changed_by_owner() { base "$(date +%s)" 35 110 3 57 1; echo 125 >"$D/value"; watch 14; rc 0; writes -eq 0; gone; told "was changed" 1; state 3600 40 1; resume; rc 0; writes -eq 0; gone; told "was changed" 2; }
c_resume_waits_for_cloud() { base "$(date +%s)" 35 110 3 57 1; : >"$D/noread"; : >"$D/nohook"; state 25; (sleep 11; rm "$D/nohook"; sleep 4; rm "$D/noread") & resume; wait; rc 0; log | has "cannot resume yet"; log | has " armed: "; told "is not guarded" 1; told "guarded again" 1; gone; }
c_resume_never_ready() { base "$(date +%s)" 0 80 8 40 1; rm "$D/param_write.py"; watch 14; rc 0; log | hasnt " armed: "; told "param_write.py is missing" 2; writes -eq 0; gone; }
c_resume_no_fault_reading() { base "$(date +%s)" 0 80 8 40 1; sqlite3 -cmd ".timeout 8000" "$D/ha.db" "delete from states where metadata_id in (select metadata_id from states_meta where entity_id like '%fault%')"; watch 14; log | hasnt " armed: "; log | has "no fault reading"; }
c_fault_acts_with_a_reading_gone() { local n; n=$(date +%s); base $n 35 110 3 57 1; row suction_superheat_best unavailable $((n - 200)); state 3600; (BLIND_N=2 resume) & until_told "is not guarded"; writes -eq 0; row fault_bitmap 8 "$(date +%s)"; wait; writes -eq 1; told "a reading is missing (superheat none" 1; told "T was put back" 1; }
c_resume_damaged() { echo "parameter_group_6 5 175" >"$D/watch.state"; resume; rc 0; has "is not a watch" <"$D/out"; told "nothing is guarded" 1; gone; }
c_one_at_a_time() { base "$(date +%s)" 35 110 3 57 1; state 14; (resume) & until_log " armed: "; (cd "$D" && PATH="$D/bin:$PATH" LOCAL=1 timeout 20 bash param_watch.sh resume >"$D/second" 2>&1; echo $? >"$D/rc2"); wait
  [ "$(cat "$D/rc2")" = 4 ] || fail "the second watcher exited $(cat "$D/rc2")"; has "another watcher is running" <"$D/second"; }
c_kill_frees_lock() { base "$(date +%s)" 35 110 3 57 1; state 3600; POLL_S=30 bg; until_log "alive: "; sleep 1; kill -KILL $p; wait $p; watch 14; rc 0; log | has "passed without a revert"; }
c_not_on_the_mac() { state 3600; (cd "$D" && HOME=$D PATH="$D/bin:$PATH" LOCAL=0 timeout 10 bash param_watch.sh resume >"$D/out" 2>&1; echo $? >"$D/rc"); rc 2; has "never on the Mac" <"$D/out"; }
# ---- status and stop
stop() { (cd "$D" && PATH="$D/bin:$PATH" LOCAL=1 timeout 30 bash param_watch.sh stop >"$D/out" 2>&1; echo $? >"$D/rc"); }
c_status() { state 3600; mkdir "$D/logs"; echo "the last line" >"$D/logs/param_watch_T_1.log"; (cd "$D" && PATH="$D/bin:$PATH" LOCAL=1 bash param_watch.sh status >"$D/out"); has "unit: active" <"$D/out"; has "state: parameter_group_6 5 175 40" <"$D/out"; has "the last line" <"$D/out"; kept; }
c_stop_sees_a_watcher_outside_the_unit() { base "$(date +%s)" 35 110 3 57 1; state 3600; bg; until_log " armed: "; stop; rc 1; has "outside the unit" <"$D/out"; kept; kill -TERM $p; wait $p; stop; rc 0; gone; stop; rc 0; has "nothing was watched" <"$D/out"; }
c_stop_in_a_revert() { state 3600 40 1; stop; rc 3; has "IN THE MIDDLE OF A REVERT" <"$D/out"; gone; }
c_stop_fails() { state 3600; : >"$D/nostop"; stop; rc 1; kept; }
# ---- arm: proofs first, then the unit
armdb() { base "$(date +%s)" 35 110 3 57 -1; base $AT_S 35 110 3 57 -1; row compressor_frequency_best 35 $((AT_S - 14000)); sqlite3 -cmd ".timeout 8000" "$D/ha.db" "delete from states where state='0' and last_updated_ts=$((AT_S - 7000))"; onset 13000; onset 7000; onset 2000; row other 1 $((AT_S - 20000)); base $((AT_S - 30000)) 35 110 3 57 1; }
QUIET_OK="2026-12-19 18:40"
arm() { (cd "$D" && PATH="$D/bin:$PATH" LOCAL=1 LABEL=T POLL_S=1 CMD_T=5 ARM_WAIT=${ARM_WAIT:-10} TELL_WAIT=${TELL_WAIT:-2} QUIET_AT="${QUIET:-$QUIET_OK}" FIRE_AT="${FIRE:-$AT}" timeout -k 2 60 bash param_watch.sh $G arm 1 >"$D/out" 2>&1; echo $? >"$D/rc"); }
not_started() { gone; [ ! -e "$D/unit.pid" ] || fail "the unit was started"; }
c_arm() { armdb; DMO_REVERT=1 arm; rc 0; has "fires" <"$D/out"; has "reads 40 now" <"$D/out"; has "took the message" <"$D/out"; told "T is watched" 1; kept; grep -q " 0 1 T$" "$D/watch.state" || fail "DMO_REVERT is not kept: $(cat "$D/watch.state")"
  arm; rc 4; has "already recorded" <"$D/out"  # and not "another arm": the unit does not hold the arm lock
  stop; rc 0; has "nothing is watched" <"$D/out"; gone; log | has "killed by a signal"; writes -eq 0
  : >"$D/blindunit"; ARM_WAIT=3 arm; rc 1; has 'no "armed" line' <"$D/out"; gone; kill -0 "$(cat "$D/unit.pid")" 2>/dev/null && fail "the unit still runs"; }  # again within the minute: the first run's line is in the same log
c_arm_needs_quiet() { armdb; QUIET="$QUIET_OK,$AT" arm; rc 1; has "must do nothing" <"$D/out"; not_started; }
c_arm_needs_fire() { armdb; FIRE=$QUIET_OK arm; rc 1; has "must fire" <"$D/out"; not_started; }
c_arm_fires_on_good_data_only() { armdb; row compressor_frequency_best unavailable $((AT_S - 5)); row fault_code 7 $((AT_S - 5)); arm; rc 1; has "must fire" <"$D/out"; not_started; }
c_arm_overlap() { ( exec 8>>"$D/arm.lock"; PATH="$D/bin:$PATH"; flock -n 8; : >"$D/held"; sleep 6 ) & while [ ! -e "$D/held" ]; do sleep 0.1; done; arm; rc 4; has "another arm" <"$D/out"; not_started; wait; }
c_arm_bad_dmo() { DMO_REVERT=yes arm; rc 2; has "must be 0 or 1" <"$D/out"; not_started; }
c_arm_aged_out() { armdb; QUIET="2026-10-01 00:00" arm; rc 1; has "on good data" <"$D/out"; not_started; }
c_arm_needs_selftest() { armdb; sed -i.bak3 's/\[ "\$ons" -ge 3 \]/[ "$ons" -ge 2 ]/' "$D/param_watch.sh"; arm; rc 1; has "selftest: FAILURES" <"$D/out"; not_started; }
c_arm_needs_unit() { armdb; : >"$D/disabled"; arm; rc 2; has "not enabled" <"$D/out"; not_started; }
c_arm_needs_linger() { armdb; : >"$D/nolinger"; arm; rc 2; has "linger is off" <"$D/out"; not_started; }
c_arm_twice() { state 3600; arm; rc 4; has "already recorded" <"$D/out"; kept; }
c_arm_refuses_lost_options() { ONSET_PROBE_MAX=2 arm; rc 2; has "do not reach the unit" <"$D/out"; not_started; }
c_arm_nothing_to_revert() { armdb; echo 175 >"$D/value"; arm; rc 2; has "nothing to revert" <"$D/out"; not_started; }
c_arm_unreadable() { armdb; : >"$D/noread"; arm; rc 2; has "cannot be read" <"$D/out"; not_started; }
c_arm_needs_every_reading() { armdb; row ambient_best unavailable "$(date +%s)"; arm; rc 2; has "no ambient" <"$D/out"; row ambient_best 1 "$(( $(date +%s) + 1 ))"; row main_eev_best unavailable "$(date +%s)"; arm; rc 2; has "valve none" <"$D/out"; not_started; }
c_arm_unit_does_not_start() { armdb; : >"$D/nostart"; arm; rc 1; has "did not start" <"$D/out"; gone; }
c_arm_without_automation() { armdb; : >"$D/noautomation"; arm; rc 5; has "WARNING" <"$D/out"; kept; stop; }
c_arguments() { local a; for a in "parameter_group_6 5 175 24" "parameter_group_6 5 175 resume" "parameter_group_6 5 175 histroy" "parameter_group_6 5 175" "parameter_group_7 5 175 arm 1" "parameter_group_6 x 175 arm 1" "parameter_group_6 5 175 arm" "parameter_group_6 5 175 arm 0" "parameter_group_6 5 175 arm 08" "parameter_group_6 5 175 arm 1.5" "parameter_group_6 5 175 24 1" "resum"; do run $a; rc 2; done
  run parameter_group_6 "" 175 arm 1; rc 2; [ ! -e "$D/logs" ] || fail "bad arguments got as far as the log"; }
# ---- decisions on recorded data (replay)
c_quiet() { base $AT_S 35 110 3 57 1; replay; has "decision: none" <"$D/out"; has "bad=no" <"$D/out"; }
c_replay_never_writes() { base $AT_S 35 110 3 57 1; row fault_code 7 $((AT_S - 600)); replay; has "REVERT T" <"$D/out"; has "dry run" <"$D/out"; writes -eq 0; }
c_silent_recorder() { base $((AT_S - 700)) 35 110 3 57 1; replay; has "recorder silent" <"$D/out"; has "decision: none" <"$D/out"; }
c_defrost_blind_window() { base $AT_S 40 80 30 57 1; row main_eev_best 450 $((AT_S - 280)); row main_eev_best 100 $((AT_S - 100)); replay; has "recovery=1" <"$D/out"; has "decision: none" <"$D/out"; }
c_defrost_window_ends() { base $AT_S 40 100 30 57 1; row main_eev_best 450 $((AT_S - 1201)); replay; has "recovery=0" <"$D/out"; has "superheat 30" <"$D/out"; }
c_homing_sweep_is_no_defrost() { base $AT_S 0 80 8 40 1; row main_eev_best 548 $((AT_S - 250)); row main_eev_best 80 $((AT_S - 230)); replay; has "recovery=0" <"$D/out"; has "onsets4h=0" <"$D/out"; }
c_start_edge() { base $AT_S 0 200 16 40 1; row compressor_frequency_best 29 $((AT_S - 30)); replay; has "sh=16.0/16.0" <"$D/out"; has "decision: none" <"$D/out"; }
c_two_reads() { base $AT_S 40 200 3 57 1; row suction_superheat_best 20 $((AT_S - 30)); replay; has "sh=3.0/20.0" <"$D/out"; has "decision: none" <"$D/out"; }
c_frozen_sensor() { base $AT_S 35 110 16 57 1; row suction_superheat_best unavailable $((AT_S - 200)); replay; has "a reading is missing" <"$D/out"; has "decision: none" <"$D/out"; }
c_discharge_with_superheat_gone() { base $AT_S 35 110 3 90 1; row suction_superheat_best unavailable $((AT_S - 200)); replay; has "a reading is missing" <"$D/out"; has "discharge 90.0, 90.0 C >= 85 twice" <"$D/out"; }
c_stuck_valve() { base $AT_S 0 80 9 40 1; row compressor_frequency_best 39 $((AT_S - 200)); replay; has "did not leave the park" <"$D/out"; }
c_valve_opened() { base $AT_S 0 200 9 40 1; row compressor_frequency_best 39 $((AT_S - 200)); replay; has "decision: none" <"$D/out"; }
onset() { row main_eev_best 450 $((AT_S - $1)); row main_eev_best 100 $((AT_S - $1 + 180)); }
c_three_defrosts() { base $AT_S 35 100 3 57 -1; row compressor_frequency_best 35 $((AT_S - 14000)); sqlite3 -cmd ".timeout 8000" "$D/ha.db" "delete from states where state='0' and last_updated_ts=$((AT_S - 7000))"; onset 13000; onset 7000; onset 2000; replay; has "3 defrost onsets" <"$D/out"; }
c_three_mild_defrosts() { base $AT_S 35 100 3 57 3; row compressor_frequency_best 35 $((AT_S - 14000)); sqlite3 -cmd ".timeout 8000" "$D/ha.db" "delete from states where state='0' and last_updated_ts=$((AT_S - 7000))"; onset 13000; onset 7000; onset 2000; replay; has "onsets4h=0" <"$D/out"; has "decision: none" <"$D/out"; }
# a query that fails (the defrost lookup, the only one with 21600 and 440) is a minute that cannot be judged, not "no defrost"
c_query_fails() { base $AT_S 40 450 30 57 1; printf '#!/bin/bash\ncase "$*" in *"max(s.last_updated_ts)"*) exit 5;; esac\nexec %s "$@"\n' "$(command -v sqlite3)" >"$D/bin/sqlite3"; chmod +x "$D/bin/sqlite3"; replay; has "bad=query failed" <"$D/out"; has "decision: none" <"$D/out"; }
c_history_counts() { base $AT_S 35 110 3 57 1; row fault_code 7 $((AT_S - 100)); FROM="2026-12-20 02:55" TO="$AT" run $G history; has "1 revert episodes" <"$D/out"; has "5 minutes read" <"$D/out"; writes -eq 0; }
c_history_of_nothing() { FROM="2026-12-20 02:55" TO="$AT" run $G history; rc 1; has "NOT A PROOF" <"$D/out"; FROM="2026-12-20 02:55" TO="" run $G history; rc 2; }

CASES=${ONLY:-$(declare -F | awk '{print $3}' | grep '^c_')}
i=0; for c in $CASES; do (new "$c"; $c) >/dev/null 2>&1 & i=$((i + 1)); [ $((i % ${JOBS:-30})) = 0 ] && wait; done; wait
for c in $CASES; do [ -e "$ROOT/$c/unit.pid" ] && kill -KILL "$(cat "$ROOT/$c/unit.pid")" 2>/dev/null; done  # a failed arm case leaves its unit running
nf=0; n=0; for c in $CASES; do n=$((n + 1)); [ -e "$ROOT/$c/ssh_called" ] && echo "tried to reach the Odroid" >>"$ROOT/$c/failed"; [ -e "$ROOT/$c/failed" ] && { nf=$((nf + 1)); echo "FAIL $c: $(tr '\n' ';' <"$ROOT/$c/failed")"; }; done
[ $nf = 0 ] && { echo "param_watch end to end: all $n passed"; rm -r "$ROOT"; exit 0; }
echo "param_watch end to end: $nf of $n FAILED, kept in $ROOT"; exit 1
