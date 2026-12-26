#!/usr/bin/env bash
# Tests of hp_deploy.sh against a stand-in Odroid (a temporary folder and stub docker / systemctl): nothing here reaches the real one.
# Usage: bash tools/test_hp_deploy.sh     exit 0 = all passed, a few seconds
SRC=$(cd "$(dirname "$0")" && pwd); TOP=$(mktemp -d "${TMPDIR:-/tmp}/hp_deploy_test.XXXXXX") || exit 1
export GIT_CONFIG_GLOBAL=/dev/null GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@t GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@t
# the container has PyYAML, this Mac's python3 has not
export PYYAML; PYYAML=$(uv run -q --no-project --with pyyaml python -c "import os, yaml; print(os.path.dirname(os.path.dirname(yaml.__file__)))") || exit 1

# new NAME: a repo $D/repo and a live copy of its first commit in $D/live; MIN is the clock's minute on the stand-in
new() { D=$TOP/$1; mkdir -p "$D/repo/tools" "$D/repo/config/www" "$D/live/tools" "$D/bin" "$D/bk"; cp "$SRC/hp_deploy.sh" "$D/repo/tools/"; cd "$D/repo" || exit 1
  printf 'config/secrets.yaml\n' >.gitignore; echo "a: 1" >config/configuration.yaml; echo "d: 1" >config/heatpump_dashboard.yaml; echo "x" >config/www/card.js
  for f in param_watch.sh a18_watch.sh param_write.py shadow_read.py hp_wait.sh; do echo "old $f" >"tools/$f"; done; printf '#!/bin/bash\n[ ! -e tools/broken ]\n' >tools/test_param_watch.sh; echo unit >tools/hp-watch.service
  git init -q -b main . && git add -A && git commit -qm one; cp -R config tools "$D/live/"; printf 's: hunter22secret  # a note\n' >"$D/live/config/secrets.yaml"; echo "s: 1" >config/secrets.yaml; mkdir "$D/live/config/.storage"; echo "s: 1" >"$D/live/config/secrets.yaml.bak-1"; echo "2020-01-01 00:00:00.000 INFO attached to tuya MQ" >"$D/live/config/home-assistant.log"
  sqlite3 "$D/live/config/home-assistant_v2.db" "create table states_meta(metadata_id integer primary key, entity_id text); create table state_attributes(attributes_id integer primary key, shared_attrs text); insert into state_attributes values(1,'{\"id\":\"gone\"}'),(2,'{\"friendly_name\":\"x\"}'); create table states(state_id integer primary key, state text, last_updated_ts real, metadata_id int, attributes_id int); insert into states_meta values(8,'automation.removed_long_ago'),(9,'automation.was_bad'); insert into states values(1,'unavailable',1,8,2),(2,'unavailable',1,9,2),(3,'on',2,9,2);"
  cat >"$D/bin/docker" <<'EOF'
#!/bin/bash
D=$(cd "$(dirname "$0")/.." && pwd); echo "$1" >>"$D/docker"
case "$1" in
  inspect) echo img;;
  restart) [ -e "$D/norestart" ] && exit 1; sqlite3 "$D/live/config/home-assistant_v2.db" "insert or ignore into states_meta values(7,'automation.y'); insert or replace into states values(20,'unavailable',$(date +%s),7,2),(21,'on',$(date +%s),7,2); insert or ignore into states_meta values(6,'automation.removed'); insert or replace into states values(22,'unavailable',$(date +%s),6,1)"  # gone while HA stops, back after
    [ -e "$D/dead" ] || echo "$(date '+%F') 23:59:59.000 INFO attached to tuya MQ" >>"$D/live/config/home-assistant.log"
    [ -e "$D/badauto" ] && sqlite3 "$D/live/config/home-assistant_v2.db" "insert or ignore into states_meta values(1,'automation.x'); insert or replace into states values(30,'unavailable',$(date +%s)+5,1,2)"
    [ -e "$D/dbdies" ] && echo junk >"$D/live/config/home-assistant_v2.db"; exit 0;;
  run) case "$*" in *chown*) exit 0;; esac
    c=$(echo "$*" | sed -n 's/.*-v \([^ ]*\/check\):.*/\1/p'); cp "$c/configuration.yaml" "$D/checked"; echo "$*" >"$D/run_args"; ls -A "$c" >"$D/check_files"; cat "$c/secrets.yaml" >"$D/check_secrets"; xattr "$c/configuration.yaml" >"$D/xattrs" 2>/dev/null
    export D c; python() ( # what the check prints; the rest of the real command line runs as it is
    grep -q SILENT "$c/configuration.yaml" && exit 0; echo "Testing configuration at /config"; grep -q TRACE "$c/configuration.yaml" && { echo "Traceback (most recent call last)"; exit 0; }; grep -q LEAK "$c/configuration.yaml" && { echo "Invalid config: name: hunter22secret"; exit 0; }; grep -q INVALID "$c/configuration.yaml" && { echo "Invalid config for 'automation'"; exit 0; }
    grep -q BROKEN "$c/configuration.yaml" && { echo "Failed config"; exit 0; }; grep -q CRASH "$c/configuration.yaml" && exit 1; exit 0 ); export -f python
    s=${*: -1}; PYTHONPATH=$PYYAML bash -c "${s//\/config\/secrets.yaml/$D/live/config/secrets.yaml}";;
