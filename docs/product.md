# Rowdalf for clinical programming

**Product definition · 31 December 2026**

Rowdalf is a local, read-only query engine for SDTM and ADaM. An agent chooses a question, runs a permitted query and uses the answer to decide what to ask next. Clinical policy governs what the agent can compute and what may reach a model. The [Query Engine Specification](design/DS-00013-query-engine.md#query-capabilities) defines restricted SQL as the primary Phase 2 agent interface. The current CLI still uses version 1 commands. A [blind evaluation](design/DS-00012-observed-evaluation.md) is required before qualification.

| Question | Evidence |
| --- | --- |
| Which fields can I use? | Authorized physical metadata and query validation |
| Which tests occur in this delivery, and which visits go with a selected test? | Distinct projections, filtering and ordering under [query policy](features/F-00023/F-00023-observed-disclosure.md), currently limited to private synthetic checks |
| Does the study require the test even if it is absent? | A released study definition, approved specification or human clarification |

**No patient-level data may enter any model used by the agent.** This applies before the first model call, including local models, subagents, embeddings, retrieval ranking, code review and vision. A clean final answer cannot undo a disclosure in a tool response.

**Implementation status.** The [current development build](legacy/organization.md) provides managed setup, definition lookup and equality queries by reference. The [approved pilot design](decisions/D-00003-controlled-observations.md) covers two ADLB questions. The [private worker](plans/phase-2-controller.md) computes these tuples for synthetic tests. The published binary cannot deliver them. Independent deployment and [qualification](plans/phase-2-checks.md) remain open. The [scope review](plans/phase-2.md#design-review) separates this work from the longer-term source and knowledge proposals.

## Product commitments

1. **Keep the scope on datasets.** Explain structure, exact representations, roles, declared relationships and available evidence. The approved study documents and study team remain authoritative for clinical decisions. A study can be useful before its documentation is complete.
2. **Automate the routine work.** Register an eligible directory automatically on first use and recheck authority on every request. A trusted policy owner resolves exceptional access decisions.
3. **Disclose observed information under explicit policy.** Keep records and profiles private. An agent can request an authorized fact about the current cut. Without a separate grant, withhold it. A classification or clinical definition cannot grant access. Changing only patient observations must not change the authorized meaning, ordering or availability of a declaration.
4. **Make uncertainty useful.** Distinguish a physical fact, a suggested interpretation and a confirmed declaration. If a rule is unresolved, identify the missing evidence and continue work that does not depend on it.
5. **Relate clinical datasets.** [Multi-dataset queries](design/DS-00013-query-engine.md#multi-dataset-queries) are required in the product. Keep linkage keys private and authorize the relationship and result together. The current CLI supports a single dataset per query.
6. **Keep execution separate.** Rowdalf supports governed data queries. Statistical analysis, report generation, script execution and host access controls belong to separately authorized components. The CLI must remain usable without an execution service.

## How to justify a built-in safeguard

Every built-in safeguard needs a **specific patient-level disclosure scenario, a reproducible synthetic example and a deterministic way to verify protection**. Show what the agent knows, what it could learn, and which observable difference would fail the check. Include a permitted question the control must still answer. Study-specific restrictions such as blinding belong in organization policy.

The [draft protection boundary](design/DS-00014-query-result-risks.md#proposed-protection-boundary) separates direct disclosure, indirect inference risks and limits on the product guarantee. The proposed baseline starts with the protocol, specifications and ordinary clinical knowledge. An agent also learns from the answers and refusals it receives. The baseline leaves the approved history and deployment safeguards in force.

## One agent from setup to programming

> Configure a laboratory report with the appropriate visit choices for each test.

1. Inspect the authorized schema. The task can start without Define-XML or an approved value list.
2. Query distinct parameter codes and labels if permitted. Choose a returned code and request its visit names and numbers in order. A label may have stricter rules than a code.
3. Check what the report requires. An observed visit does not establish the planned schedule. Keep mandatory sections even when empty.
4. When delivery is denied, continue with permitted evidence. Write a program that resolves the mapping during trusted execution where the task allows it. Ask only for missing decisions that affect the draft.
5. Keep populated reports, subject records, private logs and previews out of model inputs. The agent cannot widen its own permissions.

### Two common assignments

| Assignment | What the agent needs | What stays in trusted execution |
| --- | --- | --- |
| Build ADSL and ADAE from SDTM | Source fields, intended target structure, subject keys, date handling and approved derivation references. A target can be specified before its file exists. | Source records, derived records, exceptions, QC discrepancies and subject-specific diagnostics |
| Produce tables, listings, figures or a `teal` app | Approved analysis and display requirements, field roles, declared categories, ordering and links | Actual counts, populated listings, individual points, reactive state, unreleased filter choices, exports and screenshots |

## What automatic setup means

**Target workflow.** Existing workspace bindings can exercise the query design before path-based registration ships.

A [data source](terms/T-00002-data-source.md#definition) is a directory containing clinical datasets. A study can span many directories, and one analysis can use several studies. Inputs can be beside the program, beneath it or elsewhere. Every source operation accepts a path. Rowdalf keeps the canonical absolute path and a generated UUID privately. The user never needs a UUID or a specially named project folder.

The [target architecture](architecture/A-00003-source-architecture.md) has two configuration scopes. The [organization guide](organization.md) explains how to combine them and resolve conflicting definitions.

- **Global per user.** Central maintainers may distribute read-only operating and disclosure policy in `~/.rowdalf/config.toml` and clinical defaults in `~/.rowdalf/clinical.toml`. The statistical computing environment (SCE) identifies the user, controls access to files and protects configuration. Users need no explicit UID entries.
- **Per data source.** Keep supplemental knowledge under the user's Rowdalf home. Associate it by path through the CLI. The agent can submit routine updates and select approved packages within policy. It cannot change global permissions. Clinical directories can remain read-only.

Automatic registration records use. Access still depends on the SCE and the current Rowdalf policy. A file replacement triggers freshness checks even if its directory stays the same. A replacement directory must not inherit prior meanings solely because its path was reused.

## Clinical knowledge across sessions

Existing semantic lookup helps interpret the data. External standards, reusable packages and source-specific clarifications are optional. The [knowledge API](design/DS-00010-knowledge-api.md) and [source walkthrough](data-sources.md) preserve the longer-term design. They are proposed for later work. No clinical rule can grant access. An observed result cannot enter the definition catalog automatically.

## What Rowdalf can establish

The semantic layer describes datasets and their definitions. It models the role of a subject identifier without creating a model-visible record for a subject. Each fact has a source, scope and review state. Release each attribute only when authorized.

| Evidence | Safe interpretation when approved | Remaining question |
| --- | --- | --- |
| Registered schema | A field has a given name and type on this cut. | Does it implement the intended clinical rule? |
| Naming convention or reviewed label | A field may represent a safety flag. | Has the study confirmed that interpretation? |
| Versioned declaration | The study defines a particular code, key, role or ordering. | Is the definition applicable to this analysis and period? |
| Declared relationship or grain | The specification expects one ADSL record per subject and describes how to link events. | Do the actual records satisfy the expectation? |
| Insufficient authorized evidence | The agent cannot establish the answer. | Which approved source or person can resolve it? |

When a field is missing from the authorized view, avoid claims about the full dataset. If a decision exists only in correspondence or a colleague’s memory, request a precise clarification. The agent can record the clarification for that source and route exceptions to an authorized reviewer. Do not import private correspondence or promote the agent’s guess into a study fact.

## When a program needs exact values

A programmer using [junco](https://johnsonandjohnson.github.io/junco/articles/junco.html) may need an exact control label to build a reference path. [rtables](https://pharmaverse.github.io/rtables/main/reference/sort_at_path.html) can apply a sort to every branch matching a path. The program can therefore specify how to rank terms without sending the ranked terms to a model.

A **value domain** describes permitted representations, meanings, display labels, order, grouping and reference roles where known. Treat each as a separately disclosable fact. Keep three questions separate.

| Question | Source of the answer |
| --- | --- |
| What does a standard allow? | Applicable rules in a maintained package. Examples in a template supply no study codes. |
| What has this study specified? | The approved specification can declare three severity levels and their order even before any events occur. |
| What occurs in this cut? | Rowdalf inspects the data locally. Only an explicitly authorized result that reveals no patient-level information can reach the agent. Even a list without counts could disclose an event. |

The reporting instructions determine whether empty categories must appear. Choose the evidence the task requires.

| Path | Example | Agent behavior |
| --- | --- | --- |
| Approved declaration | The study design explicitly releases the exact control string and treatment order. | Use those strings verbatim and cite the applicable revision. Never imply that any subject received a treatment. |
| Authorized observation (synthetic tests only) | An authorized query discovers actual parameter codes and visit mappings for the delivery. | Use them to select report sections when the shell permits it. Cite the cut and scope. Never infer that an omitted code is invalid. |
| Resolve during execution | Visit order comes from an approved `AVISIT` to `AVISITN` mapping, or the shell ranks preferred terms by incidence within each class. | Write the ordering algorithm. Let trusted code resolve values and check consistency. Keep realized levels, ranks and counts private. |
| Request clarification | There is no approved control mapping or the specification conflicts with the shell. | Leave the parameter open and ask which reference applies. Never infer the control from frequency or position. |

When only `MILD` occurs, a fixed table may still require rows for `MODERATE` and `SEVERE`. A later severe event changes the table contents without changing the answer to a query for the declared scale. Embedded factor levels, formats, labels and free text also need provenance review.

## Who enforces what

| Owner | Responsibility |
| --- | --- |
| Agent | Choose permitted sources, consult approved definitions, cite evidence, ask focused questions and draft downstream code. |
| Rowdalf | Register directories, read clinical files, resolve definitions, release authorized observations, enforce policy and audit decisions. Keep private profiles, candidate domains, frequencies, raw mappings and change diagnostics off all model paths. |
| Study team and policy owner | Establish the permitted scope, resolve clinical ambiguity and authorize exceptional disclosures. Agent requests cannot grant new authority. |
| Deployment owner and future access and execution gateway | Restrict direct access to files, credentials, processes and real execution output. Govern access to approved documents and runtime feedback. The separate gateway is outside this repository. |
| Downstream programs | Derive populations, assemble analysis datasets, perform statistics and produce deliverables in the trusted environment. A Rowdalf handle grants no direct access to patient rows. |

These are virtual responsibilities. A single person can maintain the policy and clinical standards. Separate people or teams can also share the work.

On a shared machine, a shell able to open the original files can bypass the CLI. Any deployment claiming the full privacy guarantee must also verify those other routes, including child processes, IDE indexing, error messages, telemetry and browser tools. See the [deployment checks](features/F-00005/F-00005-shell-isolation.md) and [authority decision](decisions/D-00002-agent-managed-setup.md).

## How to judge success

Give a fresh agent an unfamiliar [reporting task](design/DS-00012-observed-evaluation.md). Can it discover relationships, handle refusals and write a correct program without exposing patient-level facts? Check the first draft privately. Record which answers improved the work and which could have stayed inside downstream execution. Evaluate disclosure separately from task success.
