# agent-skills

Agent skills we use every day and test on camera on [Veridiff](https://www.youtube.com/@veridiff).
Each one comes with the real results of the run we filmed.

## Skills

| Skill | What it does |
| --- | --- |
| [`drift-report`](skills/drift-report/SKILL.md) | Checks whether your docs still match your code. One fresh subagent reads each doc, the main session re-checks every finding, and only verified differences are printed. |

## Install (Claude Code)

```bash
claude plugin marketplace add karthik-rcm/agent-skills
claude plugin install agent-skills@agent-skills
```

Then, in Claude Code, inside your repository:

```text
/agent-skills:drift-report
/agent-skills:drift-report docs/
```

No plugin? Copy `skills/drift-report/` into `~/.claude/skills/` (every project) or
`.claude/skills/` in one repository, then run `/drift-report`.

## drift-report

- Lists the living docs it will check (`README.md`, `CLAUDE.md`, `AGENTS.md`,
  `docs/runbooks/*.md`) and waits for your go.
- Starts one fresh subagent per doc, so each doc is read cold, not through the
  memory of the session that wrote it.
- Re-checks every finding with its own tools. Anything it cannot reproduce is
  dropped and counted.
- Reports five kinds of drift: missing feature, missing field, hardcoded value,
  different pattern, and stale reference (a file, command or name the doc
  mentions that no longer exists).
- Writes nothing unless you say yes. It can fix small findings in the doc; the
  code is never touched.

**What we measured** (11/29/2026, Claude Code, a 13-file demo app with 9 planted
doc and code mismatches, 3 runs): it found 9 of 9 in every run, with 0 false
alarms and 0 or 1 extra finding per run. Each run took 124 to 130 s and cost
$1.60 to $1.77.

On that small app, Google's single-session check was faster and cheaper (62 to
66 s, $0.62 to $0.82 a run). One fresh reader per doc should pay off on larger
repositories, but we have not tested one yet.

## Credit and license

`drift-report` builds on the `egm-drift-report` skill in Google's
[elephant-goldfish-model](https://github.com/google/elephant-goldfish-model)
(Apache-2.0). See [`NOTICE`](NOTICE) for what we changed.

Apache-2.0. See [`LICENSE`](LICENSE).
