#!/bin/bash
# Generic staged watcher for ONE parameter index written as an owner-requested test (DP 118-123; never DP 124/125).
# Watches the recorder once a minute and REVERTS GROUP[INDEX] to REVERT_STORED (the value it had before the test) when a bound is crossed:
#   fault bitmap (DP 15, what the HA fault alert reads) or fault code (DP 199) != 0, now or in any row of the last 90 s -> revert
#   discharge gas >= 85 C on two consecutive minute reads, compressor on at both, outside the 20 min after a defrost onset -> revert
#   superheat >= 15 K on two consecutive minute reads, compressor on at both, outside that window -> revert
#   valve <= 90 steps on two consecutive reads 2 to 8 min after a start: it never left a low standby park (the lowest band opening is 100) -> revert
#   (a defrost reverses the cycle: superheat read 23-36 K and the margin 2 K at 09:45 on 12-08; the first watcher reverted on it)
#   discharge - outlet < 5 K for 5 consecutive reads, compressor on, outside the 20 min after a defrost AND after a start -> LOG ONLY,
#   or -> revert when the owner opts in with DMO_REVERT=1 (the review's bound in its tightest form; 2 episodes in 4 days of normal operation)
#   (no revert: every start ramp reads it for 4-15 min (121 episodes in 107 starts, 12-04..12-08), and a normal band 02 descent
#   at opening 290-300 read it for 10 min on 12-07; a closing step raises the margin, so it is no failure path of this test;
#   the second watcher reverted on a start ramp at 10:28 on 12-08. The open branch it would flag is the HA notification's job.)
#   3 defrost onsets (valve >= 440 while the compressor runs, probe <= 0 C at the onset) within 4 h         -> revert
# No decision is made on data it cannot trust: a failed query, a recorder silent for 10 min or an unavailable frequency is logged as a FAILED POLL.
# It does not act on the poor-branch signature (that is the HA notification). Every revert is read back; an unverified
# revert prints OWNER MUST SET <label> ON THE DISPLAY. One watcher at a time on the device. The bounds are the heating-side safety set agreed in
# the band design of 12-08; a different test may need different bounds: change decide() AND its selftest cases AND re-run history before arming.
# Usage: param_watch.sh GROUP INDEX REVERT_STORED HOURS        e.g. param_watch.sh parameter_group_5 1 100 24   (LABEL=<name> names it in the log)
#        LOCAL=1 param_watch.sh GROUP INDEX REVERT_STORED HOURS  on the Odroid itself: sqlite3 and docker exec run locally (no ZeroTier link, no Mac
#                                                   sleep); needs param_write.py and shadow_read.py next to the script
#        param_watch.sh GROUP INDEX REVERT_STORED selftest       predicates on fixed values
#        AT="2026-12-08 03:30" DRY=1 param_watch.sh GROUP INDEX REVERT_STORED replay   one decision at a recorded instant, no write
#        FROM="2026-12-04 11:00" TO="2026-12-08 11:00" param_watch.sh GROUP INDEX REVERT_STORED history
#                                                   every minute's decision over a span (LOCAL=1 on the Odroid: ~15 min for 4 days); the count of
#                                                   revert episodes on recorded normal operation must be 0 before the watcher is armed
# End-to-end tests (stub cloud and database): bash tools/test_param_watch.sh. POLL_S / CMD_T (seconds) exist for them.
# Proof before arming (.claude/rules/watchers-arming.md, /hp-watch): selftest, replay at a recorded defrost and a recorded start (none), a forced must-fire instant
# (ONSET_WINDOW=18000 at a known defrost cluster), and history over the whole recorded span with 0 revert episodes.
[ $# -eq 4 ] || { echo "usage: param_watch.sh GROUP INDEX REVERT_STORED HOURS|selftest|replay|history" >&2; exit 2; }
GROUP=$1; INDEX=$2; REVERT_STORED=$3; HOURS=$4; DRY=${DRY:-0}; LABEL=${LABEL:-$GROUP[$INDEX]}; POLL_S=${POLL_S:-60}; CMD_T=${CMD_T:-120}
case "$GROUP" in parameter_group_[1-6]) ;; *) echo "GROUP must be parameter_group_1..6 (DP 118-123); never DP 124/125" >&2; exit 2;; esac
[[ $INDEX =~ ^[0-9]+$ && $REVERT_STORED =~ ^[0-9]+$ ]] || { echo "INDEX and REVERT_STORED must be integers" >&2; exit 2; }
[[ $HOURS =~ ^([1-9][0-9]*|selftest|replay|history)$ ]] || { echo "HOURS must be a whole number of hours, or selftest, replay, history" >&2; exit 2; }
LOCAL=${LOCAL:-0}; HERE=$(cd "$(dirname "$0")" && pwd)
if [ "$LOCAL" = 1 ]; then TOOLS=$HERE; LOGDIR=$HERE/logs; else REPO=~/Documents/Projects/home-assistant-heatpump; TOOLS=$REPO/tools; LOGDIR=$REPO/logs; fi
LOG=$LOGDIR/param_watch_${LABEL//[^A-Za-z0-9_]/_}_$(date +%Y%m%d_%H%M).log
DB='file:/srv/nvme/docker-apps/homeassistant/config/home-assistant_v2.db?mode=ro'
if [ "$LOCAL" = 1 ]; then Q() { timeout -k 5 30 sqlite3 -cmd '.timeout 5000' "$DB" "$1" 2>/dev/null; }
else Q() { timeout -k 5 60 ssh -o ConnectTimeout=20 odroid "sqlite3 -cmd '.timeout 5000' '$DB' \"$1\"" 2>/dev/null; }; fi
nap() { sleep "$1" & wait $!; }  # a signal is handled at once, not after the sleep
stamp() { date +%H:%M:%S; }
num() { [[ $1 =~ ^-?[0-9]+(\.[0-9]*)?([eE][+-]?[0-9]+)?$ ]]; }
# recorder entity of a reading: the 21 merged readings are read from their *_best twin (one stream, bus where live, Tuya before and as
# fallback, the Tuya history merged in; their raw entities are not recorded from 12-11), the rest from the Tuya entity
eid() { case "$1" in suction_superheat|low_pressure_saturation|water_outlet|water_inlet|ambient|water_tank|suction_gas|evaporator_coil|cooling_coil_condenser_liquid|discharge_gas|low_pressure|main_eev|aux_eev|compressor_frequency|water_flow|dc_bus|compressor_current|machine_current|fan_1|pump_actual|electrical_power) echo "sensor.heat_pump_$1_best";; *) echo "sensor.heat_pump_$1";; esac; }
# Every reader below returns the query's exit status, so a failed query is never read as "nothing there" (read_at counts it as a failed poll).
# largest fault bitmap / fault code: the last value of each at $1, and every row of the 90 s before it (a fault that sets and clears between two polls)
fault() { local E="('sensor.heat_pump_fault_bitmap','sensor.heat_pump_fault_code')" OK="s.state not in ('unknown','unavailable')"
  Q "select max(v) from (select max(cast(s.state as real)) v from states s join states_meta m on m.metadata_id=s.metadata_id where m.entity_id in $E and $OK and s.last_updated_ts > $1 - 90 and s.last_updated_ts <= $1 union all select (select cast(s.state as real) from states s where s.metadata_id=m.metadata_id and $OK and s.last_updated_ts <= $1 order by s.last_updated_ts desc limit 1) from states_meta m where m.entity_id in $E);"; }
