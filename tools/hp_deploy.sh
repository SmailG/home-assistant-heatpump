#!/usr/bin/env bash
# Deploy this tree (the main clone or a worktree) to the Odroid, with the checks that were done by hand until 12-26.
#   bash tools/hp_deploy.sh status                what differs from the live files; changes nothing
#   bash tools/hp_deploy.sh config [FILE...]      config/ files (default: every tracked one that differs). In order: no live change is overwritten that this
#                                                 branch does not contain, Home Assistant's own config check on a full copy in a throwaway container,
#                                                 backup, copy, read-back, restart when a file needs one, then the log and the automations are read
#   bash tools/hp_deploy.sh tools                 the watcher's files and its systemd user unit (replaced by rename, so a running script keeps its old text)
#   bash tools/hp_deploy.sh rollback STAMP        put back what `config` replaced at STAMP (what it overwrites gets a STAMP of its own), and restart
# It never deletes a live file: one that git removed from the tree is only named by `status`. A restart that did not happen or failed is remembered on the
# Odroid, and the next `config` does it. Tests: bash tools/test_hp_deploy.sh (no Odroid needed).
set -uo pipefail
cd "$(dirname "$0")/.." || exit 2
ROOT=${HP_ROOT:-/srv/nvme/docker-apps/homeassistant}; BACKUPS=${HP_BACKUPS:-/home/odroid/hp_deploy_backups}; WAIT_S=${WAIT_S:-180}
TOOL_FILES="tools/param_watch.sh tools/a18_watch.sh tools/param_write.py tools/shadow_read.py tools/hp_wait.sh tools/test_param_watch.sh"
UNIT=hp-watch.service; PEND=$BACKUPS/restart_pending; BASE=$BACKUPS/unavailable_before
R() { if [ -n "${HP_LOCAL:-}" ]; then bash -c "$1"; else ssh -o ConnectTimeout=20 odroid "$1"; fi; }
die() { echo "STOPPED: $*" >&2; exit 1; }