esac
EOF
  printf '#!/bin/bash\nD=$(cd "$(dirname "$0")/.." && pwd); echo "$*" >>"$D/systemctl"\n' >"$D/bin/systemctl"
  printf '#!/bin/bash\nD=$(cd "$(dirname "$0")/.." && pwd); [ "$1" = +%%M ] && { cat "$D/min"; [ -e "$D/min2" ] && mv "$D/min2" "$D/min"; exit 0; }; [ "$1" = "+%%F %%T %%s" ] && [ -e "$D/noclock" ] && exit 1; exec /bin/date "$@"\n' >"$D/bin/date"; echo 15 >"$D/min"; printf '#!/bin/bash\necho "tried to reach the Odroid" >>"$(cd "$(dirname "$0")/.." && pwd)/failed"; exit 255\n' >"$D/bin/ssh"
  # cp: "lie" leaves other content than it was given, "cpfail" fails on param_write.py; only for copies out of the staging folder
  printf '#!/bin/bash\nD=$(cd "$(dirname "$0")/.." && pwd); if [[ $1 = */stage/* ]]; then [ -e "$D/lie" ] && { echo other >"$2"; exit 0; }; [ -e "$D/cpfail" ] && [[ $1 = */param_write.py ]] && exit 1; fi; exec /bin/cp "$@"\n' >"$D/bin/cp"; chmod +x "$D"/bin/*; }
dep() { (cd "$D/repo" && HOME=$D/home HP_LOCAL=1 HP_ROOT=$D/live HP_BACKUPS=$D/bk HP_STAGE=$D/stage WAIT_S=2 SETTLE_S=0 PATH="$D/bin:$PATH" bash tools/hp_deploy.sh "$@" >"$D/out" 2>&1; echo $? >"$D/rc"); }
fail() { echo "$1" >>"$D/failed"; }
hasnt() { grep -qF -- "$1" "$D/out" && fail "unexpected: $1"; }
has() { grep -qF -- "$1" "$D/out" || fail "missing: $1 (got: $(tail -n 2 "$D/out"))"; }
rc() { [ "$(cat "$D/rc")" = "$1" ] || fail "exit $(cat "$D/rc"), expected $1: $(tail -n 2 "$D/out")"; }
live() { [ "$(cat "$D/live/$1")" = "$2" ] || fail "live $1 is '$(cat "$D/live/$1")', expected '$2'"; }
restarts() { local n; n=$(grep -c '^restart$' "$D/docker" 2>/dev/null); [ "${n:-0}" = "$1" ] || fail "restarts ${n:-0}, expected $1"; }

c_deploys() { echo "a: 2" >config/configuration.yaml; dep config; rc 0; has "DEPLOYED 1 files"; live config/configuration.yaml "a: 2"; restarts 1; grep -q "a: 2" "$D/checked" || fail "the check did not see the new file"
  grep -q "/secrets.yaml:ro" "$D/run_args" && grep -q -- "--network none" "$D/run_args" || fail "the check container is not closed: $(cat "$D/run_args")"; [ ! -s "$D/check_secrets" ] || fail "secrets.yaml was copied"; grep -qE 'storage|bak|\.db' "$D/check_files" && fail "copied for the check: $(tr '\n' ' ' <"$D/check_files")"
  [ "$(cat "$D"/bk/*/config/configuration.yaml)" = "a: 1" ] || fail "no backup"; [ ! -e "$D/stage" ] || fail "staging left behind";
  [ ! -e "$D/bk/restart_pending" ] || fail "marker left after a clean run"; }
