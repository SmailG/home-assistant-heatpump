#!/usr/bin/env bash
# The copies other agents read say what the originals say: AGENTS.md against CLAUDE.md, .agents/skills/hp-* against .claude/skills/hp-*.
cd "${ROOT:-$(dirname "$0")/..}" || exit 2
bad=0; n=0
[ -s CLAUDE.md ] || { echo "CLAUDE.md missing"; exit 2; }
sed -e 's/^# CLAUDE.md/# AGENTS.md/' -e 's/to Claude Code (claude.ai\/code)/to Codex (claude.ai\/code)/' CLAUDE.md | cmp -s - AGENTS.md || { echo "AGENTS.md is not CLAUDE.md through its sed (CLAUDE.md, Start here)"; bad=1; }
for d in .claude/skills/hp-*/; do [ -d "$d" ] || continue; n=$((n + 1)); diff -r "$d" ".agents/skills/$(basename "$d")" || bad=1; done
[ $n -ge 3 ] || { echo "only $n hp-* skills found"; bad=1; }
[ $bad = 0 ] && echo "mirrors: all equal ($n skills)"; exit $bad
