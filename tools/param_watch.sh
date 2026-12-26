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
# On the Odroid (LOCAL=1; needs param_write.py and shadow_read.py next to the script, and the user unit tools/hp-watch.service):
#        LOCAL=1 LABEL=A42 param_watch.sh GROUP INDEX REVERT_STORED arm HOURS   selftest and the three replays, then start the unit and read back "armed"
#                                                   DMO_REVERT=1 in front is kept with the watch; no other option reaches the unit, so arm refuses it
#        LOCAL=1 param_watch.sh status | stop       what is watched and the log's tail | end the watch and forget it (writes nothing to the pump)
#        LOCAL=1 param_watch.sh resume              what the unit runs, at arm and at every boot: go on with the watch in watch.state until its end time
# There is no other way to start one. watch.state holds the watch (group, index, revert value, value when armed, end time, whether a revert is under
# way, DMO_REVERT, label); it is removed when the watch ends or has reverted. One watcher at a time: a lock on watch.lock, which the kernel drops when
# the watcher dies. Sent to Home Assistant (webhook heat_pump_watcher -> script.heat_pump_notify): armed, a revert, a revert that does not land, a watch
# that cannot resume or has been blind for 30 min, the parameter changed by someone else, the watch over after a blind end.
# Proofs on fixed values and recorded data, also from the Mac:
#        param_watch.sh GROUP INDEX REVERT_STORED selftest       predicates on fixed values
#        AT="2026-12-08 03:30" DRY=1 param_watch.sh GROUP INDEX REVERT_STORED replay   one decision at a recorded instant, no write
#        FROM="2026-12-04 11:00" TO="2026-12-08 11:00" param_watch.sh GROUP INDEX REVERT_STORED history
#                                                   every minute's decision over a span (LOCAL=1 on the Odroid: ~15 min for 4 days); the count of
#                                                   revert episodes on recorded normal operation must be 0 before the watcher is armed
# End-to-end tests (stub cloud and database): bash tools/test_param_watch.sh. POLL_S / CMD_T (seconds) exist for them.
# Proof before arming (.claude/rules/watchers-arming.md, /hp-watch): selftest, replay at a recorded defrost and a recorded start (none), a forced must-fire instant
# (ONSET_WINDOW=18000 at a known defrost cluster), and history over the whole recorded span with 0 revert episodes.
LOCAL=${LOCAL:-0}; HERE=$(cd "$(dirname "$0")" && pwd); STATE=$HERE/watch.state; LOCK=$HERE/watch.lock; UNIT=hp-watch.service
DRY=${DRY:-0}; POLL_S=${POLL_S:-60}; CMD_T=${CMD_T:-120}; HOOK=${HOOK:-http://localhost:8123/api/webhook/heat_pump_watcher}; PENDING=0; ARMED=""; UNTIL=""
HOOK_AUTOMATION=automation.heat_pump_message_from_the_parameter_watcher; BLIND_N=${BLIND_N:-30}
nap() { sleep "$1" 9>&- & wait $!; }  # a signal is handled at once, not after the sleep; no child keeps the lock (fd 9) of a killed watcher
stamp() { date +%H:%M:%S; }
# tell TITLE MESSAGE: one try to post to Home Assistant (never before a write). HA answers 200 to an unknown webhook too: `arm` proves the way once.
tell() { curl -fsS -m 10 -o /dev/null --data-urlencode "title=$1" --data-urlencode "message=$2" "$HOOK" 2>/dev/null 9>&- && { echo "$(stamp) sent to Home Assistant: $1"; return 0; }; echo "$(stamp) Home Assistant did not take: $1"; return 1; }
# the last message of a watch: HA may be starting, so 15 tries
tell_last() { local k; for k in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15; do tell "$1" "$2" && return 0; [ $k -lt 15 ] && nap "$POLL_S"; done; return 0; }
usage() { echo "usage: param_watch.sh GROUP INDEX REVERT_STORED arm HOURS | selftest | replay | history, or param_watch.sh resume | status | stop" >&2; exit 2; }
case "$#:$1" in
  1:resume) [ -e "$STATE" ] || { echo "nothing to resume"; exit 0; }
    read -r GROUP INDEX REVERT_STORED ARMED UNTIL PENDING DMO_REVERT LABEL <"$STATE"; MODE=resume; DRY=0; unset ONSET_WINDOW ONSET_PROBE_MAX
    [[ $ARMED =~ ^[0-9]+$ && $UNTIL =~ ^[0-9]+$ && $PENDING =~ ^[01]$ && $DMO_REVERT =~ ^[01]$ && -n $LABEL ]] || { mv "$STATE" "$STATE.damaged"; echo "$STATE.damaged is not a watch: $(cat "$STATE.damaged")"
      tell_last "Heat pump watcher: nothing is guarded" "The record of the watch cannot be read ($STATE.damaged). Arm it again."; exit 0; };;  # exit 0: a restart would not mend it
  1:status) echo "unit: $(systemctl --user is-active $UNIT)"; [ -e "$STATE" ] && echo "state: $(cat "$STATE")" || echo "nothing is recorded in $STATE"
    L=$(ls -t "$HERE"/logs/param_watch_*.log 2>/dev/null | head -n 1); [ -n "$L" ] && { echo "$L"; tail -n 5 "$L"; }; exit 0;;
  1:stop) systemctl --user stop $UNIT || { echo "NOT STOPPED: systemctl failed"; exit 1; }
    exec 9>>"$LOCK"; flock -w 10 9 || { echo "NOT STOPPED: a watcher started outside the unit still runs"; exit 1; }
    [ -e "$STATE" ] || { echo "nothing was watched"; exit 0; }
    read -r GROUP INDEX REVERT_STORED ARMED UNTIL PENDING DMO_REVERT LABEL <"$STATE"; rm -f "$STATE"
    [ "$PENDING" = 1 ] && { echo "stopped IN THE MIDDLE OF A REVERT: read $GROUP[$INDEX] and write $REVERT_STORED by hand if it still reads $ARMED"; exit 3; }
    echo "stopped; nothing is watched and nothing was written to the pump"; exit 0;;
  4:*) GROUP=$1; INDEX=$2; REVERT_STORED=$3; MODE=$4; [[ $MODE =~ ^(selftest|replay|history)$ ]] || usage;;
  5:*) GROUP=$1; INDEX=$2; REVERT_STORED=$3; MODE=$4; SPAN=$5; [[ $MODE = arm && $SPAN =~ ^[1-9][0-9]*$ ]] || usage;;
  *) usage;;
