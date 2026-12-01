# Match the Existing Pattern

One codebase, one way to do each thing, on every layer: schemas, types,
components, helpers, naming, errors, validation, logging, tests. Anything that
appears more than once is a convention. Backend schemas and frontend types
share field names, enum values and serialized shape.

## Rules

- **Discover the pattern before writing code.** Grep for at least 2 existing
  examples first, and state which file you are matching and why.
- **Match it exactly. No "improvements" on the side.** If the codebase uses
  `excluded_rules`, the new module does too. Think the pattern is wrong? Say so
  and propose a *separate* migration; never fold it into the current change.
- **When the codebase is already inconsistent, stop and ask.** Two competing
  patterns (half the modules on `excluded_rules`, half on `included_rules`):
  never silently pick one. Name the files and rough counts, and ask which is
  canonical. The inconsistency is a finding; resolving it is the user's call.
- **No new pattern without an explicit decision.** Found nothing? Say so,
  propose the shape, name what it is modeled on, and get a nod before scaling
  it out.

## Where to look first

Stop at the first hit: the same module, the nearest sibling module, the most
recent change in `git log` touching this concern, the project's own rules in
`.claude/rules/`, then a sister repo. All empty means you are inventing a
pattern: say so first.

## Before writing new code: the ladder

After reading the code the change touches, never instead of it, walk these in
order. The first rung that holds wins.

1. **Does it need to exist?** Nothing asked for it and nothing uses it: don't build it.
2. **Is it already in this codebase?** Match it, per *Rules* above.
3. **Does the standard library do it?** A date format is the built-in, never a `DateUtils` module.
4. **Is it a platform feature?** CSS over JavaScript, a database constraint over app code.
5. **Does a framework capability or an installed package do it?** Before adding a new dependency.
6. **Can it be one line?** Then write one line.
7. **Only then, the minimum** that solves today's problem (*Greenfield*): a maintained library or established pattern, if one fits, before hand-written code.

Two options of the same size: take the one correct on edge cases. When a rung
skips something, say so: "skipped X, add when Y".

**The ladder never removes** validation at trust boundaries, error handling that
prevents data loss, security controls, accessibility, or anything the user
asked for.

*The ladder's idea comes from the `ponytail` skill in
[DietrichGebert/ponytail](https://github.com/DietrichGebert/ponytail) (MIT),
rewritten in our own words. See `NOTICE`.*

## Greenfield: when there is no existing pattern

The v1 you write becomes the convention, so write the simplest shape that
solves today's problem. No abstraction, configuration, error hierarchy or
layering until a second call site forces it. Say you are setting a v1
convention, so the user can correct it before it spreads.
