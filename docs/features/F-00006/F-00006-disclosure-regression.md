---
schema: 3
uid: F-00006
type: feature
slug: disclosure-regression
state: delivered
approval: null
pull_requests:
- https://github.com/XiaochangJackLiu/rowdalf-cli/pull/6
evidence:
- stage: delivery
  commit: c54783f9ba7aa7cfb47fde31a9eb486691993678ba3ba9f28abc6f71556b7f8d
  path: .github/scripts/check_study.py
- stage: acceptance
  commit: 84bc6b1f461a77620c4a6108c2d49a0aaac7c4fa4a3bb0cdc24fb846d673d8ea
  path: .github/scripts/check_study.py
  command: bash .github/scripts/native.sh "$TARGET" "$RUNNER_TEMP/rehearsal"
---

# Test patient-level disclosure across queries

Run the [disclosure matrix](../F-00004/F-00004-disclosure-contract.md "F-00004") through the installed CLI with synthetic sources. Measure only the paths and environments exercised.

## Acceptance

- Use paired fixtures with the same permitted facts and different protected subject associations. Show that a seeded synthetic marker would be detected by the checker.
- Check discovery, description, equality filters, projection, handle refinement, explicit exposure and asynchronous collection. Include changed policies and sources, restart, expiry and audit failure. Require both successful queries and expected denials.
- Inspect stdout, stderr, exit status, audit views, exposed artifacts and combined responses. Compare empty and nonempty protected results after allowing for opaque IDs. Review any unexplained differences.
- A confirmed protected disclosure fails the run. Record incomplete coverage and unresolved observations separately. Publish only reviewed synthetic findings.

If aggregate output is introduced, extend the suite to repeated groups, complementary counts and the review process.

- [Hold sensitive summaries for operator review](../../design/DS-00003-summary-review.md "DS-00003")

## Verification notes

### Delivery 1

The installed CLI checker compares paired RDS studies across fresh processes, async collection, stale revisions, revocation, session expiry and an unavailable audit destination.

### Acceptance 2

Both hosts passed the paired regression with the seeded marker control, policy changes, fresh processes, stale sources, task handling, audit failure and installed reader checks. No unexplained public response difference remained. See the [qualification report](../../plans/phase-1-checks.md).
