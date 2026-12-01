# agent-skills

Agent skills, rules and hooks we use every day and test on camera on
[Veridiff](https://www.youtube.com/@veridiff). Each one gets the real results of the run we film,
added here as its video comes out.

Three parts, installed separately:

- **Skills** (plugin `agent-skills`): commands you run, such as `/agent-skills:drift-report`.
- **Hooks** (plugin `agent-hooks`): guards that run on their own once installed. A separate
  plugin, so installing the skills never switches hooks on.
- **Rules** (folder [`rules/`](rules/README.md)): always-on instructions you copy in. Claude Code
  plugins cannot ship rule files.

Works with Claude Code and Codex. Skills and rules work in both. Hooks are Claude Code only for
now. See [Codex](#codex).

## Skills

| Skill | What it does |
| --- | --- |
| [`drift-report`](skills/drift-report/SKILL.md) | Checks whether your docs still match your code. One fresh subagent reads each doc, the main session re-checks every finding, and only verified differences are printed. |
| [`plan-explainer`](skills/plan-explainer/SKILL.md) | Explains a written plan in plain English in one message: every epic, every story as a short bullet, then what is out of scope and what is still open. Reads only the plan. |

## Hooks

| Hook | When it runs | What it does |
| --- | --- | --- |
| [`block-coauthor-trailer`](plugins/agent-hooks/scripts/block-coauthor-trailer.sh) | Before a shell command | Refuses a `git commit` whose message credits Claude or Anthropic as a co-author |
| [`protect-files`](plugins/agent-hooks/scripts/protect-files.sh) | Before an edit or a shell command | Blocks edits to `.env` files, service account JSON, and Alembic migrations that already exist on `main`. Also blocks shell commands that write to `.env` or service account files (`echo X >> .env`, `sed -i`, `cp`, `tee`); reads such as `cat .env` pass |
| [`check-stranded-patch`](plugins/agent-hooks/scripts/check-stranded-patch.sh) | After a shell command | Tells Claude when pre-commit stashed your unstaged work and did not put it back, with the `git apply` to recover it |
| [`slop-detect`](plugins/agent-hooks/scripts/slop-detect.sh) | After an edit to a UI file | Tells Claude about generic "AI design" patterns: purple gradients, bounce easing, overused fonts, marketing buzzwords and more |

Needs `jq`; `slop-detect` also needs `python3`. A missing tool means that hook skips.

The two "after" hooks exit 2 with their message, because Claude Code shows a PostToolUse hook's
output to Claude only on exit 2 ([hooks docs](https://code.claude.com/docs/en/hooks.md)). They
cannot block: the edit or command already ran. Version 0.1.0 exited 0, so Claude never saw
those two warnings; 0.1.1 fixes that and adds the shell check to `protect-files`. We found both
problems by testing the hooks inside real Claude Code sessions.

```bash
claude plugin marketplace add karthik-rcm/agent-skills
claude plugin install agent-hooks@agent-skills
```

## Rules

Four always-on rules: plain writing, reading a source in full, reading the docs before coding
against an API, and matching the existing pattern. How to copy them in:
[`rules/README.md`](rules/README.md).

## Install (Claude Code)

```bash
claude plugin marketplace add karthik-rcm/agent-skills
claude plugin install agent-skills@agent-skills
```

Then, in Claude Code, inside your repository:

```text
/agent-skills:drift-report
/agent-skills:drift-report docs/
/agent-skills:plan-explainer path/to/plan.md
```

No plugin? Copy a folder from `skills/` into `~/.claude/skills/` (every project) or
`.claude/skills/` in one repository, then run `/drift-report` or `/plan-explainer`.

## Codex

Codex uses the same `SKILL.md` format, so the skills work as they are.

```bash
git clone https://github.com/karthik-rcm/agent-skills
mkdir -p ~/.agents/skills
cp -R agent-skills/skills/drift-report agent-skills/skills/plan-explainer ~/.agents/skills/
```

That makes them available in every repository. For one repository only, copy them into its
`.agents/skills/` instead. Then type `$drift-report` or `$plan-explainer`, or pick one from
`/skills`. `drift-report` runs only when you call it by name (its `agents/openai.yaml` turns off
automatic use).

- **Rules:** Codex reads `AGENTS.md`, not `.claude/rules/`. Add the rules to `~/.codex/AGENTS.md`
  (every repository) or to the repository's own `AGENTS.md`. See
  [`rules/README.md`](rules/README.md#codex).
- **Hooks:** Claude Code only for now. Codex has hooks in a similar format, but we have not tested
  these scripts on Codex. Two of them watch Claude Code's Edit and Write tools.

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
(Apache-2.0). `slop-detect` reimplements the rule list of
[pbakaus/impeccable](https://github.com/pbakaus/impeccable)'s slop detector (Apache-2.0). The
ladder in `rules/consistency.md` comes from
[DietrichGebert/ponytail](https://github.com/DietrichGebert/ponytail) (MIT). See
[`NOTICE`](NOTICE) for what we took and changed.

Apache-2.0. See [`LICENSE`](LICENSE).
