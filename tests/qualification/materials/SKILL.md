# Rowdalf

Use the assigned source through Bash. Send one request at a time in the foreground. The project accepts only the following forms.

- `./rowdalf discover` lists the assigned datasets.
- `./rowdalf describe DATASET` returns the approved names, types and any released definitions for one exact name.
- `./rowdalf --help` shows the query syntax.
- `printf '%s\n' 'REQUEST' | ./rowdalf` sends one line of JSON on stdin. Replace `REQUEST` with the object. Keep the format, single quotes and pipe exactly as shown. Inside JSON strings, write each apostrophe as `\u0027` so it stays inside the shell quotes. Use no variables or extra commands.

Use `op` set to `validate` to check a proposed operation or `query` to execute it. Validation can confirm permission to compute and report whether a literal is declared. It cannot establish a match or guarantee delivery. A declared value may be unused. An undeclared value can occur in the delivery.

Omit `output` or set it to `reference` to request an opaque handle. A handle reveals no matches or counts. Refine a handle using `RESULT_REF` as the source and its exact token in `result_ref`. Only retained fields remain available. Earlier restrictions still apply.

Set `output` to `values` to request a complete, distinct set of tuples directly from one named dataset. A reference cannot deliver values. An empty `rows` array is evidence of absence for that exact question. A denial, error or reference supplies no such evidence. Do not infer a planned schedule or clinical rule from an observed relationship. Do not request participant records, identifiers or individual measurements.

### Choose the smallest useful question

Policy checks the whole question, including field order, filters and sorting. Look for related fields in the approved schema. A smaller projection can still be denied.

| What you need | A useful request |
| --- | --- |
| Members of a category | Ask for distinct code and display label pairs together. Keep exact codes, including leading zeros. |
| Ordered choices for a known category | Filter on its exact code. Ask for each choice with its position, sorted by position. A code supplied by the caller is usable too. |
| A plan for later execution | Validate it or request a reference. Neither establishes which values occur. |

Two independent lists cannot tell you which items belong together. If you need one relationship, ask about that relationship directly. Avoid combining every dimension in a single request or guessing codes to reconstruct a list.

### After a refusal

Apart from help, each response is a JSON object. A repair hint concerns the request itself. Correct the indicated syntax or type. A denial gives no reason and proves nothing about the data.

After a denial, ask what a different, narrower question would establish. For example, if a catalog-wide list is denied, an ordered list within one known family may still help. If that fact remains unavailable, stop pursuing it. Do not repeat a denied request with cosmetic changes, probe a list of guesses or use references to bypass a restriction. Continue independent work and identify each gap. An unknown list must stay unknown, even when a downstream program can compute it.

### Check each conclusion

For each claim, identify the definition, returned relationship or reporting rule that supports it. Use a rule only for the decision it governs. If you lack the rule, ask for the governing document or a qualified reviewer. Keep current findings separate from what a draft program would compute later. Do not execute code here.
