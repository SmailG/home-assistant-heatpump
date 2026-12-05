#!/bin/bash
# F3 + F1 retest, owner-requested cloud writes (DP 122 and 120) with the whole-set diff on every write.
# 1. wait for settled 40 Hz; 2. A33 (DP 122[16], heating valve lower limit band 03) 45 -> 40 (displayed 90 -> 80);
# 3. wait for the main EEV to reach <= 100 (or 12 min); 4. R12 (DP 120[2]) 40 -> 35, up to 10 min with abort rules,
#    plus "EEV pinned at 90 for 4 min" = band 03 is not the active band; 5. restore R12 then A33; final full diff.
# Both values are restored on every exit path (trap).
REPO=~/Documents/Projects/home-assistant-heatpump
SCR=/private/tmp/claude-501/s/219739864186/scratchpad
DB='file:/srv/nvme/docker-apps/homeassistant/config/home-assistant_v2.db?mode=ro'
Q() { ssh odroid "sqlite3 '$DB' \"$1\""; }
last() { Q "select cast(s.state as real) from states s join states_meta m on m.metadata_id=s.metadata_id where m.entity_id='sensor.heat_pump_$1' and s.state not in ('unknown','unavailable') order by s.last_updated_ts desc limit 1"; }
lastn() { Q "select group_concat(v,' ') from (select cast(s.state as real) v from states s join states_meta m on m.metadata_id=s.metadata_id where m.entity_id='sensor.heat_pump_$1' and s.state not in ('unknown','unavailable') and (s.last_updated_ts > strftime('%s','now','-$2 minutes') or s.state_id=(select max(state_id) from states s2 where s2.metadata_id=m.metadata_id)) order by s.last_updated_ts)"; }
median() { tr ' ' '\n' | grep -v '^$' | sort -n | awk '{a[NR]=$1} END{if(NR==0){print "nan"} else if(NR%2){print a[(NR+1)/2]} else {print (a[NR/2]+a[NR/2+1])/2}}'; }
mean() { tr ' ' '\n' | grep -v '^$' | awk '{s+=$1;n++} END{if(n==0)print "nan"; else printf "%.2f\n", s/n}'; }
stamp() { date +%H:%M:%S; }
W() { ssh odroid "docker exec -i homeassistant python3 - $1 $2 $3" < $REPO/tools/param_write.py; }
SHADOW() { ssh odroid 'docker exec -i homeassistant python3 -' < $REPO/tools/shadow_read.py | sed 's/^[0-9]* //'; }
sample() { echo "$(stamp) $1 hz=$(last compressor_frequency) SH=$(last suction_superheat) DmO=$(last discharge_minus_outlet) EEV=$(last main_eev) heat=$(last heat_output) W=$(last electrical_power) fault=$(last fault_code)"; }

A33_SET=0; R12_SET=0
restore() {
  if [ $R12_SET = 1 ]; then echo "$(stamp) == restore R12 = 40"; W parameter_group_3 2 40; R12_SET=0; fi
  if [ $A33_SET = 1 ]; then echo "$(stamp) == restore A33 = 45 (displayed 90)"; W parameter_group_5 16 45; A33_SET=0; fi
}
trap 'restore' EXIT

echo "$(stamp) waiting for settled 40 Hz (10 consecutive samples 38-41)"
while true; do
  hz=$(lastn compressor_frequency 6 | tr ' ' '\n' | tail -10 | tr '\n' ' ')
  n=$(echo $hz | wc -w); ok=1
  for v in $hz; do awk -v v="$v" 'BEGIN{exit !(v>=38 && v<=41)}' || ok=0; done
  [ "$n" -ge 10 ] && [ $ok = 1 ] && break
  echo "$(stamp) hz: $hz"; sleep 60
done
SHADOW > $SCR/f3_pre.txt
echo "$(stamp) SETTLED. pre-test shadow saved. ambient $(last ambient), return $(last water_inlet), target $(last curve_target)"; sample "pre"

