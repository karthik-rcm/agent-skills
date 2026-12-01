#!/bin/bash
# scripts/check-stranded-patch.sh
# PostToolUse hook — catches work pre-commit stashed and failed to restore.
# Exits 2 with the warning on stderr, because Claude Code shows a PostToolUse
# hook's stderr to Claude only on exit 2. It cannot block: the command already ran.
#
# WHY THIS EXISTS
#
# pre-commit cannot run hooks against a dirty tree, so before every run it:
#   1. writes unstaged changes to ~/.cache/pre-commit/patch<epoch>-<pid>
#   2. runs `git checkout -- .`  <- a real deletion from the working tree
#   3. runs the hooks
#   4. `git apply`s the patch back, in a finally
#
# Step 2 is destructive and the window in 2..4 opens on EVERY commit and EVERY
# push (any hook with stages: [pre-push] fires the same cycle). The restore is
# usually reliable. When it is not, the work exists ONLY in a patch file, in a
# directory that accumulates hundreds of them, announced by an INFO line in
# hook output nobody reads.
#
# Observed 2026-08-20 in a working repository: ~600 lines of uncommitted work
# survived only as one patch file, among 494 patch files. In no commit, branch
# or stash.
#
# THE CHECK: if the newest patch still applies cleanly, its content is NOT in
# the tree -- i.e. it was never restored. That is the signal.

set -uo pipefail

PATCH_DIR="${PRE_COMMIT_HOME:-$HOME/.cache/pre-commit}"
[ -d "$PATCH_DIR" ] || exit 0

# Only meaningful inside a git work tree
git rev-parse --is-inside-work-tree >/dev/null 2>&1 || exit 0

# $PATCH_DIR is MACHINE-GLOBAL: every repo on this machine shares it. Two
# consequences an earlier version got wrong:
#
#   1. Checking only the NEWEST patch means a commit in repo B hides a stranded
#      patch in repo A, when both are active inside the same window. The one
#      file most likely to be lost is the one this hook then skips.
#   2. A patch carries no record of the repo it came from, so a naive
#      suggestion can point at another repo's work.
#
# So: inspect EVERY recent candidate, and let `git apply --check` decide
# membership. A patch that applies cleanly to THIS tree is both stranded and
# ours — a patch from another repo touches paths that do not exist here, or
# whose content does not match, and fails the check. That is the filter.

CANDIDATES=$(find "$PATCH_DIR" -maxdepth 1 -name 'patch*' -mmin -10 2>/dev/null)
[ -n "$CANDIDATES" ] || exit 0

STRANDED=""
for patch in $CANDIDATES; do
  [ -f "$patch" ] || continue
  # Applies cleanly => the tree does NOT contain it => stranded, and it belongs
  # to this work tree (a foreign patch fails against paths that differ here).
  if git apply --check "$patch" >/dev/null 2>&1; then
    STRANDED="$STRANDED$patch"$'\n'
  fi
done

[ -n "$STRANDED" ] || exit 0

COUNT=$(printf '%s' "$STRANDED" | grep -c . )

{
  echo
  echo "⚠️  STRANDED WORK — pre-commit stashed changes it did not restore."
  echo
  printf '%s' "$STRANDED" | sed 's/^/    /'
  echo
  echo "    $COUNT patch file(s) apply cleanly to THIS tree, which means their"
  echo "    contents are NOT in it. pre-commit ran 'git checkout -- .' to clear"
  echo "    the tree for hooks and the restore did not put them back. This work"
  echo "    is in no commit, branch or stash."
  echo
  echo "    Recover, one at a time, newest first:"
  printf '%s' "$STRANDED" | sed 's/^/        git apply "/; s/$/"/'
  echo "        git status"
  echo
  echo "    Verify each before continuing. Do not commit or switch branches"
  echo "    first. \$PATCH_DIR is shared by every repo on this machine, so only"
  echo "    patches that apply here are listed."
} >&2

exit 2   # PostToolUse: Claude sees this stderr; the command already ran, nothing is blocked