esac
LABEL=${LABEL:-$GROUP[$INDEX]}
case "$GROUP" in parameter_group_[1-6]) ;; *) echo "GROUP must be parameter_group_1..6 (DP 118-123); never DP 124/125" >&2; exit 2;; esac
[[ $INDEX =~ ^[0-9]+$ && $REVERT_STORED =~ ^[0-9]+$ ]] || { echo "INDEX and REVERT_STORED must be integers" >&2; exit 2; }
if [ "$LOCAL" = 1 ]; then TOOLS=$HERE; LOGDIR=$HERE/logs; else REPO=~/Documents/Projects/home-assistant-heatpump; TOOLS=$REPO/tools; LOGDIR=$REPO/logs; fi
LOG=$LOGDIR/param_watch_${LABEL//[^A-Za-z0-9_]/_}_$(date +%Y%m%d_%H%M).log
DB='file:/srv/nvme/docker-apps/homeassistant/config/home-assistant_v2.db?mode=ro'
if [ "$LOCAL" = 1 ]; then Q() { timeout -k 5 30 sqlite3 -cmd '.timeout 5000' "$DB" "$1" 2>/dev/null 9>&-; }
else Q() { timeout -k 5 60 ssh -o ConnectTimeout=20 odroid "sqlite3 -cmd '.timeout 5000' '$DB' \"$1\"" 2>/dev/null; }; fi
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
# newest value of sensor $1 at or before epoch $2; nothing when that row is unknown or unavailable: an older value would look like a steady reading
last() { Q "select case when s.state in ('unknown','unavailable') then null else cast(s.state as real) end from states s join states_meta m on m.metadata_id=s.metadata_id where m.entity_id='$(eid $1)' and s.last_updated_ts <= $2 order by s.last_updated_ts desc limit 1;"; }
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
  W() { timeout -k 10 "$CMD_T" docker exec -i homeassistant python3 - $1 $2 $3 < "$TOOLS"/param_write.py 9>&-; }
  READ_IDX() { timeout -k 10 "$CMD_T" docker exec -i homeassistant python3 - $1 < "$TOOLS"/shadow_read.py 9>&- | sed -n 's/.*\[\(.*\)\].*/\1/p' | tr -d ' ' | cut -d, -f$(( $2 + 1 )); }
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
  local a=0 v told=0; v=$(exec 9>&-; READ_IDX $GROUP $INDEX 2>/dev/null)  # an unreadable value never holds up a revert; another value is somebody's decision
  num "$v" && [ "$v" != "$ARMED" ] && [ "$v" != "$REVERT_STORED" ] && changed "$v"
  PENDING=1; save_state  # a reboot in the middle finishes the revert instead of forgetting it
  while :; do a=$((a+1)); ( exec 9>&-; W $GROUP $INDEX $REVERT_STORED ) 2>&1 | grep -vE '^(before|landed|after) ' 9>&-; v=$(exec 9>&-; READ_IDX $GROUP $INDEX 2>/dev/null); echo "$(stamp) read-back $GROUP[$INDEX]=$v (attempt $a)"; [ "$v" = "$REVERT_STORED" ] && return 0
    num "$v" && [ "$v" != "$ARMED" ] && changed "$v" "It had tried $a times to put it back to $REVERT_STORED."  # set at the display while the writes did not land
    [ $a -ge 5 ] && { echo "$(stamp) REVERT $LABEL NOT VERIFIED after $a attempts: OWNER MUST SET $LABEL BACK TO ITS PREVIOUS VALUE ON THE DISPLAY; still retrying"
      [ $told = 0 ] && tell "Heat pump watcher: $LABEL could NOT be put back" "Reason: $1. $a writes did not land. Set $LABEL back to its previous value on the display (stored $REVERT_STORED). The watcher keeps trying." && told=1; nap $((POLL_S*4)); }; nap "$POLL_S"; done; }
