#!/usr/bin/env bash
# Tests of mutate.py on a throwaway repo with a three-line script and its test.
# Usage: bash tools/test_mutate.sh [path to mutate.py]   exit 0 = all passed. One case at a time.
SELF=$(cd "$(dirname "$0")" && pwd); SRC=${1:-$SELF/mutate.py}
ROOT=$(mktemp -d "${TMPDIR:-/tmp}/mutate_test.XXXXXX") || exit 1

new() {
  D=$ROOT/$1; mkdir -p "$D/repo/tools" "$D/tmp"; cd "$D/repo" || exit 1; git init -q .
  cp "$SRC" tools/mutate.py
  printf '#!/bin/bash\ndouble() { echo $(($1 * 2)); }\nunused=yes\n' >tools/calc.sh
  cat >tools/test.sh <<'EOF'
#!/bin/bash
. tools/calc.sh
[ "$(double 2)" = 4 ] || { echo "FAIL double is wrong"; echo "1 of 1 FAILED"; exit 1; }
[ -z "${RED:-}" ] || exit 1
EOF
  printf 'ignored/\n' >.gitignore; mkdir ignored; echo secret >ignored/s
  # the real ssh is never reachable from a case, whatever is broken in the tool: its own stub answers 255, this one 7
  mkdir "$D/bin"; printf '#!/bin/sh\nexit 7\n' >"$D/bin/ssh"; chmod +x "$D/bin/ssh"; PATH=$D/bin:$PATH
}
# mut NAME FILE OLD NEW [ENV-JSON] ...: writes the list
list() { python3 -I - "$D/m.json" "$@" <<'EOF'
import json, sys
a = sys.argv[2:]
out = []
while a:
    out.append({"name": a[0], "file": a[1], "old": a[2], "new": a[3], **({"env": json.loads(a[4])} if a[4] else {})})
    a = a[5:]
json.dump(out, open(sys.argv[1], "w"))
EOF
}
mu() { TMPDIR="$D/tmp" timeout -k 2 60 python3 -I tools/mutate.py "$D/m.json" "$@" >"$D/out" 2>&1; echo $? >"$D/rc"; }
test_cmd() { mu -- bash tools/test.sh; }
fail() { echo "$1" >>"$D/failed"; }
rc() { [ "$(cat "$D/rc")" = "$1" ] || fail "exit $(cat "$D/rc"), expected $1: $(tail -n 3 "$D/out" | tr '\n' ' ')"; }
has() { grep -qF -- "$1" "$D/out" || fail "missing: $1"; }
clean() { [ -z "$(ls -A "$D/tmp")" ] || fail "work directory left: $(ls "$D/tmp")"; }

c_caught() { list wrong tools/calc.sh '* 2' '* 3' ''; test_cmd; rc 0; has "caught      wrong  [exit 1: FAIL double is wrong]"; has "1 of 1 caught"; clean; grep -qF '* 2' tools/calc.sh || fail "the real file was changed"; }
c_the_error_is_shown() { list wrong tools/calc.sh '* 2' '* 3' ''; mu -- bash -c '. tools/calc.sh; [ "$(double 2)" = 4 ] || { echo "ERROR: test_rule"; echo "yaml.scanner.ScannerError: bad line"; echo "FAILED (errors=1)"; exit 1; }'; rc 0; has "[exit 1: ERROR: test_rule / yaml.scanner.ScannerError: bad line]"; }
c_nohup_survives_a_hangup() { list wrong tools/calc.sh '* 2' '* 3' ''
  (trap '' HUP; TMPDIR="$D/tmp" exec python3 -I tools/mutate.py "$D/m.json" -- bash -c ': >'"$D"'/up; sleep 2; . tools/calc.sh; [ "$(double 2)" = 4 ]' >"$D/out" 2>&1) & local p=$! k
  for k in $(seq 1 200); do [ -e "$D/up" ] && break; sleep 0.1; done; kill -HUP $p; wait $p; echo $? >"$D/rc"; rc 0; has "1 of 1 caught"; }
c_survived() { list idle tools/calc.sh 'unused=yes' 'unused=no' '' wrong tools/calc.sh '* 2' '* 3' ''; test_cmd; rc 1; has "SURVIVED    idle"; has "1 of 2 caught; 1 SURVIVED"; }
c_not_applied() { list absent tools/calc.sh '* 9' '* 3' '' twice tools/calc.sh 'e' 'E' '' same tools/calc.sh '* 2' '* 2' '' nofile tools/none.sh a b ''; test_cmd; rc 1; has "0 of 4 caught; 4 NOT APPLIED"; }
c_only_the_copy_is_changed() { list abs "$D/repo/tools/calc.sh" '* 2' '* 3' ''; test_cmd; rc 2; has "inside the repo"
  ln -s "$D/repo/tools/calc.sh" tools/link.sh; ln -s "$D/repo/tools" linked; git add -A; list link tools/link.sh '* 2' '* 3' '' dir linked/calc.sh '* 2' '* 3' ''; test_cmd; rc 1; has "2 NOT APPLIED"
  grep -qF '* 2' tools/calc.sh || fail "the real file was changed"; }
c_broken_is_not_caught() { list syntax tools/calc.sh 'double() {' 'double() ' ''; test_cmd; rc 1; has "BROKEN      syntax"
  printf 'x = 1\n' >tools/a.py; list py tools/a.py 'x = 1' 'x = (' ''; test_cmd; rc 1; has "BROKEN      py"; }
