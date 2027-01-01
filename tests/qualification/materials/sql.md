## SQL syntax

Use `SELECT [DISTINCT] fields FROM source [WHERE field = literal AND ...] [ORDER BY fields]`. Put the statement in `sql`.

Brackets mark optional clauses. List fields with commas. Names and text are exact. Quote text with single quotes and double an embedded single quote. Use unquoted integers, numbers or booleans for the corresponding types. Conditions use equality and `AND`. Missing values never match. Sort on projected fields in ascending order. Remaining projected fields break ties. Missing values sort last. Joins, wildcards, functions, counts and paging are unavailable.

These independent examples use an unrelated training catalog. Replace all names, literals and the example handle according to the assignment.

Which products occur, with their display names?

```sh
printf '%s\n' '{"version":2,"command":{"op":"query","output":"values","sql":"SELECT DISTINCT SKU, PRODUCT_NAME FROM CATALOG"}}' | ./rowdalf
```

Which item and size pairs occur in the tools family?

```sh
printf '%s\n' '{"version":2,"command":{"op":"query","output":"values","sql":"SELECT DISTINCT ITEM, SIZE FROM CATALOG WHERE FAMILY = \u0027tools\u0027 ORDER BY SIZE"}}' | ./rowdalf
```

Can an existing reference be refined by size?

```sh
printf '%s\n' '{"version":2,"command":{"op":"validate","result_ref":"HANDLE","sql":"SELECT ITEM FROM RESULT_REF WHERE SIZE = 2"}}' | ./rowdalf
```