# why the data cannot be trusted at $1, or nothing: the recorder (any entity) silent for 10 min, or the newest frequency row not a number
stale() { local v
  v=$(Q "select cast(max(last_updated_ts) as int) from states where last_updated_ts <= $1") || { echo "query failed"; return; }
  num "$v" && [ $(( $1 - v )) -le 600 ] || { echo "recorder silent since ${v:-ever}"; return; }
  v=$(Q "select s.state from states s join states_meta m on m.metadata_id=s.metadata_id where m.entity_id='$(eid compressor_frequency)' and s.last_updated_ts <= $1 order by s.last_updated_ts desc limit 1") || { echo "query failed"; return; }
  num "$v" || echo "compressor frequency is '${v}'"; }
# last value of sensor $1 at or before epoch $2
last() { Q "select cast(s.state as real) from states s join states_meta m on m.metadata_id=s.metadata_id where m.entity_id='$(eid $1)' and s.state not in ('unknown','unavailable') and s.last_updated_ts <= $2 order by s.last_updated_ts desc limit 1;"; }
# epoch of the last defrost onset (valve >= 440 while compressor runs) at or before $1, 0 if none in 6 h
last_defrost() { local v; v=$(Q "select max(s.last_updated_ts) from states s join states_meta m on m.metadata_id=s.metadata_id where m.entity_id='sensor.heat_pump_main_eev_best' and s.state not in ('unknown','unavailable') and cast(s.state as int) >= 440 and s.last_updated_ts > $1 - 21600 and s.last_updated_ts <= $1 and (select cast(s2.state as real) from states s2 join states_meta m2 on m2.metadata_id=s2.metadata_id where m2.entity_id='sensor.heat_pump_compressor_frequency_best' and s2.state not in ('unknown','unavailable') and s2.last_updated_ts <= s.last_updated_ts order by s2.last_updated_ts desc limit 1) > 0;") || return 1; v=${v:-0}; echo "${v%.*}"; }
# epoch of the last compressor start (0 -> >0) at or before $1, 0 if none in 6 h
last_start() { local v; v=$(Q "select max(t) from (select s.last_updated_ts t, cast(s.state as real) hz, lag(cast(s.state as real)) over (order by s.last_updated_ts) phz from states s join states_meta m on m.metadata_id=s.metadata_id where m.entity_id='sensor.heat_pump_compressor_frequency_best' and s.state not in ('unknown','unavailable') and s.last_updated_ts between $1-21600 and $1) where hz>0 and phz=0") || return 1; v=${v:-0}; echo "${v%.*}"; }
# consecutive minute reads of discharge - outlet < 5 K ending at $1 (0-5)
dmo_streak() { local c=0 k v; for k in 0 60 120 180 240; do v=$(last discharge_minus_outlet $(( $1 - k ))); num "$v" && awk -v a="$v" 'BEGIN{exit !(a<5)}' || break; c=$((c+1)); done; echo $c; }
# defrost onsets in the last 4 h at or before $1 (distinct valve >= 440 rows at least 10 min apart), counted only when the probe read <= 0 C at the
# onset (ONSET_PROBE_MAX): the sun-heated daytime probe fires the P14 rule by itself (12-07 14:19-16:50: 3 onsets in 4 h at probe 2-5, nothing to do
# with any opening), and the four-day history replay would have reverted twice on that afternoon
# only valve rows with the compressor running at that instant count (a shutdown stroke reads 550 at 0 Hz)
onsets_4h() { local v; v=$(Q "select group_concat(t) from (select s.last_updated_ts t from states s join states_meta m on m.metadata_id=s.metadata_id where m.entity_id='sensor.heat_pump_main_eev_best' and s.state not in ('unknown','unavailable') and cast(s.state as int) >= 440 and s.last_updated_ts > $1 - ${ONSET_WINDOW:-14400} and s.last_updated_ts <= $1 and (select cast(s2.state as real) from states s2 join states_meta m2 on m2.metadata_id=s2.metadata_id where m2.entity_id='sensor.heat_pump_compressor_frequency_best' and s2.state not in ('unknown','unavailable') and s2.last_updated_ts <= s.last_updated_ts order by s2.last_updated_ts desc limit 1) > 0 and (select cast(a.state as real) from states a join states_meta am on am.metadata_id=a.metadata_id where am.entity_id='sensor.heat_pump_ambient_best' and a.state not in ('unknown','unavailable') and a.last_updated_ts <= s.last_updated_ts order by a.last_updated_ts desc limit 1) <= ${ONSET_PROBE_MAX:-0} order by t);") || return 1; echo "$v" | tr ',' '\n' | awk '{t=int($1); if (t - p > 600) n++; p=t} END{print n+0}'; }
if [ "$LOCAL" = 1 ]; then
  W() { timeout -k 10 "$CMD_T" docker exec -i homeassistant python3 - $1 $2 $3 < "$TOOLS"/param_write.py; }
  READ_IDX() { timeout -k 10 "$CMD_T" docker exec -i homeassistant python3 - $1 < "$TOOLS"/shadow_read.py | sed -n 's/.*\[\(.*\)\].*/\1/p' | tr -d ' ' | cut -d, -f$(( $2 + 1 )); }
