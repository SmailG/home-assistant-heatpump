#!/bin/bash
# F2 trial, single watcher (owner go 2026-12-05 18:52, after the 18:23 false abort on a post-defrost recovery).
# Writes, in order, each with the whole-set diff (any side effect -> revert what was written, stop):
#   A33 (DP 122[16]) -> 80 (stored 40; 76 from 12-05 19:12 to 12-06 23:12); R12 (DP 120[2]) -> 35; A01 (DP 121[4]) -> 25.
# Then watches for HOURS hours, one check a minute. Abort rules apply only at the floor (33-36 Hz) and OUTSIDE a recovery
# window (20 min after the valve read >= 400 or the coil read >= 15 C, i.e. a defrost):
#   fault != 0 (any time)                      -> revert everything
#   superheat 5-min median <= 0 twice          -> staged
#   superheat 5-min median >= 8                -> staged
#   discharge - outlet 5-min median > 20       -> staged
#   > 3 upward valve moves of >= 2 steps in 10 min while above the limit (hunting) -> staged
# Staged revert, last change first: stage 1 = today's opening changes: band 02 opening (DP 121[19]) -> 300 (stored 150; 260 since 12-07 12:18) and A17 band 03 opening (DP 122[0]) -> 220 (stored 110; 200 since 12-07 12:00);
# stage 2 (>= 10 min later) A01 -> 30; stage 3 (>= 10 min later) R12 -> 40 and A33 -> 90. A fault code reverts everything. A17 220 and A33 80 are the trial pair from 12-06 23:12.
# Every revert is verified by a read-back. Usage: f2_trial.sh [HOURS] [resume] ; selftest: f2_trial.sh selftest
HOURS=${1:-14}; MODE=${2:-}
REPO=~/Documents/Projects/home-assistant-heatpump
DB='file:/srv/nvme/docker-apps/homeassistant/config/home-assistant_v2.db?mode=ro'
Q() { ssh odroid "sqlite3 '$DB' \"$1\"" 2>/dev/null; }
last() { Q "select cast(s.state as real) from states s join states_meta m on m.metadata_id=s.metadata_id where m.entity_id='sensor.heat_pump_$1' and s.state not in ('unknown','unavailable') order by s.last_updated_ts desc limit 1"; }
lastn() { Q "select group_concat(v,' ') from (select cast(s.state as real) v from states s join states_meta m on m.metadata_id=s.metadata_id where m.entity_id='sensor.heat_pump_$1' and s.state not in ('unknown','unavailable') and (s.last_updated_ts > strftime('%s','now','-$2 minutes') or s.state_id=(select max(state_id) from states s2 where s2.metadata_id=m.metadata_id)) order by s.last_updated_ts)"; }
maxn() { lastn "$1" "$2" | tr ' ' '\n' | grep -v '^$' | sort -n | tail -1; }
median() { tr ' ' '\n' | grep -v '^$' | sort -n | awk '{a[NR]=$1} END{if(NR==0){print "nan"} else if(NR%2){print a[(NR+1)/2]} else {print (a[NR/2]+a[NR/2+1])/2}}'; }
stamp() { date +%H:%M:%S; }
num() { case "$1" in ''|nan|*[!0-9.eE+-]*) return 1;; *) return 0;; esac; }
W() { ssh odroid "docker exec -i homeassistant python3 - $1 $2 $3" < $REPO/tools/param_write.py; }
READ_IDX() { ssh odroid "docker exec -i homeassistant python3 - $1" < $REPO/tools/shadow_read.py | sed -n 's/.*\[\(.*\)\].*/\1/p' | tr -d ' ' | cut -d, -f$(( $2 + 1 )); }

