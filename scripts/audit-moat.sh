#!/usr/bin/env bash
# Moat-exposure audit — fails if any banned token appears in voice_input.py
# or other product surface. Specifically targets: Antigravity workspace
# paths, pipecat-caller coupling, AI-meeting-assistant moat features (ghost
# mode, candidate context, screenshot helper, intent classifier),
# CLIProxy/VPS endpoints, secrets, broader commercial-project tokens
# (polymarket, barrage, easyapply, rehab-ai, openclaw, clawdbot, natively),
# plus MCP gates inherited from Phase 01.
#
# NOTE: deepgram and deepgram-sdk are ALLOWED — voice-input-windows is
# explicitly a Deepgram-backed dictation tool. This is the load-bearing
# difference vs Phase 02's audit-moat.sh, where deepgram was banned because
# node-system-audio was scoped as a generic audio primitive with no STT.
set -euo pipefail
cd "$(dirname "$0")/.."

PATTERNS=(
  # Antigravity workspace + pipecat-caller coupling (Phase 03 specific)
  "antigravity|pipecat-caller|\\.gemini.antigravity"
  "C:.\\\\Users.\\\\Guesttttt"
  # Natively / Barrage / Cheapr / Polymarket / Insider-Signal / Rehab-AI / OpenClaw
  "natively|natively-audio"
  "candidate_context|CandidateContext|loadCandidateContext"
  "ghost.?mode|undetectable|content.?protection"
  "ScreenshotHelper|LLMHelper|IntentClassifier|WhatToAnswerLLM"
  "barrage|easyapply|webstruct|cheapr|polymarket|insider.signal|rehab.?ai|openclaw|clawdbot"
  # CLIProxy / VPS endpoints
  "cliproxy|162\\.55\\.51\\.150|localhost:831[78]|localhost:3210"
  # Secrets
  "sk-[A-Za-z0-9]{20,}|ANTHROPIC_API_KEY=|OPENAI_API_KEY=|GOOGLE_API_KEY="
  # Hard-coded Deepgram key (the API key value, not the env var name — env var name is allowed)
  "DEEPGRAM_API_KEY *= *['\"][A-Za-z0-9]{20,}"
  # MCP wrappers
  "mcp\\.server|model[._ ]context[._ ]protocol|@mcp\\.tool|FastMCP"
  # ATS / employer naming should not appear here (inherited from Phase 01)
  "pracuj|linkedin|indeed|lever\\.co|greenhouse\\.io|workday"
  # Polish-language strings (moat / personalization leak)
  "[ąćęłńóśźż]"
)

TARGETS=()
[ -f "voice_input.py" ] && TARGETS+=("voice_input.py")
[ -d "tests" ] && TARGETS+=("tests/")
[ -d "examples" ] && TARGETS+=("examples/")
[ -f "README.md" ] && TARGETS+=("README.md")
[ -f "CHANGELOG.md" ] && TARGETS+=("CHANGELOG.md")
[ -f "CONTRIBUTING.md" ] && TARGETS+=("CONTRIBUTING.md")

if [ "${#TARGETS[@]}" -eq 0 ]; then
  echo "audit-moat: nothing to scan yet."
  exit 0
fi

FOUND=0
for p in "${PATTERNS[@]}"; do
  if grep -rIniE -- "$p" "${TARGETS[@]}" 2>/dev/null; then
    echo "VIOLATION: pattern '$p' matched in ${TARGETS[*]}"
    FOUND=1
  fi
done
[ "$FOUND" -ne 0 ] && { echo "Moat audit FAILED."; exit 1; }
echo "Moat audit passed."
