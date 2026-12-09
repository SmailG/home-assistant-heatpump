#!/usr/bin/env bash
# Snapshot every parameter group (DP 118-124, 126) from the pump's shadow into logs/shadow/shadow_<stamp>.json and diff it
# against the previous snapshot, index by index: the mechanical whole-set diff after a write made at the app or the display.
#   bash tools/shadow_snapshot.sh            # read, save, diff against the newest earlier snapshot
#   bash tools/shadow_snapshot.sh selftest   # the diff on fabricated files: one changed index reports exactly 1, equal files 0
# Read-only on the pump. Prints "no change" or one line per changed index; exit 0 either way, 2 on a failed read.
set -u
cd "$(dirname "$0")/.." || exit 2
DIR=logs/shadow; mkdir -p "$DIR"

diff_snapshots() {  # old new -> lines "DP <dp>[<i>] <old> -> <new>", then "changed: N"
  python3 -I - "$1" "$2" <<'PY'
import json, sys
a, b = (json.load(open(p)) for p in sys.argv[1:3])
n = 0
for dp in sorted(set(a) | set(b), key=int):
    x, y = a.get(dp), b.get(dp)
    if x is None or y is None:
        print(f"DP {dp} missing in one snapshot"); n += 1; continue
    if len(x) != len(y):
        print(f"DP {dp} length {len(x)} -> {len(y)}"); n += 1; continue
    for i, (u, v) in enumerate(zip(x, y)):
        if u != v:
            print(f"DP {dp}[{i}] {u} -> {v}"); n += 1
print("changed:", n)
PY
}

if [ "${1:-}" = selftest ]; then
  t=$(mktemp -d); f=0
  echo '{"118": [3, 0, 45, 1, 1], "119": [2, 80, 70]}' > "$t/a.json"
  echo '{"118": [4, 0, 45, 1, 1], "119": [2, 80, 70]}' > "$t/b.json"
  out=$(diff_snapshots "$t/a.json" "$t/b.json")
  [ "$out" = $'DP 118[0] 3 -> 4\nchanged: 1' ] || { echo "FAIL one index: $out"; f=1; }
  out=$(diff_snapshots "$t/a.json" "$t/a.json")
  [ "$out" = "changed: 0" ] || { echo "FAIL equal: $out"; f=1; }
  echo '{"118": [3, 0, 45, 1, 1]}' > "$t/c.json"
  out=$(diff_snapshots "$t/a.json" "$t/c.json")
  [ "$out" = $'DP 119 missing in one snapshot\nchanged: 1' ] || { echo "FAIL missing group: $out"; f=1; }
  rm -rf "$t"; [ $f = 0 ] && echo "shadow_snapshot selftest: all passed"; exit $f
fi

prev=$(ls -1 "$DIR"/shadow_*.json 2>/dev/null | tail -1)
new="$DIR/shadow_$(date +%Y%m%d_%H%M%S).json"
ssh odroid 'docker exec -i homeassistant python3 - --json' < tools/shadow_read.py > "$new" || { rm -f "$new"; echo "shadow read failed"; exit 2; }
python3 -I -c 'import json,sys; d=json.load(open(sys.argv[1])); assert len(d)==8, d.keys()' "$new" || { echo "snapshot incomplete, kept as $new.bad"; mv "$new" "$new.bad"; exit 2; }
echo "saved $new"
if [ -n "$prev" ]; then
  echo "against $prev:"; diff_snapshots "$prev" "$new"
else
  echo "first snapshot, nothing to diff"
fi