save_state() { echo "$GROUP $INDEX $REVERT_STORED $ARMED $UNTIL $PENDING ${DMO_REVERT:-0} $LABEL" >"$STATE.new" && mv "$STATE.new" "$STATE"; }
finish() { rm -f "$STATE"; echo "$(stamp) $1"; exit 0; }
changed() { tell_last "Heat pump watcher: $LABEL was changed, the watch is over" "$GROUP[$INDEX] reads $1; it read $ARMED when the watch was armed. ${2:-The watcher wrote nothing.}"; finish "$GROUP[$INDEX] reads $1, not $ARMED: changed by someone else, the watch is over"; }
# log line (no action) when discharge - outlet has been < 5 K for 5 reads with the compressor on, outside the defrost and start windows
dmo_warn() { [ "$rec" = 0 ] && [ "$sw" = 0 ] && num "$hz" && awk -v h="$hz" 'BEGIN{exit !(h>0)}' && [ "${ds:-0}" -ge 5 ] && echo "$(stamp) WARN discharge - outlet < 5 K for $ds reads (hz=$hz eev=$eev sh=$sh), no action"; return 0; }
read_at() { # epoch -> fills globals; bad = why this minute cannot be judged, miss = a reading is not there (the bounds that need it are off, the others act), or empty
  bad=$(stale $1); miss=""; local f=0
  fc=$(fault $1) || f=1; dis=$(last discharge_gas $1) || f=1; sh=$(last suction_superheat $1) || f=1; dmo=$(last discharge_minus_outlet $1) || f=1
  hz=$(last compressor_frequency $1) || f=1; eev=$(last main_eev $1) || f=1; ld=$(last_defrost $1) || f=1; ons=$(onsets_4h $1) || f=1; ls=$(last_start $1) || f=1
  shp=$(last suction_superheat $(( $1 - 60 ))) || f=1; disp=$(last discharge_gas $(( $1 - 60 ))) || f=1; hzp=$(last compressor_frequency $(( $1 - 60 ))) || f=1; eevp=$(last main_eev $(( $1 - 60 ))) || f=1
  [ -z "$bad" ] && [ $f = 1 ] && bad="query failed"; [ -z "$bad" ] && ! num "$fc" && bad="no fault reading"; [ -z "$bad" ] && ! num "$hz" && bad="no frequency value"
  [ -z "$bad" ] && ! { num "$sh" && num "$dis" && num "$eev"; } && miss="a reading is missing (superheat ${sh:-none}, discharge ${dis:-none}, valve ${eev:-none})"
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
case "$MODE" in
  selftest) selftest; exit;;
  history) # FROM="YYYY-MM-DD HH:MM" TO="..." param_watch.sh ... history : every minute's decision over a recorded span, no write; ends with the counts
    a=$(epoch "$FROM") || exit 2; b=$(epoch "$TO") || exit 2; DRY=1; nrev=0; nwarn=0; nmin=0; nbad=0; lastrev=0; t=$a
    while [ $t -lt $b ]; do read_at $t; judge; nmin=$((nmin+1)); [ -n "$bad$miss" ] && nbad=$((nbad+1)); [ -n "$w" ] && { nwarn=$((nwarn+1)); echo "$(mdhm $t) $w"; }
      if [ -n "$r" ]; then [ $(( t - lastrev )) -gt 120 ] && nrev=$((nrev+1)); lastrev=$t; echo "$(mdhm $t) WOULD REVERT: $r"; fi
      t=$((t+60)); done
    echo "history $FROM .. $TO: $nrev revert episodes, $nwarn warn minutes, $nmin minutes read, $nbad of them could not be judged"
    [ $((nbad*10)) -lt $nmin ] || { echo "history: NOT A PROOF, a tenth or more of the span has no usable data"; exit 1; }; exit;;
  replay) at=$(epoch "$AT") || exit 2; DRY=1; read_at $at; judge  # never writes
    echo "at $AT: hz=$hzp/$hz eev=$eevp/$eev sh=$shp/$sh dmo=$dmo dmo_streak=$ds dis=$disp/$dis fault=$fc recovery=$rec start_window=$sw run_age=$age onsets4h=$ons bad=${bad:-${miss:-no}}"
    [ -n "$w" ] && echo "$w"; [ -n "$r" ] && revert "$r" || echo "decision: none"; exit;;
