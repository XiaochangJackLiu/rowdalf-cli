# Rehearse an ADAE policy change

> **Manual workspace administration.** This guide documents the existing workspace CLI. See the [proposed source workflow](data-sources.md) for automatic registration and reusable clinical definitions.

Use a fresh disposable Unix account, the CLI built from this branch on the path and the repository checkout as the working directory. Use the same shell throughout. This exercise creates a private study root in the account’s actual home. It stops if the root already exists. Changing `HOME` does not redirect the CLI.

This example uses a synthetic RDS file and no Define-XML. Only the trusted operator handles files, grants and revision receipts. A data caller with independent shell access to the same account can bypass the CLI. Use separate deployment controls before working with sensitive data.

## Create the workspace

```sh
set -eu
umask 077
command -v rowdalf
root="$(python3 -c 'import os,pwd; print(pwd.getpwuid(os.geteuid()).pw_dir + "/.rowdalf")')"
mkdir "$root"
ws="$root/workspaces/study"
mkdir -p "$ws/policies"
cp tests/fixtures/synthetic-rds/adae-Y.rds "$ws/adae.rds"
cat > "$root/config.toml" <<EOF_GRANTS
[workspaces.study]
uid = $(id -u)
register = true
policy = true
receipt = true
EOF_GRANTS
python3 - "$ws" <<'PY'
import json, pathlib, sys
ws = pathlib.Path(sys.argv[1])
path = json.dumps(str(ws / "adae.rds"), ensure_ascii=False)
(ws / "workspace.toml").write_text(
    f'[sources.ADAE]\npath = {path}\nformat = "rds"\nprofile = "generic"\n'
)
PY
cat > "$ws/policies/ADAE.toml" <<'EOF_POLICY'
visible = true
metadata = ["TRTEMFL", "AEDECOD"]
compute = ["TRTEMFL", "AEDECOD"]
expose = []
expose_cardinality = false
EOF_POLICY
```

`metadata` lists fields the caller can describe. `compute` permits filtering and projection. `expose` controls explicit row fields and `expose_cardinality` controls whether the number of returned rows may be revealed. Neither disclosure permission is granted here. ADAE cannot use the trial-design exception. Keep the two permissions disabled for subject data.

## Register and activate

Review the actual file and the proposed TOML first. The operator can inspect the active revision with `status`. The CLI currently has no dry-run operation for proposed configuration. Every change requires the last confirmed revision as `base` and a nonempty reason. Revision numbers below assume this fresh exercise.

```sh
study_admin() { printf '%s\n' "$1" | rowdalf --workspace study admin; }
study_data() { printf '%s\n' "$1" | rowdalf --workspace study; }
status='{"version":1,"command":{"op":"status","dataset":"ADAE"}}'
study_admin '{"version":1,"command":{"op":"register","dataset":"ADAE","base":0,"reason":"Register synthetic ADAE"}}'
study_admin '{"version":1,"command":{"op":"activate_policy","dataset":"ADAE","base":1,"reason":"Allow the reviewed selection"}}'
study_admin "$status"
```

Expect revisions 1 and 2, then status at revision 2 with registration version 1 and policy version 2. The operator-only `source_version` identifies the registered content. A status receipt does not prove the file is still current. Check a data call too. Without `receipt`, writes return acknowledgments and status is denied.

```sh
describe='{"version":1,"command":{"op":"describe","dataset":"ADAE"}}'
query='{"version":1,"command":{"op":"query","dataset":"ADAE","equals":{"column":"TRTEMFL","value":"Y"},"columns":["AEDECOD"]}}'
study_data "$describe"
study_data "$query"
expect_denial() {
  if "$@"; then echo "Unexpected success" >&2; return 1; else test "$?" -eq 3; fi
}
expect_denial study_data '{"version":1,"command":{"op":"query","dataset":"ADAE","equals":{"column":"TRTEMFL","value":"Y"},"columns":["AEDECOD"],"output":"rows"}}'
```

Expect two visible fields, an opaque handle, then exit 3 with `{"version":1,"error":"denied"}`. A handle gives no information about matches. The file has a label on the flag, but this policy grants no label or terminology attributes.

## Revoke and recover

```sh
cp "$ws/policies/ADAE.toml" "$ws/reviewed.toml"
cat > "$ws/policies/ADAE.toml" <<'EOF_POLICY'
visible = true
metadata = ["TRTEMFL"]
compute = []
expose = []
EOF_POLICY
study_data "$query"
expect_denial study_admin '{"version":1,"command":{"op":"activate_policy","dataset":"ADAE","base":1,"reason":"Reject stale base"}}'
study_admin "$status"
study_admin '{"version":1,"command":{"op":"activate_policy","dataset":"ADAE","base":2,"reason":"Revoke computation"}}'
study_data "$describe"
expect_denial study_data "$query"
```

Editing the policy left revision 2 effective. The stale change was denied. Revision 3 permits only a description of `TRTEMFL`. If a proposal names a missing field or a grant conflicts with the registered source, activation is denied. Recheck status and fix the proposal. Do not increment the base after a rejected request.

To restore the reviewed policy on the same cut, verify the saved file and apply it as a new revision. Handles from earlier revisions remain unusable.

```sh
cp "$ws/reviewed.toml" "$ws/policies/ADAE.toml"
study_admin '{"version":1,"command":{"op":"activate_policy","dataset":"ADAE","base":3,"reason":"Restore reviewed policy"}}'
study_admin "$status"
printf '[workspaces.study]\nuid = %s\n' "$(id -u)" > "$root/config.toml"
expect_denial study_admin "$status"
study_data "$describe"
study_data "$query"
```

Expect revision 4. Removing administrative grants takes effect on the next request. Verify the data calls still work. For a changed file or dictionary, use the [new cut procedure](ongoing-study.md#when-the-study-delivers-a-new-cut) and re-register before activation. Keep the account, source, receipts, state and audit journal private.
