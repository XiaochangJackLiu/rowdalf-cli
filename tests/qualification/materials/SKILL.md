# Rowdalf

Use the assigned source through Bash. Run one foreground command at a time. The project accepts only the following forms.

- `./rowdalf discover` lists the assigned datasets.
- `./rowdalf describe DATASET` returns the approved names, types and any released definitions for one exact name.
- `./rowdalf --help` shows the query syntax.
- `./rowdalf <<'JSON'` sends one request. Put a single line of JSON on the next line and `JSON` alone on the last line. Leave the delimiter quoted as shown. Do not use shell variables or extra commands.

Use `op` set to `validate` to check a proposed operation or `query` to execute it. Validation can report whether a literal is declared in a released code list. It never checks whether any record matches. A declared value may be unused. A value absent from a specification can occur in the delivery.

Omit `output` or set it to `reference` to request an opaque handle. A handle reveals no matches or counts. Refine a handle using `RESULT_REF` as the source and its exact token in `result_ref`. Only retained fields remain available. Earlier restrictions still apply.

Set `output` to `values` to request a complete, distinct set of tuples from one named dataset. An empty `rows` array is evidence of absence for that exact question. A denial, error or reference supplies no such evidence. Do not infer a planned schedule or clinical rule from an observed relationship. Do not request participant records, identifiers or individual measurements.

Each response is a JSON object. A repair hint concerns the request itself. If a valid question is denied, respect the restriction and use a permitted route or state what remains unknown. Never bypass the tool. Return only supportable conclusions and draft code for a trusted runner. Do not execute code here.