esac
[ "$LOCAL" = 1 ] || { echo "a watcher runs on the Odroid (LOCAL=1), never on the Mac" >&2; exit 2; }
command -v flock >/dev/null || { echo "NOT ARMED: no flock" >&2; exit 2; }
if [ "$MODE" = arm ]; then
  no() { echo "NOT ARMED: $1"; exit "${2:-1}"; }
  exec 8>>"$HERE/arm.lock"; flock -n 8 || no "another arm is running" 4
  [[ ${DMO_REVERT:-0} =~ ^[01]$ ]] || no "DMO_REVERT must be 0 or 1" 2
  [ -e "$STATE" ] && no "a watch is already recorded: $(cat "$STATE") (param_watch.sh status | stop)" 4
  [ -z "${ONSET_WINDOW:-}${ONSET_PROBE_MAX:-}" ] || no "ONSET_WINDOW and ONSET_PROBE_MAX do not reach the unit; change the default in the script" 2
  systemctl --user is-enabled $UNIT >/dev/null 2>&1 && [ "$(loginctl show-user "$(id -un)" -p Linger 2>/dev/null)" = Linger=yes ] || no "$UNIT is not enabled or linger is off, the watch would not come back after a reboot" 2
  # recorded instants (the recorder keeps 60 days; pick new ones when they age out): a defrost and a start that must do nothing, a defrost cluster that must fire
  Q_AT=${QUIET_AT:-2026-12-18 03:20,2026-12-18 06:28}; F_AT=${FIRE_AT:-2026-12-05 00:05}; me() { bash "$0" "$GROUP" "$INDEX" "$REVERT_STORED" "$1"; }
  o=$(me selftest) || no "$o"; echo "$o"
  while read -r t; do o=$(AT=$t me replay </dev/null); [[ $o == *"bad=no"*"decision: none" ]] || no "the replay of $t must do nothing on good data: $o"; echo "replay $t: none"; done <<<"${Q_AT//,/$'\n'}"
  o=$(ONSET_WINDOW=18000 AT=$F_AT me replay); [[ $o == *"bad=no"*"REVERT"*"dry run"* ]] || no "the replay of $F_AT must fire: $o"; echo "replay $F_AT: fires"
  ARMED=$(exec 9>&-; READ_IDX $GROUP $INDEX 2>/dev/null); [[ $ARMED =~ ^[0-9]+$ ]] || no "$GROUP[$INDEX] cannot be read from the pump" 2
  [ "$ARMED" = "$REVERT_STORED" ] && no "$GROUP[$INDEX] already reads $ARMED, nothing to revert" 2
  read_at $(date +%s); [ -z "$bad$miss" ] && num "$(last ambient $(date +%s))" || no "not every reading is there now: ${bad:-${miss:-no ambient}}" 2
  UNTIL=$(( $(date +%s) + SPAN*3600 )); save_state; systemctl --user restart $UNIT 8>&- || { rm -f "$STATE"; no "$UNIT did not start"; }
  L=""; for k in $(seq 1 "${ARM_WAIT:-90}"); do L=$(grep -lF "until=$UNTIL reads" "$LOGDIR"/param_watch_*.log 2>/dev/null | head -n 1); [ -n "$L" ] && break; sleep 2; done
  [ -n "$L" ] || { systemctl --user stop $UNIT; rm -f "$STATE"; ls -t "$LOGDIR"/param_watch_*.log 2>/dev/null | head -n 1 | xargs tail -n 3; no "no \"armed\" line in $(( ${ARM_WAIT:-90} * 2 )) s"; }
  grep -F "until=$UNTIL reads" "$L"; echo "until $(mdhm $UNTIL), log $L"
  # the way to Home Assistant, end to end: a message, then the automation's own trace in the recorder (written within 30 s)
  t=$(date +%s); tell "Heat pump watcher: $LABEL is watched" "$GROUP[$INDEX] reads $ARMED; it is put back to $REVERT_STORED (stored) if a bound is crossed, until $(mdhm $UNTIL)."
  for k in $(seq 1 "${TELL_WAIT:-30}"); do v=$(Q "select count(*) from states s join states_meta m on m.metadata_id=s.metadata_id where m.entity_id='$HOOK_AUTOMATION' and s.state='on' and s.last_updated_ts >= $t"); [ "${v:-0}" -gt 0 ] && { echo "Home Assistant took the message"; exit 0; }; sleep 2; done
  echo "WARNING: it is armed, but $HOOK_AUTOMATION did not run: a revert would only be in the log"; exit 5
