#!/usr/bin/env bash
# Every check the tools carry, side by side, one line each and a count.  bash tools/test_all.sh [offline]    exit 0 = all passed
# offline leaves out the ones that read the recorder on the Odroid. A check passes only when it exits 0 AND prints its own pass line, so a tool
# that stops early, or skips cases for want of CoolProp, is a failure.
cd "$(dirname "$0")/.." || exit 2
OUT=$(mktemp -d) || exit 2; T() { timeout -k 5 "${TEST_TIMEOUT:-300}" "$@"; }; PY=.venv/bin/python
[ -x $PY ] || PY=$(git rev-parse --path-format=absolute --git-common-dir)/../.venv/bin/python  # a worktree uses the main clone's .venv
# name | pass line | command
CHECKS=${CHECKS:-$(cat <<'LIST'
analysis|selftest: all passed|T $PY -I tools/hp_analyse.py selftest
field comparison|selftest: all passed|T python3 -I tools/hpm_compare.py selftest
sniffer trace|selftest: all passed|T python3 -I tools/sniffer_trace.py --selftest
sniffer decoder|frame_gate selftest: all passed|c++ -std=c++17 -Idocs tools/sniffer_decode_test.cpp -o $OUT/decode && T $OUT/decode
copies for other agents|mirrors: all equal|T bash tools/test_mirrors.sh
heating rule|OK|T uv run -q --with jinja2 --with pyyaml python tools/test_heating_rule.py
Tuya client|OK|T uv run -q --with aiohttp python tools/test_tuya_api.py
parameter write|OK|T python3 -I tools/test_param_write.py
shadow snapshot|selftest: all passed|T bash tools/shadow_snapshot.sh selftest
watcher bounds|selftest: all passed|T bash tools/param_watch.sh parameter_group_6 5 175 selftest
watcher end to end|end to end: all|T bash tools/test_param_watch.sh
deploy|hp_deploy: all|T bash tools/test_hp_deploy.sh
health check|hp_health: all|T bash tools/test_hp_health.sh
history replay|hp_replay: all|T bash tools/test_hp_replay.sh
mutant runner|mutate: all|T bash tools/test_mutate.sh
waiter (Odroid)|hp_wait test: all passed|T bash tools/hp_wait.sh test
analysis on known cases (Odroid)|live-controls: all passed|T $PY -I tools/hp_analyse.py live-controls
LIST
)}
[ "${1:-}" = offline ] && CHECKS=$(grep -v '(Odroid)' <<<"$CHECKS")
i=0; while IFS='|' read -r name want cmd; do i=$((i + 1)); (eval "$cmd" >"$OUT/$i" 2>&1 </dev/null; echo $? >"$OUT/$i.rc") & done <<<"$CHECKS"; wait
i=0; bad=0; while IFS='|' read -r name want cmd; do i=$((i + 1))
  if [ "$(cat "$OUT/$i.rc")" = 0 ] && grep -qF -- "$want" "$OUT/$i" && ! grep -q SKIPPED "$OUT/$i"; then echo "passed  $name"
  else bad=$((bad + 1)); echo "FAILED  $name (exit $(cat "$OUT/$i.rc"))"; tail -n 6 "$OUT/$i" | sed 's/^/        /'; fi; done <<<"$CHECKS"
echo "$((i - bad)) of $i passed"; rm -r "$OUT"; [ $bad = 0 ]
