#!/bin/bash
# scripts/protect-files.sh
# PreToolUse hook — blocks edits to applied migrations and env files.
# Stack-aware: migration check only applies to projects with Alembic migrations.
# Exit 2 = block the action. Exit 0 = allow.

INPUT=$(cat)
FILE_PATH=$(echo "$INPUT" | jq -r '.tool_input.file_path // empty')

if [ -z "$FILE_PATH" ]; then
  exit 0
fi

# Block edits to Alembic migrations that exist on main (already deployed to production).
# Only applies to projects with an alembic/versions/ directory, wherever it sits.
if echo "$FILE_PATH" | grep -q 'alembic/versions/'; then
  FILENAME=$(basename "$FILE_PATH")
  REL=$(cd "$(dirname "$FILE_PATH")" 2>/dev/null && git ls-files --full-name -- "$FILENAME" 2>/dev/null)
  if [ -n "$REL" ] && git -C "$(dirname "$FILE_PATH")" cat-file -e "main:$REL" 2>/dev/null; then
    echo "Blocked: Migration '$FILENAME' exists on main and is deployed to production. Create a new migration instead." >&2
    exit 2
  fi
fi

# Block edits to .env files (secrets) — applies to ALL projects
if echo "$FILE_PATH" | grep -qE '(^|/)\.env(\.|$)' || echo "$FILE_PATH" | grep -qE '(^|/)envs/'; then
  echo "Blocked: Environment files contain secrets. Do not edit directly." >&2
  exit 2
fi

# Block edits to service account JSON files — applies to ALL projects
if echo "$FILE_PATH" | grep -qE 'service[_-]account.*\.json$'; then
  echo "Blocked: Service account credentials should not be edited through Claude." >&2
  exit 2
fi

exit 0