c_no_mac_attributes() { [ "$(uname)" = Darwin ] || return 0; echo "a: 2" >config/configuration.yaml; xattr -w com.test v config/configuration.yaml; dep config; rc 0; grep -q com.test "$D/xattrs" && fail "macOS attributes were packed"; }
c_secret_is_blanked() { echo LEAK >config/configuration.yaml; dep config; rc 1; has "name: ***"; hasnt hunter22; printf 's: "hunter22secret\n' >"$D/live/config/secrets.yaml"; dep config; rc 1; has "printed nothing"; hasnt hunter22; }
c_check_traceback() { echo TRACE >config/configuration.yaml; dep config; rc 1; has "config check failed"; }
c_stage_fails() { : >"$D/stage"; echo "a: 2" >config/configuration.yaml; dep config; rc 1; has "could not copy"; live config/configuration.yaml "a: 1"; }
c_readback() { : >"$D/lie"; echo "a: 2" >config/configuration.yaml; dep config; rc 1; has "the read-back differs"; restarts 0; }
c_untracked() { echo n >config/new.yaml; dep status; has "NOT TRACKED"; dep config; rc 1; has "config/new.yaml"; dep config config/new.yaml; rc 0; live config/new.yaml n; }
c_no_clock() { : >"$D/noclock"; echo "a: 2" >config/configuration.yaml; dep config; rc 1; has "clock cannot be read"; restarts 0; }
c_second_deploy_keeps_the_first_backup() { local s; : >"$D/dead"; echo "a: 2" >config/configuration.yaml; echo n >config/new.yaml; git add config; git commit -qm two; dep config; rc 1; s=$(ls "$D/bk" | grep 2 | head -n 1); sleep 1
  echo "a: 3" >config/configuration.yaml; echo m >config/new.yaml; echo "d: 2" >config/heatpump_dashboard.yaml; dep config; rc 1; has "rollback $s"; [ "$(ls "$D/bk" | grep -c 2)" = 1 ] || fail "a second backup folder"; [ ! -e "$D/bk/$s/config/new.yaml" ] || fail "a new file was taken into the backup"
  rm "$D/dead"; sleep 1; dep rollback "$s"; rc 0; live config/configuration.yaml "a: 1"; live config/heatpump_dashboard.yaml "d: 1"; }
