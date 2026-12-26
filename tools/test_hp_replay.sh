#!/usr/bin/env bash
# Tests of hp_replay.sh with the real param_watch.sh against a stub recorder; ssh is a stub everywhere: nothing here reaches the Odroid.
# Usage: bash tools/test_hp_replay.sh [path to hp_replay.sh]   exit 0 = all passed. One case at a time.
SELF=$(cd "$(dirname "$0")" && pwd); SRC=${1:-$SELF/hp_replay.sh}
unset JOBS SLICE_MIN WATCHER HP_REPLAY_DIR HP_REPLAY_LOW HP_LIVE_DB DMO_REVERT ONSET_WINDOW ONSET_PROBE_MAX  # a caller's settings are not the test's
ROOT=$(mktemp -d "${TMPDIR:-/tmp}/hp_replay_test.XXXXXX") || exit 1
AT_S=$(date -j -f "%Y-%m-%d %H:%M:%S" "2026-12-20 03:00:00" +%s 2>/dev/null || date -d "2026-12-20 03:00" +%s)
FROM="2026-12-20 02:54"; TO="2026-12-20 03:00"; G="parameter_group_6 5 175"

# row SENSOR VALUE EPOCH
row() { sqlite3 "$D/ha.db" "insert into states_meta(entity_id) select 'sensor.heat_pump_$1' where not exists (select 1 from states_meta where entity_id='sensor.heat_pump_$1'); insert into states select '$2', $3, metadata_id from states_meta where entity_id='sensor.heat_pump_$1';"; }
new() {
  D=$ROOT/$1; mkdir -p "$D/bin" "$D/cache"; cp "$SRC" "$D/hp_replay.sh"; cp "$SELF/param_watch.sh" "$D/param_watch.sh"
  # the stub runs the "remote" command here, so the copy's own SQL is what is tested
  cat >"$D/bin/ssh" <<'EOF'
#!/bin/bash
D=$(cd "$(dirname "$0")/.." && pwd); echo "$*" >>"$D/ssh_called"
[ -e "$D/ssh_dead" ] && exit 255
for last; do :; done
[ -e "$D/ssh_silent" ] && exit 0
bash -c "$last"; rc=$?
[ -e "$D/ssh_cut" ] && exit 255  # the connection drops after the bytes arrived
exit $rc
EOF
  chmod +x "$D/bin/ssh"
  sqlite3 "$D/ha.db" "create table states_meta(metadata_id integer primary key, entity_id text); create table states(state text, last_updated_ts real, metadata_id int);"
}
# a full set of calm, running readings for the span
calm() {
  row compressor_frequency_best 0 $((AT_S - 7000)); row compressor_frequency_best 35 $((AT_S - 3600)); row main_eev_best 110 $((AT_S - 700)); row suction_superheat_best 3 $((AT_S - 700))
  row discharge_gas_best 57 $((AT_S - 700)); row discharge_minus_outlet 10 $((AT_S - 700)); row ambient_best 1 $((AT_S - 20000)); row fault_bitmap 0 $((AT_S - 9000)); row fault_code 0 $((AT_S - 9000))
  local k; for k in 300 240 180 120 60 0; do row other 1 $((AT_S - k)); done
}
# HP_REPLAY_LOW=1 keeps a case at the caller's priority (the background one is slow); c_low_priority takes it away
rp() { (cd "$D" && PATH="$D/bin:$PATH" HP_REPLAY_LOW=${HP_REPLAY_LOW-1} HP_REPLAY_DIR="$D/cache" SLICE_MIN=${SLICE_MIN:-2} timeout -k 2 60 bash "$D/hp_replay.sh" "$@" >"$D/out" 2>&1; echo $? >"$D/rc"); }
full() { rp run "$D/ha.db" "$FROM" "$TO" $G; }
fail() { echo "$1" >>"$D/failed"; }
rc() { [ "$(cat "$D/rc")" = "$1" ] || fail "exit $(cat "$D/rc"), expected $1: $(tail -n 3 "$D/out" | tr '\n' ' ')"; }
has() { grep -qF -- "$1" "$D/out" || fail "missing: $1"; }
nossh() { [ ! -e "$D/ssh_called" ] || fail "tried to reach the Odroid"; }
until_file() { local k; for k in $(seq 1 300); do [ -e "$1" ] && return 0; sleep 0.1; done; fail "never appeared: $1"; }
# a watcher that records its own pid and a child's, then hangs
hanging() { cat >"$D/hang.sh" <<EOF
#!/bin/bash
DB='file:none'
sleep 300 & echo \$! >>"$D/pids"; echo \$\$ >>"$D/pids"; : >"$D/hung"; wait
EOF
}
left() { local p n=0; for p in $(cat "$D/pids" 2>/dev/null); do kill -0 "$p" 2>/dev/null && { n=$((n + 1)); kill -KILL "$p"; }; done; [ $n = 0 ] || fail "$n processes left running"; }

