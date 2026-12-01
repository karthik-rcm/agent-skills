# Read The Docs First

Before implementing against any **third-party API, SDK, CLI, library, or cloud
service**, read the current official docs for the part you are about to use. Do
not code it from memory.

## When this fires

- Adding, upgrading or configuring a package, SDK, CLI or provider integration:
  check the **installed and target version** in the repo (lockfile,
  requirements, manifest) before writing imports or config.
- Anything version-sensitive or fast-moving (AI/model SDKs, framework majors,
  auth/OAuth scopes, webhooks, billing, rate limits, migrations, deploys).
- A hard-to-reverse choice: wire format, DB schema, persistent IDs, event
  names, customer-visible or external-automation contracts.
- An error naming deprecation, an unknown option, a missing export, a changed
  default or a version mismatch: that is API drift.

Authoritative means official docs, API references, migration guides,
changelogs and the SDK's own types or source; registry metadata for versions;
local repo docs for project-specific behavior. Forum answers and old blog posts
are last-resort symptom debugging, never the contract. Trivial syntax and
self-contained code with no external contract need none of this.

## When the docs are unreachable

No network, nothing installed: **say so in the reply before relying on
memory.** Name what was written from memory and is unverified, inspect types
or source if present, and never present the result as confirmed-current.

## At plan time

A plan step that touches a cloud service, third-party API, SDK or CLI carries a
`Docs:` line: the vendor's own documentation, the version or date checked, and
what reading it changed (or `n/a` with a reason).
