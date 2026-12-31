# Rowdalf for clinical programming

**Product definition · 31 December 2026**

Rowdalf is a local CLI for reading SDTM and ADaM datasets and managing the clinical knowledge needed to use them. A core capability is answering questions about what occurs in a study cut when policy authorizes the specific non-patient-level information. A programmer gives one AI agent a task and the locations of the relevant datasets. The agent can investigate their structure, validate selections, ask for a missing definition and preserve an authorized clarification for a later session.

| Capability | Question the agent can ask |
| --- | --- |
| Governed data queries | Can I use these fields in a filter and projection? |
| [Policy-controlled observations](features/F-00023/F-00023-observed-disclosure.md) | Which laboratory parameter codes occur in this delivery, within the scope I may see? |
| Clinical knowledge | What does this code mean here, who established it and what remains uncertain? |
| Governance | Which evidence may I use and disclose for this source under the current policy? |

**No patient-level data may enter any model used by the agent.** This applies before the first model call, including local models, subagents, embeddings, retrieval ranking, code review and vision. A clean final answer cannot undo a disclosure in a tool response.

**Implementation status.** [Phase 1](plans/phase-1-checks.md) tested workspace queries and validation. The [Phase 2 development build](legacy/organization.md) also supports managed setup and semantic lookup. The [path and knowledge walkthrough](data-sources.md) describes the next design. Policy-controlled disclosure of observed sets, automatic source registration, reusable packages and persistent agent updates are planned. [Independent qualification](plans/phase-2-checks.md) remains open.

## Product commitments

1. **Keep the scope on datasets.** Explain structure, exact representations, roles, declared relationships and available evidence. The approved study documents and study team remain authoritative for clinical decisions. A study can be useful before its documentation is complete.
2. **Automate the routine work.** Register an eligible directory automatically on first use and recheck authority on every request. A trusted policy owner resolves exceptional access decisions.
3. **Disclose observed information under explicit policy.** Keep records and profiles private. An agent can request an authorized fact about the current cut. Without a separate grant, withhold it. A classification or clinical definition cannot grant access. Changing only patient observations must not change the authorized meaning, ordering or availability of a declaration.
4. **Make uncertainty useful.** Distinguish a physical fact, a suggested interpretation and a confirmed declaration. If a rule is unresolved, identify the missing evidence and continue work that does not depend on it.
5. **Keep execution separate.** Rowdalf supports governed data queries. Statistical analysis, report generation, script execution and host access controls belong to separately authorized components. The CLI must remain usable without an execution service.

## One agent from setup to programming

> Set up this study and draft a table of treatment-emergent adverse events by actual treatment for the safety population.

1. **Set up the study.** The programmer supplies the permitted SDTM and ADaM locations. The agent identifies the files needed for the task. An authorized first request registers each source without a project file, workspace enrollment or human setup step.
2. **Find the evidence.** The agent checks the approved statistical analysis plan (SAP) for the population and denominator. It asks Rowdalf which relevant fields and definitions are available. The order can vary. A study in progress may have no Define-XML.
3. **Resolve uncertainty.** A visible `ADSL.SAFFL` is a candidate. An approved mapping may establish its affirmative code. Neither fact proves the flag implements a particular exclusion in the SAP. If the mapping or derivation is unclear, consult the approved specification or ask the study team which rule applies. Continue independent work with the choice left explicit.
4. **Remember the answer.** When a programmer confirms a definition, record a source-specific knowledge update with its reason and evidence. Check its authority before relying on it. A later agent can retrieve the authorized definition and its provenance.
5. **Draft and check the program.** Use Rowdalf to validate supported selections. The agent writes the program against permitted definitions. A separately authorized environment runs it on protected data. Keep populated results, logs and previews out of model inputs.

### Two common assignments

| Assignment | What the agent needs | What stays in trusted execution |
| --- | --- | --- |
| Build ADSL and ADAE from SDTM | Source fields, intended target structure, subject keys, date handling and approved derivation references. A target can be specified before its file exists. | Source records, derived records, exceptions, QC discrepancies and subject-specific diagnostics |
| Produce tables, listings, figures or a `teal` app | Approved analysis and display requirements, field roles, declared categories, ordering and links | Actual counts, populated listings, individual points, reactive state, unreleased filter choices, exports and screenshots |

## What automatic setup means