# ---- predicates ----
is_floor()  { num "$1" && awk -v h="$1" 'BEGIN{exit !(h>=33 && h<=36)}'; }
in_recovery() { # last_defrost_ts now -> 0 if within 20 min
  [ -n "$1" ] && [ $(( $2 - $1 )) -lt 1200 ]
}
# abort_reason hz shm dmom fc zero_streak -> prints reason or nothing (caller has already excluded the recovery window)
abort_reason() {
  local hz=$1 shm=$2 dmom=$3 fc=$4 zs=$5
  num "$fc" && awk -v f="$fc" 'BEGIN{exit !(f!=0)}' && { echo "fault code $fc"; return; }
  is_floor "$hz" || return 0
  if num "$shm"; then
    [ "$zs" -ge 2 ] && awk -v s="$shm" 'BEGIN{exit !(s<=0)}' && { echo "superheat 5-min median <= 0 twice at $hz Hz"; return; }
    awk -v s="$shm" 'BEGIN{exit !(s>=8)}' && { echo "superheat 5-min median $shm >= 8 K"; return; }
  fi
  num "$dmom" && awk -v d="$dmom" 'BEGIN{exit !(d>20)}' && { echo "discharge - outlet 5-min median $dmom K > 20"; return; }
  return 0
}
selftest() {
  f=0; t() { if eval "$2"; then r=0; else r=1; fi; [ $r = "$1" ] || { echo "FAIL: $2 (expected exit $1)"; f=1; }; }
  t 0 'in_recovery 1000 2000'; t 1 'in_recovery 1000 2300'; t 1 'in_recovery "" 2000'
  t 0 '[ "$(abort_reason 35 2 10 0 0)" = "" ]'
  t 0 '[ "$(abort_reason 35 2 10 3 0)" = "fault code 3" ]'
  t 0 '[ "$(abort_reason 70 2 10 3 0)" = "fault code 3" ]'          # fault fires away from the floor too
  t 0 '[ "$(abort_reason 35 0 10 0 2)" != "" ]'; t 0 '[ "$(abort_reason 35 0 10 0 1)" = "" ]'
  t 0 '[ "$(abort_reason 35 8 10 0 0)" != "" ]'; t 0 '[ "$(abort_reason 35 7.5 10 0 0)" = "" ]'
  t 0 '[ "$(abort_reason 35 2 20.5 0 0)" != "" ]'; t 0 '[ "$(abort_reason 35 2 20 0 0)" = "" ]'
  t 0 '[ "$(abort_reason 70 0 25 0 2)" = "" ]'                     # not at the floor -> only the fault rule
  t 0 '[ "$(abort_reason 35 nan nan 0 2)" = "" ]'; t 0 '[ "$(abort_reason "" 2 10 0.0 0)" = "" ]'
  [ $f = 0 ] && echo "selftest: all passed" || { echo "selftest: FAILURES"; exit 1; }
}
[ "$HOURS" = selftest ] && { selftest; exit; }

written=""  # labels written so far, for the side-effect revert
revert_a01() { for a in 1 2 3 4 5; do echo "$(stamp) == REVERT A01 = 30 (attempt $a)"; W parameter_group_4 4 30 | grep -E "changed|other groups"; v=$(READ_IDX parameter_group_4 4); echo "$(stamp) read-back 121[4]=$v"; [ "$v" = 30 ] && return 0; sleep 20; done; echo "$(stamp) REVERT A01 NOT VERIFIED: OWNER MUST SET A01 = 30 ON THE DISPLAY"; return 1; }
revert_r12_a33() { for a in 1 2 3 4 5; do echo "$(stamp) == REVERT R12 = 40, A33 = 45 (90) (attempt $a)"; W parameter_group_3 2 40 | grep -E "changed|other groups"; sleep 5; W parameter_group_5 16 45 | grep -E "changed|other groups"; r=$(READ_IDX parameter_group_3 2); x=$(READ_IDX parameter_group_5 16); echo "$(stamp) read-back 120[2]=$r 122[16]=$x"; [ "$r" = 40 ] && [ "$x" = 45 ] && return 0; sleep 20; done; echo "$(stamp) REVERT R12/A33 NOT VERIFIED: OWNER MUST CHECK GROUP R12 AND A33 ON THE DISPLAY"; return 1; }
revert_one() { g=$1; i=$2; val=$3; name=$4; for a in 1 2 3 4 5; do echo "$(stamp) == REVERT $name = $val (attempt $a)"; W $g $i $val | grep -E "changed|other groups"; v=$(READ_IDX $g $i); echo "$(stamp) read-back $g[$i]=$v"; [ "$v" = "$val" ] && return 0; sleep 20; done; echo "$(stamp) REVERT $name NOT VERIFIED: OWNER MUST SET $name ON THE DISPLAY"; return 1; }
revert_a17() { revert_one parameter_group_4 19 150 "band02-opening(300)"; revert_one parameter_group_5 0 110 "A17(220)"; }
revert_all() { revert_a17; revert_a01; revert_r12_a33; }
write_checked() { # group index value label
  out=$(W $1 $2 $3); echo "$out" | grep -vE "^(before|sent)"
  echo "$out" | grep -q "other groups: no change" || { echo "$(stamp) SIDE EFFECT on $4: reverting everything written"; revert_all; exit 1; }
  echo "$out" | grep -q "changed indexes: \[$2\] OK" || { echo "$(stamp) $4 did not land: reverting everything written"; revert_all; exit 1; }
  written="$written $4"; sleep 10
}

echo "$(stamp) F2 trial $MODE start. hz=$(last compressor_frequency) EEV=$(last main_eev) SH=$(last suction_superheat) coil=$(last evaporator_coil) return=$(last water_inlet) target=$(last curve_target) ambient=$(last ambient)"
echo "$(stamp) before: 120[2]=$(READ_IDX parameter_group_3 2) 121[4]=$(READ_IDX parameter_group_4 4) 122[0]=$(READ_IDX parameter_group_5 0) 122[16]=$(READ_IDX parameter_group_5 16) 123[3]=$(READ_IDX parameter_group_6 3)"
if [ "$MODE" != resume ]; then
  echo "$(stamp) == write A33 = 40 (displayed 80)"; write_checked parameter_group_5 16 40 "A33"
  echo "$(stamp) == write R12 = 35";                write_checked parameter_group_3 2 35 "R12"
  echo "$(stamp) == write A01 = 25";                write_checked parameter_group_4 4 25 "A01"
