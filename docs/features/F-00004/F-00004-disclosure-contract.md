---
schema: 3
uid: F-00004
type: feature
slug: disclosure-contract
state: delivered
approval: null
pull_requests:
- https://github.com/XiaochangJackLiu/rowdalf-cli/pull/6
evidence:
- stage: delivery
  commit: d57c900dd206e19d3aea21f8a6ad9f4b5644baf61c1c7741e5421000cab8187b
  path: src/gateway/tests/metadata/validation.rs
- stage: acceptance
  commit: 84bc6b1f461a77620c4a6108c2d49a0aaac7c4fa4a3bb0cdc24fb846d673d8ea
  path: .github/scripts/check_study.py
  command: bash .github/scripts/native.sh "$TARGET" "$RUNNER_TEMP/rehearsal"
---

# Define what a Rowdalf query may disclose

Specify the observable results of SDTM and ADaM requests under the [workspace policy](../../architecture/A-00001-workspace-boundaries.md "A-00001"). Use the same rules for people and agents with the same effective permissions.

## Phase 1 disclosure matrix

| Surface | Permitted example | Must remain protected |
| --- | --- | --- |
| Discovery and description | Approved dataset names, fields, types and declared terms | Hidden fields, withheld attributes, sample values and sensitive text |
| Validation | Authorized type, compute and declared-term conclusions for fully visible selections | Hidden and absent names must be indistinguishable. No observations, membership, task or handle. |
| Filter and projection | A caller-bound [handle](../../terms/T-00001-query-handle.md#definition "T-00001") for a permitted operation | Subject rows, membership, patient-level associations and unauthorized counts |
| Follow-up | Refine an authorized handle in scope | Other callers’ results, expired grants or access gained by dropping a restricted filter from the projection |
| Explicit row output | An authorized SDTM TA design label | Participant identifiers, subject assignments and patient-level findings |
| Task and audit | An authorized status or decision | Raw logs, staged rows, sensitive error details and unauthorized audit history |

## What a caller can observe

- Check the current workspace and grants on every call. Discovery lists visible names only. Description reports the granted subset of metadata in source order. Omitted fields or attributes are unknown to the caller.
- Keep metadata and computation grants separate. An operator may allow computation on a field without listing it in descriptions. Such a caller may infer the field exists from a successful query. Omit both grants if the field’s existence must remain confidential. The [validator](../F-00013/F-00013-query-validation.md "F-00013") needs metadata permission on every referenced field before giving diagnostics.
- Return a fresh opaque handle for a permitted reference query even if no rows match. Check all inherited filters, the current revision, grant and expiry on refinement and collection. Deferred references yield a task ID, possible pending responses and a handle. Never stage subject rows as part of reference execution.
- A completed, authorized audit lookup returns just the decision for the same caller, workspace and current dataset versions. Keep source fingerprints, event IDs, administrative receipts and journal contents within the trusted boundary. Reject data delivery when preparation of the audit entry fails. A failure after output begins may leave uncertain delivery and must not be treated as proof that nothing was sent.
- Use the ordinary denial response for missing access and stale source bindings. Invalid envelopes and unsupported protocol versions have separate errors. Check response bytes, stderr, exit status, exposed files and cross-request effects. Record timing and resource side channels separately from the response contract.

## Acceptance

Check direct, deferred and follow-up requests, including refused requests. Use paired synthetic cases to look for unintended differences in statuses, response shapes and combined answers. Keep expected output and observed evidence separate. Inspect any allowed metadata for embedded patient information.

The existing row exception is narrow. The source profile must be `sdtm_ta`. The active policy must permit cardinality and all projected and filter fields, including inherited filters. Only `ARMCD` and `ARM` can be granted for row output. A matching column name in DM or ADSL does not confer the TA exception.

If a basic aggregate is proposed, require a separate disclosure assessment. The following design applies only to that optional extension.

- [Hold sensitive summaries for operator review](../../design/DS-00003-summary-review.md "DS-00003")

- [Decide which study facts may reach an agent](../../design/DS-00004-disclosure-policy.md "DS-00004")

## Verification notes

### Delivery 1

Tests check neutral denials, visibility before diagnostics, invalid options, stale sources, exact declarations, withheld meanings and the absence of handles, sessions and tasks.

### Acceptance 2

The installed CLI returned equal authorized responses across paired inputs, neutral denials for hidden and unknown fields, and no protected markers. The blind answer contained no subject information. See the [qualification report](../../plans/phase-1-checks.md).
