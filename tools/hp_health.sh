#!/usr/bin/env bash
# Is Home Assistant on the Odroid in order? For after a restart, reboot, deploy or scheduled run. Strictly read-only, no pump contact.
#   bash tools/hp_health.sh [SINCE]     SINCE = "YYYY-MM-DD HH:MM" CET; default 24 h ago
# Prints: host uptime; Home Assistant's version and container uptime; the recorder runs since SINCE; WARNING / ERROR log lines since SINCE
# (custom-integration notices left out, gree_custom lines counted); heating-rule runs whose write was not confirmed, its log lines, its last run and P23's last change;
# runs of script.heat_pump_notify with their automation; `param_watch.sh status`; free space; `hp_deploy.sh status` (live config against this tree).
# Exit 0 = all read and nothing to look at; 1 = something to look at; 2 = something could not be read (the last line names both).
#   To look at: container not running; a recorder run not closed cleanly or none open, or no state row for 10 min; a listed log line;
#   a rule run whose write was not confirmed, or no run for 65 min;
#   a notify run; a recorded watch whose unit is not active; a live file that differs from this tree. Free space is printed, not judged.
# The log goes back one Home Assistant restart: with more restarts since SINCE that part is "could not be read". Credential-shaped text in log
# lines is masked by pattern. One ssh connection for tools/hp_health_remote.py, then `hp_deploy.sh status` makes its own.
# Tests: bash tools/test_hp_health.sh (no Odroid needed).
set -uo pipefail
cd "$(dirname "$0")/.." || exit 2
ROOT=${HP_ROOT:-/srv/nvme/docker-apps/homeassistant}; DISK=${HP_DISK:-/srv/nvme}
SECTIONS="host home-assistant recorder log heating-rule notify watcher disk"
[ $# -le 1 ] || { echo 'usage: hp_health.sh ["YYYY-MM-DD HH:MM"]' >&2; exit 2; }
since=$(python3 -I -c 'import datetime as d, sys, time
s = sys.argv[1]
try: print(int(d.datetime.strptime(s, "%Y-%m-%d %H:%M").replace(tzinfo=d.timezone(d.timedelta(hours=1))).timestamp()) if s else int(time.time()) - 86400)
except ValueError: sys.exit(1)' "${1:-}") || { echo "need SINCE as \"YYYY-MM-DD HH:MM\" (CET), got '${1:-}'" >&2; exit 2; }

out=$(ssh -o ConnectTimeout=20 odroid "python3 -I - $since '$ROOT' '$DISK'" <tools/hp_health_remote.py 2>&1); rc=$?
grep -v '^@@ ' <<<"$out"
look=(); unread=()
for s in $SECTIONS; do
  code=$(sed -n "s/^@@ $s \([012]\)\$/\1/p" <<<"$out")
  case "$code" in 0) ;; 1) look+=("$s");; *) unread+=("$s");; esac
done
[ $rc = 0 ] || unread+=("ssh($rc)")

echo "== config (the live files against this tree)"
dep=$(bash tools/hp_deploy.sh status 2>&1 </dev/null); drc=$?
sed 's/^/  /' <<<"$dep"
if [ $drc != 0 ] || ! grep -qE '^[0-9]+ files differ$' <<<"$dep"; then unread+=(config); elif [ "$dep" != "0 files differ" ]; then look+=(config); fi

if [ ${#unread[@]} -gt 0 ]; then
  echo "RESULT: could not be read: ${unread[*]}${look[0]+; to look at: ${look[*]}}"; exit 2
fi
[ ${#look[@]} -eq 0 ] || { echo "RESULT: something to look at: ${look[*]}"; exit 1; }
echo "RESULT: nothing to look at"
