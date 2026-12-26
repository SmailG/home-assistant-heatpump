#!/bin/bash
# F2 hold (owner go 2026-12-05 08:39): A33 = 80 (DP 122[16] = 40) and R12 = 35 (DP 120[2] = 35), kept; then F3b: once 3 compressor
# starts have passed (or 3 h), at every start thereafter, if >= 50 % of the settled 33-36 Hz samples had the valve at the limit and
# the 5-min superheat median <= 2 K, A33 -> 70 (122[16] = 35), once. Watch for up to HOURS hours.
# Abort rules revert BOTH to 40 / 45 (90), verify the revert by a read-back, and stop:
#   fault code != 0; superheat 5-min median <= 0 at <= 36 Hz on two consecutive checks; superheat median >= 8 K at the floor after
#   the 70 step (over-closing); discharge - outlet > 20 K at the floor. Every write carries the whole-set diff; a side effect reverts.
# Usage: f2_hold.sh [HOURS] [resume]   -- "resume" skips the initial writes (values already set).
# Self-test: f2_hold.sh selftest
HOURS=${1:-14}; MODE=${2:-}
REPO=~/Documents/Projects/home-assistant-heatpump
DB='file:/srv/nvme/docker-apps/homeassistant/config/home-assistant_v2.db?mode=ro'
Q() { ssh odroid "sqlite3 '$DB' \"$1\"" 2>/dev/null; }
last() { Q "select cast(s.state as real) from states s join states_meta m on m.metadata_id=s.metadata_id where m.entity_id='sensor.heat_pump_$1' and s.state not in ('unknown','unavailable') order by s.last_updated_ts desc limit 1"; }
lastn() { Q "select group_concat(v,' ') from (select cast(s.state as real) v from states s join states_meta m on m.metadata_id=s.metadata_id where m.entity_id='sensor.heat_pump_$1' and s.state not in ('unknown','unavailable') and (s.last_updated_ts > strftime('%s','now','-$2 minutes') or s.state_id=(select max(state_id) from states s2 where s2.metadata_id=m.metadata_id)) order by s.last_updated_ts)"; }
median() { tr ' ' '\n' | grep -v '^$' | sort -n | awk '{a[NR]=$1} END{if(NR==0){print "nan"} else if(NR%2){print a[(NR+1)/2]} else {print (a[NR/2]+a[NR/2+1])/2}}'; }
stamp() { date +%H:%M:%S; }
num() { case "$1" in ''|nan|*[!0-9.eE+-]*) return 1;; *) return 0;; esac; }   # is a number
W() { ssh odroid "docker exec -i homeassistant python3 - $1 $2 $3" < $REPO/tools/param_write.py; }
READ_IDX() { # group index -> value
  ssh odroid "docker exec -i homeassistant python3 - $1" < $REPO/tools/shadow_read.py | sed -n 's/.*\[\(.*\)\].*/\1/p' | tr -d ' ' | cut -d, -f$(( $2 + 1 ))
}

# ---- pure predicates (tested by selftest) ----
is_start()  { num "$1" && num "$2" && awk -v p="$1" -v h="$2" 'BEGIN{exit !(p==0 && h>0)}'; }
is_floor()  { num "$1" && awk -v h="$1" 'BEGIN{exit !(h>=33 && h<=36)}'; }
is_pinned() { num "$1" && awk -v e="$1" -v l="$2" 'BEGIN{exit !(e<=l)}'; }
is_lowsh()  { num "$1" && awk -v s="$1" 'BEGIN{exit !(s<=2)}'; }
# abort_reason hz shm dmo fc stepped zero_streak -> prints reason or nothing
abort_reason() {
  local hz=$1 shm=$2 dmo=$3 fc=$4 stepped=$5 zs=$6
  num "$fc" && awk -v f="$fc" 'BEGIN{exit !(f!=0)}' && { echo "fault code $fc"; return; }
  is_floor "$hz" || return 0
  if num "$shm"; then
    [ "$zs" -ge 2 ] && awk -v s="$shm" 'BEGIN{exit !(s<=0)}' && { echo "superheat 5-min median <= 0 on two consecutive checks at $hz Hz"; return; }
    [ "$stepped" = 1 ] && awk -v s="$shm" 'BEGIN{exit !(s>=8)}' && { echo "superheat median $shm >= 8 K after the 70 step (over-closing)"; return; }
  fi
  num "$dmo" && awk -v d="$dmo" 'BEGIN{exit !(d>20)}' && { echo "discharge - outlet $dmo K > 20"; return; }
  return 0
}
trigger_met() { # settled pinned lowsh -> 0 if >= 50 % both and settled >= 20
  [ "$1" -ge 20 ] && [ $(( $2*2 )) -ge "$1" ] && [ $(( $3*2 )) -ge "$1" ]
}

