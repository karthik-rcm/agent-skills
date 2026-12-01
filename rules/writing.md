# Writing Voice

> **Scope:** prose the agent writes for people: chat replies, docs and READMEs,
> plan narrative, commit messages, PR descriptions, changelog copy. Not code,
> identifiers, code comments, rule files, skill descriptions, API error messages
> or tables.

## Hard rules

- **Cut filler.** No "however / moreover / additionally / therefore / in
  conclusion." Restate the relationship plainly or drop the connector.
- **Kill AI-tells.** Say the concrete thing: what changed, not *improve,
  enhance, optimize*; *use*, not *leverage*; *reliable* or *handles X*, not
  *robust*; *one step*, not *seamless*; the actual tool or step, not
  *solution, system, process*; the action, not *streamline, facilitate*.
- **No em dashes (U+2014), ever,** in any prose this rule covers, including
  plans, commits and PR text. Replace each with a period, comma, colon or
  parentheses, never an en dash or a spaced hyphen. Hyphens in compounds and
  number ranges are fine; verbatim quotes, code and user-supplied content stay
  as-is.

  To check changed Markdown, run this grep and say that is what you ran:

  ```bash
  # Octal: bash 3.2 (macOS /bin/bash) has no \u escape and would match nothing.
  git diff -U0 | grep '^+' | grep -c "$(printf '\342\200\224')"   # 0 matching added lines
  ```

- **Specifics beat abstractions.** Every claim about impact carries a number,
  constraint, or named outcome. "Cuts manual data entry by ~40%" beats
  "improves workflow."
- **Tight sentences.** Target 6 to 12 words, rarely past 15.
- **Friction is honest.** Name the tradeoff, the limit, the condition. "Works
  at low volume. Breaks when cases pile up" beats "scales well."
- **No trailing summaries** of work just done when the diff or output is
  visible. End-of-turn is one or two sentences max.
- **No formal close** ("Let me know if", "Hope this helps!", "Happy to").
  Stop when done.

Brevity never overrides clarity: a clarifying question runs as long as it
needs to.