else
  W() { timeout -k 10 "$CMD_T" ssh odroid "docker exec -i homeassistant python3 - $1 $2 $3" < "$TOOLS"/param_write.py; }
  READ_IDX() { timeout -k 10 "$CMD_T" ssh odroid "docker exec -i homeassistant python3 - $1" < "$TOOLS"/shadow_read.py | sed -n 's/.*\[\(.*\)\].*/\1/p' | tr -d ' ' | cut -d, -f$(( $2 + 1 )); }
fi

# decide fc dis dis_prev sh sh_prev hz hz_prev in_recovery onsets eev eev_prev run_age -> prints the reason or nothing (_prev = 60 s earlier)
on() { num "$1" && awk -v h="$1" 'BEGIN{exit !(h>0)}'; }
both() { num "$1" && num "$2" && awk -v a="$1" -v b="$2" -v l="$4" "BEGIN{exit !(a $3 l && b $3 l)}"; }
decide() {
  local fc=$1 dis=$2 disp=$3 sh=$4 shp=$5 hz=$6 hzp=$7 rec=$8 ons=$9 ev=${10} evp=${11} age=${12}
  num "$fc" && awk -v f="$fc" 'BEGIN{exit !(f!=0)}' && { echo "fault $fc"; return; }
  if on "$hz" && on "$hzp"; then
    if [ "$rec" = 0 ]; then
      both "$dis" "$disp" ">=" 85 && { echo "discharge $disp, $dis C >= 85 twice"; return; }
      both "$sh" "$shp" ">=" 15 && { echo "superheat $shp, $sh K >= 15 twice"; return; }
    fi
    num "$age" && [ "$age" -ge 120 ] && [ "$age" -le 480 ] && both "$ev" "$evp" "<=" 90 && { echo "valve $evp, $ev steps ${age}s into a run: it did not leave the park"; return; }
  fi
  num "$ons" && [ "$ons" -ge 3 ] && { echo "$ons defrost onsets in 4 h"; return; }
  return 0
}
selftest() {
  f=0; t() { local want=$1; shift; got=$(decide "$@"); if [ "$want" = none ]; then [ -z "$got" ] || { echo "FAIL: expected none, got '$got' for $*"; f=1; }; else echo "$got" | grep -q "$want" || { echo "FAIL: expected '$want', got '$got' for $*"; f=1; }; fi; }
  #             fc dis disp sh shp hz hzp rec ons eev eevp age
  t none        0 62 62 3 3 70 70 0 0 200 200 600     # healthy boost
  t none        0 62 62 2 2 36 36 0 1 80 80 1800      # pinned floor at the limit, one defrost
  t "fault"     7 62 62 3 3 70 70 0 0 200 200 600
  t "fault"     8 62 62 3 3 0 0 1 0 80 80 0           # stopped and inside a recovery window: a fault still reverts
  t "discharge" 0 85 85 3 3 70 70 0 0 200 200 600
  t none        0 84 90 3 3 70 70 0 0 200 200 600     # one read only
  t none        0 90 84 3 3 70 70 0 0 200 200 600
  t none        0 86 86 3 3 70 70 1 0 200 200 600     # inside a defrost window
  t "superheat" 0 62 62 15 15 70 70 0 0 200 200 600
  t none        0 62 62 15 14 70 70 0 0 200 200 600
  t none        0 62 62 14 15 70 70 0 0 200 200 600
  t none        0 62 62 16 16 0 0 0 0 80 80 0         # off: superheat reads high with the compressor stopped
  t none        0 62 62 15 16 29 0 0 0 200 80 30      # a start: the earlier read was taken with the compressor off
  t none        0 62 62 16 16 0 29 0 0 80 80 900      # a stop
  t none        0 62 62 31 23 49 49 1 1 450 450 1800  # the 12-08 09:46 defrost
  t "superheat" 0 62 62 31 23 49 49 0 1 450 450 1800  # the same readings outside a defrost window
  t "park"      0 62 62 9 9 39 39 0 0 80 80 120       # the valve never left the standby park
  t "park"      0 62 62 9 9 39 39 1 0 90 90 480
  t none        0 62 62 9 9 39 39 0 0 80 80 119
  t none        0 62 62 9 9 39 39 0 0 80 80 481
  t none        0 62 62 9 9 39 39 0 0 91 80 300
  t none        0 62 62 9 9 39 39 0 0 80 91 300
  t "onsets"    0 62 62 3 3 36 36 1 3 80 80 1800      # inside a recovery window, where a third onset always is
  t none        0 62 62 3 3 36 36 0 2 80 80 1800
  t none        nan nan nan nan nan nan nan 0 0 nan nan nan
  t none        0 nan 90 nan 20 70 70 0 0 nan 80 300  # one reading missing
  t none        0 90 nan 20 nan 70 70 0 0 80 nan 300
  [ $f = 0 ] && echo "selftest: all passed" || { echo "selftest: FAILURES"; exit 1; }
}
revert() { echo "$(stamp) == REVERT $LABEL ($GROUP[$INDEX]) -> stored $REVERT_STORED: $1"; [ "$DRY" = 1 ] && { echo "$(stamp) (dry run, no write)"; return 0; }
  local a=0 v; while :; do a=$((a+1)); W $GROUP $INDEX $REVERT_STORED 2>&1 | grep -vE '^(before|landed|after) '; v=$(READ_IDX $GROUP $INDEX 2>/dev/null); echo "$(stamp) read-back $GROUP[$INDEX]=$v (attempt $a)"; [ "$v" = "$REVERT_STORED" ] && return 0
    [ $a -ge 5 ] && { echo "$(stamp) REVERT $LABEL NOT VERIFIED after $a attempts: OWNER MUST SET $LABEL BACK TO ITS PREVIOUS VALUE ON THE DISPLAY; still retrying"; nap $((POLL_S*4)); }; nap "$POLL_S"; done; }