A [data source](terms/T-00002-data-source.md#definition) is a directory containing clinical datasets. A study can span many directories, and one analysis can use several studies. Inputs can be beside the program, beneath it or elsewhere. Every source operation accepts a path. Rowdalf keeps the canonical absolute path and a generated UUID privately. The user never needs a UUID or a specially named project folder.

The [target architecture](architecture/A-00003-source-architecture.md) has two configuration scopes. The [organization guide](organization.md) explains how to combine them and resolve conflicting definitions.

- **Global per user.** Central maintainers may distribute read-only operating and disclosure policy in `~/.rowdalf/config.toml` and clinical defaults in `~/.rowdalf/clinical.toml`. The statistical computing environment (SCE) identifies the user, controls access to files and protects configuration. Users need no explicit UID entries.
- **Per data source.** Keep supplemental knowledge under the user's Rowdalf home. Associate it by path through the CLI. The agent can submit routine updates and select approved packages within policy. It cannot change global permissions. Clinical directories can remain read-only.

Automatic registration records use. Access still depends on the SCE and the current Rowdalf policy. A file replacement triggers freshness checks even if its directory stays the same. A replacement directory must not inherit prior meanings solely because its path was reused.

## Clinical knowledge across sessions

The CLI implements readers, a generic rules engine, disclosure checks and auditing. Users or teams maintain CDISC conventions, organization standards and study definitions as **optional, independently versioned knowledge packages**. Ordinary updates to supported clinical rules should require no Rust release. Without selected knowledge, authorized physical inspection and queries remain useful. Avoid assigning clinical meaning solely because a variable name is familiar.

A source can include an approved study package, which can in turn include an exact version of a standards package. Two directories can share a package while keeping separate local clarifications. Reuse between sources takes a reviewed snapshot. Later edits in one source have no implicit effect on the other.

The [knowledge API](design/DS-00010-knowledge-api.md) lets the agent find, explain, propose, validate, update and compare definitions. Record a reason for every change, even a new citation confirming the same value. A human clarification is a knowledge update. An agent's assertion that a person confirmed something is a report until independently verified. Policy governs both automatic application and what may reach a model.

Knowledge history explains why a definition changed. The audit journal records who attempted an operation and the authorization decision. A private event identifier links the two. Access to history, reasons and earlier values remains subject to current disclosure limits.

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
| Authorized observation (planned) | An approved query returns the laboratory parameter codes present in the current cut within a specified list. | Use them to select report sections when the shell permits it. Cite the cut and scope. Never infer that an omitted code is invalid. |
| Resolve during execution | Visit order comes from an approved `AVISIT` to `AVISITN` mapping, or the shell ranks preferred terms by incidence within each class. | Write the ordering algorithm. Let trusted code resolve values and check consistency. Keep realized levels, ranks and counts private. |
| Request clarification | There is no approved control mapping or the specification conflicts with the shell. | Leave the parameter open and ask which reference applies. Never infer the control from frequency or position. |

When only `MILD` occurs, a fixed table may still require rows for `MODERATE` and `SEVERE`. A later severe event changes the table contents without changing the answer to a query for the declared scale. Embedded factor levels, formats, labels and free text also need provenance review.

## Who enforces what

| Owner | Responsibility |
| --- | --- |
| Agent | Choose permitted sources, query and update clinical knowledge through the API, cite evidence, ask focused questions and draft downstream code. |
| Rowdalf | Register directories, read clinical files, resolve definitions, release authorized observations, enforce policy and audit decisions. Keep private profiles, candidate domains, frequencies, raw mappings and change diagnostics off all model paths. |
| Study team and policy owner | Establish the permitted scope, resolve clinical ambiguity and authorize exceptional disclosures. Agent requests cannot grant new authority. |
| Deployment owner and future access and execution gateway | Restrict direct access to files, credentials, processes and real execution output. Govern access to approved documents and runtime feedback. The separate gateway is outside this repository. |
| Downstream programs | Derive populations, join datasets, perform statistics and produce deliverables in the trusted environment. A Rowdalf handle grants no direct access to patient rows. |

These are virtual responsibilities. A single person can maintain the policy and clinical standards. Separate people or teams can also share the work.

On a shared machine, a shell able to open the original files can bypass the CLI. Any deployment claiming the full privacy guarantee must also verify those other routes, including child processes, IDE indexing, error messages, telemetry and browser tools. See the [deployment checks](features/F-00005/F-00005-shell-isolation.md) and [authority decision](decisions/D-00002-agent-managed-setup.md).

## How to judge success

First test whether a [scoped observation](design/DS-00011-observed-sets.md) helps an agent [configure a laboratory report](design/DS-00012-observed-evaluation.md). Check whether a reusable program can solve the runtime task without any disclosure.

Give a fresh agent authorized source locations and an unfamiliar reporting task. Can the agent prepare a correct program, cite the basis for each clinical choice and stop at an unresolved decision without seeing a record? Verify the program independently in a trusted environment. Evaluate usefulness and disclosure separately. A correct table cannot compensate for patient information reaching a model.
