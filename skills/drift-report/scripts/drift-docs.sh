#!/bin/bash
# drift-docs.sh: the living-doc inventory /drift-report checks.
#
# Prints one repo-relative path per line, then nothing else, for each class:
#
#   root       README.md, CLAUDE.md, AGENTS.md
#   runbooks   docs/runbooks/*.md (nested runbooks included, see below)
#   reference  docs/reference/*.md, ONLY when the path argument is at or under
#              docs/reference/ (mostly dated records and generated files)
#
# A class with nothing to list prints `SKIP <class>: <reason>` instead. Paths
# never start with "SKIP ", so a caller splits the two on that prefix. An
# inventory of only SKIP lines is "no living docs found", never "0 docs" as a
# pass.
#
#   drift-docs.sh           every living doc
#   drift-docs.sh <path>    only docs at or under <path> (repo-relative)
#
# Built on `git ls-files`, so untracked and ignored files never
# list. A plain pathspec, without :(glob) magic, lets `*` cross `/`, so
# `docs/runbooks/*.md` reaches nested runbooks and `docs/runbooks/**/*.md`
# would list none (git help glossary, pathspec).
#
# Always exits 0. bash 3.2 safe: no arrays. Invoked interpreter-prefixed.

set -u

if ! R="$(git rev-parse --show-toplevel 2>/dev/null)"; then
  echo "SKIP all: not inside a git repository, so there is nothing tracked to list"
  exit 0
fi

# Normalize the path argument to repo-relative, because `git ls-files -C "$R"`
# prints repo-relative paths and a path in any other form matches nothing:
#   - surrounding quotes, which a skill's `!` line passes through literally
#   - an unsubstituted "$ARGUMENTS" (a host that did not fill it in) is no path
#   - an absolute path inside the repo drops the "$R/" prefix
#   - a relative path given from a subdirectory gains that subdirectory
#   - a leading ./ and any trailing / go; "." and the repo root mean no narrowing
P="${1:-}"
case "$P" in \"*\") P="${P#\"}"; P="${P%\"}" ;; esac
case "$P" in \'*\') P="${P#\'}"; P="${P%\'}" ;; esac
[ "$P" = '$ARGUMENTS' ] && P=""
case "$P" in
  "$R") P="" ;;
  "$R"/*) P="${P#"$R"/}" ;;
  /*) ;;
  ?*) P="$(git rev-parse --show-prefix 2>/dev/null)$P" ;;
esac
while [ "${P#./}" != "$P" ]; do P="${P#./}"; done
while [ "${P%/}" != "$P" ]; do P="${P%/}"; done
[ "$P" = "." ] && P=""

# under <doc>: true when no path argument was given, or <doc> is at or under it.
under() {
  [ -z "$P" ] && return 0
  case "$1" in
    "$P"|"$P"/*) return 0 ;;
  esac
  return 1
}

# emit <class> <reason-if-empty>: print the paths on stdin that pass under(),
# or one SKIP line when none do.
emit() {
  n=0
  while IFS= read -r doc; do
    [ -n "$doc" ] || continue
    under "$doc" || continue
    echo "$doc"
    n=$((n + 1))
  done
  if [ "$n" -eq 0 ]; then
    if [ -n "$P" ]; then
      echo "SKIP $1: none under $P"
    else
      echo "SKIP $1: $2"
    fi
  fi
}

# core.quotePath=off: by default git C-quotes a non-ASCII path ("caf\303\251.md"
# with the quotes), which is a path that does not exist and fails every match.
lsf() { git -c core.quotePath=off -C "$R" ls-files -- "$@" 2>/dev/null; }

lsf README.md CLAUDE.md AGENTS.md | emit root "none of README.md, CLAUDE.md, AGENTS.md is tracked"
lsf 'docs/runbooks/*.md' | emit runbooks "no tracked docs/runbooks/*.md"

case "$P" in
  docs/reference|docs/reference/*)
    lsf 'docs/reference/*.md' | emit reference "no tracked docs/reference/*.md" ;;
  *)
    echo "SKIP reference: docs/reference/ is left out by default (mostly dated records and generated files); pass a path under it to check it" ;;
esac

exit 0