# log line (no action) when discharge - outlet has been < 5 K for 5 reads with the compressor on, outside the defrost and start windows
dmo_warn() { [ "$rec" = 0 ] && [ "$sw" = 0 ] && num "$hz" && awk -v h="$hz" 'BEGIN{exit !(h>0)}' && [ "${ds:-0}" -ge 5 ] && echo "$(stamp) WARN discharge - outlet < 5 K for $ds reads (hz=$hz eev=$eev sh=$sh), no action"; return 0; }
read_at() { # epoch -> fills globals; bad = why this minute cannot be judged, or empty
  bad=$(stale $1); local f=0
  fc=$(fault $1) || f=1; dis=$(last discharge_gas $1) || f=1; sh=$(last suction_superheat $1) || f=1; dmo=$(last discharge_minus_outlet $1) || f=1
  hz=$(last compressor_frequency $1) || f=1; eev=$(last main_eev $1) || f=1; ld=$(last_defrost $1) || f=1; ons=$(onsets_4h $1) || f=1; ls=$(last_start $1) || f=1
  shp=$(last suction_superheat $(( $1 - 60 ))) || f=1; disp=$(last discharge_gas $(( $1 - 60 ))) || f=1; hzp=$(last compressor_frequency $(( $1 - 60 ))) || f=1; eevp=$(last main_eev $(( $1 - 60 ))) || f=1
  [ -z "$bad" ] && [ $f = 1 ] && bad="query failed"; [ -z "$bad" ] && ! num "$fc" && bad="no fault reading"; [ -z "$bad" ] && ! num "$hz" && bad="no frequency value"
  rec=0; [ "${ld:-0}" != 0 ] && [ $(( $1 - ld )) -lt 1200 ] && rec=1
  age=nan; sw=0; [ "${ls:-0}" != 0 ] && { age=$(( $1 - ls )); [ $age -lt 1200 ] && sw=1; }
  ds=0; [ -z "$bad" ] && ds=$(dmo_streak $1)
}
# the decision on the globals of read_at: r = reason or empty, w = the log-only warning. On a minute that cannot be judged only a fault acts.
judge() { w=""; r=""
  if [ -n "$bad" ]; then r=$(decide "$fc" nan nan nan nan nan nan 1 0 nan nan nan); return 0; fi
  w=$(dmo_warn); r=$(decide "$fc" "$dis" "$disp" "$sh" "$shp" "$hz" "$hzp" "$rec" "$ons" "$eev" "$eevp" "$age")
  [ -z "$r" ] && [ -n "$w" ] && [ "${DMO_REVERT:-0}" = 1 ] && r="discharge - outlet < 5 K for $ds reads (DMO_REVERT=1)"; return 0; }