# nice and taskpolicy are stubs that record their arguments: the caller's own priority must not decide this case
c_low_priority() { calm; printf '#!/bin/bash\necho "nice $1 $2" >>"%s/low"; shift 2; exec "$@"\n' "$D" >"$D/bin/nice"; printf '#!/bin/bash\necho "taskpolicy $1" >>"%s/low"; shift; exec "$@"\n' "$D" >"$D/bin/taskpolicy"; chmod +x "$D/bin/nice" "$D/bin/taskpolicy"
  HP_REPLAY_LOW= full; rc 0; [ "$(tr '\n' ' ' <"$D/low")" = "nice -n 19 taskpolicy -b " ] || fail "not at background priority: $(tr '\n' ' ' <"$D/low")"; }
c_calm_span() { calm; full; rc 0; has "3 slices, 0 reused"; has "0 revert episodes"; has "6 of 6 minutes read"; nossh; [ ! -d "$D/cache/lock" ] || fail "lock left"; }
c_it_would_revert() { calm; row fault_code 7 $((AT_S - 100)); row fault_code 0 $((AT_S - 50)); full; rc 1; has "1 revert episodes"; has "WOULD REVERT: fault 7"; nossh; }
c_finished_slices_are_reused() { calm; full; full; rc 0; has "3 slices, 3 reused"; has "6 of 6 minutes read"
  echo "# changed" >>"$D/param_watch.sh"; full; has "3 slices, 0 reused"
  rp run "$D/ha.db" "$FROM" "$TO" parameter_group_6 5 200; has "3 slices, 0 reused"
  row other 2 $AT_S; full; has "3 slices, 0 reused"; }
c_slice_without_a_count() { calm; printf '#!/bin/bash\nDB=%s\necho "boom"; exit 7\n' "'file:none'" >"$D/dead.sh"; WATCHER="$D/dead.sh" full; rc 3; has "3 slices without a count"; has "boom"; has "NOT A PROOF"
  WATCHER="$D/dead.sh" full; has "3 slices, 0 reused"; }
c_minutes_that_do_not_add_up() { calm; printf '#!/bin/bash\nDB=%s\necho "history a .. b: 0 revert episodes, 0 warn minutes, 1 minutes read, 0 of them could not be judged"\n' "'file:none'" >"$D/short.sh"; WATCHER="$D/short.sh" full; rc 3; has "3 of 6 minutes read"; }
c_nothing_recorded() { row other 1 $((AT_S - 90000)); full; rc 3; has "NOT A PROOF"; }
c_a_tenth_not_judged() { calm; row compressor_frequency_best unavailable $((AT_S - 100)); full; rc 3; has "NOT A PROOF"; has "BLIND SLICE: 1 of 2"
  full; rc 3; has "3 slices, 2 reused"; }
c_no_db_line() { calm; echo 'echo hello' >"$D/nodb.sh"; WATCHER="$D/nodb.sh" full; rc 2; has "no single DB= line"; nossh; }
c_bad_arguments() { calm; JOBS=5 full; rc 2; has "JOBS must be 1 to 4"; rp run "$D/ha.db" "$TO" "$FROM" $G; rc 2; rp run "$D/ha.db" "$FROM" "" $G; rc 2; rp run "$D/none.db" "$FROM" "$TO" $G; rc 2; rp run; rc 2; }
c_stop_ends_everything() { calm; hanging; WATCHER="$D/hang.sh" rp run "$D/ha.db" "$FROM" "$TO" $G & local bg=$! k; until_file "$D/hung"
  for k in $(seq 1 300); do [ "$(wc -l <"$D/pids" | tr -d ' ')" -ge 4 ] && break; sleep 0.1; done; sleep 1
  [ "$(wc -l <"$D/pids" | tr -d ' ')" = 4 ] || fail "expected 2 parts at a time, pids: $(tr '\n' ' ' <"$D/pids")"
  rp stop; rc 0; has "stopped replay"; wait $bg; sleep 0.3; left; [ ! -d "$D/cache/lock" ] || fail "lock left"; }
# the first run writes to its own file: its orphaned shells still report there while the later commands run
c_stop_after_the_run_was_killed() { calm; hanging; local k bg
  (cd "$D" && PATH="$D/bin:$PATH" HP_REPLAY_LOW=1 HP_REPLAY_DIR="$D/cache" SLICE_MIN=2 WATCHER="$D/hang.sh" exec bash "$D/hp_replay.sh" run "$D/ha.db" "$FROM" "$TO" $G >"$D/first" 2>&1) & bg=$!; until_file "$D/hung"
  for k in $(seq 1 300); do [ "$(wc -l <"$D/pids" | tr -d ' ')" -ge 4 ] && break; sleep 0.1; done
  kill -KILL "$(cat "$D/cache/lock/pid")"; wait $bg; full; rc 4; has "parts of a killed replay still run"; rp stop; rc 0; has "stopped the parts"; sleep 0.3; left; full; rc 0; }