selftest() {
  f=0; t() { if eval "$2"; then r=0; else r=1; fi; [ $r = "$1" ] || { echo "FAIL: $2 (expected exit $1)"; f=1; }; }
  t 0 'is_start 0 19'; t 1 'is_start 40 39'; t 1 'is_start "" 19'; t 1 'is_start 0 ""'; t 1 'is_start 0 0'
  t 0 'is_floor 34'; t 0 'is_floor 35'; t 0 'is_floor 36'; t 1 'is_floor 39'; t 1 'is_floor 0'; t 1 'is_floor ""'
  t 0 'is_pinned 80 80'; t 0 'is_pinned 78 80'; t 1 'is_pinned 81 80'; t 1 'is_pinned "" 80'
  t 0 'is_lowsh 2'; t 0 'is_lowsh 1.5'; t 1 'is_lowsh 2.5'; t 1 'is_lowsh nan'; t 1 'is_lowsh ""'
  t 0 '[ "$(abort_reason 35 2 10 0 0 0)" = "" ]'
  t 0 '[ "$(abort_reason 35 2 10 3 0 0)" = "fault code 3" ]'
  t 0 '[ "$(abort_reason 35 0 10 0 0 2)" != "" ]'          # zero twice -> abort
  t 0 '[ "$(abort_reason 35 0 10 0 0 1)" = "" ]'           # zero once -> no abort
  t 0 '[ "$(abort_reason 70 0 10 0 0 2)" = "" ]'           # not at the floor -> no SH rule
  t 0 '[ "$(abort_reason 35 8 10 0 1 0)" != "" ]'          # >= 8 after step -> abort
  t 0 '[ "$(abort_reason 35 8 10 0 0 0)" = "" ]'           # >= 8 before step -> no abort
  t 0 '[ "$(abort_reason 35 2 21 0 0 0)" != "" ]'          # DmO > 20 -> abort
  t 0 '[ "$(abort_reason 35 nan 10 0 0 2)" = "" ]'         # nan median -> SH rules skipped
  t 0 '[ "$(abort_reason "" 2 10 0 0 0)" = "" ]'           # no reading -> nothing
  t 0 '[ "$(abort_reason 35 2 10 0.0 0 0)" = "" ]'         # fault 0.0 -> nothing
  t 0 'trigger_met 20 10 10'; t 1 'trigger_met 20 9 10'; t 1 'trigger_met 19 19 19'; t 0 'trigger_met 30 30 15'
  [ $f = 0 ] && echo "selftest: all passed" || { echo "selftest: FAILURES"; exit 1; }
}
[ "$HOURS" = selftest ] && { selftest; exit; }

write_checked() { # group index value label
  out=$(W $1 $2 $3); echo "$out"
  echo "$out" | grep -q "other groups: no change" || { echo "$(stamp) SIDE EFFECT on $4: reverting everything"; revert_all; exit 1; }
  echo "$out" | grep -q "changed indexes: \[$2\] OK" || { echo "$(stamp) $4 did not land: reverting everything"; revert_all; exit 1; }
}
revert_all() {
  for attempt in 1 2 3 4 5; do
    echo "$(stamp) == REVERT attempt $attempt: R12 = 40, A33 = 45 (90)"
    W parameter_group_3 2 40; W parameter_group_5 16 45
    r12=$(READ_IDX parameter_group_3 2); a33=$(READ_IDX parameter_group_5 16)
    echo "$(stamp) read-back: 120[2]=$r12 122[16]=$a33"
    [ "$r12" = 40 ] && [ "$a33" = 45 ] && { echo "$(stamp) REVERT VERIFIED"; return 0; }
    sleep 20
  done
  echo "$(stamp) REVERT NOT VERIFIED after 5 attempts: OWNER MUST CHECK R12 (group R) AND A33 ON THE DISPLAY"
  return 1
}

