#!/usr/bin/env bash
# Tests of hp_health.sh against a stand-in Odroid (a temporary folder, a real sqlite recorder and stub ssh / docker / uptime): nothing here
# reaches the real one. The real hp_health_remote.py and hp_deploy.sh run.  Usage: bash tools/test_hp_health.sh   exit 0 = all passed, a few seconds
SRC=$(cd "$(dirname "$0")" && pwd); TOP=$(mktemp -d "${TMPDIR:-/tmp}/hp_health_test.XXXXXX") || exit 1
export GIT_CONFIG_GLOBAL=/dev/null GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@t GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@t
NOW=$(date +%s); H=3600
lt() { { TZ=Europe/Sarajevo date -r "$1" '+%F %T.000%z' 2>/dev/null || TZ=Europe/Sarajevo date -d "@$1" '+%F %T.000%z'; } | sed 's/\(..\)$/:\1/'; }   # the log's stamp
utc() { TZ=UTC date -r "$1" '+%F %T.000000' 2>/dev/null || TZ=UTC date -d "@$1" '+%F %T.000000'; }                     # recorder_runs
sql() { sqlite3 "$D/live/config/home-assistant_v2.db" "$1"; }
logline() { echo "$(lt "$1") $2" >>"$D/live/config/home-assistant.log"; }
entry() { sql "insert into event_data(shared_data) values('{\"name\":\"Heat pump heating curve\",\"message\":\"$2: outdoor 5.0 C\",\"entity_id\":\"number.heat_pump_curve_ambient_point_p23\"}'); insert into events(event_type_id, time_fired_ts, data_id) values(1, $1, last_insert_rowid());"; }
notify() { sql "insert into states(metadata_id, state, last_updated_ts, context_id_bin) values(2,'on',$1,x'$2'),(2,'off',$1+1,x'$2'); ${3:+insert into states(metadata_id, state, last_updated_ts, context_id_bin) values($3,'on',$1-1,x'$2');}"; }