fi
exec 9>>"$LOCK"; flock -n 9 || { echo "another watcher is running (param_watch.sh status)" >&2; exit 4; }
# without a writable log it still guards; the unit's journal has the lines
if mkdir -p "$LOGDIR" && : >>"$LOG"; then if [ -t 1 ]; then exec > >(tee -a "$LOG" 9>&-) 2>&1; else exec >>"$LOG" 2>&1; fi; else echo "log $LOG is not writable"; fi
trap 'echo "$(stamp) killed by a signal: $LABEL is not guarded until the unit runs again"; exit 143' TERM INT
echo "$(stamp) param_watch start: $LABEL ($GROUP[$INDEX]), until $(mdhm $UNTIL), revert stored $REVERT_STORED, DMO_REVERT=$DMO_REVERT, log $LOG"
# preflight: a watcher that could not see or could not write must not look armed. Sets v (the pump's value) and why (empty = ready)
preflight() { local f k; why=""; v=""
  for f in param_write.py shadow_read.py; do [ -r "$TOOLS/$f" ] || { why="$TOOLS/$f is missing"; return; }; done
  for k in 1 2 3; do v=$(exec 9>&-; READ_IDX $GROUP $INDEX 2>/dev/null); num "$v" && break; v=""; [ $k -lt 3 ] && nap "$POLL_S"; done
  [ -n "$v" ] || { why="$GROUP[$INDEX] cannot be read from the pump"; return; }
  if [ "$PENDING" = 1 ] || [ "$v" != "$ARMED" ]; then return; fi  # no readings needed to finish a revert or to end the watch
  num "$(fault $(date +%s))" || why="no fault reading"; }  # the rest may still be starting up: the loop says so when it stays away
