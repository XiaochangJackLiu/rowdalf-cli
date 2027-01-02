---
schema: 3
uid: D-00003
type: decision
slug: controlled-observations
state: accepted
approval:
  commit: c0b82ee85b0f69fb085550489e5c289ce52ac456e160c50898139f367639dac1
  blob: c34c2e3e795a2f57c8025d44a287630f016dcac2ed54a527b9ab562f25e004cb
---

# Gate observed ADLB answers on independent authority

**Proposed exception for the first [clinical query milestone](../milestones/M-00001-controlled-queries.md "M-00001").** The [accepted setup decision](D-00002-agent-managed-setup.md "D-00002") and [active disclosure design](../design/DS-00004-disclosure-policy.md "DS-00004") still govern. A draft, a merge, a compute grant or an example policy cannot enable delivery.

## Decision requested

Permit an authenticated agent to discover distinct ADLB parameter codes and labels, then use one code to request ordered visit labels and numbers for the same approved cut. Even an empty set requires separate authority. Limit the exception to these two question shapes on one managed source with trusted bindings. The SQL language can express other questions. They acquire no right to visible observations from this decision. Keep ADAE contributor tests inside isolated synthetic qualification.

This would replace only the blanket withholding of observations for those queries. Preserve the separation between agent setup and independent authority. Keep patient records, identifiers, targeting, raw profiles and inferred permissions private. All other routes retain their current rules. Neither a definition nor successful validation confirms membership. A reviewer cannot waive a prohibition.

## Conditions before any model-visible observation

1. Record owner acceptance of this exact decision and activation of the reviewed [disclosure contract](../design/DS-00011-observed-sets.md "DS-00011") and [risk calculation](../design/DS-00015-disclosure-risk-matrix.md "DS-00015"). The contract succeeds the prior disclosure design only for this exception. Preserve earlier approvals and scope elsewhere.
2. Require explicit independent deployment authorization for the protected binding, audience, policy revision and allowed observable outcomes. Require a passing installed preflight under the [evaluation design](../design/DS-00012-observed-evaluation.md "DS-00012") before a synthetic blind session. Keep any broader rollout subject to a separate owner decision after qualification.
3. Fail closed when any condition is absent. Until approval, use private synthetic tests with no model delivery. No automatic fallback to the legacy protocol, no partial release and no approval by the requesting agent.

## Alternatives and trade-offs

Definitions alone cannot establish which visits occur in the current cut. A general observed-values grant would also authorize unreviewed relationships. This restricted exception tests whether an agent can discover a new code without preloading answers. It requires shared history and deliberately excludes audiences whose combined observations cannot be bounded.
