# Rowdalf for clinical programming

**Product definition · 30 December 2026**

Rowdalf is a standalone clinical dataset gateway. It lets a single AI agent handle routine setup, investigate SDTM and ADaM datasets, check proposed selections and write downstream programs using authorized study definitions. A programmer should be able to assign a study and a task without hand-editing configuration.

**No patient-level data may enter any model used by the agent.** This applies before the first model call, including local models, subagents, embeddings, retrieval ranking, code review and vision. A clean final answer cannot undo a disclosure in a tool response.

[Phase 1](plans/phase-1-checks.md) tested governed queries, descriptions, declared terminology and validation. It used prepared responses for the blind programming exercise. The [Phase 2 implementation](organization.md) provides managed setup and semantic discovery. [Independent qualification](plans/phase-2-checks.md) remains open. The [operator guide](operator-setup.md) describes the existing configuration process.

## Product commitments

1. **Keep the scope on datasets.** Explain structure, exact representations, roles, declared relationships and available evidence. The approved study documents and study team remain authoritative for clinical decisions. A study can be useful before its documentation is complete.
2. **Automate the routine work.** Let the agent select and refresh eligible datasets through restricted commands. Keep manual operation available. A trusted policy owner resolves exceptional access decisions.
3. **Keep observations private.** Profile locally with deterministic code. A proposed classification never grants access. Changing only patient observations must not change the authorized meaning, ordering or availability of a declaration.
4. **Make uncertainty useful.** Distinguish a physical fact, a suggested interpretation and a confirmed declaration. If a rule is unresolved, identify the missing evidence and continue work that does not depend on it.
5. **Keep execution separate.** Rowdalf supports governed data queries. Statistical analysis, report generation, script execution and host access controls belong to separately authorized components. The CLI must remain usable without an execution service.

## One agent from setup to programming

> Set up this study and draft a table of treatment-emergent adverse events by actual treatment for the safety population.

1. **Set up the study.** The programmer identifies an assigned workspace. The agent manages routine configuration without asking the programmer to write TOML. A trusted policy limits which sources can be bound and which facts can be released. The programmer should only need to intervene for exceptions.
2. **Find the evidence.** The agent checks the approved statistical analysis plan (SAP) for the population and denominator. It asks Rowdalf which relevant fields and definitions are available. The order can vary. A study in progress may have no Define-XML.
3. **Resolve uncertainty.** A visible `ADSL.SAFFL` is a candidate. An approved mapping may establish its affirmative code. Neither fact proves the flag implements a particular exclusion in the SAP. If the mapping or derivation is unclear, consult the approved specification or ask the study team which rule applies. Continue independent work with the choice left explicit.
4. **Draft and check the program.** Use Rowdalf to validate supported selections. The agent writes the program against permitted definitions. A separately authorized environment runs it on protected data. Keep populated results, logs and previews out of model inputs.

### Two common assignments

| Assignment | What the agent needs | What stays in trusted execution |
| --- | --- | --- |
| Build ADSL and ADAE from SDTM | Source fields, intended target structure, subject keys, date handling and approved derivation references. A target can be specified before its file exists. | Source records, derived records, exceptions, QC discrepancies and subject-specific diagnostics |
| Produce tables, listings, figures or a `teal` app | Approved analysis and display requirements, field roles, declared categories, ordering and links | Actual counts, populated listings, individual points, reactive state, observed filter choices, exports and screenshots |

## What automatic setup means

The programmer should be able to start with an assigned study and a task. These are virtual roles. A person or team may hold several responsibilities. Keep authority over protected settings outside the agent.

| Material | Who controls it | Example |
| --- | --- | --- |
| Security policy | Security policy owner | Approved sources, visibility, computation and disclosure limits |
| Clinical vocabulary | Clinical standards owner and authorized study reviewers | Default naming conventions, code definitions and scoped exceptions |
| Study selection | Agent using the restricted data interface | Select logical datasets from inventory and refresh compatible cuts |
| Private profile | Trusted local code and authorized reviewers | Candidate classifications, observed levels, consistency checks and changes between cuts |

In [organization mode](organization.md), the deployment administrator distributes the protected rules to each service account. The agent cannot write those files. A study can narrow permissions or replace an explicitly unlocked clinical rule. Updating either file requires a new shared version and reinitialization of affected workspaces. The deployment enforces file isolation and controls policy distribution.