c_dashboard_does_the_pending_restart() { : >"$D/norestart"; echo "a: 2" >config/configuration.yaml; dep config; rc 1; rm "$D/norestart"; echo "d: 2" >config/heatpump_dashboard.yaml; echo 00 >"$D/min"; dep config; rc 1; has "nothing was changed"; echo 15 >"$D/min"; dep config; rc 0; restarts 2; dep status; hasnt "pending"; }
c_nothing() { dep config; rc 0; has "nothing to deploy"; restarts 0; }
c_new_file() { echo n >config/new.yaml; git add config/new.yaml; dep config; rc 0; live config/new.yaml n; }
c_dashboard_needs_no_restart() { echo "d: 2" >config/heatpump_dashboard.yaml; dep config; rc 0; has "no restart needed"; live config/heatpump_dashboard.yaml "d: 2"; restarts 0; }
c_broken_yaml() { echo "BROKEN" >config/configuration.yaml; dep config; rc 1; has "nothing was changed"; live config/configuration.yaml "a: 1"; restarts 0; [ ! -e "$D/stage" ] || fail "staging left behind"; }
c_check_says_nothing() { echo "SILENT" >config/configuration.yaml; dep config; rc 1; live config/configuration.yaml "a: 1"; }
c_check_invalid() { echo "INVALID" >config/configuration.yaml; dep config; rc 1; has "Invalid config"; live config/configuration.yaml "a: 1"; }
c_www_needs_no_restart() { echo y >config/www/card.js; dep config; rc 0; restarts 0; live config/www/card.js y; }
c_restart_is_not_forgotten() { : >"$D/norestart"; echo "a: 2" >config/configuration.yaml; dep config; rc 1; rm "$D/norestart"; dep status; has "restart is pending"; echo 00 >"$D/min"; dep config; rc 1; has "too close"; restarts 1; echo 15 >"$D/min"; sleep 1; dep config; rc 0; has "RESTARTED"; dep config; rc 0; has "nothing to deploy"; restarts 2; }
c_backup_fails() { chmod 500 "$D/bk"; echo "a: 2" >config/configuration.yaml; dep config; rc 1; has "nothing was changed"; live config/configuration.yaml "a: 1"; git checkout -q config; echo "v: 2" >config/heatpump_dashboard.yaml; dep config; chmod 700 "$D/bk"; rc 1; has "the backup failed"; restarts 0; }
c_copy_fails() { echo "a: 2" >config/configuration.yaml; chmod 400 "$D/live/config/configuration.yaml"; dep config; chmod 600 "$D/live/config/configuration.yaml"; rc 1; has "the copy failed half way"; restarts 0; }
c_recorder_unreadable() { : >"$D/live/config/home-assistant_v2.db"; echo "a: 2" >config/configuration.yaml; dep config; rc 1; has "not restarted"; restarts 0; }
c_check_crashes() { echo "CRASH" >config/configuration.yaml; dep config; rc 1; has "config check failed"; live config/configuration.yaml "a: 1"; }
c_live_change() { echo "edited on the box" >"$D/live/config/configuration.yaml"; echo "a: 2" >config/configuration.yaml; dep config; rc 1; has "does not contain"; live config/configuration.yaml "edited on the box"; dep status; has "LIVE HAS A CHANGE"; }
c_older_live_is_fine() { echo "a: 2" >config/configuration.yaml; git commit -qam two; echo "a: 3" >config/configuration.yaml; git commit -qam three; dep config; rc 0; live config/configuration.yaml "a: 3"; }
c_branch_behind_live() { git checkout -qb side; git checkout -q main; echo "a: 9" >config/configuration.yaml; git commit -qam newer; cp config/configuration.yaml "$D/live/config/"; git checkout -q side; dep config; rc 1; has "does not contain"; live config/configuration.yaml "a: 9"; }
c_secrets() { dep config config/secrets.yaml; rc 1; has "never deployed"; dep config config/../tools/param_write.py; rc 1; has "tools/param_write.py is never deployed"; dep config tools/param_write.py; rc 1; has "not under config/"; echo x >config/a.db; dep config config/a.db; rc 1; has "never deployed"; mkdir -p config/.storage; echo x >config/.storage/k; dep config config/.storage/k; rc 1; has "never deployed"; echo "config/priv.txt" >>.gitignore; echo x >config/priv.txt; dep config config/priv.txt; rc 1; has "git-ignored"; }
c_rule_minute() { local m; echo "a: 2" >config/configuration.yaml; for m in 01 27; do echo $m >"$D/min"; dep config; rc 1; has "nothing was changed"; done; live config/configuration.yaml "a: 1"; restarts 0; for m in 08 02 56; do echo $m >"$D/min"; echo "a: $m" >config/configuration.yaml; git commit -qam "$m"; dep config; rc 0; sleep 1; done; }
c_removed_file() { git rm -q config/www/card.js; git commit -qm gone; rm config/heatpump_dashboard.yaml; dep status; has "removed from git, still live  config/www/card.js"; has "still live  config/heatpump_dashboard.yaml"; dep config; rc 0; live config/www/card.js x; }
c_no_start() { : >"$D/dead"; echo "a: 2" >config/configuration.yaml; dep config; rc 1; has "rollback"; }
c_bad_automation() { : >"$D/badauto"; echo "a: 2" >config/configuration.yaml; dep config; rc 1; has "automation.x"; has "rollback"; }
c_already_broken_can_be_repaired() { : >"$D/badauto"; echo "a: 2" >config/configuration.yaml; dep config; rc 1; sleep 1; dep rollback "$(ls "$D/bk" | grep 2 | head -n 1)"; rc 1; has "deploy a repair"; live config/configuration.yaml "a: 1"; rm "$D/badauto"; sqlite3 "$D/live/config/home-assistant_v2.db" "delete from states where metadata_id=1"; dep config; rc 0; }
c_recorder_dies() { : >"$D/dbdies"; echo "a: 2" >config/configuration.yaml; dep config; rc 1; has "look at the automations yourself"; }
c_rollback() { echo "a: 2" >config/configuration.yaml; dep config; sleep 1; dep rollback "$(ls "$D/bk")"; rc 0; live config/configuration.yaml "a: 1"; restarts 2; dep rollback 20200101_000000; rc 1; has "no backup"; dep rollback x; rc 1; has "needs the STAMP"; sleep 1; dep rollback "$(ls "$D/bk" | grep 2 | tail -n 1)"; rc 0; live config/configuration.yaml "a: 2"; }
c_rollback_of_new_files() { echo n >config/new.yaml; git add config/new.yaml; dep config; sleep 1; dep rollback "$(ls "$D/bk" | head -n 1)"; rc 0; has "config/new.yaml"; }
c_rollback_restore_fails() { echo n >config/new.yaml; git add config/new.yaml; echo "a: 2" >config/configuration.yaml; dep config; sleep 1; chmod 400 "$D/live/config/configuration.yaml"; dep rollback "$(ls "$D/bk" | head -n 1)"; chmod 600 "$D/live/config/configuration.yaml"; rc 1; has "THE RESTORE FAILED"; restarts 1; }
c_rollback_waits_for_a_quiet_minute() { echo "a: 2" >config/configuration.yaml; dep config; echo 00 >"$D/min"; sleep 1; dep rollback "$(ls "$D/bk" | grep 2 | head -n 1)"; rc 1; has "nothing was changed"; restarts 1; live config/configuration.yaml "a: 2"; dep status; hasnt "unfinished"; echo 15 >"$D/min"; echo 00 >"$D/min2"; dep rollback "$(ls "$D/bk" | grep 2 | head -n 1)"; rc 1; has "hp_deploy.sh rollback 2"; }
c_rollback_that_does_not_start() { echo "a: 2" >config/configuration.yaml; dep config; sleep 1; : >"$D/dead"; : >"$D/live/config/home-assistant.log"; dep rollback "$(ls "$D/bk" | grep 2 | head -n 1)"; rc 1; dep status; has "a rollback is unfinished"; }
c_rollback_without_a_copy() { echo "a: 2" >config/configuration.yaml; dep config; sleep 1; chmod 500 "$D/bk"; dep rollback "$(ls "$D/bk" | grep 2 | head -n 1)"; chmod 700 "$D/bk"; rc 1; has "could not keep a copy"; live config/configuration.yaml "a: 2"; }
c_unfinished_rollback_is_not_undone() { echo "a: 2" >config/configuration.yaml; dep config; local s; s=$(ls "$D/bk" | grep 2 | head -n 1); : >"$D/norestart"; sleep 1; dep rollback "$s"; rc 1; live config/configuration.yaml "a: 1"; rm "$D/norestart"; dep status; has "unfinished: hp_deploy.sh rollback $s"; dep config; rc 1; has "would undo it"; live config/configuration.yaml "a: 1"; sleep 1; dep rollback "$s"; rc 0; has "ROLLED BACK"; live config/configuration.yaml "a: 1"; dep config; rc 0; live config/configuration.yaml "a: 2"; }
c_broken_automation_stays_broken() { : >"$D/badauto"; echo "a: 2" >config/configuration.yaml; dep config; rc 1; sleep 1; dep config; rc 1; has "automation.x"; dep config; rc 1; rm "$D/badauto"; sqlite3 "$D/live/config/home-assistant_v2.db" "delete from states where metadata_id=1"; dep config; rc 0; }
c_tools() { echo new >tools/param_watch.sh; dep tools; rc 0; live tools/param_watch.sh new; [ -x "$D/live/tools/param_watch.sh" ] || fail "not executable"; [ -e "$D/home/.config/systemd/user/hp-watch.service" ] || fail "no unit"; grep -q "enable hp-watch" "$D/systemctl" || fail "the unit is not enabled"; grep -q daemon-reload "$D/systemctl" || fail "no daemon-reload"; has "keeps the old script"; }
c_tools_copy_fails() { : >"$D/cpfail"; echo new >tools/param_watch.sh; dep tools; rc 1; has "the copy failed"; }
c_tools_readback() { : >"$D/lie"; echo new >tools/param_watch.sh; dep tools; rc 1; has "the read-back differs"; }
c_tools_live_unit_change() { echo "edited there" >"$D/live/tools/hp-watch.service"; dep status; has "LIVE HAS A CHANGE THIS BRANCH DOES NOT CONTAIN  tools/hp-watch.service"; dep tools; rc 1; has "does not contain"; }
c_tools_keep_running_script() { local i; i=$(ls -i "$D/live/tools/param_watch.sh" | awk '{print $1}'); echo new >tools/param_watch.sh; dep tools; [ "$i" != "$(ls -i "$D/live/tools/param_watch.sh" | awk '{print $1}')" ] || fail "overwritten in place"; }
c_tools_live_change() { echo "edited there" >"$D/live/tools/hp_wait.sh"; echo new >tools/param_watch.sh; dep tools; rc 1; has "does not contain"; live tools/param_watch.sh "old param_watch.sh"; }
c_tools_failing_tests() { : >tools/broken; echo new >tools/param_watch.sh; dep tools; rc 1; has "tests fail"; live tools/param_watch.sh "old param_watch.sh"; }
c_status_changes_nothing() { echo "a: 2" >config/configuration.yaml; dep status; rc 0; has "1 files differ"; live config/configuration.yaml "a: 1"; restarts 0; }

CASES=${ONLY:-$(declare -F | awk '{print $3}' | grep '^c_')}
for c in $CASES; do (new "$c"; $c) >"$TOP/$c.log" 2>&1 & done; wait
nf=0; n=0; for c in $CASES; do n=$((n + 1)); [ -e "$TOP/$c/failed" ] && { nf=$((nf + 1)); echo "FAIL $c: $(tr '\n' ';' <"$TOP/$c/failed")"; }; done
[ $nf = 0 ] && { echo "hp_deploy: all $n passed"; rm -rf "$TOP"; exit 0; }
echo "hp_deploy: $nf of $n FAILED, kept in $TOP"; exit 1
