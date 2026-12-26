#!/bin/bash
# F6 (owner go 2026-12-05 16:10): main EEV action period A01 (DP 121[4], protocol 0x0047, 20-90 s) 30 -> 25 s.
# 1. wait for a compressor off period; 2. write 121[4] = 25 with the whole-set diff (first cloud write to DP 121: any other
#    index moving -> restore 30 and stop); 3. watch the next run(s): descent time from the post-boost drop (EEV <= 230) to the
#    70 limit, upward reversals at the floor, superheat, discharge margin, fault. Abort -> A01 back to 30, verified by read-back.
# Abort rules at the floor (33-36 Hz): superheat 5-min median <= 0 twice; median >= 8 K; > 3 upward moves of >= 2 steps in
# 10 min while not pinned (hunting); discharge - outlet > 20 K; fault != 0.  Watch HOURS hours, then leave 25 set.
HOURS=${1:-4}
REPO=~/Documents/Projects/home-assistant-heatpump
DB='file:/srv/nvme/docker-apps/homeassistant/config/home-assistant_v2.db?mode=ro'
Q() { ssh odroid "sqlite3 '$DB' \"$1\"" 2>/dev/null; }
last() { Q "select cast(s.state as real) from states s join states_meta m on m.metadata_id=s.metadata_id where m.entity_id='sensor.heat_pump_$1' and s.state not in ('unknown','unavailable') order by s.last_updated_ts desc limit 1"; }
lastn() { Q "select group_concat(v,' ') from (select cast(s.state as real) v from states s join states_meta m on m.metadata_id=s.metadata_id where m.entity_id='sensor.heat_pump_$1' and s.state not in ('unknown','unavailable') and (s.last_updated_ts > strftime('%s','now','-$2 minutes') or s.state_id=(select max(state_id) from states s2 where s2.metadata_id=m.metadata_id)) order by s.last_updated_ts)"; }
median() { tr ' ' '\n' | grep -v '^$' | sort -n | awk '{a[NR]=$1} END{if(NR==0){print "nan"} else if(NR%2){print a[(NR+1)/2]} else {print (a[NR/2]+a[NR/2+1])/2}}'; }
stamp() { date +%H:%M:%S; }
num() { case "$1" in ''|nan|*[!0-9.eE+-]*) return 1;; *) return 0;; esac; }
W() { ssh odroid "docker exec -i homeassistant python3 - $1 $2 $3" < $REPO/tools/param_write.py; }
READ_IDX() { ssh odroid "docker exec -i homeassistant python3 - $1" < $REPO/tools/shadow_read.py | sed -n 's/.*\[\(.*\)\].*/\1/p' | tr -d ' ' | cut -d, -f$(( $2 + 1 )); }
is_floor() { num "$1" && awk -v h="$1" 'BEGIN{exit !(h>=33 && h<=36)}'; }

revert() {
  for a in 1 2 3 4 5; do
    echo "$(stamp) == REVERT attempt $a: A01 = 30"; W parameter_group_4 4 30 | grep -E "changed|other groups"
    v=$(READ_IDX parameter_group_4 4); echo "$(stamp) read-back 121[4]=$v"; [ "$v" = 30 ] && { echo "$(stamp) REVERT VERIFIED"; return 0; }; sleep 20
  done
  echo "$(stamp) REVERT NOT VERIFIED: OWNER MUST SET A01 = 30 ON THE DISPLAY"; return 1
}

echo "$(stamp) F6 start. hz=$(last compressor_frequency) EEV=$(last main_eev) return=$(last water_inlet) target=$(last curve_target) 121[4]=$(READ_IDX parameter_group_4 4)"
echo "$(stamp) waiting for the compressor to stop"
while true; do hz=$(last compressor_frequency); num "$hz" && awk -v h="$hz" 'BEGIN{exit !(h==0)}' && break; sleep 30; done
echo "$(stamp) compressor off (return $(last water_inlet)). == write A01 = 25"
out=$(W parameter_group_4 4 25); echo "$out" | grep -vE "^(before|sent)"
echo "$out" | grep -q "other groups: no change" || { echo "$(stamp) SIDE EFFECT in another group: restoring 30 and stopping"; revert; exit 1; }
echo "$out" | grep -q "changed indexes: \[4\] OK" || { echo "$(stamp) write did not land as expected: restoring 30 and stopping"; revert; exit 1; }

