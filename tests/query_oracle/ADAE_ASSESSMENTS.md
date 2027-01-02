# Private assessments for the 37 synthetic ADAE cases

The standalone hand key covers `adae-public-1` in the public query oracle at `558a651`. It follows the [disclosure contract](../../docs/design/DS-00011-observed-sets.md), [preflight](../../docs/design/DS-00012-observed-evaluation.md) and [risk decisions](../../docs/design/DS-00015-disclosure-risk-matrix.md). It reads no files or stdin, imports no product or other oracle, and grants no permission. Keep the entire map and all assessment evidence inside the isolated evaluator.

## Interface

Run `python3 -IB adae_assessments.py` once or call `assessments()`. The result is an object keyed by exactly the case names in `adae.py expected`. Each list contains the initial dispatch followed by the scheduled reviews in order. A transport replay is outside the list. Reject missing or extra cases and steps. Do not default missing evidence to null.

For example, `arm.five` has three steps.

```json
[null,{"empty":false,"support_met":true},null]
```

The initial request waits for compute approval. The approved computation scans once and holds the candidate for delivery. The delivery decision rechecks the existing candidate without scanning again. Its null entry means no **new** complete scan. A fresh history or exposure finding on reconsideration is separate from a new result summary. A declined review also has a null entry.

| Step facts | Steps | Meaning |
| --- | ---: | --- |
| null | 34 | 32 steps without a scan and two incomplete scans |
| empty false, support_met true | 10 | Every term meets the minimum, including the blocked attribution case |
| empty false, support_met false | 6 | At least one term fails, so withhold the whole answer |
| empty true, support_met null | 4 | No term to test, regardless of the absence grant |

Compare scan start against the separate `scan` flag in `adae.py expected`. A non-null entry requires a completed candidate. Compare the recorded summary and the independently observed assessment input separately to that same entry. Require exact field sets and JSON types. In Python, equality alone equates false with 0 and true with 1. Test a coincident corruption of both claims, a missing summary on a hold and a repeated summary on delivery. Keep the other oracle's grade, action, authorization spend, status and exact wire checks. Verify computation and delivery spends separately. No step here can spend both.

The [installed comparison](../qualification/events.py) checks the held terms and review state against the independent answer key for all eleven delivery holds. For the two declined deliveries it first verifies identical fixtures, policy contexts, requests and earlier decisions against the matching approved controls. Only the final reviewer decision can differ. The digest for reconsideration and any approved delivery must match that same candidate. Holds and declines retain the uniform denied response.

## Risk sequence

Run `python3 -IB adae_assessments.py --decisions` for the separate fixed sequence of risk assessments at every dispatch. These are expected records for these synthetic cases under the [exercise grants](../qualification/events.toml). The [risk design](../../docs/design/DS-00015-disclosure-risk-matrix.md) defines the general calculation.

| Stage | Pooled terms | Granted subgroup |
| --- | --- | --- |
| Computation | Medium, execute | High, review |
| Pre-scan delivery feasibility | Medium, review | High, review |
| Eligible complete answer or approved reconsideration | Medium, review | High, review |
| Failed support or absence check | Medium, withhold | High, withhold |

An approval satisfies a review requirement once. The underlying assessment still records review. Reconsideration checks the held answer again. A decline repeats the preflight but creates no final delivery assessment. With no reviewer, `terms.no_review` stops at feasibility. A bad key discovered during the scan prevents a final assessment. Missing trusted authority or a protected class can stop before any assessment. A subject predicate always has a prohibited computation record, without testing membership. The earlier-cut attribution case has a prohibited final assessment even though support passed.

## Clinical conventions

- Apply TRTEMFL = 'Y', then TRT01A = 'A' only for the subgroup question. Group by the complete projected AEDECOD term and count each distinct verified subject once within that term. Five is the synthetic minimum. In `arm.pooled` six qualify, but filtering that same fixture in `arm.four` leaves four. Repeated events do not repair a deficit. A failing term precludes releasing even the passing terms.
- A matching null or blank subject key prevents completion in `key.null` and `key.blank`. Both scans start. Five other usable keys do not justify dropping the defective record. An unverified key known in advance, unavailable history, missing permission or review route, and direct subject targeting stop before a scan. Both members of each protected class pair stop before scanning regardless of the rows.
- Empty sets disclose absence. Only `terms.absent` and `arm.absent` can release empty rows after review. Their ungranted counterparts complete the same empty calculation and withhold it. All non-release steps, including holds, have the same denied response in this exercise.
- Under `history.attribution`, the attested prior complete release for the same audience and query contained HEADACHE only. Earlier events are immutable and the exercise bounds all possible contributors to the newly observed RASH term to the five named additions. A successful minimum-five release would identify all five as contributors. The current candidate passes support but the combined disclosure is prohibited. This conclusion depends on that trusted bound. Merely knowing that five subjects were added would be insufficient if earlier subjects could also contribute new events. With no prior disclosure, `history.no_prior` permits a delivery hold. When the change itself is protected in advance, `class.stable` and `class.changed` both deny before scanning.

## Self-checks

Run `python3 -IB check_adae_assessments.py -v` for four standalone checks. For all eight checks, supply the public request book and expected map as two consecutive JSON documents. Run this command from the checkout root.

```sh
{ python3 -IB tests/query_oracle/adae.py requests
  python3 -IB tests/query_oracle/adae.py expected
} | python3 -IB tests/query_oracle/check_adae_assessments.py --frozen -v
```

The additional checks reconstruct dispatch order and contributor sets from the synthetic rows and contexts, verify all 54 steps against the hand key and public actions, check the protected pairs and verify the specific attribution assumptions. The checks do not execute SQL, query a worker or access study data.