c_one_at_a_time() { calm; hanging; WATCHER="$D/hang.sh" rp run "$D/ha.db" "$FROM" "$TO" $G & local bg=$!; until_file "$D/hung"
  (cd "$D" && PATH="$D/bin:$PATH" HP_REPLAY_DIR="$D/cache" timeout -k 2 30 bash "$D/hp_replay.sh" run "$D/ha.db" "$FROM" "$TO" $G >"$D/second" 2>&1; echo $? >"$D/rc2")
  [ "$(cat "$D/rc2")" = 4 ] || fail "second run exit $(cat "$D/rc2"), expected 4"; rp stop; wait $bg; sleep 0.3; left; }
c_stale_lock() { calm; mkdir -p "$D/cache/lock"; echo $$ >"$D/cache/lock/pid"; full; rc 0; }
# a shell that only names a part, and a part of another directory, are not this replay's to end
c_stop_spares_others() { calm; mkdir -p "$D/cache/k" "$D/x/cache/k"; printf '#!/bin/bash\nsleep 300\n' | tee "$D/cache/k/watcher.sh" >"$D/x/cache/k/watcher.sh"; local a b c k D1; D1=$(cd "$D" && pwd)  # as the script sees a relative directory
  bash -c "sleep 300; : $D1/cache/k/watcher.sh x" & a=$!; bash "$D1/x/cache/k/watcher.sh" x & b=$!; bash "$D1/cache/k/watcher.sh" x & c=$!; sleep 0.5
  (cd "$D" && PATH="$D/bin:$PATH" HP_REPLAY_DIR=cache timeout -k 2 30 bash "$D/hp_replay.sh" stop >"$D/out" 2>&1); has "stopped the parts"; sleep 0.3
  kill -0 $a 2>/dev/null || fail "a shell that only names a part was ended"; kill -0 $b 2>/dev/null || fail "another directory's part was ended"; kill -0 $c 2>/dev/null && fail "the part still runs"
  for k in $a $b $c; do pkill -KILL -P $k; kill -KILL $k; done 2>/dev/null; }
c_stop_with_nothing_running() { mkdir -p "$D/cache/lock"; echo $$ >"$D/cache/lock/pid"; rp stop; rc 0; has "no replay is running"; }
c_copy() { calm; HP_LIVE_DB="$D/ha.db" rp copy "$D/slim.db"; rc 0; has "rows,"; [ "$(sqlite3 "$D/slim.db" 'select count(*) from states')" = "$(sqlite3 "$D/ha.db" 'select count(*) from states')" ] || fail "rows differ"
  grep -q "^-o ConnectTimeout=20 -o ServerAliveInterval=15 odroid " "$D/ssh_called" || fail "not the Odroid"; HP_LIVE_DB="$D/ha.db" rp copy "$D/slim.db"; rc 2; rp run "$D/slim.db" "$FROM" "$TO" $G; rc 0; }
c_copy_fails() { : >"$D/ssh_dead"; rp copy "$D/slim.db"; rc 1; [ ! -e "$D/slim.db" ] && [ ! -e "$D/slim.db.part" ] || fail "a file was left"
  rm "$D/ssh_dead"; HP_LIVE_DB="$D/nowhere.db" rp copy "$D/slim.db"; rc 1; [ ! -e "$D/slim.db" ] || fail "a copy of nothing was kept"
  : >"$D/ssh_silent"; rp copy "$D/slim.db"; rc 1; [ ! -e "$D/slim.db" ] || fail "an empty copy was kept"
  rm "$D/ssh_silent"; calm; : >"$D/ssh_cut"; HP_LIVE_DB="$D/ha.db" rp copy "$D/slim.db"; rc 1; [ ! -e "$D/slim.db" ] || fail "a copy from a cut connection was kept"; }

CASES=${ONLY:-$(declare -F | awk '{print $3}' | grep '^c_')}
nf=0; n=0; for c in $CASES; do n=$((n + 1)); declare -F "$c" >/dev/null || { nf=$((nf + 1)); echo "FAIL $c: no such case"; continue; }; (new "$c"; $c) >/dev/null 2>&1; D=$ROOT/$c; left >/dev/null 2>&1; [ -e "$D/failed" ] && { nf=$((nf + 1)); echo "FAIL $c: $(tr '\n' ';' <"$D/failed")"; }; done
[ $nf = 0 ] && { echo "hp_replay: all $n passed"; rm -r "$ROOT"; exit 0; }
echo "hp_replay: $nf of $n FAILED, kept in $ROOT"; exit 1
