---
schema: 3
uid: F-00019
type: feature
slug: source-registration
state: planned
approval: null
pull_requests:
- https://github.com/XiaochangJackLiu/rowdalf-cli/pull/7
evidence: []
---

# Register clinical data sources automatically by path

Let a programmer or agent start from the path to an SDTM or ADaM dataset. Support ordinary access from any working directory without creating a project, editing global policy or requesting workspace enrollment.

## Acceptance

- Accept equivalent relative and absolute paths through the CLI and JSON. Two concurrent first requests create one source. Store its canonical path privately and use a UUID for internal naming. Exercise deep paths whose escaped form would exceed the allowed length of one filename.
- Resolve a single dataset to its containing directory. Keep sibling and nested directories independent. Never authorize a new source solely from its location beneath an existing one.
- Recheck effective caller access, policy and dataset identity on each request and at delivery. Test loss of access, changed bindings, redirected paths, directory replacement and a new cut. A stale handle cannot recover data.
- Verify a centrally maintained read-only configuration works without per-user UID entries or manual registration. Test protected and missing state, concurrent registration, interrupted writes and migration from the earlier CLI. Never create files inside a source.
- Make all ordinary operations usable by path. Keep sensitive paths out of model-visible diagnostics, audit summaries and discovery results.