epoch() { [[ $1 =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}\ [0-9]{2}:[0-9]{2}$ ]] || { echo "need \"YYYY-MM-DD HH:MM\", got '$1'" >&2; return 1; }
  date -j -f "%Y-%m-%d %H:%M:%S" "$1:00" +%s 2>/dev/null || date -d "$1" +%s; }
mdhm() { date -d @$1 +%m-%d\ %H:%M 2>/dev/null || date -r $1 +%m-%d\ %H:%M; }
case "$HOURS" in
  selftest) selftest; exit;;
  history) # FROM="YYYY-MM-DD HH:MM" TO="..." param_watch.sh ... history : every minute's decision over a recorded span, no write; ends with the counts
    a=$(epoch "$FROM") || exit 2; b=$(epoch "$TO") || exit 2; DRY=1; nrev=0; nwarn=0; nmin=0; nbad=0; lastrev=0; t=$a
    while [ $t -lt $b ]; do read_at $t; judge; nmin=$((nmin+1)); [ -n "$bad" ] && nbad=$((nbad+1)); [ -n "$w" ] && { nwarn=$((nwarn+1)); echo "$(mdhm $t) $w"; }
      if [ -n "$r" ]; then [ $(( t - lastrev )) -gt 120 ] && nrev=$((nrev+1)); lastrev=$t; echo "$(mdhm $t) WOULD REVERT: $r"; fi
      t=$((t+60)); done
    echo "history $FROM .. $TO: $nrev revert episodes, $nwarn warn minutes, $nmin minutes read, $nbad of them could not be judged"
    [ $((nbad*10)) -lt $nmin ] || { echo "history: NOT A PROOF, a tenth or more of the span has no usable data"; exit 1; }; exit;;
  replay) at=$(epoch "$AT") || exit 2; DRY=1; read_at $at; judge  # never writes
    echo "at $AT: hz=$hzp/$hz eev=$eevp/$eev sh=$shp/$sh dmo=$dmo dmo_streak=$ds dis=$disp/$dis fault=$fc recovery=$rec start_window=$sw run_age=$age onsets4h=$ons bad=${bad:-no}"
    [ -n "$w" ] && echo "$w"; [ -n "$r" ] && revert "$r" || echo "decision: none"; exit;;
