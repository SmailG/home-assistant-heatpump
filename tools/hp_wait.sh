#!/bin/bash
# Wait for ONE recorded event of the heat pump and print the row that satisfies it, then exit 0. Read-only (recorder), never writes.
# Events (the recorder stores a row only on CHANGE, so every event is defined on transitions or first crossings, never on two equal rows):
#   run-end      first compressor_frequency row = 0 whose previous row was > 0, after SINCE
#   run-start    first compressor_frequency row > 0 whose previous row was 0, after SINCE
#   ge SENSOR V  first row of sensor.heat_pump_SENSOR with value >= V after SINCE          (e.g. ge compressor_frequency 66)
#   defrost      first main_eev row >= 440 after SINCE whose latest compressor_frequency row at or before it is > 0 (a shutdown stroke, valve >= 400 with the compressor off, does not count)
#   le SENSOR V  first row with value <= V after SINCE                                     (e.g. le main_eev 85)
#   fault        first fault_code row != 0 after SINCE
#   data-after "YYYY-MM-DD HH:MM"  the recorder holds an electrical_power row at or after that instant (rows land late and only on change,
#                so a wait on row COUNTS misleads; wait on this instead, then pull; hp_analyse.py ends its grid at the last data since 12-10)
# Usage: SINCE="YYYY-MM-DD HH:MM" [TIMEOUT_MIN=240] [LOCAL=1] hp_wait.sh EVENT [ARGS]      SINCE defaults to now.
#        hp_wait.sh test            proves the detectors on recorded instants (must find the 12-08 10:59 stop and 11:11 start, must NOT find a stop
#                                   in a span with none); run it before trusting a wait on a new kind of event.
# Prints "EVENT at <CET> value=<v>" and exits 0; exits 3 on timeout, 2 on bad arguments. Poll every 60 s. One instance per event.
DB='file:/srv/nvme/docker-apps/homeassistant/config/home-assistant_v2.db?mode=ro'
if [ "${LOCAL:-0}" = 1 ]; then Q() { sqlite3 "$DB" "$1" 2>/dev/null; }; else Q() { ssh -o ConnectTimeout=20 odroid "sqlite3 '$DB' \"$1\"" 2>/dev/null; }; fi
epoch() { date -j -f "%Y-%m-%d %H:%M:%S" "$1:00" +%s 2>/dev/null || date -d "$1" +%s; }  # macOS date -j fills unspecified seconds from the clock: give them as :00 (tests with a -60 s bound were flaky, 12-09 07:40)
cet() { date -r "$1" +%m-%d\ %H:%M:%S 2>/dev/null || date -d @"$1" +%m-%d\ %H:%M:%S; }
# recorder entity of a reading: the 21 merged readings are read from their *_best twin (one stream, bus where live, Tuya before and as
# fallback, the Tuya history merged in; their raw entities are not recorded from 12-11), the rest from the Tuya entity
eid() { case "$1" in suction_superheat|low_pressure_saturation|water_outlet|water_inlet|ambient|water_tank|suction_gas|evaporator_coil|cooling_coil_condenser_liquid|discharge_gas|low_pressure|main_eev|aux_eev|compressor_frequency|water_flow|dc_bus|compressor_current|machine_current|fan_1|pump_actual|electrical_power) echo "sensor.heat_pump_$1_best";; *) echo "sensor.heat_pump_$1";; esac; }
rows() { # SENSOR SINCE -> "t|v" rows with the previous value: t|v|pv
  Q "select t, v, pv from (select s.last_updated_ts t, cast(s.state as real) v, lag(cast(s.state as real)) over (order by s.last_updated_ts) pv from states s join states_meta m on m.metadata_id=s.metadata_id where m.entity_id='$(eid $1)' and s.state not in ('unknown','unavailable') and s.last_updated_ts >= $2 - 7200) where t > $2 order by t"; }
# detect EVENT ARGS SINCE -> first matching "t|v" or nothing
detect() {
  case "$1" in
    run-end)   rows compressor_frequency "$2" | awk -F'|' '$2==0 && $3>0 {print $1"|"$2; exit}';;
    run-start) rows compressor_frequency "$2" | awk -F'|' '$2>0 && $3==0 {print $1"|"$2; exit}';;
    ge)        rows "$3" "$2" | awk -F'|' -v x="$4" '$2>=x {print $1"|"$2; exit}';;
    le)        rows "$3" "$2" | awk -F'|' -v x="$4" '$2<=x {print $1"|"$2; exit}';;
    fault)     rows fault_code "$2" | awk -F'|' '$2!=0 {print $1"|"$2; exit}';;
    defrost)   Q "select e.t, e.v from (select s.last_updated_ts t, cast(s.state as real) v from states s join states_meta m on m.metadata_id=s.metadata_id where m.entity_id='sensor.heat_pump_main_eev_best' and s.state not in ('unknown','unavailable') and s.last_updated_ts > $2 and cast(s.state as real) >= 440) e where (select cast(c.state as real) from states c join states_meta mc on mc.metadata_id=c.metadata_id where mc.entity_id='sensor.heat_pump_compressor_frequency_best' and c.state not in ('unknown','unavailable') and c.last_updated_ts <= e.t order by c.last_updated_ts desc limit 1) > 0 order by e.t limit 1";;
    data-after) Q "select s.last_updated_ts, cast(s.state as real) from states s join states_meta m on m.metadata_id=s.metadata_id where m.entity_id='sensor.heat_pump_electrical_power_best' and s.last_updated_ts >= $(epoch "$3") order by s.last_updated_ts limit 1";;
    *) echo "unknown event $1" >&2; exit 2;;
  esac; }
