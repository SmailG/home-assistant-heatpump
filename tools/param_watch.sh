#!/bin/bash
# Generic staged watcher for ONE parameter index written as an owner-requested test (DP 118-123; never DP 124/125).
# Watches the recorder once a minute and REVERTS GROUP[INDEX] to REVERT_STORED (the value it had before the test) when a bound is crossed:
#   fault code != 0 (any row)                                   -> revert
#   discharge gas >= 85 C, compressor on, outside the 20 min after a defrost onset            -> revert
#   superheat >= 15 K on two consecutive minute reads, compressor on, outside that window    -> revert
#   (a defrost reverses the cycle: superheat read 23-36 K and the margin 2 K at 09:45 on 12-08; the first watcher reverted on it)
#   discharge - outlet < 5 K for 5 consecutive reads, compressor on, outside the 20 min after a defrost AND after a start -> LOG ONLY,
#   or -> revert when the owner opts in with DMO_REVERT=1 (the review's bound in its tightest form; 2 episodes in 4 days of normal operation)
#   (no revert: every start ramp reads it for 4-15 min (121 episodes in 107 starts, 12-04..12-08), and a normal band 02 descent
#   at opening 290-300 read it for 10 min on 12-07; a closing step raises the margin, so it is no failure path of this test;
#   the second watcher reverted on a start ramp at 10:28 on 12-08. The open branch it would flag is the HA notification's job.)
#   3 defrost onsets (valve >= 440 while the compressor runs, probe <= 0 C at the onset) within 4 h         -> revert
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
# Proof before arming (.claude/rules/watchers-arming.md, /hp-watch): selftest, replay at a recorded defrost and a recorded start (none), a forced must-fire instant
# (ONSET_WINDOW=18000 at a known defrost cluster), and history over the whole recorded span with 0 revert episodes.
GROUP=$1; INDEX=$2; REVERT_STORED=$3; HOURS=${4:-12}; DRY=${DRY:-0}; LABEL=${LABEL:-$GROUP[$INDEX]}
case "$GROUP" in parameter_group_[1-6]) ;; *) echo "GROUP must be parameter_group_1..6 (DP 118-123); never DP 124/125" >&2; exit 2;; esac
case "$INDEX$REVERT_STORED" in *[!0-9]*|'') echo "INDEX and REVERT_STORED must be integers" >&2; exit 2;; esac
LOCAL=${LOCAL:-0}; HERE=$(cd "$(dirname "$0")" && pwd)
if [ "$LOCAL" = 1 ]; then TOOLS=$HERE; LOGDIR=$HERE/logs; else REPO=~/Documents/Projects/home-assistant-heatpump; TOOLS=$REPO/tools; LOGDIR=$REPO/logs; fi
LOG=$LOGDIR/param_watch_${LABEL//[^A-Za-z0-9_]/_}_$(date +%Y%m%d_%H%M).log
DB='file:/srv/nvme/docker-apps/homeassistant/config/home-assistant_v2.db?mode=ro'
if [ "$LOCAL" = 1 ]; then Q() { sqlite3 "$DB" "$1" 2>/dev/null; }; else Q() { ssh -o ConnectTimeout=20 odroid "sqlite3 '$DB' \"$1\"" 2>/dev/null; }; fi
stamp() { date +%H:%M:%S; }
num() { case "$1" in ''|nan|*[!0-9.eE+-]*) return 1;; *) return 0;; esac; }
# recorder entity of a reading: the 21 merged readings are read from their *_best twin (one stream, bus where live, Tuya before and as
# fallback, the Tuya history merged in; their raw entities are not recorded from 12-11), the rest from the Tuya entity
eid() { case "$1" in suction_superheat|low_pressure_saturation|water_outlet|water_inlet|ambient|water_tank|suction_gas|evaporator_coil|cooling_coil_condenser_liquid|discharge_gas|low_pressure|main_eev|aux_eev|compressor_frequency|water_flow|dc_bus|compressor_current|machine_current|fan_1|pump_actual|electrical_power) echo "sensor.heat_pump_$1_best";; *) echo "sensor.heat_pump_$1";; esac; }
# last value of sensor $1 at or before epoch $2
last() { Q "select cast(s.state as real) from states s join states_meta m on m.metadata_id=s.metadata_id where m.entity_id='$(eid $1)' and s.state not in ('unknown','unavailable') and s.last_updated_ts <= $2 order by s.last_updated_ts desc limit 1;"; }
# epoch of the last defrost onset (valve >= 440 while compressor runs) at or before $1, 0 if none in 6 h
last_defrost() { local v; v=$(Q "select max(s.last_updated_ts) from states s join states_meta m on m.metadata_id=s.metadata_id where m.entity_id='sensor.heat_pump_main_eev_best' and s.state not in ('unknown','unavailable') and cast(s.state as int) >= 440 and s.last_updated_ts > $1 - 21600 and s.last_updated_ts <= $1 and (select cast(s2.state as real) from states s2 join states_meta m2 on m2.metadata_id=s2.metadata_id where m2.entity_id='sensor.heat_pump_compressor_frequency_best' and s2.state not in ('unknown','unavailable') and s2.last_updated_ts <= s.last_updated_ts order by s2.last_updated_ts desc limit 1) > 0;"); echo "${v:-0}" | cut -d. -f1; }
# epoch of the last compressor start (0 -> >0) at or before $1, 0 if none in 6 h
last_start() { local v; v=$(Q "select max(t) from (select s.last_updated_ts t, cast(s.state as real) hz, lag(cast(s.state as real)) over (order by s.last_updated_ts) phz from states s join states_meta m on m.metadata_id=s.metadata_id where m.entity_id='sensor.heat_pump_compressor_frequency_best' and s.state not in ('unknown','unavailable') and s.last_updated_ts between $1-21600 and $1) where hz>0 and phz=0"); num "$v" && echo "${v%.*}" || echo 0; }
# consecutive minute reads of discharge - outlet < 5 K ending at $1 (0-5)
dmo_streak() { local c=0 k v; for k in 0 60 120 180 240; do v=$(last discharge_minus_outlet $(( $1 - k ))); num "$v" && awk -v a="$v" 'BEGIN{exit !(a<5)}' || break; c=$((c+1)); done; echo $c; }
# defrost onsets in the last 4 h at or before $1 (distinct valve >= 440 rows at least 10 min apart), counted only when the probe read <= 0 C at the
# onset (ONSET_PROBE_MAX): the sun-heated daytime probe fires the P14 rule by itself (12-07 14:19-16:50: 3 onsets in 4 h at probe 2-5, nothing to do
# with any opening), and the four-day history replay would have reverted twice on that afternoon
# only valve rows with the compressor running at that instant count (a shutdown stroke reads 550 at 0 Hz)
onsets_4h() { Q "select group_concat(t) from (select s.last_updated_ts t from states s join states_meta m on m.metadata_id=s.metadata_id where m.entity_id='sensor.heat_pump_main_eev_best' and s.state not in ('unknown','unavailable') and cast(s.state as int) >= 440 and s.last_updated_ts > $1 - ${ONSET_WINDOW:-14400} and s.last_updated_ts <= $1 and (select cast(s2.state as real) from states s2 join states_meta m2 on m2.metadata_id=s2.metadata_id where m2.entity_id='sensor.heat_pump_compressor_frequency_best' and s2.state not in ('unknown','unavailable') and s2.last_updated_ts <= s.last_updated_ts order by s2.last_updated_ts desc limit 1) > 0 and (select cast(a.state as real) from states a join states_meta am on am.metadata_id=a.metadata_id where am.entity_id='sensor.heat_pump_ambient_best' and a.state not in ('unknown','unavailable') and a.last_updated_ts <= s.last_updated_ts order by a.last_updated_ts desc limit 1) <= ${ONSET_PROBE_MAX:-0} order by t);" | tr ',' '\n' | awk '{t=int($1); if (t - p > 600) n++; p=t} END{print n+0}'; }
if [ "$LOCAL" = 1 ]; then
  W() { docker exec -i homeassistant python3 - $1 $2 $3 < $TOOLS/param_write.py; }
  READ_IDX() { docker exec -i homeassistant python3 - $1 < $TOOLS/shadow_read.py | sed -n 's/.*\[\(.*\)\].*/\1/p' | tr -d ' ' | cut -d, -f$(( $2 + 1 )); }
