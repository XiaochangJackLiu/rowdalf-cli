---
schema: 3
uid: F-00012
type: feature
slug: study-tutorial
state: planned
approval: null
pull_requests: []
evidence: []
---

# Teach an end-to-end SDTM and ADaM query workflow

Use [TOML setup](../F-00008/F-00008-operator-setup.md "F-00008"), [study discovery](../F-00009/F-00009-study-metadata.md "F-00009") and [declared terminology](../F-00011/F-00011-declared-terminology.md "F-00011") to teach a clinical programmer how to work without inspecting patient rows.

## Acceptance

1. Configure synthetic TA and DM plus ADSL and ADAE. Identify which inputs use the generic profile and how metadata is approved.
2. Discover allowed sources and field definitions. Retrieve one permitted TA design label. Request an ADAE subset using a declared flag and refine its handle in a new process. Do not infer a subject count from a successful query.
3. Demonstrate a denied patient-level request, a narrower policy and an authorized audit check. Include expected results, cleanup and recovery from a configuration error.
4. Explain the boundary for downstream R, Python and SAS analyses. Keep the tutorial runnable without installing those environments or implementing [optional aggregation](../F-00010/F-00010-teae-by-arm.md "F-00010").
