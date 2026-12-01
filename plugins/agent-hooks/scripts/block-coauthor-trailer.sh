#!/usr/bin/env bash
# scripts/block-coauthor-trailer.sh
# PreToolUse hook - refuses a git commit whose message credits Claude or Anthropic as a co-author.
#
# WHY THIS EXISTS
#
# `attribution.commit: ""` (and the older `includeCoAuthoredBy: false`) stop the
# trailer Claude Code appends on its own. They cannot stop a trailer the model
# types into the message body itself, for example copied from a skill template.
# Commits carry the operator's identity only.
#
# Checks the whole command string (-m, heredoc) and any message file passed with
# -F <file>, -F<file>, --file <file> or --file=<file>. Allows global options
# before `commit`, including ones that take a value (-C <dir>, -c <k=v>).
#
# Exit 2 = refuse the command and tell Claude why. Exit 0 = allow.
set -uo pipefail

# jq is the only hard dependency. Absence is a skip, said out loud.
if ! command -v jq >/dev/null 2>&1; then
  echo "block-coauthor-trailer: jq not found, co-author check skipped" >&2
  exit 0
fi

command="$(jq -r '.tool_input.command // empty' 2>/dev/null)"
[ -z "$command" ] && exit 0

# Only commit-creating git invocations.
grep -qE '(^|[;&|[:space:]])git[[:space:]]+((-C|-c)[[:space:]]+[^[:space:]]+[[:space:]]+|-[^[:space:]]+[[:space:]]+)*commit([[:space:]]|$)' <<<"$command" || exit 0

pattern='co-authored-by:[^[:cntrl:]]*(claude|anthropic)|generated with \[?claude'

hit=""
grep -qiE "$pattern" <<<"$command" && hit="the commit message"

# Message files: -F <file>, -F<file>, --file <file>, --file=<file>.
while read -r f; do
  [ -z "$f" ] && continue
  f="${f/#\~/$HOME}"
  if [ -f "$f" ] && grep -qiE "$pattern" "$f"; then hit="the message file $f"; fi
done < <(grep -oE '(-F[[:space:]]*|--file[=[:space:]]+)[^[:space:];&|]+' <<<"$command" | sed -E 's/^(-F[[:space:]]*|--file[=[:space:]]+)//; s/^["'\'']//; s/["'\'']$//')

if [ -n "$hit" ]; then
  cat >&2 <<MSG
BLOCKED: $hit credits Claude as a co-author.

Commits carry the operator's identity only. Remove the Co-Authored-By line
(and any "Generated with Claude" line) and commit again. Do not re-add it.
MSG
  exit 2
fi
exit 0
