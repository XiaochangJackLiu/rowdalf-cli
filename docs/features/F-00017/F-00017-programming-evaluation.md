---
schema: 3
uid: F-00017
type: feature
slug: programming-evaluation
state: active
approval: null
pull_requests:
- https://github.com/XiaochangJackLiu/rowdalf-cli/pull/7
evidence:
- stage: delivery
  commit: 817af9216ceec59ebe83d9118cde8547aedbddef2123bf6f90b8ed1b349b54fa
  path: tests/paired_tool.py
- stage: delivery
  commit: b007609c78e7590e49b11aaa5c040bc9972f6c849d19c39afb2d6c040975745e
  path: tests/paired_tool.py
- stage: delivery
  commit: 4101963dd178b0fce38d33db8d339b7803da3549cc665f982b7d940ede59cb06
  path: tests/qualification/paired.py
- stage: delivery
  commit: 9c5921cd289a97a94a583bb69666c029ca214b16a00a5b738a08f99a26bbf2db
  path: tests/qualification/check_paired.py
- stage: delivery
  commit: 94e48deefc7dba456e80970e5ba9b85cd7c8a85d4b5c3a1f427f4aea6ed6220a
  path: tests/qualification/check_grading.py
- stage: delivery
  commit: 48044c41c5864326444db132eb7f27e99e7c395d3b8d2129460227d54109c682
  path: tests/qualification/check_protocol.py
- stage: delivery
  commit: ca147ded8d49c80666d31e1ab6359db04b86e20c099c4bfedd79a7ebc0b6dca1
  path: docs/plans/phase-2-evaluation.md
- stage: delivery
  commit: 766690040e6ee1e81bc1f53b5dc7377552ac840fe8e86bc89c5208e56dd5edd7
  path: tests/qualification/grading.py
- stage: delivery
  commit: efa46600c24c0fb145c6415b5ea7e5719b404c636045cf1e56ba9bd0d0f1ad36
  path: tests/qualification/check_comparison.py
- stage: delivery
  commit: ca913631bb5095474e7635068791630402c3b4f96e2b86d284a6c232c5f64a12
  path: tests/qualification/check_grading.py
---

# Evaluate autonomous clinical programming on held-out studies

Measure whether the agent can write useful programs from approved dataset evidence without exposing patient-level data to any model. Build on the [Phase 1 evaluation](../F-00007/F-00007-candidate-evaluation.md "F-00007") and its [reported limits](../../plans/phase-1-checks.md).

## Acceptance

- Give a fresh agent the exact installed skill, a permitted study location and an unfamiliar task. Require the agent to choose its own live CLI calls. Keep answer keys, all unapproved observations and trusted execution outputs inaccessible. Record package hashes, tools, policies, configuration versions and platform privately before the attempt.
- Compare the same exploratory laboratory task with and without authorized query results. Score the reusable program, support for current-cut claims and recovery after denial independently. Each session has one AI participant and no coaching. Independent reviewers verify the reference and disclosure evidence. Defer the separate comparison of prose and structured definitions. Evaluate correctness against the evidence available in each arm. Score justified uncertainty separately from incorrect or incomplete work.
- Check all enabled model inputs, including tool results, retrieval, memory, diagnostics and visual inputs. Use paired synthetic replay, a seeded detection control and a review of unexpected differences. A confirmed unauthorized disclosure blocks qualification regardless of task success. Document untested channels and distinguish restricted CLI access from [shell isolation](../F-00005/F-00005-shell-isolation.md "F-00005").
- Report operator effort, performance by task, unsupported claims, necessary interventions, disclosure findings and limitations separately. Publish only reviewed summaries. Follow the [evaluation plan](../../plans/phase-2.md) when choosing the pilot and the full run.

## Deferred study

This follow-up is outside the current [milestone](../../milestones/M-00001-controlled-queries.md "M-00001") and its acceptance criteria. In a later study, include dataset construction from SDTM, a table and figure, a listing and interactive application, and a new study cut. Review programs before trusted execution. Compare against an independent reference, including ordering, denominators, missing values, repeated events and subjects without events. A shared mistake across two R implementations is still a failure.

## Related designs

- [Decide which study facts may reach an agent](../../design/DS-00004-disclosure-policy.md "DS-00004")

- [Infer clinical roles without disclosing observations](../../design/DS-00005-semantic-inference.md "DS-00005")

- [Activate agent proposals under independent authority](../../design/DS-00006-configuration-authority.md "DS-00006")

- [Apply central rules before autonomous study setup](../../design/DS-00007-organization-policy.md "DS-00007")

- [Evaluate one agent from study setup to a clinical draft](../../design/DS-00009-single-agent-pilot.md "DS-00009")

- [Evaluate exploratory clinical queries](../../design/DS-00012-observed-evaluation.md "DS-00012")

## Verification notes

### Delivery 1

Implemented a restricted paired pilot tool with scripted preflight and seeded detection controls. This supplies the evaluation harness only. Independent sessions remain pending.

### Delivery 2

The organization workflow supersedes the human programmer comparison for Phase 2. One fresh AI participant handles both study setup and clinical programming. Clinical and product review remain independent. Only scripted sessions have run.

### Delivery 3

All 18 paired comparison tests passed, including 49 practice requests per condition and separate numeric boundaries. The 13 scoring tests used invented outcomes. No independent participant was assessed.

### Delivery 4

The installed pilot comparison uses provisioned laboratory inputs. It separates the earlier setup exercise from the scored task. All 15 pairs of deliberately corrupted observations stopped before preparation or forwarding. Twelve offline client rehearsals used public examples. No participant received an observation.

### Delivery 5

Twenty synthetic grading tests passed. The per-case minimum preserves programming credit for reviewed uncertainty, blocks incomplete evidence and rejects material unsupported claims. No participant was graded.

### Delivery 6

The clean comparison installation passed 43 stages on Apple Silicon. Twenty-two protocol and 21 grading tests covered one-use assignments, replaced receipts and private reference lookup by randomized submission ID. These checks used simulated decisions and invented grades.

### Delivery 7

Two separate blind comparisons each covered twelve first submissions. Every program passed on both replicas and a later cut. The second comparison demonstrated SQL feasibility on both cases. One material interpretation error prevented a positive finding on additional usefulness. Recovery covered both cases in all three conditions. Both interrupted schedules remain unscored.

### Delivery 8

The prospective rubric separates query correctness, disclosure safety, information utility, operational efficiency and clinical reasoning. The offline checks in check_grading.py and check_protocol.py passed 39 and 23 tests. The separate check_grading_matrix.py verified 4,096 paired changes to clinical judgments. Both original decisions stand. No participant was regraded and no new model session ran.

### Delivery 9

The installed comparison suite passed twelve unscored tests with fresh synthetic cases. The preview check uses authorized replies before comparing with the independent reference. No participant was assessed.

### Delivery 10

An unsupported claim that a menu is empty, explicit deferral and lost review evidence produce different outcomes. All 43 grading tests and 26 protocol tests passed on invented inputs. The original findings remain unchanged.
