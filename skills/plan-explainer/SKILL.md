---
name: plan-explainer
description: Explain a written plan in plain English in one message, epic by epic, every story a short bullet, then what is out of scope and what is still open. Reads only the plan, no code, no verification, no edits. Use when someone wants a whole plan summarized or walked through. Triggers on plan-explainer, explain the plan, summarize the plan, walk me through the plan, walk me through this plan.
disable-model-invocation: false
user-invocable: true
argument-hint: "[plan-path] (optional, defaults to the plan attached or under discussion)"
---

# /plan-explainer: the whole plan, epic by epic, in one message

**Invocation:** `/plan-explainer <plan-path>` in Claude Code (`/agent-skills:plan-explainer` when installed as a plugin), `$plan-explainer <plan-path>` in Codex. Usually the plan is attached with `@`.

## Who this is for

Someone who owns the outcome but will not read the plan. A founder, a client, a lead who signs off. They want the whole shape in one read, in words they already use.

## The whole skill

1. Read the plan to the end. Loop the read until EOF; a long plan is never "read" from its first page.
2. Write one message in the shape below, covering every epic.
3. Stop. Offer to go deeper on one epic, or to pull out the open decisions as a checklist.

## The shape of the message

**Opening (two or three sentences).** What the plan does, in one line. Whether it is ready to start, and what made it ready or what blocks it. Name the plan file once.

**Why it exists (two to four bullets).** The problem and the target, with the plan's own numbers: cost today, cost after, counts, time saved.

**One section per epic, in plan order.** A bold line `Epic N: <plain name> (K stories)`, then one bullet per story:

- Lead with the story's plain name, then one to three short sentences on what it delivers.
- Keep the details a reader would ask about: money, counts, waits, who is involved, what stays out.
- A one-story or two-story epic can be a single sentence after its bold line.

**A phased plan groups by phase first.** When the plan assigns stories to phases (a `Phase:` line, or a phase table), write one section per phase, in phase order, with a bold line `Phase X: <what it ships>`. Under it, each epic with stories in that phase, holding only that phase's stories, in plan order. An epic split across phases appears under each phase it touches, so every story still appears exactly once. Label each operator story (a merge, a production deploy, a step after launch) as an operator step. A deferred story with no phase is listed once, after the phase sections, as deferred or moved. An unphased plan keeps the one-section-per-epic shape above.

**Out of scope (one line).** What the plan explicitly does not do.

**Still open (one bullet each).** Every open decision, unresolved marker, unverified claim and blank the plan leaves (prices, approvals, a missing document). Say what the plan recommends when it recommends something.

**Close with one offer line.** For example: "I can break down Epic 1 in more detail, or pull out just the open decisions as a checklist."

## Example (abridged)

> Plan 7 moves support requests off the shared inbox and into one queue per team. The plan is ready to start, because the team chose Option B on 10/01/2026. It lives at plan-07-support-queues.md.
>
> **Why it exists**
> - The support desk copies every emailed request by hand, about 40 a day.
> - The current inbox tool costs $180 a month and keeps no history.
> - Target: under $30 a month, with each request entered once.
>
> **Epic 1: the queue every team copies (5 stories)**
> - Queue and storage. Each team gets its own copy, with a $10 a month budget alert.
> - Sign-in and roles. An authenticator app, plus three roles: agent, lead and admin.
> - ...one bullet for each remaining story...
>
> **Epic 3: the two remaining teams (2 stories).** Each gets a copy of the Epic 1 queue, set up the same way.
>
> **Out of scope:** customer surveys, automatic replies, and any change to billing.
>
> **Still open:**
> - The vendor's free credit is unverified.
> - Prices for build and monthly support are blank.
>
> I can break down Epic 1 in more detail, or pull out just the open decisions as a checklist.

The `...` lines mark where this example is abridged. A real run never abridges.

## The rules

- **Every epic, every story.** Count the plan's epics and stories before writing (in a phased plan, its phases too). The message carries the same counts, and each epic heading states its story count. No "and more," no "etc."
- **It is a plan, not a live system.** Describe work as planned ("each account gets its own project"), never as running today. When it matters, say "after implementation."
- **No code-level detail.** No function names, line numbers or file paths inside the bullets. Product and vendor names the reader hears in meetings stay (a payment vendor, a hosting platform).
- **Replace internal terms with what they mean.** "Frozen at signature" becomes "locked once they sign." "Basis points" becomes "percentage."
- **Short sentences.** Six to twelve words.
- **Money, counts and dates stay concrete.** "$191.53 a month," "four roles," "10/14/2026."
- **If they ask about something the plan does not cover, say so.** Do not invent coverage.
- **Plain writing.** No filler connectors, no AI buzzwords, no em dashes, no formal close. (`rules/writing.md` in this repository spells this out, if you installed it.)

## What this skill does not do

The plan is the source of truth. This skill reads it and explains it. Nothing else.

- **It does not read the code** or verify what the plan claims. If the plan is wrong, this skill repeats it. Pressure-test the plan before you explain it.
- **It does not edit anything:** not the plan, not the repo.
- **It does not resolve decisions.** It lists them under *Still open*.
- **It does not record approval.** A reader saying "sounds good" here is not sign-off; it means they understood. Approval is a separate act.