else
  W() { ssh odroid "docker exec -i homeassistant python3 - $1 $2 $3" < $TOOLS/param_write.py; }
  READ_IDX() { ssh odroid "docker exec -i homeassistant python3 - $1" < $TOOLS/shadow_read.py | sed -n 's/.*\[\(.*\)\].*/\1/p' | tr -d ' ' | cut -d, -f$(( $2 + 1 )); }
fi

# decide fc dis sh sh_prev hz in_recovery onsets -> prints the reason or nothing
decide() {
  local fc=$1 dis=$2 sh=$3 shp=$4 hz=$5 rec=$6 ons=$7
  num "$fc" && awk -v f="$fc" 'BEGIN{exit !(f!=0)}' && { echo "fault code $fc"; return; }
  if [ "$rec" = 0 ] && num "$hz" && awk -v h="$hz" 'BEGIN{exit !(h>0)}'; then
    num "$dis" && awk -v d="$dis" 'BEGIN{exit !(d>=85)}' && { echo "discharge $dis C >= 85"; return; }
    num "$sh" && num "$shp" && awk -v a="$sh" -v b="$shp" 'BEGIN{exit !(a>=15 && b>=15)}' && { echo "superheat $shp, $sh K >= 15 twice"; return; }
  fi
  num "$ons" && [ "$ons" -ge 3 ] && { echo "$ons defrost onsets in 4 h"; return; }
  return 0
}
selftest() {
  f=0; t() { local want=$1; shift; got=$(decide "$@"); if [ "$want" = none ]; then [ -z "$got" ] || { echo "FAIL: expected none, got '$got' for $*"; f=1; }; else echo "$got" | grep -q "$want" || { echo "FAIL: expected '$want', got '$got' for $*"; f=1; }; fi; }
  t none        0 62 3 3 70 0 0           # healthy boost
  t none        0 62 2 2 36 0 1         # pinned floor, one defrost
  t "fault"     7 62 3 3 70 0 0
  t "discharge" 0 85 3 3 70 0 0
  t none        0 84 3 3 70 0 0
  t "superheat" 0 62 15 16 70 0 0
  t none        0 62 15 3 70 0 0          # one high read only
  t none        0 62 16 16 0 0 0          # off period: superheat reads high with the compressor stopped, no action
  t none        0 62 31 23 49 1 1        # the 12-08 09:46 defrost: superheat 31/23, margin 2, inside the recovery window: no action
  t "superheat" 0 62 31 23 49 0 1        # the same readings outside a defrost window still revert
  t none        0 86 3 3 70 1 0           # discharge 86 inside a defrost window: no action
  t none        0 62 3 3 56 0 0           # the 12-08 03:22 / 05:17 shape (margin 4 K): log only, no revert
  t "onsets"    0 62 3 3 36 0 3
  t none        0 62 3 3 36 0 2
  t none        nan nan nan nan nan 0 0  # no data: no action
  [ $f = 0 ] && echo "selftest: all passed" || { echo "selftest: FAILURES"; exit 1; }
}
revert() { echo "$(stamp) == REVERT $LABEL ($GROUP[$INDEX]) -> stored $REVERT_STORED: $1"; [ "$DRY" = 1 ] && { echo "$(stamp) (dry run, no write)"; return 0; }
  local a=0; while :; do a=$((a+1)); W $GROUP $INDEX $REVERT_STORED 2>&1 | grep -E "changed|other groups|SIDE|rror"; v=$(READ_IDX $GROUP $INDEX); echo "$(stamp) read-back $GROUP[$INDEX]=$v (attempt $a)"; [ "$v" = "$REVERT_STORED" ] && return 0
    [ $a -ge 5 ] && echo "$(stamp) REVERT $LABEL NOT VERIFIED after $a attempts: OWNER MUST SET $LABEL BACK TO ITS PREVIOUS VALUE ON THE DISPLAY; retrying every minute"; sleep 60; done; }
