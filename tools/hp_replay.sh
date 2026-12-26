#!/usr/bin/env bash
# param_watch.sh `history` over a long span, on the Mac, on a COPY of the recorder, gently (12-26: 14 hand-started parts started ~2,500 processes
# a second, and the stop missed their driver). Reads only: nothing here reaches the pump.
# Usage:
#   bash tools/hp_replay.sh copy OUT.db      slim copy (states, states_meta) of the live recorder over ssh, read-only on the Odroid
#   bash tools/hp_replay.sh run DB "YYYY-MM-DD HH:MM" "YYYY-MM-DD HH:MM" GROUP INDEX REVERT_STORED
#   bash tools/hp_replay.sh stop             end the running replay and everything it started
# The span is cut into slices (SLICE_MIN=720), JOBS=2 at a time (at most 4), at background priority. A slice judged in full is kept and reused until
# the watcher script, the database or the arguments change, so a stopped run goes on where it was. DMO_REVERT, ONSET_WINDOW and ONSET_PROBE_MAX
# are passed to the watcher. WATCHER=path replays another version of the script: run both and compare the slice logs of the two directories.
# Exit: 0 no revert episode and the whole span was read; 1 it would have reverted; 3 not a proof (a slice without its count line, minutes that do
# not add up, or a tenth or more not judged); 2 usage or setup; 4 another replay runs. An episode across a slice boundary counts twice.
# 24 days: about 20 min with 8 parts (measured 12-25); with 2, an hour or more (estimate, no 2-part run was finished). Tests: bash tools/test_hp_replay.sh
HERE=$(cd "$(dirname "$0")" && pwd); SELF=$HERE/$(basename "$0")
ROOT=${HP_REPLAY_DIR:-$HOME/.cache/hp_replay}; [[ $ROOT = /* ]] || ROOT=$PWD/$ROOT; LOCK=$ROOT/lock
JOBS=${JOBS:-2}; SLICE_MIN=${SLICE_MIN:-720}; WATCHER=${WATCHER:-$HERE/param_watch.sh}
die() { echo "hp_replay: $1" >&2; exit "${2:-2}"; }
usage() { sed -n '4,7p' "$SELF" >&2; exit 2; }
epoch() { [[ $1 =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}\ [0-9]{2}:[0-9]{2}$ ]] || return 1; date -j -f "%Y-%m-%d %H:%M:%S" "$1:00" +%s 2>/dev/null || date -d "$1" +%s; }
local_time() { date -d "@$1" '+%Y-%m-%d %H:%M' 2>/dev/null || date -r "$1" '+%Y-%m-%d %H:%M'; }
# the pid in the lock, only while it is still a replay's run (a reused pid is not ours to signal; "test_hp_replay.sh" is not a replay)
runner() { local p; p=$(cat "$LOCK/pid" 2>/dev/null) || return 1; [[ $p =~ ^[0-9]+$ ]] && ps -o command= -p "$p" 2>/dev/null | grep -E '(^| |/)hp_replay[.]sh run ' >/dev/null && echo "$p"; }
# every process below $1
below() { ps -eo pid=,ppid= | awk -v r="$1" '{up[$1]=$2} END{for (p in up) {q=p; for (n=0; n<50 && (q in up); n++) {q=up[q]; if (q==r) {print p; break}}}}'; }
# stop them all first, so that none starts another or loses its parent while the list is read, then kill
kill_found() { local all="" new round; for round in 1 2 3; do new=$("$@"); [ -n "$new" ] || break; kill -STOP $new 2>/dev/null; all="$all $new"; done; [ -z "$all" ] || kill -KILL $all 2>/dev/null; }
# parts (bash running a watcher.sh under this ROOT, not a shell that only names one), with what they started: what a run that was itself killed with -9 leaves behind
parts() { local p; for p in $(ps -ww -eo pid=,command= | R="$ROOT/" awk '{p=$1} sub(/^ *[0-9]+ +([^ ]*\/)?bash +/, "") && index($0, ENVIRON["R"]) == 1 && /\/watcher[.]sh /{print p}'); do echo "$p"; below "$p"; done; }

case "${1:-}" in
  stop) [ $# = 1 ] || usage; p=$(runner) || { [ -n "$(parts)" ] || { echo "no replay is running"; exit 0; }; kill_found parts; echo "stopped the parts of a killed replay"; exit 0; }
    kill -TERM "$p"; for k in $(seq 1 300); do kill -0 "$p" 2>/dev/null || { echo "stopped replay $p"; exit 0; }; sleep 0.1; done; die "replay $p did not end in 30 s" 1;;
  copy) [ $# = 2 ] || usage; out=$2; [ ! -e "$out" ] || die "$out exists"
    live=${HP_LIVE_DB:-/srv/nvme/docker-apps/homeassistant/config/home-assistant_v2.db}
    sql="attach 'file:$live?mode=ro' as s; create table states_meta as select metadata_id, entity_id from s.states_meta; create table states as select state, last_updated_ts, metadata_id from s.states; create index i1 on states(metadata_id, last_updated_ts); create index i2 on states(last_updated_ts);"
    # one connection: build in a new directory there, stream it here, remove the directory
    ssh -o ConnectTimeout=20 -o ServerAliveInterval=15 odroid "t=\$(mktemp -d /tmp/hp_slim.XXXXXX) || exit 1; nice -n 15 sqlite3 -bail -cmd '.timeout 8000' \"file:\$t/slim.db\" \"$sql\" && cat \"\$t/slim.db\"; rc=\$?; rm -r \"\$t\"; exit \$rc" >"$out.part" || { rm -f "$out.part"; die "the copy failed, nothing written" 1; }
    n=$(sqlite3 "$out.part" "select count(*) from states" 2>/dev/null); [ "${n:-0}" -gt 0 ] || { rm -f "$out.part"; die "the copy has no rows, nothing written" 1; }
    mv "$out.part" "$out"; echo "$out: $n rows, $(sqlite3 "$out" "select datetime(min(last_updated_ts),'unixepoch','localtime') || ' .. ' || datetime(max(last_updated_ts),'unixepoch','localtime') from states")"; exit 0;;
  run) [ $# = 7 ] || usage;;
  *) usage;;
esac

[ -n "${HP_REPLAY_LOW:-}" ] || { low=(nice -n 19); command -v taskpolicy >/dev/null && low+=(taskpolicy -b); HP_REPLAY_LOW=1 exec "${low[@]}" bash "$SELF" "$@"; }
DB_FILE=$2; FROM_T=$3; TO_T=$4; GROUP=$5; INDEX=$6; REVERT=$7
[[ $JOBS =~ ^[1-4]$ ]] || die "JOBS must be 1 to 4: each part starts many short processes"
[[ $SLICE_MIN =~ ^[1-9][0-9]*$ ]] || die "SLICE_MIN must be a whole number of minutes"
[ -s "$DB_FILE" ] || die "no database at '$DB_FILE' (hp_replay.sh copy OUT.db)"
[[ $DB_FILE = /* ]] || DB_FILE=$PWD/$DB_FILE
[[ $DB_FILE != *[\#\?\'\\\&]* ]] || die "the database path may not contain # ? & ' or a backslash"
[ -r "$WATCHER" ] || die "no watcher at $WATCHER"
a=$(epoch "$FROM_T") || die "need \"YYYY-MM-DD HH:MM\", got '$FROM_T'"; b=$(epoch "$TO_T") || die "need \"YYYY-MM-DD HH:MM\", got '$TO_T'"
[ "$a" -lt "$b" ] || die "FROM is not before TO"
command -v timeout >/dev/null || die "the watcher needs timeout (brew install coreutils)"
mkdir -p "$ROOT" || die "cannot write $ROOT"

if ! mkdir "$LOCK" 2>/dev/null; then
  p=$(runner) && die "replay $p is running (bash tools/hp_replay.sh stop)" 4
  rm -f "$LOCK/pid"; rmdir "$LOCK" 2>/dev/null; mkdir "$LOCK" || die "cannot take $LOCK" 4
fi
echo $$ >"$LOCK/pid"
unlock() { rm -f "$LOCK/pid"; rmdir "$LOCK" 2>/dev/null; }
trap unlock EXIT
[ -z "$(parts)" ] || die "parts of a killed replay still run (bash tools/hp_replay.sh stop)" 4
trap 'echo "hp_replay: stopped, the finished slices are kept" >&2; kill_found below $$; exit 143' TERM INT HUP

# the results belong to exactly this script, this database and these values
key=$({ cat "$WATCHER"; cksum <"$DB_FILE"; echo "$GROUP $INDEX $REVERT ${DMO_REVERT:-} ${ONSET_WINDOW:-} ${ONSET_PROBE_MAX:-}"; } | cksum | tr ' ' '_')
DIR=$ROOT/$key; mkdir -p "$DIR" || die "cannot write $DIR"
sed "s#^DB='file:.*#DB='file:$DB_FILE?mode=ro'#" "$WATCHER" >"$DIR/watcher.sh"
[ "$(grep -cF "DB='file:$DB_FILE?mode=ro'" "$DIR/watcher.sh")" = 1 ] || die "the watcher has no single DB= line to point at the copy"

# a slice is done when its count line is there and every minute was judged, whatever its exit: a failed query gets another try
done_slice() { grep '^history .* minutes read, 0 of them' "$1" >/dev/null 2>&1; }
one() { LOCAL=1 FROM="$2" TO="$3" bash "$DIR/watcher.sh" "$GROUP" "$INDEX" "$REVERT" history >"$1" 2>&1 </dev/null; echo "rc $?" >>"$1"; }
logs=(); reused=0; t=$a
while [ "$t" -lt "$b" ]; do
  e=$((t + SLICE_MIN * 60)); [ "$e" -gt "$b" ] && e=$b
  f=$DIR/slice_${t}_$e.log; logs+=("$f")
  if done_slice "$f"; then reused=$((reused + 1)); else
    while [ "$(jobs -rp | wc -l)" -ge "$JOBS" ]; do sleep 1; done
    one "$f" "$(local_time "$t")" "$(local_time "$e")" &
  fi
  t=$e
done
echo "${#logs[@]} slices, $reused reused, $JOBS at a time, in $DIR"
wait

nrev=0; nwarn=0; nmin=0; nbad=0; missing=0
for f in "${logs[@]}"; do
  line=$(sed -n 's/^history .*: \([0-9]*\) revert episodes, \([0-9]*\) warn minutes, \([0-9]*\) minutes read, \([0-9]*\) of them.*/\1 \2 \3 \4/p' "$f")
  [ -n "$line" ] || { missing=$((missing + 1)); echo "NO COUNT: $f: $(tail -n 2 "$f" | tr '\n' ' ')"; continue; }
  read -r r w m u <<<"$line"; nrev=$((nrev + r)); nwarn=$((nwarn + w)); nmin=$((nmin + m)); nbad=$((nbad + u))
  [ $((u * 10)) -lt "$m" ] || echo "BLIND SLICE: $u of $m minutes not judged: $f"
done
grep -h 'WOULD REVERT' "${logs[@]}" | head -n 20
want=$(((b - a + 59) / 60))
echo "history $FROM_T .. $TO_T: $nrev revert episodes, $nwarn warn minutes, $nmin of $want minutes read, $nbad of them could not be judged, $missing slices without a count"
[ "$nrev" = 0 ] || exit 1
[ $missing = 0 ] && [ "$nmin" = "$want" ] && [ $((nbad * 10)) -lt "$nmin" ] || { echo "NOT A PROOF"; exit 3; }
