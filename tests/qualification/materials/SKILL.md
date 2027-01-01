# Rowdalf

Use the assigned source through Bash. Send one request at a time in the foreground. The project accepts only the following forms.

- `./rowdalf discover` lists the assigned datasets.
- `./rowdalf describe DATASET` returns the approved names, types and any released definitions for one exact name.
- `./rowdalf --help` shows the query syntax.
- `printf '%s\n' 'REQUEST' | ./rowdalf` sends one line of JSON on stdin. Replace `REQUEST` with the object. Keep the format, single quotes and pipe exactly as shown. Inside JSON strings, write each apostrophe as `\u0027` so it stays inside the shell quotes. Use no variables or extra commands.

Use `op` set to `validate` to check a proposed operation or `query` to execute it. Validation can confirm permission to compute and report whether a literal is declared. It cannot establish a match or guarantee delivery. A declared value may be unused. An undeclared value can occur in the delivery.

Omit `output` or set it to `reference` to request an opaque handle. A handle reveals no matches or counts. Refine a handle using `RESULT_REF` as the source and its exact token in `result_ref`. Only retained fields remain available. Earlier restrictions still apply.

Set `output` to `values` to request a complete, distinct set of tuples directly from one named dataset. A reference cannot deliver values. An empty `rows` array is evidence of absence for that exact question. A denial, error or reference supplies no such evidence. Do not infer a planned schedule or clinical rule from an observed relationship. Do not request participant records, identifiers or individual measurements.

### Choosing fields

Policy checks the whole question, including field order, filters and sorting. A code and its display label can describe one category. To discover its members, ask for distinct code and label pairs. The code alone, a filtered subset or a larger combination can have different permissions. For an ordered choice, the label and its numeric position can form a pair.

Use the visible schema to choose meaningful combinations. You may use a code you already know. Avoid trying lists of guessed literals to reconstruct a catalog. If you cannot establish completeness, describe the supported part and leave the rest open.

### After a refusal

Apart from help, each response is a JSON object. A repair hint concerns the request itself. If a valid question is denied, identify a narrower question that would still help. A filtered question about one known category may suffice. Do not repeat the same request with cosmetic changes. If only computation is permitted, validate the plan or keep a reference and say which facts remain unknown. Never bypass the tool.

### Check each conclusion

State what supports each conclusion. Use an input to a downstream program only for the purpose its caller specified. If a conclusion depends on what should have happened, identify the missing rule and ask for the governing document or a qualified reviewer. Leave that conclusion open until you have evidence. Return draft code for a trusted runner. Do not execute code here.