# live_ids: paths on stdin -> "<git blob id or -> <path>" of the live files
live_ids() { R "cd $ROOT && python3 -c '
import hashlib, sys
for p in sys.stdin.read().split(chr(10)):
    if not p: continue
    try: b = open(p, \"rb\").read()
    except FileNotFoundError: print(\"-\", p); continue
    print(hashlib.sha1(b\"blob %d\" % len(b) + bytes(1) + b).hexdigest(), p)
'"; }
# differing: paths on stdin -> "<live id or -> <path>" of those whose live content is not this tree's
differing() { local ids id p; ids=$(live_ids) || return 1
  while read -r id p; do [ -n "$p" ] || continue; [ "$id" = "$(git hash-object -- "$p")" ] || echo "$id $p"; done <<<"$ids"; }
# contained ID PATH: the live content is a version this branch has already seen, so replacing it loses nothing
LOST="run tools/sync_from_odroid.sh in the main clone and merge. If it is your own uncommitted deploy, commit that version or roll it back instead: a sync would overwrite your edits"
contained() { [ "$1" = - ] || [ -n "$(git log -1 --format=%h --find-object="$1" HEAD -- "$2")" ]; }
send() { tar --no-xattrs -cf - "$@" | R "mkdir -p -m 700 $STAGE && tar xf - -C $STAGE"; }
refuse_unsafe() { local p
  for p in "$@"; do
    case "$p" in *..*|*secrets.yaml*|config/.storage*|config/.cloud*|*.db|*.db-*) die "$p is never deployed";; config/*) ;; *) die "$p is not under config/";; esac
    [ -f "$p" ] || die "$p does not exist here"
    git check-ignore -q -- "$p" && die "$p is git-ignored (secret, runtime state or third-party)"
  done; return 0; }
needs_restart() { local p; for p in "$@"; do case "$p" in config/www/*|config/heatpump_dashboard.yaml) ;; *) return 0;; esac; done; return 1; }
# The heating rule and the tariff meters fire on the hour and at half past: a restart then would lose that run
quiet_minute() { local m; m=$(R "date +%M") || return 1; m=$((10#$m % 30)); [ $m -ge 2 ] && [ $m -le 26 ]; }

# The new files over a copy of the live config, checked by the same image, with no network and nothing of ours writable
config_check() { local out rc
  out=$(R "cd $ROOT && mkdir -p $STAGE/check && tar cf - --exclude='*secrets.yaml*' --exclude='*.bak*' --exclude=./.storage --exclude=./.cloud --exclude=./tts --exclude='*.db' --exclude='*.db-*' --exclude='*.log*' -C config . | tar xf - -C $STAGE/check \
    && cp -Rf $STAGE/config/. $STAGE/check/ && touch $STAGE/check/secrets.yaml \
    && docker run --rm --pull never --network none --entrypoint python -v $STAGE/check:/config -v $ROOT/config/secrets.yaml:/config/secrets.yaml:ro \$(docker inspect homeassistant --format '{{.Image}}') -m homeassistant --script check_config -c /config" 2>&1); rc=$?
  if [ $rc -ne 0 ] || [[ $out != *"Testing configuration"* ]] || grep -qiE 'failed config|invalid config|error|traceback' <<<"$out"; then echo "$out" | tail -n 25; return 1; fi; }

restart() { local since; quiet_minute || die "too close to the hour or half past (a rule runs then). The files are in place but not loaded: run \`hp_deploy.sh config\` again in a few minutes"
  # kept until a restart ends clean: a second try must not take the first one's broken automation for normal
  if R "[ -e $BASE ]"; then R "cat $BASE" >"$TMP/bad0" || die "cannot read $BASE; not restarted"
  else unavailable >"$TMP/bad0" || die "the recorder cannot be read; not restarted"; R "cat >$BASE" <"$TMP/bad0" || die "cannot write $BASE; not restarted"; fi
  since=$(R "date '+%F %T'"); echo "restarting Home Assistant"; R "docker restart homeassistant >/dev/null" || die "docker restart failed"
  R "L=$ROOT/config/home-assistant.log; for i in \$(seq 1 $WAIT_S); do awk -v s='$since' '(\$1 \" \" \$2) >= s && /attached to tuya MQ/ {f=1} END {exit !f}' \$L 2>/dev/null && exit 0; sleep 1; done; exit 1" \
    || { echo "no \"attached to tuya MQ\" within $WAIT_S s; the log ends:"; R "tail -n 15 $ROOT/config/home-assistant.log"; return 1; }
  echo "Home Assistant is up; warnings and errors since the restart:"; R "grep -E ' (WARNING|ERROR|CRITICAL) ' $ROOT/config/home-assistant.log | cut -c1-220 | tail -n 15"
  # an automation that does not validate is loaded as 'unavailable', which the config check does not report. The recorder writes every 30 s
  R "sleep ${SETTLE_S:-45}"; unavailable >"$TMP/bad1" || { echo "the recorder cannot be read: look at the automations yourself"; return 1; }
  comm -13 "$TMP/bad0" "$TMP/bad1" >"$TMP/bad"; [ -s "$TMP/bad" ] && { echo "automations that did not load:"; cat "$TMP/bad"; echo "(removed on purpose? delete $BASE on the Odroid and run this again)"; return 1; }
  R "rm -f $PEND $BASE"; }
# what an unfinished run left: "config STAMP" or "rollback STAMP"
pending() { R "cat $PEND 2>/dev/null || true"; }
# the automations whose newest recorded state is 'unavailable' (a removed one stays so for good: only a new one counts)
unavailable() { R "sqlite3 -cmd '.timeout 10000' 'file:$ROOT/config/home-assistant_v2.db?mode=ro' \"select m.entity_id from states s join states_meta m using(metadata_id) where s.state_id in (select max(state_id) from states group by metadata_id) and m.entity_id like 'automation.%' and s.state='unavailable' order by 1\""; }
# backup: paths on stdin -> a copy of the live ones in $BACKUPS/$STAMP, the ones that do not exist yet listed in new_files
backup() { R "cd $ROOT && mkdir -p $BACKUPS/$STAMP && while read -r p; do if [ -e \"\$p\" ]; then mkdir -p \"$BACKUPS/$STAMP/\$(dirname \"\$p\")\" && cp -p \"\$p\" \"$BACKUPS/$STAMP/\$p\" || exit 1; else echo \"\$p\" >>$BACKUPS/$STAMP/new_files || exit 1; fi; done"; }
tracked() { git ls-files config | while read -r p; do if [ -f "$p" ]; then echo "$p"; fi; done; }

cmd=${1:-status}; [ $# -gt 0 ] && shift
STAMP=$(date +%Y%m%d_%H%M%S); STAGE=${HP_STAGE:-/tmp/hp_deploy_${STAMP}_$$}; TMP=$(mktemp -d) || exit 2
trap 'rm -r "$TMP"' EXIT
case "$cmd" in
  status)
    tracked | differing >"$TMP/c" || die "the Odroid does not answer"; tr ' ' '\n' <<<"$TOOL_FILES" | differing >"$TMP/t" || die "the Odroid does not answer"
    cat "$TMP/c" "$TMP/t" | while read -r id p; do [ "$id" = - ] && echo "new      $p" || { contained "$id" "$p" && echo "differs  $p" || echo "LIVE HAS A CHANGE THIS BRANCH DOES NOT CONTAIN  $p"; }; done
    { git log --diff-filter=D --name-only --format= HEAD -- config; git ls-files -d config; } | sort -u | while read -r p; do if [ -n "$p" ] && [ ! -e "$p" ]; then echo "$p"; fi; done | live_ids | grep -v '^- ' | sed 's/^[^ ]* /removed from git, still live  /'
    P=$(pending); case "$P" in rollback*) echo "a rollback is unfinished: hp_deploy.sh $P";; config*) echo "a restart is pending: hp_deploy.sh config";; esac; echo "$(cat "$TMP/c" "$TMP/t" | grep -c .) files differ";;
  config)
    P=$(pending) || die "the Odroid does not answer"; [[ $P != rollback* ]] || die "a rollback is unfinished, a deploy now would undo it: bash tools/hp_deploy.sh $P"
    if [ $# -gt 0 ]; then refuse_unsafe "$@"; printf '%s\n' "$@" | differing >"$TMP/d" || die "the Odroid does not answer"
    else tracked | differing >"$TMP/d" || die "the Odroid does not answer"; fi
    [ -s "$TMP/d" ] || { [ -n "$P" ] || { echo "nothing to deploy: the live files are this tree's"; exit 0; }
      echo "the files are in place, their restart is still pending"; restart || die "Home Assistant did not come up clean: bash tools/hp_deploy.sh rollback ${P#config }"; echo "RESTARTED"; exit 0; }
    files=(); while read -r id p; do files+=("$p"); contained "$id" "$p" || die "the live $p holds a change this branch does not contain: $LOST"; done <"$TMP/d"
    refuse_unsafe "${files[@]}"; printf 'to deploy: %s\n' "${files[@]}"
    send "${files[@]}" || die "could not copy to the Odroid"
    config_check; ok=$?; R "docker run --rm --pull never --network none --entrypoint chown -v $STAGE:/s \$(docker inspect homeassistant --format '{{.Image}}') -R \$(id -u):\$(id -g) /s; rm -rf $STAGE/check"
    [ $ok = 0 ] || { R "rm -rf $STAGE"; die "the config check failed; nothing was changed"; }; echo "config check passed"
    if needs_restart "${files[@]}" && ! quiet_minute; then R "rm -rf $STAGE"; die "too close to the hour or half past (a rule runs then); nothing was changed, try again in a few minutes"; fi
    printf '%s\n' "${files[@]}" | backup || { R "rm -rf $STAGE"; die "the backup failed; nothing was changed"; }
    if needs_restart "${files[@]}"; then R "echo config $STAMP >$PEND" || die "cannot write $PEND; nothing was changed"; fi
    printf '%s\n' "${files[@]}" | R "cd $ROOT && while read -r p; do mkdir -p \"\$(dirname \"\$p\")\" && cp \"$STAGE/\$p\" \"\$p\" || exit 1; done; rm -rf $STAGE" || die "the copy failed half way: bash tools/hp_deploy.sh rollback $STAMP"
    printf '%s\n' "${files[@]}" | differing >"$TMP/after" && [ ! -s "$TMP/after" ] || die "the read-back differs: bash tools/hp_deploy.sh rollback $STAMP"
    echo "copied and read back; backup $STAMP"
    if R "[ -e $PEND ]"; then restart || die "Home Assistant did not come up clean: bash tools/hp_deploy.sh rollback $STAMP"; else echo "no restart needed (dashboard or www files only)"; fi
    echo "DEPLOYED ${#files[@]} files";;
  rollback)
    [[ ${1:-} =~ ^[0-9]{8}_[0-9]{6}$ ]] || die "rollback needs the STAMP that config printed"
    R "cd $BACKUPS/$1 2>/dev/null && { [ -d config ] || [ -e new_files ]; }" || die "no backup $1"
    quiet_minute || die "too close to the hour or half past (a rule runs then); nothing was changed, try again in a few minutes"
    R "cd $BACKUPS/$1 && [ ! -d config ] || find config -type f" >"$TMP/back" || die "cannot read the backup"
    backup <"$TMP/back" || die "could not keep a copy of the live files; nothing was changed"; echo "what is live now is kept as $STAMP"
    R "echo rollback $1 >$PEND && cd $BACKUPS/$1 && { [ ! -d config ] || cp -R config/. $ROOT/config/; }" || die "THE RESTORE FAILED: some files may be back, others not. Home Assistant was not restarted. Run this rollback again"
    n=$(R "cat $BACKUPS/$1/new_files 2>/dev/null"); [ -n "$n" ] && echo "these files were new and stay in place, unused by the restored config: $n"
    restart || die "Home Assistant did not come up clean after the rollback: read the log"; echo "ROLLED BACK to before $1";;
  tools)
    # shellcheck disable=SC2086
    for p in $TOOL_FILES; do echo "$p"; done | differing >"$TMP/d" || die "the Odroid does not answer"
    while read -r id p; do [ -z "$p" ] || contained "$id" "$p" || die "the live $p holds a change this branch does not contain: $LOST"; done <"$TMP/d"
    bash tools/test_param_watch.sh | tail -n 3; [ "${PIPESTATUS[0]}" = 0 ] || die "the watcher's tests fail; nothing was changed"
    # shellcheck disable=SC2086
    send $TOOL_FILES tools/$UNIT || die "could not copy to the Odroid"
    # rename within one file system: a running bash keeps reading the old file
    R "set -e; cd $ROOT; for p in $TOOL_FILES tools/$UNIT; do cp $STAGE/\$p \$p.new; chmod 755 \$p.new; mv \$p.new \$p; done; mkdir -p ~/.config/systemd/user; cp $STAGE/tools/$UNIT ~/.config/systemd/user/$UNIT; rm -rf $STAGE; systemctl --user daemon-reload; systemctl --user enable $UNIT 2>&1; cmp ~/.config/systemd/user/$UNIT $ROOT/tools/$UNIT; systemctl --user is-enabled $UNIT" || die "the copy failed"
    # shellcheck disable=SC2086
    for p in $TOOL_FILES; do echo "$p"; done | differing >"$TMP/after" && [ ! -s "$TMP/after" ] || die "the read-back differs"
    echo "DEPLOYED the tools";;
  *) sed -n 2,11p "$0"; exit 2;;
esac
