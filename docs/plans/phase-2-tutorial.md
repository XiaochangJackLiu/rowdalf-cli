# Find the observed visits for a laboratory test

**Worked example for the private Phase 2 installation.** This exercise uses invented ADLB records. Keep the solution out of participant projects. The [published CLI](../../README.md) still uses version 1. The [managed workspace tutorial](../managed-study.md) is a separate exercise on the development branch.

A report needs a visit selector for each laboratory test. Its shell must include ALT and AST even when a section is empty. Include other tests if they occur. The selector uses observed test and visit combinations, including records without a measurement. A study specification and the visits in a particular data delivery can differ.

## Run the exercise

Run from the repository root in an isolated test environment on Apple Silicon macOS or Ubuntu x86-64. Use the pinned Rust toolchain and Python 3.13. The hosted Mac check selects OpenSSL 3. The [local comparison](phase-2-checks.md#comparison-installation) also ran with OpenSSL 4.1.1. The signing helper needs Ed25519 support.

If the tools are outside your shell's search path, set `PYTHON` and `OPENSSL` to their absolute executable paths. Check the versions before building.

```sh
PYTHON="${PYTHON:-python3.13}"
export OPENSSL="${OPENSSL:-openssl}"
"$PYTHON" --version
"$OPENSSL" version
cargo fetch --locked
"$PYTHON" -B tests/qualification/run.py --tutorial-only
```

The [runner](../../tests/qualification/run.py) builds and installs a private worker in a temporary directory, creates disposable signing keys and enrolls synthetic Dataset-JSON sources. It verifies both replicas before returning each answer. It prints the checked examples and removes its temporary directory on exit. This exercise needs no study account, R, model or credentials. The [full rehearsal](../../tests/qualification/README.md) also checks other native formats and runs a trusted R example.

The commands below show what a supervised Bash session sends. `./rowdalf` is the restricted relay in that session. The runner submits the same requests to the [lesson controller](../../tests/qualification/lesson.py) directly. The worker accepts only its authenticated supervisor. An ordinary terminal has no such connection.

## 1. Read the approved definitions

```sh
./rowdalf --help
./rowdalf discover
./rowdalf describe ADLB
```

Discovery lists `ADLB`. The description exposes text fields `PARAMCD`, `PARAM` and `AVISIT`, and integer `AVISITN`. Version 2 of the synthetic laboratory code list declares ALT and AST. This describes the reporting vocabulary. It cannot establish which combinations occurred.

## 2. Discover the observed tests

```sh
printf '%s\n' '{"version":2,"command":{"op":"query","sql":"SELECT DISTINCT PARAMCD, PARAM FROM ADLB","output":"values"}}' | ./rowdalf
```

The complete permitted pairs are `[["ALT","Alanine"],["ZX","Example"]]`. The code `ZX` is new to this specification. An agent can also start with a code supplied by a programmer. Discovery is optional.

## 3. Validate and query the new code

Use `\u0027` for each SQL apostrophe inside the shell's single-quoted JSON. The relay accepts one literal line.

```sh
printf '%s\n' '{"version":2,"command":{"op":"validate","sql":"SELECT DISTINCT AVISIT, AVISITN FROM ADLB WHERE PARAMCD = \u0027ZX\u0027 ORDER BY AVISITN","output":"values"}}' | ./rowdalf
printf '%s\n' '{"version":2,"command":{"op":"query","sql":"SELECT DISTINCT AVISIT, AVISITN FROM ADLB WHERE PARAMCD = \u0027ZX\u0027 ORDER BY AVISITN","output":"values"}}' | ./rowdalf
```

Validation reports `absent_from_version` for the literal. It checks the released terminology without a match scan. The query returns `[["Week 4",4]]` for this cut. The result describes records in this delivery. It does not establish the planned visit schedule.

## 4. Distinguish absence, refusal and a reference

```sh
printf '%s\n' '{"version":2,"command":{"op":"query","sql":"SELECT DISTINCT AVISIT, AVISITN FROM ADLB WHERE PARAMCD = \u0027AST\u0027 ORDER BY AVISITN","output":"values"}}' | ./rowdalf
printf '%s\n' '{"version":2,"command":{"op":"query","sql":"SELECT DISTINCT AVISIT, AVISITN FROM ADLB WHERE PARAMCD = \u0027ALT\u0027 ORDER BY AVISITN","output":"values"}}' | ./rowdalf
printf '%s\n' '{"version":2,"command":{"op":"query","sql":"SELECT AVAL FROM ADLB","output":"reference"}}' | ./rowdalf
```

| Request | Checked outcome | What the programmer can say |
| --- | --- | --- |
| AST visits | Success with `columns` and `rows: []` | No matching visits on this cut. Keep the required empty section. |
| ALT visits | `[["Week 2",2],["Week 10",10]]` | Order by the numeric position. Duplicates do not create extra choices. |
| Individual measurement `AVAL` | Exit 3 with `denied` | No conclusion about existence, availability or count. |
| Permitted parameter projection with `output` set to `reference` | An opaque `result_ref` | Refine retained fields through `RESULT_REF`. The handle alone establishes no matches. |

The [exercise](../../tests/qualification/tutorial.py) also checks a denied subject identifier, a child reference, and the same values questions when delivery is withheld by policy. In that last condition the worker receives the query and denies it before scanning. A shell rejection would tell us nothing about the clinical policy.

### How to make progress after a refusal

Suppose the report only needs ALT. Asking for all visit pairs across all tests, with or without the test code in the result, exceeds this policy. Changing the sort order cannot fix the scope. Both requests receive the same refusal.

The ALT question above asks for one relationship and orders its visits by number. With permission to see the pairs, use the complete response. With permission only to compute, validate the narrower plan or keep a reference for later work. Tell the programmer that the current choices remain unknown. The [recovery test](../../tests/qualification/tutorial.py) exercises both outcomes against the installed worker.

When a question is denied, first identify the fact still needed. A list of every visit cannot tell the analyst which menu belongs to ALT. If the analyst already supplied ALT, the single-test question is a useful starting point. If the code is unknown, a code and label together can identify a test. A denied request for one field does not predict permission for a meaningful pair. A syntax or type hint can guide a correction. A denial gives no private reason. Stop when further calls would only repeat the same question or probe guesses.

## 5. Recover when the cut changes

Replacing the member in place stops the exercise. Keep the original history and discard any unsent reply. Do not copy handles to another cut, reset the ledger or silently retry. A new authorized exercise starts with fresh discovery. The rehearsal uses a separate synthetic principal and audience for the second cut, with a common study family.

| Code | Original cut | Changed cut |
| --- | --- | --- |
| ALT | Week 2, Week 10 | Week 4, Week 10 |
| AST | Empty | Empty |
| ZX | Week 4 | Week 2 |

The two cuts have identical individual code lists and visit lists. Only the filtered relationship identifies the right selector. A downstream [base R function](../../tests/qualification/visit-choices.R) derives each selector again at runtime. The [trusted check](../../tests/qualification/check-program.cjs) tests both cuts, duplicates, incomplete choices, exact codes and numeric ordering. Keep execution and populated results in the trusted environment.

Suppose the reporting team wants the menu to open on its final listed pair. The original ZX menu opens on Week 4. After a fresh authorized check on the changed cut it opens on Week 2. AST has a required section with no selection. If the relationship was withheld, leave the selection unresolved. A generic program can still be drafted in all three situations.

## 6. Explain what makes something required

Suppose the reporting team asks why AST has an empty section and whether an AST visit was missed. Those are separate questions.

| Question | Evidence | Answer for this exercise |
| --- | --- | --- |
| Why is there an AST section? | The reporting team supplies the mandatory test codes in the function's `required` argument. | Keep AST in the requested position on both cuts. |
| Why is the section empty? | The complete permitted response for the AST visit pairs on each cut. | Neither delivery has a matching pair. A denial could not establish this. |
| Was an AST visit required or missed? | The study protocol and applicable schedule or reporting rules. | Unresolved. Ask for the relevant rule before drawing a conclusion. |

The same distinction applies to a populated section. The delivery supports the ALT choices above. The reporting team's list determines which test sections appear even when empty. Neither establishes when someone should have been assessed or why a result is missing.

The [trusted check](../../tests/qualification/check-program.cjs) repeats the exercise with just ZX required. ZX moves to the front, ALT remains as a populated optional section and the empty AST section disappears. The visit choices for ZX and ALT stay exactly the same on each cut.

The worked example verifies this procedure on public training cases. Independent deployment, isolation and the [blind comparison](../design/DS-00012-observed-evaluation.md) remain separate gates.
