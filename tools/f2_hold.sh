#!/bin/bash
# F2 hold (owner go 2026-12-05 08:39): A33 = 80 (DP 122[16] = 40) and R12 = 35 (DP 120[2] = 35), kept; then F3b: after 3 compressor
# starts (or 3 h) at 35 Hz, if the valve is pinned at 80 with the 5-min superheat median <= 2 K in most settled samples, A33 -> 70
# (122[16] = 35), once. Watch for up to HOURS hours. Abort rules revert BOTH to 40 / 45 (90) and stop:
#   fault code != 0; superheat 5-min median <= 0 at <= 36 Hz on two consecutive checks; superheat median >= 8 K at 35 Hz after the
#   70 step (over-closing); discharge - outlet > 20 K. Every write carries the whole-set diff; a side effect reverts and stops.
HOURS=${1:-14}
REPO=~/Documents/Projects/home-assistant-heatpump
DB='file:/srv/nvme/docker-apps/homeassistant/config/home-assistant_v2.db?mode=ro'
Q() { ssh odroid "sqlite3 '$DB' \"$1\""; }
last() { Q "select cast(s.state as real) from states s join states_meta m on m.metadata_id=s.metadata_id where m.entity_id='sensor.heat_pump_$1' and s.state not in ('unknown','unavailable') order by s.last_updated_ts desc limit 1"; }
lastn() { Q "select group_concat(v,' ') from (select cast(s.state as real) v from states s join states_meta m on m.metadata_id=s.metadata_id where m.entity_id='sensor.heat_pump_$1' and s.state not in ('unknown','unavailable') and (s.last_updated_ts > strftime('%s','now','-$2 minutes') or s.state_id=(select max(state_id) from states s2 where s2.metadata_id=m.metadata_id)) order by s.last_updated_ts)"; }
median() { tr ' ' '\n' | grep -v '^$' | sort -n | awk '{a[NR]=$1} END{if(NR==0){print "nan"} else if(NR%2){print a[(NR+1)/2]} else {print (a[NR/2]+a[NR/2+1])/2}}'; }
stamp() { date +%H:%M:%S; }
W() { ssh odroid "docker exec -i homeassistant python3 - $1 $2 $3" < $REPO/tools/param_write.py; }
write_checked() { # group index value label
  out=$(W $1 $2 $3); echo "$out"
  echo "$out" | grep -q "other groups: no change" || { echo "$(stamp) SIDE EFFECT on $4: reverting everything"; revert_all; exit 1; }
  echo "$out" | grep -q "changed indexes: \[$2\] OK" || { echo "$(stamp) $4 did not land: reverting everything"; revert_all; exit 1; }
}
revert_all() { echo "$(stamp) == REVERT R12 = 40, A33 = 45 (90)"; W parameter_group_3 2 40; W parameter_group_5 16 45; }

echo "$(stamp) F2 start. hz=$(last compressor_frequency) EEV=$(last main_eev) SH=$(last suction_superheat) ambient=$(last ambient) return=$(last water_inlet) target=$(last curve_target)"
echo "$(stamp) == write A33 = 40 (displayed 80)"; write_checked parameter_group_5 16 40 "A33"
echo "$(stamp) == write R12 = 35"; write_checked parameter_group_3 2 35 "R12"

t0=$(date +%s); starts=0; prev=$(last compressor_frequency); zero_streak=0; stepped=0
pinned=0; low_sh=0; settled_n=0
while [ $(( $(date +%s) - t0 )) -lt $(( HOURS*3600 )) ]; do
  sleep 60
  hz=$(last compressor_frequency); sh=$(last suction_superheat); shm=$(lastn suction_superheat 5 | median); eev=$(last main_eev); dmo=$(last discharge_minus_outlet); fc=$(last fault_code)
  awk -v p="$prev" -v h="$hz" 'BEGIN{exit !(p==0 && h>0)}' && { starts=$((starts+1)); echo "$(stamp) start #$starts"; }
  prev=$hz
  # settled at the floor: 33-36 Hz
  if awk -v h="$hz" 'BEGIN{exit !(h>=33 && h<=36)}'; then
    settled_n=$((settled_n+1))
    awk -v e="$eev" -v lim="$([ $stepped = 1 ] && echo 70 || echo 80)" 'BEGIN{exit !(e<=lim)}' && pinned=$((pinned+1))
    case "$shm" in nan) ;; *) awk -v s="$shm" 'BEGIN{exit !(s<=2)}' && low_sh=$((low_sh+1));; esac
  fi
  [ $(( settled_n % 10 )) = 0 ] && [ $settled_n -gt 0 ] && echo "$(stamp) hz=$hz SH=$sh SHmed5=$shm EEV=$eev DmO=$dmo fault=$fc heat=$(last heat_output) W=$(last electrical_power) | settled=$settled_n pinned=$pinned lowSH=$low_sh starts=$starts stepped=$stepped"
  # abort rules
  awk -v f="$fc" 'BEGIN{exit !(f!=0)}' && { echo "$(stamp) ABORT fault code $fc"; revert_all; exit 1; }
  if awk -v h="$hz" 'BEGIN{exit !(h>0 && h<=36)}'; then
    case "$shm" in nan) ;; *)
      if awk -v s="$shm" 'BEGIN{exit !(s<=0)}'; then zero_streak=$((zero_streak+1)); else zero_streak=0; fi
      [ $zero_streak -ge 2 ] && { echo "$(stamp) ABORT superheat 5-min median <= 0 twice at $hz Hz (EEV $eev)"; revert_all; exit 1; }
      [ $stepped = 1 ] && awk -v s="$shm" 'BEGIN{exit !(s>=8)}' && { echo "$(stamp) ABORT superheat median >= 8 K after the 70 step (over-closing)"; revert_all; exit 1; }
    ;; esac
    awk -v d="$dmo" 'BEGIN{exit !(d>20)}' && { echo "$(stamp) ABORT discharge - outlet $dmo K > 20"; revert_all; exit 1; }
  fi
  # F3b step: after 3 starts or 3 h, if pinned and low superheat in most settled samples
  if [ $stepped = 0 ] && { [ $starts -ge 3 ] || [ $(( $(date +%s) - t0 )) -ge 10800 ]; } && [ $settled_n -ge 20 ]; then
    if [ $(( pinned*10 )) -ge $(( settled_n*6 )) ] && [ $(( low_sh*10 )) -ge $(( settled_n*6 )) ]; then
      echo "$(stamp) F3b trigger met: settled=$settled_n pinned80=$pinned lowSH=$low_sh starts=$starts"
      echo "$(stamp) == write A33 = 35 (displayed 70)"; write_checked parameter_group_5 16 35 "A33->70"
      stepped=1; pinned=0; low_sh=0; settled_n=0
    else
      echo "$(stamp) F3b trigger NOT met after $starts starts: settled=$settled_n pinned80=$pinned lowSH=$low_sh; A33 stays 80"; stepped=2
    fi
  fi
done
echo "$(stamp) watch window over; values left as set (R12 35, A33 $([ $stepped = 1 ] && echo 70 || echo 80)). starts=$starts"
echo "$(stamp) done"