fi
echo "$(stamp) after: 120[2]=$(READ_IDX parameter_group_3 2) 121[4]=$(READ_IDX parameter_group_4 4) 122[16]=$(READ_IDX parameter_group_5 16)"

t0=$(date +%s); prev=$(last compressor_frequency); prev_eev=$(last main_eev); zs=0; stage=0; stage_ts=0; starts=0; miss=0; last_defrost=""; ups=""; n=0
while [ $(( $(date +%s) - t0 )) -lt $(( HOURS*3600 )) ]; do
  sleep 60; now=$(date +%s); n=$((n+1))
  hz=$(last compressor_frequency); eev=$(last main_eev); coil=$(last evaporator_coil)
  if ! num "$hz" || ! num "$eev"; then miss=$((miss+1)); echo "$(stamp) reading missed (#$miss)"; [ $miss -ge 10 ] && echo "$(stamp) WARNING: 10 consecutive misses, the watch is blind"; continue; fi
  miss=0
  sh=$(last suction_superheat); shm=$(lastn suction_superheat 5 | median); dmom=$(lastn discharge_minus_outlet 5 | median); fc=$(last fault_code)
  # defrost detection: compressor running AND (valve >= 400 or coil >= 15 C). With the compressor off a
  # valve >= 400 is the shutdown stroke and a warm coil is still air (12-07 17:35 false positive).
  if awk -v h="$hz" 'BEGIN{exit !(h>0)}' && { awk -v e="$eev" 'BEGIN{exit !(e>=400)}' || { num "$coil" && awk -v c="$coil" 'BEGIN{exit !(c>=15)}'; }; }; then
    [ -z "$last_defrost" ] || ! in_recovery "$last_defrost" "$now" && echo "$(stamp) DEFROST detected (EEV $eev, coil $coil): abort rules suspended 20 min"
    last_defrost=$now
  fi
  if awk -v p="$prev" -v h="$hz" 'BEGIN{exit !(p==0 && h>0)}'; then starts=$((starts+1)); echo "$(stamp) start #$starts (EEV $eev)"; fi
  if awk -v p="$prev" -v h="$hz" 'BEGIN{exit !(p>0 && h==0)}'; then echo "$(stamp) stop (EEV at stop $prev_eev, SH $sh)"; fi
  if is_floor "$hz"; then
    if num "$shm" && awk -v s="$shm" 'BEGIN{exit !(s<=0)}'; then zs=$((zs+1)); else zs=0; fi
    lim=80; awk -v a="$prev_eev" -v b="$eev" -v l=$lim 'BEGIN{exit !(b-a>=2 && a>l)}' && { ups="$ups $now"; echo "$(stamp) upward move $prev_eev -> $eev (SH $sh)"; }
  else zs=0; fi
  n10=$(for u in $ups; do [ $((now-u)) -le 600 ] && echo x; done | wc -l | tr -d ' ')
  [ $(( n % 10 )) = 0 ] && echo "$(stamp) hz=$hz EEV=$eev SH=$sh SHmed5=$shm DmOmed5=$dmom coil=$coil fault=$fc heat=$(last heat_output) W=$(last electrical_power) starts=$starts stage=$stage"
  reason=""
  if in_recovery "$last_defrost" "$now"; then
    num "$fc" && awk -v f="$fc" 'BEGIN{exit !(f!=0)}' && reason="fault code $fc"
  else
    reason=$(abort_reason "$hz" "$shm" "$dmom" "$fc" "$zs")
    [ -z "$reason" ] && is_floor "$hz" && [ "$n10" -gt 3 ] && reason="$n10 upward valve moves in 10 min at the floor (hunting)"
  fi
  if [ -n "$reason" ]; then
    case "$reason" in fault*) echo "$(stamp) ABORT (fault): $reason -> revert everything"; revert_all; exit 1;; esac
    if [ $stage = 0 ]; then echo "$(stamp) ABORT stage 1: $reason (EEV $eev, SH $sh) -> revert the two opening changes only"; revert_a17; stage=1; stage_ts=$now; zs=0
    elif [ $stage = 1 ] && [ $(( now - stage_ts )) -ge 600 ]; then echo "$(stamp) ABORT stage 2: $reason persists -> revert A01"; revert_a01; stage=2; stage_ts=$now; zs=0
    elif [ $stage = 2 ] && [ $(( now - stage_ts )) -ge 600 ]; then echo "$(stamp) ABORT stage 3: $reason persists -> revert R12 and A33"; revert_r12_a33; exit 1
    else echo "$(stamp) rule still firing ($reason), inside the 10-min stage window"; fi
  fi
  prev=$hz; prev_eev=$eev
done
echo "$(stamp) watch window over; values left as set (stage=$stage). starts=$starts"; echo "$(stamp) done"
