# From a dataset path to a reusable clinical definition

**Longer-term source and knowledge walkthrough.** The [Phase 2 scope review](plans/phase-2.md#design-review) separates these ideas from the first query milestone. The examples use synthetic studies. These commands, TOML keys and JSON shapes are design examples. Current binaries still use workspaces. For runnable commands, follow the [current workspace walkthrough](legacy/organization.md) or the [public preview instructions](../README.md).

## Start with the clinical question

A programmer asks an agent to prepare the period 1 safety population for an adverse-event report. The program lives under `programs/`. The relevant inputs live in three separate folders.

```text
ABC123/
  programs/
  sdtm/
  interim/adam/
  final/adam/
```

The agent can work from `programs/`. It needs neither a workspace name nor a UUID.

```sh
rowdalf discover ../interim/adam
rowdalf describe ../interim/adam/adsl.sas7bdat
rowdalf knowledge explain ../interim/adam ADSL.SAFFL
rowdalf knowledge missing ../interim/adam ADSL.SAFFL
```

The first authorized request registers the directory. The file request resolves to the same source. An equivalent absolute path reaches the same registration. The SDTM and final ADaM directories each get their own identity when used. Registering a directory grants no access to siblings or descendants.

Paths can contain confidential names. These examples assume the paths are safe to share. A restricted adapter can translate an approved alias locally and keep real paths out of model inputs. Rowdalf must recheck the caller's access on later requests, including requests using an existing handle.

## Associate knowledge by path

The [organization guide](organization.md) defines the two configuration scopes and shows the proposed TOML. In this example, the [global policy](organization.md#global-policy) permits inspection, computation and authorized definitions for `ADSL.SAFFL` and `ADSL.TRT01A`. The [global clinical defaults](organization.md#global-clinical-knowledge) suggest a safety flag. A separately approved study package supplies the treatment order.

Inspect the effective policy and validate the configuration. Then associate the same package with each source, giving a reason for each change.

```sh
rowdalf config show ../interim/adam --effective
rowdalf config validate ../interim/adam
rowdalf knowledge include ../interim/adam study/abc123@1.0 --reason "Apply the reviewed interim table shell"
rowdalf knowledge include ../final/adam study/abc123@1.0 --reason "Use the same approved shell for the final cut"
```

An authorized maintainer could use `rowdalf config path ../interim/adam` to locate a portable source configuration or `rowdalf config edit ../interim/adam` to stage changes for validation. These are proposed human operations. Agents use structured requests with no direct file editing. A staged import cannot bypass the reason, evidence and approval checks.

Neither package establishes the affirmative code. A local clarification for the interim source will stay there. Both directories can use the same study package without reading each other's configurations.

If a reviewer later approves the clarification for reuse, export the permitted definition as a new immutable package version and explicitly associate it with each eligible destination. A `knowledge.reuse` convenience operation should perform the same checks. A live include of another directory would let future edits silently change the destination's meaning. Use a snapshot instead.

## Record a clarification

Suppose a programmer confirms that the interim extract uses the text code `"01"` for inclusion because it follows a legacy convention. The agent has already obtained the current visible revision token through `knowledge.explain`.

```json
{
  "version": 1,
  "command": {
    "op": "knowledge.update",
    "source": "../interim/adam",
    "variable": "ADSL.SAFFL",
    "base_revision": "rev-a7",
    "request_id": "clarification-01",
    "changes": {"affirmative": "01"},
    "evidence": {"type": "human_confirmation"},
    "reason": "The programmer confirmed that this interim extract uses the legacy inclusion code."
  }
}
```

This example assumes source-specific changes to that field are permitted. The visible base token prevents an update from silently overwriting a later decision. A stale base requires a fresh explanation and reconciliation. A missing or blank reason prevents the change. An exact retry uses the same request ID.

The string preserves its leading zero. The request contains neither the conversation nor a patient example. The agent cannot supply an approved state or authenticate the human by naming them.

| Moment | What is saved privately | What another agent can rely on |
| --- | --- | --- |
| Before the change | Global naming suggestion and approved study package | A candidate role. The affirmative code remains unresolved. |
| Agent reports the clarification | Source proposal, reason, claimed origin, authenticated caller and audit event | The code remains unconfirmed. The ordinary response need not reveal the proposal. |
| Trusted confirmation binds the change and policy allows release | New effective source revision and verified provenance | The exact text code and its authorized meaning for this source. |
| A later approved specification confirms the same code | An evidence-only revision with the reason for the update | The same code with stronger provenance. |
| The definition is withdrawn | A new revision with reason and linked audit decision | No reliance on withdrawn facts, including through old history or handles. |

If the original confirmation already arrived through a trusted route and policy permits automatic application, the update can take effect immediately. The participant does not have to repeat the clarification. Conflicting, unverifiable or sensitive changes require review. Do not use notes or citations to transmit patient information.

### Recheck in a later session

A subsequent authorized explanation might return the following after verification and release.

```json
{
  "version": 1,
  "result": {
    "variable": "ADSL.SAFFL",
    "revision": "rev-k4",
    "role": {
      "value": "safety_population_flag",
      "status": "suggested",
      "origin": "organization/clinical@2.0"
    },
    "affirmative": {
      "value": "01",
      "status": "approved",
      "scope": "source",
      "origin": "human_confirmation"
    },
    "applicability": "unconfirmed"
  }
}
```

The agent still needs the applicable analysis specification to justify the safety population. It can validate a permitted selection, draft the R function and leave that clinical decision explicit. It cannot infer whether any subject has the code. Asking about the final cut must never return the interim clarification solely because the directories belong to the same study.

## What to review next

The [source architecture](architecture/A-00003-source-architecture.md) describes identity, storage and migration. The [knowledge API](design/DS-00010-knowledge-api.md) covers operations, trust, conflict handling and history. The [Phase 2 plan](plans/phase-2.md) lists implementation and qualification gates. Exact syntax, storage layout and confirmation transport remain open for implementation review.
