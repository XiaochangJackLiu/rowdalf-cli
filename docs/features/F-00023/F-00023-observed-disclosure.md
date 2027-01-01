---
schema: 3
uid: F-00023
type: feature
slug: observed-disclosure
state: active
approval: null
pull_requests:
- https://github.com/XiaochangJackLiu/rowdalf-cli/pull/7
evidence:
- stage: delivery
  commit: 4101963dd178b0fce38d33db8d339b7803da3549cc665f982b7d940ede59cb06
  path: src/gateway/v2/controller.rs
- stage: delivery
  commit: 94e48deefc7dba456e80970e5ba9b85cd7c8a85d4b5c3a1f427f4aea6ed6220a
  path: tests/qualification/controls.py
- stage: delivery
  commit: 48044c41c5864326444db132eb7f27e99e7c395d3b8d2129460227d54109c682
  path: tests/qualification/check_session.py
- stage: delivery
  commit: ca147ded8d49c80666d31e1ab6359db04b86e20c099c4bfedd79a7ebc0b6dca1
  path: tests/qualification/check_paired.py
- stage: delivery
  commit: 766690040e6ee1e81bc1f53b5dc7377552ac840fe8e86bc89c5208e56dd5edd7
  path: tests/qualification/controls.py
- stage: delivery
  commit: 17e3504e34a4d49947ec81dfe2c32309729ab1f6f5277ec78d8aab6fb5c07dc9
  path: src/gateway/v2/installed/tests.rs
- stage: delivery
  commit: dee077b27c1f073190bf9b4b4c53e335fd3660ab64ebfe0a211870fa5ffd539c
  path: src/gateway/v2/tests.rs
---

# Query clinical datasets under disclosure policy

An agent can ask a new read-only question about SDTM or ADaM and refine it using authorized answers. Policy controls the query actions, dependencies and result. A programmer need not predeclare every question or know the values that will occur.

## Acceptance

- Discover distinct clinical dimensions, then use a discovered value to obtain an authorized relationship in a deterministic order. Demonstrate a permitted value missing from the supplied definitions. Keep codes, labels and missing values distinguishable.
- Reuse the same typed plan for validation and execution across supported interfaces. Preserve version 1 compute-only subject references under explicit grants. Reject cross-version references in both directions. Never imply that validation confirms a match.
- In v2 deny unauthorized actions, direct or inherited subject restrictions in every mode, unsafe combinations and output that could reveal patient information. Test empty results, repeated calls, policy changes, audit failure and earlier releases.
- Keep definitions, permissions and observed results separate. Require the [successor decision](../../decisions/D-00003-controlled-observations.md "D-00003") and its policy approvals before model-visible observations.
- Verify usefulness and disclosure independently on held-out synthetic cases. Keep reporting, statistical calculations and arbitrary program execution outside the engine.

- [Authorize clinical query actions and results](../../design/DS-00011-observed-sets.md "DS-00011")

- [Evaluate exploratory clinical queries](../../design/DS-00012-observed-evaluation.md "DS-00012")

- [Query Engine Specification](../../design/DS-00013-query-engine.md "DS-00013")

- [Clinical query and result risk catalog](../../design/DS-00014-query-result-risks.md "DS-00014")

- [Clinical disclosure risk matrix and human review](../../design/DS-00015-disclosure-risk-matrix.md "DS-00015")

- [Variable classification and query disclosure policy](../../design/DS-00016-variable-classification.md "DS-00016")

## Verification notes

### Delivery 1

A clean synthetic installation passed 37 stages on Apple Silicon. All 880 ADLB comparisons and 540 isolated ADAE decisions matched. Independent deployment and held-out disclosure checks remain open.

### Delivery 2

All 26 installed failure controls passed. After registration, a mismatched cut suspended protected enrollment in Dataset-JSON and SAS7BDAT. Reconnection and one-sided restoration did not authorize reuse. The causes of the two older incidents remain unknown.

### Delivery 3

All 12 supervised channel controls passed on the private synthetic installation. The retained build also rejected cross-version references before scanning and passed interruption and fatal allocation checks. These results cover the experimental worker. Deployment qualification remains open.

### Delivery 4

The second blind comparison found no unauthorized disclosure on the restricted synthetic route. The separate offline supervisor checks stopped delivery when a ticket expired, a monotonic deadline elapsed or disappeared, or the recipient disconnected. The original offline stop remains unexplained. Deployment qualification remains open.

### Delivery 5

The offline comparison procedure passed 43 stages with 184 synthetic inputs. Four injected expiry cases at handoff or confirmation left the hold unconfirmed, scanned nothing and blocked retry. The live control recorded a confirmed denial. The earlier interrupted engineering run remains unresolved. Deployment is still open.

### Delivery 6

The worker tests cover recipient binding, configuration and source changes, suspension after a lost acknowledgement and the ordinary audit fields. All four passed on Apple Silicon under three file creation masks.

### Delivery 7

A missing grant denies computation or withholds delivery even when evidence is favorable. Confirmed exposure still blocks. The separate domain check returns no conformance when the scan stops after the first row.