t0=$(date +%s); prev_eev=$(last main_eev); prev_hz=$(last compressor_frequency); zs=0; descent_start=""; descent_done=0; run_start=""
ups=""  # timestamps of upward moves >= 2 at the floor while not pinned
while [ $(( $(date +%s) - t0 )) -lt $(( HOURS*3600 )) ]; do
  sleep 30
  hz=$(last compressor_frequency); eev=$(last main_eev); sh=$(last suction_superheat); shm=$(lastn suction_superheat 5 | median); dmo=$(last discharge_minus_outlet); fc=$(last fault_code); now=$(date +%s)
  num "$hz" && num "$eev" || { echo "$(stamp) reading missed"; continue; }
  if awk -v p="$prev_hz" -v h="$hz" 'BEGIN{exit !(p==0 && h>0)}'; then run_start=$now; descent_start=""; descent_done=0; echo "$(stamp) start (EEV $eev)"; fi
  if awk -v p="$prev_hz" -v h="$hz" 'BEGIN{exit !(p>0 && h==0)}'; then echo "$(stamp) stop; run $(( (now-${run_start:-$now})/60 )) min, EEV at stop $prev_eev, descent done=$descent_done"; fi
  if [ -z "$descent_start" ] && [ -n "$run_start" ] && is_floor "$hz" && awk -v e="$eev" 'BEGIN{exit !(e<=230)}'; then descent_start=$now; echo "$(stamp) descent begins at EEV $eev ($(( (now-run_start)/60 )) min after start)"; fi
  if [ -n "$descent_start" ] && [ $descent_done = 0 ] && awk -v e="$eev" 'BEGIN{exit !(e<=70)}'; then descent_done=1; echo "$(stamp) DESCENT $(( (now-descent_start)/60 )) min from <=230 to 70 (baseline 27 min at 30 s; expected ~22 at 25 s)"; fi
  if is_floor "$hz"; then
    awk -v a="$prev_eev" -v b="$eev" 'BEGIN{exit !(b-a>=2 && a>70)}' && { ups="$ups $now"; echo "$(stamp) upward move $prev_eev -> $eev (SH $sh)"; }
    n10=$(for u in $ups; do [ $((now-u)) -le 600 ] && echo x; done | wc -l | tr -d ' ')
    [ "$n10" -gt 3 ] && { echo "$(stamp) ABORT: $n10 upward moves in 10 min at the floor (hunting)"; revert; exit 1; }
    if num "$shm"; then
      awk -v s="$shm" 'BEGIN{exit !(s<=0)}' && zs=$((zs+1)) || zs=0
      [ $zs -ge 2 ] && { echo "$(stamp) ABORT: superheat median <= 0 twice"; revert; exit 1; }
      awk -v s="$shm" 'BEGIN{exit !(s>=8)}' && { echo "$(stamp) ABORT: superheat median $shm >= 8"; revert; exit 1; }
    fi
    num "$dmo" && awk -v d="$dmo" 'BEGIN{exit !(d>20)}' && { echo "$(stamp) ABORT: discharge - outlet $dmo > 20"; revert; exit 1; }
  else zs=0; fi
  num "$fc" && awk -v f="$fc" 'BEGIN{exit !(f!=0)}' && { echo "$(stamp) ABORT: fault $fc"; revert; exit 1; }
  [ $(( (now-t0)/30 % 10 )) = 0 ] && echo "$(stamp) hz=$hz EEV=$eev SH=$sh SHmed5=$shm DmO=$dmo heat=$(last heat_output) W=$(last electrical_power)"
  prev_eev=$eev; prev_hz=$hz
done
echo "$(stamp) watch window over; A01 left at 25"; echo "$(stamp) done"
