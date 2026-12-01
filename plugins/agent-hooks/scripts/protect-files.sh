#!/bin/bash
# scripts/protect-files.sh
# PreToolUse hook — blocks edits to applied migrations and env files, and shell
# commands that write to env or service account files (an agent can skip the
# Edit tool and run `echo X >> .env` instead).
# Stack-aware: migration check only applies to projects with Alembic migrations.
# Exit 2 = block the action. Exit 0 = allow.

INPUT=$(cat)
FILE_PATH=$(echo "$INPUT" | jq -r '.tool_input.file_path // empty')
COMMAND=$(echo "$INPUT" | jq -r '.tool_input.command // empty')

# Shell commands (Bash tool): block a write aimed at a secrets file (.env, .env.*,
# *service_account*.json). A write is a redirect (> or >>) whose target is that
# file, or tee, cp, mv, truncate, rm, ln or sed -i in a command that names one.
# Reads such as `cat .env` or `ls .env 2>&1` pass. Migrations are not checked here.
if [ -n "$COMMAND" ]; then
  Q="\"'"
  NAME="(\\.env(\\.[[:alnum:]_.-]+)?|[^[:space:]${Q};|&]*service[_-]account[^[:space:]${Q};|&]*\\.json)"
  END="(\$|[[:space:]${Q};|&)])"
  REDIRECT=">>?[[:space:]]*[${Q}]?([^[:space:]${Q};|&]*/)?${NAME}${END}"
  MENTION="(^|[[:space:]${Q}/=])${NAME}${END}"
  VERB="(^|[^[:alnum:]_])(tee|cp|mv|truncate|rm|ln)[[:space:]]|(^|[^[:alnum:]_])sed[[:space:]][^|;&]*-i"
  if echo "$COMMAND" | grep -qE "$REDIRECT" || \
     { echo "$COMMAND" | grep -qE "$VERB" && echo "$COMMAND" | grep -qE "$MENTION"; }; then
    echo "Blocked: this shell command writes to an environment or service account file, which holds secrets. Do not edit it." >&2
    exit 2
  fi
  exit 0
fi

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
