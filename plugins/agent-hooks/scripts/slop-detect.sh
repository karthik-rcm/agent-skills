#!/bin/bash
# scripts/slop-detect.sh
# PostToolUse (Edit|Write) hook — deterministic design-slop warning.
#
# WARN-ONLY. With findings it prints them to stderr and exits 2: Claude Code
# shows a PostToolUse hook's stderr to Claude only on exit 2 ("Claude never sees
# stderr from a hook that exits 0", code.claude.com/docs/en/hooks.md). A
# PostToolUse hook cannot block; the edit already happened. No findings: exit 0. The Claude Code hook matcher is tool-scoped (Edit|Write), not path-scoped
# — so the UI-file allowlist is enforced in-script here and in detector.py, not
# by the matcher.
#
# Stack-aware: no-op in a repo with no frontend surface. Degrades to a clean
# skip if jq or python3 is missing, or the detector errors — a detector problem
# never blocks or corrupts an operator's edit. The Python owns detection; this
# wrapper owns the timeout/skip-on-error safety.

INPUT=$(cat)

command -v jq >/dev/null 2>&1 || exit 0
command -v python3 >/dev/null 2>&1 || exit 0

FILE_PATH=$(echo "$INPUT" | jq -r '.tool_input.file_path // empty')
[ -z "$FILE_PATH" ] && exit 0
[ -f "$FILE_PATH" ] || exit 0

# UI-source allowlist (kept in sync with detector.py UI_EXTS).
case "$FILE_PATH" in
  *.css|*.scss|*.sass|*.less|*.html|*.htm|*.jsx|*.tsx|*.vue|*.svelte|*.astro) ;;
  *) exit 0 ;;
esac

# Stack-awareness: only fire where a frontend surface plausibly exists.
ROOT="${CLAUDE_PROJECT_DIR:-$(pwd)}"
if [ ! -e "$ROOT/package.json" ] && [ ! -d "$ROOT/frontend" ] && \
   [ ! -d "$ROOT/client" ] && [ ! -d "$ROOT/src" ]; then
  exit 0
fi

# Resolve this script's real path (portable — no BSD `readlink -f`), then locate
# the sibling Python module. Works through a symlink too.
SELF=$(python3 -c 'import os,sys; print(os.path.realpath(sys.argv[1]))' "$0" 2>/dev/null)
[ -n "$SELF" ] || exit 0
DETECTOR="$(dirname "$SELF")/slop-detect/detector.py"
[ -f "$DETECTOR" ] || exit 0

# Hard timeout wrapper — prefer coreutils `timeout`/`gtimeout`; else a watchdog.
run_detector() {
  if command -v timeout >/dev/null 2>&1; then
    timeout 5 python3 "$DETECTOR" "$FILE_PATH"
  elif command -v gtimeout >/dev/null 2>&1; then
    gtimeout 5 python3 "$DETECTOR" "$FILE_PATH"
  else
    python3 "$DETECTOR" "$FILE_PATH" &
    local pid=$!
    ( sleep 5; kill -9 "$pid" 2>/dev/null ) >/dev/null 2>&1 &
    local watcher=$!
    wait "$pid" 2>/dev/null
    kill "$watcher" 2>/dev/null
  fi
}

# Findings go to stderr with exit 2 so Claude reads them; the detector itself always
# exits 0, and a skip or a detector error stays a silent exit 0.
FINDINGS=$(run_detector 2>/dev/null)
if printf '%s' "$FINDINGS" | grep -q '^⚠ design-slop'; then
  printf '%s\n' "$FINDINGS" >&2
  exit 2
fi
exit 0