# log line (no action) when discharge - outlet has been < 5 K for 5 reads with the compressor on, outside the defrost and start windows
dmo_warn() { [ "$rec" = 0 ] && [ "$sw" = 0 ] && num "$hz" && awk -v h="$hz" 'BEGIN{exit !(h>0)}' && [ "${ds:-0}" -ge 5 ] && echo "$(stamp) WARN discharge - outlet < 5 K for $ds reads (hz=$hz eev=$eev sh=$sh), no action"; return 0; }
read_at() { # epoch -> fills globals
  fc=$(last fault_code $1); dis=$(last discharge_gas $1); sh=$(last suction_superheat $1); dmo=$(last discharge_minus_outlet $1)
  hz=$(last compressor_frequency $1); eev=$(last main_eev $1); ld=$(last_defrost $1); ons=$(onsets_4h $1)
  rec=0; [ "$ld" != 0 ] && [ $(( $1 - ld )) -lt 1200 ] && rec=1
  ls=$(last_start $1); sw=0; [ "$ls" != 0 ] && [ $(( $1 - ls )) -lt 1200 ] && sw=1
  ds=$(dmo_streak $1); shp=$(last suction_superheat $(( $1 - 60 )))
}
case "$HOURS" in
  selftest) selftest; exit;;
  history) # FROM="YYYY-MM-DD HH:MM" TO="..." param_watch.sh ... history : every minute's decision over a recorded span, no write; ends with the counts
    a=$(date -j -f "%Y-%m-%d %H:%M" "$FROM" +%s 2>/dev/null || date -d "$FROM" +%s) || exit 2; b=$(date -j -f "%Y-%m-%d %H:%M" "$TO" +%s 2>/dev/null || date -d "$TO" +%s) || exit 2
    DRY=1; nrev=0; nwarn=0; lastrev=0; t=$a
    while [ $t -lt $b ]; do read_at $t; w=$(dmo_warn); [ -n "$w" ] && { nwarn=$((nwarn+1)); echo "$(date -d @$t +%m-%d\ %H:%M 2>/dev/null || date -r $t +%m-%d\ %H:%M) $w"; }
      r=$(decide "$fc" "$dis" "$sh" "$shp" "$hz" "$rec" "$ons"); [ -z "$r" ] && [ -n "$w" ] && [ "${DMO_REVERT:-0}" = 1 ] && r="discharge - outlet < 5 K for $ds reads (DMO_REVERT=1)"; if [ -n "$r" ]; then [ $(( t - lastrev )) -gt 120 ] && nrev=$((nrev+1)); lastrev=$t; echo "$(date -d @$t +%m-%d\ %H:%M 2>/dev/null || date -r $t +%m-%d\ %H:%M) WOULD REVERT: $r"; fi
      t=$((t+60)); done
    echo "history $FROM .. $TO: $nrev revert episodes, $nwarn warn minutes"; exit;;
  replay) at=$(date -j -f "%Y-%m-%d %H:%M" "$AT" +%s 2>/dev/null || date -d "$AT" +%s) || exit 2; read_at $at
    echo "at $AT: hz=$hz eev=$eev sh=$shp/$sh dmo=$dmo dmo_streak=$ds dis=$dis fc=$fc recovery=$rec start_window=$sw onsets4h=$ons"
    w=$(dmo_warn); [ -n "$w" ] && echo "$w"; r=$(decide "$fc" "$dis" "$sh" "$shp" "$hz" "$rec" "$ons"); [ -z "$r" ] && [ -n "$w" ] && [ "${DMO_REVERT:-0}" = 1 ] && r="discharge - outlet < 5 K for $ds reads (DMO_REVERT=1)"
    [ -n "$r" ] && revert "$r" || echo "decision: none"; exit;;
