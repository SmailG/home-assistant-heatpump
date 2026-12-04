#!/bin/bash
# F1: R12 (DP 120[2]) 40 -> 35 for 10 min once settled at 40 Hz, with relative abort rules; restore 40; full-set diff on each write.
REPO=~/Documents/Projects/home-assistant-heatpump
DB='file:/srv/nvme/docker-apps/homeassistant/config/home-assistant_v2.db?mode=ro'
Q() { ssh odroid "sqlite3 '$DB' \"$1\""; }
last() { Q "select cast(s.state as real) from states s join states_meta m on m.metadata_id=s.metadata_id where m.entity_id='sensor.heat_pump_$1' and s.state not in ('unknown','unavailable') order by s.last_updated_ts desc limit 1"; }
lastn() { Q "select group_concat(v,' ') from (select cast(s.state as real) v from states s join states_meta m on m.metadata_id=s.metadata_id where m.entity_id='sensor.heat_pump_$1' and s.state not in ('unknown','unavailable') and (s.last_updated_ts > strftime('%s','now','-$2 minutes') or s.state_id=(select max(state_id) from states s2 where s2.metadata_id=m.metadata_id)) order by s.last_updated_ts)"; }
median() { tr ' ' '\n' | grep -v '^$' | sort -n | awk '{a[NR]=$1} END{if(NR==0){print "nan"} else if(NR%2){print a[(NR+1)/2]} else {print (a[NR/2]+a[NR/2+1])/2}}'; }
mean() { tr ' ' '\n' | grep -v '^$' | awk '{s+=$1;n++} END{if(n==0)print "nan"; else printf "%.2f\n", s/n}'; }
stamp() { date +%H:%M:%S; }
W() { ssh odroid "docker exec -i homeassistant python3 - parameter_group_3 2 $1" < $REPO/tools/param_write.py; }
echo "$(stamp) waiting for settled 40 Hz (10 consecutive samples 38-41)"
while true; do
  hz=$(lastn compressor_frequency 6 | tr ' ' '\n' | tail -10 | tr '\n' ' ')
  n=$(echo $hz | wc -w); ok=1
  for v in $hz; do awk -v v="$v" 'BEGIN{exit !(v>=38 && v<=41)}' || ok=0; done
  [ "$n" -ge 10 ] && [ $ok = 1 ] && break
  echo "$(stamp) hz: $hz"; sleep 60
done
sh0=$(lastn suction_superheat 10 | median); dmo0=$(lastn discharge_minus_outlet 10 | mean); eev0=$(last main_eev)
echo "$(stamp) SETTLED. baseline 10 min: SH median $sh0, DmO mean $dmo0, EEV $eev0, ambient $(last ambient), return $(last water_inlet), target $(last curve_target)"
echo "$(stamp) == write R12 = 35"; W 35
t0=$(date +%s); reason=""
for i in $(seq 1 20); do
  sleep 30
  hz=$(last compressor_frequency); shm=$(lastn suction_superheat 5 | median); dmom=$(lastn discharge_minus_outlet 5 | mean); eev=$(last main_eev); sh=$(last suction_superheat); heat=$(last heat_output); pw=$(last electrical_power); fc=$(last fault_code)
  echo "$(stamp) +$(( ($(date +%s)-t0)/60 ))m hz=$hz SH=$sh SHmed5=$shm DmOmean5=$dmom EEV=$eev heat=$heat W=$pw fault=$fc"
  awk -v a="$hz" 'BEGIN{exit !(a==0)}' && { reason="compressor stopped (cycle end)"; break; }
  case "$shm$dmom" in *nan*) echo "$(stamp) no window value, skipping rules this sample"; continue;; esac
  awk -v a="$shm" 'BEGIN{exit !(a<=0)}' && { reason="SH 5-min median <= 0"; break; }
  awk -v a="$shm" -v b="$sh0" 'BEGIN{exit !(b-a>=1.5)}' && { reason="SH median fell >= 1.5 K vs baseline"; break; }
  awk -v a="$dmom" 'BEGIN{exit !(a<4)}' && { reason="discharge-outlet 5-min mean < 4 K"; break; }
  awk -v a="$fc" 'BEGIN{exit !(a!=0)}' && { reason="fault code $fc"; break; }
done
echo "$(stamp) == restore R12 = 40 ${reason:+(ABORT: $reason)}"; W 40
for i in 1 2 3 4 5 6; do sleep 30; echo "$(stamp) after restore hz=$(last compressor_frequency) SH=$(last suction_superheat) DmO=$(last discharge_minus_outlet) EEV=$(last main_eev)"; done
echo "$(stamp) done"