esac
mkdir -p "$LOGDIR" && : >>"$LOG" || { echo "log $LOG is not writable: not armed" >&2; exit 2; }
if [ -t 1 ]; then exec > >(tee -a "$LOG") 2>&1; else exec >>"$LOG" 2>&1; fi
trap 'echo "$(stamp) killed by a signal: $LABEL is no longer guarded"; exit 143' TERM INT
echo "$(stamp) param_watch start: $LABEL ($GROUP[$INDEX]), $HOURS h, revert stored $REVERT_STORED, dry=$DRY, log $LOG"
# preflight: a watcher that could not see or could not write must not look armed
for f in param_write.py shadow_read.py; do [ -r "$TOOLS/$f" ] || { echo "$(stamp) NOT ARMED: $TOOLS/$f is missing"; exit 2; }; done
v=""; for k in 1 2 3; do v=$(READ_IDX $GROUP $INDEX 2>/dev/null); num "$v" && break; v=""; [ $k -lt 3 ] && nap "$POLL_S"; done
[ -n "$v" ] || { echo "$(stamp) NOT ARMED: $GROUP[$INDEX] cannot be read from the pump"; exit 2; }
[ "$v" = "$REVERT_STORED" ] && { echo "$(stamp) NOT ARMED: $GROUP[$INDEX] already reads $v, nothing to revert"; exit 2; }
read_at $(date +%s); for k in "$fc" "$dis" "$sh" "$hz" "$eev" "$(last ambient $(date +%s))"; do num "$k" || { echo "$(stamp) NOT ARMED: a reading is missing (fault=$fc dis=$dis sh=$sh hz=$hz eev=$eev; ${bad:-ambient})"; exit 2; }; done
echo "$(stamp) armed: $GROUP[$INDEX] reads $v now"
end=$(( $(date +%s) + HOURS*3600 )); prev_hz=""; nextalive=0
while [ $(date +%s) -lt $end ]; do
  now=$(date +%s); read_at $now; judge
  if [ -n "$r" ]; then revert "$r"; echo "$(stamp) watcher done after revert: $LABEL is no longer guarded; a standby park (A42) applies from the next stop"; exit 0; fi
  if [ -n "$bad" ]; then echo "$(stamp) FAILED POLL: $bad"; nap "$POLL_S"; continue; fi
  if num "$prev_hz"; then
    ! on "$prev_hz" && on "$hz" && echo "$(stamp) start (valve $eev, probe $(last ambient $now))"
    on "$prev_hz" && ! on "$hz" && echo "$(stamp) stop (valve $eev)"
  fi
  prev_hz=$hz; [ -n "$w" ] && echo "$w"
  [ $now -ge $nextalive ] && { nextalive=$((now+1800)); echo "$(stamp) alive: hz=$hz eev=$eev sh=$sh dmo=$dmo dis=$dis fault=$fc onsets4h=$ons"; }
  nap "$POLL_S"
done
echo "$(stamp) param_watch $LABEL: $HOURS h elapsed without a revert"