esac
mkdir -p "$LOGDIR"; exec > >(tee -a "$LOG") 2>&1
echo "$(stamp) param_watch start: $LABEL ($GROUP[$INDEX]), $HOURS h, revert stored $REVERT_STORED, dry=$DRY, log $LOG"
end=$(( $(date +%s) + HOURS*3600 )); prev_hz=""
while [ $(date +%s) -lt $end ]; do
  now=$(date +%s); read_at $now
  if ! num "$hz"; then echo "$(stamp) poll failed (no frequency value)"; sleep 60; continue; fi
  if num "$hz" && num "$prev_hz"; then
    awk -v p="$prev_hz" -v h="$hz" 'BEGIN{exit !(p==0 && h>0)}' && echo "$(stamp) start (valve $eev, probe $(last ambient $now))"
    awk -v p="$prev_hz" -v h="$hz" 'BEGIN{exit !(p>0 && h==0)}' && echo "$(stamp) stop (valve $eev)"
  fi
  prev_hz=$hz
  w=$(dmo_warn); [ -n "$w" ] && echo "$w"
  r=$(decide "$fc" "$dis" "$sh" "$shp" "$hz" "$rec" "$ons")
  [ -z "$r" ] && [ -n "$w" ] && [ "${DMO_REVERT:-0}" = 1 ] && r="discharge - outlet < 5 K for $ds reads (DMO_REVERT=1)"
  if [ -n "$r" ]; then revert "$r"; echo "$(stamp) watcher done after revert"; exit 0; fi
  [ $(( now % 1800 )) -lt 60 ] && echo "$(stamp) alive: hz=$hz eev=$eev sh=$sh dmo=$dmo dis=$dis onsets4h=$ons"
  sleep 60
done
echo "$(stamp) param_watch $LABEL: $HOURS h elapsed without a revert"