Trusted code can profile data privately. Reuse approved rules for routine cases. Send sensitive exceptions directly to the authorized reviewer. For example, discovering two values in a flag column does not authorize a model to learn either value. The reviewer can consult a study specification and approve a reusable code definition.

## What Rowdalf can establish

The semantic layer describes datasets and their definitions. It models the role of a subject identifier without creating a model-visible record for a subject. Each fact has a source, scope and review state. Release each attribute only when authorized.

| Evidence | Safe interpretation when approved | Remaining question |
| --- | --- | --- |
| Registered schema | A field has a given name and type on this cut. | Does it implement the intended clinical rule? |
| Naming convention or reviewed label | A field may represent a safety flag. | Has the study confirmed that interpretation? |
| Versioned declaration | The study defines a particular code, key, role or ordering. | Is the definition applicable to this analysis and period? |
| Declared relationship or grain | The specification expects one ADSL record per subject and describes how to link events. | Do the actual records satisfy the expectation? |
| Insufficient authorized evidence | The agent cannot establish the answer. | Which approved source or person can resolve it? |

When a field is missing from the authorized view, avoid claims about the full dataset. If a decision exists only in correspondence or a colleague’s memory, request a precise clarification. An authorized reviewer can record a scoped, versioned declaration. Do not import private correspondence or promote the agent’s guess into a study fact.

## When a program needs exact values

A programmer using [junco](https://johnsonandjohnson.github.io/junco/articles/junco.html) may need an exact control label to build a reference path. [rtables](https://pharmaverse.github.io/rtables/main/reference/sort_at_path.html) can apply a sort to every branch matching a path. The program can therefore specify how to rank terms without sending the ranked terms to a model.

A **value domain** describes permitted representations, meanings, display labels, order, grouping and reference roles where known. Treat each as a separately disclosable fact. Choose among three paths.

| Path | Example | Agent behavior |
| --- | --- | --- |
| Approved declaration | The study design explicitly releases the exact control string and treatment order. | Use those strings verbatim and cite the applicable revision. Never imply that any subject received a treatment. |
| Resolve during execution | Visit order comes from an approved `AVISIT` to `AVISITN` mapping, or the shell ranks preferred terms by incidence within each class. | Write the ordering algorithm. Let trusted code resolve values and check consistency. Keep realized levels, ranks and counts private. |
| Request clarification | There is no approved control mapping or the specification conflicts with the shell. | Leave the parameter open and ask which reference applies. Never infer the control from frequency or position. |

For example, two studies can share the same approved severity scale while only one contains a severe event. A request for the declared scale must give the same answer in both. Even a count-free list of observed categories would reveal a difference. Embedded factor levels, formats, labels and free text also need provenance review.

## Who enforces what

| Owner | Responsibility |
| --- | --- |
| Agent | Select and refresh eligible datasets through the data interface. Investigate evidence, cite sources, ask focused questions and write downstream code. |
| Rowdalf | Read clinical files, profile locally with deterministic code, enforce active grants and return permitted facts and query responses. Keep private profiles, candidate domains, frequencies, raw mappings and change diagnostics off all model paths. |
| Study team and policy owner | Establish the permitted scope, resolve clinical ambiguity and authorize exceptional disclosures. Agent requests cannot grant new authority. |
| Deployment owner and future access and execution gateway | Restrict direct access to files, credentials, processes and real execution output. Govern access to approved documents and runtime feedback. The separate gateway is outside this repository. |
| Downstream programs | Derive populations, join datasets, perform statistics and produce deliverables in the trusted environment. A Rowdalf handle grants no direct access to patient rows. |

On a shared machine, a shell able to open the original files can bypass the CLI. Any deployment claiming the full privacy guarantee must also verify those other routes, including child processes, IDE indexing, error messages, telemetry and browser tools. See the [deployment checks](features/F-00005/F-00005-shell-isolation.md) and [authority decision](decisions/D-00002-agent-managed-setup.md).

## How to judge success

Give a fresh agent an assigned workspace and an unfamiliar reporting task. Can the agent prepare a correct program, cite the basis for each clinical choice and stop at an unresolved decision without seeing a record? Verify the program independently in a trusted environment. Evaluate usefulness and disclosure separately. A correct table cannot compensate for patient information reaching a model.