echo "$(stamp) F2 $MODE start. hz=$(last compressor_frequency) EEV=$(last main_eev) SH=$(last suction_superheat) ambient=$(last ambient) return=$(last water_inlet) target=$(last curve_target)"
if [ "$MODE" != resume ]; then
  echo "$(stamp) == write A33 = 40 (displayed 80)"; write_checked parameter_group_5 16 40 "A33"
  echo "$(stamp) == write R12 = 35"; write_checked parameter_group_3 2 35 "R12"
else
  echo "$(stamp) resume: 120[2]=$(READ_IDX parameter_group_3 2) 122[16]=$(READ_IDX parameter_group_5 16)"
fi

t0=$(date +%s); starts=0; prev=$(last compressor_frequency); zero_streak=0; stepped=0
pinned=0; low_sh=0; settled_n=0; miss=0
while [ $(( $(date +%s) - t0 )) -lt $(( HOURS*3600 )) ]; do
  sleep 60
  hz=$(last compressor_frequency)
  if ! num "$hz"; then miss=$((miss+1)); echo "$(stamp) no frequency reading (ssh/db miss #$miss)"; [ $miss -ge 10 ] && echo "$(stamp) WARNING: 10 consecutive misses, the watch is blind"; continue; fi
  miss=0
  sh=$(last suction_superheat); shm=$(lastn suction_superheat 5 | median); eev=$(last main_eev); dmo=$(last discharge_minus_outlet); fc=$(last fault_code)
  new_start=0; is_start "$prev" "$hz" && { starts=$((starts+1)); new_start=1; echo "$(stamp) start #$starts (EEV $eev, SH $sh)"; }
  prev=$hz
  lim=$([ $stepped = 1 ] && echo 70 || echo 80)
  if is_floor "$hz"; then
    settled_n=$((settled_n+1))
    is_pinned "$eev" "$lim" && pinned=$((pinned+1))
    is_lowsh "$shm" && low_sh=$((low_sh+1))
    if num "$shm" && awk -v s="$shm" 'BEGIN{exit !(s<=0)}'; then zero_streak=$((zero_streak+1)); else zero_streak=0; fi
  else
    zero_streak=0
  fi
  [ $settled_n -gt 0 ] && [ $(( settled_n % 10 )) = 0 ] && echo "$(stamp) hz=$hz SH=$sh SHmed5=$shm EEV=$eev DmO=$dmo fault=$fc heat=$(last heat_output) W=$(last electrical_power) | settled=$settled_n pinned$lim=$pinned lowSH=$low_sh starts=$starts stepped=$stepped"
  reason=$(abort_reason "$hz" "$shm" "$dmo" "$fc" "$stepped" "$zero_streak")
  [ -n "$reason" ] && { echo "$(stamp) ABORT: $reason (EEV $eev, SH $sh)"; revert_all; exit 1; }
  # F3b: evaluated at each start once 3 starts (or 3 h) have passed
  if [ $stepped = 0 ] && { { [ $new_start = 1 ] && [ $starts -ge 3 ]; } || { [ $(( $(date +%s) - t0 )) -ge 10800 ] && [ $settled_n -ge 20 ] && [ $new_start = 1 ]; }; }; then
    if trigger_met $settled_n $pinned $low_sh; then
      echo "$(stamp) F3b trigger met: settled=$settled_n pinned80=$pinned lowSH=$low_sh starts=$starts"
      echo "$(stamp) == write A33 = 35 (displayed 70)"; write_checked parameter_group_5 16 35 "A33->70"
      stepped=1; pinned=0; low_sh=0; settled_n=0
    else
      echo "$(stamp) F3b trigger not met at start #$starts: settled=$settled_n pinned80=$pinned lowSH=$low_sh; A33 stays 80, re-evaluated at the next start"
    fi
  fi
done
echo "$(stamp) watch window over; values left as set (R12 35, A33 $([ $stepped = 1 ] && echo 70 || echo 80)). starts=$starts"
echo "$(stamp) done"
