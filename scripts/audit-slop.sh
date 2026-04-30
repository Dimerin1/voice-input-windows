#!/usr/bin/env bash
# Canonical AI-slop scan. Single source of truth for banned-phrase + emoji
# checks across the project. Aligned with ~/.claude/skills/b2b-client-mode/
# references/ai-slop-patterns.md.
#
# Plans 03-01, 03-02, 03-03 invoke this — DO NOT inline equivalent greps elsewhere.
#
# Exits 0 on clean. Exits 1 on first violation.
set -euo pipefail
cd "$(dirname "$0")/.."

TARGETS=()
for dir in tests examples; do
  [ -d "$dir" ] && TARGETS+=("$dir")
done
for f in voice_input.py README.md CHANGELOG.md CONTRIBUTING.md; do
  [ -f "$f" ] && TARGETS+=("$f")
done

if [ "${#TARGETS[@]}" -eq 0 ]; then
  echo "audit-slop: nothing to scan yet."
  exit 0
fi

PATTERNS=(
  "comprehensive|robust|enterprise-grade|seamlessly|leverages|leveraging"
  "delve into|cutting-edge|state-of-the-art|revolutionize"
  "in today's fast-paced|game-changer|harness the power"
  "empowers? you|battle-tested|streamline"
  "unleash|unlock(s|ing)? the power|world-class"
)
OPENERS='introducing|the future of|the fastest|the best|the only'
EM_DASH_LINE='^—\s*$'

FOUND=0
for p in "${PATTERNS[@]}"; do
  if grep -rIniE -- "$p" "${TARGETS[@]}" 2>/dev/null; then
    echo "audit-slop VIOLATION: '$p'"
    FOUND=1
  fi
done
if grep -rIniE -- "$OPENERS" "${TARGETS[@]}" 2>/dev/null; then
  echo "audit-slop VIOLATION: marketing opener"
  FOUND=1
fi
if grep -rInE -- "$EM_DASH_LINE" "${TARGETS[@]}" 2>/dev/null; then
  echo "audit-slop VIOLATION: em-dash separator"
  FOUND=1
fi
if grep -rIlnP '[\x{1F300}-\x{1F9FF}]' "${TARGETS[@]}" 2>/dev/null; then
  echo "audit-slop VIOLATION: emoji in source"
  FOUND=1
fi

[ "$FOUND" -ne 0 ] && { echo "audit-slop FAILED."; exit 1; }
echo "audit-slop passed."
