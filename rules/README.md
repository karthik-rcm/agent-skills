# Rules

Always-on instructions for Claude Code. Claude Code plugins cannot ship rule
files, so these are plain files you copy in.

| Rule | What it makes the agent do |
| --- | --- |
| [`writing.md`](writing.md) | Write short, specific prose: no filler, no AI words, no em dashes |
| [`lossless-reference-ingestion.md`](lossless-reference-ingestion.md) | Read a source to the end, and say how many items went in and came out |
| [`read-the-docs.md`](read-the-docs.md) | Check the official docs for the exact version before coding against an API |
| [`consistency.md`](consistency.md) | Copy the codebase's existing pattern, and walk a short "ladder" before writing new code |

## Install

Every project on your machine:

```bash
mkdir -p ~/.claude/rules
cp rules/writing.md rules/lossless-reference-ingestion.md rules/read-the-docs.md rules/consistency.md ~/.claude/rules/
```

One repository only: copy the files you want into that repository's
`.claude/rules/`. Claude Code loads every `.md` file in either folder at the
start of a session.
