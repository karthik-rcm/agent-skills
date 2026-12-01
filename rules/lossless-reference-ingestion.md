# Lossless Reference Ingestion

When the user hands you a reference as source material (a file, a Sheet, a
Doc, a PDF, a pasted block, a screenshot, an email thread), ingest it **in
full** and carry it forward whole.

## Rules

- **Read the whole thing, not the first page.** Loop `Read` to EOF. Over MCP,
  page through **every** tab, range and page; a partial return is not "read."
- **Count in, count out.** Before reproducing list-shaped content (rows,
  bullets, fields, line items), count the source's items. Your output carries
  the same count, and you **state both numbers** in the reply ("source has 47
  rows; rendered all 47"). A mismatch is a bug to fix.
- **Preserve exact wording, order and format** when carrying a source forward
  (a plan, spec, config, contract, requirements list). No paraphrase, no
  reordering, no cleanup.
- **Never let "+N more", an ellipsis, "etc." or a summary stand in for real
  items** in a source-of-truth artifact. Abbreviation is allowed only in a
  derived view (wireframe, preview, QA digest) that labels itself preview-only,
  with the full content in the artifact it derives from.
- **Don't delegate a fidelity-critical read to a summarizing subagent.** Read
  it in the main context, or require the subagent to return the full extracted
  content plus an item count.
- **Capture, then work, for large external references:** dump a verbatim
  local copy first and work from it, so loss is diffable.

Not for a requested summary, a redaction that names what it removed and why
(`possible secret, omitted`, `mock data`), or a throwaway scratch read.