# new NAME: a repo $D/repo, the same files live in $D/live, and a healthy Home Assistant around them
new() { D=$TOP/$1; mkdir -p "$D/repo/tools" "$D/repo/config" "$D/live/config" "$D/bin" "$D/disk"; cp "$SRC/hp_health.sh" "$SRC/hp_health_remote.py" "$SRC/hp_deploy.sh" "$D/repo/tools/"; cd "$D/repo" || exit 1
  echo "a: 1" >config/configuration.yaml; for f in a18_watch.sh param_write.py shadow_read.py hp_wait.sh test_param_watch.sh hp-watch.service; do echo "$f" >"tools/$f"; done
  printf '#!/bin/bash\n[ "$1" = status ] && [ "$LOCAL" = 1 ] || exit 2; cat "$(dirname "$0")/../watch.txt"\n' >tools/param_watch.sh
  git init -q -b main . && git add -A && git commit -qm one; cp -R config tools "$D/live/"
  printf 'unit: inactive\nnothing is recorded in /x/watch.state\n' >"$D/live/watch.txt"; echo 2026.12.4 >"$D/live/config/.HA_VERSION"
  sql "create table states_meta(metadata_id integer primary key, entity_id text); create table states(state_id integer primary key, metadata_id int, state text, last_updated_ts real, context_id_bin blob);
    create table event_types(event_type_id integer primary key, event_type text); create table events(event_id integer primary key, event_type_id int, time_fired_ts real, data_id int); create table event_data(data_id integer primary key, shared_data text);
    create table recorder_runs(run_id integer primary key, start text, end text, closed_incorrect int);
    insert into states_meta values(1,'number.heat_pump_curve_ambient_point_p23'),(2,'script.heat_pump_notify'),(3,'automation.heat_pump_wet'),(4,'script.other'),(5,'automation.heat_pump_curve_ambient_point_p23_by_tariff_block');
    insert into states(metadata_id, state, last_updated_ts) values(1,'30',$NOW-30*$H),(1,'31',$NOW-5*$H),(1,'unavailable',$NOW-2*$H),(1,'31',$NOW-2*$H+60),(2,'off',$NOW-40*$H),(5,'on',$NOW-1800),(4,'off',$NOW-20);
    insert into event_types values(1,'logbook_entry'); insert into recorder_runs(start, end, closed_incorrect) values('$(utc $((NOW - 90 * H)))','$(utc $((NOW - 72 * H)))',0),('$(utc $((NOW - 72 * H)))',NULL,0);"
  entry $((NOW - 5 * H)) "P23 30 -> 31, reads 31"
  logline $((NOW - 72 * H)) "WARNING (SyncWorker_0) [homeassistant.loader] We found a custom integration pw_heatpump which has not been tested"
  logline $((NOW - 30 * H)) "ERROR (MainThread) [homeassistant.components.x] an error from before SINCE"
  logline $((NOW - 1 * H)) "WARNING (MainThread) [homeassistant.loader] We found a custom integration later"
  printf '#!/bin/bash\n[ -e "%s/nodocker" ] && { echo "Cannot connect to the Docker daemon" >&2; exit 1; }; [ "$1" = inspect ] || exit 9; cat "%s/container"\n' "$D" "$D" >"$D/bin/docker"
  echo "running $(TZ=UTC date -r $((NOW - 3 * H)) '+%FT%T' 2>/dev/null || TZ=UTC date -d "@$((NOW - 3 * H))" '+%FT%T').5Z 0" >"$D/container"
  printf '#!/bin/bash\necho " 10:00:00 up 3 days,  2:00,  load average: 0.10, 0.20, 0.30"\n' >"$D/bin/uptime"
  # the remote command runs here; "down" = no connection, "cut" = the link dies part way, "nodeploy" = only hp_deploy's calls fail
  printf '#!/bin/bash\nD="%s"; c="${@: -1}"; [ -e "$D/down" ] && { echo "ssh: connect to host odroid: Operation timed out" >&2; exit 255; }\n[ -e "$D/nodeploy" ] && [[ $c != python3\\ -I\\ -* ]] && exit 255\n[ -e "$D/cut" ] && [[ $c == python3\\ -I\\ -* ]] && { bash -c "$c" | head -n 8; exit 0; }\n[ -e "$D/noremoved" ] && [[ $c == *"python3 -c"* ]] && { echo x >>"$D/n"; [ "$(grep -c . "$D/n")" -ge 3 ] && exit 255; }\n[ -e "$D/nopending" ] && [[ $c == *restart_pending* ]] && exit 255\nexec bash -c "$c"\n' "$D" >"$D/bin/ssh"
  chmod +x "$D"/bin/*; }
health() { (cd "$D/repo" && HOME=$D HP_ROOT=$D/live HP_DISK=${DISK:-$D/disk} HP_BACKUPS=$D/bk PATH="$D/bin:$PATH" bash tools/hp_health.sh "$@" >"$D/out" 2>&1; echo $? >"$D/rc"); }
fail() { echo "$1" >>"$D/failed"; }
hasnt() { grep -qF -- "$1" "$D/out" && fail "unexpected: $1"; }
has() { grep -qF -- "$1" "$D/out" || fail "missing: $1 (got: $(tail -n 2 "$D/out"))"; }
rc() { [ "$(cat "$D/rc")" = "$1" ] || fail "exit $(cat "$D/rc"), expected $1: $(tail -n 2 "$D/out")"; }
# verdict CODE LINE: the exit code and the whole last line
verdict() { rc "$1"; [ "$(tail -n 1 "$D/out")" = "$2" ] || fail "last line: $(tail -n 1 "$D/out")"; }
look() { verdict 1 "RESULT: something to look at: $1"; }
unread() { verdict 2 "RESULT: could not be read: $1"; }

c_healthy() { logline $((NOW - H)) "WARNING (MainThread) [custom_components.gree_custom.coordinator] no answer"; health
  verdict 0 "RESULT: nothing to look at"; has "up 3 days"; has "Home Assistant 2026.12.4; container running"; has "(3 h 00 min ago)"; has "running"
  has "0 WARNING / ERROR lines"; has "gree_custom lines, counted only: 1"; hasnt "no answer"; hasnt "before SINCE"; hasnt "custom integration"
  has "Home Assistant reads P23 31 since $(TZ=Etc/GMT-1 date -r $((NOW - 5 * H)) '+%m-%d %H:%M:%S' 2>/dev/null || TZ=Etc/GMT-1 date -d "@$((NOW - 5 * H))" '+%m-%d %H:%M:%S') (its last change)"; has "1 logbook entries of the rule"; has "0 runs of script.heat_pump_notify"; has "unit: inactive"; has "GB free of"; has "0 files differ"; hasnt "@@"; }
c_since() { health "$(TZ=Etc/GMT-1 date -r $((NOW - 30 * H - 1800)) '+%F %H:%M' 2>/dev/null || TZ=Etc/GMT-1 date -d "@$((NOW - 30 * H - 1800))" '+%F %H:%M')"; look "log"; has "an error from before SINCE"
  health "yesterday"; rc 2; has "need SINCE"; health "2026-12-30 00:00" extra; rc 2; has "usage"; }
c_log() { logline $((NOW - H)) "ERROR (MainThread) [custom_components.pw_heatpump] poll failed token=abcDEF123 {'local_key': 'Zq9!x'} http://u:pw5@h/p?t=ff00 id 0123456789abcdef0123 for sensor.heat_pump_electricity_total"
  echo "  Traceback line without a stamp secretish" >>"$D/live/config/home-assistant.log"; health
  look "log"; has "1 WARNING / ERROR lines"; has "poll failed"; has "sensor.heat_pump_electricity_total"; for s in abcDEF123 'Zq9!x' pw5 ff00 0123456789abcdef0123 secretish; do hasnt "$s"; done; }
# the offset in the stamp decides (read as local time this line is before SINCE); a stamp without one is the container's local time
c_stamps() { echo "$(TZ=UTC date -r $((NOW - 24 * H + 1800)) '+%F %T' 2>/dev/null || TZ=UTC date -d "@$((NOW - 24 * H + 1800))" '+%F %T').000+00:00 ERROR (x) [y] stamped in UTC" >>"$D/live/config/home-assistant.log"
  echo "$(lt $((NOW - 2 * H)) | cut -c1-23) ERROR (x) [y] stamped without an offset" >>"$D/live/config/home-assistant.log"
  echo "$(lt $((NOW - 24 * H - 1800)) | cut -c1-23) ERROR (x) [y] local time before SINCE" >>"$D/live/config/home-assistant.log"; health; hasnt "local time before SINCE"; look "log"; has "2 WARNING / ERROR lines"; has "stamped in UTC"; has "stamped without an offset"; }
c_many() { for i in $(seq 1 43); do logline $((NOW - H + i)) "WARNING (x) [y] number $i."; done; health; look "log"; has "43 WARNING / ERROR lines"; has "number 43."; has "number 4."; hasnt "number 3."; has "(3 earlier lines not shown)"; }
c_rotated() { mv "$D/live/config/home-assistant.log" "$D/live/config/home-assistant.log.1"; logline $((NOW - H)) "INFO (x) [y] started"
  sed -i.bak "s/before SINCE/in the older file/" "$D/live/config/home-assistant.log.1"; logline $((NOW - H)) "CRITICAL (x) [y] critical in the newer"
  echo "$(lt $((NOW - 2 * H))) ERROR (x) [y] error in the older" >>"$D/live/config/home-assistant.log.1"
  sql "update recorder_runs set end='$(utc $((NOW - 3 * H)))' where run_id=2; insert into recorder_runs(start, end, closed_incorrect) values('$(utc $((NOW - 3 * H)))', NULL, 0)"; health
  look "log"; has "error in the older"; has "critical in the newer"; }
c_lostlog() { sql "update recorder_runs set end='$(utc $((NOW - 9 * H)))' where run_id=2; insert into recorder_runs(start, end, closed_incorrect) values('$(utc $((NOW - 9 * H)))','$(utc $((NOW - 3 * H)))',0),('$(utc $((NOW - 3 * H)))',NULL,0)"
  cp "$D/live/config/home-assistant.log" "$D/live/config/home-assistant.log.1"; health; unread "log"; has "the log of 1 earlier Home Assistant run(s) since SINCE is gone"; }
c_nolog() { rm "$D/live/config/home-assistant.log"; health; unread "log heating-rule"; }
c_emptylog() { : >"$D/live/config/home-assistant.log"; health; unread "log heating-rule"; has "no timestamped line in the log (1 file(s), 0 lines"; }
c_strange_log() { echo "Dec 31 05:02:07 something token=abc123" >"$D/live/config/home-assistant.log"; health; unread "log heating-rule"; has "1 lines, the first: 'Dec 31 05:02:07"; hasnt abc123; }
c_unclean() { sql "update recorder_runs set closed_incorrect=1, end='$(utc $((NOW - 2 * H)))' where run_id=2; insert into recorder_runs(start, end, closed_incorrect) values('$(utc $((NOW - 2 * H)))', NULL, 0)"
  cp "$D/live/config/home-assistant.log" "$D/live/config/home-assistant.log.1"; health; look "recorder"; has "NOT CLOSED CLEANLY"; }
c_leftopen() { sql "insert into recorder_runs(start, end, closed_incorrect) values('$(utc $((NOW - 2 * H)))', NULL, 0)"; cp "$D/live/config/home-assistant.log" "$D/live/config/home-assistant.log.1"; health; look "recorder"; has "NOT CLOSED CLEANLY"; }
c_stopped() { sql "update recorder_runs set end='$(utc $((NOW - H)))' where run_id=2"; health; look "recorder"; has "no run is open"; }
c_noruns() { sql "delete from recorder_runs"; health; unread "recorder log"; has "unknown whether these files reach back to SINCE"; }
c_nodb() { rm "$D/live/config/home-assistant_v2.db"; health; unread "recorder log heating-rule notify"; }
c_down_container() { sed -i.bak "s/running/exited/" "$D/container"; health; look "home-assistant"; has "container exited"; }
c_nodocker() { : >"$D/nodocker"; health; unread "home-assistant"; has "cannot read"; }
c_rule() { entry $((NOW - 3 * H)) "P23 31 -> 35, reads 31"; logline $((NOW - H)) "ERROR (x) [homeassistant.components.script.heat_pump_write_p23] Heat pump: write the curve ambient point (P23): Error executing script"; health
  look "log heating-rule"; has "NOT CONFIRMED"; has "P23 31 -> 35, reads 31"; [ "$(grep -c 'Error executing script' "$D/out")" = 2 ] || fail "the rule's log line is not under the rule"; }
c_curve_off() { entry $((NOW - 3 * H)) "P23 31 -> 31, reads 31; curve (P22) was off, reads off"; health; look "heating-rule"; }
c_curve_on() { entry $((NOW - 3 * H)) "P23 31 -> 31, reads 31.0; curve (P22) was off, reads on"; health; verdict 0 "RESULT: nothing to look at"; has "2 logbook entries"; }
c_oldfail() { entry $((NOW - 30 * H)) "P23 28 -> 30, reads 28"; health; verdict 0 "RESULT: nothing to look at"; }
c_odd_entry() { entry $((NOW - 3 * H)) "something else"; health; look "heating-rule"; }
c_norule() { sql "delete from events"; health; unread "heating-rule"; has "no logbook entry of the heating rule"; }
c_silent() { sql "update states set last_updated_ts=$NOW-700 where last_updated_ts>$NOW-700"; health; look "recorder"; has "NOT WRITING"; }
c_rule_silent() { sql "update states set last_updated_ts=$NOW-66*60 where metadata_id=5"; health; look "heating-rule"; has "THE RULE DOES NOT RUN: automation on"; }
c_rule_off() { sql "update states set state='off' where metadata_id=5"; health; look "heating-rule"; has "automation off"; }
c_rule_gone() { sql "delete from states where metadata_id=5"; health; unread "heating-rule"; }
c_unreadable_after() { entry $((NOW - 3 * H)) "P23 31 -> 35, reads unavailable"; health; look "heating-rule"; has "NOT CONFIRMED"; }
c_rule_line() { logline $((NOW - H)) "ERROR (x) [homeassistant.components.script.heat_pump_write_p23] Heat pump: write the curve ambient point (P23): token invalid"; health; look "log heating-rule"; hasnt "NOT CONFIRMED"; has "token invalid"; }
c_noremoved() { : >"$D/noremoved"; health; unread "config"; [ "$(grep -c . "$D/n")" = 3 ] || fail "the failing call was not the third"; }
c_nopending() { : >"$D/nopending"; health; unread "config"; }
c_nop23() { sql "delete from states where metadata_id=1"; health; unread "heating-rule"; }
c_notify() { notify $((NOW - 3 * H)) 01 3; notify $((NOW - 2 * H)) 02; notify $((NOW - 30 * H)) 03 3; sql "insert into states(metadata_id, state, last_updated_ts, context_id_bin) values(2,'off',$((NOW - H)),x'04')"; health; look "notify"; has "2 runs of script.heat_pump_notify"; has "automation.heat_pump_wet"; has "cause not recorded"; }
c_noscript() { sql "delete from states_meta where metadata_id=2"; health; unread "notify"; }
c_watching() { printf 'unit: active\nstate: parameter_group_6 5 175 A42\n' >"$D/live/watch.txt"; health; verdict 0 "RESULT: nothing to look at"; has "A42"; }
c_watch_dead() { printf 'unit: failed\nstate: parameter_group_6 5 175 A42\n' >"$D/live/watch.txt"; health; look "watcher"; }
c_watch_blank() { printf 'unit: \nnothing is recorded in x\n' >"$D/live/watch.txt"; health; unread "watcher"; }
c_watch_half() { printf 'unit: active\n' >"$D/live/watch.txt"; health; unread "watcher"; }
c_nowatcher() { rm "$D/live/watch.txt"; health; unread "watcher"; }
c_nodisk() { DISK=$D/nothing health; unread "disk"; }
c_config() { echo "a: 2" >>"$D/live/config/configuration.yaml"; health; look "config"; has "config/configuration.yaml"; }
c_nodeploy() { : >"$D/nodeploy"; health; unread "config"; }
c_both() { : >"$D/nodocker"; notify $((NOW - 2 * H)) 02; health; verdict 2 "RESULT: could not be read: home-assistant; to look at: notify"; }
c_unreachable() { : >"$D/down"; health; unread "host home-assistant recorder log heating-rule notify watcher disk ssh(255) config"; has "Operation timed out"; }
c_cut() { : >"$D/cut"; health; rc 2; has "RESULT: could not be read:"; hasnt "nothing to look at"; }

CASES=${ONLY:-$(declare -F | awk '{print $3}' | grep '^c_')}
i=0; for c in $CASES; do (new "$c"; $c) >"$TOP/$c.log" 2>&1 & i=$((i + 1)); [ $((i % ${JOBS:-8})) = 0 ] && wait; done; wait
nf=0; n=0; for c in $CASES; do n=$((n + 1)); [ -d "$TOP/$c" ] || { nf=$((nf + 1)); echo "FAIL $c: no such case"; continue; }; [ -e "$TOP/$c/failed" ] && { nf=$((nf + 1)); echo "FAIL $c: $(tr '\n' ';' <"$TOP/$c/failed")"; }; done
[ $nf = 0 ] && { echo "hp_health: all $n passed"; rm -rf "$TOP"; exit 0; }
echo "hp_health: $nf of $n FAILED, kept in $TOP"; exit 1