c_red_baseline() { list wrong tools/calc.sh '* 2' '* 3' ''; mu -- false; rc 2; has "on the unchanged copy"; clean; }
c_red_baseline_of_one_env() { list wrong tools/calc.sh '* 2' '* 3' '{"RED": "1"}'; test_cmd; rc 2; has "on the unchanged copy"; }
c_env_reaches_the_run() { list env tools/calc.sh 'unused=yes' 'unused=no' '{"CASE": "x"}'; mu -- bash -c '. tools/calc.sh; [ "$CASE" = x ] || exit 3; [ "$unused" = yes ]'; rc 0; }
c_only() { list alpha tools/calc.sh '* 2' '* 3' '' beta tools/calc.sh 'unused=yes' 'unused=no' ''; mu --only alp -- bash tools/test.sh; rc 0; has "1 of 1 caught"; }
c_ignored_files_stay_behind() { list wrong tools/calc.sh '* 2' '* 3' ''; mu -- bash -c '[ ! -e ignored/s ] && . tools/calc.sh && [ "$(double 2)" = 4 ]'; rc 0; }
c_timeout() { list slow tools/calc.sh 'unused=yes' 'unused=slow' ''; mu --timeout 15 -- bash -c '. tools/calc.sh; [ "$unused" = slow ] && sleep 45; true'; rc 1; has "TIMEOUT     slow"; }
c_leftovers_are_killed() { list leak tools/calc.sh 'unused=yes' 'unused=leak' ''
  mu -- bash -c '. tools/calc.sh; if [ "$unused" = leak ]; then sleep 41 >/dev/null 2>&1 & echo $! >'"$D"'/pid; sleep 1; exit 1; fi'; rc 0; has "left behind, killed"
  kill -0 "$(cat "$D/pid")" 2>/dev/null && { fail "the leftover still runs"; kill -KILL "$(cat "$D/pid")"; }; }
c_leftover_with_its_own_group() { list leak tools/calc.sh 'unused=yes' 'unused=leak' ''
  mu -- bash -c '. tools/calc.sh; if [ "$unused" = leak ]; then timeout 90 sleep 43 >/dev/null 2>&1 & echo $! >'"$D"'/pid; sleep 1; exit 1; fi'; rc 0; has "left behind, killed"
  kill -0 "$(cat "$D/pid")" 2>/dev/null && { fail "the leftover still runs"; kill -TERM "$(cat "$D/pid")"; }; }
c_no_other_host() { list wrong tools/calc.sh '* 2' '* 3' ''; mu -- bash -c 'ssh no-such-host.invalid true; [ $? = 255 ] || exit 0; . tools/calc.sh; [ "$(double 2)" = 4 ]'; rc 0; has "tried to reach another host"; }
c_tmpdir_is_removed() { list wrong tools/calc.sh '* 2' '* 3' ''; mu -- bash -c 'mktemp -d "$TMPDIR/left.XXXXXX" >/dev/null; . tools/calc.sh; [ "$(double 2)" = 4 ]'; rc 0; clean; }
c_bad_arguments() { list wrong tools/calc.sh '* 2' '* 3' ''; mu -j 5 -- true; rc 2; mu -j 0 -- true; rc 2; mu --timeout 0 -- true; rc 2; mu true; rc 2; mu --only nothing -- true; rc 2
  list out ../x a b ''; test_cmd; rc 2; echo '{}' >"$D/m.json"; test_cmd; rc 2; echo '[{"name": "x"}]' >"$D/m.json"; test_cmd; rc 2; }
c_terminated() { ended_by TERM; }
c_hangup() { ended_by HUP; }
ended_by() { list slow tools/calc.sh 'unused=yes' 'unused=slow' ''
  TMPDIR="$D/tmp" python3 -I tools/mutate.py "$D/m.json" -- bash -c '. tools/calc.sh; [ "$unused" = slow ] && { sleep 42 & echo $! >'"$D"'/pid; wait; }; true' >"$D/out" 2>&1 & local p=$! k
  for k in $(seq 1 200); do [ -s "$D/pid" ] && break; sleep 0.1; done; [ -s "$D/pid" ] || fail "the mutant never started"
  kill -$1 $p; wait $p; [ $? = 143 ] || fail "exit not 143"; sleep 0.3; clean
  kill -0 "$(cat "$D/pid")" 2>/dev/null && { fail "the run survived the stop"; kill -KILL "$(cat "$D/pid")"; }; }

CASES=${ONLY:-$(declare -F | awk '{print $3}' | grep '^c_')}
nf=0; n=0; for c in $CASES; do n=$((n + 1)); declare -F "$c" >/dev/null || { nf=$((nf + 1)); echo "FAIL $c: no such case"; continue; }; (new "$c"; $c) >/dev/null 2>&1; [ -e "$ROOT/$c/failed" ] && { nf=$((nf + 1)); echo "FAIL $c: $(tr '\n' ';' <"$ROOT/$c/failed")"; }; done
[ $nf = 0 ] && { echo "mutate: all $n passed"; rm -rf "$ROOT"; exit 0; }
echo "mutate: $nf of $n FAILED, kept in $ROOT"; exit 1
