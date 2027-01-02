## Pipeline syntax

Use `source [| where field = literal AND ...] | select fields [| order fields]`. Replace `select` with `distinct` for unique tuples. Put the expression in `pipeline`.

Brackets mark optional clauses. List fields with commas. Names and text are exact. Quote text with single quotes and double an embedded single quote. Use unquoted integers, numbers or booleans for the corresponding types. Conditions use equality and `AND`. Missing values never match. Sort on projected fields in ascending order. Remaining projected fields break ties. Missing values sort last. Joins, wildcards, functions, counts and paging are unavailable.

These independent examples use an unrelated training catalog. Replace all names, literals and the example handle according to the assignment.

Which products occur, with their display names?

```sh
printf '%s\n' '{"version":2,"command":{"op":"query","output":"values","pipeline":"CATALOG | distinct SKU, PRODUCT_NAME"}}' | ./rowdalf
```

Which item and size pairs occur in the tools family?

```sh
printf '%s\n' '{"version":2,"command":{"op":"query","output":"values","pipeline":"CATALOG | where FAMILY = \u0027tools\u0027 | distinct ITEM, SIZE | order SIZE"}}' | ./rowdalf
```

Can an existing reference be refined by size?

```sh
printf '%s\n' '{"version":2,"command":{"op":"validate","result_ref":"HANDLE","pipeline":"RESULT_REF | where SIZE = 2 | select ITEM"}}' | ./rowdalf
```