if [ "$1" = test ]; then
  f=0; near() { # name got expected_cet min_s max_s : got is "t|v"; passes when t is within [min,max] s of expected
    local t=${2%%|*}; t=${t%%.*}; [ -n "$2" ] || { echo "FAIL $1: nothing found"; f=1; return; }
    local d=$(( t - $(epoch "$3") )); [ $d -ge $4 ] && [ $d -le $5 ] || { echo "FAIL $1: $(cet $t) is $d s from $3"; f=1; }; }
  near "run-end finds the 12-08 10:59 stop"      "$(detect run-end $(epoch "2026-12-08 10:58"))"  "2026-12-08 10:59" -60 120
  near "run-start finds the 12-08 11:11 start"   "$(detect run-start $(epoch "2026-12-08 11:00"))" "2026-12-08 11:11" -60 180
  r=$(detect run-end $(epoch "2026-12-08 11:00")); t=${r%%|*}; t=${t%%.*}; [ -z "$r" ] || [ $t -gt $(epoch "2026-12-08 11:11") ] || { echo "FAIL run-end control: found a stop before the 11:11 start: $(cet $t)"; f=1; }
  near "ge compressor_frequency 66 (12-08 04:59)" "$(detect ge $(epoch "2026-12-08 04:50") compressor_frequency 66)" "2026-12-08 04:59" -60 120
  near "le main_eev 85 (12-08 about 06:24)"       "$(detect le $(epoch "2026-12-08 05:59") main_eev 85)" "2026-12-08 06:24" -300 600
  r=$(detect fault $(epoch "2026-12-04 11:00")); [ -z "$r" ] || { echo "FAIL fault: expected none since 12-04, got $r"; f=1; }
  r=$(detect ge $(epoch "2026-12-04 11:00") discharge_gas 85); [ -z "$r" ] || { echo "FAIL ge discharge 85: expected none since 12-04, got $r"; f=1; }
  near "defrost finds the 12-09 06:22 onset"      "$(detect defrost $(epoch "2026-12-09 06:00"))" "2026-12-09 06:21" 0 120
  near "defrost skips the 02:26 and 03:29 shutdown strokes" "$(detect defrost $(epoch "2026-12-09 02:20"))" "2026-12-09 06:21" 0 120
  near "data-after a past instant (12-08 10:59)" "$(detect data-after 0 "2026-12-08 10:59")" "2026-12-08 10:59" 0 120
  r=$(detect data-after 0 "$(date -v+1H +'%Y-%m-%d %H:%M' 2>/dev/null || date -d '+1 hour' +'%Y-%m-%d %H:%M')"); [ -z "$r" ] || { echo "FAIL data-after future: expected none, got $r"; f=1; }
  [ $f = 0 ] && echo "hp_wait test: all passed" || { echo "hp_wait test: FAILURES"; exit 1; }; exit $f
fi
EV=$1; shift; case "$EV" in run-end|run-start|fault|defrost) [ $# -eq 0 ] || { echo "usage: hp_wait.sh $EV" >&2; exit 2; };; ge|le) [ $# -eq 2 ] || { echo "usage: hp_wait.sh $EV SENSOR VALUE" >&2; exit 2; };; data-after) [ $# -eq 1 ] || { echo "usage: hp_wait.sh data-after \"YYYY-MM-DD HH:MM\"" >&2; exit 2; };; *) echo "unknown event $EV" >&2; exit 2;; esac
S=${SINCE:+$(epoch "$SINCE")}; S=${S:-$(date +%s)}; end=$(( $(date +%s) + ${TIMEOUT_MIN:-240} * 60 ))
echo "waiting for $EV $* since $(cet $S) (timeout ${TIMEOUT_MIN:-240} min)"
while [ $(date +%s) -lt $end ]; do
  r=$(detect "$EV" "$S" "$1" "$2"); if [ -n "$r" ]; then t=${r%%|*}; echo "$EV $* at $(cet ${t%%.*}) value=${r##*|}"; exit 0; fi
  sleep 60
done
echo "timeout: no $EV $* since $(cet $S)"; exit 3
