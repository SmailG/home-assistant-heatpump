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
TOOL_FILES="tools/param_watch.sh tools/a18_watch.sh tools/param_write.py tools/shadow_read.py tools/hp_wait.sh tools/test_param_watch.sh tools/hp-watch.service"
UNIT=hp-watch.service; PEND=$BACKUPS/restart_pending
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
# without COPYFILE_DISABLE macOS adds a ._ twin for every file that has attributes
send() { COPYFILE_DISABLE=1 tar --no-xattrs -cf - "$@" | R "mkdir -p -m 700 $STAGE && tar xf - -C $STAGE"; }
refuse_unsafe() { local p
  for p in "$@"; do
    case "$p" in *..*|*secrets.yaml*|config/.storage*|config/.cloud*|*.db|*.db-*) die "$p is never deployed";; config/*) ;; *) die "$p is not under config/";; esac
    [ -f "$p" ] || die "$p does not exist here"
    git check-ignore -q -- "$p" && die "$p is git-ignored (secret, runtime state or third-party)"
  done; return 0; }
needs_restart() { local p; for p in "$@"; do case "$p" in config/www/*|config/heatpump_dashboard.yaml) ;; *) return 0;; esac; done; return 1; }
# The heating curve and the tariff meters fire on the hour and at half past: a restart then would lose that run
quiet_minute() { local m; m=$(R "date +%M") || return 1; m=$((10#$m % 30)); [ $m -ge 2 ] && [ $m -le 26 ]; }

# The new files over a copy of the live config, checked by the same image, with no network and nothing of ours writable. The check prints the section that
# fails with its secrets resolved, so every value of secrets.yaml is blanked before the output leaves the container
REDACT='import sys, yaml; s = sys.stdin.read(); v = [str(x) for x in (yaml.load(open(\"/config/secrets.yaml\"), yaml.BaseLoader) or {}).values()]; [s := s.replace(x, \"***\") for x in sorted(v, key=len, reverse=True) if len(x) > 3]; print(s)'
config_check() { local out rc
  out=$(R "cd $ROOT && mkdir -p $STAGE/check && tar cf - --exclude='*secrets.yaml*' --exclude='*.bak*' --exclude=./.storage --exclude=./.cloud --exclude=./tts --exclude='*.db' --exclude='*.db-*' --exclude='*.log*' -C config . | tar xf - -C $STAGE/check \
    && cp -Rf $STAGE/config/. $STAGE/check/ && touch $STAGE/check/secrets.yaml \
    && docker run --rm --pull never --network none --entrypoint sh -v $STAGE/check:/config -v $ROOT/config/secrets.yaml:/config/secrets.yaml:ro \$(docker inspect homeassistant --format '{{.Image}}') -c 'set -o pipefail; python -m homeassistant --script check_config -c /config 2>&1 | python3 -c \"$REDACT\" 2>/dev/null'" 2>&1); rc=$?
  if [ $rc -ne 0 ] || [[ $out != *"Testing configuration"* ]] || grep -qiE 'failed config|invalid config|error|traceback' <<<"$out"; then echo "${out:-the check printed nothing (or secrets.yaml cannot be read)}" | tail -n 25; return 1; fi; }

# restart AGAIN: AGAIN is the command that finishes the job when this one cannot. 1 = it did not come up or cannot be judged, 2 = it is up with broken automations
restart() { local since t0; quiet_minute || die "too close to the hour or half past (a rule runs then). The files are in place but not loaded: run \`hp_deploy.sh $1\` again in a few minutes"
  broken 0 >/dev/null || die "the recorder cannot be read; not restarted"
  since=$(R "date '+%F %T %s'"); t0=${since##* }; since=${since% *}; [[ $t0 =~ ^[0-9]+$ ]] || die "the Odroid's clock cannot be read; not restarted"; echo "restarting Home Assistant"; R "docker restart homeassistant >/dev/null" || die "docker restart failed"
  R "L=$ROOT/config/home-assistant.log; for i in \$(seq 1 $WAIT_S); do awk -v s='$since' '(\$1 \" \" \$2) >= s && /attached to tuya MQ/ {f=1} END {exit !f}' \$L 2>/dev/null && exit 0; sleep 1; done; exit 1" \
    || { echo "no \"attached to tuya MQ\" within $WAIT_S s; the log ends:"; R "tail -n 15 $ROOT/config/home-assistant.log"; return 1; }
  echo "Home Assistant is up; warnings and errors since the restart:"; R "grep -E ' (WARNING|ERROR|CRITICAL) ' $ROOT/config/home-assistant.log | cut -c1-220 | tail -n 15"
  # an automation that does not validate is loaded as 'unavailable', which the config check does not report. The recorder writes every 30 s
  R "sleep ${SETTLE_S:-45}"; broken "$t0" >"$TMP/bad" || { echo "the recorder cannot be read: look at the automations yourself"; return 1; }
  [ -s "$TMP/bad" ] && { echo "automations that did not load:"; cat "$TMP/bad"; return 2; }
  R "rm -f $PEND"; }
# what an unfinished run left: "config STAMP" or "rollback STAMP"
pending() { R "cat $PEND 2>/dev/null || true"; }
# broken EPOCH: automations that did not load since then: 'unavailable' without an id. One that was removed from the files is 'unavailable' too, for good, but
# its restored record keeps the id (measured 12-26 in a throwaway container with both kinds, and on the four removed ones here)
broken() { R "sqlite3 -cmd '.timeout 10000' 'file:$ROOT/config/home-assistant_v2.db?mode=ro' \"select m.entity_id from states s join states_meta m using(metadata_id) left join state_attributes a using(attributes_id) where s.state_id in (select max(state_id) from states where last_updated_ts >= $1 group by metadata_id) and m.entity_id like 'automation.%' and s.state='unavailable' and coalesce(a.shared_attrs, '') not like '%' || char(34) || 'id' || char(34) || ':%' order by 1\""; }
# backup: paths on stdin -> a copy of the live ones in $BACKUPS/$STAMP, the ones that do not exist yet listed in new_files. What the
# folder already holds is older and stays (a second deploy before the pending restart adds to the first one's backup)
backup() { R "cd $ROOT && mkdir -p $BACKUPS/$STAMP && while read -r p; do if [ -e \"$BACKUPS/$STAMP/\$p\" ] || grep -qxF -- \"\$p\" $BACKUPS/$STAMP/new_files 2>/dev/null; then :; elif [ -e \"\$p\" ]; then mkdir -p \"$BACKUPS/$STAMP/\$(dirname \"\$p\")\" && cp -p \"\$p\" \"$BACKUPS/$STAMP/\$p\" || exit 1; else echo \"\$p\" >>$BACKUPS/$STAMP/new_files || exit 1; fi; done"; }
tracked() { git ls-files config | while read -r p; do if [ -f "$p" ]; then echo "$p"; fi; done; }
untracked() { git ls-files -o --exclude-standard config; }

cmd=${1:-status}; [ $# -gt 0 ] && shift
STAMP=$(date +%Y%m%d_%H%M%S); STAGE=${HP_STAGE:-/tmp/hp_deploy_${STAMP}_$$}; TMP=$(mktemp -d) || exit 2
trap 'rm -r "$TMP"' EXIT
case "$cmd" in
  status)
    tracked | differing >"$TMP/c" || die "the Odroid does not answer"; tr ' ' '\n' <<<"$TOOL_FILES" | differing >"$TMP/t" || die "the Odroid does not answer"
    cat "$TMP/c" "$TMP/t" | while read -r id p; do [ "$id" = - ] && echo "new      $p" || { contained "$id" "$p" && echo "differs  $p" || echo "LIVE HAS A CHANGE THIS BRANCH DOES NOT CONTAIN  $p"; }; done
    { git log --diff-filter=D --name-only --format= HEAD -- config; git ls-files -d config; } | sort -u | while read -r p; do if [ -n "$p" ] && [ ! -e "$p" ]; then echo "$p"; fi; done | live_ids >"$TMP/r" || die "the Odroid does not answer"
    grep -v '^- ' "$TMP/r" | sed 's/^[^ ]* /removed from git, still live  /'
    untracked | sed 's/^/NOT TRACKED, git add it or the next sync deletes it  /'
    P=$(pending) || die "the Odroid does not answer"; case "$P" in rollback*) echo "a rollback is unfinished: hp_deploy.sh $P";; config*) echo "a restart is pending: hp_deploy.sh config";; esac; echo "$(cat "$TMP/c" "$TMP/t" | grep -c .) files differ";;
  config)
    P=$(pending) || die "the Odroid does not answer"; [[ $P != rollback* ]] || die "a rollback is unfinished, a deploy now would undo it: bash tools/hp_deploy.sh $P"
    if [ $# -gt 0 ]; then refuse_unsafe "$@"; printf '%s\n' "$@" | differing >"$TMP/d" || die "the Odroid does not answer"
    else U=$(untracked); [ -z "$U" ] || die "not tracked by git: $(tr '\n' ' ' <<<"$U"): git add it, or name the files to deploy"; tracked | differing >"$TMP/d" || die "the Odroid does not answer"; fi
    [ -s "$TMP/d" ] || { [ -n "$P" ] || { echo "nothing to deploy: the live files are this tree's"; exit 0; }
      echo "the files are in place, their restart is still pending"; restart config || die "Home Assistant did not come up clean: bash tools/hp_deploy.sh rollback ${P#config }"; echo "RESTARTED"; exit 0; }
    [ -z "$P" ] || STAMP=${P#config }  # a rollback must undo the unfinished deploy too
    files=(); while read -r id p; do files+=("$p"); contained "$id" "$p" || die "the live $p holds a change this branch does not contain: $LOST"; done <"$TMP/d"
    refuse_unsafe "${files[@]}"; printf 'to deploy: %s\n' "${files[@]}"
    send "${files[@]}" || die "could not copy to the Odroid"
    config_check; ok=$?; R "docker run --rm --pull never --network none --entrypoint chown -v $STAGE:/s \$(docker inspect homeassistant --format '{{.Image}}') -R \$(id -u):\$(id -g) /s; rm -rf $STAGE/check"
    [ $ok = 0 ] || { R "rm -rf $STAGE"; die "the config check failed; nothing was changed"; }; echo "config check passed"
    if { needs_restart "${files[@]}" || [ -n "$P" ]; } && ! quiet_minute; then R "rm -rf $STAGE"; die "too close to the hour or half past (a rule runs then); nothing was changed, try again in a few minutes"; fi
    printf '%s\n' "${files[@]}" | backup || { R "rm -rf $STAGE"; die "the backup failed; nothing was changed"; }
    if needs_restart "${files[@]}"; then R "echo config $STAMP >$PEND" || die "cannot write $PEND; nothing was changed"; fi
    printf '%s\n' "${files[@]}" | R "cd $ROOT && while read -r p; do mkdir -p \"\$(dirname \"\$p\")\" && cp \"$STAGE/\$p\" \"\$p\" || exit 1; done; rm -rf $STAGE" || die "the copy failed half way: bash tools/hp_deploy.sh rollback $STAMP"
    printf '%s\n' "${files[@]}" | differing >"$TMP/after" && [ ! -s "$TMP/after" ] || die "the read-back differs: bash tools/hp_deploy.sh rollback $STAMP"
    echo "copied and read back; backup $STAMP"
    if needs_restart "${files[@]}" || [ -n "$P" ]; then restart config || die "Home Assistant did not come up clean: bash tools/hp_deploy.sh rollback $STAMP"; else echo "no restart needed (dashboard or www files only)"; fi
    echo "DEPLOYED ${#files[@]} files";;
  rollback)
    [[ ${1:-} =~ ^[0-9]{8}_[0-9]{6}$ ]] || die "rollback needs the STAMP that config printed"
    R "cd $BACKUPS/$1 2>/dev/null && { [ -d config ] || [ -e new_files ]; }" || die "no backup $1"
    quiet_minute || die "too close to the hour or half past (a rule runs then); nothing was changed, try again in a few minutes"
    R "cd $BACKUPS/$1 && [ ! -d config ] || find config -type f" >"$TMP/back" || die "cannot read the backup"
    backup <"$TMP/back" || die "could not keep a copy of the live files; nothing was changed"; echo "what is live now is kept as $STAMP"
    R "echo rollback $1 >$PEND && cd $BACKUPS/$1 && { [ ! -d config ] || cp -R config/. $ROOT/config/; }" || die "THE RESTORE FAILED: some files may be back, others not. Home Assistant was not restarted. Run this rollback again"
    n=$(R "cat $BACKUPS/$1/new_files 2>/dev/null"); [ -n "$n" ] && echo "these files were new and stay in place, unused by the restored config: $n"
    restart "rollback $1"; rc=$?
    # the files are back, so the rollback is done: a marker left here would refuse the deploy that repairs an automation that was broken before
    [ $rc = 2 ] && { R "rm -f $PEND"; die "rolled back to before $1 and Home Assistant is up, but these automations did not load then either: deploy a repair"; }
    [ $rc = 0 ] || die "Home Assistant did not come up clean after the rollback: read the log"; echo "ROLLED BACK to before $1";;
  tools)
    # shellcheck disable=SC2086
    for p in $TOOL_FILES; do echo "$p"; done | differing >"$TMP/d" || die "the Odroid does not answer"
    while read -r id p; do [ -z "$p" ] || contained "$id" "$p" || die "the live $p holds a change this branch does not contain: $LOST"; done <"$TMP/d"
    bash tools/test_param_watch.sh | tail -n 3; [ "${PIPESTATUS[0]}" = 0 ] || die "the watcher's tests fail; nothing was changed"
    # shellcheck disable=SC2086
    send $TOOL_FILES || die "could not copy to the Odroid"
    # rename within one file system: a running bash keeps reading the old file
    R "set -e; cd $ROOT; for p in $TOOL_FILES; do cp $STAGE/\$p \$p.new; chmod 755 \$p.new; mv \$p.new \$p; done; mkdir -p ~/.config/systemd/user; install -m 644 $STAGE/tools/$UNIT ~/.config/systemd/user/$UNIT; rm -rf $STAGE; systemctl --user daemon-reload; systemctl --user enable $UNIT 2>&1; systemctl --user is-enabled $UNIT" || die "the copy failed"
    # shellcheck disable=SC2086
    for p in $TOOL_FILES; do echo "$p"; done | differing >"$TMP/after" && [ ! -s "$TMP/after" ] || die "the read-back differs"
    R "systemctl --user is-active --quiet $UNIT" && echo "a watch is running: it keeps the old script until the next boot or \`systemctl --user restart $UNIT\`"
    echo "DEPLOYED the tools";;
  *) sed -n 2,11p "$0"; exit 2;;
esac