reverted() { finish "watcher done after revert: $LABEL is no longer guarded; a standby park (A42) applies from the next stop"; }
tries=0; told=0
while :; do
  # a plain watch ends at its end time; an unfinished revert has none
  [ "$PENDING" = 0 ] && [ $(date +%s) -ge $UNTIL ] && { tell_last "Heat pump watcher: the watch of $LABEL is over" "Its end time passed while it was not guarding${why:+ ($why)}. Nothing was written."; finish "param_watch $LABEL: the end time passed while it was not guarding"; }
  preflight; [ -z "$why" ] && break; tries=$((tries+1)); echo "$(stamp) cannot resume yet: $why"
  [ $tries -ge 3 ] && [ $told = 0 ] && tell "Heat pump watcher: $LABEL is not guarded" "The watch cannot go on: $why. It keeps trying; the log is $LOG." && told=1
  nap "$POLL_S"
done
[ "$v" = "$REVERT_STORED" ] && { tell_last "Heat pump watcher: $LABEL is back at its previous value" "$GROUP[$INDEX] reads $v (stored), so the watch is over. It was put back before this start; an older log in $LOGDIR may say why."; reverted; }
[ "$v" = "$ARMED" ] || changed "$v"
[ "$PENDING" = 1 ] && { revert "unfinished before the restart"; tell_last "Heat pump watcher: $LABEL was put back" "The revert begun before the restart is done: $GROUP[$INDEX] reads $REVERT_STORED (stored)."; reverted; }
echo "$(stamp) armed: $GROUP[$INDEX] until=$UNTIL reads $v now"
[ $told = 1 ] && tell "Heat pump watcher: $LABEL is guarded again" "The watch goes on until $(mdhm $UNTIL)."
blind=0; nblind=0; told=0; owed=""; prev_hz=""; nextalive=0
while [ $(date +%s) -lt $UNTIL ]; do
  now=$(date +%s); read_at $now; judge
  if [ -n "$r" ]; then revert "$r"; tell_last "Heat pump watcher: $LABEL was put back" "Reason: $r. $GROUP[$INDEX] reads $REVERT_STORED (stored) and is no longer watched. Log: $LOG"; reverted; fi
  if [ -n "$bad$miss" ]; then echo "$(stamp) FAILED POLL: $bad$miss"; [ $blind = 0 ] && t_blind=$(stamp); blind=$((blind+1)); nblind=$((nblind+1))
    [ $blind -ge $BLIND_N ] && [ $told = 0 ] && tell "Heat pump watcher: $LABEL is not guarded" "$blind polls in a row could not be judged in full: $bad$miss. A fault code would still act. Log: $LOG" && told=1
    nap "$POLL_S"; continue; fi
  [ $told = 1 ] && tell "Heat pump watcher: $LABEL is guarded again" "The readings are back."
  # Home Assistant was down as well, so nobody was told: say it once it listens again
  [ $blind -ge $BLIND_N ] && [ $told = 0 ] && owed="From $t_blind to $(stamp) the readings could not be judged. It is guarded again."; blind=0; told=0
  [ -n "$owed" ] && tell "Heat pump watcher: $LABEL was not guarded for a while" "$owed" && owed=""
  if num "$prev_hz"; then
    ! on "$prev_hz" && on "$hz" && echo "$(stamp) start (valve $eev, probe $(last ambient $now))"
    on "$prev_hz" && ! on "$hz" && echo "$(stamp) stop (valve $eev)"
  fi
  prev_hz=$hz; [ -n "$w" ] && echo "$w"
  [ $now -ge $nextalive ] && { nextalive=$((now+1800)); echo "$(stamp) alive: hz=$hz eev=$eev sh=$sh dmo=$dmo dis=$dis fault=$fc onsets4h=$ons"; }
  nap "$POLL_S"
done
[ $blind -ge $BLIND_N ] && tell_last "Heat pump watcher: the watch of $LABEL is over" "The end time passed; the last $blind polls could not be judged."
finish "param_watch $LABEL: the end time passed without a revert; $nblind polls could not be judged"
