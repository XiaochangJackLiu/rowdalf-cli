---
schema: 3
uid: F-00012
type: feature
slug: study-tutorial
state: active
approval: null
pull_requests:
- https://github.com/XiaochangJackLiu/rowdalf-cli/pull/7
evidence:
- stage: delivery
  commit: 817af9216ceec59ebe83d9118cde8547aedbddef2123bf6f90b8ed1b349b54fa
  path: docs/managed-study.md
- stage: delivery
  commit: 4101963dd178b0fce38d33db8d339b7803da3549cc665f982b7d940ede59cb06
  path: tests/qualification/tutorial.py
- stage: delivery
  commit: 48044c41c5864326444db132eb7f27e99e7c395d3b8d2129460227d54109c682
  path: tests/qualification/tutorial.py
- stage: delivery
  commit: 6c1ea67248193199cc709bf3592637db3e9e9ff5b07bc6aff92f73aff9b565d4
  path: .github/scripts/check_walkthrough.py
- stage: delivery
  commit: ca147ded8d49c80666d31e1ab6359db04b86e20c099c4bfedd79a7ebc0b6dca1
  path: tests/qualification/check-program.cjs
- stage: delivery
  commit: efa46600c24c0fb145c6415b5ea7e5719b404c636045cf1e56ba9bd0d0f1ad36
  path: tests/qualification/materials/SKILL.md
---

# Teach an end-to-end SDTM and ADaM query workflow

Use [TOML setup](../F-00008/F-00008-operator-setup.md "F-00008"), [study discovery](../F-00009/F-00009-study-metadata.md "F-00009") and [declared terminology](../F-00011/F-00011-declared-terminology.md "F-00011") to teach a clinical programmer how to work without inspecting patient rows.

## Acceptance

1. Configure synthetic TA and DM plus ADSL and ADAE. Identify which inputs use the generic profile and how metadata is approved.
2. Discover allowed sources and field definitions. Use [query validation](../F-00013/F-00013-query-validation.md "F-00013") to check the proposed selection and draft a downstream code example. State which facts remain unverified.
3. In a separate execution exercise, retrieve one permitted TA design label. Request an ADAE subset using a declared flag and refine its handle in a new process. Do not infer a subject count from a successful query.
4. Demonstrate a denied patient-level request, a narrower policy and an authorized audit check. Include expected results, cleanup and recovery from a configuration error.
5. Explain the boundary for downstream R, Python and SAS analyses. Keep the tutorial runnable without installing those environments or implementing [optional aggregation](../F-00010/F-00010-teae-by-arm.md "F-00010").
6. For the [clinical query milestone](../../milestones/M-00001-controlled-queries.md "M-00001"), add a separate installed synthetic ADLB exercise. Discover a previously undeclared parameter and its label, use the code to order visit pairs on the same cut, distinguish permitted absence from refusal and recover after a cut change. Preserve the five workspace checks above. Use separate fixtures from the [blind assessment](../../plans/phase-2.md) and keep this worked solution outside the participant environment.

## Verification notes

### Delivery 1

The synthetic tutorial exercises four datasets, project activation, semantic evidence, reference queries and recovery. Independent operator reproduction remains open.

### Delivery 2

All ten installed tutorial tests passed on public practice inputs, including discovery, authorized absence, refusal and changed-cut recovery. Independent reproduction remains open.

### Delivery 3

A second reviewer reproduced the ADLB tutorial in a clean checkout and verified the separate hosted managed checks on Ubuntu and macOS. A continuous independent run of the managed tutorial remains open.

### Delivery 4

Both hosted native jobs replayed the documented commands on disposable accounts. Each verified 29 data responses across setup, refinement in a new process, isolation, review, revocation and the refusal journal. A second reviewer independently inspected the implementation and both job logs.

### Delivery 5

The installed tutorial exercised refusal and a narrower question in all three conditions. On four public RDS inputs the trusted function retained the same visits when mandatory sections changed. The added regression detected an incorrect change to visit membership.

### Delivery 6

The shared skill teaches paired fields, filtering for a known category and when to stop after denial. The installed synthetic preview reads authorized menus or leaves choices unknown.