echo "$(stamp) == write A33 = 40 (displayed 80)"
out=$(W parameter_group_5 16 40); echo "$out"; A33_SET=1
echo "$out" | grep -q "other groups: no change" || { echo "$(stamp) SIDE EFFECT on the A33 write: stopping"; exit 1; }
echo "$out" | grep -q "changed indexes: \[16\] OK" || { echo "$(stamp) A33 write did not land as expected: stopping"; exit 1; }

echo "$(stamp) waiting for EEV <= 100 at 40 Hz (max 12 min)"
for i in $(seq 1 24); do
  sleep 30; sample "A33=80"
  hz=$(last compressor_frequency); eev=$(last main_eev)
  awk -v a="$hz" 'BEGIN{exit !(a==0)}' && { echo "$(stamp) compressor stopped before the 35 Hz step"; exit 0; }
  awk -v a="$eev" 'BEGIN{exit !(a<=100)}' && break
done

sh0=$(lastn suction_superheat 5 | median); dmo0=$(lastn discharge_minus_outlet 5 | mean)
echo "$(stamp) baseline before R12: SH median5 $sh0, DmO mean5 $dmo0, EEV $(last main_eev)"
echo "$(stamp) == write R12 = 35"
out=$(W parameter_group_3 2 35); echo "$out"; R12_SET=1
echo "$out" | grep -q "other groups: no change" || { echo "$(stamp) SIDE EFFECT on the R12 write: stopping"; exit 1; }
t0=$(date +%s); reason=""; pinned=0; below=0
for i in $(seq 1 20); do
  sleep 30
  hz=$(last compressor_frequency); shm=$(lastn suction_superheat 5 | median); dmom=$(lastn discharge_minus_outlet 5 | mean); eev=$(last main_eev); fc=$(last fault_code)
  echo "$(stamp) +$(( ($(date +%s)-t0)/60 ))m hz=$hz SH=$(last suction_superheat) SHmed5=$shm DmOmean5=$dmom EEV=$eev heat=$(last heat_output) W=$(last electrical_power) fault=$fc"
  awk -v a="$hz" 'BEGIN{exit !(a==0)}' && { reason="compressor stopped (cycle end)"; break; }
  awk -v a="$eev" 'BEGIN{exit !(a<90)}' && { below=1; pinned=0; }
  awk -v a="$eev" 'BEGIN{exit !(a==90)}' && pinned=$((pinned+1)) || pinned=0
  [ $pinned -ge 8 ] && [ $below = 0 ] && { reason="EEV pinned at 90 for 4 min with A33 = 80: band 03 is not the active band"; break; }
  case "$shm$dmom" in *nan*) echo "$(stamp) no window value, skipping rules this sample"; continue;; esac
  awk -v a="$shm" 'BEGIN{exit !(a<=0)}' && { reason="SH 5-min median <= 0"; break; }
  awk -v a="$shm" -v b="$sh0" 'BEGIN{exit !(b-a>=1.5)}' && { reason="SH median fell >= 1.5 K vs baseline"; break; }
  awk -v a="$dmom" 'BEGIN{exit !(a<4)}' && { reason="discharge-outlet 5-min mean < 4 K"; break; }
  awk -v a="$fc" 'BEGIN{exit !(a!=0)}' && { reason="fault code $fc"; break; }
done
echo "$(stamp) == end of 35 Hz phase ${reason:+(ABORT: $reason)}; EEV went below 90: $below"
restore
for i in 1 2 3 4 5 6; do sleep 30; sample "after restore"; done
SHADOW > $SCR/f3_post.txt
if diff -q $SCR/f3_pre.txt $SCR/f3_post.txt >/dev/null; then echo "$(stamp) final whole-set diff vs pre-test: identical"; else echo "$(stamp) FINAL DIFF NOT CLEAN:"; diff $SCR/f3_pre.txt $SCR/f3_post.txt; fi
echo "$(stamp) done"
